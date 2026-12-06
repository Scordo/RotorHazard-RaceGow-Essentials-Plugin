# RaceGOW Essentials – Design

Date: 2026-12-06
Status: approved 2026-12-06

## Intent

RaceGOW runs about two weeks per track. A pilot trains alone on several days
and wants the best consecutive laps over the whole period. Nobody stands at the
timer. This plugin gives that solo pilot what they need:

1. **Media control actions:** control the race and correct false laps with the
   media buttons of a Bluetooth headset (tap, double tap, ...) without putting
   the radio down.
2. **Consecutive record callout:** after every lap, a spoken message when the
   pilot has beaten their best consecutive time for this track.

The headset is paired with the device that has the RotorHazard **Run** page open,
not with the server. Detection happens in that browser.

The pilot creates a **new RotorHazard event for each RaceGOW track**. "This
track" therefore means "the current event".

## Goals

### Media control actions

- Six actions:
  1. **Start race**: only when no race is running
  2. **Stop race**: only while a race is running
  3. **Start/stop race**: one command; starts the race when none is running,
     stops it while one is running
  4. **Ignore last lap**: only while a race is running
  5. **Undo ignore last lap**: only while a race is running
  6. **Announce standings**: only while a race is running
- Each action can be bound to a media command with a **"Detect"** button
  ("Erkennen"): press it, do the gesture on the headset, then save.
- Every action ends with a **spoken confirmation**, including refusals
  ("No race running", "No lap to ignore").
- The mechanism is generic, so new actions can be added later without changes
  to detection or storage.

### Consecutive record callout

- After every counted lap of the running race, check whether the best
  consecutive time of the current race beats the best consecutive time of all
  saved races of the current event.
- If it does, announce: "New consecutive record: 32.23 seconds".
- The number of laps comes from RotorHazard's own setting `consecutivesCount`
  (default 3), so the callout matches the leaderboard.

### Languages

- All texts of the plugin (spoken texts, panel, settings) exist in **English
  and German**. English is the fallback.
- The language follows RotorHazard's language setting: German when it is `de`,
  English for every other language.

## Non-goals

- More than one pilot. The plugin works on the one seat that has a pilot in the
  current heat.
- Detecting at the server (Bluetooth on the Pi).
- Telling apart which device sent a command: the browser only sees the media
  command, not its source.
- Records across events, or uploading results to RaceGOW.

## Anti-goals

- An action fires by accident and nobody notices. That is why every action is
  confirmed by voice.
- The plugin depends on RotorHazard internals (frontend socket messages) that
  can change. Actions go only through the RHAPI.
- The record callout claims a record that the leaderboard doesn't show.

## Constraints (technical facts)

- The browser does not get the raw gestures. It gets the media commands the
  headset sends: `play`, `pause`, `nexttrack`, `previoustrack`, and on some
  models `seekforward`/`seekbackward`/`stop`. How a gesture maps to a command is
  decided by the headset (often configurable in its app). Usually 2–4 gestures
  can be told apart, which limits how many actions can be bound.
- Media Session commands reach the page only while it plays audio. The plugin
  plays a silent audio loop while "headset mode" is on. Turning it on needs a
  user click (autoplay rule).
- `play` and `pause` alternate: after either one the plugin sets the playback
  state back to "playing", so the next gesture arrives the same way.
- Media keys on a keyboard send the same commands and also trigger actions.
  This is accepted and documented.
- Reliability on iOS and with a locked screen varies by browser. It is
  documented, not worked around.
- RotorHazard already computes consecutive laps (`Results.py`, option
  `consecutivesCount`). Saved event results are available through
  `rhapi.eventresults.results`.

## Approaches

- **A) Script on the Run page, actions run in the plugin on the server** –
  **chosen.** The plugin injects JS into the Run page
  (`rhapi.ui.register_script('run', ...)`). The browser detects the command and
  sends a socket message. The plugin checks the race state and runs the action
  through the RHAPI. The confirmation text goes back only to that browser.
  Logic sits in one place on the stable plugin API, and only the pilot hears
  the confirmation.
- **B) Same as A, on its own plugin page** – not chosen: the pilot would lose
  the laps and timer of the Run page, and it needs more custom HTML.
- **C) Everything in the browser over the Run page's existing socket messages**
  – not chosen: it depends on internal messages, and undo or standings would
  have to rebuild lap state in the browser.

For the record callout:

- **Record from RotorHazard's saved results of the current event** – **chosen.**
  Always matches the leaderboard, and a new event per track starts fresh with
  no reset button needed.
- **Record stored by the plugin, with a reset button** – not chosen: could
  drift from the results (e.g. a record race that was discarded), and needs a
  manual reset that the new-event-per-track workflow makes unnecessary.

## Decided by the user

- Requires **RotorHazard 4.6 or later, pre-releases included**. The plugin
  uses `race.laps_replace` (RHAPI 1.8) and `ui.register_script` (RHAPI 1.12),
  which are not in 4.5.x.
