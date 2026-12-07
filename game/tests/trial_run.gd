extends "res://tests/screenshots.gd"

const LONG_CHOICE := "Four existing bindings are lost and four creates proposed"
var windowed := false
var layout_choices := 0
var fixed_frame := false


func _mount(profile: String) -> void:
	village = Village.instantiate()
	village.save = Save.new(profile)
	scroll = village.get_node("HUD/Scroll")
	root.add_child(village)


func _tier(index: int) -> void:
	scroll.get_node("%Tier").select(index)
	await scroll._switch_tier(index)


func _frame(label: String, size: Vector2i) -> void:
	if windowed:
		await _capture(label, size)


func _enter_trial() -> bool:
	var button: Button = scroll.get_node("%Trial")
	if not _check(button.is_visible_in_tree() and not button.disabled, "missing trial button"):
		return false
	button.pressed.emit()
	while scroll.busy:
		await process_frame
	return _check(scroll.veteran and scroll.loaded, "trial did not open")


func _first_trial(cases: Dictionary, profile: String) -> void:
	await scroll.open("L02")
	if not _check(not scroll.get_node("%Trial").visible, "trial offered before completion"):
		return
	await scroll._toggle_trial()
	_check(not scroll.veteran, "locked trial opened")
	BossRun.fill_editor(scroll, cases.base)
	if not await _grade("L02 base Apply", true, true):
		return
	await scroll.open("L02")
	await _frame("01-scroll-trial-button", SIZES[0])
	if not await _enter_trial():
		return
	_check(scroll.get_node("%Editor").text.begins_with("#"), "Guided lacks teaching starter")
	await _frame("02-trial-guided", SIZES[1])
	var base_hints: Dictionary = scroll.data.hints_used.duplicate()
	await scroll.hint()
	_check(scroll.data.hints_used == base_hints, "trial hint advanced base hint")
	_check(scroll.data.trial_hints.L02.guided == 2, "paid trial hint not recorded")
	var editor: CodeEdit = scroll.get_node("%Editor")
	editor.text = "# private Guided trial draft"
	editor.text_changed.emit()
	await _tier(2)
	_check(editor.text == "" and not scroll.get_node("%HintSection").visible, "Expert leaked help")
	await _frame("03-trial-expert", SIZES[2])
	await _tier(1)
	var before: Dictionary = scroll.store.load_data()
	BossRun.fill_editor(scroll, cases.trials.L02.bad)
	if not await _grade("L02 trial bad Apply", true, false):
		return
	_check("aws_s3_bucket.tags" in scroll.get_node("%Output").text, "wrong trial diagnostic")
	await _frame("04-trial-failed", SIZES[0])
	BossRun.fill_editor(scroll, cases.trials.L02.reference)
	if not windowed and not await _grade("L02 trial Plan", false, true):
		return
	_check(
		scroll.data.xp == before.xp and scroll.data.trials.is_empty(),
		"failed Apply or passing Plan paid a trial reward"
	)
	if not await _grade("L02 trial Apply", true, true):
		return
	_check(scroll.visible and "+5 XP" in scroll.get_node("%Output").text, "lost trial result")
	await _frame("05-trial-passed", SIZES[1])
	if windowed:
		scroll.close()
	else:
		await _replay_trial(cases, profile, before)


func _replay_trial(cases: Dictionary, profile: String, before: Dictionary) -> void:
	scroll.close()
	village.queue_free()
	await village.tree_exited
	await process_frame
	_mount(profile)
	_check(
		scroll.data.xp == before.xp + 5 and scroll.data.trials == ["L02"],
		"trial reward did not survive reloading the profile"
	)
	_check(
		(
			scroll.data.completed == before.completed
			and scroll.data.unlocked_chapters == before.unlocked_chapters
			and scroll.data.drafts == before.drafts
		),
		"trial changed campaign progress or base drafts"
	)
	await scroll.open("L02")
	if not await _enter_trial():
		return
	await _tier(0)
	_check(scroll.get_node("%Editor").text == "# private Guided trial draft", "wrong draft")
	_check(scroll.hints_left == 1 and scroll.data.xp == before.xp + 5, "lost or recharged hint")
	BossRun.fill_editor(scroll, cases.trials.L02.reference)
	if not await _grade("L02 trial replay, different tier", true, true):
		return
	_check(scroll.store.load_data().xp == before.xp + 5, "trial paid twice")
	await scroll._toggle_trial()
	_check(not scroll.veteran and scroll.get_node("%Editor").text == cases.base, "base draft lost")
	scroll.close()


func _other_trial(cases: Dictionary, level: String) -> void:
	await scroll.open(level)
	if not await _enter_trial():
		return
	await _tier({"L03": 0, "L06": 1, "L07": 2, "L09": 0}[level])
	var xp: float = scroll.data.xp
	var completed: Array = scroll.data.completed.duplicate()
	for name_of_case in ["bad", "reference"]:
		BossRun.fill_editor(scroll, cases.trials[level][name_of_case])
		await _grade(level + " trial " + name_of_case, true, name_of_case == "reference")
		_check(scroll.data.xp == xp + (5 if name_of_case == "reference" else 0), "wrong XP")
	var saved: Dictionary = scroll.store.load_data()
	_check(saved.completed == completed and saved.trials == [level], "incorrect trial progress")
	scroll.close()


