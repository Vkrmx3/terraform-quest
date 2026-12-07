extends SceneTree

const Village := preload("res://village.tscn")
const Save := preload("res://save_store.gd")
const BossRun := preload("res://tests/boss_run.gd")
const QuizRun := preload("res://tests/quiz_run.gd")
var village
var scroll
var journal
var cases: Dictionary
var tier: String
var elapsed := 0.0


func _initialize() -> void:
	call_deferred("_run")


func _open(keeper: Vector2, level: String) -> bool:
	village.player.position = keeper + Vector2(40, 35)
	var event := InputEventKey.new()
	event.keycode = KEY_E
	event.pressed = true
	village._input(event)
	if not village.talking:
		return false
	village._input(event)
	while scroll.busy:
		await process_frame
	return (
		scroll.visible and scroll.loaded and scroll.level_id == level and scroll.data.tier == tier
	)


func _submit(source: String) -> bool:
	var editor: CodeEdit = scroll.get_node("%Editor")
	editor.text = source
	editor.text_changed.emit()
	var grade: Dictionary = await scroll.grade(true)
	if not grade.get("passed", false) or grade.stages[-1].name != "checks":
		printerr(tier, " ", scroll.level_id, ": ", scroll.get_node("%Output").text)
		return false
	elapsed += float(grade.elapsed_s)
	print("%s %s: checks/pass, %.3f grading s" % [tier, scroll.level_id, float(grade.elapsed_s)])
	return true


func _level(keeper: Vector2, level: String) -> bool:
	if not await _open(keeper, level):
		return false
	if tier != "expert":
		var prior_xp: float = scroll.data.xp
		var prior_count: int = scroll.data.hint_requests
		await scroll.hint()
		if scroll.data.xp != maxf(0, prior_xp - 1) or scroll.data.hint_requests != prior_count + 1:
			return false
	return await _submit(cases[level])


func _boss() -> bool:
	if not await _open(village.WELL_KEEPER, "B01"):
		return false
	if tier == "expert":
		if not scroll.case_log.is_empty() or not scroll.phase_receipt.is_empty():
			return false
		await scroll.grade(false)
	if scroll.case_log.is_empty() or scroll.phase != 1:
		return false
	for choices in cases.boss.choices:
		if not await BossRun.answer(scroll, choices):
			return false
	return await _submit(cases.boss.reference)


func _ending() -> bool:
	var expected: float = {"guided": 44.0, "standard": 66.5, "expert": 90.0}[tier]
	var hints := 0 if tier == "expert" else 2
	var disk: Dictionary = village.save.load_data()
	var summary_text: String = journal.get_node("%Note").text
	if (
		not village.boss_defeated
		or disk.completed != ["L01", "L02", "B01"]
		or disk.xp != expected
		or disk.hint_requests != hints
		or not journal.visible
		or journal.page != "ending"
		or "Chapter 2 is coming" not in summary_text
		or (
			("XP: %s   |   Hints requested: %d" % [Save.xp_text(expected), hints])
			not in summary_text
		)
	):
		return false
	await journal.primary()
	if not village.get_node("HUD/Progress").text.begins_with(Save.xp_text(expected) + " XP"):
		return false
	print(
		(
			"Chapter 1 %s: %s XP; %d hints; %.3f total grading s"
			% [tier, Save.xp_text(expected), hints, elapsed]
		)
	)
	return true


func _retake() -> bool:
	var before: Dictionary = village.save.load_data()
	village.get_node("HUD/Settings").pressed.emit()
	if not await QuizRun.finish(journal, cases.quiz, "expert"):
		return false
	journal.get_node("%Tier").select(Save.TIERS.find(tier))
	journal.leave()
	var data: Dictionary = village.save.load_data()
	return (
		data.tier == tier
		and data.placement.source == "quiz"
		and data.placement.recommended_tier == "expert"
		and data.placement.intended_chapter == 3
		and data.placement.starting_chapter == 1
		and data.xp == before.xp
		and data.hint_requests == before.hint_requests
		and data.drafts == before.drafts
		and data.completed == before.completed
	)


func _chapter() -> bool:
	if not journal.visible or not await QuizRun.finish(journal, cases.quiz, tier):
		return false
	var disk: Dictionary = village.save.load_data()
	var chapter := 3 if tier == "expert" else 1
	if (
		disk.placement.intended_chapter != chapter
		or disk.placement.starting_chapter != 1
		or disk.xp != 0
		or (chapter == 3 and "Chapter 3 is not built yet" not in journal.get_node("%Intro").text)
	):
		return false
	journal.leave()
	if not await _level(village.KEEPER, "L01") or not await _level(village.ROAD_KEEPER, "L02"):
		return false
	if not await _boss() or not await _ending():
		return false
	return tier != "standard" or await _retake()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2 or args[1] not in Save.TIERS:
		quit(1)
		return
	var profile := args[0].path_join("chapter-profile")
	if DirAccess.dir_exists_absolute(profile):
		printerr("Chapter run requires a fresh disposable profile")
		quit(1)
		return
	cases = JSON.parse_string(FileAccess.get_file_as_string(args[0].path_join("cases.json")))
	tier = args[1]
	village = Village.instantiate()
	village.save = Save.new(profile)
	root.add_child(village)
	scroll = village.scroll
	journal = village.journal
	if not await _chapter():
		printerr("Chapter run failed: ", tier, ", ", scroll.level_id, ", journal ", journal.page)
		quit(1)
		return
	print("Disposable chapter run complete.")
	village.notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
