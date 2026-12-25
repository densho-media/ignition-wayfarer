class_name WfSpokenGuide
extends RefCounted
## Spoken guidance: reads aloud what the screen already says, so the text on screen is its caption. A message comes before the standing
## guidance and stays on screen until it has been read out.

const SETTLED_S := 0.7

var speaking := ""
var _message := ""
var _guidance := ""
var _guidance_is_new := false
var _guidance_age_s := 0.0
var _speaks_a_message := false
var _listener: WfSceneSounds = null
var _brackets := RegEx.create_from_string("\\[([^\\[\\]\\n]{1,24})\\]")

func hear(listener: WfSceneSounds, dt: float) -> void:
	_listener = listener
	if listener.message != "":
		_message = listener.message
	_guidance_age_s += dt
	if without_numbers(listener.guidance) != without_numbers(_guidance):
		_guidance_is_new = listener.guidance != ""
		_guidance_age_s = 0.0
		if not _speaks_a_message:
			interrupt()
	_guidance = listener.guidance
	if speaking != "":
		listener.keep_on_screen(speaking)

func step(page_speaks: bool, wanted: bool, volume: float) -> void:
	if not page_speaks:
		speaking = ""
	if not wanted:
		interrupt()
		_message = ""
		return
	if _message != "":
		_say(_message, volume)
		_speaks_a_message = true
		_message = ""
	elif speaking == "" and _guidance_is_new and _guidance_age_s >= SETTLED_S:
		_say(_guidance, volume)
		_speaks_a_message = false
		_guidance_is_new = false

func interrupt() -> void:
	if speaking != "":
		speaking = ""
		WfWebPage.ask("window.wayfarerSound?.hush()")

func forget() -> void:
	interrupt()
	_message = ""
	_guidance = ""
	_guidance_is_new = false

func _say(text: String, volume: float) -> void:
	speaking = text
	WfWebPage.ask("window.wayfarerSound?.say(%s, %f)" % [JSON.stringify(as_spoken(text)), volume])

func as_spoken(text: String) -> String:
	return _brackets.sub(text, "$1", true).replace(" · ", ", ").replace("\n", ". ").strip_edges()

static func without_numbers(text: String) -> String:
	return "".join(Array(text.split("")).filter(func(letter): return not letter in "0123456789."))
