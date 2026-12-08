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
var chapter_elapsed := 0.0
var reference_runs := {}
var first_chapter := 1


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


func _submit(source: Variant) -> bool:
	BossRun.fill_editor(scroll, source)
	var grade: Dictionary = await scroll.grade(true)
	if grade.has("elapsed_s"):
		var last: Dictionary = grade.stages[-1]
		print(
			"%s %s: %s/%s, %.3f grading s"
			% [tier, scroll.level_id, last.name, last.status, float(grade.elapsed_s)]
		)
	if not grade.get("passed", false) or grade.stages[-1].name != "checks":
		printerr(tier, " ", scroll.level_id, ": ", scroll.get_node("%Output").text)
		return false
	elapsed += float(grade.elapsed_s)
	chapter_elapsed += float(grade.elapsed_s)
	if tier == "standard" and not reference_runs.has(scroll.level_id):
		var submitted: Dictionary = scroll.sources.duplicate()
		if scroll.level_id == "L08":
			submitted["lock-answer.txt"] = str(scroll.get_node("%LockPick").selected - 1)
		reference_runs[scroll.level_id] = {"files": submitted, "grade": grade}
	return true


func _level(keeper: Vector2, level: String) -> bool:
	if not await _open(keeper, level):
		return false
	if level == "L07":
		var before: String = scroll.get_node("%Editor").text
		var result: String = scroll.get_node("%Output").text
		await scroll.read_state()
		var ledger: String = scroll.get_node("%Output").text
		if not (
			"terraform state list\naws_s3_bucket.records" in ledger
			and "terraform state show aws_s3_bucket.records" in ledger
			and "quest-archive-records" in ledger
			and scroll.get_node("%Editor").text == before
		):
			return false
		await scroll.read_state()
		if scroll.viewing_state or scroll.get_node("%Output").text != result:
			return false
	if tier != "expert":
		var prior_xp: float = scroll.data.xp
		var prior_count: int = scroll.data.hint_requests
		await scroll.hint()
		if scroll.data.xp != maxf(0, prior_xp - 1) or scroll.data.hint_requests != prior_count + 1:
			return false
	return await _submit(cases[level])


func _boss(level: String, boss: Dictionary) -> bool:
	if not await _open(village.WELL_KEEPER, level):
		return false
	if tier == "expert":
		if not scroll.case_log.is_empty() or not scroll.phase_receipt.is_empty():
			return false
		await scroll.grade(false)
	if scroll.case_log.is_empty() or scroll.phase != 1:
		return false
	for choices in boss.choices:
		if not await BossRun.answer(scroll, choices):
			return false
	if level == "B03":
		var select: OptionButton = scroll.get_node("%FileSelect")
		select.select(1)
		select.item_selected.emit(1)
		if (
			scroll.get_node("%Editor").editable
			or 'module "moss"' not in scroll.get_node("%Editor").text
		):
			return false
		select.select(0)
		select.item_selected.emit(0)
	return await _submit(boss.reference)


func _ending(district: int) -> bool:
	var completed := []
	for c in range(first_chapter, district + 1):
		completed.append_array(village.QUESTS[c])
	var played := district - first_chapter + 1
	var hints := 0 if tier == "expert" else 2 * played
	var per_chapter: float = {"guided": 45.0, "standard": 67.5, "expert": 90.0}[tier]
	var expected := per_chapter * played - maxi(0, hints - 1)
	var disk: Dictionary = village.save.load_data()
	var summary_text: String = journal.get_node("%Note").text
	var unlocked := mini(5, maxi(3 if tier != "standard" else 1, district + 1))
	if (
		not village.boss_defeated
		or disk.completed != completed
		or disk.unlocked_chapters != range(1, unlocked + 1)
		or disk.active_chapter != district
		or disk.xp != expected
		or disk.hint_requests != hints
		or not journal.visible
		or journal.page != "ending"
		or ("CHAPTER %d COMPLETE" % district) not in journal.get_node("%Kicker").text
		or (
			("XP: %s   |   Hints requested: %d" % [Save.xp_text(expected), hints])
			not in summary_text
		)
		or (district == 5 and ("Quests recorded: %d / 15" % completed.size()) not in summary_text)
	):
		return false
	await journal.primary()
	if not village.get_node("HUD/Progress").text.begins_with(Save.xp_text(expected) + " XP"):
		return false
	print(
		(
			"Through Chapter %d %s: %s XP; %d hints; %.3f chapter / %.3f total grading s"
			% [district, tier, Save.xp_text(expected), hints, chapter_elapsed, elapsed]
		)
	)
	chapter_elapsed = 0.0
	return true


func _retake(target: String) -> bool:
	var before: Dictionary = village.save.load_data()
	village.get_node("HUD/Settings").pressed.emit()
	if not await QuizRun.finish(journal, cases.quiz, target):
		return false
	journal.get_node("%Tier").select(Save.TIERS.find(tier))
	journal.leave()
	var data: Dictionary = village.save.load_data()
	return (
		data.tier == tier
		and data.placement.source == "quiz"
		and data.placement.recommended_tier == target
		and data.placement.intended_chapter == (3 if target == "expert" else 1)
		and data.placement.starting_chapter == (3 if target == "expert" else 1)
		and data.xp == before.xp
		and data.hint_requests == before.hint_requests
		and data.drafts == before.drafts
		and data.completed == before.completed
		and (
			data.unlocked_chapters
			== ([1, 2, 3] if target == "expert" else before.unlocked_chapters)
		)
	)


