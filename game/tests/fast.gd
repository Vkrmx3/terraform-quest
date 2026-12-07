extends SceneTree

const Api := preload("res://quest_api.gd")
const Save := preload("res://save_store.gd")
const View := preload("res://grade_view.gd")
const Village := preload("res://village.tscn")
var failed := false


class CannedApi:
	extends Node
	signal release
	var submissions := 0
	var sent_cursor := ""
	var refuse_hint := false

	func fetch_level(level: String, tier: String, _veteran := false) -> Dictionary:
		var data := {
			"id": level, "tier": tier, "goal": "Goal", "starter_code": "starter", "hint_count": 3
		}
		if tier == "guided":
			data.starter_code = "# teaching note\nstarter"
			data.hint = {
				"hint": "first", "cursor": "receipt-A", "remaining": 2, "layer": 1, "xp_cost": 1
			}
		elif tier == "expert":
			data.starter_code = ""
			data.hint_count = 0
		if level == "L06":
			data.extra_files = {Save.CHILD_FILE: "" if tier == "expert" else "# child starter"}
		return {"ok": true, "data": data}

	func next_hint(_level: String, _tier: String, cursor: String, _veteran := false) -> Dictionary:
		sent_cursor = cursor
		if refuse_hint:
			return {"ok": false, "message": "Test checker unavailable."}
		return {
			"ok": true,
			"data":
			{"hint": "second", "cursor": "receipt-B", "remaining": 1, "layer": 2, "xp_cost": 1}
		}

	func submit(_level: String, _tier: String, _files: Dictionary, _veteran := false) -> Dictionary:
		submissions += 1
		await release
		return {
			"ok": true,
			"data":
			{
				"passed": false,
				"stages": [{"name": "checks", "status": "fail", "message": "wrong name"}]
			}
		}


func check(ok: bool, message: String) -> void:
	if not ok:
		failed = true
		printerr("FAIL: ", message)


func _initialize() -> void:
	call_deferred("_run")


func _test_save(dir: String) -> void:
	var store := Save.new(dir)
	var data := Save.fresh()
	data.tier = "standard"
	data.completed = ["test-level"]
	data.drafts = {"L01": {"standard": "# draft\n"}}
	data.hints_used = {"L01": 2}
	check(store.store(data) == OK, "first save")
	data.drafts.L01.standard = "updated\n"
	check(store.store(data) == OK and store.load_data() == data, "atomic replacement round trip")
	var prior_store := Save.new(dir.path_join("pretrial-v4"))
	var pretrial := data.duplicate(true)
	for field in ["trials", "trial_hints", "trial_drafts"]:
		pretrial.erase(field)
	check(
		prior_store.store(pretrial) == OK and prior_store.load_data() == data,
		"existing v4 progress starts with empty optional trial fields"
	)
	pretrial.trials = ["L02"]
	check(prior_store.store(pretrial) != OK, "trial reward cannot precede base completion")
	pretrial.completed = ["L02"]
	pretrial.xp = 9.0
	pretrial.trial_hints = {"L02": {"guided": 2}}
	check(
		prior_store.store(pretrial) == OK
		and prior_store.load_data().xp == 9.0
		and prior_store.load_data().trial_hints == pretrial.trial_hints,
		"paid trial hint and XP survive JSON generation reload"
	)
	var names := DirAccess.get_files_at(dir)
	check(names.size() == 1, "one published save after replacement")
	var prior := dir.path_join("save-0000000000000001.json")
	FileAccess.open(prior, FileAccess.WRITE).store_string(JSON.stringify(Save.fresh()))
	check(store.load_data() == data, "newest complete save wins after interrupted pruning")
	DirAccess.remove_absolute(prior)
	FileAccess.open(dir.path_join("pending-0.tmp"), FileAccess.WRITE).store_string("{")
	check(store.load_data() == data, "ignore abandoned partial write")
	var future := data.duplicate(true)
	future.version = 99
	for text in ["{bad", JSON.stringify(future), '{"version":1,"tier":"guided","completed":false}']:
		FileAccess.open(dir.path_join(names[0]), FileAccess.WRITE).store_string(text)
		check(store.load_data() == Save.fresh(), "ignore corrupt or unsupported save: " + text)


