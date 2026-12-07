extends PanelContainer

signal preferences(tier: String, placement: Dictionary)
signal summary_requested

const Save := preload("res://save_store.gd")
var profile: Dictionary
var finished := false
var page := ""
var busy := false
var question: Dictionary
var following: Dictionary
var selected := -1


func _ready() -> void:
	for tier in Save.TIERS:
		%Tier.add_item(tier.capitalize())
	%Primary.pressed.connect(primary)
	%Return.pressed.connect(leave)
	%Summary.pressed.connect(func(): summary_requested.emit())


func _buttons() -> void:
	%Choices.visible = page in ["question", "answered"]
	%TierRow.visible = page in ["menu", "result"]
	%Return.visible = page in ["menu", "result", "question", "answered"]
	%Return.text = "Back to settings" if page in ["question", "answered"] else "Enter village"
	%Summary.visible = page == "menu" and finished
	%Primary.visible = page != "result"
	%Primary.disabled = busy or (page == "question" and selected < 0)
	%Return.disabled = busy
	%Tier.disabled = busy
	%Summary.disabled = busy
	for choice in %Choices.get_children():
		choice.disabled = busy or page != "question"


func menu(data: Dictionary, chapter_done: bool) -> void:
	profile = data
	finished = chapter_done
	page = "menu"
	question = {}
	following = {}
	selected = -1
	%Kicker.text = "HARVEST VILLAGE  /  FIELD JOURNAL"
	var first: bool = profile.placement.is_empty()
	%Heading.text = "Welcome to Terraform Quest" if first else "Village settings"
	%Intro.text = (
		"Answer six questions to find your tier, or choose one below. "
		+ "Your answers never change your XP."
	)
	%Tier.select(Save.TIERS.find(profile.tier))
	%Note.text = "Only Chapter 1 is playable. You can retake placement at any time."
	if not first and profile.placement.source == "quiz":
		%Note.text = (
			"Last recommendation: %s, Chapter %d. You are playing Chapter 1."
			% [
				str(profile.placement.recommended_tier).capitalize(),
				int(profile.placement.intended_chapter)
			]
		)
	%Primary.text = "Take placement quiz" if first else "Retake placement quiz"
	_buttons()
	show()


func leave() -> void:
	if busy:
		return
	if page in ["question", "answered"]:
		menu(profile, finished)
		return
	if page in ["menu", "result"]:
		var tier: String = Save.TIERS[%Tier.selected]
		var placement: Dictionary = profile.placement
		if placement.is_empty():
			placement = Save.manual_placement(tier)
		preferences.emit(tier, placement)
	hide()


func primary() -> void:
	if busy:
		return
	match page:
		"menu":
			await _request("start", {})
		"question":
			if selected >= 0:
				await _request("answer", {"receipt": question.receipt, "choice": selected})
		"answered":
			_present(following)
		"ending":
			hide()


func _request(action: String, body: Dictionary) -> void:
	busy = true
	_buttons()
	var response: Dictionary = await $Api.placement(action, body)
	busy = false
	if not response.ok:
		menu(profile, finished)
		%Note.text = response.message
	elif action == "start":
		_present(response.data)
	else:
		following = response.data
		page = "answered"
		%Note.text = (
			"Answer %d recorded. You chose: %s"
			% [int(question.number), question.question.choices[selected]]
		)
		%Primary.text = "See recommendation" if following.has("result") else "Next question"
		_buttons()


func _present(view: Dictionary) -> void:
	if view.has("result"):
		var result: Dictionary = view.result.duplicate()
		result.intended_chapter = int(result.intended_chapter)
		result.starting_chapter = int(result.starting_chapter)
		result.source = "quiz"
		page = "result"
		%Kicker.text = "PLACEMENT  /  SIX ANSWERS RECORDED"
		%Heading.text = "%s recommended" % str(result.recommended_tier).capitalize()
		%Intro.text = (
			(
				"Chapter %d is not built yet. Start in Chapter 1 on %s. Your intended chapter is saved."
				% [int(result.intended_chapter), str(result.recommended_tier).capitalize()]
			)
			if int(result.intended_chapter) > 1
			else "Start in Chapter 1 on the recommended tier."
		)
		%Note.text = "You can override the tier here or retake the quiz in Settings."
		%Tier.select(Save.TIERS.find(result.recommended_tier))
		preferences.emit(result.recommended_tier, result)
	else:
		page = "question"
		question = view
		selected = -1
		%Kicker.text = "PLACEMENT  /  QUESTION %d OF %d" % [int(view.number), int(view.total)]
		%Heading.text = view.question.prompt
		%Intro.text = "Choose one answer."
		for old in %Choices.get_children():
			%Choices.remove_child(old)
			old.queue_free()
		var group := ButtonGroup.new()
		for index in view.question.choices.size():
			var choice := Button.new()
			choice.text = view.question.choices[index]
			choice.toggle_mode = true
			choice.button_group = group
			choice.alignment = HORIZONTAL_ALIGNMENT_LEFT
			choice.pressed.connect(_pick.bind(index))
			%Choices.add_child(choice)
		%Note.text = "The next question adapts to your answer."
		%Primary.text = "Submit answer"
	_buttons()


func _pick(index: int) -> void:
	if page == "question" and not busy:
		selected = index
		_buttons()


func ending(data: Dictionary) -> void:
	page = "ending"
	%Kicker.text = "HARVEST VILLAGE  /  CHAPTER 1 COMPLETE"
	%Heading.text = "The village holds water again"
	%Intro.text = (
		"You planned an S3 storehouse, wired a signpost with variables, locals, tags and an output, "
		+ "then diagnosed and repaired the Phantom Bucket without deploying anything."
	)
	%Note.text = (
		"XP: %s   |   Hints requested: %d\n\nChapter 2 is coming. You can revisit all three keepers."
		% [Save.xp_text(data.xp), int(data.hint_requests)]
	)
	%Primary.text = "Return to village"
	_buttons()
	show()
