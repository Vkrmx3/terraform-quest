extends PanelContainer

signal preferences(tier: String, placement: Dictionary, start_here: bool)
signal summary_requested

const Save := preload("res://save_store.gd")
var profile: Dictionary
var finished := false
var chapter := 1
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


func menu(data: Dictionary, chapter_done: bool, district := 1) -> void:
	profile = data
	finished = chapter_done
	chapter = district
	page = "menu"
	question = {}
	following = {}
	selected = -1
	%Kicker.text = "CHAPTER %d  /  FIELD JOURNAL" % chapter
	var first: bool = profile.placement.is_empty()
	%Heading.text = "Welcome to Terraform Quest" if first else "Village settings"
	%Intro.text = "Find your tier in six questions, or pick one below. The quiz never changes XP."
	%Tier.select(Save.TIERS.find(profile.tier))
	%Note.text = "Defeat the Phantom Bucket or qualify in placement to unlock Chapter 2: Wiring."
	if 2 in profile.unlocked_chapters:
		%Note.text = "Defeat the Circular Gate or earn Expert placement to unlock Chapter 3: Scale."
	if 3 in profile.unlocked_chapters:
		%Note.text = "Defeat the Broken Module to unlock Chapter 4: State."
	if 4 in profile.unlocked_chapters:
		%Note.text = "Defeat the Drifted Vault to unlock Chapter 5: Production."
	if 5 in profile.unlocked_chapters:
		%Note.text = "All five districts are open. Use Travel in the village to switch chapters."
	if not first and profile.placement.source == "quiz":
		%Note.text += (
			"\nLast recommendation: %s, Chapter %d."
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
		menu(profile, finished, chapter)
		return
	if page in ["menu", "result"]:
		var tier: String = Save.TIERS[%Tier.selected]
		var placement: Dictionary = profile.placement
		if placement.is_empty():
			placement = Save.manual_placement(tier)
		preferences.emit(tier, placement, false)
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
		menu(profile, finished, chapter)
		%Note.text = response.message
	elif action == "start":
		_present(response.data)
	else:
		following = response.data
		page = "answered"
		%Intro.text = "Answer %d recorded." % int(question.number)
		%Note.text = "You chose: %s" % question.question.choices[selected]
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
		%Intro.text = "Chapter 1: Foundations is the recommended starting point."
		if result.intended_chapter >= 2:
			%Intro.text = "Chapter 2 is unlocked. Use Travel: Wiring in Foundations to skip ahead."
			if result.intended_chapter > 2:
				result.starting_chapter = 3
				%Intro.text = "You start in Chapter 3: Scale. Use Travel to visit either earlier district."
		%Note.text = "You can override the tier here or retake the quiz in Settings."
		%Tier.select(Save.TIERS.find(result.recommended_tier))
		preferences.emit(result.recommended_tier, result, result.starting_chapter == 3)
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
			choice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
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


func ending(data: Dictionary, district: int) -> void:
	page = "ending"
	%Kicker.text = "FIELD JOURNAL  /  CHAPTER %d COMPLETE" % district
	%Heading.text = "The village holds water again"
	%Intro.text = (
		"You planned an S3 storehouse, wired a signpost with variables, locals, tags and an output, "
		+ "then diagnosed and repaired the Phantom Bucket without deploying anything."
	)
	var next := "Chapter 2 is open. Return to the village and choose Travel: Wiring."
	if district == 2:
		%Heading.text = "The gates open in both directions"
		%Intro.text = (
			"You linked a subnet and route table by reference, limited access to one manifest, "
			+ "and replaced a dependency cycle with two independent rules. Nothing was deployed."
		)
		next = "Chapter 3 is open. Choose Travel: Scale to meet the quartermaster."
	elif district == 3:
		%Heading.text = "Every guild has its kit"
		%Intro.text = (
			"You scaled buckets from a guild roster, reused one blueprint twice, "
			+ "and repaired a module without changing its callers. Nothing was deployed."
		)
		next = "Chapter 4 is open. Choose Travel: State to visit the Archives."
	elif district == 4:
		%Heading.text = "The ledger keeps its history"
		%Intro.text = (
			"You read state, validated import instructions, configured a lock, "
			+ "and preserved the original vault. No live object was imported or changed."
		)
		next = "Chapter 5 is open. Choose Travel: Production to visit the Broken Bridge."
	elif district == 5:
		%Heading.text = "The village keeps its history"
		%Intro.text = (
			"The bridge still carries its old span. Both guilds now share one blueprint, "
			+ "and all four Monolith buckets kept their identities. Nothing was deployed."
		)
		next = (
			"Quests recorded: %d / 15   |   Tier: %s\nRevisit any keeper. Rewards are earned once."
			% [data.completed.size(), str(data.tier).capitalize()]
		)
	%Note.text = (
		"XP: %s   |   Hints requested: %d\n\n%s"
		% [Save.xp_text(data.xp), int(data.hint_requests), next]
	)
	%Primary.text = "Return to village"
	_buttons()
	show()
