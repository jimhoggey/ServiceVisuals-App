"""Fetches, verifies and updates yt-dlp and Deno for the YouTube-download
tile (docs/specs/youtube-download.md).

YouTube changes its player often enough that bundling yt-dlp with the app
would go stale between our own releases — and since 2025 it needs an
external JS runtime (Deno) to solve YouTube's challenges, which we don't
bundle either. So this module fetches both, once, into
``<config dir>/bin`` on first use, verifies them by sha256 against the
project's own published checksums, and `update_ytdlp()` keeps yt-dlp
current afterwards. The feature then outlives any single app release.

All network code lives here, and only here, so `downloader.py` and
`scripts/smoke.py` can exercise the pure helpers below (`asset_names`,
`verify_sha256`, ...) completely offline.
"""

import hashlib
import os
import platform
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile

import netutil

# Same convention as backgrounds.py / stats.py: honour SERVICE_VISUALS_CONFIG
# so a smoke/dev run never touches the real ~/.service-visuals.
_CONFIG_DIR = os.environ.get("SERVICE_VISUALS_CONFIG") or \
    os.path.join(os.path.expanduser("~"), ".service-visuals")

BIN_DIR = os.path.join(_CONFIG_DIR, "bin")
STAMP_PATH = os.path.join(BIN_DIR, "last-update")
DOWNLOAD_LOG = os.path.join(_CONFIG_DIR, "download.log")

# Deno is pinned (not "latest") — a JS runtime is a bigger trust surface
# than yt-dlp itself, so it only moves when we deliberately bump this.
DENO_VERSION = "v2.9.6"

YTDLP_RELEASE = "https://github.com/yt-dlp/yt-dlp/releases/latest/download"
DENO_RELEASE = "https://github.com/denoland/deno/releases/download/" \
    + DENO_VERSION

_NETWORK_TIMEOUT = 30
_UPDATE_TIMEOUT = 60
_USER_AGENT = "service-visuals (+https://github.com/jimhoggey/ServiceVisuals-App)"
_UPDATE_INTERVAL = 24 * 60 * 60  # seconds
# A failed download may force an update check out of turn (see
# update_ytdlp), but no more often than this — three lanes of a batch
# failing together must cost one check, not three, and a link that is
# simply broken must not hammer GitHub on every retry.
_FORCED_UPDATE_INTERVAL = 10 * 60  # seconds
_MAX_LOG_BYTES = 256 * 1024


class ToolsError(Exception):
    """Raised with a plain-English message safe to show the operator."""


# --------------------------------------------------------------- platform

def asset_names():
    """(ytdlp_asset, deno_asset) release filenames for this machine.

    Reads sys.platform / platform.machine() at CALL time (not import
    time) so smoke.py can monkeypatch both and check every platform/arch
    pair without actually running on that platform.
    """
    machine = (platform.machine() or "").lower()
    is_arm = machine in ("arm64", "aarch64")
    if sys.platform == "darwin":
        ytdlp = "yt-dlp_macos"
        deno = ("deno-aarch64-apple-darwin.zip" if is_arm
                else "deno-x86_64-apple-darwin.zip")
    elif sys.platform == "win32":
        ytdlp = "yt-dlp_arm64.exe" if is_arm else "yt-dlp.exe"
        deno = ("deno-aarch64-pc-windows-msvc.zip" if is_arm
                else "deno-x86_64-pc-windows-msvc.zip")
    else:
        # Not a supported platform for this feature (see spec's Windows/
        # Mac-only scope) — kept importable rather than raising, so the
        # module never blows up an unrelated import on Linux CI.
        ytdlp = "yt-dlp"
        deno = ("deno-aarch64-unknown-linux-gnu.zip" if is_arm
                else "deno-x86_64-unknown-linux-gnu.zip")
    return ytdlp, deno


def _binary_names():
    """The filenames yt-dlp/Deno are stored under once fetched — a plain
    name on POSIX, `.exe` on Windows (Deno's own release ships `deno.exe`
    inside the Windows zip, and yt-dlp's Windows asset already ends in
    `.exe`)."""
    if sys.platform == "win32":
        return "yt-dlp.exe", "deno.exe"
    return "yt-dlp", "deno"


