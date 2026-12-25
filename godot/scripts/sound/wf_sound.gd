extends Node
## The ship's sound (autoload WfSound): what the visitor hears, in words, by voice or as captions, and the switches for it. Everything is
## silent until switched on, and the sound maker (web/play/sound.js) is only downloaded then. The scenes know nothing of sound: a
## listener (WfSceneSounds) per perspective watches what is happening there and names what ears or suit can sense.

signal changed

const BROWSER_KEY := "wayfarer-sound"
const SETTINGS_PATH := "user://wayfarer_sound.cfg"
const AUDIBLE := ["ship", "suit", "cue", "voice"]
const FIRST_CHOICE := ["ship", "suit"]
const VOLUMES := [0.25, 0.5, 0.9]
const VOLUME_NAMES := ["quiet", "medium", "loud"]
const ROWS := [["on", "All sound"], ["volume", "Volume"], ["ship", "Ship and machines"], ["suit", "Suit and radio"],
	["cue", "Departure music"], ["voice", "Spoken guidance"], ["captions", "Sound captions"]]
const ABOUT := "Inside, sound comes through the air. Outside there is none: you hear your suit, your radio and what your hands and boots touch. Every sound is computed here, none is a recording."
const TELL_EVERY_S := 0.06
const PAGE_HAS_NO_VOICE := 2
const PAGE_SPEAKS := 1
const CAPTION_SHOWN_S := 3.5
const CAPTIONS_AT_ONCE := 2

var on := false
var volume := 1
var chosen := {"ship": true, "suit": true, "cue": false, "voice": false}
var captions := false
var listener: WfSceneSounds = null
var caption_lines: Array = []           # [{text, left_s}], the newest last
var told: Array = []                    # the last sounds named, for the checks
var voice_missing := false
var guide := WfSpokenGuide.new()
var _scene: Node = null
var _since_told_s := 0.0
var _waiting_events: Array = []

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_take(JSON.parse_string(WfWebPage.kept(BROWSER_KEY, SETTINGS_PATH)))
	changed.emit()

func _take(kept) -> void:
	if not kept is Dictionary:
		return
	on = bool(kept.get("on", on))
	volume = clampi(int(kept.get("volume", volume)), 0, VOLUMES.size() - 1)
	captions = bool(kept.get("captions", captions))
	for channel in AUDIBLE:
		chosen[channel] = bool(kept.get(channel, chosen[channel]))

func settings() -> Dictionary:
	return {"on": on, "volume": volume, "captions": captions}.merged(chosen)

func plays(channel: String) -> bool:
	return on and chosen[channel]

func value_text(row: String) -> String:
	match row:
		"on": return "on" if on else "off"
		"volume": return VOLUME_NAMES[volume]
		"captions": return "on" if captions else "off"
		"voice": return "no voice on this device" if voice_missing and plays("voice") else "on" if plays("voice") else "off"
	return "on" if plays(row) else "off"

func row_text(row: Array) -> String:
	return "%s: %s" % [row[1], value_text(row[0])]

## One press on a row. While all is silent, a channel's switch starts that one alone.
func press(row: String) -> void:
	match row:
		"on": _switch_all(not on)
		"volume": volume = (volume + 1) % VOLUMES.size()
		"captions": captions = not captions
		_: _switch_channel(row)
	WfWebPage.keep(BROWSER_KEY, SETTINGS_PATH, JSON.stringify(settings()))
	changed.emit()
	_tell()

func _switch_all(to: bool) -> void:
	on = to
	if on and not AUDIBLE.any(func(channel): return chosen[channel]):
		for channel in FIRST_CHOICE:
			chosen[channel] = true

func _switch_channel(channel: String) -> void:
	if not on:
		for other in AUDIBLE:
			chosen[other] = false
		on = true
	chosen[channel] = not chosen[channel]
	on = AUDIBLE.any(func(other): return chosen[other])

func _process(dt: float) -> void:
	_age_captions(dt)
	if not on and not captions:
		_scene = null
		listener = null
		return
	_follow_the_scene()
	if listener == null:
		return
	_since_told_s += dt
	if _since_told_s < TELL_EVERY_S:
		return
	if not get_tree().paused or listener.voices.is_empty():
		listener.listen(_since_told_s)
		_note(listener.events)
		_waiting_events += listener.events
		guide.hear(listener, _since_told_s)
	_tell()

func _follow_the_scene() -> void:
	var now := get_tree().current_scene
	if now == _scene and is_instance_valid(_scene):
		return
	_scene = now
	_waiting_events.clear()
	guide.forget()
	listener = _listener_for(now)

func _listener_for(scene: Node) -> WfSceneSounds:
	if scene is WfExcursion:
		return WfWalkSounds.new(scene)
	if scene is WfEvaOps:
		return WfSpacewalkSounds.new(scene)
	if scene != null and scene.scene_file_path == WfSession.SCENES["helm"]:
		return WfHelmSounds.new(scene)
	return null

func still() -> bool:
	return get_tree().paused and not WfInput.overlay.state == "sound" and not WfInput.touch.mode == "sound"

## Names every sound to the page's sound maker. A voice left out of a frame fades away, so nothing can go on by itself or play twice.
func _tell() -> void:
	_since_told_s = 0.0
	var frame := {"audible": on, "still": still(), "volume": VOLUMES[volume], "channels": {"ship": plays("ship"), "suit": plays("suit"), "cue": plays("cue")},
		"voices": listener.voices if listener != null else [], "events": _waiting_events}
	_waiting_events = []
	if frame["still"]:
		guide.interrupt()
	var said := _answer(frame)
	voice_missing = said == PAGE_HAS_NO_VOICE
	if on or said == PAGE_SPEAKS:
		guide.step(said == PAGE_SPEAKS, plays("voice") and not voice_missing and not frame["still"], VOLUMES[volume])

func _answer(frame: Dictionary) -> int:
	var spoken = WfWebPage.ask("window.wayfarerSound ? window.wayfarerSound.tell(%s) : (%s && window.wayfarerLoadSound?.(), 0)" % [
		JSON.stringify(frame), "true" if on else "false"])
	return int(spoken) if spoken != null else 0

func _note(events: Array) -> void:
	told = (told + events.map(func(e): return e["kind"])).slice(-40)
	if not captions:
		return
	for line in listener.take_captions():
		caption_lines = caption_lines.filter(func(shown): return shown["text"] != line)
		caption_lines.append({"text": line, "left_s": CAPTION_SHOWN_S})
	caption_lines = caption_lines.slice(-CAPTIONS_AT_ONCE)

func _age_captions(dt: float) -> void:
	for line in caption_lines:
		line["left_s"] -= dt
	caption_lines = caption_lines.filter(func(line): return line["left_s"] > 0.0 and captions)

func caption_text() -> String:
	return "\n".join(caption_lines.map(func(line): return line["text"]))