- Community plugin in its own repo, installable through the Community Plugins
  section (needs `manifest.json` following the community plugin rules).
- Name: **RaceGOW Essentials** (renamed from "Media Control Actions").
- Approach A.
- The six actions above. Every action is confirmed by voice.
- English and German texts, English as fallback.
- Detection mode: per action a "Detect" button, then save.
- Consecutive record callout after every lap, compared over the whole track
  period. One event per RaceGOW track.

## Design

### Browser (JS injected into the Run page)

- A panel "RaceGOW Essentials" with:
  - a switch **"Headset mode on/off"**, which starts or stops the silent audio
    loop and registers the Media Session action handlers;
  - one row per action: the bound command (or "none"), buttons **Detect**,
    **Save**, **Clear**.
- **Detect:** the next incoming media command is shown in the row and not run
  as an action. **Save** stores it. A command already bound to another action
  is refused with a message, so one command never runs two actions.
- The bindings are stored in the browser's `localStorage`, because they belong
  to the device and its headset, not to the server.
- In normal operation a bound command sends the socket message
  `rge_action` with `{action: "<id>"}` to the server.
- The confirmation text that comes back is spoken through RotorHazard's own
  `speak()` (`static/rotorhazard.js`), so the voice and volume settings of the
  Run page apply.
- The actions come from the server (id + label), so new actions need no change
  to the JS.

### Server (plugin)

- Listens with `rhapi.ui.socket_listen('rge_action', handler,
  requires_auth=True)`. The Run page is an admin page, so the user is already
  logged in.
- Actions are kept in a registry: id, label, allowed race states, function.
  The function returns the text to speak.
- **Seat:** the only seat with a pilot in the current heat. With none or more
  than one, the action is refused with a spoken message.
- **Start race:** `rhapi.race.stage()`. The normal staging tones follow.
- **Stop race:** `rhapi.race.stop()`, without saving. Saving or discarding is
  done in the UI as usual.
- **Start/stop race:** stop when the race is staging or running, start when
  it is ready; with a stopped, unsaved race it refuses like Start race.
- **Ignore last lap:** marks the last not-deleted lap of the seat as `deleted`
  through `rhapi.race.laps_replace()`. The holeshot (lap 0) is never ignored.
  The lap's timestamp is pushed on a per-race undo stack.
- **Undo ignore last lap:** takes the newest entry off the stack and clears
  `deleted` on that lap again. It only restores laps this plugin ignored. The
  stack is cleared at race start.
- **Announce standings:** lap count, last lap time, best lap time, and for
  timed formats the time remaining.
- Wrong race state → refusal with a spoken message, nothing is changed.

### Consecutive record callout (server)

- On the event `RACE_LAP_RECORDED` for the pilot's seat: read the pilot's best
  consecutive time of the running race from RotorHazard's own current race
  results (`rhapi.race.results`, `by_consecutives`), so the value is exactly
  what the leaderboard shows. It counts only once it covers
  `consecutivesCount` laps.
- Compare it with the best consecutive time of that pilot in the saved results
  of the current event. With no saved result yet, the first complete window
  counts as a record.
- Announce only when the current race's best window improves on both the event
  best and the last value already announced in this race. So one race can
  produce several records in a row, but the same value is never announced
  twice.
- An ignored lap can make the current best worse. That is not announced; the
  "last announced" value is recalculated from the remaining laps.
- Text: "New consecutive record: 32.23 seconds" (time to two decimals).
- A plugin setting (checkbox) turns the callout on or off. Default: on.

### General

- RotorHazard has no way for a plugin to add to its `language.json`, so the
  plugin ships its own English/German texts. The language is read from
  RotorHazard's setting `UI.currentLanguage` (`de` → German, else English).
  The panel texts are sent to the browser together with the action list.
  Labels in the settings panel are set at server start, so they change
  language after a restart.

## Calls made by Claude (please check)

- Stop does **not** need an extra confirming gesture. It relies on the voice
  confirmation and on the pilot binding stop to a gesture that is hard to make
  by accident.
- Stop does **not** save the race.
- Undo restores only laps the plugin itself ignored, newest first, and only
  within the current race.
- Content of "Announce standings" as listed above.
- Action confirmations are sent only to the browser that sent the command.
  The record callout is not tied to a command, so it goes to all connected
  browsers (`rhapi.ui.message_speak`), like RotorHazard's own callouts.
- Record callout on/off setting, default on.
- Spelling "RaceGOW" and plugin id `racegow_essentials`. Work folder:
  `C:\P\Claude\RotorHazard\RaceGOW Essentials`.

## Left to the builder

- How exactly the reply reaches only the sending browser (client context of
  `socket_listen` or a direct emit to the sender).
- Reading the pilot's best consecutive time from the event results structure.
- Layout details of the panel.
- Plugin repo layout, `manifest.json` contents, README in English with a short
  guide for pairing and detection.
- Tests for the server-side logic (seat detection, ignore/undo, state checks,
  consecutive window and record decision) with mocked RHAPI.
