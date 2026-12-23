extends SceneTree

const Village := preload("res://village.tscn")
const Save := preload("res://save_store.gd")


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		quit(1)
		return
	var village := Village.instantiate()
	village.save = Save.new(args[0])
	root.add_child(village)
	village.journal.leave()
	await village.scroll.open()
	if not village.scroll.loaded:
		printerr(village.scroll.get_node("%Output").text)
		quit(1)
		return
	print("Village, L01 Scroll and loopback checker ready; no grade submitted.")
	quit(0)
