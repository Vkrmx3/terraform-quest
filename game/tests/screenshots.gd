extends SceneTree

const Village := preload("res://village.tscn")
const Save := preload("res://save_store.gd")
var village
var scroll
var temp: String
var failed := false


func _initialize() -> void:
	call_deferred("_run")


func _check(ok: bool, message: String) -> bool:
	if not ok:
		failed = true
		printerr("Capture failed: ", message)
	return ok


func _check_layout() -> void:
	var panel: Rect2 = scroll.get_global_rect()
	_check(root.get_visible_rect().encloses(panel), "Scroll falls outside viewport")
	_check(not village.get_node("HUD/Prompt").visible, "village footer visible over Scroll")
	var controls: Array = scroll.find_children("*", "Label")
	for id in [
		"Tier", "Close", "Brief", "Editor", "HintText", "Hint", "Plan", "Apply", "Reset", "Output"
	]:
		controls.append(scroll.get_node("%" + id))
	var seen := {}
	for item in controls:
		if not item.is_visible_in_tree():
			continue
		var rect: Rect2 = item.get_global_rect()
		_check(panel.encloses(rect), str(item.name) + " outside Scroll")
		for earlier in seen:
			_check(not rect.intersects(seen[earlier]), "%s overlaps %s" % [item.name, earlier])
		seen[item.name] = rect


func _capture(name_of_frame: String, size: Vector2i) -> void:
	if size == Vector2i.ZERO:
		root.mode = Window.MODE_MAXIMIZED
	else:
		if root.mode != Window.MODE_WINDOWED:
			root.mode = Window.MODE_WINDOWED
			await process_frame
		root.size = size
	for tick in 8:
		await process_frame
	await RenderingServer.frame_post_draw
	var window := DisplayServer.window_get_size()
	_check(
		root.mode == Window.MODE_MAXIMIZED if size == Vector2i.ZERO else window == size,
		"window size/mode not honored: %s (%s)" % [name_of_frame, window]
	)
	if scroll.visible:
		_check_layout()
	# Read only Godot's rendered viewport, never the desktop or other applications.
	var image := root.get_texture().get_image()
	if not _check(image != null and not image.is_empty(), "no rendered pixels"):
		return
	var file := temp.path_join("frames").path_join(name_of_frame + ".png")
	_check(image.save_png(file) == OK, "could not write " + name_of_frame)
	print("%s: window %s; PNG %s" % [name_of_frame, window, image.get_size()])


func _open_tiers() -> void:
	Input.action_press("ui_right")
	for tick in 34:
		await physics_frame
	Input.action_release("ui_right")
	var interact := InputEventKey.new()
	interact.keycode = KEY_E
	interact.pressed = true
	village._input(interact)
	_check(village.talking and not village.restored, "expected keeper and ruined storehouse")
	await _capture("01-village", Vector2i(960, 640))
	village._input(interact)
	while scroll.busy:
		await process_frame
	_check(scroll.visible and scroll.loaded and scroll.data.tier == "guided", "Guided did not open")
	await _capture("02-guided", Vector2i(960, 640))
	for tier in [1, 2, 0]:
		scroll.get_node("%Tier").select(tier)
		await scroll._switch_tier(tier)
		_check(scroll.loaded and scroll.data.tier == Save.TIERS[tier], "tier did not load")
		if tier == 1:
			await _capture("03-standard", Vector2i(971, 692))
		elif tier == 2:
			await _capture("04-expert", Vector2i(1152, 648))


func _grade(label: String, apply: bool, expect_pass: bool) -> bool:
	var grade: Dictionary = await scroll.grade(apply)
	if not _check(not grade.get("stages", []).is_empty(), label + ": no grade"):
		return false
	var last: Dictionary = grade.stages[-1]
	print(
		(
			"%s: %s/%s; %s s; peak job %s bytes"
			% [label, last.name, last.status, grade.elapsed_s, grade.peak_job_bytes]
		)
	)
	return _check(
		(
			grade.passed == expect_pass
			and last.name == "checks"
			and last.status == ("pass" if expect_pass else "fail")
		),
		label + ": unexpected grade"
	)


func _grades(reference: String) -> void:
	if not await _grade("Plan starter", false, false):
		return
	_check("Plan: 1 to add" in scroll.get_node("%Output").text, "missing Terraform plan preview")
	await _capture("05-plan", Vector2i(1152, 648))
	if not await _grade("Apply starter", true, false):
		return
	await scroll.hint()
	_check("Failed stage: checks" in scroll.get_node("%Output").text, "hint replaced failed result")
	await _capture("06-failed-971x692", Vector2i(971, 692))
	await _capture("07-failed-960x640", Vector2i(960, 640))
	await _capture("08-failed-1152x648", Vector2i(1152, 648))
	await _capture("09-failed-maximized", Vector2i.ZERO)
	scroll.get_node("%Editor").text = reference
	scroll._edited()
	if not await _grade("Apply reference (display only)", true, true):
		return
	_check(
		village.restored and not scroll.visible, "passing Apply did not return to rebuilt village"
	)
	_check(scroll.data.completed.is_empty(), "completion recorded in memory")
	_check(village.save.load_data().completed.is_empty(), "completion recorded in temporary save")
	await _capture("10-rebuilt", Vector2i(960, 640))


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or DisplayServer.get_name().to_lower() == "headless":
		printerr("Use the windowed play --screenshots launcher with a temporary profile.")
		quit(1)
		return
	temp = args[0]
	var profile := temp.path_join("profile")
	var reference := FileAccess.get_file_as_string(temp.path_join("reference.tf"))
	if reference.is_empty() or DirAccess.dir_exists_absolute(profile):
		printerr("Refusing capture without a fresh temporary profile and reference fixture.")
		quit(1)
		return
	village = Village.instantiate()
	village.save = Save.new(profile)
	scroll = village.get_node("HUD/Scroll")
	scroll.record_completion = false
	root.add_child(village)
	await _open_tiers()
	if not failed:
		await _grades(reference)
	if not failed:
		print("Window captures complete; no level recorded.")
	quit(1 if failed else 0)