def binary_paths():
    """(ytdlp_path, deno_path) inside BIN_DIR. Pure — just path math, so
    downloader.py can check what's already there before deciding how much
    of the progress bar the tools-fetch phase gets."""
    ytdlp_name, deno_name = _binary_names()
    return (os.path.join(BIN_DIR, ytdlp_name),
            os.path.join(BIN_DIR, deno_name))


# ------------------------------------------------------------ sha256/http

# A bare sha256, used to tell a real digest from the other values in a
# PowerShell Get-FileHash block (see _find_sha256).
_HEX64_RE = re.compile(r"[0-9a-fA-F]{64}")


def no_console_kwargs():
    """subprocess kwargs that stop a console program opening its own
    window on Windows.

    The app is built --windowed, so it has no console of its own; when it
    spawns a console-subsystem child (yt-dlp.exe, ffmpeg.exe) Windows
    hands that child a brand new visible console. render/encoder.py has
    done this for ffmpeg since the renders started flashing a black box,
    and updater.py detaches its helper for the same reason — but every
    yt-dlp spawn was missed, so a Windows volunteer got an empty black
    window for the length of a download (up to JOB_TIMEOUT, 30 minutes).
    Closing it is the natural reaction, and that kills the download:
    Windows sends the close event to every process on that console, and
    the failure then reports as the generic "YouTube may have changed
    something", which is wrong about the cause.

    Returns {} off Windows, so callers can always splat it.
    """
    if sys.platform == "win32":
        return {"creationflags": 0x08000000}        # CREATE_NO_WINDOW
    return {}


def verify_sha256(path, expected_hex):
    """True if the file at `path` sha256-hashes to `expected_hex`.

    Pure and offline — no network, no BIN_DIR — so smoke.py can point it
    at a temp file it wrote itself.
    """
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest().lower() == (expected_hex or "").strip().lower()


def _find_sha256(sums_text, asset_name):
    """Pick the digest for `asset_name` out of a checksums file.

    TWO formats, and Deno serves a different one depending on which
    platform's asset you ask for:

        <hex>  <name>               yt-dlp's SHA2-256SUMS, and Deno on
                                    macOS and Linux
        Algorithm : SHA256          Deno on WINDOWS — raw PowerShell
        Hash      : <UPPERCASE>     Get-FileHash output, with the build
        Path      : C:\\a\\...\\<name>  machine's own path, not the asset name

    Knowing only the first is why the Windows downloader could never
    install: no digest was found, so every attempt died on "The
    downloader's files did not verify" while the tile still said the
    downloader was ready (reported from a real Windows machine on
    v1.37.0). verify_sha256 already compares case-insensitively, so the
    uppercase digest needs no special handling once it is found.
    """
    for line in sums_text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[-1].lstrip("*") == asset_name:
            return parts[0]

    # PowerShell block. The sums URL is per-asset, so a lone Hash is for
    # the file we asked for — but when a Path IS given it has to name that
    # same file, or this is some other block and its digest is not ours.
    digest = None
    path_seen = False
    path_matches = False
    for line in sums_text.splitlines():
        key, sep, value = line.partition(":")
        if not sep:
            continue
        key = key.strip().lower()
        value = value.strip()
        if key == "hash" and _HEX64_RE.fullmatch(value):
            digest = value
        elif key == "path" and value:
            path_seen = True
            # A Windows path, so backslashes separate it, not just "/".
            leaf = value.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
            if leaf == asset_name:
                path_matches = True
    if digest and (path_matches or not path_seen):
        return digest
    return None


def _http_get(url, dest=None, progress_cb=None):
    """GET `url`. With `dest`, streams the body to that path and returns
    it; otherwise returns the body as bytes. Any network failure becomes
    a ToolsError with the one message this app ever shows for "the
    internet isn't reachable" — the details (DNS, TLS, a corporate proxy)
    aren't actionable for a volunteer anyway.
    """
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    try:
        # netutil, never urllib directly: the packaged app has no CA bundle
        # on disk, so a plain urlopen fails TLS verification with URLError
        # — which is exactly what v1.29.0 shipped as "Couldn't reach
        # GitHub" on the owner's Mac while working fine from source.
        with netutil.urlopen(req, timeout=_NETWORK_TIMEOUT) as resp:
            if dest is None:
                return resp.read()
            total = resp.length
            done = 0
            with open(dest, "wb") as out:
                while True:
                    chunk = resp.read(1 << 16)
                    if not chunk:
                        break
                    out.write(chunk)
                    done += len(chunk)
                    if progress_cb and total:
                        progress_cb(min(1.0, done / total))
            return dest
    except (urllib.error.URLError, OSError, ValueError) as exc:
        # The volunteer sees one plain sentence; the real reason (DNS, TLS,
        # a proxy) goes to download.log so the owner can be handed it.
        log_line("fetch failed: {0} -> {1!r}".format(url, exc))
        raise ToolsError(
            "Couldn't reach GitHub to set up the downloader — check the "
            "internet connection and try again.") from exc


