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
var phase := 0
var phase_receipt := ""
var case_log := ""
var case_intro := ""
var case_title := ""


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
	%Questions.choice_changed.connect(_controls)
	$Debounce.timeout.connect(flush)
	var colors := CodeHighlighter.new()
	colors.symbol_color = Color("#e6eee9")
	colors.member_variable_color = Color("#d8ece6")
	colors.number_color = Color("#9ddbf0")
	colors.function_color = Color("#acd9b3")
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
	if not record_completion:
		dirty = false
		return
	dirty = store.store(data) != OK
	if dirty:
		var message := "Could not save your scroll to the user folder."
		%Output.text += "\n" + message
		save_warning.emit(message)


func _controls() -> void:
	var quiz := phase in [1, 2]
	var sealed := quiz and phase_receipt.is_empty()
	var reading := quiz and not case_log.is_empty()
	%Brief.size_flags_vertical = Control.SIZE_EXPAND_FILL if reading else Control.SIZE_FILL
	%Workspace.size_flags_vertical = Control.SIZE_FILL if reading else Control.SIZE_EXPAND_FILL
	%Output.custom_minimum_size.y = 54 if reading else 108
	%Questions.visible = quiz
	%Questions.set_locked(busy)
	%Editor.visible = not quiz
	%Plan.visible = not quiz or sealed
	%Plan.text = "Plan: collect evidence" if sealed else "Plan"
	%Plan.disabled = busy or not loaded
	%Apply.visible = not sealed
	%Apply.disabled = busy or not loaded or (quiz and not %Questions.complete())
	%Apply.text = ["Apply to village", "Check matches", "Check causes", _repair_label()][phase]
	%Reset.visible = not quiz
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
	phase = 0
	phase_receipt = ""
	case_log = ""
	case_intro = ""
	%Questions.configure([])
	%File.text = "main.tf"
	%BriefTitle.text = "Quest brief"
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
	var minimum := 132 if data.tier == "guided" else 60
	%Brief.text = "\n".join(lines)
	%Brief.custom_minimum_size.y = clampi(%Brief.get_content_height() + 16, minimum, 174)
	%Editor.text = data.drafts.get(level_id, {}).get(data.tier, starter)
	hints_left = int(content.get("hint_count", 0))
	cursor = ""
	%HintText.text = "Ask the keeper for a nudge. Hints are available even at 0 XP."
	%Output.text = "Edit main.tf, then Plan to preview your spell. Nothing is deployed."
	if content.has("hint") and data.tier == "guided":
		display_hint(content.hint)
	if content.get("kind") == "boss":
		case_title = content.title
		case_intro = "\n".join(lines)
		_display_phase(content)
	loaded = true


func _repair_label() -> String:
	return "Repair the gate" if level_id == "B02" else "Repair the well"


func _display_phase(view: Dictionary) -> void:
	phase = int(view.phase)
	phase_receipt = view.get("receipt", "")
	if view.has("log"):
		case_log = view.log
	var headings := ["", "Match the evidence", "Name the causes", _repair_label()]
	%Title.text = "%s  /  %d of 3" % [case_title, phase]
	%BriefTitle.text = headings[phase]
	if phase < 3:
		%Editor.text = ""
		%Questions.configure(view.get("questions", []))
		%File.text = "Field notes" if phase == 1 else "Keeper's questions"
		%Brief.text = case_intro
		if not case_log.is_empty():
			%BriefTitle.text += "  |  Casebook (scroll to read)"
			%Brief.text += "\n\n" + case_log
		%Brief.custom_minimum_size.y = 165 if not case_log.is_empty() else 60
		%Output.text = (
			"Choose one answer per page, then check the whole set."
			if not phase_receipt.is_empty()
			else "No evidence collected."
		)
	else:
		starter = view.starter_code
		%File.text = "main.tf"
		%Editor.text = data.drafts.get(level_id, {}).get(data.tier, starter)
		%Brief.text = view.goal
		%Brief.custom_minimum_size.y = 64
		%Output.text = "Both investigations passed. Plan previews; Repair records a passing fix."
	%Brief.scroll_to_line(0)


func _edited() -> void:
	if not loaded or busy or phase in [1, 2]:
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
		display_hint(response.data, true)
	else:
		%HintText.text = response.message
	busy = false
	_controls()


func display_hint(layer: Dictionary, requested := false) -> void:
	cursor = layer.cursor
	hints_left = int(layer.remaining)
	var cost_note := "included"
	if requested:
		data.xp = maxf(0.0, float(data.xp) - float(layer.xp_cost))
		data.hint_requests += 1
		dirty = true
		cost_note = "%s XP left" % Save.xp_text(data.xp)
	%HintText.text = "Hint %d (%s): %s" % [layer.layer, cost_note, layer.hint]
	if int(layer.layer) > int(data.hints_used.get(level_id, 0)):
		data.hints_used[level_id] = int(layer.layer)
		dirty = true
	flush()


func _investigate(check: bool) -> Dictionary:
	if (check and not %Questions.complete()) or (not check and not phase_receipt.is_empty()):
		return {}
	busy = true
	_controls()
	var body := {"tier": data.tier}
	if check:
		body.merge({"phase": phase, "receipt": phase_receipt, "answers": %Questions.answers})
	var response: Dictionary = await $Api.boss(level_id, "answers" if check else "evidence", body)
	if not response.ok:
		%Output.text = response.message
	elif check and not response.data.get("passed", false):
		%Output.text = response.data.message
	else:
		_display_phase(response.data)
	busy = false
	_controls()
	return response.get("data", {})


func grade(apply: bool) -> Dictionary:
	if busy or not loaded:
		return {}
	if phase in [1, 2]:
		return await _investigate(apply)
	busy = true
	_controls()
	flush()
	%Output.text = "The checker is reading your spell. Plan only; nothing is deployed..."
	var response: Dictionary
	if phase == 3:
		var body := {
			"tier": data.tier, "receipt": phase_receipt, "files": {"main.tf": %Editor.text}
		}
		response = await $Api.boss(level_id, "fix", body)
	else:
		response = await $Api.submit(level_id, data.tier, %Editor.text)
	busy = false
	_controls()
	if not response.ok:
		%Output.text = response.message
		return {}
	var view := Feedback.present(response.data, apply, level_id)
	%Output.text = view.text
	if view.complete:
		hide()
		rebuilt.emit(level_id, view.text)
	return response.data
