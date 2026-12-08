# Consecutive Record Display Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Show the event's best consecutive time below the headset icon on the Run page, updated live.

**Architecture:** `RaceGowPlugin` builds the display text from the same `_times()` values the callout uses
and broadcasts `rge_record {text}` when it changes; the Run page script puts the text below the icon.

**Tech Stack:** Python (RHAPI, `unittest`), jQuery on the Run page.

**Spec:** `docs/superpowers/specs/2026-12-08-record-display-design.md`

## Global Constraints

- Public RHAPI only, `required_rhapi_version` 1.13 (`ui.socket_broadcast` is in it).
- Every user-facing string via `Texts.tr()` with a German entry in `GERMAN`.
- Text into the DOM with `.text()`; no new libraries.
- `plugin.py` stays importable without RotorHazard.

## Review Focus

- Heat with no or several pilots: display text empty, no exception.
- `eventresults.results` is `None`: current race value still shown.
- Option `rge_show_record` off: broadcast `{'text': ''}`-equivalent hidden state, even with a record.
- Text unchanged across laps: no repeated broadcast.
- Record callout off: display still updates.

---

### Task 1: Server side

**Files:**
- Modify: `custom_plugins/racegow_essentials/plugin.py`, `__init__.py`, `texts.py`
- Modify: `tests/fake_rhapi.py` (add `socket_broadcast` recording to `FakeUI.broadcast`)
- Test: `tests/test_plugin.py`, `tests/test_texts.py`

**Interfaces:**
- Produces socket message `rge_record` with `{'text': str, 'show': bool}` (text `''` when no value).
- `rge_actions` reply additionally carries `'record': {'text', 'show'}`.
- `RaceGowPlugin.record_display() -> dict`, `RaceGowPlugin.on_record_refresh(args=None)` (broadcast if changed),
  `RaceGowPlugin.on_option_set(args)` (broadcast always when option is `rge_show_record` or `consecutivesCount`).
- Option `rge_show_record`, default `'1'`; text `'{} laps: {} s'` → `'{} Runden: {} s'`;
  option label `'Show consecutive record on Run page'`.

- [ ] Tests: display text from better value (31000 current vs 32000 event → `'3 laps: 31.00 s'`), German text,
      event value when race empty, empty when no single pilot, show False by option, broadcast on lap only
      when changed, broadcast even with callout off, laps-changed lowering record, option set broadcasts,
      actions_get carries record. Run, see them fail.
- [ ] Implement; register handlers in `__init__.py` for RACE_STAGE (existing), LAP_RECORDED (existing),
      the four lap-change events (existing), LAPS_CLEAR, HEAT_SET, OPTION_SET; register the option.
- [ ] `python -m unittest discover -s tests -t . -v` passes.

### Task 2: Run page and docs

**Files:**
- Modify: `custom_plugins/racegow_essentials/static/racegow_essentials.js`, `README.md`

- [ ] `$wrap` becomes a centred column: `$btn`, then `<div id="rge-record">` (centred text, white,
      text-shadow like the button). `show_icon` toggles `$btn` only; `#rge-record` toggled by `show && text`;
      `$wrap` hidden when both are hidden. Handle `rge_record` and `msg.record` from `rge_actions`.
- [ ] `node --check` passes; README describes display and option.
- [ ] Manual: restart server, check display on `/run` (record after simulated laps).