func _text_fits(button: Button, expected: String) -> bool:
	var box := button.get_theme_stylebox("normal")
	var space := button.size - box.get_minimum_size()
	if button is OptionButton:
		space.x -= (
			button.get_theme_icon("arrow").get_width() + button.get_theme_constant("arrow_margin")
		)
	var font := button.get_theme_font("font")
	var points := button.get_theme_font_size("font_size")
	var flags := (
		TextServer.BREAK_MANDATORY | TextServer.BREAK_WORD_BOUND | TextServer.BREAK_ADAPTIVE
	)
	var lines := font.get_multiline_string_size(
		expected, HORIZONTAL_ALIGNMENT_LEFT, space.x, points, -1, flags
	)
	var natural := font.get_string_size(expected, HORIZONTAL_ALIGNMENT_LEFT, -1, points)
	layout_choices += 1
	return _check(
		(
			button.text == expected
			and lines.y <= space.y + 1
			and (natural.x <= space.x or button.autowrap_mode == TextServer.AUTOWRAP_WORD_SMART)
		),
		"%s: needs %s in %s, selected '%s'" % [expected, lines, space, button.text]
	)


func _boss_choices(level: String, choices: Array) -> void:
	await scroll.open(level)
	await _tier(0)
	var ui = scroll.get_node("%Questions")
	var pick: OptionButton = ui.get_node("Pick")
	for phase in [1, 2]:
		for size in SIZES:
			await _layout_at(size)
			ui._turn(-ui.page)
			for page in ui.questions.size():
				for i in range(1, pick.item_count):
					pick.select(i)
					pick.item_selected.emit(i)
					await process_frame
					await process_frame
					var answer := pick.get_item_text(i)
					if not _text_fits(pick, answer):
						return
					_check_controls(
						scroll.get_global_rect(),
						[ui.get_node("Prompt"), pick, ui.get_node("Pager")]
					)
					if (
						level == "B05"
						and answer == LONG_CHOICE
						and size == SIZES[0]
						and not fixed_frame
					):
						await _frame("06-B05-full-selection", size)
						fixed_frame = true
				ui._turn(1)
		if (
			phase == 1
			and not _check(await BossRun.answer(scroll, choices[0]), "cannot reach causes")
		):
			return
	scroll.close()


func _choice_audit(cases: Dictionary) -> void:
	for level in cases.bosses:
		await _boss_choices(level, cases.bosses[level])
		if failed:
			return
	await scroll.open("L08")
	var pick: OptionButton = scroll.get_node("%LockPick")
	for size in SIZES:
		await _layout_at(size)
		for i in range(1, pick.item_count):
			pick.select(i)
			await process_frame
			await process_frame
			if not _text_fits(pick, pick.get_item_text(i)):
				return
			_check_controls(
				scroll.get_global_rect(),
				[scroll.get_node("%LockPrompt"), pick, scroll.get_node("%Workspace")]
			)
	scroll.close()
	var journal = village.journal
	journal.menu(scroll.data, false)
	for size in SIZES:
		await _layout_at(size)
		for q in cases.placement:
			journal._present({"number": 1, "total": 6, "question": q})
			await process_frame
			await process_frame
			for button in journal.get_node("%Choices").get_children():
				_text_fits(button, button.text)
			_check_journal()
	_check(fixed_frame, "did not find the original B05 selection")
	print(
		"All choice layouts: %d closed or displayed selections across four sizes." % layout_choices
	)
	journal.leave()
	journal.leave()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() not in [1, 2] or not FileAccess.file_exists(args[0].path_join("cases.json")):
		quit(1)
		return
	temp = args[0]
	var profile := temp.path_join("profile")
	if DirAccess.dir_exists_absolute(profile):
		printerr("Refusing to use an existing profile")
		quit(1)
		return
	var cases: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string(temp.path_join("cases.json"))
	)
	var data := Save.fresh()
	data.placement = Save.manual_placement("guided")
	data.completed = ["L01", "L03", "L06", "L07", "L09"]
	windowed = DisplayServer.get_name().to_lower() != "headless"
	var level := args[1] if args.size() == 2 else "L02"
	if level not in cases.trials or (windowed and level != "L02"):
		quit(1)
		return
	if not _check(
		Save.new(profile).store(data) == OK, "could not seed disposable base completions"
	):
		quit(1)
		return
	_mount(profile)
	if windowed:
		await _choice_audit(cases)
	if not failed and level == "L02":
		await _first_trial(cases, profile)
	elif not failed:
		await _other_trial(cases, level)
	if not failed:
		print("Veteran trials verified; disposable profile only.")
	quit(1 if failed else 0)
