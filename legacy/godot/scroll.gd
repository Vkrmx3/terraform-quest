extends PanelContainer

signal rebuilt(level: String, message: String)
signal save_warning(message: String)

const Save := preload("res://save_store.gd")
const Feedback := preload("res://grade_view.gd")
const TRIAL_XP := 5
const GRADING_FPS := 12
var level_id := "L01"
var veteran := false
var trial_ids: Array = []
var store: Save
var data: Dictionary
var busy := false
var loaded := false
var dirty := false
var starter := ""
var originals := {}
var sources := {}
var readonly_files := {}
var file_key := "main.tf"
var cursor := ""
var hints_left := 0
var record_completion := true
var phase := 0
var phase_receipt := ""
var case_log := ""
var case_intro := ""
var case_title := ""
var viewing_state := false
var previous_result := ""


func _ready() -> void:
	for name_of_tier in Save.TIERS:
		%Tier.add_item(name_of_tier.capitalize())
	%Tier.item_selected.connect(_switch_tier)
	%FileSelect.item_selected.connect(_select_file)
	%Close.pressed.connect(close)
	%Trial.pressed.connect(_toggle_trial)
	%StateView.pressed.connect(read_state)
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
	for keyword in [
		"resource",
		"variable",
		"locals",
		"output",
		"data",
		"module",
		"count",
		"for_each",
		"terraform",
		"backend",
		"import",
		"lifecycle",
		"depends_on",
		"moved"
	]:
		colors.add_keyword_color(keyword, Color("#70d8af"))
	colors.add_color_region('"', '"', Color("#f1cf82"))
	colors.add_color_region("#", "", Color("#96aba7"), true)
	%Editor.syntax_highlighter = colors


func open(quest := "L01") -> void:
	if busy:
		return
	flush()
	level_id = quest
	veteran = false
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
	var multi := sources.size() + readonly_files.size() > 1 and not quiz
	%FileSelect.visible = multi
	%FileSelect.disabled = busy
	%File.visible = not multi
	%Plan.visible = not quiz or sealed
	%Plan.text = "Plan: collect evidence" if sealed else "Plan"
	if level_id == "L08":
		%Plan.text = "Check config"
	%ResultTitle.text = "Fixture state (read only)" if viewing_state else "Check result"
	%StateView.text = "Back to result" if viewing_state else "Read state"
	%StateView.disabled = busy or not loaded
	%LockPick.disabled = busy or not loaded
	%Plan.disabled = busy or not loaded
	%Apply.visible = not sealed
	%Apply.disabled = busy or not loaded or (quiz and not %Questions.complete())
	%Apply.text = ["Apply to village", "Check matches", "Check causes", _repair_label()][phase]
	if veteran:
		%Apply.text = "Apply trial"
	%Trial.visible = level_id in data.completed and level_id in trial_ids
	%Trial.disabled = busy or (not loaded and not veteran)
	%Trial.text = "Base quest" if veteran else "Veteran trial"
	%Reset.visible = not quiz
	%Reset.disabled = busy or not loaded or file_key in readonly_files
	%HintSection.visible = data.tier != "expert" and not viewing_state
	%Hint.disabled = busy or not loaded or hints_left == 0
	%Editor.editable = loaded and not busy and file_key not in readonly_files
	%Tier.disabled = busy
	%Close.disabled = busy


func _toggle_trial() -> void:
	if busy or level_id not in data.completed or level_id not in trial_ids:
		return
	flush()
	veteran = not veteran
	await _load_level()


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
	viewing_state = false
	previous_result = ""
	sources.clear()
	readonly_files.clear()
	file_key = "main.tf"
	%Questions.configure([])
	%StateView.hide()
	%LockRow.hide()
	%LockPick.clear()
	%File.text = "main.tf"
	%BriefTitle.text = "Quest brief"
	if veteran:
		%BriefTitle.text = (
			"Veteran trial  /  already earned"
			if level_id in data.trials
			else "Veteran trial  /  optional, 5 XP once"
		)
	%Title.text = "Village Scroll  /  " + level_id
	%Brief.text = "Consulting the keeper..."
	%HintText.text = ""
	%Editor.text = ""
	%Output.text = ""
	_controls()
	var response: Dictionary = await $Api.fetch_level(level_id, data.tier, veteran)
	if response.ok:
		display_level(response.data)
		if veteran:
			await _restore_trial_hints()
		elif level_id in data.completed and trial_ids.is_empty():
			var catalog: Dictionary = await $Api.trials()
			if catalog.ok:
				trial_ids = catalog.data.get("levels", [])
	else:
		%Brief.text = "The scroll could not open this quest."
		%Output.text = response.message
	busy = false
	_controls()