def _download_verified(asset_url, sums_url, asset_name, part_path,
                       progress_cb=None):
    """Download `asset_url` to `part_path`, verify it against the sha256
    sums file at `sums_url`, and raise ToolsError (deleting the partial
    file) on any mismatch — checked BEFORE the caller renames it into
    place, so a half-verified file is never mistaken for a real tool."""
    _http_get(asset_url, dest=part_path, progress_cb=progress_cb)
    sums_text = _http_get(sums_url).decode("utf-8", "replace")
    expected = _find_sha256(sums_text, asset_name)
    if expected is None or not verify_sha256(part_path, expected):
        try:
            os.unlink(part_path)
        except OSError:
            pass
        raise ToolsError(
            "The downloader's files did not verify — try again later.")
    return part_path


# ------------------------------------------------------------- fetching

def _fetch_ytdlp(asset, dest, progress_cb=None):
    part = dest + ".part"
    url = "{0}/{1}".format(YTDLP_RELEASE, asset)
    sums_url = "{0}/SHA2-256SUMS".format(YTDLP_RELEASE)
    _download_verified(url, sums_url, asset, part, progress_cb)
    os.replace(part, dest)
    if sys.platform != "win32":
        os.chmod(dest, 0o755)


def _fetch_deno(asset, dest, progress_cb=None):
    zip_part = os.path.join(BIN_DIR, asset + ".part")
    url = "{0}/{1}".format(DENO_RELEASE, asset)
    sums_url = "{0}/{1}.sha256sum".format(DENO_RELEASE, asset)
    _download_verified(url, sums_url, asset, zip_part, progress_cb)
    binary_name = os.path.basename(dest)  # "deno" or "deno.exe"
    try:
        with zipfile.ZipFile(zip_part) as zf:
            with zf.open(binary_name) as src, \
                    open(dest + ".part", "wb") as out:
                out.write(src.read())
        os.replace(dest + ".part", dest)
    finally:
        try:
            os.unlink(zip_part)
        except OSError:
            pass
    if sys.platform != "win32":
        os.chmod(dest, 0o755)


def ensure_tools(progress_cb=None, status_cb=None):
    """Make sure yt-dlp and Deno both exist (verified) in BIN_DIR,
    fetching whatever is missing. Returns {"ytdlp": path, "deno": path}.
    Idempotent — a second call with both already present does no network
    work at all.

    `progress_cb(pct)` reports 0..100 across whatever actually needs
    fetching this call (never called if nothing does). `status_cb(text)`
    is called once, only when a fetch is about to start — there is no
    per-job status-text channel today (JobManager's Job carries only a
    fixed queued/rendering/done/error state), so nothing currently reads
    this, but it's cheap to offer and matches the spec's contract.
    """
    ytdlp_path, deno_path = binary_paths()
    todo = []
    if not os.path.isfile(ytdlp_path):
        todo.append("ytdlp")
    if not os.path.isfile(deno_path):
        todo.append("deno")

    if not todo:
        return {"ytdlp": ytdlp_path, "deno": deno_path}

    if status_cb:
        status_cb("Setting up the downloader (one time)…")

    os.makedirs(BIN_DIR, exist_ok=True)
    ytdlp_asset, deno_asset = asset_names()
    total = len(todo)
    for i, item in enumerate(todo):
        def _item_progress(frac, _i=i):
            if progress_cb:
                progress_cb(int(((_i + frac) / total) * 100))
        if item == "ytdlp":
            _fetch_ytdlp(ytdlp_asset, ytdlp_path, _item_progress)
        else:
            _fetch_deno(deno_asset, deno_path, _item_progress)

    if progress_cb:
        progress_cb(100)
    return {"ytdlp": ytdlp_path, "deno": deno_path}


