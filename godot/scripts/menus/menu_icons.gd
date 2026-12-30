class_name WfMenuIcons
## The one icon family of the game's menus, drawn on a 24-unit grid with one line width like the website's (tools/wos.py ICONS). They are
## vectors, so they stay sharp at every screen density.

const LINE_WIDTH := 1.7
const DRAWN := {
	"map": '<ellipse cx="12" cy="12" rx="9.5" ry="5"/><ellipse cx="12" cy="12" rx="5" ry="2.4"/><circle cx="12" cy="12" r="1" fill="#fff"/><circle cx="20" cy="9.6" r="1.7" fill="#fff"/>',
	"ship": '<path d="M4 12h15.5M19.5 6.5v11M4 9v6M6.5 10.5v3"/><ellipse cx="13.5" cy="12" rx="1.8" ry="5"/>',
	"ship_map": '<path d="M3 9.5l6-3 6 3 6-3v11l-6 3-6-3-6 3zM9 6.5v11M15 9.5v11"/>',
	"look": '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/>',
	"course": '<path d="M4 18c3-9 9-13 16-13"/><circle cx="4" cy="18" r="1.5"/><path d="M16.5 3.5L20 5l-1.5 3.5"/>',
	"back": '<path d="M9.5 5L4.5 10l5 5"/><path d="M4.5 10H15a5 5 0 0 1 0 10h-3"/>',
	"berth": '<path d="M4 4v16h16V4M4 9h3M4 14h3M20 9h-3M20 14h-3"/><path d="M12 3.5v9M8.8 9.5l3.2 3.2 3.2-3.2"/>',
	"pause": '<circle cx="12" cy="12" r="8.5"/><path d="M9.8 8.8v6.4M14.2 8.8v6.4"/>',
	"run": '<circle cx="12" cy="12" r="8.5"/><path d="M10 8.3l5.6 3.7-5.6 3.7z"/>',
	"up": '<path d="M12 20V5M6 11l6-6 6 6"/>',
	"down": '<path d="M12 4v15M6 13l6 6 6-6"/>',
	"up_down": '<path d="M8 20V5M4 9l4-4 4 4M16 4v15M12 15l4 4 4-4"/>',
	"film": '<rect x="3" y="8" width="12" height="10" rx="2"/><path d="M15 12l6-3v8l-6-3M6 8l2-4h6"/>',
	"watch": '<path d="M3 17.5L15.5 8l2.7 3.6L5.7 21zM15 7.4l3.4-2.6 4 5.3-3.4 2.6"/><path d="M4 4.5h.1M8 3h.1M10.5 6.5h.1"/>',
	"clear": '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/><circle cx="12" cy="12" r="1.2" fill="#fff"/>',
	"outside": '<circle cx="12" cy="9.5" r="6"/><rect x="8.5" y="7.5" width="7" height="4.5" rx="2"/><path d="M5 20.5c.6-3 2.2-4.6 4-5.2M19 20.5c-.6-3-2.2-4.6-4-5.2"/>',
	"inside": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="2"/><path d="M12 3.5V10M12 14v6.5M3.5 12H10M14 12h6.5"/>',
	"helm": '<path d="M4 19h16M7 19l1.2-4h7.6L17 19M12 15V8"/><circle cx="12" cy="5.8" r="2.3"/>',
	"readings": '<path d="M4.5 17.5a8.5 8.5 0 1 1 15 0"/><path d="M12 14.5l4-5.5"/><circle cx="12" cy="14.5" r="1"/>',
	"backpack": '<rect x="6" y="7" width="12" height="13" rx="3"/><path d="M9 7V5a3 3 0 0 1 6 0v2M9.5 12h5v4h-5zM3 11v5M21 11v5"/>',
	"speed": '<path d="M4.5 6l6 6-6 6M12 6l6 6-6 6"/>',
	"pointer": '<circle cx="12" cy="12" r="8.5"/><path d="M15.8 8.2l-2.3 5.3-5.3 2.3 2.3-5.3z"/>',
	"flight": '<path d="M20.5 3.5L3.5 11l6.5 3 3 6.5z"/><path d="M10 14l4-4"/>',
	"hands": '<path d="M8 12V5.5a1.5 1.5 0 0 1 3 0V11M11 10.5v-6a1.5 1.5 0 0 1 3 0V11M14 11V6.5a1.5 1.5 0 0 1 3 0V14c0 4-2.2 6.5-5.5 6.5-3 0-4.3-1.3-6-4L3.8 13.2a1.5 1.5 0 0 1 2.5-1.6L8 13.5"/>',
	"attitude": '<circle cx="12" cy="12" r="8.5"/><path d="M3.8 14c4-3 12.4-3 16.4 0"/><path d="M12 7.5v5M10 12.5h4"/>',
	"position": '<circle cx="12" cy="12" r="5.5"/><path d="M12 2.5v5M12 16.5v5M2.5 12h5M16.5 12h5"/>',
	"drone": '<rect x="8.5" y="9" width="7" height="6" rx="1.5"/><path d="M8.5 10L4 6.5M15.5 10L20 6.5M8.5 14L4 17.5M15.5 14l4.5 3.5M2.5 6.5h3M18.5 6.5h3M2.5 17.5h3M18.5 17.5h3"/>',
	"alert": '<path d="M12 4l9 16H3z"/><path d="M12 10v4.5M12 17.2v.1"/>',
	"flame": '<path d="M12 3c.5 3.5 5.5 5.5 5.5 11a5.5 5.5 0 0 1-11 0c0-2.5 1.2-3.8 2.3-5 .4 1.5 1 2.2 1.9 2.5C10.5 8 10.8 5.5 12 3z"/>',
	"rules": '<path d="M6 3.5h8l4 4v13H6z"/><path d="M14 3.5v4h4M9 12h6M9 15.5h6"/>',
	"again": '<path d="M19.5 12a7.5 7.5 0 1 1-2.3-5.4"/><path d="M20 3.5v4.5h-4.5"/>',
	"flag": '<path d="M6 21V4M6 5h11.5l-2.5 3.7 2.5 3.8H6"/>',
	"stick": '<circle cx="12" cy="12" r="8.5"/><circle cx="14.5" cy="9.8" r="3.2" fill="#fff"/>',
	"tips": '<path d="M9 17c0-2.5-3-3.7-3-7.5a6 6 0 0 1 12 0c0 3.8-3 5-3 7.5zM9.5 20h5"/>',
	"picture": '<rect x="3.5" y="5" width="17" height="14" rx="2"/><path d="M4 16l5-5 4 4 2.5-2.5L20 17"/><circle cx="15.5" cy="9" r="1.3"/>',
	"lessons": '<path d="M2.5 9.5L12 5l9.5 4.5L12 14z"/><path d="M6.5 11.5V16c2.5 2.5 8.5 2.5 11 0v-4.5M21.5 9.5V15"/>',
	"keys": '<rect x="2.5" y="6.5" width="19" height="11" rx="2"/><path d="M6 10h.1M9.5 10h.1M13 10h.1M16.5 10h.1M7.5 14h9"/>',
	"expand": '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
	"plus": '<path d="M12 5v14M5 12h14"/>',
	"minus": '<path d="M5 12h14"/>',
	"close": '<path d="M6 6l12 12M18 6L6 18"/>',
	"tasks": '<rect x="5" y="4.5" width="14" height="16" rx="2"/><path d="M9 3.5h6v2.5H9zM8.5 11l1.5 1.5 2.5-3M8.5 16.5h7"/>',
	"more": '<circle cx="5.5" cy="12" r="1.3" fill="#fff"/><circle cx="12" cy="12" r="1.3" fill="#fff"/><circle cx="18.5" cy="12" r="1.3" fill="#fff"/>',
	"sections": '<path d="M7 4v16"/><circle cx="7" cy="6" r="2.2" fill="#fff"/><circle cx="7" cy="12" r="2.2" fill="#fff"/><circle cx="7" cy="18" r="2.2" fill="#fff"/><path d="M12 6h8M12 12h8M12 18h8"/>',
	"picture_cut": '<path d="M4 16l5-5 4 4 2.5-2.5L20 17"/><path d="M3.5 8V5h3M17.5 5h3v3M20.5 16v3h-3M6.5 19h-3v-3"/>',
	"depth": '<rect x="3.5" y="8.5" width="11" height="11" rx="1.5"/><path d="M7 8.5V6a1.5 1.5 0 0 1 1.5-1.5H19A1.5 1.5 0 0 1 20.5 6v10a1.5 1.5 0 0 1-1.5 1.5h-4.5"/>',
	"save": '<path d="M12 4v11M7.5 11l4.5 4.5 4.5-4.5M4.5 19.5h15"/>',
	"settings": '<path d="M4 7h10M18 7h2M4 12h4M12 12h8M4 17h12"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="17" r="2"/>',
	"sound": '<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 9a4.2 4.2 0 0 1 0 6M18 6.5a7.8 7.8 0 0 1 0 11"/>',
	"silent": '<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 9.5l5 5M20.5 9.5l-5 5"/>',
	"volume": '<path d="M4 19h2.5v-4H4zM9 19h2.5V11.5H9zM14 19h2.5V8H14zM19 19h2V4.5h-2z"/>',
	"machines": '<circle cx="12" cy="12" r="3"/><path d="M12 3.5v3M12 17.5v3M3.5 12h3M17.5 12h3M6 6l2.1 2.1M15.9 15.9L18 18M18 6l-2.1 2.1M8.1 15.9L6 18"/>',
	"ear": '<path d="M7 10a5 5 0 0 1 10 0c0 3.5-3.5 4-3.5 7a3 3 0 0 1-5.5 1.5"/><path d="M10 10.5a2 2 0 0 1 4 0c0 1.5-1.8 1.5-1.8 3"/>',
	"music": '<circle cx="7.5" cy="17.5" r="2.5"/><circle cx="17" cy="15.5" r="2.5"/><path d="M10 17.5V6.5l9.5-2v11"/>',
	"voice": '<path d="M4 5h16v11h-8.5L7 20v-4H4z"/><path d="M8 9.3h8M8 12.3h5"/>',
	"captions": '<rect x="3" y="5.5" width="18" height="13" rx="2"/><path d="M10.5 10.3a2.2 2.2 0 1 0 0 3.4M17 10.3a2.2 2.2 0 1 0 0 3.4"/>',
	"ball": '<circle cx="16.5" cy="16.5" r="3.5"/><path d="M5 4c1 6 4 10 7.5 11.5M3 21h18" stroke-dasharray="2.4 2.6"/>',
	"leaf": '<path d="M5 19c0-9 5-14 15-14 0 10-5 14.5-12 13.5"/><path d="M5 19c2.5-5 6-8 10-9.5"/>',
	"inspect": '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5M10.5 8v5M8 10.5h5"/>',
	"drone_home": '<rect x="13" y="4" width="6" height="5" rx="1.2"/><path d="M13 5l-3-2M19 5l3-2M13 8.5l-3 2M19 8.5l3 2"/><path d="M11 13c-4 0-6 2-6 6.5M2.5 17l2.5 3 2.8-2.8"/>',
	"cold": '<path d="M12 3v18M4.2 7.5l15.6 9M19.8 7.5l-15.6 9M9.5 4.5L12 7l2.5-2.5M9.5 19.5L12 17l2.5 2.5"/>',
	"dish": '<path d="M5 9.5c-1 5 4.5 10.5 9.5 9.5zM9.7 14.3l3.8-3.8M7.5 18L6 21h6"/><path d="M14 6.5a4 4 0 0 1 3.5 3.5M14.5 3a7.5 7.5 0 0 1 6.5 6.5"/>',
	"sunlight": '<circle cx="12" cy="12" r="4"/><path d="M12 3v2.5M12 18.5V21M3 12h2.5M18.5 12H21M5.6 5.6l1.8 1.8M16.6 16.6l1.8 1.8M18.4 5.6l-1.8 1.8M7.4 16.6l-1.8 1.8"/>',
	"return": '<circle cx="4.5" cy="12" r="1.5"/><circle cx="19.5" cy="12" r="1.5"/><path d="M5.5 9.5C8 5.5 16 5.5 18 9M18.5 14.5c-2.5 4-10.5 4-12.5.5M18.3 5.8L18 9l-3.2-.4M5.7 18.2L6 15l3.2.4"/>',
	"grain": '<path d="M14 3v18M17.5 5v14"/><circle cx="4" cy="12" r="1.3" fill="#fff"/><path d="M6.5 12H12M12 12l-3.5-4M12 12l-3.5 4"/>',
	"distance": '<circle cx="4.5" cy="12" r="2"/><circle cx="19.5" cy="12" r="1.3"/><path d="M8 12h1M11 12h1M14 12h1M17 12h.1"/>',
	"why": '<circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.6a2.5 2.5 0 1 1 3.6 2.2c-.8.4-1.2 1-1.2 1.8M12 16.6v.2"/>',
	"science": '<path d="M9.5 3.5h5M10.5 3.5v6L5 18.5a1.4 1.4 0 0 0 1.2 2h11.6a1.4 1.4 0 0 0 1.2-2l-5.5-9v-6M8 15h8"/>',
	"leave": '<path d="M10 4H5v16h5M14 8l4.5 4-4.5 4M18 12H9"/>',
	"clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5.3l3.5 2"/>',
	"tank": '<rect x="7" y="4" width="10" height="16" rx="4"/><path d="M7 13c2 1.2 3.5-1.2 5 0s3 1.2 5 0"/>',
	"ruler": '<rect x="2.5" y="8.5" width="19" height="7" rx="1"/><path d="M6.5 8.5v3M10.2 8.5v4M13.8 8.5v3M17.5 8.5v4"/>',
	"orbit": '<circle cx="12" cy="12" r="3.5"/><ellipse cx="12" cy="12" rx="9.5" ry="4.3" transform="rotate(-25 12 12)"/><circle cx="20" cy="7.3" r="1.3" fill="#fff"/>',
	"berths": '<path d="M3.5 6v13M3.5 16h17v3M20.5 16v-3a3 3 0 0 0-3-3H9.5v6"/><circle cx="6.5" cy="12" r="1.5"/>',
	"workshop": '<path d="M14.5 6.5a4 4 0 0 1 5-1l-2.8 2.8 1.5 1.5L21 7a4 4 0 0 1-5.5 5L8 19.5 4.5 16 12 8.5"/>',
	"ladder": '<path d="M7.5 3v18M16.5 3v18M7.5 7h9M7.5 11h9M7.5 15h9M7.5 19h9"/>',
	"float": '<circle cx="12" cy="5" r="2"/><path d="M12 8.5v5M12 9.5l-6-3M12 9.5l6-3M12 13.5l-4 5M12 13.5l5 4"/>',
	"lap": '<path d="M12 4a8 8 0 1 1-7.5 5.2"/><path d="M3.5 4.5l1 4.9 4.8-1.2"/>',
	"people": '<circle cx="9" cy="8" r="3"/><path d="M3.5 19.5c.4-4 2.5-6 5.5-6s5.1 2 5.5 6"/><path d="M15.5 5.3a3 3 0 0 1 0 5.4M17 13.9c2.1.8 3.3 2.7 3.5 5.6"/>',
	"light": '<path d="M7 4h10l3 8H4zM12 12v5"/><path d="M8.5 20.5h7M12 17v3.5"/>',
	"drift": '<path d="M3 9c3-3 6-3 9 0s6 3 9 0M3 15.5c3-3 6-3 9 0s6 3 9 0"/>',
	"next": '<path d="M5 12h14M13 6l6 6-6 6"/>',
	"previous": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
	"walk": '<circle cx="13" cy="4.5" r="1.8"/><path d="M12.5 8l-1.5 6 3.5 2.5 1 4.5M11 14l-3.5 6.5M12.5 8.5L9 10l-1 3M13 9l2 2.5 2.5.5"/>',
	"boots": '<path d="M8 3.5h6v9l5 2.5v4H8zM8 16h11"/><path d="M5 21.5h15"/>',
	"tether": '<circle cx="5" cy="5.5" r="2"/><path d="M6.5 7c1 6 6 2 7 6s5 1 5 5"/><rect x="16" y="17" width="5" height="4" rx="1.2"/>',
	"fan": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="1.4" fill="#fff"/><path d="M12 10.6c-2.6-1.4-2.6-4.4-.4-5.2 2 .4 2.2 3.2.4 5.2M13.2 12.7c2.5-1.6 5.1 0 4.7 2.3-1.4 1.6-3.9.4-4.7-2.3M10.8 12.7c.1 3-2.6 4.4-4.4 2.9-.6-2 1.7-3.5 4.4-2.9"/>',
	"pump": '<circle cx="12" cy="13" r="7"/><path d="M8.4 9.5L17.5 13l-9.1 3.5zM12 6V3h7"/>',
	"cooler": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M7.5 4v11a2 2 0 0 0 4 0V9a2 2 0 0 1 4 0v11"/>',
	"heat_pump": '<path d="M7 19.5V6M3.8 9.2L7 6l3.2 3.2"/><path d="M14 16.5c2-1.6 4.5 1.6 6.5 0M14 12c2-1.6 4.5 1.6 6.5 0M14 7.5c2-1.6 4.5 1.6 6.5 0"/>',
	"bed": '<rect x="5" y="4" width="14" height="16" rx="2"/><path d="M8.5 8h.1M12 8h.1M15.5 8h.1M10.2 11h.1M13.8 11h.1M8.5 14h.1M12 14h.1M15.5 14h.1M10.2 17h.1M13.8 17h.1"/>',
	"plug": '<path d="M9 3.5v5M15 3.5v5M6.5 8.5h11V12a5.5 5.5 0 0 1-11 0zM12 17.5v3.5"/>',
	"battery": '<rect x="3" y="7.5" width="16" height="9" rx="2"/><path d="M21.5 10.5v3M7 10.5v3M10.5 10.5v3M14 10.5v3"/>',
	"atom": '<circle cx="12" cy="12" r="1.8" fill="#fff"/><ellipse cx="12" cy="12" rx="9" ry="3.6"/><ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(60 12 12)"/><ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(120 12 12)"/>',
	"converter": '<path d="M4 19.5L20 4.5"/><path d="M4.5 7h6M4.5 10h6M14 17c1.2-2 2.4-2 3.3 0s2 2 3.2 0"/>',
	"tie": '<path d="M3 12h5M16 12h5M8 12l7.5-4.5"/><circle cx="8" cy="12" r="1.5" fill="#fff"/><circle cx="16" cy="12" r="1.5" fill="#fff"/>',
	"filter": '<path d="M4 5h16l-6 7.5V19l-4 1.5v-8z"/>',
	"pot": '<path d="M4 10h16M6 10v7.5a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V10M9 6.5c0-1.5 1.5-1.5 1.5-3M13.5 6.5c0-1.5 1.5-1.5 1.5-3"/>',
	"screen": '<rect x="3.5" y="5" width="17" height="11.5" rx="1.5"/><path d="M9 20h6M12 16.5V20M7 12.5l2.5-3 2.5 2 4-4"/>',
	"shelf": '<path d="M4 4v16M20 4v16M4 11h16M4 18.5h16"/><rect x="7" y="6" width="4" height="5"/><rect x="12.5" y="13.5" width="5" height="5"/>',
	"shut": '<circle cx="12" cy="12" r="8.5"/><path d="M6.2 17.8L17.8 6.2"/>',
	"part_out": '<path d="M5 13v6.5h14V13M12 15V4M8 8l4-4 4 4"/>',
	"part_in": '<path d="M5 13v6.5h14V13M12 4v11M8 11l4 4 4-4"/>',
	"bag": '<path d="M9 7c-3 2.5-4.5 5.5-4.5 8.5 0 3 2 5 7.5 5s7.5-2 7.5-5c0-3-1.5-6-4.5-8.5zM9 7h6M9.5 7L8 3.5h8L14.5 7"/>',
	"mushroom": '<path d="M3.5 11.5C4 6.5 7.5 4 12 4s8 2.5 8.5 7.5zM9.5 11.5V18a2.5 2.5 0 0 0 5 0v-6.5"/>',
	"plate": '<ellipse cx="12" cy="13" rx="9.5" ry="5"/><ellipse cx="12" cy="12.4" rx="5.5" ry="2.6"/>',
	"jar": '<path d="M7.5 7.5h9v-3h-9zM7.5 7.5C6 8.5 5.5 9.5 5.5 11v7a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2v-7c0-1.5-.5-2.5-2-3.5M5.5 13h13"/>',
	"dot": '<circle cx="12" cy="12" r="4"/>',
}

