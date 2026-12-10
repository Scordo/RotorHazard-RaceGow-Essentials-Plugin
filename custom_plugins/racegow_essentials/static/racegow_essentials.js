// RaceGOW Essentials - Run page: headset (media key) mode, command detection and bindings
$(document).ready(function () {
	'use strict';

	var STORAGE_KEY = 'racegow_essentials.bindings';
	var COMMANDS = ['play', 'pause', 'nexttrack', 'previoustrack', 'seekforward', 'seekbackward', 'stop'];
	// 10 s of silent 8 kHz 8-bit mono PCM as a WAV data URI.
	// Must stay longer than 5 s: Chrome on Android treats shorter clips as transient sounds
	// and gives them no media session, so headset buttons never reach the page.
	var SILENCE_URI = (function () {
		var SAMPLE_RATE = 8000, CLIP_SECONDS = 10;
		var n = SAMPLE_RATE * CLIP_SECONDS, bytes = [];
		function u32(v) { return [v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >> 24) & 255]; }
		function u16(v) { return [v & 255, (v >> 8) & 255]; }
		function str(s) { return s.split('').map(function (c) { return c.charCodeAt(0); }); }
		bytes = bytes.concat(str('RIFF'), u32(36 + n), str('WAVE'), str('fmt '), u32(16), u16(1), u16(1),
			u32(SAMPLE_RATE), u32(SAMPLE_RATE), u16(1), u16(8), str('data'), u32(n));
		var s = '';
		for (var i = 0; i < bytes.length; i++) { s += String.fromCharCode(bytes[i]); }
		for (var j = 0; j < n; j++) { s += String.fromCharCode(128); }
		return 'data:audio/wav;base64,' + btoa(s);
	})();

	var actions = [];
	var texts = {};
	var bindings = loadBindings();
	var detectId = null;     // action id currently in detect mode
	var pending = {};        // actionId -> detected, unsaved command
	var headsetOn = false;
	var audio = null;
	var hasMediaSession = ('mediaSession' in navigator) && navigator.mediaSession;

	function loadBindings() {
		try {
			var b = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
			var clean = {};
			if (b && typeof b === 'object') {
				for (var k in b) {
					if (Object.prototype.hasOwnProperty.call(b, k) && typeof b[k] === 'string') {
						// play and pause are one command (headsets toggle between them)
						clean[k] = (b[k] === 'play' || b[k] === 'pause') ? 'playpause' : b[k];
					}
				}
			}
			return clean;
		} catch (e) {
			return {};
		}
	}

	function saveBindings() {
		try {
			localStorage.setItem(STORAGE_KEY, JSON.stringify(bindings));
		} catch (e) { /* storage unavailable */ }
	}

	function t(key) {
		return (texts && texts[key]) ? texts[key] : key;
	}

	function esc(s) {
		return $('<div>').text(String(s)).html();
	}

	function actionLabel(id) {
		for (var i = 0; i < actions.length; i++) {
			if (actions[i].id === id) { return actions[i].label; }
		}
		return id;
	}

	// ---- panel -------------------------------------------------------
	var $panel = $('<div class="panel collapsing active" id="rge-panel">' +
		'<div class="panel-header"><h2><button class="no-style">RaceGOW Essentials</button></h2></div>' +
		'<div class="panel-content" style="display:none">' +
		// same table layout as RotorHazard's Audio Control panel: right-aligned labels, controls on the right
		'<p class="form-note" id="rge-device-note" style="text-align:center"></p>' +
		'<ol class="form" style="margin-bottom:1.5rem">' +
		'<li><div class="label-block"><label for="rge-headset" id="rge-headset-label"></label>' +
		'<div class="desc" id="rge-headset-msg"></div></div>' +
		'<div style="flex:none;width:20em;margin-left:0.5em">' +
		'<input type="checkbox" id="rge-headset" style="margin-left:0"> ' +
		'<label for="rge-headset" id="rge-headset-enable" style="font-weight:normal"></label></div></li>' +
		'</ol>' +
		'<ol class="form" style="margin-bottom:0"><li><div class="label-block" id="rge-assign-heading"></div></li></ol>' +
		'<ol class="form" id="rge-rows"></ol>' +
		'<div id="rge-message" aria-live="polite"></div>' +
		'</div></div>');
	var $custom = $('#custom-ui');
	if ($custom.length) { $panel.insertBefore($custom); } else { $('body').append($panel); }

	// Always visible on/off indicator for headset mode (outside the panel, which is collapsed)
	var $btn = $('<button type="button" id="rge-headset-btn" style="' +
		'display:flex;align-items:center;justify-content:center;width:3.2em;height:3.2em;padding:0;' +
		'margin:0;border:2px solid #fff;border-radius:50%;color:#fff;cursor:pointer;line-height:0;' +
		'box-shadow:0 2px 8px rgba(0,0,0,0.5)">' +
		'<svg viewBox="0 0 24 24" width="60%" height="60%" style="display:block;vertical-align:baseline" ' +
		'fill="none" stroke="currentColor" ' +
		'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
		'<path d="M3 11v-1a9 9 0 0 1 18 0v1"/>' +
		'<rect x="1.5" y="10" width="3" height="6" rx="1" fill="currentColor"/>' +
		'<rect x="19.5" y="10" width="3" height="6" rx="1" fill="currentColor"/>' +
		// remote control between the ear cups: the headset buttons trigger actions, it is no mute switch
		'<rect x="9" y="10.5" width="6" height="12" rx="1.6" fill="rgba(0,0,0,0.25)"/>' +
		'<polygon points="10.7,12.4 10.7,15.4 13.3,13.9" fill="currentColor" stroke="none"/>' +
		'<circle cx="10.8" cy="18.6" r="0.9" fill="currentColor" stroke="none"/>' +
		'<circle cx="13.2" cy="18.6" r="0.9" fill="currentColor" stroke="none"/>' +
		'<line id="rge-headset-slash" x1="3" y1="3" x2="21" y2="21" stroke-width="1.6"/>' +
		'</svg></button>');
	// best consecutive time of the event, below the icon; independent of the icon option
	var $record = $('<div id="rge-record" aria-live="polite" style="' +
		'text-align:center;font-weight:bold;font-size:1.2em;margin-top:0.3em;display:none">');
	var showIcon = true;
	var record = {label: '', time: '', url: null, show: true};
	// centred in the page flow, between the timer clock and the race control bar
	var $wrap = $('<div id="rge-headset-wrap" style="display:flex;flex-direction:column;' +
		'align-items:center;margin:0.5em 0">').append($btn, $record);
	var $bar = $('#main_panel .control-set').first();
	if ($bar.length) { $wrap.insertBefore($bar); } else { $('main').first().prepend($wrap); }

	function updateRecord() {
		var visible = !!(record.show && record.time);
		$record.empty();
		if (visible) {
			var $time;
			// a time from a saved race links to its laps on the Marshal page (new tab: keeps headset mode here)
			if (typeof record.url === 'string' && record.url.indexOf('/marshal?') === 0) {
				$time = $('<a target="_blank" rel="noopener" style="color:inherit;text-decoration:underline">')
					.attr('href', record.url);
			} else {
				$time = $('<span>');
			}
			$record.append($('<span>').text(String(record.label || '') + ' '), $time.text(String(record.time)));
		}
		$record.toggle(visible);
		$btn.toggle(showIcon);
		$wrap.toggle(showIcon || visible);
	}

	function updateIndicator() {
		var label = headsetOn ? t('Headset mode on (click to switch off)')
			: t('Headset mode off (click to switch on)');
		$btn.css('background', !hasMediaSession ? '#777' : (headsetOn ? '#2e9e4f' : '#d03a3a'))
			.prop('disabled', !hasMediaSession)
			.attr({title: label, 'aria-label': label, 'aria-pressed': headsetOn ? 'true' : 'false'});
		// crossed-out icon while off, so the state is also visible without colour
		$btn.find('#rge-headset-slash').attr('visibility', headsetOn ? 'hidden' : 'visible');
	}

	function showMessage(text) {
		$('#rge-message').text(text || '');
	}

	function renderTexts() {
		$('#rge-headset-label').text(t('Media control'));
		$('#rge-headset-enable').text(t('Enable'));
		$('#rge-assign-heading').text(t('Action assignments'));
		$stopDiscard.find('.narrow').text(t('Stop/discard'));
		$stopDiscard.find('.wide').text(t('Stop and discard'));
		$('#rge-device-note').text(t('All settings in this section apply to this device only.'));
		updateIndicator();
		if (!hasMediaSession) {
			$('#rge-headset-msg').text(t('Media controls not supported in this browser'));
		}
	}

	function renderRows() {
		var $rows = $('#rge-rows').empty();
		actions.forEach(function (a) {
			var detecting = (detectId === a.id);
			var cmd = pending[a.id] || bindings[a.id];
			var shown;
			if (detecting && !pending[a.id]) {
				shown = t('Waiting for media command…');
			} else if (cmd) {
				shown = cmd;
			} else {
				shown = t('none');
			}
			var $row = $('<li class="rge-row">').attr('data-action', a.id);
			$row.append($('<div class="label-block">').append($('<label>').text(a.label)));
			var $controls = $('<div class="rge-controls" style="flex:none;width:20em;margin-left:0.5em">');
			$controls.append($('<span class="rge-cmd" style="display:block;margin-bottom:0.25em">').text(shown));
			$controls.append($('<button class="rge-detect">').text(t('Detect')));
			$controls.append(' ');
			$controls.append($('<button class="rge-save">').text(t('Save')).prop('disabled', !pending[a.id]));
			$controls.append(' ');
			$controls.append($('<button class="rge-clear">').text(t('Clear')));
			$row.append($controls);
			$rows.append($row);
		});
	}

	// ---- commands ----------------------------------------------------
	function keepAudioPlaying() {
		if (!headsetOn || !audio) { return; }
		var p;
		try {
			p = audio.play();
		} catch (e) {
			headsetFailed();
			return;
		}
		if (p && p.catch) { p.catch(headsetFailed); }
	}

	function headsetFailed() {
		if (!headsetOn) { return; }
		setHeadset(false);
		$('#rge-headset').prop('checked', false);
		showMessage(t('Could not start audio. Enable media control again.'));
	}

	function onCommand(cmd) {
		if (cmd === 'play' || cmd === 'pause') { cmd = 'playpause'; }
		if (headsetOn && audio && cmd === 'playpause') {
			keepAudioPlaying();
			try { navigator.mediaSession.playbackState = 'playing'; } catch (e) { /* ignore */ }
		}
		if (detectId !== null) {
			pending[detectId] = cmd;
			showMessage('');
			renderRows();
			return;
		}
		for (var id in bindings) {
			if (Object.prototype.hasOwnProperty.call(bindings, id) && bindings[id] === cmd) {
				socket.emit('rge_action', {action: id});
				return;
			}
		}
	}

	window.rgeSimulate = function (command) {
		onCommand(String(command));
	};

	function setHeadset(on) {
		if (on) {
			if (!audio) {
				audio = new Audio(SILENCE_URI);
				audio.loop = true;
				audio.addEventListener('pause', keepAudioPlaying);
			}
			headsetOn = true;
			keepAudioPlaying();
			try { navigator.mediaSession.playbackState = 'playing'; } catch (e) { /* ignore */ }
			COMMANDS.forEach(function (c) {
				try {
					navigator.mediaSession.setActionHandler(c, function () { onCommand(c); });
				} catch (e) { /* unsupported action */ }
			});
		} else {
			headsetOn = false;
			if (audio) { audio.pause(); }
			try { navigator.mediaSession.playbackState = 'none'; } catch (e) { /* ignore */ }
			COMMANDS.forEach(function (c) {
				try { navigator.mediaSession.setActionHandler(c, null); } catch (e) { /* unsupported action */ }
			});
		}
		$('#rge-headset').prop('checked', headsetOn);
		updateIndicator();
	}

	// ---- events ------------------------------------------------------
	$panel.on('change', '#rge-headset', function () {
		setHeadset($(this).prop('checked'));
	});

	$btn.on('click', function () {
		setHeadset(!headsetOn);
	});

	$panel.on('click', '.rge-detect', function () {
		var id = $(this).closest('.rge-row').attr('data-action');
		if (detectId === id) {
			delete pending[id];
			detectId = null;
		} else {
			if (detectId !== null) { delete pending[detectId]; }
			detectId = id;
		}
		showMessage('');
		renderRows();
	});

	$panel.on('click', '.rge-save', function () {
		var id = $(this).closest('.rge-row').attr('data-action');
		var cmd = pending[id];
		if (!cmd) { return; }
		for (var other in bindings) {
			if (Object.prototype.hasOwnProperty.call(bindings, other) && other !== id && bindings[other] === cmd) {
				showMessage(t('Command already bound to: {}').replace('{}', function () { return actionLabel(other); }));
				delete pending[id];
				detectId = null;
				renderRows();
				return;
			}
		}
		bindings[id] = cmd;
		saveBindings();
		delete pending[id];
		detectId = null;
		showMessage('');
		renderRows();
	});

	$panel.on('click', '.rge-clear', function () {
		var id = $(this).closest('.rge-row').attr('data-action');
		delete bindings[id];
		delete pending[id];
		saveBindings();
		detectId = null;
		showMessage('');
		renderRows();
	});

	if (!hasMediaSession) {
		$('#rge-headset').prop('disabled', true);
	}

	// ---- "Stop and discard" next to Save on the Run page --------------------
	// Opens RotorHazard's own discard confirmation. On confirm the race is stopped first and then
	// discarded through RotorHazard's own buttons, so the page state stays consistent.
	var pendingStopDiscard = false;
	var $stopDiscard = $('<button type="button" id="rge-stop-discard" disabled="disabled">' +
		'<span class="narrow"></span><span class="wide"></span></button>');
	var $save = $('#save_laps');
	if ($save.length) { $stopDiscard.insertAfter($save); }

	function syncStopDiscard() {
		$stopDiscard.prop('disabled', $('#stop_race').prop('disabled') !== false);
	}
	if ($('#stop_race').length) {
		new MutationObserver(syncStopDiscard).observe($('#stop_race')[0],
			{attributes: true, attributeFilter: ['disabled']});
	}
	syncStopDiscard();

	$stopDiscard.on('click', function () {
		if ($stopDiscard.prop('disabled')) { return; }
		pendingStopDiscard = true;
		$.magnificPopup.open({
			items: {src: '#discard_laps_confirm', type: 'inline'},
			callbacks: {close: function () { pendingStopDiscard = false; }}
		});
	});

	function stopThenDiscard() {
		$('#stop_race').trigger('click');
		var tries = 0;
		var timer = setInterval(function () {
			tries++;
			if (!$('#discard_laps').prop('disabled')) {
				clearInterval(timer);
				$('#confirm_discard_laps').trigger('click');
			} else if (tries > 50) {
				clearInterval(timer);  // nothing to discard (for example a race cancelled while staging)
			}
		}, 100);
	}

	// capture phase: runs before RotorHazard's own handler, which refuses to discard a running race
	var confirmButton = document.getElementById('confirm_discard_laps');
	if (confirmButton) {
		confirmButton.addEventListener('click', function (event) {
			if (!pendingStopDiscard) { return; }
			pendingStopDiscard = false;
			event.stopImmediatePropagation();
			$.magnificPopup.close();
			stopThenDiscard();
		}, true);
	}

	socket.on('rge_actions', function (msg) {
		actions = (msg && msg.actions) || [];
		texts = (msg && msg.texts) || {};
		showIcon = !msg || msg.show_icon !== false;
		if (msg && msg.record) { record = msg.record; }
		updateRecord();
		renderTexts();
		renderRows();
	});

	socket.on('rge_record', function (msg) {
		if (msg) {
			record = msg;
			updateRecord();
		}
	});

	socket.on('rge_speak', function (msg) {
		if (msg && msg.text) {
			speak('<div class="speech">' + esc(msg.text) + '</div>', true);
		}
	});

	renderTexts();
	socket.emit('rge_actions_get');
});
