extends SceneTree

const Village := preload("res://village.tscn")
const Save := preload("res://save_store.gd")
const BossRun := preload("res://tests/boss_run.gd")
const QuizRun := preload("res://tests/quiz_run.gd")
const SIZES := [Vector2i(960, 640), Vector2i(971, 692), Vector2i(1152, 648), Vector2i.ZERO]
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
		"Tier",
		"Trial",
		"Close",
		"StateView",
		"LockPick",
		"Brief",
		"FileSelect",
		"Editor",
		"HintText",
		"Hint",
		"Plan",
		"Apply",
		"Reset",
		"Output"
	]:
		controls.append(scroll.get_node("%" + id))
	for path in ["Pick", "Pager/Back", "Pager/Next"]:
		controls.append(scroll.get_node("%Questions").get_node(path))
	_check_controls(panel, controls)
	if village.chapter >= 2 and scroll.phase in [0, 3]:
		var brief: RichTextLabel = scroll.get_node("%Brief")
		_check(not brief.get_v_scroll_bar().is_visible_in_tree(), "quest goal is clipped")
	if scroll.phase == 1 and not scroll.case_log.is_empty():
		var book: RichTextLabel = scroll.get_node("%Brief")
		var notes: Control = scroll.get_node("%Workspace")
		_check(book.size.y > notes.size.y, "casebook is smaller than the field notes")
		if scroll.data.tier == "guided":
			var hint: RichTextLabel = scroll.get_node("%HintText")
			_check(not hint.get_v_scroll_bar().is_visible_in_tree(), "included hint is clipped")
		print(
			(
				"Casebook/notes: %d/%d logical px; %d visible lines"
				% [book.size.y, notes.size.y, book.get_visible_line_count()]
			)
		)


func _check_journal() -> void:
	var panel: Rect2 = village.journal.get_global_rect()
	_check(root.get_visible_rect().encloses(panel), "journal falls outside viewport")
	_check(not village.get_node("HUD/Settings").visible, "settings covers journal")
	var controls: Array = village.journal.find_children("*", "Label", true, false)
	controls.append_array(village.journal.find_children("*", "Button", true, false))
	_check_controls(panel, controls)


func _check_controls(panel: Rect2, controls: Array) -> void:
	var seen := {}
	for item in controls:
		if not item.is_visible_in_tree():
			continue
		var rect: Rect2 = item.get_global_rect()
		_check(panel.encloses(rect), str(item.name) + " outside panel")
		for earlier in seen:
			_check(not rect.intersects(seen[earlier]), "%s overlaps %s" % [item.name, earlier.name])
		seen[item] = rect


func _layout_at(size: Vector2i) -> void:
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
		"window size/mode not honored: %s (%s)" % [size, window]
	)
	if scroll.visible:
		_check_layout()
	elif village.journal.visible:
		_check_journal()
	else:
		var hud := []
		for control in ["Title", "Progress", "Travel", "Settings", "Prompt"]:
			hud.append(village.get_node("HUD/" + control))
		_check_controls(root.get_visible_rect(), hud)


func _capture(name_of_frame: String, size: Vector2i) -> void:
	if village.chapter >= 2 or name_of_frame == "00d-placement-result":
		for other in SIZES:
			if other != size:
				await _layout_at(other)
	await _layout_at(size)
	var tier: String = scroll.data.tier
	for panel in [scroll, village.journal]:
		var selector: OptionButton = panel.get_node("%Tier")
		if selector.is_visible_in_tree():
			_check(selector.get_item_text(selector.selected).to_lower() == tier, "wrong visible tier")
	# Read only Godot's rendered viewport, never the desktop or other applications.
	var image := root.get_texture().get_image()
	if not _check(image != null and not image.is_empty(), "no rendered pixels"):
		return
	var file := temp.path_join("frames").path_join(name_of_frame + ".png")
	_check(image.save_png(file) == OK, "could not write " + name_of_frame)
	print(
		"%s: %s; window %s; PNG %s"
		% [name_of_frame, tier, DisplayServer.window_get_size(), image.get_size()]
	)


