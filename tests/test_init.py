"""Wiring in initialize(): RotorHazard modules are replaced by stubs."""
import sys
import types
import unittest

from tests import context  # noqa: F401
from tests.fake_rhapi import FakeRHAPI


class _Evt:
    def __getattr__(self, name):
        return name


def _stub_modules():
    flask = types.ModuleType('flask')
    flask.Blueprint = lambda *args, **kwargs: ('blueprint', args, kwargs)
    eventmanager = types.ModuleType('eventmanager')
    eventmanager.Evt = _Evt()
    rhui = types.ModuleType('RHUI')
    rhui.UIField = lambda name, label, field_type, value=None: {'name': name, 'value': value}
    rhui.UIFieldType = types.SimpleNamespace(CHECKBOX='checkbox')
    return {'flask': flask, 'eventmanager': eventmanager, 'RHUI': rhui}


class _Recorder:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        def record(*args, **kwargs):
            self.calls.append((name, args, kwargs))
        return record


class InitializeTest(unittest.TestCase):
    def setUp(self):
        self.saved_modules = {name: sys.modules.get(name) for name in ('flask', 'eventmanager', 'RHUI')}
        sys.modules.update(_stub_modules())
        self.api = FakeRHAPI()
        self.api.ui = _Recorder()
        self.api.events = _Recorder()
        self.api.fields = _Recorder()
        from racegow_essentials import initialize
        initialize(self.api)

    def tearDown(self):
        for name, module in self.saved_modules.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    def handler(self, event):
        for _, args, _ in self.api.events.calls:
            if args[0] == event:
                return args[1]
        return None

    def test_record_display_refreshed_when_results_cache_ready(self):
        # saving a race clears the laps before RotorHazard rebuilds the event results;
        #  the display must refresh once the rebuilt results are ready
        handler = self.handler('CACHE_READY')
        self.assertIsNotNone(handler)
        self.assertEqual(handler.__name__, 'on_record_refresh')

    def test_record_option_registered_default_on(self):
        options = [args[0] for name, args, _ in self.api.fields.calls if name == 'register_option']
        self.assertIn({'name': 'rge_show_record', 'value': '1'}, options)


if __name__ == '__main__':
    unittest.main()
