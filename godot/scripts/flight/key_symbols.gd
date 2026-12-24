class_name WfKeySymbols
## Key prompts drawn as the symbols on the keys: the arrow keys as arrows (the packaged font has no arrow glyphs), comma and full stop as
## themselves.

const ARROWS := {"Up arrow": "up", "Down arrow": "down", "Left arrow": "left", "Right arrow": "right"}
const SIGNS := {"Full stop": ".", "Comma": ","}

static func rich(text: String, icon_px: int) -> String:
	var plain := text
	for word in SIGNS:
		plain = plain.replace("[%s]" % word, "[%s]" % SIGNS[word])
	var out := WfKeyText.rich(plain)
	for word in ARROWS:
		out = out.replace(" %s [/color]" % word, " [img=%dx%d color=%s]res://textures/keys/%s.svg[/img] [/color]" % [icon_px, icon_px,
			WfReviewGuide.C_NEXT_TEXT.to_html(false), ARROWS[word]])
	return out