func _test_feedback() -> void:
	var raw := "the real diagnostic"
	for name_of_stage in ["safety", "fmt", "init", "validate", "plan", "show", "checks", "sandbox"]:
		var row := {
			"name": name_of_stage,
			"status": "error" if name_of_stage == "sandbox" else "fail",
			"message": "context",
			"output": raw
		}
		var reply := View.present({"passed": false, "stages": [row]}, true)
		check(
			(
				not reply.complete
				and name_of_stage in reply.text
				and raw in reply.text
				and "Keeper:" in reply.text
			),
			name_of_stage + " diagnostic"
		)
	var rows := [
		{
			"name": "plan",
			"status": "pass",
			"output":
			"# aws_s3_bucket.test will be created\nPlan: 1 to add, 0 to change, 0 to destroy."
		},
		{"name": "show", "status": "pass"},
		{"name": "checks", "status": "pass"}
	]
	var passed := {"passed": true, "stages": rows}
	var preview := View.present(passed, false)
	check(
		(
			not preview.complete
			and "1 to add" in preview.text
			and "aws_s3_bucket.test" in preview.text
			and "checks" not in preview.text
		),
		"Plan is preview only"
	)
	check(View.present(passed, true).complete, "passing Apply permits rebuild")
	check(
		not View.present({"passed": true, "stages": []}, true).complete,
		"invalid pass is not completion"
	)
	var busy := Api.decode(HTTPRequest.RESULT_SUCCESS, 409, '{"code":"busy"}'.to_utf8_buffer())
	check(not busy.ok and "checker is busy" in busy.message, "busy reply")
	var offline := Api.decode(HTTPRequest.RESULT_CANT_CONNECT, 0, PackedByteArray())
	check(not offline.ok and "Start the game launcher" in offline.message, "unreachable")


func _walk(village, start: Vector2, actions: Array, ticks: int) -> Vector2:
	village.player.position = start
	for action in actions:
		Input.action_press(action)
	for tick in ticks:
		await physics_frame
	for action in actions:
		Input.action_release(action)
	return village.player.position


func _test_walk(village) -> void:
	var pos := await _walk(village, Vector2(25, 120), ["ui_left", "ui_up"], 15)
	check(pos.is_equal_approx(Vector2(15, 111)), "whole player inside top and left village bounds")
	pos = await _walk(village, Vector2(935, 515), ["ui_right", "ui_down"], 15)
	check(pos.is_equal_approx(Vector2(945, 524)), "whole player inside bottom and right bounds")
	pos = await _walk(village, Vector2(300, 150), ["ui_right"], 20)
	check(pos.x > 345 and is_equal_approx(pos.y, 150), "grass off the road stays walkable")
	pos = await _walk(village, Vector2(69, 320), ["ui_up"], 30)
	check(pos.y >= 282 and pos.y < 284, "tree trunk blocks movement from below")
	pos = await _walk(village, Vector2(69, 128), ["ui_down"], 30)
	check(pos.y > 170 and pos.y <= 172, "tree canopy blocks movement from above")
	pos = await _walk(village, Vector2(535, 330), ["ui_up"], 35)
	check(pos.y >= 293 and pos.y < 295, "storehouse wall blocks movement")
	pos = await _walk(village, Vector2(425, 346), ["ui_right"], 30)
	check(pos.x > 458 and pos.x <= 460, "keeper is solid but remains within talking range")


func _test_module_editor(scroll) -> void:
	await scroll.open("L06")
	var editor: CodeEdit = scroll.get_node("%Editor")
	var selector: OptionButton = scroll.get_node("%FileSelect")
	editor.text = "# my caller"
	editor.text_changed.emit()
	selector.select(1)
	selector.item_selected.emit(1)
	editor.text = "# my child"
	editor.text_changed.emit()
	scroll.close()
	await scroll.open("L06")
	check(editor.text == "# my caller", "module quest reopens its caller draft")
	selector.select(1)
	selector.item_selected.emit(1)
	check(editor.text == "# my child", "module quest retains its separate child draft")
	scroll.get_node("%Reset").pressed.emit()
	var saved: Dictionary = scroll.store.load_data().drafts.L06.standard
	check(
		saved == {"main.tf": "# my caller", Save.CHILD_FILE: "# child starter"}, "reset only child"
	)
	await scroll._switch_tier(2)
	check(scroll.sources == {"main.tf": "", Save.CHILD_FILE: ""}, "empty Expert module files")
	scroll.close()


