extends RefCounted

const TIERS := ["guided", "standard", "expert"]
const MAX_SAVE_BYTES := 4000000
var folder: String


func _init(directory := "user://saves") -> void:
	folder = ProjectSettings.globalize_path(directory)


static func fresh() -> Dictionary:
	return {
		"version": 3,
		"unlocked_chapters": [1],
		"active_chapter": 1,
		"tier": "guided",
		"completed": [],
		"hints_used": {},
		"drafts": {},
		"xp": 0.0,
		"hint_requests": 0,
		"placement": {}
	}


static func xp_text(xp: float) -> String:
	return str(int(xp)) if xp == floor(xp) else "%.1f" % xp


static func manual_placement(tier: String, source := "manual") -> Dictionary:
	return {
		"recommended_tier": tier, "intended_chapter": 1, "starting_chapter": 1, "source": source
	}


static func _valid_progress(data: Dictionary) -> bool:
	var xp: Variant = data.get("xp")
	var count: Variant = data.get("hint_requests")
	var place: Variant = data.get("placement")
	if (
		typeof(xp) not in [TYPE_INT, TYPE_FLOAT]
		or not is_finite(xp)
		or xp < 0
		or xp * 2 != floor(xp * 2)
		or typeof(count) not in [TYPE_INT, TYPE_FLOAT]
		or count < 0
		or count != int(count)
		or not place is Dictionary
	):
		return false
	return (
		place.is_empty()
		or (
			place.get("source") in ["manual", "legacy", "quiz"]
			and place.get("recommended_tier") in TIERS
			and typeof(place.get("intended_chapter")) in [TYPE_INT, TYPE_FLOAT]
			and place.intended_chapter >= 1
			and place.intended_chapter <= 3
			and place.intended_chapter == int(place.intended_chapter)
			and typeof(place.get("starting_chapter")) in [TYPE_INT, TYPE_FLOAT]
			and place.starting_chapter == 1
		)
	)


static func unlock_earned_chapters(data: Dictionary) -> void:
	if (
		data.unlocked_chapters.size() == 1
		and ("B01" in data.completed or data.placement.get("intended_chapter", 1) >= 2)
	):
		data.unlocked_chapters.append(2)


static func _valid_chapters(data: Dictionary) -> bool:
	var chapters: Variant = data.get("unlocked_chapters")
	var active: Variant = data.get("active_chapter")
	return (
		chapters is Array
		and chapters.size() in [1, 2]
		and typeof(chapters[0]) in [TYPE_INT, TYPE_FLOAT]
		and chapters[0] == 1
		and (
			chapters.size() == 1
			or (typeof(chapters[1]) in [TYPE_INT, TYPE_FLOAT] and chapters[1] == 2)
		)
		and typeof(active) in [TYPE_INT, TYPE_FLOAT]
		and (active == 1 or (active == 2 and chapters.size() == 2))
	)


func _generations() -> PackedStringArray:
	var files := PackedStringArray()
	if DirAccess.dir_exists_absolute(folder):
		for name in DirAccess.get_files_at(folder):
			var serial := name.trim_prefix("save-").trim_suffix(".json")
			if (
				name == "save-" + serial + ".json"
				and serial.length() == 16
				and serial.is_valid_int()
			):
				files.append(name)
	files.sort()
	return files


static func _valid(value: Variant) -> bool:
	if (
		not value is Dictionary
		or typeof(value.get("version")) not in [TYPE_INT, TYPE_FLOAT]
		or (value.version != 1 and value.version != 2 and value.version != 3)
		or value.get("tier") not in TIERS
	):
		return false
	if (
		not value.get("completed") is Array
		or not value.get("drafts") is Dictionary
		or not value.get("hints_used") is Dictionary
	):
		return false
	for level in value.completed:
		if not level is String:
			return false
	for count in value.hints_used.values():
		if (
			typeof(count) not in [TYPE_INT, TYPE_FLOAT]
			or count < 0
			or count > 3
			or count != int(count)
		):
			return false
	for drafts in value.drafts.values():
		if not drafts is Dictionary:
			return false
		for tier in drafts:
			if tier not in TIERS or not drafts[tier] is String:
				return false
	return (
		value.version == 1
		or (_valid_progress(value) and (value.version == 2 or _valid_chapters(value)))
	)


func load_data() -> Dictionary:
	var files := _generations()
	files.reverse()
	for name in files:
		var file := FileAccess.open(folder.path_join(name), FileAccess.READ)
		if not file or file.get_length() > MAX_SAVE_BYTES:
			continue
		var json := JSON.new()
		if json.parse(file.get_as_text()) == OK and _valid(json.data):
			var data: Dictionary = json.data
			file.close()
			for level in data.hints_used:
				data.hints_used[level] = int(data.hints_used[level])
			var migrating: bool = data.version < 3
			if data.version == 1:
				data.xp = 0.0
				data.hint_requests = 0
				data.placement = manual_placement(data.tier, "legacy")
			data.xp = float(data.xp)
			data.hint_requests = int(data.hint_requests)
			if not data.placement.is_empty():
				data.placement.intended_chapter = int(data.placement.intended_chapter)
				data.placement.starting_chapter = int(data.placement.starting_chapter)
			data.version = 3
			data.active_chapter = int(data.get("active_chapter", 1)) if not migrating else 1
			data.unlocked_chapters = (
				[1] if migrating or data.unlocked_chapters.size() == 1 else [1, 2]
			)
			unlock_earned_chapters(data)
			if migrating:
				store(data)
			return data
	return fresh()


func store(data: Dictionary) -> Error:
	var text := JSON.stringify(data)
	if not _valid(data) or data.version != 3 or text.to_utf8_buffer().size() > MAX_SAVE_BYTES:
		return ERR_INVALID_DATA
	var err := DirAccess.make_dir_recursive_absolute(folder)
	if err != OK:
		return err
	var old := _generations()
	var serial := 1 if old.is_empty() else 1 + old[-1].substr(5, 16).to_int()
	var next := folder.path_join("save-%016d.json" % serial)
	var temp := folder.path_join("pending-%d.tmp" % OS.get_process_id())
	var file := FileAccess.open(temp, FileAccess.WRITE)
	if not file:
		return FileAccess.get_open_error()
	file.store_string(text)
	file.flush()
	err = file.get_error()
	file.close()
	# Godot 4.4.1 on Windows unlinks an existing rename target. Publish to a new
	# generation instead; even a crash before pruning leaves a complete latest save.
	if err == OK:
		err = DirAccess.rename_absolute(temp, next)
	if err == OK:
		for name in old:
			DirAccess.remove_absolute(folder.path_join(name))
	else:
		DirAccess.remove_absolute(temp)
	return err
