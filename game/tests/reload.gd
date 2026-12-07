extends SceneTree

const Village := preload("res://village.tscn")
const Save := preload("res://save_store.gd")


func _initialize() -> void:
	call_deferred("_run")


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
	var grade: Dictionary = await scroll.grade(true)
	if not grade.get("passed", false):
		printerr(scroll.get_node("%Output").text)
		return false
	return village.restored and not scroll.dirty and scroll.data.completed == ["L01"]


func _reload(village, cases: Dictionary) -> bool:
	var scroll = village.scroll
	if not village.restored or scroll.data.completed != ["L01"] or scroll.data.tier != "standard":
		return false
	await scroll.open()
	return (
		scroll.loaded
		and scroll.get_node("%Editor").text == cases.draft
		and scroll.get_node("%Tier").get_selected_id() == 1
	)


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2 or args[1] not in ["finish", "reload"]:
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
	var ok := await _finish(village, cases) if finishing else await _reload(village, cases)
	if not ok:
		printerr("L01 ", args[1], ": unexpected grade, tier, draft or building state")
		quit(1)
		return
	print("L01 recorded in disposable profile" if finishing else "L01 restored from disk")
	village.notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
