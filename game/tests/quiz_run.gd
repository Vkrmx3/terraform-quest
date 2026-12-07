extends RefCounted


static func answer(journal, key: Dictionary, correct: bool) -> bool:
	if journal.page != "question":
		return false
	var question: Dictionary = journal.question.question
	var index: int = question.choices.find(key.get(question.id))
	if index < 0:
		return false
	if not correct:
		index = (index + 1) % question.choices.size()
	var choice: Button = journal.get_node("%Choices").get_child(index)
	choice.button_pressed = true
	choice.pressed.emit()
	await journal.primary()
	return journal.page == "answered" and choice.text in journal.get_node("%Note").text


static func finish(journal, key: Dictionary, tier: String) -> bool:
	await journal.primary()
	for i in 6:
		var correct := tier == "expert" or (tier == "standard" and i % 2 == 0)
		if not await answer(journal, key, correct):
			return false
		await journal.primary()
	return journal.page == "result" and journal.profile.placement.recommended_tier == tier
