class_name WfGasGauge
extends Control
## The nitrogen on the visitor's back, drawn as its bottles: how full they are, what the thrusters take now, what the way home needs, and
## how the personal drone with full bottles is getting on. It reads the scene and never changes it.

const PAD_PX := 9.0
const HULL := Color(0.62, 0.68, 0.74)
const GLASS := Color(0.10, 0.13, 0.17, 0.95)
const INK := Color(0.93, 0.96, 1.0)
const SOFT_INK := Color(0.72, 0.79, 0.86)
const HOME_MARK := Color(1.0, 0.95, 0.75)
const FLOW_SETTLES_S := 0.35
const FLOW_SHOWN_FROM_G_S := 0.05
const WIDE := {"bottle": Vector2(26, 84), "gap": 7.0, "share_px": 26, "line_px": 14, "text_w": 150.0}
const SMALL := {"bottle": Vector2(13, 42), "gap": 4.0, "share_px": 18, "line_px": 12, "text_w": 104.0}

var ops
var _tank: WfN2Tank
var _used_before_kg := 0.0
var _seen_at_s := 0.0
var _flow_g_s := 0.0
var _action: RichTextLabel

func _init(o) -> void:
	ops = o
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_action = WfKeyText.label(14, INK, false)
	add_child(_action)

func watch(tank: WfN2Tank) -> void:
	var passed_s: float = ops.t_sim - _seen_at_s
	if tank != _tank or passed_s < 0.0:
		_tank = tank
		_flow_g_s = 0.0
	elif passed_s > 0.0:
		var now_g_s := (tank.used_kg - _used_before_kg) * 1000.0 / passed_s
		_flow_g_s = lerpf(_flow_g_s, now_g_s, 1.0 - exp(-passed_s / FLOW_SETTLES_S))
	_used_before_kg = tank.used_kg
	_seen_at_s = ops.t_sim
	_action.text = WfKeyText.rich(_what_the_drone_does())
	_action.visible = _action.text != ""
	custom_minimum_size = _size_px()
	size = custom_minimum_size
	_action.position = Vector2(PAD_PX, PAD_PX + _form()["bottle"].y + 6.0)
	queue_redraw()

func _form() -> Dictionary:
	return SMALL if WfInput.compact() else WIDE

func _bottle_count() -> int:
	return int(ops.backpack.spec["gas"]["tanks"]) if ops.backpack.worn or ops.docked else 1

func _size_px() -> Vector2:
	var form := _form()
	var wide: float = PAD_PX * 2.0 + _bottle_count() * (form["bottle"].x + form["gap"]) + 6.0 + form["text_w"]
	var high: float = PAD_PX * 2.0 + form["bottle"].y
	if _action.visible:
		high += _action.get_content_height() + 6.0
		wide = maxf(wide, _action.get_content_width() + PAD_PX * 2.0)
	return Vector2(wide, high)

func _what_the_drone_does() -> String:
	if not ops.backpack.worn:
		return ""
	if ops.refill_drone.status() != "":
		return ops.refill_drone.status()
	return "%s calls your drone" % ops.key("evaops.help") if ops.refill_drone.worth_a_call() and not WfInput.compact() else ""

func _home_share() -> float:
	return clampf(ops.way_home_kg() / _tank.usable_full(), 0.0, 1.0) if ops.backpack.worn else 0.0

func _draw() -> void:
	if _tank == null:
		return
	draw_style_box(WfKeyText.dark_panel(), Rect2(Vector2.ZERO, size))
	var form := _form()
	var share := _tank.fraction()
	var x := PAD_PX
	for i in _bottle_count():
		_draw_bottle(Rect2(Vector2(x, PAD_PX), form["bottle"]), share)
		x += form["bottle"].x + form["gap"]
	x += 6.0
	var colour := WfGasBottle.color_of(share)
	var line: int = form["line_px"]
	var y: float = PAD_PX + form["share_px"] * 0.86
	_write("%d %%" % roundi(share * 100.0), Vector2(x, y), form["share_px"], colour)
	y += line + 6.0
	if not WfInput.compact():
		_write("%.1f of %.1f kg" % [_tank.usable(), _tank.usable_full()], Vector2(x, y), line, INK)
		y += line + 5.0
	_write(_flow(), Vector2(x, y), line, INK if _flow_g_s > FLOW_SHOWN_FROM_G_S else SOFT_INK)
	if not WfInput.compact() and _home_share() > 0.0:
		_write("Way home %.1f kg" % ops.way_home_kg(), Vector2(x + 12.0, y + line + 5.0), line, HOME_MARK)
		_mark(Vector2(x + 8.0, y + line * 0.62 + 5.0))

func _flow() -> String:
	return "Using %.0f g/s" % maxf(1.0, _flow_g_s) if _flow_g_s > FLOW_SHOWN_FROM_G_S else "Not in use" if not WfInput.compact() else "Nitrogen"

func _write(text: String, at: Vector2, px: int, colour: Color) -> void:
	var font := get_theme_default_font()
	draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, px, 4, Color(0, 0, 0, 0.85))
	draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, px, colour)

func _draw_bottle(at: Rect2, share: float) -> void:
	var neck := Vector2(at.size.x * 0.36, at.size.y * 0.07)
	draw_rect(Rect2(Vector2(at.get_center().x - neck.x * 0.5, at.position.y), neck), HULL)
	var body := Rect2(at.position + Vector2(0, neck.y), at.size - Vector2(0, neck.y))
	draw_style_box(_rounded(HULL, body.size.x * 0.46), body)
	var inside := body.grow(-2.0)
	draw_style_box(_rounded(GLASS, inside.size.x * 0.46), inside)
	var filled := inside.size.y * clampf(share, 0.0, 1.0)
	if filled > 1.0:
		var gas := _rounded(WfGasBottle.color_of(share), minf(inside.size.x * 0.46, filled * 0.5))
		draw_style_box(gas, Rect2(Vector2(inside.position.x, inside.end.y - filled), Vector2(inside.size.x, filled)))
	if _home_share() > 0.0:
		_mark(Vector2(body.position.x - 1.0, inside.end.y - inside.size.y * _home_share()))
		draw_line(Vector2(inside.position.x, inside.end.y - inside.size.y * _home_share()), Vector2(inside.end.x, inside.end.y - inside.size.y * _home_share()), HOME_MARK, 1.5)

func _mark(tip: Vector2) -> void:
	draw_colored_polygon(PackedVector2Array([tip, tip + Vector2(-6, -4), tip + Vector2(-6, 4)]), HOME_MARK)

static func _rounded(colour: Color, radius: float) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = colour
	box.set_corner_radius_all(int(radius))
	return box