func _run() -> void:
	var dir := OS.get_cmdline_user_args()[0]
	_test_save(dir.path_join("save"))
	_test_feedback()
	var village := Village.instantiate()
	village.save = Save.new(dir.path_join("ui"))
	var scroll = village.get_node("HUD/Scroll")
	var old = scroll.get_node("Api")
	scroll.remove_child(old)
	old.free()
	var api := CannedApi.new()
	api.name = "Api"
	scroll.add_child(api)
	root.add_child(village)
	check(village.journal.visible and village.journal.page == "menu", "new profile sees placement")
	village.journal.leave()
	village.get_node("HUD/Settings").pressed.emit()
	check(
		village.journal.visible and village.scroll.data.placement.source == "manual",
		"settings can reopen"
	)
	village.journal.leave()
	var interact := InputEventKey.new()
	interact.keycode = KEY_E
	interact.pressed = true
	village._input(interact)
	check(not village.talking and not scroll.visible, "keeper is out of range at spawn")
	village.player.position = village.ROAD_KEEPER + Vector2(30, 0)
	village._input(interact)
	check(not village.talking and not scroll.visible, "second keeper locked before a real pass")
	await _test_walk(village)
	village._input(interact)
	village._physics_process(0)
	check(
		village.talking and "harvest" in village.get_node("HUD/Prompt").text,
		"walk to keeper and hear dialogue"
	)
	village._input(interact)
	check(scroll.visible and scroll.loaded, "second interaction opens the Scroll")
	check(
		village.get_node("HUD/Dimmer").visible and not village.get_node("HUD/Prompt").visible,
		"modal dims the world and hides the dialogue"
	)
	check(
		scroll.get_node("%Editor").text.begins_with("#") and scroll.cursor == "receipt-A",
		"guided starter and receipt"
	)
	await scroll.hint()
	check(
		(
			api.sent_cursor == "receipt-A"
			and scroll.data.hints_used.L01 == 2
			and "0 XP left" in scroll.get_node("%HintText").text
			and scroll.data.hint_requests == 1
			and "Nothing is deployed" in scroll.get_node("%Output").text
		),
		"next layer uses server receipt"
	)
	api.refuse_hint = true
	await scroll.hint()
	check(scroll.data.xp == 0 and scroll.data.hint_requests == 1, "failed hint never charged")
	api.refuse_hint = false
	await scroll._switch_tier(1)
	check(
		scroll.get_node("%Editor").text == "starter" and scroll.cursor == "",
		"Standard starter and fresh cursor"
	)
	scroll.get_node("%Editor").text = "my own draft"
	scroll._edited()
	await scroll._switch_tier(2)
	check(
		scroll.get_node("%Editor").text == "" and not scroll.get_node("%Hint").is_visible_in_tree(),
		"Expert gets an empty file and no hints"
	)
	await scroll._switch_tier(1)
	check(scroll.get_node("%Editor").text == "my own draft", "return to draft for its own tier")
	var previous_fps := Engine.max_fps
	scroll.grade(true)
	check(Engine.max_fps == 12, "disabled Scroll yields render time to the checker")
	check(
		scroll.get_node("%Plan").disabled and scroll.get_node("%Apply").disabled,
		"grade locks both buttons"
	)
	await scroll.grade(false)
	check(api.submissions == 1, "second grade never dispatched")
	api.release.emit()
	check(Engine.max_fps == previous_fps, "original frame rate restored after failed Apply")
	check(
		(
			not scroll.busy
			and not scroll.get_node("%Plan").disabled
			and village.save.load_data().completed.is_empty()
		),
		"failed Apply unlocks buttons without completing"
	)
	var failure: String = scroll.get_node("%Output").text
	await scroll.hint()
	check(
		"wrong name" in failure and scroll.get_node("%Output").text == failure,
		"requesting a hint preserves the failed check and its diagnostic"
	)
	for id in ["%Brief", "%Output"]:
		var area: RichTextLabel = scroll.get_node(id)
		area.text = "Long line of quest text or diagnostic.\n".repeat(90)
		await process_frame
		await process_frame
		var bar := area.get_v_scroll_bar()
		check(bar.max_value > bar.page and bar.is_visible_in_tree(), id + " scrolls on overflow")
	scroll.close()
	check(
		not village.get_node("HUD/Dimmer").visible and village.get_node("HUD/Prompt").visible,
		"returning to the village restores its footer"
	)
	await _test_module_editor(scroll)
	if not failed:
		print(
			"M3 fast: save integrity, stage feedback, tier drafts, hint receipts and single flight passed."
		)
	quit(1 if failed else 0)