# One update at a time: the launch-time update and up to three download
# lanes can all reach update_ytdlp together, and two `-U` runs replacing
# the same binary at once is a race nobody needs.
_UPDATE_LOCK = threading.Lock()


def binary_signature(path):
    """(mtime, size) of a binary, or None — enough to tell that `-U`
    replaced it, without running it."""
    try:
        st = os.stat(path)
        return (st.st_mtime, st.st_size)
    except OSError:
        return None


def version_cache_stale(ytdlp_path):
    """True when the binary is newer than the version note beside it.

    v1.49.0's tile read "yt-dlp 2026.10.26" for weeks while the binary
    on disk was 2026.12.06. The daily `-U` had worked; what failed was
    writing the note down. The app installed its own update and
    restarted in the seconds between the two steps, and the restarted
    app saw "already checked today" and never looked again. Comparing
    the two files' times catches that, and any other way they drift.
    """
    try:
        return os.path.getmtime(VERSION_PATH) < os.path.getmtime(ytdlp_path)
    except OSError:
        return True


def update_ytdlp(force=False):
    """Run `<ytdlp> -U` at most once a day, so the feature stays current
    with YouTube without a network round-trip on every single download.

    force=True is for a download that just failed for no reason we
    recognise, which is usually YouTube changing something that a fresh
    yt-dlp already handles (the project often ships the fix within a
    day). It skips the daily wait but still honours
    _FORCED_UPDATE_INTERVAL. Returns True when the binary on disk
    actually changed, so the caller knows a retry is worth it.

    Never raises — a Sunday-morning self-update hiccup should be
    invisible; yt-dlp keeps working on whatever version is already there.
    """
    ytdlp_path, _ = binary_paths()
    if not os.path.isfile(ytdlp_path):
        return False
    with _UPDATE_LOCK:
        interval = _FORCED_UPDATE_INTERVAL if force else _UPDATE_INTERVAL
        try:
            due = time.time() - os.path.getmtime(STAMP_PATH) >= interval
        except OSError:
            due = True  # no stamp yet
        before = binary_signature(ytdlp_path)
        if due:
            try:
                result = subprocess.run(
                    [ytdlp_path, "-U"], timeout=_UPDATE_TIMEOUT,
                    capture_output=True, text=True, check=False,
                    **no_console_kwargs())
                # Local log only. Without it a failed self-update (say,
                # antivirus holding yt-dlp.exe on Windows) left no trace
                # anywhere, and Windows can't be tested from here.
                if result.returncode != 0:
                    log_line("yt-dlp -U exited {0}: {1}".format(
                        result.returncode,
                        (result.stderr or "").strip()[-300:]))
            except Exception as exc:
                log_line("update_ytdlp failed: {0}".format(exc))
            try:
                os.makedirs(BIN_DIR, exist_ok=True)
                with open(STAMP_PATH, "a"):
                    pass
                os.utime(STAMP_PATH, None)
            except OSError:
                pass
        changed = binary_signature(ytdlp_path) != before
        # Refresh the note the status line reads whenever it may be
        # wrong, while we are already off the UI path. Keyed on the files
        # themselves rather than on `due`, which is what left v1.49.0's
        # note stale (see version_cache_stale).
        if changed or version_cache_stale(ytdlp_path):
            _ytdlp_version(ytdlp_path, refresh=True,
                           timeout=_UPDATE_TIMEOUT)
        return changed


# yt-dlp's standalone binary is a PyInstaller onefile: every run unpacks
# itself first, which took 11 s on a busy Mac. Asking it for its version
# on every visit to the tile made the status line hang or read "null", so
# the answer is cached in a file and refreshed only after a self-update.
VERSION_PATH = os.path.join(BIN_DIR, "ytdlp-version")


def _ytdlp_version(ytdlp_path, refresh=False, timeout=10):
    if not refresh:
        try:
            with open(VERSION_PATH, encoding="utf-8") as fh:
                cached = fh.read().strip()
            if cached:
                return cached
        except OSError:
            pass
    version = None
    try:
        result = subprocess.run(
            [ytdlp_path, "--version"], timeout=timeout,
            capture_output=True, text=True, check=False,
            **no_console_kwargs())
        version = result.stdout.strip() or None
    except Exception:
        version = None
    if version:
        try:
            with open(VERSION_PATH, "w", encoding="utf-8") as fh:
                fh.write(version)
        except OSError:
            pass
    return version


