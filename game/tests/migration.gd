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
		migrated.version != 4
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
	invalid.version = 5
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
		for version in [2, 3]:
			if not _upgrade(dir, reason, version, migrated.duplicate(true)):
				printerr("v", version, " migration lost ", reason, " route")
				quit(1)
				return
	for district in [4, 5]:
		if not _placement_unlock(dir, district):
			printerr("Placement unlock and travel lost after a lower placement: ", district)
			quit(1)
			return
	print("Saved v1/v2/v3 migrated to v4; district, progress, drafts and half XP survived.")
	quit(0)


func _placement_unlock(dir: String, district: int) -> bool:
	var later := Save.fresh()
	later.placement = Save.manual_placement("expert", "quiz")
	later.placement.intended_chapter = district
	later.placement.starting_chapter = 3
	var later_store := Save.new(dir.path_join("later" + str(district)))
	if (
		later_store.store(later) != OK
		or later_store.load_data().unlocked_chapters != range(1, district + 1)
	):
		return false
	var returning := later_store.load_data()
	returning.active_chapter = district
	returning.placement = Save.manual_placement("guided")
	return later_store.store(returning) == OK and later_store.load_data() == returning


func _upgrade(dir: String, reason: String, version: int, legacy: Dictionary) -> bool:
	legacy.version = version
	if version == 2:
		legacy.erase("active_chapter")
		legacy.erase("unlocked_chapters")
	else:
		legacy.active_chapter = 2
		legacy.unlocked_chapters = [1, 2]
	legacy.hint_requests = 5
	if reason == "quiz":
		legacy.placement = Save.manual_placement("expert", "quiz")
		legacy.placement.intended_chapter = version
		legacy.tier = "guided"
	else:
		legacy.completed = ["L01", "L02", "B01"]
		if version == 3:
			legacy.completed.append_array(["L03", "L04", "B02"])
	var profile := dir.path_join(reason + str(version))
	if DirAccess.make_dir_absolute(profile) != OK:
		return false
	_write(profile, 1, legacy)
	var store := Save.new(profile)
	var upgraded := store.load_data()
	if (
		upgraded.unlocked_chapters != ([1, 2, 3] if version == 3 else [1, 2])
		or upgraded.active_chapter != (2 if version == 3 else 1)
		or upgraded.version != 4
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
