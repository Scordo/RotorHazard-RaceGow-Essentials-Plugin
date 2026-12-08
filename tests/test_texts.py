import unittest

from tests import context  # noqa: F401
from racegow_essentials.texts import GERMAN, UI_KEYS, Texts


class StubConfig:
    def __init__(self):
        self.language = None
        self.calls = []

    def get(self, section, name):
        self.calls.append((section, name))
        return self.language


class StubRHAPI:
    def __init__(self, language=None):
        self.config = StubConfig()
        self.config.language = language


class TestTexts(unittest.TestCase):
    def test_english_default(self):
        self.assertEqual(Texts(StubRHAPI(None)).tr('Race stopped'), 'Race stopped')

    def test_german(self):
        self.assertEqual(Texts(StubRHAPI('de')).tr('Race stopped'), 'Rennen gestoppt')

    def test_german_regional_code(self):
        self.assertEqual(Texts(StubRHAPI('de-DE')).tr('Race stopped'), 'Rennen gestoppt')

    def test_non_string_setting_is_english(self):
        self.assertEqual(Texts(StubRHAPI(5)).tr('Race stopped'), 'Race stopped')

    def test_other_language_falls_back(self):
        self.assertEqual(Texts(StubRHAPI('es')).tr('Race stopped'), 'Race stopped')

    def test_unknown_text_unchanged(self):
        self.assertEqual(Texts(StubRHAPI('de')).tr('xyz'), 'xyz')

    def test_placeholder_kept(self):
        self.assertEqual(Texts(StubRHAPI('de')).tr('Lap {} ignored').format(3), 'Runde 3 ignoriert')

    def test_language_read_each_call(self):
        rhapi = StubRHAPI('en')
        texts = Texts(rhapi)
        self.assertEqual(texts.tr('Race stopped'), 'Race stopped')
        rhapi.config.language = 'de'
        self.assertEqual(texts.tr('Race stopped'), 'Rennen gestoppt')
        self.assertEqual(rhapi.config.calls, [('UI', 'currentLanguage')] * 2)

    def test_ui_texts_german(self):
        ui = Texts(StubRHAPI('de')).ui_texts()
        self.assertEqual(ui['Detect'], 'Erkennen')
        self.assertEqual(len(ui), 16)
        self.assertEqual(list(ui), UI_KEYS)

    def test_ui_texts_english(self):
        ui = Texts(StubRHAPI(None)).ui_texts()
        self.assertEqual(ui['Detect'], 'Detect')
        self.assertEqual(ui['none'], 'none')

    def test_ui_keys_in_german(self):
        for key in UI_KEYS:
            self.assertIn(key, GERMAN)

    def test_all_german_have_same_placeholders(self):
        self.assertEqual(len(GERMAN), 43)
        for key, value in GERMAN.items():
            self.assertEqual(key.count('{}'), value.count('{}'), key)

    def test_exact_special_rows(self):
        self.assertEqual(GERMAN[', {} seconds remaining'], ', noch {} Sekunden')
        self.assertEqual(GERMAN['Waiting for media command\u2026'], 'Warte auf Medienbefehl \u2026')
        self.assertEqual(GERMAN['Announce new consecutive record'],
                         'Neuen Rekord für aufeinanderfolgende Runden ansagen')
        self.assertEqual(GERMAN['Show headset icon on Run page'],
                         'Kopfhörer-Symbol auf der Rennadministration-Seite anzeigen')
        self.assertEqual(GERMAN['Show consecutive record on Run page'],
                         'Rekord für aufeinanderfolgende Runden auf der Rennadministration-Seite anzeigen')
        self.assertEqual(GERMAN['{} laps:'], '{} Runden:')
        self.assertEqual(GERMAN['Stop and discard'], 'Stoppen und verwerfen')
        self.assertEqual(GERMAN['Stop/discard'], 'Stopp/Verwerfen')
        self.assertEqual(GERMAN['Media control'], 'Media Control')
        self.assertEqual(GERMAN['Enable'], 'aktivieren')
        self.assertEqual(GERMAN['Action assignments'], 'Aktionszuweisungen')
        self.assertEqual(GERMAN['All settings in this section apply to this device only.'],
                         'Alle Einstellungen in diesem Abschnitt gelten nur für dieses Gerät.')
        self.assertEqual(GERMAN['Headset mode on (click to switch off)'],
                         'Kopfh\u00f6rer-Modus an (Klicken zum Ausschalten)')
        self.assertEqual(GERMAN['Headset mode off (click to switch on)'],
                         'Kopfh\u00f6rer-Modus aus (Klicken zum Einschalten)')


if __name__ == '__main__':
    unittest.main()
