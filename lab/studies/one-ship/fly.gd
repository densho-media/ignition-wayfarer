extends SceneTree
## The game's own voyage with two ships (#436), in a copy of the project: godot --headless --path <copy> --script <this file> -- --ship=<json with m0_kg, dry_kg, ve_m_s, thrust_n, mdot_kg_s>
## Prints one ONE_SHIP line: what the helm promises from the Luna Yard on day 0 for every destination, and how three voyages end.

const FLOWN := ["MARS", "JUPITER", "PLUTO"]
const STEP_LIMIT_S := 5.0 * 365.25 * 86400.0

func _init() -> void:
	var scenario := WfVoyage.load_voyage()
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--ship="):
			scenario["ship"] = JSON.parse_string(FileAccess.get_file_as_string(argument.substr(7)))
	var catalogue := WfSolarCatalogue.from_file()
	var promised := {}
	for destination in scenario["destinations"]:
		promised[destination["id"]] = WfVoyage.new().setup_with(scenario, catalogue).estimate(destination["id"])
	var flown := {}
	for id in FLOWN:
		var voyage := WfVoyage.new().setup_with(scenario, catalogue)
		var full: float = voyage.s[6]
		voyage.command_helm("go", id)
		while voyage.phase != "PORT" and voyage.phase != "LOST" and voyage.t < STEP_LIMIT_S:
			voyage.step()
		flown[id] = {"ends": voyage.phase, "days": voyage.t / 86400.0, "propellant_t": (full - voyage.s[6]) / 1000.0, "home": voyage.estimate("LUNA_YARD")}
	print("ONE_SHIP ", JSON.stringify({"promised": promised, "flown": flown}))
	quit()
