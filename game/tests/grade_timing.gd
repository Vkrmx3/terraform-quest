extends SceneTree

const Village := preload("res://village.tscn")
const Save := preload("res://save_store.gd")
const BossRun := preload("res://tests/boss_run.gd")


func _initialize() -> void:
	call_deferred("_run")


func _measure(village, cases: Dictionary) -> bool:
	var scroll = village.scroll
	await scroll.open(cases.level)
	if not scroll.loaded:
		return false
	if cases.level == "B01":
		for answers in cases.choices:
			if not await BossRun.answer(scroll, answers):
				return false
	scroll.get_node("%Editor").text = cases.reference
	for label in ["first", "repeat 1", "repeat 2"]:
		var started := Time.get_ticks_msec()
		var result: Dictionary = await scroll.grade(false)
		var wall := (Time.get_ticks_msec() - started) / 1000.0
		if not result.get("passed", false):
			printerr(scroll.get_node("%Output").text, " ", result.get("stages", []))
			return false
		print(
			(
				"%s %s: client %.3f s; job %.3f s; peak %.0f bytes"
				% [cases.level, label, wall, result.elapsed_s, result.peak_job_bytes]
			)
		)
	return village.save.load_data().completed.is_empty()


func _run() -> void:
	var temp := OS.get_cmdline_user_args()[0]
	var cases: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string(temp.path_join("timing.json"))
	)
	var village := Village.instantiate()
	village.save = Save.new(temp.path_join("profile"))
	village.get_node("HUD/Scroll").record_completion = false
	root.add_child(village)
	village.journal.leave()
	if not await _measure(village, cases):
		quit(1)
		return
	print("Fresh-launch grade timings complete; no level recorded.")
	quit(0)
