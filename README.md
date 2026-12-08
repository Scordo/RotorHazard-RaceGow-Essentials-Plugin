# RaceGOW Essentials

A RotorHazard plugin for the Run page. It lets a pilot control a race with the buttons of a Bluetooth headset and hear short spoken replies on their own device. It also announces new consecutive-lap records and shows the current record below a headset icon with the state of media control, and adds a Stop and discard button.

It is meant for RaceGOW tracks, where one pilot flies alone.

## Requirements

- RotorHazard 4.6 or later (pre-releases included), RHAPI 1.13.
- A browser on the pilot's device that supports media keys (Media Session). The Run page has to be open on that device.

## Installation

- Install it from Community Plugins in RotorHazard, or
- copy the folder `custom_plugins/racegow_essentials` into the `plugins` folder of your RotorHazard data folder, then restart the server.

Use one event per RaceGOW track.

## What you see on the Run page

- **Headset icon** between the timer and the race buttons: a round headphone icon with a small remote control. Red and crossed out means media control is off, green means it is on. Click it to switch. It can be hidden in the Settings (see below).
- **Consecutive record** below the headset icon, centred, e.g. `3 laps: 45.23 s`: the same time the record callout announces (see below). It updates on all connected browsers as soon as a new record is detected, and also when laps are deleted, a race is discarded or the heat changes. When the time comes from a saved race, it links to that race on the Marshal page (in a new tab, so headset mode keeps running), with the laps of the record marked; this needs a RotorHazard version whose Marshal page accepts links (otherwise it just opens the Marshal page). It stays visible when the headset icon is hidden, and it is empty when the heat has not exactly one pilot or there is no time yet.
- **Stop and discard** (German: Stoppen und verwerfen), a button between Save and Discard. It is active while a race is running or staging. After the same confirmation as Discard Laps it stops the race and then discards its laps. Cancelling the confirmation leaves the race running.
- **RaceGOW Essentials panel** (collapsed by default): the checkbox **Media control: Enable** (same switch as the icon) and the **Action assignments**. Everything in this panel applies to this device only.

## Using the headset

1. Pair the headset with the device that shows the Run page.
2. Open the **RaceGOW Essentials** panel on the Run page.
3. Switch media control on: tick **Media control: Enable** or click the headset icon. This needs a click after every page load, because browsers only allow audio after a click.
4. Under **Action assignments**, click **Detect** for an action, press the wanted button on the headset, then click **Save**. **Clear** removes the binding. A command that is already bound to another action is refused. Detect only receives commands while media control is on. Play and pause count as one command.

Headsets usually send single tap = play/pause, double tap = next track, triple tap = previous track. This depends on the model.

Bindings are stored per browser, not on the server.

## Settings

In the Settings page, panel **RaceGOW Essentials**:

- **Announce new consecutive record** – on by default, see below.
- **Show consecutive record on Run page** – on by default. Turn it off to hide the record below the headset icon; it takes effect right away.
- **Show headset icon on Run page** – on by default. Turn it off to hide the icon; it takes effect when the Run page is loaded again. The checkbox in the panel on the Run page keeps working.

## Actions

| Action | When it works |
| --- | --- |
| Start race | Only when no race is running. After a stopped race with laps it refuses until the race is saved or discarded; an empty stopped race is simply restarted |
| Stop race | While a race is running or staging |
| Start/stop race | Starts the race when ready, stops it when running or staging. After a stopped race with laps it refuses until the race is saved or discarded; an empty stopped race is simply restarted |
| Ignore last lap | Only while a race is running |
| Undo ignore last lap | Only while a race is running |
| Announce standings | Only while a race is running |

- Ignore last lap never ignores the holeshot.
- Undo restores only laps that the plugin ignored, newest first, in the current race.
- Announce standings speaks the lap count, last and best lap, and the remaining time if the race format has a time limit.
- Every action is confirmed by voice on the pilot's device only.
- If RotorHazard refuses to stage the race, the reply is "Race could not be started".
- Start race, Stop race and Start/stop race work with any number of pilots. Ignore last lap, Undo ignore last lap, Announce standings and the record callout need exactly one pilot in the current heat.

## New consecutive record

When a pilot beats their consecutive-lap record, the new time is announced. The callout is spoken on all connected browsers. The number of laps is taken from RotorHazard's consecutive-laps setting. The plugin uses RotorHazard's own values and does not calculate anything itself: the current race is taken from the race results, and the record to beat is the best consecutive time of the pilot over the whole event (all saved races), as shown in the event totals on the Results page. So ignored or deleted laps, short laps and the start crossing are treated exactly as RotorHazard treats them, including its minimum-lap behavior.

The callout can be turned off with **Announce new consecutive record** in the Settings.

## Limitations

- The Run page must stay open on the device with the headset. Locked screens and iOS may stop media keys from reaching the page.
- Keyboard media keys trigger the same bindings.
- Stop and discard shows the same confirmation as Discard Laps. If RotorHazard closes that confirmation because the state changed meanwhile, click the button again.
- Ignore last lap, Undo, Announce standings and the record callout work for exactly one pilot in a heat.
- Ignoring or undoing a lap rewrites the seat's lap list the same way the Marshal page does: laps RotorHazard had hidden as invalid can then show up as deleted laps, and per-lap peak RSSI is not kept for that seat.
- Replies use the Run page's voice settings. There is no sound if the voice volume is 0, before the page was clicked once, or when another RotorHazard tab on the same device owns the audio.
- Practice mode (no heat) is not supported for the lap actions. In formats where the first crossing already counts as lap 1, announced lap numbers are one lower and the first lap cannot be ignored.
- Not tested with specific headset models.

## Languages

English and German. The plugin uses German when RotorHazard's language is German, otherwise English. The label of the setting changes language after a server restart.

## License

MIT – see [LICENSE](LICENSE).

## AI note

AI tools were used to prepare this plugin.
