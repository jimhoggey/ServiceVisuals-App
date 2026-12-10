# User flows — how volunteers actually use Service Visuals

This is the memory of how operators think. Read it **before** changing any
screen, and **update it after** — especially the "Found and fixed" lists.

## Why this file exists

UI kept shipping that passed every check and still confused the owner. The
checks proved the code did what the implementer decided; nothing checked
whether that decision matched what an operator believes when they look at
the screen. Each confusion below was found by the owner, one at a time, and
cost a round trip. Recording them here means the next change starts from
what we already know instead of rediscovering it.

The `ux-flow-reviewer` agent (`.claude/agents/ux-flow-reviewer.md`) walks
these flows before any `static/*` change ships.

## Who the operator is

- A church tech volunteer. Often non-technical, often rushed — sometimes
  minutes before a Sunday service.
- Forms their understanding **only from what they can see.** Does not read
  code, does not know what a codec is, does not read long hints.
- The owner's own chain is **Service Visuals → CapCut → MP4 → ProPresenter.**
  But roughly **90% of use goes straight into ProPresenter**, so the default
  path must stay simple and fast.

## Rules that must always hold (every screen)

These are the invariants the confusions below broke. Check each one.

1. **Labels describe the current output.** A caption, button or hint must
   never still describe a previous state. *(Broken: EXPORT button and
   caption said "MP4" while exporting .mov; caption said "30fps" on 15fps
   plain timers.)*
2. **Chosen looks chosen.** If the operator just picked something, it must
   visibly read as selected — immediately, not only once a later condition
   is met. *(Broken: + ADD IMAGE opened its panel but did not look
   selected.)*
3. **Inactive looks inactive.** A control that does nothing in the current
   state must look disabled — the label dims, not just the small box.
   *(Broken: millis-only options looked live with milliseconds off; then
   only the checkbox dimmed, so the label still read as active.)*
4. **Nothing hidden may block the operator.** A field the operator cannot
   see, for a feature that is off, must never block Export or raise an
   error. *(Broken: an emptied "hold at zero" seconds box blocked a plain
   timer's export.)*
5. **One-of groups show every choice, always.** If only one option can be
   active, all options stay visible, exactly one looks selected, and "none
   selected" must be a default the operator understands. *(Broken: with
   TRANSPARENT on, ADD IMAGE was hidden, so there appeared to be two
   background choices, not three.)*
