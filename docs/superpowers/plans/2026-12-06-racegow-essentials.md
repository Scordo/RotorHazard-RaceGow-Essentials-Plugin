# RaceGOW Essentials Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A RotorHazard community plugin for solo RaceGOW pilots, in English and German: headset media buttons trigger race actions (start, stop, start/stop, ignore/undo last lap, announce standings) with spoken confirmation, and a spoken callout on every new consecutive-laps record of the current event.

**Architecture:** Pure Python logic modules (`laps.py`, `records.py`, `texts.py`, `actions.py`) that only talk to an `rhapi` object, so they are unit-tested with a fake RHAPI. `__init__.py` wires them into RotorHazard (socket handlers, events, option, blueprint for the JS). One JS file, injected into the Run page with `rhapi.ui.register_script('run', ...)`, does Media Session detection, bindings in `localStorage`, and speaks replies with RotorHazard's own `speak()`.

**Tech Stack:** Python 3 (RotorHazard plugin API, RHAPI ≥ 1.12), `unittest`, Flask Blueprint for static files, plain JS + jQuery (already on the page), Media Session API.

**Spec:** `docs/superpowers/specs/2026-12-06-racegow-essentials-design.md`

## Global Constraints

- Requires RotorHazard 4.6 or later, pre-releases included: `manifest.json` `"required_rhapi_version": "1.12"`.
- Plugin id / folder / text domain: `racegow_essentials`. Display name: `RaceGOW Essentials`.
- Repo layout of a community plugin: plugin code in `custom_plugins/racegow_essentials/`.
- Only the public RHAPI is used. No imports of RotorHazard internals in `laps.py`, `records.py`, `texts.py`, `actions.py`, `plugin.py`; RotorHazard imports (`eventmanager`, `RHUI`, `flask`) only inside `initialize()` in `__init__.py`, so tests can import the package without RotorHazard.
- Race status values are mirrored locally in `actions.py` (RotorHazard's `RHRace.RaceStatus`): `READY = 0`, `RACING = 1`, `DONE = 2`, `STAGING = 3`.
- Every user-facing string goes through the plugin's own `Texts.tr()` (Task 3), not `rhapi.__()`: RotorHazard offers no way to add plugin strings to `language.json`. Languages: English (source strings, fallback) and German. Spoken texts are exactly as listed in Task 3.
- Server code runs under gevent: no blocking calls in socket handlers.
- Frontend: no CDN, no new frameworks; escape any text put into the DOM.
- Socket messages: `rge_action` (client → server, `{action: id}`), `rge_actions_get` (client → server, no data), `rge_actions` (server → client, `{actions: [{id, label}], texts: {key: text}}`), `rge_speak` (server → that client, `{text}`).
- Lap times and time stamps are in milliseconds. Spoken times: seconds with two decimals (`32.23`).
- Commit messages in English, no Claude/AI attribution trailers.

## Review Focus

1. Ignore last lap when the only counted crossing is the holeshot → nothing changes, says "No lap to ignore".
2. Undo after a lap was also deleted on the Marshal page or a new lap came in → restores exactly the lap the plugin ignored (found by time stamp), recomputes lap times; if that lap is gone, says "Nothing to undo".
3. Two seats with pilots (or none) in the current heat → every lap action and the record callout refuse/skip; nothing is changed.
4. Event results with no saved race, or a saved best with fewer laps than `consecutivesCount` → the first full window in the running race counts as a record; a shorter saved value never blocks it.
5. Same media command bound twice / detect mode active → a command in detect mode is never sent as an action; saving a command already bound elsewhere is refused.

Tests for 1–4 are in Tasks 1, 2 and 4; 5 is in the Task 6 manual check list.

---

### Task 1: Repo scaffold and lap logic

**Files:**
- Create: `custom_plugins/racegow_essentials/__init__.py` (empty `initialize(rhapi)` stub for now: `def initialize(rhapi): pass`)
- Create: `custom_plugins/racegow_essentials/laps.py`
- Create: `tests/__init__.py` (empty), `tests/context.py` (adds `custom_plugins` to `sys.path`)
- Test: `tests/test_laps.py`
- Create: `.gitignore` (`__pycache__/`, `*.pyc`)

**Interfaces:**
- Produces (all in `laps.py`, pure functions, lap = dict with keys `lap_time_stamp`, `lap_time`, `source`, `deleted`, `lap_number`):
  - `find_pilot_seat(seat_pilots: dict[int, int|None]) -> int|None` – the one seat whose pilot id is not `None`/`0`; `None` if zero or several.
  - `recompute_lap_times(laps: list[dict]) -> list[dict]` – new list, sorted by `lap_time_stamp`; counted laps get `lap_time = ts - previous counted ts` (first counted: `lap_time = ts`); deleted laps get `lap_time = 0` (same rule as RotorHazard's Marshal page, `static/marshal.js` `updateIncrementalLapTimes`).
  - `ignore_last_lap(laps: list[dict]) -> tuple[list[dict], dict|None]` – marks the last counted lap `deleted`, unless it is the first counted crossing (holeshot); returns `(new_laps, ignored_lap)` with `ignored_lap = None` when nothing changed. Lap times recomputed. Input not mutated.
  - `restore_lap(laps: list[dict], lap_time_stamp: int) -> tuple[list[dict], dict|None]` – clears `deleted` on the deleted lap with that time stamp; `(laps, None)` if no such deleted lap. Lap times recomputed.
  - `counted_lap_number(laps: list[dict], lap_time_stamp: int) -> int` – lap number as shown on the Run page (holeshot = 0) of the counted lap with that time stamp.

- [ ] **Step 1: `git init` in the repo root and add `.gitignore`.**

- [ ] **Step 2: Write the failing tests** in `tests/test_laps.py` (helper `lap(ts, deleted=False)` builds a lap dict with `lap_time=0`, `source=2`, `lap_number=0`):

```python
def test_find_pilot_seat_single():      assert find_pilot_seat({0: None, 1: 7, 2: 0}) == 1
def test_find_pilot_seat_none():        assert find_pilot_seat({0: None, 1: 0}) is None
def test_find_pilot_seat_several():     assert find_pilot_seat({0: 3, 1: 7}) is None

def test_recompute_lap_times():
    laps = recompute_lap_times([lap(1000), lap(21000, deleted=True), lap(31000), lap(64000)])
    assert [l['lap_time'] for l in laps] == [1000, 0, 30000, 33000]

def test_ignore_last_lap():
    new, ignored = ignore_last_lap([lap(1000), lap(31000), lap(64000)])
    assert ignored['lap_time_stamp'] == 64000
    assert [l['deleted'] for l in new] == [False, False, True]

def test_ignore_skips_already_deleted():
    new, ignored = ignore_last_lap([lap(1000), lap(31000), lap(64000, deleted=True)])
    assert ignored['lap_time_stamp'] == 31000

def test_ignore_never_holeshot():
    laps = [lap(1000), lap(5000, deleted=True)]
    new, ignored = ignore_last_lap(laps)
    assert ignored is None and new == laps

def test_ignore_does_not_mutate_input():
    laps = [lap(1000), lap(31000)]
    ignore_last_lap(laps)
    assert laps[1]['deleted'] is False

def test_restore_lap():
    new, restored = restore_lap([lap(1000), lap(31000), lap(64000, deleted=True)], 64000)
    assert restored['lap_time_stamp'] == 64000
    assert new[2]['deleted'] is False and new[2]['lap_time'] == 33000

def test_restore_unknown_stamp():
    laps = [lap(1000), lap(31000)]
    assert restore_lap(laps, 99999) == (laps, None)

def test_counted_lap_number():
    laps = [lap(1000), lap(21000, deleted=True), lap(31000), lap(64000)]
    assert counted_lap_number(laps, 64000) == 2
```

- [ ] **Step 3: Run, expect FAIL (import error).**
Run (repo root): `python -m unittest tests.test_laps -v`

- [ ] **Step 4: Implement the five functions in `laps.py`.** Use `copy.deepcopy` for the returned lists.

- [ ] **Step 5: Run, expect PASS.** Same command.

- [ ] **Step 6: Commit** – `git add -A && git commit -m "Add lap helpers for ignoring and restoring laps"`

---

### Task 2: Consecutive record tracker

**Files:**
- Create: `custom_plugins/racegow_essentials/records.py`
- Test: `tests/test_records.py`

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces (`records.py`):
  - `best_consecutive(leaderboard: dict|None, pilot_id: int, count: int) -> int|None` – from a RotorHazard leaderboard (`{'by_consecutives': [ {pilot_id, consecutives_raw, consecutives_base, ...}, ...]}`): the pilot's `consecutives_raw` (ms) if `consecutives_base == count` and the value is truthy, else `None`. `None` leaderboard → `None`.
  - `class RecordTracker` with:
    - `reset() -> None` – forget the value announced in this race.
    - `check(current_ms: int|None, event_best_ms: int|None) -> int|None` – returns `current_ms` when it is a new record to announce: `current_ms` is not `None`, beats `event_best_ms` (or that is `None`), and is lower than the last announced value of this race (or none was announced). Remembers it as announced.
    - `recalculate(current_ms: int|None, event_best_ms: int|None) -> None` – after laps changed (ignore/undo/marshal): sets the announced value to `current_ms` if it is a record (beats `event_best_ms` or that is `None`), else to `None`. Never announces.
  - `format_seconds(ms: int) -> str` – `"32.23"` for `32234` (two decimals, `f"{ms/1000:.2f}"`).

- [ ] **Step 1: Write the failing tests** in `tests/test_records.py`:

```python
LB = {'by_consecutives': [
    {'pilot_id': 7, 'consecutives_raw': 32234, 'consecutives_base': 3},
    {'pilot_id': 8, 'consecutives_raw': 20000, 'consecutives_base': 2}]}

def test_best_consecutive_found():        assert best_consecutive(LB, 7, 3) == 32234
def test_best_consecutive_short_base():   assert best_consecutive(LB, 8, 3) is None
def test_best_consecutive_no_results():   assert best_consecutive(None, 7, 3) is None
def test_best_consecutive_unknown_pilot():assert best_consecutive(LB, 9, 3) is None

def test_first_record_without_event_best():
    assert RecordTracker().check(33000, None) == 33000

def test_no_record_when_slower_than_event():
    assert RecordTracker().check(33000, 32000) is None

def test_record_once_per_value_and_only_improving():
    t = RecordTracker()
    assert t.check(31000, 32000) == 31000
    assert t.check(31000, 32000) is None
    assert t.check(31500, 32000) is None
    assert t.check(30000, 32000) == 30000

def test_reset_forgets_announced():
    t = RecordTracker(); t.check(31000, None); t.reset()
    assert t.check(31000, None) == 31000

def test_recalculate_after_ignore_allows_reannounce():
    t = RecordTracker(); t.check(30000, 32000)
    t.recalculate(31000, 32000)          # lap ignored, best got worse
    assert t.check(30500, 32000) == 30500

def test_none_current_never_record():
    assert RecordTracker().check(None, None) is None

def test_format_seconds():                assert format_seconds(32234) == "32.23"
```

- [ ] **Step 2: Run, expect FAIL.** `python -m unittest tests.test_records -v`
- [ ] **Step 3: Implement `records.py`.**
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit** – `git commit -am "Add consecutive record tracker"` (add the new files first).

---

### Task 3: Texts in English and German

**Files:**
- Create: `custom_plugins/racegow_essentials/texts.py`
- Test: `tests/test_texts.py`

**Interfaces:**
- Produces (`texts.py`):
  - `GERMAN: dict[str, str]` – English source string → German.
  - `class Texts` with `__init__(self, rhapi)` and `tr(self, text: str) -> str` – German when `rhapi.config.get('UI', 'currentLanguage')` is `'de'` (or starts with `'de'`) and `text` is in `GERMAN`; otherwise `text` unchanged (English fallback). Read the setting on every call, so a language change applies without restart.
  - `UI_KEYS: list[str]` – the panel strings the browser needs (rows 22–29 below); `Texts.ui_texts() -> dict[str, str]` maps each to `tr()` of it.

Exact strings (`{}` filled with `.format` after translating):

| # | English | German |
|---|---|---|
| 1 | Start race | Rennen starten |
| 2 | Stop race | Rennen stoppen |
| 3 | Start/stop race | Rennen starten/stoppen |
| 4 | Ignore last lap | Letzte Runde ignorieren |
| 5 | Undo ignore last lap | Ignorieren rückgängig machen |
| 6 | Announce standings | Stand ansagen |
| 7 | Starting race | Rennen startet |
| 8 | Race stopped | Rennen gestoppt |
| 9 | Race already running | Rennen läuft bereits |
| 10 | Save or discard the last race first | Erst das letzte Rennen speichern oder verwerfen |
| 11 | No race running | Kein Rennen aktiv |
| 12 | No single pilot in this heat | Nicht genau ein Pilot in diesem Heat |
| 13 | Lap {} ignored | Runde {} ignoriert |
| 14 | No lap to ignore | Keine Runde zum Ignorieren |
| 15 | Lap {} restored | Runde {} wiederhergestellt |
| 16 | Nothing to undo | Nichts rückgängig zu machen |
| 17 | {} laps, last lap {} seconds, best lap {} seconds | {} Runden, letzte Runde {} Sekunden, beste Runde {} Sekunden |
| 18 | , {} seconds remaining | , noch {} Sekunden |
| 19 | No laps yet | Noch keine Runden |
| 20 | Unknown action | Unbekannte Aktion |
| 21 | New consecutive record: {} seconds | Neuer Rekord aufeinanderfolgende Runden: {} Sekunden |
| 22 | Headset mode | Kopfhörer-Modus |
| 23 | Detect | Erkennen |
| 24 | Save | Speichern |
| 25 | Clear | Löschen |
| 26 | none | keiner |
| 27 | Waiting for media command… | Warte auf Medienbefehl … |
| 28 | Command already bound to: {} | Befehl ist bereits belegt mit: {} |
| 29 | Media controls not supported in this browser | Medientasten werden von diesem Browser nicht unterstützt |
| 30 | Announce new consecutive record | Neuen Rekord aufeinanderfolgende Runden ansagen |

German speech reads times with a decimal point ("32.23"); keep `format_seconds` as is – RotorHazard's own German callouts do the same.

- [ ] **Step 1: Write the failing tests** in `tests/test_texts.py` (`FakeRHAPI`-like stub with `config.get(section, name)` from a dict):

```python
def test_english_default():            lang None → tr('Race stopped') == 'Race stopped'
def test_german():                     lang 'de' → tr('Race stopped') == 'Rennen gestoppt'
def test_other_language_falls_back():  lang 'es' → tr('Race stopped') == 'Race stopped'
def test_unknown_text_unchanged():     lang 'de' → tr('xyz') == 'xyz'
def test_placeholder_kept():           lang 'de' → tr('Lap {} ignored').format(3) == 'Runde 3 ignoriert'
def test_language_read_each_call():    switch lang from 'en' to 'de' between two calls → second is German
def test_ui_texts_german():            lang 'de' → ui_texts()['Detect'] == 'Erkennen' and len == 8
def test_all_german_have_same_placeholders(): for every key in GERMAN, key.count('{}') == value.count('{}')
```

- [ ] **Step 2: Run, expect FAIL.** `python -m unittest tests.test_texts -v`
- [ ] **Step 3: Implement `texts.py`.**
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit** – `"Add English and German texts"`

---

### Task 4: Action registry and the six actions

**Files:**
- Create: `custom_plugins/racegow_essentials/actions.py`
- Create: `tests/fake_rhapi.py`
- Test: `tests/test_actions.py`

**Interfaces:**
- Consumes: `laps.find_pilot_seat`, `laps.ignore_last_lap`, `laps.restore_lap`, `laps.counted_lap_number`, `records.format_seconds`, `texts.Texts`.
- Produces (`actions.py`):
  - Status constants `READY, RACING, DONE, STAGING` (values in Global Constraints).
  - `@dataclass class Action: id: str; label: str; allowed: tuple[int, ...]; run: Callable[[], str]`
  - `class Actions` with `__init__(self, rhapi, texts: Texts, clock=time.monotonic)`; attributes/methods:
    - `undo_stack: list[int]` (ignored lap time stamps, newest last)
    - `list() -> list[dict]` – `[{'id', 'label'}]` (label through `texts.tr`) in this order: `start_race`, `stop_race`, `toggle_race`, `ignore_last_lap`, `undo_ignore_lap`, `announce_standings`.
    - `execute(action_id: str) -> str` – runs the action if `rhapi.race.status` is in its `allowed`, else returns the refusal text; unknown id → `"Unknown action"`. Always returns the text to speak.
    - `on_race_start() -> None` – clears `undo_stack`.
  - Allowed states and spoken texts (English source strings from Task 3, always through `texts.tr`, then `.format`):

| id | label | allowed | success text | refusal texts |
|---|---|---|---|---|
| `start_race` | Start race | `READY` | `Starting race` (after `rhapi.race.stage()`) | `RACING`/`STAGING`: `Race already running`; `DONE`: `Save or discard the last race first` |
| `stop_race` | Stop race | `RACING`, `STAGING` | `Race stopped` (after `rhapi.race.stop()`, no save) | `No race running` |
| `toggle_race` | Start/stop race | all | `RACING`/`STAGING` → same as `stop_race`; `READY` → same as `start_race` | `DONE`: `Save or discard the last race first` |
| `ignore_last_lap` | Ignore last lap | `RACING` | `Lap {n} ignored` | `No race running`; no single pilot: `No single pilot in this heat`; nothing to ignore: `No lap to ignore` |
| `undo_ignore_lap` | Undo ignore last lap | `RACING` | `Lap {n} restored` | `No race running`; `No single pilot in this heat`; empty stack or lap gone: `Nothing to undo` |
| `announce_standings` | Announce standings | `RACING` | see below | `No race running`; `No single pilot in this heat` |

  - Ignore/undo read the seat's laps from `rhapi.race.laps_raw[seat]`, write with `rhapi.race.laps_replace(seat, new_laps)`, push/pop the time stamp on `undo_stack`. `{n}` = `counted_lap_number` of that lap (after restore for undo; before ignore for ignore). A popped stamp whose lap is no longer deleted/present is dropped and `Nothing to undo` is returned.
  - Standings: pilot entry from `rhapi.race.results['by_race_time']` (match `pilot_id`). Text `"{laps} laps, last lap {last} seconds, best lap {best} seconds"` using `laps`, `last_lap_raw`, `fastest_lap_raw` and `format_seconds`; with 0 laps: `"No laps yet"`. If `rhapi.race.raceformat.unlimited_time` is falsy, append `", {sec} seconds remaining"` with `sec = max(0, int(race_time_sec - (clock() - rhapi.race.start_time_internal)))`, where `race_time_sec = rhapi.race.raceformat.race_time_sec`. Verify against RotorHazard that `start_time_internal` is on the `time.monotonic()` clock (RHRace imports `from time import monotonic`).
  - Seat: `find_pilot_seat(rhapi.race.pilots)`; pilot id = `rhapi.race.pilots[seat]`.

- [ ] **Step 1: Write `tests/fake_rhapi.py`**: `FakeRHAPI` with `config.get(section, name)` returning `self.language` for `('UI', 'currentLanguage')` (default `None`), `race` namespace holding `status`, `pilots`, `laps_raw` (list per seat), `results`, `raceformat` (`SimpleNamespace(unlimited_time=..., race_time_sec=...)`), `start_time_internal`, and recording `stage()`, `stop(doSave=False)`, `laps_replace(seat, laps)` (stores `laps` into `laps_raw[seat]` and appends the call to a `calls` list).

- [ ] **Step 2: Write the failing tests** in `tests/test_actions.py` (setUp: one pilot `7` on seat `1` of 2, status `RACING`, seat laps at 1000/31000/64000 ms):

```python
def test_list_order():
    assert [a['id'] for a in self.actions.list()] == ['start_race','stop_race','toggle_race','ignore_last_lap','undo_ignore_lap','announce_standings']
def test_start_when_ready():        status READY → execute('start_race') == 'Starting race' and stage called
def test_start_when_running():      status RACING → 'Race already running', stage not called
def test_start_when_done():         status DONE → 'Save or discard the last race first'
def test_stop_when_staging():       status STAGING → 'Race stopped', stop called with doSave False
def test_stop_when_ready():         'No race running'
def test_toggle_stops_when_racing(): RACING → 'Race stopped', stop called
def test_toggle_starts_when_ready():  READY → 'Starting race', stage called
def test_toggle_when_done():         DONE → 'Save or discard the last race first', neither called
def test_german_reply():             language 'de', RACING, stop_race → 'Rennen gestoppt'
def test_ignore_last_lap():         'Lap 2 ignored'; laps_replace called for seat 1; lap 64000 deleted; undo_stack == [64000]
def test_ignore_holeshot_only():    laps [1000] → 'No lap to ignore', laps_replace not called
def test_ignore_two_pilots():       pilots {0: 3, 1: 7} → 'No single pilot in this heat', nothing replaced
def test_ignore_when_not_racing():  status DONE → 'No race running'
def test_undo_restores_lap():       ignore then undo → 'Lap 2 restored', lap 64000 not deleted, undo_stack == []
def test_undo_empty():              'Nothing to undo'
def test_undo_lap_gone():           ignore, then laps_raw[1] replaced without 64000 → 'Nothing to undo', undo_stack == []
def test_undo_after_new_lap():      ignore 64000, new lap 90000 appended → undo says 'Lap 2 restored' and 90000 stays counted
def test_on_race_start_clears_undo(): ignore, on_race_start() → undo_stack == []
def test_standings_timed():         results by_race_time pilot 7: laps 2, last_lap_raw 33000, fastest_lap_raw 30000; unlimited_time 0, race_time_sec 120, start 100.0, clock 130.0
                                    → '2 laps, last lap 33.00 seconds, best lap 30.00 seconds, 90 seconds remaining'
def test_standings_unlimited():     unlimited_time 1 → no 'remaining' part
def test_standings_no_laps():       laps 0 → 'No laps yet' (plus remaining part when timed)
def test_unknown_action():          'Unknown action'
```

Write these as real `unittest.TestCase` methods with the exact asserted strings above.

- [ ] **Step 3: Run, expect FAIL.** `python -m unittest tests.test_actions -v`
- [ ] **Step 4: Implement `actions.py`.**
- [ ] **Step 5: Run all tests, expect PASS.** `python -m unittest discover -s tests -t . -v`
- [ ] **Step 6: Commit** – `"Add headset actions with spoken replies"`

---

### Task 5: Plugin wiring, option and manifest

**Files:**
- Modify: `custom_plugins/racegow_essentials/__init__.py`
- Create: `custom_plugins/racegow_essentials/plugin.py`
- Create: `custom_plugins/racegow_essentials/manifest.json`
- Test: `tests/test_plugin.py`

**Interfaces:**
- Consumes: `actions.Actions`, `records.RecordTracker`, `records.best_consecutive`, `records.format_seconds`, `laps.find_pilot_seat`, `texts.Texts`.
- Produces (`plugin.py`, no RotorHazard imports):
  - `class RaceGowPlugin` with `__init__(self, rhapi, clock=time.monotonic)`; attributes `texts: Texts`, `actions: Actions`, `records: RecordTracker`; methods:
    - `on_action(data: dict) -> None` – `text = actions.execute(data.get('action'))`; `rhapi.ui.socket_send('rge_speak', {'text': text})` (replies only to the sender, Flask-SocketIO `emit` inside the handler).
    - `on_actions_get(data=None) -> None` – `rhapi.ui.socket_send('rge_actions', {'actions': actions.list(), 'texts': texts.ui_texts()})`.
    - `on_race_stage(args=None) -> None` – `actions.on_race_start()`, `records.reset()`.
    - `on_lap_recorded(args: dict) -> None` – return if the option is off (`rhapi.db.option('rge_record_callout', '1')` in `('0', '', False, None)`), or `args['node_index']` is not the pilot seat; else `count = rhapi.db.option('consecutivesCount', 3, as_int=True)`, `current = best_consecutive(rhapi.race.results, pilot_id, count)`, `event = best_consecutive((rhapi.eventresults.results or {}).get('event_leaderboard'), pilot_id, count)`; on `records.check(current, event)` → `rhapi.ui.message_speak(texts.tr('New consecutive record: {} seconds').format(format_seconds(ms)))`.
    - `on_laps_changed(args=None) -> None` – same inputs, calls `records.recalculate(current, event)`.
  - `__init__.py`: `initialize(rhapi)` only. It imports `Blueprint` from `flask`, `Evt` from `eventmanager`, `UIField, UIFieldType` from `RHUI`, creates `RaceGowPlugin(rhapi)` and:
    - `Blueprint('racegow_essentials', __name__, static_folder='static', static_url_path='/racegow_essentials/static')`, `rhapi.ui.blueprint_add(bp)`, `rhapi.ui.register_script('run', '/racegow_essentials/static/racegow_essentials.js')`.
    - `rhapi.ui.socket_listen('rge_action', plugin.on_action, requires_auth=True)`, `rhapi.ui.socket_listen('rge_actions_get', plugin.on_actions_get, requires_auth=True)`.
    - `rhapi.events.on(Evt.RACE_STAGE, plugin.on_race_stage, name='racegow_essentials_stage')`, `Evt.RACE_LAP_RECORDED` → `on_lap_recorded`, `Evt.RACE_LAPS_REPLACE`, `Evt.LAP_DELETE`, `Evt.LAP_RESTORE_DELETED` and `Evt.LAP_INSERT` → `on_laps_changed` (unique `name=` each).
    - Panel `rhapi.ui.register_panel('racegow_essentials', 'RaceGOW Essentials', 'settings')` and option `UIField('rge_record_callout', plugin.texts.tr('Announce new consecutive record'), UIFieldType.CHECKBOX, value='1')` via `rhapi.fields.register_option(field, 'racegow_essentials')`.
  - `manifest.json`: `name` "RaceGOW Essentials", `description` (one sentence), `author` "Jens Hofmann", `version` "0.1.0", `required_rhapi_version` "1.12", `dependencies` `[]`, `license` `null` (user picks a license before publishing), `documentation_uri` `null`, `zip_filename` `null`. Check https://rotorhazard.github.io/community-plugins/ for the extra required keys (`domain`, `category`) and fill them: `domain` "racegow_essentials".

- [ ] **Step 1: Write the failing tests** in `tests/test_plugin.py` (extend `FakeRHAPI` with `ui.socket_send` and `ui.message_speak` recorders, `db.option(name)` from a dict, `eventresults.results`):

```python
def test_action_reply_goes_to_sender():   on_action({'action': 'stop_race'}) while RACING → socket_send('rge_speak', {'text': 'Race stopped'})
def test_actions_get_lists_six():         on_actions_get() → socket_send('rge_actions', {'actions': 6 dicts with id/label, 'texts': 8 entries})
def test_record_announced():              option on, consecutivesCount '3', current results pilot 7 raw 31000 base 3, event best 32000
                                          → message_speak('New consecutive record: 31.00 seconds')
def test_record_announced_german():       same with language 'de' → message_speak('Neuer Rekord aufeinanderfolgende Runden: 31.00 Sekunden')
def test_record_first_in_event():         eventresults.results {'event_leaderboard': None} → announced
def test_record_off_by_option():          option '0' → nothing spoken
def test_record_other_seat_ignored():     args node_index 0 while pilot on seat 1 → nothing spoken
def test_record_not_full_window():        current base 2 → nothing spoken
def test_stage_resets_tracker():          announce 31000, on_race_stage(), same lap again → announced again
def test_laps_changed_recalculates():     announce 30000, current becomes 31000, on_laps_changed(), then 30500 → announced
```

- [ ] **Step 2: Run, expect FAIL.** `python -m unittest tests.test_plugin -v`
- [ ] **Step 3: Implement `plugin.py`, `__init__.py`, `manifest.json`.**
- [ ] **Step 4: Run all tests, expect PASS.** `python -m unittest discover -s tests -t . -v`
- [ ] **Step 5: Load check against RotorHazard `main`.** Copy (or junction) `custom_plugins/racegow_essentials` into a scratch data folder's `plugins/` and start a test server from `C:\P\Remote\github\RotorHazard\src\server` with the existing venv, mock nodes and a non-default port:

```powershell
$env:RH_NODES = "1"; C:\P\Remote\github\RotorHazard\.venv\Scripts\python.exe server.py --data C:\Users\Scordo\AppData\Local\Temp\rge-data
```
(Set `HTTP_PORT` to `5080` in the scratch folder's `config.json` first.) Expected in the log: plugin `racegow_essentials` loaded, no traceback; `http://localhost:5080/racegow_essentials/static/racegow_essentials.js` returns 404 until Task 6 creates the file (the blueprint route exists).
- [ ] **Step 6: Commit** – `"Wire plugin into RotorHazard"`

---

### Task 6: Run page script (headset mode, detect, bindings)

**Files:**
- Create: `custom_plugins/racegow_essentials/static/racegow_essentials.js`
- Create: `custom_plugins/racegow_essentials/static/silence.mp3` (≈1 s of silence, generated with any tool; or build the silent loop with Web Audio instead and skip the file – builder's choice)

**Interfaces:**
- Consumes: socket messages from Task 5 (`rge_actions_get` → `rge_actions`, `rge_action` → `rge_speak`); globals on the Run page: `socket`, `speak()`, `__()`, jQuery `$`.
- Produces (in the page): `window.rgeSimulate(command: string)` – feeds a media command through the same path as a real one (for manual testing).

Behavior (spec "Browser"):
- Wrap in `$(document).ready(...)`. Append a panel titled "RaceGOW Essentials" to the Run page (match the markup of existing panels on `templates/run.html`: `<div class="panel">`, collapsible header).
- On load emit `rge_actions_get`; render one row per action from `rge_actions.actions`: label, bound command or "none", buttons **Detect**, **Save**, **Clear**. Every panel text comes from `rge_actions.texts` (keys = English strings of Task 3, rows 22–29); fall back to the key if missing.
- Switch **Headset mode**: on click start silent looping audio, set `navigator.mediaSession.playbackState = 'playing'`, register handlers for `play`, `pause`, `nexttrack`, `previoustrack`, `seekforward`, `seekbackward`, `stop` (wrap each `setActionHandler` in try/catch – unsupported actions throw). Off: pause audio, set handlers to `null`.
- Every handler calls one `onCommand(cmd)`: after `play`/`pause` re-`play()` the audio and set state back to `'playing'`. If a row is in detect mode: show `cmd` in that row as pending and stop. Else look up the binding and `socket.emit('rge_action', {action: id})`.
- **Save**: refuse with a visible message if `cmd` is already bound to another action. Bindings stored as JSON in `localStorage['racegow_essentials.bindings']` (`{actionId: command}`).
- `rge_speak` → `speak('<div class="speech">' + escaped text + '</div>', true)` (same form as RotorHazard's `phonetic_text` handler in `static/rotorhazard.js`).
- If `navigator.mediaSession` is missing: show "Media controls not supported in this browser" and disable the switch.

- [ ] **Step 1: Implement the script.**
- [ ] **Step 2: Manual check on the test server from Task 5** (Run page, logged in, browser devtools console). Each line must hold:
  1. Panel shows six rows with labels from the server; with RotorHazard's language set to Deutsch all panel texts and replies are German, with Español they are English.
  2. Detect on "Ignore last lap", `rgeSimulate('nexttrack')` → row shows `nexttrack` pending; no action sent (no speech).
  3. Save → after reload the binding is still there.
  4. Detect on "Stop race", `rgeSimulate('nexttrack')`, Save → refused with a message.
  5. Bind `play` to Start race, `rgeSimulate('play')` with race ready → "Starting race" spoken, race stages.
  6. Bind `stop` to Start/stop race: `rgeSimulate('stop')` starts a ready race and stops a running one.
  7. With mock laps recorded (use the Run page's manual lap button), `rgeSimulate('nexttrack')` → "Lap N ignored", lap shown as deleted; bind and trigger undo → "Lap N restored".
  8. Headset mode on with a real Bluetooth headset paired to the PC: double tap triggers the bound action (record which command the headset sent).
- [ ] **Step 3: Commit** – `"Add Run page script for headset actions"`

---

### Task 7: README and end-to-end check

**Files:**
- Create: `README.md`

Contents (English): what it does; requirement "RotorHazard 4.6 or later (pre-releases included)"; install via Community Plugins or copy `custom_plugins/racegow_essentials` into `plugins/` of the data folder; one event per RaceGOW track; how to pair the headset with the device showing the Run page, turn headset mode on, detect and save bindings; which commands headsets usually send (single tap play/pause, double tap next, triple tap previous – depends on the model); limitations (keyboard media keys also trigger, iOS/locked screen, page must stay open, one pilot only); record callout and its option; languages (English, German; follows RotorHazard's language, English otherwise); that AI tools were used to prepare it.

- [ ] **Step 1: Write `README.md`.**
- [ ] **Step 2: Run all tests.** `python -m unittest discover -s tests -t . -v` – all PASS.
- [ ] **Step 3: End-to-end on the test server:** save a race with 3+ laps, start a new one, beat its consecutive time with manual laps → "New consecutive record: … seconds" spoken once; ignore a lap that was part of it, add a faster lap → announced again; turn the option off → no callout.
- [ ] **Step 4: Commit** – `"Add README"`

Report which checks ran (unit tests, mock-node server, real headset) and which did not.
