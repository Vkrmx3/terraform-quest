extends VBoxContainer

signal choice_changed

var questions: Array = []
var answers: Array = []
var page := 0
var locked := false


func _ready() -> void:
	$Pick.item_selected.connect(_choose)
	$Pager/Back.pressed.connect(_turn.bind(-1))
	$Pager/Next.pressed.connect(_turn.bind(1))


func configure(items: Array) -> void:
	questions = items
	answers = []
	answers.resize(items.size())
	answers.fill(-1)
	page = 0
	_show_page()


func complete() -> bool:
	return not answers.is_empty() and not answers.has(-1)


func set_locked(value: bool) -> void:
	locked = value
	$Pick.disabled = locked or questions.is_empty()
	$Pager/Back.disabled = locked or page == 0
	$Pager/Next.disabled = locked or page >= questions.size() - 1


func _turn(offset: int) -> void:
	page = clampi(page + offset, 0, questions.size() - 1)
	_show_page()


func _choose(index: int) -> void:
	if not locked and index > 0:
		answers[page] = index - 1
		choice_changed.emit()


func _show_page() -> void:
	$Pick.clear()
	$Pick.visible = not questions.is_empty()
	$Pager.visible = not questions.is_empty()
	if questions.is_empty():
		$Prompt.text = "Press Plan to collect the keeper's Terraform evidence."
	else:
		$Prompt.text = questions[page].prompt
		$Pager/Count.text = "%d of %d" % [page + 1, questions.size()]
		$Pick.add_item("Choose an answer...")
		$Pick.set_item_disabled(0, true)
		for choice in questions[page].choices:
			$Pick.add_item(choice)
		$Pick.select(int(answers[page]) + 1)
	set_locked(locked)