func _travel(to: int) -> bool:
	village.get_node("HUD/Travel").pressed.emit()
	return (
		village.chapter == to
		and village.save.load_data().active_chapter == to
		and ("Chapter %d:" % to) in village.get_node("HUD/Title").text
	)


func _locked_keepers() -> bool:
	for keeper in [village.ROAD_KEEPER, village.WELL_KEEPER]:
		village.player.position = keeper + Vector2(40, 35)
		if not village.nearby_level().is_empty():
			return false
	return true


func _placement() -> bool:
	if not journal.visible or not await QuizRun.finish(journal, cases.quiz, tier):
		return false
	var disk: Dictionary = village.save.load_data()
	var chapter := 3 if tier == "expert" else 1
	if (
		disk.placement.intended_chapter != chapter
		or disk.placement.starting_chapter != chapter
		or disk.active_chapter != chapter
		or disk.xp != 0
		or (chapter == 3 and "start in Chapter 3" not in journal.get_node("%Intro").text)
	):
		return false
	journal.leave()
	if tier == "expert":
		return (
			_locked_keepers()
			and _travel(1)
			and _travel(2)
			and _locked_keepers()
			and _travel(3)
			and await _retake("guided")
			and village.chapter == 3
		)
	if tier == "guided":
		return (
			village.get_node("HUD/Travel").disabled
			and await _retake("expert")
			and village.chapter == 3
		)
	return village.get_node("HUD/Travel").disabled and _travel(1)


func _foundations() -> bool:
	if not await _level(village.KEEPER, "L01") or not await _level(village.ROAD_KEEPER, "L02"):
		return false
	if not await _boss("B01", cases.boss) or not await _ending(1):
		return false
	return true


func _wiring() -> bool:
	if not _travel(2) or not _locked_keepers():
		return false
	if not await _level(village.KEEPER, "L03") or not await _level(village.ROAD_KEEPER, "L04"):
		return false
	if not await _boss("B02", cases.B02) or not await _ending(2):
		return false
	var reward: float = scroll.data.xp
	if (
		not _travel(3)
		or not _travel(1)
		or not village.boss_defeated
		or not _travel(2)
		or not village.boss_defeated
	):
		return false
	if tier == "standard":
		if not await _open(village.KEEPER, "L03") or not await _submit(cases.L03):
			return false
	chapter_elapsed = 0
	return village.save.load_data().xp == reward and await _retake("expert")


func _scale() -> bool:
	if village.chapter != 3 or not _locked_keepers():
		return false
	if not await _level(village.KEEPER, "L05") or not await _level(village.ROAD_KEEPER, "L06"):
		return false
	var disk: Dictionary = village.save.load_data()
	if disk.drafts.L06[tier] != cases.L06:
		return false
	if not await _boss("B03", cases.B03) or not await _ending(3):
		return false
	return village.save.load_data().drafts.B03[tier] == {Save.CHILD_FILE: cases.B03.reference}


func _state() -> bool:
	if not _travel(4) or not _locked_keepers():
		return false
	if not await _level(village.KEEPER, "L07") or not await _level(village.ROAD_KEEPER, "L08"):
		return false
	return await _boss("B04", cases.B04) and await _ending(4)


func _production() -> bool:
	if not _travel(5) or not _locked_keepers():
		return false
	if not await _level(village.KEEPER, "L09") or not await _level(village.ROAD_KEEPER, "L10"):
		return false
	if not await _boss("B05", cases.B05) or not await _ending(5):
		return false
	var before: Dictionary = village.save.load_data()
	if before.drafts.L10[tier] != cases.L10 or before.drafts.B05[tier] != cases.B05.reference:
		return false
	if tier == "standard" and not await _replay_monolith(before):
		return false
	village.get_node("HUD/Settings").pressed.emit()
	journal.get_node("%Summary").pressed.emit()
	return (
		journal.page == "ending" and "village keeps its history" in journal.get_node("%Heading").text
	)


func _replay_monolith(before: Dictionary) -> bool:
	if not await _boss("B05", cases.B05) or journal.visible:
		return false
	var after: Dictionary = village.save.load_data()
	return after.xp == before.xp and after.completed == before.completed


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() not in [2, 3] or args[1] not in Save.TIERS:
		quit(1)
		return
	if args.size() == 3 and args[2] != "whole-game":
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
	var ok := await _placement()
	first_chapter = 1 if tier == "standard" or args.size() == 3 else 3
	if ok and first_chapter == 1 and village.chapter == 3:
		ok = _travel(1)
	if ok and first_chapter == 1:
		ok = await _foundations() and await _wiring()
	if not ok or not await _scale() or not await _state() or not await _production():
		printerr("Chapter run failed: ", tier, ", ", scroll.level_id, ", journal ", journal.page)
		quit(1)
		return
	if tier == "standard":
		var archive := FileAccess.open(args[0].path_join("reference-grades.json"), FileAccess.WRITE)
		archive.store_string(JSON.stringify(reference_runs))
		archive.close()
	print("Disposable chapter run complete.")
	village.notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
