extends RefCounted

const ADVICE := {
	"safety": "The spell contains something this quest cannot use.",
	"fmt": "The checker could not read the spell's formatting.",
	"init": "The checker could not prepare its local tools.",
	"validate": "Terraform does not recognize part of your spell. Check the name and type below.",
	"plan": "Terraform could not work out what to build.",
	"show": "The checker could not read the finished plan.",
	"checks": "The spell makes a plan, but it does not yet build what the keeper needs.",
	"sandbox": "The checker stopped the spell. This is not a wrong answer.",
}

const REBUILT := {
	"L01": "Keeper: The storehouse is rebuilt! The harvest has a home.",
	"L02": "Road keeper: The signpost is rebuilt! The wayfinders can read their destination.",
	"B01": "Well keeper: The phantom is gone! Clear water fills the village well.",
	"L03": "Roadwright: The junction is wired! Follow the road east to the Gatehouse.",
	"L04": "Gatekeeper: One entrance, one manifest. The gate is secure.",
	"B02": "West warden: Both gates stand. The crew's credential is gone.",
	"L05": "Quartermaster: Every guild has its kit and a matching policy.",
	"L06": "Patternmaker: Two orders, one working blueprint.",
	"B03": "Inspector: Both orders work again. The callers stayed signed.",
}


static func present(grade: Dictionary, apply: bool, level := "L01") -> Dictionary:
	var invalid := {"text": "The checker returned an incomplete grade.", "complete": false}
	if not grade.get("passed") is bool or not grade.get("stages") is Array:
		return invalid
	var lines := PackedStringArray()
	var planned := false
	var last_name := ""
	for stage in grade.stages:
		if not stage is Dictionary or not stage.get("name") is String:
			return invalid
		last_name = stage.name
		var status: String = str(stage.get("status", ""))
		if status in ["fail", "error"]:
			var raw: String = stage.get("output", stage.get("message", "No diagnostic returned."))
			lines.append(
				(
					"Keeper: %s\nFailed stage: %s\n%s"
					% [ADVICE.get(last_name, "The spell stopped here."), last_name, raw]
				)
			)
			return {"text": "\n".join(lines), "complete": false}
		if status not in ["pass", "warn"]:
			return invalid
		if not apply:
			lines.append(
				(
					"%s: %s%s"
					% [
						last_name,
						status,
						" - " + str(stage.get("message", "")) if status == "warn" else ""
					]
				)
			)
		if last_name == "plan" and status == "pass":
			planned = true
			if not apply:
				lines.append(_changes(stage.get("output", "")))
				return {
					"text": "Spell preview (nothing applied)\n" + "\n".join(lines),
					"complete": false
				}
	if (
		apply
		and planned
		and grade.passed
		and last_name == "checks"
		and grade.stages[-1].status == "pass"
		and level in REBUILT
	):
		return {"text": REBUILT[level], "complete": true}
	return invalid


static func _changes(output: String) -> String:
	var changes := PackedStringArray()
	for line in output.split("\n"):
		var text := line.strip_edges()
		if text.begins_with("# ") or text.begins_with("Plan:") or text.begins_with("No changes."):
			changes.append(text.trim_prefix("# "))
	return "\n".join(changes) if not changes.is_empty() else output.strip_edges()