def tools_status():
    """{"ready": bool, "ytdlp_version": str|None} for the status line the
    tile shows on entry. `ready` is just "the file is there" — a broken
    binary would still show ready with no version rather than crashing
    the status endpoint."""
    ytdlp_path, deno_path = binary_paths()
    # `ready` means BOTH halves, not just yt-dlp. YouTube has needed a JS
    # runtime since 2025, so a missing Deno means no download can
    # succeed — and claiming "Downloader ready" beside that failure is
    # exactly how the Windows checksum bug looked to the owner: the tile
    # said ready, DOWNLOAD then tried to fetch the absent Deno and
    # answered with a verify error instead.
    #
    # `installed` is the separate question "is there anything on disk to
    # delete", which REMOVE is gated on. Half an install is still 120 MB,
    # and the operator must be able to clear it.
    has_ytdlp = os.path.isfile(ytdlp_path)
    ready = has_ytdlp and os.path.isfile(deno_path)
    installed = has_ytdlp or os.path.isfile(deno_path)
    # Cache only — never spawn the binary here (see VERSION_PATH). Until a
    # first download has recorded it, the version is simply unknown.
    # A note older than the binary is a wrong number, not an old one —
    # show none until the launch-time update rewrites it.
    version = None
    if ready and not version_cache_stale(ytdlp_path):
        try:
            with open(VERSION_PATH, encoding="utf-8") as fh:
                version = fh.read().strip() or None
        except OSError:
            version = None
    return {"ready": ready, "installed": installed,
            "ytdlp_version": version}


def start_background_update():
    """Bring yt-dlp up to date at launch, off the UI thread.

    YouTube changes often enough that a downloader a few days old simply
    stops working, and Service Visuals itself may not ship a release for
    weeks — so the fix has to arrive without one. Doing this at launch
    rather than only in front of a download means the operator never
    waits for it and never meets a stale binary mid-service. The 24-hour
    stamp inside update_ytdlp() still applies, so opening the app five
    times in a day costs one check.

    Does nothing when the binaries were never fetched or were removed:
    launching the app must never pull 120 MB uninvited. Never raises —
    a failure here is logged and the next download still works on
    whatever version is already on disk.
    """
    ytdlp_path, _deno = binary_paths()
    if not os.path.isfile(ytdlp_path):
        return None

    def run():
        try:
            update_ytdlp()
        except Exception as exc:
            log_line("background update failed: {0!r}".format(exc))

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread


def remove_tools():
    """Delete the fetched binaries and their bookkeeping — the REMOVE
    button. Only ever touches files inside BIN_DIR; the next download
    simply sets up again. Never raises: a file that would not delete is
    reported, not thrown."""
    ytdlp_path, deno_path = binary_paths()
    failed = []
    for path in (ytdlp_path, deno_path, STAMP_PATH, VERSION_PATH):
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
        except OSError as exc:
            failed.append(os.path.basename(path))
            log_line("remove_tools: {0}: {1!r}".format(path, exc))
    try:
        for name in os.listdir(BIN_DIR):
            if name.endswith(".part"):
                os.unlink(os.path.join(BIN_DIR, name))
    except OSError:
        pass
    return {"ok": not failed, "kept": failed}


def log_line(text):
    """Append one timestamped line to download.log — local only, never
    sent to analytics (see downloader.py's error handling and
    module docstring above). Best-effort; a logging failure must never
    break a download.
    """
    try:
        os.makedirs(_CONFIG_DIR, exist_ok=True)
        line = "{0}  {1}\n".format(
            time.strftime("%Y-%m-%dT%H:%M:%S"), text)
        with open(DOWNLOAD_LOG, "a", encoding="utf-8") as fh:
            fh.write(line)
        if os.path.getsize(DOWNLOAD_LOG) > _MAX_LOG_BYTES:
            with open(DOWNLOAD_LOG, "rb") as fh:
                data = fh.read()
            with open(DOWNLOAD_LOG, "wb") as fh:
                fh.write(data[-_MAX_LOG_BYTES:])
    except OSError:
        pass
