extends RefCounted

const TIERS := ["guided", "standard", "expert"]
const MAX_SAVE_BYTES := 4000000
var folder: String


func _init(directory := "user://saves") -> void:
	folder = ProjectSettings.globalize_path(directory)


static func fresh() -> Dictionary:
	return {"version": 1, "tier": "guided", "completed": [], "hints_used": {}, "drafts": {}}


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
		or value.version != 1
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
	return true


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
			data.version = int(data.version)
			for level in data.hints_used:
				data.hints_used[level] = int(data.hints_used[level])
			return data
	return fresh()


func store(data: Dictionary) -> Error:
	var text := JSON.stringify(data)
	if not _valid(data) or text.to_utf8_buffer().size() > MAX_SAVE_BYTES:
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
