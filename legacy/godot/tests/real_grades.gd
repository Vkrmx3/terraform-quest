extends SceneTree

const Village := preload("res://village.tscn")
const Save := preload("res://save_store.gd")


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var dir := OS.get_cmdline_user_args()[0]
	var fixtures: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string(dir.path_join("cases.json"))
	)
	var village := Village.instantiate()
	village.save = Save.new(dir.path_join("test-save"))
	root.add_child(village)
	village.journal.leave()
	var scroll = village.scroll
	await scroll.open()
	if not scroll.loaded:
		printerr(scroll.get_node("%Output").text)
		quit(1)
		return
	for name_of_case in ["solution", "misspelled-argument"]:
		scroll.get_node("%Editor").text = fixtures[name_of_case]
		var is_solution: bool = name_of_case == "solution"
		var marker := dir.path_join("grading")
		FileAccess.open(marker, FileAccess.WRITE).store_string(name_of_case)
		# Only preview the reference. Never run a passing Apply or use the player's save.
		var grade: Dictionary = await scroll.grade(not is_solution)
		DirAccess.remove_absolute(marker)
		var text: String = scroll.get_node("%Output").text
		if grade.is_empty() or grade.stages.is_empty():
			printerr(text)
			quit(1)
			return
		var last: Dictionary = grade.stages[-1]
		print(
			(
				"%s: %s/%s; %s s; peak job %s bytes"
				% [name_of_case, last.name, last.status, grade.elapsed_s, grade.peak_job_bytes]
			)
		)
		var ok := bool(grade.passed) == is_solution
		if is_solution:
			ok = ok and last.name == "checks" and "Plan: 1 to add" in text
		else:
			ok = (
				ok
				and last.name == "validate"
				and last.status == "fail"
				and "Unsupported argument" in text
			)
		if not ok or not scroll.data.completed.is_empty() or village.restored:
			printerr(text, "\n", last.message)
			quit(1)
			return
	print("M3 E2E: real Scroll preview and failed Apply matched; no level completed.")
	quit(0)
