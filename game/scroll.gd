extends PanelContainer

signal rebuilt(level: String, message: String)
signal save_warning(message: String)

const Save := preload("res://save_store.gd")
const Feedback := preload("res://grade_view.gd")
var level_id := "L01"
var store: Save
var data: Dictionary
var busy := false
var loaded := false
var dirty := false
var starter := ""
var cursor := ""
var hints_left := 0
var record_completion := true


func _ready() -> void:
	for name_of_tier in Save.TIERS:
		%Tier.add_item(name_of_tier.capitalize())
	%Tier.item_selected.connect(_switch_tier)
	%Close.pressed.connect(close)
	%Plan.pressed.connect(grade.bind(false))
	%Apply.pressed.connect(grade.bind(true))
	%Hint.pressed.connect(hint)
	%Reset.pressed.connect(_reset)
	%Editor.text_changed.connect(_edited)
	$Debounce.timeout.connect(flush)
	var colors := CodeHighlighter.new()
	colors.symbol_color = Color("#e6eee9")
	colors.member_variable_color = Color("#d8ece6")
	for keyword in ["resource", "variable", "locals", "output"]:
		colors.add_keyword_color(keyword, Color("#70d8af"))
	colors.add_color_region('"', '"', Color("#f1cf82"))
	colors.add_color_region("#", "", Color("#96aba7"), true)
	%Editor.syntax_highlighter = colors


func open(quest := "L01") -> void:
	if busy:
		return
	flush()
	level_id = quest
	show()
	%Tier.select(Save.TIERS.find(data.tier))
	await _load_level()


func close() -> void:
	if not busy:
		flush()
		hide()


func flush() -> void:
	if not dirty:
		return
	dirty = store.store(data) != OK
	if dirty:
		var message := "Could not save your scroll to the user folder."
		%Output.text += "\n" + message
		save_warning.emit(message)


func _controls() -> void:
	%Plan.disabled = busy or not loaded
	%Apply.disabled = busy or not loaded
	%Reset.disabled = busy or not loaded
	%HintSection.visible = data.tier != "expert"
	%Hint.disabled = busy or not loaded or hints_left == 0
	%Editor.editable = loaded and not busy
	%Tier.disabled = busy
	%Close.disabled = busy


func _switch_tier(index: int) -> void:
	if busy:
		return
	data.tier = Save.TIERS[index]
	dirty = true
	flush()
	await _load_level()


func _load_level() -> void:
	loaded = false
	busy = true
	cursor = ""
	hints_left = 0
	%Title.text = "Village Scroll  /  " + level_id
	%Brief.text = "Consulting the keeper..."
	%HintText.text = ""
	%Editor.text = ""
	%Output.text = ""
	_controls()
	var response: Dictionary = await $Api.fetch_level(level_id, data.tier)
	if response.ok:
		display_level(response.data)
	else:
		%Brief.text = "The scroll could not open this quest."
		%Output.text = response.message
	busy = false
	_controls()


func display_level(content: Dictionary) -> void:
	if (
		content.get("id") != level_id
		or content.get("tier") != data.tier
		or not content.get("starter_code") is String
	):
		%Output.text = "The checker returned the wrong level or tier."
		return
	starter = content.starter_code
	%Title.text = "%s  /  %s" % [level_id, content.get("title", "Village Scroll")]
	var lines := PackedStringArray([content.get("goal", "")])
	if data.tier == "guided":
		lines.append(str(content.get("story", "")).strip_edges())
		lines.append(str(content.get("concept_card", "")))
	%Brief.custom_minimum_size.y = 132 if data.tier == "guided" else 60
	%Brief.text = "\n".join(lines)
	%Editor.text = data.drafts.get(level_id, {}).get(data.tier, starter)
	hints_left = int(content.get("hint_count", 0))
	cursor = ""
	%HintText.text = "Choose Next hint for a nudge from the keeper."
	%Output.text = "Edit main.tf, then Plan to preview your spell. Nothing is deployed."
	if content.has("hint") and data.tier == "guided":
		display_hint(content.hint)
	loaded = true


func _edited() -> void:
	if not loaded or busy:
		return
	if not data.drafts.has(level_id):
		data.drafts[level_id] = {}
	data.drafts[level_id][data.tier] = %Editor.text
	dirty = true
	$Debounce.start()


func _reset() -> void:
	%Editor.text = starter
	_edited()
	flush()


func hint() -> void:
	if busy or not loaded or data.tier == "expert" or hints_left == 0:
		return
	busy = true
	_controls()
	var response: Dictionary = await $Api.next_hint(level_id, data.tier, cursor)
	if response.ok:
		display_hint(response.data)
	else:
		%HintText.text = response.message
	busy = false
	_controls()


func display_hint(layer: Dictionary) -> void:
	cursor = layer.cursor
	hints_left = int(layer.remaining)
	%HintText.text = "Hint %d (%d XP quote only): %s" % [layer.layer, layer.xp_cost, layer.hint]
	if int(layer.layer) > int(data.hints_used.get(level_id, 0)):
		data.hints_used[level_id] = int(layer.layer)
		dirty = true
		flush()


func grade(apply: bool) -> Dictionary:
	if busy or not loaded:
		return {}
	busy = true
	_controls()
	flush()
	%Output.text = "The checker is reading your spell. Plan only; nothing is deployed..."
	var response: Dictionary = await $Api.submit(level_id, data.tier, %Editor.text)
	busy = false
	_controls()
	if not response.ok:
		%Output.text = response.message
		return {}
	var view := Feedback.present(response.data, apply, level_id)
	%Output.text = view.text
	if view.complete:
		if record_completion and level_id not in data.completed:
			data.completed.append(level_id)
			dirty = true
		flush()
		hide()
		rebuilt.emit(level_id, view.text)
	return response.data
