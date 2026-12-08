"""Minimal fake of the RHAPI parts used by the plugin."""


class FakeConfig:
    def __init__(self, api):
        self._api = api

    def get(self, section, name):
        if (section, name) == ('UI', 'currentLanguage'):
            return self._api.language
        return None


class FakeRace:
    def __init__(self):
        self.status = 0
        self.pilots = {}
        self.laps_raw = []
        self.results = None
        self.unlimited_time = 1
        self.race_time_sec = 0
        self.any_laps_recorded = True
        self.stage_result = True
        self.start_time_internal = 0.0
        self.calls = []

    def stage(self):
        self.calls.append(('stage',))
        return self.stage_result

    def stop(self, doSave=False):
        self.calls.append(('stop', doSave))

    def laps_replace(self, seat, laps):
        self.laps_raw[seat] = laps
        self.calls.append(('laps_replace', seat, laps))


class FakeUI:
    def __init__(self):
        self.sent = []
        self.spoken = []
        self.broadcast = []

    def socket_send(self, message, data):
        self.sent.append((message, data))

    def socket_broadcast(self, message, data):
        self.broadcast.append((message, data))

    def message_speak(self, text):
        self.spoken.append(text)


class FakeDB:
    def __init__(self, api):
        self._api = api

    def option(self, name, default=None, as_int=False):
        value = self._api.options.get(name, default)
        if as_int and value is not None:
            return int(value)
        return value


class FakeEventResults:
    def __init__(self):
        self.results = None


class FakeRHAPI:
    def __init__(self):
        self.language = None
        self.options = {}
        self.config = FakeConfig(self)
        self.race = FakeRace()
        self.ui = FakeUI()
        self.db = FakeDB(self)
        self.eventresults = FakeEventResults()