func _walk(action: String, ticks: int) -> void:
	Input.action_press(action)
	for tick in ticks:
		await physics_frame
	Input.action_release(action)


func _interact() -> void:
	var interact := InputEventKey.new()
	interact.keycode = KEY_E
	interact.pressed = true
	village._input(interact)


func _welcome(key: Dictionary) -> void:
	var journal = village.journal
	if not _check(journal.visible and journal.page == "menu", "missing first-run placement"):
		return
	await _capture("00a-welcome", SIZES[0])
	await journal.primary()
	for i in 6:
		if i == 0:
			await _capture("00b-first-question", SIZES[1])
		if not _check(await QuizRun.answer(journal, key, true), "quiz answer was not recorded"):
			return
		if i == 0:
			await _capture("00c-answer-recorded", SIZES[2])
		await journal.primary()
	if not _check(journal.page == "result" and scroll.data.tier == "expert", "missing result"):
		return
	await _capture("00d-placement-result", SIZES[0])
	journal.get_node("%Tier").select(0)
	journal.leave()
	village.get_node("HUD/Travel").pressed.emit()
	_check(
		scroll.data.placement.intended_chapter == 3 and scroll.data.xp == 0, "override lost result"
	)


func _open_storehouse() -> void:
	await _walk("ui_right", 34)
	_interact()
	_check(village.talking and not village.restored, "expected keeper and ruined storehouse")
	await _capture("01-village", Vector2i(960, 640))
	await _open_tiers("L01", 2)


func _open_tiers(level: String, first: int) -> void:
	_interact()
	while scroll.busy:
		await process_frame
	_check(
		(
			scroll.visible
			and scroll.loaded
			and scroll.level_id == level
			and scroll.data.tier == "guided"
		),
		level + " Guided did not open"
	)
	var prefix := "" if level == "L01" else level + "-"
	await _capture("%02d-%sguided" % [first, prefix], Vector2i(960, 640))
	for tier in [1, 2, 0]:
		scroll.get_node("%Tier").select(tier)
		await scroll._switch_tier(tier)
		_check(scroll.loaded and scroll.data.tier == Save.TIERS[tier], "tier did not load")
		if tier == 1:
			await _capture("%02d-%sstandard" % [first + 1, prefix], Vector2i(971, 692))
		elif tier == 2:
			await _capture("%02d-%sexpert" % [first + 2, prefix], Vector2i(1152, 648))


func _grade(label: String, apply: bool, expect_pass: bool, stage := "checks") -> bool:
	var grade: Dictionary = await scroll.grade(apply)
	if not _check(not grade.get("stages", []).is_empty(), label + ": no grade"):
		return false
	var last: Dictionary = grade.stages[-1]
	if last.status == "error":
		printerr(label, ": ", last.message)
	print(
		(
			"%s: %s/%s; %s s; peak job %s bytes"
			% [label, last.name, last.status, grade.elapsed_s, grade.peak_job_bytes]
		)
	)
	return _check(
		(
			grade.passed == expect_pass
			and last.name == stage
			and last.status == ("pass" if expect_pass else "fail")
		),
		label + ": unexpected grade"
	)


