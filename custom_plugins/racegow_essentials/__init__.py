from .plugin import RaceGowPlugin


def initialize(rhapi):
    # RotorHazard imports live here so the package can be imported without RotorHazard (tests)
    from flask import Blueprint
    from eventmanager import Evt
    from RHUI import UIField, UIFieldType

    plugin = RaceGowPlugin(rhapi)

    bp = Blueprint('racegow_essentials', __name__,
                   static_folder='static',
                   static_url_path='/racegow_essentials/static')
    rhapi.ui.blueprint_add(bp)
    rhapi.ui.register_script('run', '/racegow_essentials/static/racegow_essentials.js')

    rhapi.ui.socket_listen('rge_action', plugin.on_action, requires_auth=True)
    rhapi.ui.socket_listen('rge_actions_get', plugin.on_actions_get, requires_auth=True)

    rhapi.events.on(Evt.RACE_STAGE, plugin.on_race_stage, name='racegow_essentials_stage')
    rhapi.events.on(Evt.RACE_LAP_RECORDED, plugin.on_lap_recorded, name='racegow_essentials_lap_recorded')
    rhapi.events.on(Evt.RACE_LAPS_REPLACE, plugin.on_laps_changed, name='racegow_essentials_laps_replace')
    rhapi.events.on(Evt.LAP_DELETE, plugin.on_laps_changed, name='racegow_essentials_lap_delete')
    rhapi.events.on(Evt.LAP_RESTORE_DELETED, plugin.on_laps_changed, name='racegow_essentials_lap_restore')
    rhapi.events.on(Evt.LAP_INSERT, plugin.on_laps_changed, name='racegow_essentials_lap_insert')
    rhapi.events.on(Evt.LAPS_CLEAR, plugin.on_record_refresh, name='racegow_essentials_laps_clear')
    rhapi.events.on(Evt.HEAT_SET, plugin.on_record_refresh, name='racegow_essentials_heat_set')
    # saving clears the laps before the event results are rebuilt: refresh again once they are ready
    rhapi.events.on(Evt.CACHE_READY, plugin.on_record_refresh, name='racegow_essentials_cache_ready')
    rhapi.events.on(Evt.OPTION_SET, plugin.on_option_set, name='racegow_essentials_option_set')

    rhapi.ui.register_panel('racegow_essentials', 'RaceGOW Essentials', 'settings')
    field = UIField('rge_record_callout', plugin.texts.tr('Announce new consecutive record'),
                    UIFieldType.CHECKBOX, value='1')
    rhapi.fields.register_option(field, 'racegow_essentials')
    icon_field = UIField('rge_show_icon', plugin.texts.tr('Show headset icon on Run page'),
                         UIFieldType.CHECKBOX, value='1')
    rhapi.fields.register_option(icon_field, 'racegow_essentials')
    record_field = UIField('rge_show_record', plugin.texts.tr('Show consecutive record on Run page'),
                           UIFieldType.CHECKBOX, value='1')
    rhapi.fields.register_option(record_field, 'racegow_essentials')
