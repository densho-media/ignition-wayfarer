class_name WfMemoryLimit
extends RefCounted
## What may stay loaded beside the view on the screen. A browser gives no warning before it ends a page that uses too much memory, so phones
## keep nothing extra, and a tab whose last visit died without saying goodbye (web/play/shell.html counts them) keeps less: first without the
## spacewalk, then without any other view.

static var _visits_died := -1
static var _keeps_views := -1

static func has_room_for_views() -> bool:
	if _keeps_views < 0:
		_keeps_views = int(not WfInput.touch.primary and visits_died() < 2)
	return _keeps_views == 1

static func has_room_for(view: String) -> bool:
	return view != "exterior" or visits_died() == 0

static func visits_died() -> int:
	if _visits_died < 0:
		_visits_died = _told_visits_died()
	return _visits_died

static func _told_visits_died() -> int:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--visits-died="):
			return int(a.trim_prefix("--visits-died="))
	var died = WfWebPage.ask("window.wayfarerVisitsDied || 0")
	return int(died) if died != null else 0