func _apply_frames(level: String, reference: Variant, first: int) -> void:
	if level == "L09":
		if not await _grade("L09 Preview replacement", false, false):
			return
		var preview: String = scroll.get_node("%Output").text
		_check("aws_s3_bucket.span" in preview and "1 to destroy" in preview,
			"bridge preview does not show the replacement")
		scroll.get_node("%Output").scroll_to_line(5)
		await _capture("05-L09-replacement-plan", SIZES[2])
	if level == "L07":
		await scroll.read_state()
		_check(
			"quest-archive-records" in scroll.get_node("%Output").text, "missing real state output"
		)
		await _capture("05-L07-fixture-state", SIZES[2])
	if level in ["L06", "L10"]:
		var selector: OptionButton = scroll.get_node("%FileSelect")
		selector.select(1)
		selector.item_selected.emit(1)
		await _capture("13b-%s-child-blueprint" % level, SIZES[2])
		selector.select(0)
		selector.item_selected.emit(0)
	if not await _grade(level + " Apply starter", true, false):
		return
	await scroll.hint()
	_check("Failed stage: checks" in scroll.get_node("%Output").text, "hint replaced failed result")
	var prefix := "" if level == "L01" else level + "-"
	await _capture("%02d-%sfailed-971x692" % [first, prefix], Vector2i(971, 692))
	if village.chapter < 3:
		await _capture("%02d-%sfailed-960x640" % [first + 1, prefix], Vector2i(960, 640))
		await _capture("%02d-%sfailed-1152x648" % [first + 2, prefix], Vector2i(1152, 648))
		await _capture("%02d-%sfailed-maximized" % [first + 3, prefix], Vector2i.ZERO)
	BossRun.fill_editor(scroll, reference)
	if level == "L10":
		if not await _grade("L10 Preview moves", false, true):
			return
		var preview: String = scroll.get_node("%Output").text
		_check("has moved to module.dev" in preview and "has moved to module.prod" in preview,
			"move preview did not name both original hall bindings")
		scroll.get_node("%Output").scroll_to_line(5)
		await _capture("16-L10-move-preview", SIZES[2])
	if level == "L08":
		var xp: float = scroll.data.xp
		if not await _grade("L08 Check config", false, true):
			return
		_check(
			scroll.visible and "No remote backend" in scroll.get_node("%Output").text,
			"backend preview did not describe the offline check"
		)
		_check(scroll.data.xp == xp and not village.sign_rebuilt, "preview awarded completion")
		await _capture("16-L08-backend-and-lock", SIZES[1])
	if not await _grade(level + " Apply reference (capture profile)", true, true):
		return
	_check(
		(
			village.restored
			and (level not in ["L02", "L04", "L06", "L08", "L10"] or village.sign_rebuilt)
			and not scroll.visible
		),
		"passing Apply did not return to rebuilt village"
	)
	if scroll.record_completion:
		_check(level in village.save.load_data().completed, "completion absent from capture profile")
	else:
		_check(scroll.data.completed.is_empty(), "completion recorded in memory")
		_check(village.save.load_data().completed.is_empty(), "completion recorded in temporary save")
	_check(
		village.get_node("HUD/Progress").text.begins_with(Save.xp_text(scroll.data.xp) + " XP"),
		"village header does not show earned XP"
	)
	await _capture("%02d-%srebuilt" % [first + 4, prefix], Vector2i(960, 640))


func _village_route(reference: String, signpost: String) -> void:
	await _open_storehouse()
	if failed or not await _grade("L01 Plan starter", false, false):
		return
	_check("Plan: 1 to add" in scroll.get_node("%Output").text, "missing Terraform plan preview")
	await _capture("05-plan", Vector2i(1152, 648))
	await _apply_frames("L01", reference, 6)
	if failed:
		return
	await _east_route("L02", signpost)


func _east_route(level: String, reference: Variant) -> void:
	await _walk("ui_down", 22)
	await _walk("ui_right", 85)
	await _walk("ui_up", 19)
	_interact()
	if not _check(village.talking and village.nearby_level() == level, "east keeper not reached"):
		return
	await _open_tiers(level, 11)
	if not failed:
		await _apply_frames(level, reference, 14)


