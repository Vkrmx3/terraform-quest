extends RefCounted


static func fill_editor(scroll, source: Variant) -> void:
	var editor: CodeEdit = scroll.get_node("%Editor")
	if source is Dictionary:
		if source.has("lock-answer.txt"):
			scroll.get_node("%LockPick").select(int(source["lock-answer.txt"].strip_edges()) + 1)
		var selector: OptionButton = scroll.get_node("%FileSelect")
		for i in selector.item_count:
			selector.select(i)
			selector.item_selected.emit(i)
			if editor.editable:
				editor.text = source[selector.get_item_metadata(i)]
				editor.text_changed.emit()
	else:
		editor.text = source
		editor.text_changed.emit()


static func answer(scroll, choices: Array) -> bool:
	var ui = scroll.get_node("%Questions")
	if not ui.is_visible_in_tree() or choices.size() != ui.questions.size():
		return false
	while ui.page > 0:
		ui.get_node("Pager/Back").pressed.emit()
	var pick: OptionButton = ui.get_node("Pick")
	for i in choices.size():
		var index := int(choices[i]) + 1
		if index < 1 or index >= pick.item_count:
			return false
		pick.select(index)
		pick.item_selected.emit(index)
		if i + 1 < choices.size():
			ui.get_node("Pager/Next").pressed.emit()
	var phase: int = scroll.phase
	var reply: Dictionary = await scroll.grade(true)
	return reply.get("passed", false) and scroll.phase == phase + 1
