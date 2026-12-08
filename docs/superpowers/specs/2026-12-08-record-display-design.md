# Consecutive record display on the Run page – design

Short design (small change). Approved by the developer on 2026-12-08.

## Intent

The pilot sees the time to beat at a glance: below the round headset icon on the Run page, horizontally
centred, the plugin shows the best consecutive time of the current event, the same value the record
callout announces. It updates as soon as a new record is detected.

## Behaviour

- Text: `{count} laps: {seconds} s` (German `{count} Runden: {seconds} s`), e.g. `3 laps: 45.23 s`.
  `count` is RotorHazard's `consecutivesCount`, `seconds` formatted like the callout (`format_seconds`).
- Value: the better of the current race and the event's saved races, both read through
  `best_consecutive` (RotorHazard's own values, no own calculation). So it is shown from page load on.
- Empty (hidden text) when there is no value, no pilot, or not exactly one pilot in the heat.
- Updates are broadcast to all browsers when the value changes: after a recorded lap, after lap
  changes (replace, delete, restore, insert; a record can disappear), on race stage, laps clear
  (after save and discard), heat change, results cache ready (after saving, the event results are rebuilt
  only after laps clear), and option change (`consecutivesCount` or the new option).
- A newly opened Run page gets the current value with the `rge_actions_get` reply.
- Independent of the headset icon: it stays visible when the icon is hidden.
- Independent of the record callout option: it updates even when the callout is off.
- New Settings option `rge_show_record` "Show consecutive record on Run page", default on.
- Addition (2026-12-08): when the shown time comes from a saved race (event value, also on a tie with the
  current race), the time is a link to the Marshal page, `/marshal?heat=&round=&pilot=&lap=&count=`, built
  like RotorHazard's Results page from the leaderboard's `consecutives_source` (lap = crossing index: offset 1
  for a holeshot start, 0 for start behavior 1). Opens in a new tab so headset mode keeps running. Without
  lap range or race in the event results it links to the race only; without heat/round there is no link.
  The payload becomes `{label, time, url, show}`.

## Approaches

1. **Server sends the finished text (chosen).** The server already computes both values for the callout;
   it formats the text with `Texts.tr()` and broadcasts `rge_record {text}`. The browser only puts the
   text into the DOM. One source of truth, the same as the callout.
2. Browser computes from RotorHazard's own leaderboard socket messages: would duplicate the
   current-race/event comparison in JS and could drift from the callout. Rejected.
3. Send raw values (ms, count) and format in JS: needs formatting and translation in two places for no gain.

## Builder's calls

- Broadcast only when the text changes (keeps lap-by-lap traffic low); option changes always broadcast.
- Layout: the existing centred wrapper becomes a column (icon, then text); the icon option hides only the
  button, the wrapper is hidden only when both are off.