func _later_route(cases: Dictionary, district: int) -> void:
	if district >= 4:
		# Display-only recorded placement fixture; the live quiz recommends at most Scale.
		village.journal.leave()
		var placement := Save.manual_placement("expert", "quiz")
		placement.intended_chapter = district
		placement.starting_chapter = 3
		village._preferences("guided", placement, true)
		for step in range(3, district):
			village.get_node("HUD/Travel").pressed.emit()
	else:
		if not _check(
			await QuizRun.finish(village.journal, cases.quiz, "expert"), "placement failed"
		):
			return
		if district == 3:
			await _capture("00d-placement-result", SIZES[0])
		village.journal.get_node("%Tier").select(0)
		village.journal.leave()
	if district == 2:
		village.get_node("HUD/Travel").pressed.emit()
		village.get_node("HUD/Travel").pressed.emit()
	if not _check(village.chapter == district and not village.restored, "wrong placement district"):
		return
	var ids: Array = village.QUESTS[district]
	await _walk("ui_right", 34)
	_interact()
	await _capture("01-%s-header" % village.DISTRICTS[district - 1].to_lower(), SIZES[0])
	await _open_tiers(ids[0], 2)
	if not failed:
		await _apply_frames(ids[0], cases[ids[0]], 6)
	if not failed:
		await _east_route(ids[1], cases[ids[1]])
	if not failed:
		await _boss_route(ids[2], cases[ids[2]])


func _boss_tier(tier: int, first: int, choices: Array) -> void:
	if tier > 0:
		scroll.get_node("%Tier").select(tier)
		await scroll._switch_tier(tier)
	var name_of_tier: String = Save.TIERS[tier]
	var level: String = scroll.level_id
	if tier == 2:
		_check(
			(
				scroll.case_log.is_empty()
				and scroll.phase_receipt.is_empty()
				and scroll.get_node("%Questions").questions.is_empty()
				and not scroll.get_node("%HintSection").is_visible_in_tree()
			),
			"Expert inherited another tier's evidence or hints"
		)
		await _capture("%02d-%s-expert-symptom" % [first, level], SIZES[0])
		first += 1
		await scroll.grade(false)
	_check(scroll.phase == 1 and not scroll.case_log.is_empty(), "missing casebook")
	var evidence := "%02d-%s-%s-evidence" % [first, level, name_of_tier]
	await _capture(evidence, SIZES[tier])
	if tier < 2 and level == "B01":
		for i in SIZES.size():
			if i != tier:
				var label := ["960x640", "971x692", "1152x648", "maximized"]
				await _capture(evidence + "-" + label[i], SIZES[i])
	if not _check(await BossRun.answer(scroll, choices[0]), "evidence choices did not advance"):
		return
	await _capture(
		"%02d-%s-%s-causes" % [first + 1, level, name_of_tier],
		Vector2i.ZERO if tier == 2 else SIZES[(tier + 1) % 3]
	)
	if level == "B04" and tier == 2:
		var ui = scroll.get_node("%Questions")
		ui.get_node("Pager/Next").pressed.emit()
		var index := int(choices[1][1]) + 1
		ui.get_node("Pick").select(index)
		ui.get_node("Pick").item_selected.emit(index)
		await _capture("28b-B04-lock-recovery", SIZES[0])
	if level == "B05" and tier == 2:
		var ui = scroll.get_node("%Questions")
		for step in 2:
			ui.get_node("Pager/Next").pressed.emit()
		await _capture("28b-B05-state-mv-question", Vector2i.ZERO)
	if not _check(await BossRun.answer(scroll, choices[1]), "cause choices did not advance"):
		return
	await _capture("%02d-%s-%s-fix" % [first + 2, level, name_of_tier], SIZES[(tier + 2) % 3])
	if level == "B03" and tier == 0:
		var selector: OptionButton = scroll.get_node("%FileSelect")
		selector.select(1)
		selector.item_selected.emit(1)
		_check(not scroll.get_node("%Editor").editable, "signed caller editable")
		await _capture("22b-B03-signed-callers", SIZES[0])


