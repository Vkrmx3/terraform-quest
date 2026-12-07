extends SceneTree

const Save := preload("res://save_store.gd")


func _initialize() -> void:
	var dir := OS.get_cmdline_user_args()[0].path_join("old-profile")
	if DirAccess.make_dir_absolute(dir) != OK:
		printerr("Could not create disposable migration profile")
		quit(1)
		return
	var store := Save.new(dir)
	var old := {
		"version": 1,
		"tier": "expert",
		"completed": ["L01"],
		"hints_used": {"L01": 2},
		"drafts": {"L01": {"expert": "# my original draft"}}
	}
	_write(dir, 1, old)
	var migrated := store.load_data()
	if (
		migrated.version != 3
		or migrated.unlocked_chapters != [1]
		or migrated.active_chapter != 1
		or migrated.xp != 0
		or migrated.hint_requests != 0
		or migrated.placement != Save.manual_placement("expert", "legacy")
		or migrated.tier != old.tier
		or migrated.completed != old.completed
		or migrated.drafts != old.drafts
		or migrated.hints_used != old.hints_used
		or FileAccess.file_exists(dir.path_join("save-0000000000000001.json"))
	):
		printerr("Original fields were not migrated and published: ", migrated)
		quit(1)
		return
	migrated.xp = 37.5
	if store.store(migrated) != OK:
		printerr("Could not store migrated profile with fractional XP")
		quit(1)
		return
	var invalid := migrated.duplicate(true)
	invalid.xp = -1
	_write(dir, 4, invalid)
	invalid.xp = 0.25
	_write(dir, 5, invalid)
	invalid.xp = 100
	invalid.version = 4
	_write(dir, 6, invalid)
	invalid.version = 2.5
	_write(dir, 7, invalid)
	invalid.version = 3
	invalid.unlocked_chapters = [1, 2.5]
	_write(dir, 8, invalid)
	invalid.unlocked_chapters = [1]
	invalid.active_chapter = 2
	_write(dir, 9, invalid)
	if Save.new(dir).load_data() != migrated:
		printerr("Failed to recover the valid generation with 37.5 XP")
		quit(1)
		return
	for reason in ["quiz", "boss"]:
		if not _from_v2(dir, reason, migrated.duplicate(true)):
			printerr("v2 district migration did not preserve ", reason, " route")
			quit(1)
			return
	print("Saved v1 and v2 migrated to v3; unlocks, exact half XP and original progress survived.")
	quit(0)


func _from_v2(dir: String, reason: String, legacy: Dictionary) -> bool:
	legacy.version = 2
	legacy.erase("active_chapter")
	legacy.erase("unlocked_chapters")
	legacy.hint_requests = 5
	if reason == "quiz":
		legacy.placement = Save.manual_placement("expert", "quiz")
		legacy.placement.intended_chapter = 2
		legacy.tier = "guided"
	else:
		legacy.completed = ["L01", "L02", "B01"]
	var profile := dir.path_join(reason)
	if DirAccess.make_dir_absolute(profile) != OK:
		return false
	_write(profile, 1, legacy)
	var store := Save.new(profile)
	var upgraded := store.load_data()
	if (
		upgraded.unlocked_chapters != [1, 2]
		or upgraded.active_chapter != 1
		or upgraded.version != 3
	):
		return false
	for key in ["placement", "tier", "completed", "drafts", "hints_used", "hint_requests", "xp"]:
		if upgraded[key] != legacy[key]:
			printerr("v2 lost ", key)
			return false
	return Save.new(profile).load_data() == upgraded


func _write(dir: String, serial: int, data: Dictionary) -> void:
	var f := FileAccess.open(dir.path_join("save-%016d.json" % serial), FileAccess.WRITE)
	f.store_string(JSON.stringify(data))
	f.close()