const OF_ACTION := {
	"helm.go": "course", "helm.table": "map", "helm.preview": "look", "helm.pause": "pause", "helm.back": "back", "helm.berth": "berth", "helm.practice": "cold", "helm.use": "tasks",
	"helm.ops": "more", "helm.throttle_up": "flame", "helm.throttle_down": "flame", "helm.yaw_left": "previous", "helm.yaw_right": "next", "helm.pitch_up": "up", "helm.pitch_down": "down",
	"helm.warp_up": "speed", "helm.warp_down": "clock", "helm.guide": "pointer", "helm.view": "watch", "helm.skip": "next", "helm.camera": "film",
	"helm.steer": "stick", "helm.keep": "close", "helm.map": "map", "helm.clear": "clear", "helm.test": "ruler", "helm.reset": "berth", "helm.outside": "outside", "helm.inside": "inside",
	"exc.use": "hands", "exc.ops": "settings", "exc.view": "look", "exc.jump": "up", "exc.run": "speed", "exc.reset": "again", "exc.map": "ship_map",
	"exc.next": "next", "exc.guide": "pointer", "exc.eva": "outside", "exc.helm": "helm", "set_view.open": "film",
	"evaops.details": "readings", "evaops.camera": "film", "evaops.vertical": "up_down", "evaops.helm": "helm", "evaops.backpack": "backpack", "evaops.speed": "speed",
	"evaops.guide": "pointer", "evaops.scenario": "flight", "evaops.assist": "stick", "evaops.att_hold": "attitude", "evaops.pos_hold": "position",
	"evaops.help": "drone", "evaops.fault": "alert", "evaops.frame": "flame", "evaops.training": "rules", "evaops.reset": "again", "evaops.checkpoint": "flag",
	"evaops.push": "up", "evaops.boots": "boots", "evaops.tether": "tether", "evaops.map": "ship_map", "evaops.exit": "inside", "evaops.astronaut": "outside",
	"evaops.drone": "drone", "evaops.go": "flight", "evaops.next": "next", "evaops.fast": "speed", "evaops.grab": "hands", "evaops.interact": "hands",
	"evaops.up": "up", "evaops.down": "down", "evaops.brake": "position", "evaops.dock": "drone_home", "evaops.arms": "drone", "evaops.gripper": "hands", "evaops.autopilot": "drone",
	"evaops.fwd": "up", "evaops.back": "down", "evaops.left": "previous", "evaops.right": "next", "evaops.fine": "hands",
	"evaops.pitch_up": "up", "evaops.pitch_down": "down", "evaops.yaw_left": "previous", "evaops.yaw_right": "next", "evaops.roll_left": "again", "evaops.roll_right": "again",
	"player.move_forward": "up", "player.move_back": "down", "player.move_left": "previous", "player.move_right": "next",
	"ui.confirm": "run", "ui.cancel": "close", "ui.assignments": "tasks", "ui.codex": "keys", "touch.right": "hands", "touch.menu": "more", "touch.help": "why",
}

static var _made := {}

static func has(name: String) -> bool:
	return DRAWN.has(name)

const OF_NAME := {"Close": "close", "Close map": "close", "Run": "run", "Normal time": "clock", "Show all": "expand"}

## The icon of an action; a button that now does the opposite of its action says so in its name.
static func of_action(id: String, name := "") -> String:
	return OF_NAME.get(name, OF_ACTION.get(id, "dot"))

static func picture(name: String) -> Texture2D:
	if not _made.has(name):
		_made[name] = DPITexture.create_from_string("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"24\" height=\"24\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#fff\" stroke-width=\"%s\" stroke-linecap=\"round\" stroke-linejoin=\"round\">%s</svg>" % [
			LINE_WIDTH, DRAWN.get(name, DRAWN["dot"])], 2.0)
	return _made[name]

static func put(on: CanvasItem, name: String, middle: Vector2, wide: float, ink: Color) -> void:
	on.draw_texture_rect(picture(name), Rect2(middle - Vector2(wide, wide) * 0.5, Vector2(wide, wide)), false, ink)