func _boss_failures(boss: Dictionary) -> void:
	var level: String = scroll.level_id
	scroll.get_node("%Tier").select(0)
	await scroll._switch_tier(0)
	var wrong: Array = boss.choices[0].duplicate()
	wrong[0] = (int(wrong[0]) + 1) % 3
	if not _check(
		not await BossRun.answer(scroll, wrong) and scroll.phase == 1, "wrong match accepted"
	):
		return
	var log_bar: VScrollBar = scroll.get_node("%Brief").get_v_scroll_bar()
	log_bar.value = log_bar.max_value
	await _capture("30-%s-incorrect-match" % level, Vector2i(960, 640))
	for choices in boss.choices:
		if not _check(await BossRun.answer(scroll, choices), "retry did not advance"):
			return
	if not await _grade(
		level + " Apply starter", true, false,
		{"B03": "plan", "B04": "checks", "B05": "checks"}.get(level, "safety")
	):
		return
	if level == "B02":
		_check(
			"Remove the AWS credential-shaped string" in scroll.get_node("%Output").text,
			"casebook credential diagnostic not reproduced"
		)
	await scroll.hint()
	await _capture("31-%s-failed-971x692" % level, Vector2i(971, 692))
	if level not in ["B03", "B04", "B05"]:
		await _capture("32-%s-failed-960x640" % level, Vector2i(960, 640))
		await _capture("33-%s-failed-1152x648" % level, Vector2i(1152, 648))
		await _capture("34-%s-failed-maximized" % level, Vector2i.ZERO)
	BossRun.fill_editor(scroll, boss.reference)
	if not await _grade(level + " Apply reference (capture profile)", true, true):
		return
	_check(village.boss_defeated and not scroll.visible, "boss never defeated")
	if scroll.record_completion:
		_check(village.save.load_data().completed == ["L09", "L10", "B05"], "wrong capture profile")
	else:
		_check(scroll.data.completed.is_empty(), "boss recorded in memory")
		_check(not DirAccess.dir_exists_absolute(village.save.folder), "screenshot wrote a save")
	_check(village.journal.visible and village.journal.page == "ending", "ending did not open")
	await _capture("36-chapter-ending", SIZES[0])
	await village.journal.primary()
	await _capture("35-%s-defeated" % level, Vector2i(960, 640))


func _boss_route(level: String, boss: Dictionary) -> void:
	await _walk("ui_down", 23)
	await _walk("ui_left", roundi((village.player.position.x - 250) * 60 / 205.0))
	await _walk("ui_up", 18)
	_interact()
	if not _check(village.talking and village.nearby_level() == level, "west keeper not reached"):
		return
	await _capture(
		{
			"B01": "19-B01-well",
			"B02": "19-B02-circular-gate",
			"B03": "19-B03-inspector",
			"B04": "19-B04-custodian",
			"B05": "19-B05-ledger-keeper"
		}[level],
		SIZES[0]
	)
	_interact()
	while scroll.busy:
		await process_frame
	for tier in 3:
		await _boss_tier(tier, 20 + tier * 3, boss.choices)
		if failed:
			return
	await _boss_failures(boss)


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if (
		args.size() != 2
		or args[1] not in ["1", "2", "3", "4", "5"]
		or DisplayServer.get_name().to_lower() == "headless"
	):
		printerr("Use the windowed play --screenshots launcher with a temporary profile.")
		quit(1)
		return
	temp = args[0]
	var profile := temp.path_join("profile")
	var cases: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string(temp.path_join("cases.json"))
	)
	if not cases.has_all(["L01", "L02", "boss", "quiz"]) or DirAccess.dir_exists_absolute(profile):
		printerr("Refusing capture without a fresh temporary profile and reference fixture.")
		quit(1)
		return
	village = Village.instantiate()
	village.save = Save.new(profile)
	scroll = village.get_node("HUD/Scroll")
	scroll.record_completion = args[1] == "5"
	root.add_child(village)
	if args[1] != "1":
		await _later_route(cases, int(args[1]))
	else:
		await _welcome(cases.quiz)
		if not failed:
			await _village_route(cases.L01, cases.L02)
		if not failed:
			await _boss_route("B01", cases.boss)
	if not failed:
		print("Window captures complete; disposable profile only.")
	quit(1 if failed else 0)
