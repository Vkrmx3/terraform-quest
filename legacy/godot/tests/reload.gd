extends SceneTree

const Village := preload("res://village.tscn")
const Save := preload("res://save_store.gd")
const BossRun := preload("res://tests/boss_run.gd")


func _initialize() -> void:
	call_deferred("_run")


func _grade(scroll, apply: bool) -> Dictionary:
	var result: Dictionary = await scroll.grade(apply)
	if result.has("elapsed_s"):
		print("Restart test %s: %.3f grading s" % [scroll.level_id, float(result.elapsed_s)])
	return result


func _finish(village, cases: Dictionary) -> bool:
	var scroll = village.scroll
	await scroll.open()
	await scroll._switch_tier(1)
	if not scroll.loaded or scroll.get_node("%Editor").text != cases.standard:
		return false
	await scroll._switch_tier(2)
	if not scroll.loaded or scroll.get_node("%Editor").text != "" or scroll.hints_left != 0:
		return false
	await scroll._switch_tier(1)
	var editor: CodeEdit = scroll.get_node("%Editor")
	editor.text = cases.draft
	editor.text_changed.emit()
	var grade: Dictionary = await _grade(scroll, true)
	if not grade.get("passed", false):
		printerr(scroll.get_node("%Output").text)
		return false
	if (
		not village.restored
		or scroll.dirty
		or scroll.data.completed != ["L01"]
		or scroll.data.xp != 15
	):
		return false
	await scroll.open()
	var repeat: Dictionary = await _grade(scroll, true)
	return repeat.get("passed", false) and village.save.load_data().xp == 15


func _reload(village, cases: Dictionary) -> bool:
	var scroll = village.scroll
	if not village.restored or scroll.data.completed != ["L01"] or scroll.data.tier != "standard":
		return false
	await scroll.open()
	if not (
		scroll.loaded
		and scroll.get_node("%Editor").text == cases.draft
		and scroll.get_node("%Tier").get_selected_id() == 1
	):
		return false
	scroll.close()
	if not await _restore_sign(village, cases):
		return false
	return await _fight(village, cases.boss)


func _restore_sign(village, cases: Dictionary) -> bool:
	var scroll = village.scroll
	village.player.position = village.WELL_KEEPER + Vector2(40, 35)
	if village.nearby_level() == "B01":
		return false
	await _talk(village, village.ROAD_KEEPER)
	if not scroll.visible or not scroll.loaded or scroll.level_id != "L02":
		return false
	var editor: CodeEdit = scroll.get_node("%Editor")
	if not editor.text.begins_with("variable ") or editor.text == cases.draft:
		return false
	editor.text = cases.signpost
	editor.text_changed.emit()
	var grade: Dictionary = await _grade(scroll, false)
	if not grade.get("passed", false) or grade.stages[-1].name != "checks":
		printerr(scroll.get_node("%Output").text)
		return false
	print(
		(
			"L02 reference through game: checks/pass; %s s; peak job %s bytes"
			% [grade.elapsed_s, grade.peak_job_bytes]
		)
	)
	if (
		village.sign_rebuilt
		or village.save.load_data().completed != ["L01"]
		or village.save.load_data().drafts.L01.standard != cases.draft
	):
		return false
	grade = await _grade(scroll, true)
	return grade.get("passed", false) and village.sign_rebuilt


func _talk(village, keeper: Vector2) -> void:
	village.player.position = keeper + Vector2(40, 35)
	var event := InputEventKey.new()
	event.keycode = KEY_E
	event.pressed = true
	village._input(event)
	village._input(event)
	while village.scroll.busy:
		await process_frame


func _fight(village, boss: Dictionary) -> bool:
	await _talk(village, village.WELL_KEEPER)
	var scroll = village.scroll
	if not scroll.visible or scroll.level_id != "B01" or scroll.phase != 1:
		return false
	for choices in boss.choices:
		if not await BossRun.answer(scroll, choices):
			return false
	var bad: Dictionary = await _grade(scroll, true)
	if bad.get("passed", true) or bad.stages[-1].name != "safety" or village.boss_defeated:
		return false
	var editor: CodeEdit = scroll.get_node("%Editor")
	editor.text = boss.reference
	editor.text_changed.emit()
	var preview: Dictionary = await _grade(scroll, false)
	if not preview.get("passed", false) or village.save.load_data().completed != ["L01", "L02"]:
		return false
	var grade: Dictionary = await _grade(scroll, true)
	if not grade.get("passed", false) or not village.boss_defeated:
		return false
	print(
		(
			"B01 phase 3 through game: checks/pass; %s s; peak job %s bytes"
			% [grade.elapsed_s, grade.peak_job_bytes]
		)
	)
	return village.save.load_data().completed == ["L01", "L02", "B01"]


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2 or args[1] not in ["finish", "reload", "verify-boss"]:
		quit(1)
		return
	var dir := args[0]
	var profile := dir.path_join("throwaway-save")
	var cases: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string(dir.path_join("cases.json"))
	)
	var finishing := args[1] == "finish"
	if DirAccess.dir_exists_absolute(profile) == finishing:
		printerr("Unexpected profile state for ", args[1])
		quit(1)
		return
	var village := Village.instantiate()
	village.save = Save.new(profile)
	root.add_child(village)
	if village.journal.visible:
		village.journal.leave()
	if args[1] == "verify-boss":
		var data: Dictionary = village.scroll.data
		if (
			not village.boss_defeated
			or data.completed != ["L01", "L02", "B01"]
			or data.tier != "standard"
			or data.xp != 67.5
			or data.drafts.L01.standard != cases.draft
			or data.drafts.B01.standard != cases.boss.reference
		):
			quit(1)
			return
		print("B01 defeated and restored from disk in a third game process")
		village.notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
		return
	var ok := await _finish(village, cases) if finishing else await _reload(village, cases)
	if not ok:
		printerr("L01 ", args[1], ": unexpected grade, tier, draft or building state")
		quit(1)
		return
	print("L01 recorded in disposable profile" if finishing else "L01 restored from disk")
	village.notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