func display_level(content: Dictionary) -> void:
	if (
		content.get("id") != level_id
		or content.get("tier") != data.tier
		or (content.get("kind") == "trial") != veteran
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
	hints_left = int(content.get("hint_count", 0))
	cursor = ""
	%HintText.text = "Ask the keeper for a nudge. Hints are available even at 0 XP."
	%Output.text = "Edit main.tf, then Plan to preview your spell. Nothing is deployed."
	if content.has("extra_files"):
		%Output.text = "Use the file selector to edit both files, then Plan. Nothing is deployed."
	%StateView.visible = content.get("state_viewer", false)
	if %StateView.visible:
		%Output.text = "Read state to inspect the fixture. No live import is performed."
	if content.has("lock_question"):
		%LockRow.show()
		%LockPrompt.text = content.lock_question.prompt
		%LockPick.add_item("Choose an answer...")
		%LockPick.set_item_disabled(0, true)
		for choice in content.lock_question.choices:
			%LockPick.add_item(choice)
		%LockPick.select(0)
		%Output.text = "Edit the backend and choose a lock answer. Remote state stays closed."
	if content.has("hint") and data.tier == "guided":
		display_hint(content.hint)
	if content.get("kind") == "boss":
		case_title = content.title
		case_intro = "\n".join(lines)
		_display_phase(content)
	else:
		_open_files(content)
	loaded = true


func _open_files(content: Dictionary) -> void:
	file_key = content.get("edit_file", "main.tf")
	originals = {file_key: content.starter_code}
	originals.merge(content.get("extra_files", {}))
	readonly_files = content.get("readonly_files", {}).duplicate()
	sources = originals.duplicate()
	var drafts: Dictionary = data.trial_drafts if veteran else data.drafts
	var draft: Variant = drafts.get(level_id, {}).get(data.tier)
	if draft is String:
		sources[file_key] = draft
	elif draft is Dictionary:
		for key in sources:
			if key in draft:
				sources[key] = draft[key]
	%FileSelect.clear()
	for key in sources.keys() + readonly_files.keys():
		%FileSelect.add_item(key + ("  (read only)" if key in readonly_files else ""))
		%FileSelect.set_item_metadata(%FileSelect.item_count - 1, key)
	%FileSelect.select(0)
	_select_file(0)


func _select_file(index: int) -> void:
	file_key = %FileSelect.get_item_metadata(index)
	starter = originals.get(file_key, "")
	%Editor.text = readonly_files.get(file_key, sources.get(file_key, ""))
	_controls()


func _repair_label() -> String:
	return {
		"B02": "Repair the gate",
		"B03": "Repair the module",
		"B04": "Preserve the vault",
		"B05": "Refactor the Monolith"
	}.get(level_id, "Repair the well")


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
		%File.text = view.get("edit_file", "main.tf")
		_open_files(view)
		%Brief.text = view.goal
		%Brief.custom_minimum_size.y = 64
		%Output.text = "Both investigations passed. Plan previews; Repair records a passing fix."
	%Brief.scroll_to_line(0)


func _edited() -> void:
	if not loaded or busy or phase in [1, 2] or file_key in readonly_files:
		return
	var drafts: Dictionary = data.trial_drafts if veteran else data.drafts
	if not drafts.has(level_id):
		drafts[level_id] = {}
	sources[file_key] = %Editor.text
	drafts[level_id][data.tier] = (
		sources.duplicate() if sources.size() + readonly_files.size() > 1 else %Editor.text
	)
	dirty = true
	$Debounce.start()


func _reset() -> void:
	if file_key in readonly_files:
		return
	%Editor.text = starter
	_edited()
	flush()


func read_state() -> void:
	if not loaded or busy or not %StateView.visible:
		return
	if viewing_state:
		viewing_state = false
		%Output.text = previous_result
		_controls()
		return
	previous_result = %Output.text
	busy = true
	_controls()
	%Output.text = "Reading a private copy of the archive ledger..."
	var response: Dictionary = await $Api.fixture_state()
	if response.ok:
		viewing_state = true
		var view: Dictionary = response.data
		%Output.text = (
			"terraform state list\n%s\n\nterraform state show %s\n%s"
			% [view["list"], view.address, view["show"]]
		)
	else:
		%Output.text = response.message
	%Output.scroll_to_line(0)
	busy = false
	_controls()


func hint() -> void:
	if busy or not loaded or data.tier == "expert" or hints_left == 0:
		return
	busy = true
	_controls()
	var response: Dictionary = await $Api.next_hint(level_id, data.tier, cursor, veteran)
	if response.ok:
		display_hint(response.data, true)
	else:
		%HintText.text = response.message
	busy = false
	_controls()


func _restore_trial_hints() -> void:
	if not loaded or data.tier == "expert":
		return
	var paid := int(data.trial_hints.get(level_id, {}).get(data.tier, 0))
	for index in range(3 - hints_left, paid):
		var response: Dictionary = await $Api.next_hint(level_id, data.tier, cursor, true)
		if not response.ok:
			%HintText.text = response.message
			return
		display_hint(response.data)


func display_hint(layer: Dictionary, requested := false) -> void:
	cursor = layer.cursor
	hints_left = int(layer.remaining)
	var cost_note := "included"
	var prior := int(data.trial_hints.get(level_id, {}).get(data.tier, 0)) if veteran else 0
	if requested and (not veteran or int(layer.layer) > prior):
		data.xp = maxf(0.0, float(data.xp) - float(layer.xp_cost))
		data.hint_requests += 1
		dirty = true
		cost_note = "%s XP left" % Save.xp_text(data.xp)
	%HintText.text = "Hint %d (%s): %s" % [layer.layer, cost_note, layer.hint]
	if veteran:
		if int(layer.layer) > prior:
			if level_id not in data.trial_hints:
				data.trial_hints[level_id] = {}
			data.trial_hints[level_id][data.tier] = int(layer.layer)
			dirty = true
	elif int(layer.layer) > int(data.hints_used.get(level_id, 0)):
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
	viewing_state = false
	busy = true
	_controls()
	flush()
	%Output.text = "The checker is reading your spell. Plan only; nothing is deployed..."
	if level_id == "L08":
		%Output.text = "Checking the backend settings and lock answer. Remote state stays closed..."
	var response: Dictionary
	if file_key not in readonly_files:
		sources[file_key] = %Editor.text
	# All editing controls are locked until the checker replies; leave CPU for its job.
	var previous_fps := Engine.max_fps
	Engine.max_fps = mini(previous_fps, GRADING_FPS) if previous_fps > 0 else GRADING_FPS
	if phase == 3:
		var body := {"tier": data.tier, "receipt": phase_receipt, "files": sources}
		response = await $Api.boss(level_id, "fix", body)
	else:
		var files := sources.duplicate()
		if %LockRow.visible and %LockPick.selected > 0:
			files["lock-answer.txt"] = str(%LockPick.selected - 1)
		response = await $Api.submit(level_id, data.tier, files, veteran)
	Engine.max_fps = previous_fps
	busy = false
	_controls()
	if not response.ok:
		%Output.text = response.message
		return {}
	var view := Feedback.present(response.data, apply, level_id)
	%Output.text = view.text
	if view.complete and veteran:
		%Output.text = "Veteran trial passed. Already earned; no additional XP."
		if record_completion and level_id in data.completed and level_id not in data.trials:
			data.trials.append(level_id)
			data.xp += TRIAL_XP
			%BriefTitle.text = "Veteran trial  /  already earned"
			%Output.text = "Veteran trial passed! +%d XP. Base quest progress is unchanged." % TRIAL_XP
			dirty = true
			flush()
	elif view.complete:
		hide()
		rebuilt.emit(level_id, view.text)
	return response.data
