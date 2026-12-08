"""English source texts and their German translations."""

GERMAN = {
    'Start race': 'Rennen starten',
    'Stop race': 'Rennen stoppen',
    'Start/stop race': 'Rennen starten/stoppen',
    'Ignore last lap': 'Letzte Runde ignorieren',
    'Undo ignore last lap': 'Ignorieren rückgängig machen',
    'Announce standings': 'Stand ansagen',
    'Starting race': 'Rennen startet',
    'Race could not be started': 'Rennen konnte nicht gestartet werden',
    'Race stopped': 'Rennen gestoppt',
    'Race already running': 'Rennen läuft bereits',
    'Save or discard the last race first': 'Erst das letzte Rennen speichern oder verwerfen',
    'No race running': 'Kein Rennen aktiv',
    'No single pilot in this heat': 'Nicht genau ein Pilot in diesem Heat',
    'Lap {} ignored': 'Runde {} ignoriert',
    'No lap to ignore': 'Keine Runde zum Ignorieren',
    'Lap {} restored': 'Runde {} wiederhergestellt',
    'Nothing to undo': 'Nichts rückgängig zu machen',
    '{} laps, last lap {} seconds, best lap {} seconds':
        '{} Runden, letzte Runde {} Sekunden, beste Runde {} Sekunden',
    ', {} seconds remaining': ', noch {} Sekunden',
    'No laps yet': 'Noch keine Runden',
    'Unknown action': 'Unbekannte Aktion',
    'Action failed': 'Aktion fehlgeschlagen',
    'New consecutive record: {} seconds': 'Neuer Rekord aufeinanderfolgende Runden: {} Sekunden',
    'Media control': 'Media Control',
    'Stop and discard': 'Stoppen und verwerfen',
    'Stop/discard': 'Stopp/Verwerfen',
    'Enable': 'aktivieren',
    'Action assignments': 'Aktionszuweisungen',
    'All settings in this section apply to this device only.':
        'Alle Einstellungen in diesem Abschnitt gelten nur für dieses Gerät.',
    'Headset mode on (click to switch off)': 'Kopfhörer-Modus an (Klicken zum Ausschalten)',
    'Headset mode off (click to switch on)': 'Kopfhörer-Modus aus (Klicken zum Einschalten)',
    'Detect': 'Erkennen',
    'Save': 'Speichern',
    'Clear': 'Löschen',
    'none': 'keiner',
    'Waiting for media command…': 'Warte auf Medienbefehl …',
    'Command already bound to: {}': 'Befehl ist bereits belegt mit: {}',
    'Media controls not supported in this browser':
        'Medientasten werden von diesem Browser nicht unterstützt',
    'Could not start audio. Enable media control again.':
        'Audio konnte nicht gestartet werden. Media Control erneut aktivieren.',
    'Announce new consecutive record': 'Neuen Rekord für aufeinanderfolgende Runden ansagen',
    'Show headset icon on Run page': 'Kopfhörer-Symbol auf der Rennadministration-Seite anzeigen',
    'Show consecutive record on Run page':
        'Rekord für aufeinanderfolgende Runden auf der Rennadministration-Seite anzeigen',
    '{} laps:': '{} Runden:',
}

# Panel strings the browser needs
UI_KEYS = [
    'Media control',
    'Stop and discard',
    'Stop/discard',
    'Enable',
    'Action assignments',
    'All settings in this section apply to this device only.',
    'Headset mode on (click to switch off)',
    'Headset mode off (click to switch on)',
    'Detect',
    'Save',
    'Clear',
    'none',
    'Waiting for media command…',
    'Command already bound to: {}',
    'Media controls not supported in this browser',
    'Could not start audio. Enable media control again.',
]


class Texts:
    def __init__(self, rhapi):
        self._rhapi = rhapi

    def _is_german(self):
        language = self._rhapi.config.get('UI', 'currentLanguage')
        return isinstance(language, str) and language.startswith('de')

    def tr(self, text):
        if self._is_german():
            return GERMAN.get(text, text)
        return text

    def ui_texts(self):
        return {key: self.tr(key) for key in UI_KEYS}