6. **Side by side stays side by side.** Check at **1024, 900 and 768 px**
   wide. A row that wraps reads as fewer choices plus a stray one.
   *(Broken: TRANSPARENT wrapped onto its own row at the owner's width.)*
7. **A stale error never outlives its context.** Switching mode must not
   leave an error on screen for a control that no longer applies. *(Broken:
   the seconds box's red error stayed frozen after switching to clock mode.)*
8. **Actions do what their words say.** "DOWNLOAD ANOTHER" must start a new
   one, not repeat the last. *(Broken: it re-downloaded the whole list.)*
9. **A control that changes jobs still gets the old click.** When a button
   stops doing what it used to, operators keep reaching for it out of habit,
   unless the control that now does the old job is at least as visible.
   *(Risk: + ADD IMAGE became an on/off switch but still reads "+ ADD", so
   it is the most likely click for "add a second image" — which switches
   images off instead.)*

## Copy rules

- **Recommend, don't describe.** Tell them which to pick: "Use this one.",
  "Only if you are putting the file straight into ProPresenter…". Neutral,
  accurate descriptions still left the owner asking three times which to
  click.
- **Purpose first, in plain words.** "see-through background", never "alpha
  channel". Name the app it is for.
- **Tech detail on its own dim line**, exact enough to Google:
  `.mov — Apple ProRes 4444, yuva444p12le`.
- **Never imply the cheaper option is worse** unless measured. (STANDARD is
  measurably *higher* fidelity than ProRes.)
- **Keep "not tested" statements verbatim.** The owner explicitly wants that
  honesty — never soften it to "may not work".
- **Warn before the cost, in the operator's units**: "1.5 MB instead of
  180 MB", "roughly doubles render time".

---

## Timer tile

### The rushed path (must never get slower or harder)

A volunteer wants a **plain 5-minute countdown on screen**: set 5:00, press
EXPORT. No milliseconds, no background options.

- Exports at **15 fps** and finishes **in seconds** (a classic countdown
  draws one frame per second).
- Nothing advanced may be required, pre-selected or in the way.
- Advanced options (milliseconds, 60 fps, transparent) are all **off by
  default** and must not slow this path when off.

### Background — a single choice

**Operator's model:** the background is ONE choice.

| Choice | Means | What they should see |
|---|---|---|
| *(none selected)* | Plain dark background — the default | "No images — plain dark background." |
| **IMAGES** | My own image(s) behind the numbers | Button selected (gold); upload panel / thumbnails with **+ ADD IMAGE**; seconds, dim, blur |
| **GREEN SCREEN** | Solid green to key out in an editor | Button selected (green) |
| **TRANSPARENT** | See-through, for an editor or a ProPresenter layer | Button selected (white); STANDARD / PRORES choice |

- All three buttons are **always visible**, in one row.
- Picking one **turns the others off.**
- Images added earlier are **kept** when switching away, and come back when
  images are chosen again.

**Decided by the owner (2026-09-17)** — the switch is labelled **IMAGES**,
a noun like GREEN SCREEN and TRANSPARENT, and it behaves exactly like them: a
toggle meaning "images are the background". Adding an image is a separate
**+ ADD IMAGE** action in the thumbnail row.

| Operator does | IMAGES switch | Background |
|---|---|---|
| Clicks IMAGES, no images yet | **Gold at once**; upload panel opens; GREEN SCREEN / TRANSPARENT turn off | Dark until one is picked |
| Closes the panel having picked nothing | Back to plain | Dark |
| Uploads or picks an image | Stays gold | That image |
| Clicks the gold IMAGES | Plain — **images switch off** (kept, not deleted) | Dark, caption says why |
| Clicks IMAGES again, images stored | Gold — the same images come back; **panel stays closed** | Their images |
| Clicks **+ ADD IMAGE** in the thumbnail row | Stays gold; panel opens | Unchanged — adds another |
| Removes the last thumbnail, panel closed | Back to plain | Dark |

- **Why IMAGES, not "+ ADD IMAGE".** It was first labelled "+ ADD IMAGE".
  Once that button became an on/off switch, a review found volunteers
  reaching for it to add a second image — the button that added their first
  — and switching their images off. A noun names what is chosen; the word
  "ADD" now lives only on the control that adds. (Rule 9.)
- **+ ADD IMAGE in the thumbnail row has visible words.** It was a bare "+",
  and went unfound.
- **The 10-image cap disables + ADD IMAGE in the row, never IMAGES.** IMAGES
  is the only way to switch images off, so disabling it would trap an
  operator with images they could not turn off.
- **All three buttons share one shape** — dot on top, label below — so their
  labels stay level at every width.
- Images are never deleted by switching — only by their thumbnail's ×.

**Settled**
- **DONE is not un-choosing.** It only closes the panel; every pick is live
  the instant it is clicked, and the strip, dim, blur and gold all survive
  it. But the word "DONE" suggests confirming or finalising something, so a
  volunteer may think closing without it loses their pick. Consider
  "CLOSE".
- "No images — plain dark background." is what tells a volunteer that
  nothing selected means dark. It is doing necessary work.

**Found and fixed**
- v1.36.0 — + ADD IMAGE was hidden while GREEN SCREEN or TRANSPARENT was on,
  so only two choices appeared. Now always visible.
- v1.36.0 — + ADD IMAGE gained a gold selected state.
- v1.37.0 — + ADD IMAGE gave no feedback when clicked
  with no images. Now gold the instant it is clicked. (Rule 2.)
- v1.37.0 — the three choices wrapped at every width from 940px up, and
  widening the window never helped. They now have a row of their own;
  confirmed one row at 1440, 1024, 945, 900 and 768px, from 0 to 10 images.
  (Rule 6.)
- v1.37.0 — which button got orphaned changed with the image count.
  The row is now stable at every count. (Rule 6.)
- v1.37.0 — "No images — plain dark background." sat in the button row
  and was pushed around by the wrap. It is now a caption above the row.
- v1.37.0 — "TRANSPAREN / T" broke mid-word at 945px. Measurement said
  18px to spare; only a screenshot showed it. The word is now kept whole;
  checked at every width and image count.
- v1.37.0 — the switch read "+ ADD IMAGE", so it was the most likely
  click for a second image and switched images off instead. Renamed to
  IMAGES; + ADD IMAGE moved to the thumbnail row with visible words.
  Confirmed by review: with images on, + ADD IMAGE is found right after the
  thumbnails and adds another without touching IMAGES, at 1440, 1024, 945,
  900 and 768px, with 2 images and at the 10-image cap. (Rule 9.)
- v1.37.0 — at two-column widths the switch's label sat about 7px
  higher than its neighbours'. All three now share dot-over-label;
  confirmed level to the pixel at all five widths, with 0, 2 and 10 images.
- v1.37.0 — switching stored images back on reopened the picker every
  time. It now opens only when there is nothing to show; confirmed with 2
  stored images and at 10 of 10.

**Found, not yet fixed**
- **+ ADD IMAGE is correctly worded and placed, but a third the weight of
  IMAGES.** It sits in the thumbnail row at thumbnail height, while IMAGES
  is the larger, gold, top-left control. Every review click-through found it
  once looking at the thumbnails; the residual risk is a click made from
  habit without looking, which can still land on IMAGES and switch images
  off. Not blocking — one click reverses it, and the "Images are off"
  caption explains what happened. (Rule 9.) *Candidate rule, pending the
  owner: a relocated action needs comparable visual weight to the control
  it replaces, not just the right words.*

**Checked and clear**
- The default Timer tile is a complete plain 5-minute countdown; it exported
  cleanly in about 10 seconds without touching Background.
- Closing the panel having picked nothing returns + ADD IMAGE to plain.
- Clicking a gold + ADD IMAGE switches images off, and clicking again brings
  back the same images.
- Images → GREEN SCREEN → TRANSPARENT → images keeps the exact image set,
  at 1440px and 768px.
- The 10-image cap disables "+" (tooltip: "A timer can use up to 10
  background images."), never + ADD IMAGE, which still switches images off
  at 10 of 10.
- "Images are off — plain dark background. Click + ADD IMAGE to bring them
  back." earns its place: it appears only while stored images are switched
  off, names the cause and the fix, and keeps the rule 9 surprise from being
  a dead end.
- Deleting from the stored library asks first; cancelling changes nothing;
  confirming removes it from the library and from this timer's set.
- CLOCK mode changes nothing in the Background group, including an open
  picker.
- With no images, IMAGES reads as the place to add a picture: it goes gold
  and opens the upload panel at once.
- IMAGES and + ADD IMAGE, two controls about images, differ enough in shape
  and position that no walked journey confused them.
- GREEN SCREEN's and TRANSPARENT's own click-twice journeys are clean.
- DIM and Blur show with at least one image; SECONDS PER IMAGE with two or
  more.

### Transparent — STANDARD or PRORES

**Operator's question:** "Which one do I click?" Answer it directly.

| | STANDARD (default) | PRORES |
|---|---|---|
| **Pick it when** | Editing in CapCut or another editor | Putting the file **straight** onto a ProPresenter layer |
| **Quality** | Pixel-perfect (lossless) | Visually identical (very slightly lossy) |
| **5-min countdown** | ~180 MB | ~530 MB |
| **ProPresenter** | **Not tested** — say so | Documented as supported |
| **Tech line** | `.mov — QuickTime Animation (RLE), argb, lossless` | `.mov — Apple ProRes 4444, yuva444p12le` |

- **For a timer going straight on screen, neither** — leave TRANSPARENT off.
  The hint says so: the normal export is 1.5 MB instead of 180 MB.
- Why PRORES exists: drop it on a ProPresenter layer with the church's own
  video underneath — it shows through, no editing, no keying.
- WebM was tried and dropped: it imports into CapCut as a solid white box.

**Found and fixed**
- v1.34.0 — copy described the options neutrally; owner asked three times
  which to pick. Rewritten to recommend.
- v1.34.0 — EXPORT button and preview caption still said MP4 while
  exporting .mov.

### Number format and milliseconds

ADVANCED → **Number format**. In countdown mode the shape is typed into
**FORMAT** (spec: `docs/specs/countdown-format.md`): `H`, `M`, `S`, and
`.000` for milliseconds. Empty means the usual automatic layout. The owner's
model: "I type what I want to see" — `M:SS.000` on 20 s is `0:20.000`, and
the leftmost unit stretches on its own (`M:SS` on 10 minutes is `10:00`).
The hint under the box always says what the timer **starts at**, so the
operator can see their typing was read the way they meant.

Clock mode hides FORMAT and keeps a plain **Show milliseconds** checkbox;
the clock's own 12/24-hour and seconds settings decide its shape. The
three options below appear only in countdown mode with a `.0` part typed.

| Option | Operator's model |
|---|---|
| FORMAT with `.000` | Adds milliseconds — renders at 30 fps, slower to export. `.0` / `.00` show fewer digits |
| Full-size milliseconds | `.000` as tall as the minutes and seconds; the whole timer shrinks 10–16% to fit |
| Hold at zero until the end | Shows `.000` without ticking until the last N seconds (default 60), then ticks — **seamless, nothing moves** |
| Smoother milliseconds (60 fps) | Smoother ticking; ~2× render time, ~1.5× file; **capped at 15:00** (15:00 itself allowed) |

- The owner's real use: a **15-minute countdown**, milliseconds held at zero
  until the last minute.
- 60 fps **only helps if the editor also exports at 60 fps** — a 30 fps
  CapCut export throws the frames away. The hint says so.

**Found and fixed**
- v1.35.0 — a hidden, emptied "hold at zero" seconds box blocked a plain
  timer's export. The check existed twice; fixing one copy still left
  Export greyed out. (Rule 4.)
- v1.35.0 — millis-only options looked active with milliseconds off.
  (Rule 3.)
- v1.35.0 — disabling them dimmed only the checkbox, so labels still read
  as live. (Rule 3.)
- v1.35.0 — caption said "30fps" on plain timers, which export at 15.
  (Rule 1.)
- v1.35.0 — "Renders at 30 fps" hint and preview caption did not change
  when 60 fps was ticked. (Rule 1.)
- v1.35.0 — the seconds box's red error stayed frozen after switching to
  clock mode. (Rule 7.)
- v1.35.0 — past 15:00 the 60 fps box disables and unticks itself, so the
  request can never carry 60 fps past the cap.
- Unreleased (after v1.40.0) — three checkboxes (Show milliseconds, Full-size,
  Fixed 00:00:00) were too many ways to describe one shape. The owner asked
  to type it instead; FORMAT replaced Show milliseconds and Fixed format,
  and the millis-only options now hide instead of sitting greyed out.
- Unreleased — with an invalid format the preview quietly fell back to the
  automatic layout, which reads as "my format was dropped". It now says
  "Fix the format to see the preview". (Rule 1.)

**Found, not yet fixed**
- At 1024 wide the FORMAT box sits well below the preview, so the volunteer
  types without seeing the result. The "Starts at …" hint under the box is
  the live feedback for now; a sticky preview is a later layout pass.

Rules confirmed by the review: a field that gates Export shows its error
directly under itself, in the same screenful as the disabled button; and a
hidden invalid field never blocks the mode it is hidden in (an invalid
format leaves Clock's Export enabled).

### Placing the numbers

STYLE → (CLASSIC only) drag the numbers on the preview, SIZE, RESET (spec:
`docs/specs/timer-position.md`). The owner's case: a Summit graphic with a
speech bubble that is obviously where the timer goes — "easy, that the user
can drag the timer UI into this box".

**Found and fixed** (scoped review, before release)
- Switching to RING/BAR made the controls vanish with no reason; a line
  now says placement is Classic-only and comes back.
- CENTRE also reset SIZE; renamed RESET.
- The hint now says the numbers are white, so a darker spot reads best.

- The owner: clicking an accent colour did nothing to the numbers on a
  classic countdown (it only ever coloured the warning) — fixed: a WHITE
  swatch (default, today's look) plus colour swatches that paint the
  numbers; with coloured numbers the warning is red.
- The owner: uploading an image dimmed it 45 % by itself — Dim now
  defaults to 0.

**Found, not yet fixed**
- The drag is discoverable only by the hint, a hover tooltip and the
  grab cursor over the numbers.

Rule confirmed: a control that disappears because of another choice
leaves a one-line reason where it was, and a label naming one effect
must not quietly change a second setting.

### Beat opener

ADVANCED → **Beat opener** (spec: `docs/specs/beat-opener.md`). The
owner's model, from a real conference-opener clip: the screen flashes white
and black on the song's beat, a note in the song's key pings on every
white→black cut, and the band comes in at 0:00 in time and in tune. The
volunteer types the song's **BPM** and picks its **KEY**; the band knows
both. 0:00 always lands on a beat (the grid counts back from zero).

- Digits show only on white beats, black on white. After 0:00 the hold is
  black and silent.
- Classic look only, no background, always 60 fps, with sound — the only
  export with an audio track.
- Ticking it switches off RING/BAR, the background, the accent and the
  warn colour; each says why **next to itself**, and **unticking gives the
  style and background back**.

**Found and fixed**
- Unreleased — first scoped review: RING/BAR greyed out with no reason
  near them; unticking silently lost RING and the background; the still
  white preview never said the video flashes; the hint didn't say where
  BPM/key come from or that major/minor doesn't matter; accent and warn
  colour stayed live while doing nothing; the hold hint promised 0:00 on
  screen. All fixed before release.

**Sound.** The owner listened and said the first built-in tone was
"monotone, very dry, not hype building", then that a long reverb made
each cut "blend in with the other beats". Their rule: **the same tone on
every cut, just a better tone — no build toward zero ("that screams
AI")**. The built-in tone is now a pad + soft bell with a short room
reverb; and **MY SOUND** lets the band upload its own pad or hit, played
as recorded on every cut, its note detected and checked against KEY.
- A mismatch between the sound's note and KEY is a warning, never a
  block: the volunteer may know better (a hit can be in a related note).
- Fixed before release (scoped review of MY SOUND): the mismatch warning
  now says the sound isn't re-tuned and which of the two to fix, and a
  match is confirmed ("Matches the song's key"); with MY SOUND the hint no
  longer claims "the note is the key's root"; the status says the sound
  *plays on every beat*; the duplicate "no sound yet" line is gone; notes
  are named both ways (G♯ / A♭), as the KEY list does.

Rule confirmed: when an option changes where a value comes from (your
own file instead of the built-in), every nearby hint that explains the
old source changes or hides with it.

**Waveform trimmer** (after v1.42.0; the owner: "like the Instagram audio
… you can scroll, and also you can trim the amount that plays"). The whole
sound is kept; a gold window picks the part that plays, capped at two
beats so what is selected is exactly what plays. ▶ PLAY previews it.
- Fixed before release (scoped review): the cap was silent — the edge
  stopped short of the mouse with no reason, and read as broken; a BPM
  rise shortened the window without a word; the saved sound wasn't
  selected after a reload; handles were ~5 px and a short window a 4 px
  sliver; "1.0 s" showed for a 0.96 s cap; no sign of what PLAY was
  playing; the status lagged the label while dragging; the empty
  waveform looked broken while loading; the note changing with the
  window was unexplained. All addressed: a "Longest part … two beats at
  N BPM" line that lights up at the cap, a "Shortened to …" note, MY
  SOUND preselected when a sound is stored, 12 px grab areas and grips,
  two-decimal times, a moving playhead, live status, "Loading your
  sound…", and "(detected from the part you've selected)".

- The owner, after testing: an uploaded sound from a previous session
  turning up was unwelcome. It now lasts one visit: cleared on app start,
  page load and every time the countdown is opened, and SOUND returns to
  BUILT-IN TONE (so the "preselect MY SOUND" fix above was dropped). An
  export already pressed keeps its sound.

- The owner, after v1.44.0, with a kick drum: "a couple of frames
  before the screen going black … and my actual sound". The window's left
  edge sat in the quiet before the kick, and playback starts at the edge —
  measured 150 ms late on every cut. The app now finds the hit inside the
  part and plays from it: measured 1.2 ms after each cut (a 1 ms pre-roll).
  A part already sounding at its start (a pad) is never moved.
- The owner: a long sound was "very very hard to select a small portion
  because there's no zoom" — ZOOM slider, wheel/pinch zoom around the
  pointer, and an overview strip to move around.

Rule confirmed: when a control clamps what the operator drags or types,
the screen says what the limit is and why, next to the control, before
they hit it. A silent clamp reads as a broken control.

**Found, not yet fixed**
- With a 16-minute timer and the opener on, the preview still draws
  16:00:000 as if valid; the error sits under the duration (Export is
  disabled), but nothing at the preview says so.
- There is no way to hear the ping before exporting.

Rule confirmed by the review: when a tick disables or hides other
controls, the reason sits next to those controls, and unticking gives
back whatever it overrode.

### Exporting a long render

- A 15-minute 60 fps transparent export takes **several minutes**. Operators
  may reopen the app wondering if it stalled.
- **Found and fixed**, v1.36.0 — reopening the app mid-render deleted the
  render in progress (and in-progress YouTube downloads), failing at the
  very last step.

---

## YouTube download tile

### The rushed path

Paste a link, choose MP4 or MP3, press DOWNLOAD.

- **Batch:** links separated by **commas or new lines** — both work the same.
- The finished screen must answer "is it done?" at a glance: **"All 9 are
  saved in your exports folder."**, not a lone filename.
- **DOWNLOAD ANOTHER** clears the box for the next one.

### Trimming a download (docs/specs/clip-trim.md)

The owner's case: a 15-minute video, and only one minute of it is needed.
After a single download, **TRIM THIS CLIP** opens a player and a gold
bar. The start and end times sit under the bar's handles.

- **Each time is shown once.** The first build had START / LENGTH / END
  boxes, SET HERE buttons and a summary sentence. The owner found it
  "too complicated" for a first-timer, because it showed every time two
  or three times. Now the start and end are gold text under the handles
  (click to type), and the length sits inside the gold part.
- The owner thinks in "from here, for this long" ("from the start, only
  five minutes"), so CLIP LENGTH 30 SEC / 1 MIN / 5 MIN stays.
- The gold box on the bar is the part that gets saved, and the player
  jumps to whichever edge is being dragged, so the cut point is visible.
- The original download is never changed; the copy is named with its
  times, e.g. `Song (2m30s to 3m30s).mp4`.
- The trim fields live inside the download form, whose button is
  DOWNLOAD ANOTHER. Enter in a trim field must not submit it.
- Batch downloads don't offer trimming (one file at a time keeps it
  simple). Open question: does the owner want to trim a file downloaded
  in an earlier session?
- A stale "done" message must clear as soon as a new edit starts that
  could be mistaken for it. (New rule, from the trimmer's review.)

**Found and fixed** (before the trimmer shipped, from its UX review)
- The panel opened on the whole video with a bright SAVE ready, which
  would have saved a copy identical to the download. It now reads
  "Nothing trimmed yet — this is the whole 7:00…" and SAVE waits.
- The previous trim's SAVED panel stayed under SAVE while the next clip
  was being set up. Any edit now clears it (the file stays in THIS
  SESSION).
- Dragging produced times like 2:03.5. It now lands on whole seconds.
- The time boxes repeated what the bar already showed (owner, from a
  screenshot). They were removed; see "Each time is shown once" above.
- Second review, of the simpler layout:
  - A short clip lost its only length label, which needs a wide gold
    part. It now sits beside the gold part.
  - The length buttons never showed which was set. The matching one now
    lights up.
  - "One minute from 2:00" was hard to find. The row now reads LENGTH
    FROM START, and the nudge says to set the start first.
  - A bad typed time stayed in the field. It now goes back to the last
    good time when you leave the field.
- New rule: a value the operator sets must be readable at every size.
  If its label doesn't fit inside the control, it moves outside. Preset
  buttons show which one is in effect.

### What the status line promises

"Downloader ready" is a promise that pressing DOWNLOAD will work. It must
mean **both** halves are present — yt-dlp AND the Deno JS runtime YouTube
has required since 2025 — because a volunteer reads it as "this is set
up". A part-install says so instead, and REMOVE stays visible whenever
there is anything on disk to delete, however broken.

**Found and fixed**
- v1.33.0 — the finished batch led with the last file's name, as though it
  were the only one, with "9 saved" small and dim beneath it.
- v1.33.0 — DOWNLOAD ANOTHER re-downloaded the whole list. (Rule 8.)
- v1.36.0 — reopening the app mid-download deleted the download in progress.
- v1.39.0 — **on Windows the downloader could never install.** Deno
  publishes its checksum as PowerShell `Get-FileHash` output for Windows
  assets and as `<hex>  <name>` everywhere else; only the second was
  understood, so every download ended in "The downloader's files did not
  verify". Reported from a real Windows machine on v1.37.0.
- v1.39.0 — the tile said **"Downloader ready"** directly above that
  failure, because readiness was judged on yt-dlp alone. It now needs
  both, and a half-install reads "The downloader is half set up — the next
  download finishes it." (Rules 1 and 8.)
- v1.39.0 — every download on Windows opened an **empty black console
  window** for its whole run, and closing it killed the download and
  reported it as a YouTube change. All three yt-dlp spawns now suppress
  it, as the renderer already did for ffmpeg.

- v1.50.0 — **MP4 downloads were often 360p**, though the hint promised
  "up to 1080p". The format sort preferred YouTube's muxed 360p file
  (it carries AAC audio) over the 1080p video stream. Two of the owner's
  four most recent downloads were 360p. Now the highest-resolution
  H.264 stream with stereo AAC is chosen. A real download came out
  1920x1080 H.264.
- v1.50.0 — **The status line showed a yt-dlp version weeks old**
  ("yt-dlp 2026.10.26") while the binary was 2026.12.06. The owner read
  it as "the downloader isn't updating". The update had worked. The
  app restarted for its own update between "yt-dlp updated" and "write
  the version down", and nothing looked again until the next day.
  The note is now rewritten whenever it is older than the binary. Until
  then the line shows no number rather than a wrong one. Rule: **a
  status line must never show a value it can tell is out of date.**
- v1.50.0 — **A download that failed for a reason we don't recognise
  told the volunteer to "try again tomorrow"**, waiting for the daily
  update. That is usually YouTube changing something a newer yt-dlp
  already handles. Now it updates yt-dlp on the spot (at most once
  per 10 minutes) and retries once.

**Found, not yet fixed**
- A GPU-encoder failure on Windows shows raw ffmpeg text rather than a
  sentence a volunteer can act on. Only reachable on Windows, only when
  the hardware probe passes and the real encode then fails.

---

## Spinner tile

### Format with AI

The owner's case: paste "like 150 names of people" in any shape — all on
one line, commas, some new lines — and get one entry per line (spec:
`docs/specs/spinner-format.md`). The operator's model: "tidy my list",
not "rewrite it", so the server drops anything the AI returns that isn't
in the pasted text, and UNDO puts the paste back until the box is edited.
More than 100 entries all come back, with a "remove N" message; the
wheel's own limit still blocks Export. The button's tooltip says the text
goes to OpenRouter, because it is often people's names.

**Found and fixed** (UX check, before release)
- Named FORMAT WITH AI beside FILL WITH AI, the two read as the same job —
  renamed ✦ TIDY MY LIST.
- A successful tidy was styled red, reading as a failure — now neutral
  (amber only when over 100).
- The OpenRouter disclosure was tooltip-only — the "Tidying" status now
  says it on screen.
- "Put your text back as it was." read as an instruction — now "Undone —
  your text is back as you pasted it."
- The no-key message pointed at "the AI panel" — now says to click FILL
  WITH AI and paste the key there.
- The owner, testing it: "it isn't clear if I'm doing fill with AI or tidy
  my list" — both buttons were gold-outlined. Now both rest neutral; FILL
  WITH AI is a toggle that goes solid gold only while its panel is open,
  TIDY MY LIST is a plain one-click button, and its result line sits
  under the entries box instead of above the Fill panel.
- The owner pasted 300 names: "it still says tidying but there's no
  cancel button ... I stopped waiting after three minutes." One request
  had gone to a low-tier reasoning model that thought through all 12,000
  tokens and answered nothing, then fell back to the queued free pool
  (90 s each). Now the list goes out in ~60-name pieces side by side, on
  the paid auto router's own pick: 300 names in about 15 s. While it
  waits the button shows a spinner, the status counts seconds, and
  CANCEL (or a 150 s cap) gives the text back untouched. Same spinner and
  CANCEL on FILL WITH AI's GENERATE.
- In that test 72 of 300 "Sophie Hassan 0"-style entries came back
  without their numbers and the letters-only guard let it through. Digits
  are now checked too (list numbering like "1." excepted), and a piece
  that fails gets a second try on auto before the whole tidy is refused.
- The owner asked to see which model did it: the result line ends
  "Model: openai/gpt-6-luna." (several, comma-separated, if the pieces
  went to different ones).

### Cinematic zoom

A spinner toggle for the 300-name youth conference (spec:
`docs/specs/spinner-zoom.md`). The owner's picture: the camera pushes in
on the arrow until about ten names fill the big screen, the rim still
curving across the top "so it still looks like a circle", the big arrow
in shot "as to where it's going to land", and the last names ticking
past slowly "to really build hype". On landing every other slice sinks
into shadow and the WINNER card fades in.

**Found and fixed** (unreleased, before v1.46.0)
- First cut zoomed to 12x on the label ring: names readable, but the rim
  and arrow had left the shot and it read as stripes, not a wheel. Now
  ~10 names at the rim (≈21x for 300), names hang from the rim below
  the arrow tip, the arrow grows to 3.5x, and the spin's tail is longer
  (quartic) with the arrow flicking at each name.
- The WINNER card sat on the start of the winner's name — names now end
  above it, and the losing slices dim so the winner reads first.
- The owner: "Why does it first zoom towards the middle and then move
  up? That looks a bit weird." The camera's pan lagged its zoom. Now one
  straight push-in on the arrow: the rim's top glides down to the middle
  of the screen, the wheel fills the bottom half, the big arrow the top
  half, and the WINNER card goes above the arrow.
- The owner wanted the zoom as its own time: "a spin, but then ... slowly
  zoom in, but then have some suspense build while it's ticking over
  each of the names." A ZOOM seconds field (default 6) now follows SPIN
  in the timeline: push-in first, then about five names crawl past.

**Found and fixed** (scoped UX check of the round above, unreleased)
- With zoom ticked the 4-field Timing row and timing bar overflowed the
  left panel by ~27 px at 1024 — the fields now share the width (checked
  at 1024, 900, 768).
- The hint's "Set how long under ZOOM" showed while the ZOOM field was
  hidden — that sentence now appears only when ticked. Rule for every
  screen: a hint must not describe a control that isn't visible in the
  current state.
- TIDY / GENERATE busy state: the dim status and CANCEL were easy to
  miss — the status is bright while waiting, CANCEL is gold, and past
  10 s it adds "Still working — a long list can take 30 seconds."
- ZOOM seconds out of range (50, 1) weren't clamped and Total video
  disagreed with the field — it snaps into 2–30 on leaving the field,
  with a flash.
- At 768, FILL WITH AI wrapped alone below TIDY MY LIST — the pair is
  one group now and wraps together.

### Fill with AI

The operator's model: "type what I need, get a list, quickly." They paste
an OpenRouter key once and never think about models. The default is
`openrouter/auto` on its low cost tier (a fraction of a cent per fill); a
key with no credit falls back to `openrouter/free` by itself, so "no
credit" is never an error they see.

**Found and fixed**
- Unreleased (after v1.40.0) — the free-model default was slow (queues,
  long reasoning). The owner asked for auto or a small model; auto on its
  low tier is now the default.
- Unreleased — the key note said "free OpenRouter API key" next to a hint
  about a fraction of a cent per fill. It now says the key is free to
  create, and that Fill with AI still works with no credit.

## QR tile

The operator's model (spec: `docs/specs/qr-card.md`): "a QR code on a
card that I put somewhere on the screen." The card is one unit — heading,
code, caption inside one white border — that is dragged on the preview
and resized by its corners. Two separate choices: how the code looks
(SQUARES / DOTS / ROUNDED) and what is behind the card (DARK / LIGHT /
IMAGE). Their own image is finished artwork, possibly with a gap made
for the code, so it is not darkened unless they move Dim.

**Found and fixed** (unreleased, after v1.46.0)
- The owner: "when I click light, this is more of a background because it
  makes the whole screen white. And dots is a QR code style." LIGHT sat
  in the Style control beside CARD and DOTS — it is now a Background,
  and the styles are only about the code.
- The heading floated above the card and the caption below it, on the
  background, where a photo swallowed them ("I want the text to be inside
  the white border ... one contained unit"). Both are inside the card
  now; with no text the card shrinks to the code.
- Position was nine fixed spots. The card is now dragged anywhere on the
  preview (always wholly on screen) and resized by a corner or the SIZE
  slider; the grid stays as nine quick snaps.
- A background image was always darkened 48 %. Now a Dim slider, 0 by
  default ("it could be that I made a screen with the hole for a QR code").
- UX check: the preview scrolled away while using the grid and SIZE
  slider — it is sticky beside the form now.
- UX check: SIZE quietly snapped from 200 % to 131 % and read as broken —
  a line under it says "That's the biggest that fits on screen." (or the
  smallest a phone can still scan).
- UX check: resizing scaled about the centre, moving the corner you
  weren't holding — the opposite corner is pinned now.
- UX check: a card dragged into a corner lit no grid cell — a card
  sitting at a snap lights it.
- UX check: grey "SCAN TO GIVE" placeholder read as a real heading on an
  empty card — placeholders now start "e.g.".
- UX check: Dim was live with no image chosen — disabled until one is.

**Found and fixed** (unreleased, after v1.47.0)
- The owner chose a photo before typing a link and saw an empty preview
  pane — the preview now shows the background on its own until there is
  a code to draw.
- With no heading or caption the padded white card looked heavy — it is
  now just the code's own quiet zone with tighter corners.
- Their 3:2 photo lost its bottom line ("FAITH FUN CONNECTION") to the
  fill-the-screen crop — a FILL / FIT choice under the image; FIT shows
  the whole image with a blur of itself in the bars, not black.

**Found, not yet fixed**
- While a corner is dragged, the dashed box leads and the card catches
  up a moment later (each step is a real render).
- A long caption on the smallest card is too small to read from a seat.

Rules for every screen, from this round: when a control is clamped to a
limit, say why in plain words next to it; the preview stays visible while
the controls that change it are used; a placeholder never reads as a
real value.

## Scoreboard tile

Two ways in (spec: `docs/specs/scoreboard-make.md`): **Start from your
points screen** (upload an image whose numbers become editable — the OCR
board) and **Make a scoreboard** (type team names and scores, pick a look:
BARS, CARDS or PODIUM). The operator's model for Make: "the same teams
every week, new scores" — the form is remembered, so next week is typing
four numbers.

**Found and fixed** (unreleased, after v1.47.0; scoped UX check)
- A bad score was reported only in the error panel under EXPORT, ~500 px
  below the field and off screen, while the preview silently kept the old
  picture. The message now sits under the team rows, names the team the
  way it was typed ("Lions's score …"), and the preview dims with "Fix the
  team above to update the preview".
- The preview scrolled away while choosing Look and Background — sticky
  beside the form now.
- Cycling a colour could give two teams the same colour, so two bars were
  indistinguishable — the cycle skips colours already in use.
- The done panel appeared far from EXPORT and could be off screen — it
  scrolls into view.
- A tab pasted into a team name drew as a box glyph — whitespace runs
  become one space.

**Found, not yet fixed**
- The done panel names the file but not the folder (shared with every
  tile).

Rule for every screen, from this round: a form error appears beside the
control that caused it and names things the way the operator sees them;
a live preview that stops updating because of an error says so.

## How to use and update this file

1. **Before** changing a screen: read its section and the rules above.
2. **After** a change: add to "Found and fixed" with the version, move
   anything resolved out of "Found, not yet fixed", and record the answer to
   any open question.
3. When the owner reports a confusion, add it here **even before fixing it**,
   under "Found, not yet fixed", so it is never lost between sessions.
