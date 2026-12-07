extends Node2D

const Save := preload("res://save_store.gd")
const KEEPER := Vector2(490, 346)
const ROAD_KEEPER := Vector2(754, 365)
const WELL_KEEPER := Vector2(229, 365)
const WELL := Rect2(182, 269, 77, 45)
const SIGN := Rect2(769, 278, 82, 45)
const GRASS := Rect2(0, 80, 960, 463)
const PERSON := Rect2(-15, -31, 30, 50)
const TREES := [65, 110, 150, 195, 735, 785, 840]
const WALL := Rect2(426, 190, 132, 72)
const ROOF := [Vector2(411, 194), Vector2(492, 143), Vector2(573, 194)]
const RUIN := [Vector2(417, 196), Vector2(466, 162), Vector2(493, 200)]
const QUESTS := {
	1: ["L01", "L02", "B01"],
	2: ["L03", "L04", "B02"],
	3: ["L05", "L06", "B03"],
	4: ["L07", "L08", "B04"],
	5: ["L09", "L10", "B05"]
}
const DISTRICTS := ["Foundations", "Wiring", "Scale", "State", "Production"]
const PLACES := {
	1: ["Storehouse", "Signpost Square", "Phantom Bucket"],
	2: ["Road Network", "Gatehouse", "Circular Gate"],
	3: ["Barracks", "Workshop", "Broken Module"],
	4: ["Archives", "Vault", "Drifted Vault"],
	5: ["Broken Bridge", "Guild Hall", "Legacy Monolith"]
}
const KEEPER_NAMES := {
	"L01": "Storehouse keeper",
	"L02": "Signpost Square keeper",
	"B01": "Phantom Well keeper",
	"L03": "Roadwright",
	"L04": "Gatekeeper",
	"B02": "West warden",
	"L05": "Quartermaster",
	"L06": "Patternmaker",
	"B03": "Inspector",
	"L07": "Archivist",
	"L08": "Vault keeper",
	"B04": "Custodian",
	"L09": "Bridgewright",
	"L10": "Guild steward",
	"B05": "Ledger keeper"
}
var save := Save.new()
var chapter := 1
var landmarks: Array = []
var restored := false
var sign_rebuilt := false
var boss_defeated := false
var notice := ""
var talking := false
var roof := ConvexPolygonShape2D.new()
@onready var player: CharacterBody2D = $Player
@onready var scroll := $HUD/Scroll
@onready var journal := $HUD/Journal


func _ready() -> void:
	scroll.store = save
	scroll.data = save.load_data()
	landmarks = scroll.data.completed.duplicate()
	_add_rect(player, PERSON)
	_load_district()
	scroll.visibility_changed.connect(_scroll_visibility_changed)
	journal.visibility_changed.connect(_scroll_visibility_changed)
	journal.preferences.connect(_preferences)
	journal.summary_requested.connect(func(): journal.ending(scroll.data, chapter))
	$HUD/Settings.pressed.connect(func(): journal.menu(scroll.data, boss_defeated, chapter))
	$HUD/Travel.pressed.connect(_travel)
	scroll.rebuilt.connect(_rebuilt)
	scroll.save_warning.connect(func(message): notice = message)
	get_tree().auto_accept_quit = false
	if scroll.data.placement.is_empty():
		journal.menu(scroll.data, boss_defeated, chapter)


func _preferences(tier: String, placement: Dictionary, start_here: bool) -> void:
	if scroll.data.tier != tier or scroll.data.placement != placement or start_here:
		scroll.data.tier = tier
		scroll.data.placement = placement
		Save.unlock_earned_chapters(scroll.data)
		if start_here:
			scroll.data.active_chapter = 3
			player.position = Vector2(350, 370)
			talking = false
			notice = ""
			_load_district()
		scroll.dirty = true
		scroll.flush()


func _load_district() -> void:
	chapter = scroll.data.active_chapter
	var quests: Array = QUESTS[chapter]
	restored = quests[0] in landmarks
	sign_rebuilt = restored and quests[1] in landmarks
	boss_defeated = sign_rebuilt and quests[2] in landmarks
	for shape in $Solids.get_children():
		$Solids.remove_child(shape)
		shape.queue_free()
	_build_solids()
	_update_progress()
	queue_redraw()


func _travel() -> void:
	if scroll.visible or journal.visible or 2 not in scroll.data.unlocked_chapters:
		return
	scroll.data.active_chapter = chapter % scroll.data.unlocked_chapters.size() + 1
	scroll.dirty = true
	scroll.flush()
	talking = false
	notice = "" if not scroll.dirty else "Could not save your travel."
	player.position = Vector2(350, 370)
	player.velocity = Vector2.ZERO
	_load_district()


func _scroll_visibility_changed() -> void:
	var modal: bool = scroll.visible or journal.visible
	$HUD/Dimmer.visible = modal
	for control in [$HUD/Title, $HUD/Progress, $HUD/Prompt, $HUD/Settings, $HUD/Travel]:
		control.visible = not modal
	if not modal:
		_update_progress()


func _add_shape(body: PhysicsBody2D, shape: Shape2D, at: Vector2) -> void:
	var collider := CollisionShape2D.new()
	collider.shape = shape
	collider.position = at
	body.add_child(collider)


func _add_rect(body: PhysicsBody2D, bounds: Rect2) -> void:
	var box := RectangleShape2D.new()
	box.size = bounds.size
	_add_shape(body, box, bounds.get_center())


func _build_solids() -> void:
	_add_rect($Solids, Rect2(KEEPER + PERSON.position, PERSON.size))
	_add_rect($Solids, WALL)
	if chapter == 1:
		roof.points = PackedVector2Array(ROOF if restored else RUIN)
		_add_shape($Solids, roof, Vector2.ZERO)
	var crown := CircleShape2D.new()
	crown.radius = 24
	for x in TREES:
		_add_shape($Solids, crown, Vector2(x + 4, 215))
		_add_rect($Solids, Rect2(x, 227, 8, 24))
	if restored:
		_open_square()
	if sign_rebuilt:
		_open_well()


func _open_square() -> void:
	_add_rect($Solids, Rect2(ROAD_KEEPER + PERSON.position, PERSON.size))
	_add_rect($Solids, SIGN)


func _open_well() -> void:
	_add_rect($Solids, Rect2(WELL_KEEPER + PERSON.position, PERSON.size))
	_add_rect($Solids, WELL)


func _update_progress() -> void:
	var places: Array = PLACES[chapter]
	$HUD/Title.text = "Terraform Quest  /  Chapter %d: %s" % [chapter, DISTRICTS[chapter - 1]]
	$HUD/Travel.text = (
		"Travel: " + DISTRICTS[chapter % maxi(2, scroll.data.unlocked_chapters.size())]
	)
	$HUD/Travel.disabled = 2 not in scroll.data.unlocked_chapters
	$HUD/Travel.tooltip_text = (
		"Defeat the Phantom Bucket or qualify in placement."
		if $HUD/Travel.disabled
		else "Cycle through unlocked districts. Your progress stays here."
	)
	if boss_defeated:
		$HUD/Progress.text = ("2/2 rebuilt  |  %s defeated" % places[2])
	elif sign_rebuilt:
		$HUD/Progress.text = ("2/2 rebuilt  |  Boss: %s (west)" % places[2])
	elif restored:
		$HUD/Progress.text = ("1/2 rebuilt  |  Next: %s (east)" % places[1])
	else:
		$HUD/Progress.text = ("0/2 rebuilt  |  Next: %s" % places[0])
	$HUD/Progress.text = "%s XP   |   %s" % [Save.xp_text(scroll.data.xp), $HUD/Progress.text]


func nearby_level() -> String:
	if player.position.distance_to(KEEPER) < 90:
		return QUESTS[chapter][0]
	if restored and player.position.distance_to(ROAD_KEEPER) < 90:
		return QUESTS[chapter][1]
	if sign_rebuilt and player.position.distance_to(WELL_KEEPER) < 90:
		return QUESTS[chapter][2]
	return ""


func _wiring_dialogue(level: String) -> String:
	if level == "L03":
		if restored:
			return "Roadwright: The junction is mapped. Follow the road east to the Gatehouse."
		return "Roadwright: A painted ID cannot join two roads. Can you wire the junction?"
	if level == "L04":
		if sign_rebuilt:
			return "Gatekeeper: Our manifest is safe. The wardens still need you out west."
		return "Gatekeeper: Just one entrance and one manifest. Nothing else should be open."
	if boss_defeated:
		return "West warden: Each gate stands on its own. Both wards are linked again."
	return "West warden: Neither gate will open first. Read the old crew's repair notes."


func _foundations_dialogue(level: String) -> String:
	if level == "B01":
		if boss_defeated:
			return "Well keeper: The bucket brings up water again. Your repair held."
		return "Well keeper: Our bucket is a phantom. The last crew left five pages of evidence."
	if level == "L02":
		if sign_rebuilt:
			return "Road keeper: Both signs point the way. Your Scroll still holds the plan."
		return "Road keeper: The road needs a destination and guild labels. Can you mend our sign?"
	if restored:
		return "Keeper: The harvest is safe. Follow the road east to Signpost Square."
	return (
		"Keeper: The harvest is here, but our storehouse lies in ruins. "
		+ "The key reads village-storehouse. Can you plan us a new one?"
	)


func _physics_process(_delta: float) -> void:
	if scroll.visible or journal.visible:
		return
	var move := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	move += Vector2(
		int(Input.is_physical_key_pressed(KEY_D)) - int(Input.is_physical_key_pressed(KEY_A)),
		int(Input.is_physical_key_pressed(KEY_S)) - int(Input.is_physical_key_pressed(KEY_W))
	)
	player.velocity = move.limit_length() * 205
	player.move_and_slide()
	player.position = player.position.clamp(
		GRASS.position - PERSON.position, GRASS.end - PERSON.end
	)
	var level := nearby_level()
	if level.is_empty():
		talking = false
	if talking:
		var line := _wiring_dialogue(level) if chapter == 2 else _foundations_dialogue(level)
		if chapter == 3:
			line = (
				{
					"L05":
					"Quartermaster: Each guild needs its own kit and a matching roster entry.",
					"L06": "Patternmaker: Two orders should fit one blueprint. Read both files.",
					"B03":
					"Inspector: The orders are signed. Repair the blueprint, not the callers."
				}
				. get(level, "")
			)
		elif chapter == 4:
			line = (
				{
					"L07":
					"Archivist: Read the old entry before you write its binding instructions.",
					"L08": "Vault keeper: Two scribes need one ledger and one lock.",
					"B04":
					"Custodian: This blueprint would replace our vault. Read the incident log."
				}
				. get(level, "")
			)
		elif chapter == 5:
			line = (
				{
					"L09": "Bridgewright: A new name would scrap our live span. Read the plan.",
					"L10": "Guild steward: Two halls need one blueprint. Keep their old bindings.",
					"B05": "Ledger keeper: Four names survived the rewrite. Their addresses did not."
				}
				. get(level, "")
			)
		$HUD/Prompt.text = line + "\nE: Open your Scroll."
		queue_redraw()
		return
	$HUD/Prompt.text = notice + ("\n" if notice else "") + _directions(level)
	queue_redraw()


func _directions(level: String) -> String:
	if level in KEEPER_NAMES:
		return "E: Talk to the %s." % KEEPER_NAMES[level]
	if chapter != 1:
		return _district_directions()
	if sign_rebuilt and not boss_defeated:
		return "Follow the road west to the well keeper."
	if restored:
		return "The road keeper is east of the storehouse, beside the signpost."
	return "Walk with arrow keys or WASD. Find the keeper by the storehouse."


func _district_directions() -> String:
	var places: Array = PLACES[chapter]
	if chapter >= 3:
		if sign_rebuilt:
			return "Follow the road west to the %s." % places[2]
		return (
			"Find the eastern %s." % places[1]
			if restored
			else "Find the keeper at the %s." % places[0]
		)
	if sign_rebuilt:
		return "Find the paired stone gates to the west."
	return (
		"Follow the road east to the Gatehouse."
		if restored
		else "Find the Roadwright by the junction map."
	)


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if journal.visible:
			if event.keycode == KEY_ESCAPE:
				journal.leave()
				get_viewport().set_input_as_handled()
			return
		if scroll.visible and event.keycode == KEY_ESCAPE:
			scroll.close()
			get_viewport().set_input_as_handled()
		elif not scroll.visible and event.keycode == KEY_E and not nearby_level().is_empty():
			get_viewport().set_input_as_handled()
			if talking:
				talking = false
				scroll.open(nearby_level())
			else:
				talking = true


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and is_node_ready():
		scroll.flush()
		get_tree().quit()


func _rebuilt(level: String, message: String) -> void:
	var quests: Array = QUESTS[chapter]
	var next: String = quests[2] if sign_rebuilt else (quests[1] if restored else quests[0])
	var first := level == next and level not in landmarks
	if first:
		var multiplier: float = {"guided": 1.0, "standard": 1.5, "expert": 2.0}[scroll.data.tier]
		scroll.data.xp += (25 if level == quests[2] else 10) * multiplier
		landmarks.append(level)
		if scroll.record_completion:
			scroll.data.completed.append(level)
			Save.unlock_earned_chapters(scroll.data)
		scroll.dirty = true
		scroll.flush()
		_load_district()
	notice = message if not scroll.dirty else message + " (Could not save progress.)"
	queue_redraw()
	if first and boss_defeated:
		journal.ending(scroll.data, chapter)


func _person(at: Vector2, coat: Color) -> void:
	draw_circle(at + Vector2(0, 4), 15, Color("#374a3e"))
	draw_rect(Rect2(at - Vector2(9, 17), Vector2(18, 22)), coat)
	draw_circle(at - Vector2(0, 22), 9, Color("#edc19b"))


func _draw_square() -> void:
	draw_string(ThemeDB.fallback_font, Vector2(720, 272), "Signpost Square")
	if sign_rebuilt:
		draw_rect(Rect2(803, 279, 10, 44), Color("#70533b"))
		draw_colored_polygon(
			PackedVector2Array(
				[
					Vector2(769, 278),
					Vector2(837, 278),
					Vector2(851, 287),
					Vector2(837, 296),
					Vector2(769, 296)
				]
			),
			Color("#e6bc76")
		)
		draw_line(Vector2(782, 287), Vector2(828, 287), Color("#644d39"), 3)
	else:
		draw_line(Vector2(806, 321), Vector2(814, 301), Color("#655644"), 9)
		draw_line(Vector2(775, 297), Vector2(840, 311), Color("#887662"), 12)
	_person(ROAD_KEEPER, Color("#a78ccb"))
	draw_string(ThemeDB.fallback_font, ROAD_KEEPER + Vector2(18, -12), "Road keeper")


func _draw_well() -> void:
	draw_string(ThemeDB.fallback_font, WELL.position + Vector2(-4, -10), "Phantom Well")
	draw_rect(WELL, Color("#817e82"))
	draw_rect(Rect2(189, 274, 63, 24), Color("#67c8c0") if boss_defeated else Color("#303042"))
	draw_line(Vector2(193, 296), Vector2(193, 266), Color("#655042"), 5)
	draw_line(Vector2(248, 296), Vector2(248, 266), Color("#655042"), 5)
	draw_line(Vector2(191, 267), Vector2(250, 267), Color("#bc9c75"), 5)
	draw_line(Vector2(220, 268), Vector2(220, 282), Color("#e0c596"), 2)
	draw_rect(Rect2(213, 280, 15, 11), Color("#e3bb71") if boss_defeated else Color("#b899d4"))
	_person(WELL_KEEPER, Color("#58bcbb"))
	draw_string(ThemeDB.fallback_font, WELL_KEEPER + Vector2(18, -12), "Well keeper")


func _draw() -> void:
	var ground := ["#638666", "#526e73", "#796b57", "#586779", "#556f69"]
	draw_rect(GRASS, Color(ground[chapter - 1]))
	draw_rect(Rect2(0, 330, 960, 65), Color("#c4ab80"))
	draw_rect(Rect2(465, 210, 54, 140), Color("#c4ab80"))
	for x in TREES:
		draw_rect(Rect2(x, 227, 8, 24), Color("#745642"))
		draw_circle(Vector2(x + 4, 215), 24, Color("#35654e"))
	if chapter != 1:
		if chapter == 2:
			_draw_wiring()
		elif chapter == 3:
			_draw_scale()
		elif chapter == 4:
			_draw_state()
		else:
			_draw_production()
		_person(player.position, Color("#78cbe7"))
		return
	draw_rect(WALL, Color("#bd9064") if restored else Color("#675f54"))
	if restored:
		draw_colored_polygon(PackedVector2Array(ROOF), Color("#bc6449"))
		draw_rect(Rect2(476, 215, 30, 47), Color("#664b3c"))
		draw_rect(Rect2(437, 209, 20, 19), Color("#f0ce84"))
	else:
		draw_line(Vector2(420, 192), Vector2(466, 167), Color("#57483c"), 9)
		draw_line(Vector2(463, 168), Vector2(489, 197), Color("#57483c"), 7)
		draw_line(Vector2(481, 191), Vector2(502, 253), Color("#3d4039"), 6)
	draw_string(
		ThemeDB.fallback_font,
		Vector2(409, 288),
		"Rebuilt storehouse" if restored else "Ruined storehouse"
	)
	_person(KEEPER, Color("#e0ad5b"))
	draw_string(ThemeDB.fallback_font, KEEPER + Vector2(20, -12), "Storehouse keeper")
	if restored:
		_draw_square()
	if sign_rebuilt:
		_draw_well()
	_person(player.position, Color("#78cbe7"))


func _wiring_label(at: Vector2, text: String) -> void:
	var font := ThemeDB.fallback_font
	var top := at - Vector2(3, font.get_ascent(16))
	draw_rect(Rect2(top, font.get_string_size(text) + Vector2(6, 0)), Color("#263b43"))
	draw_string(font, at, text)


func _draw_scale() -> void:
	var wood := Color("#40332e")
	var canvas := Color("#d1a96c")
	var ready_ink := Color("#77d7bc")
	draw_rect(WALL, wood)
	for x in [439, 480, 521]:
		draw_rect(Rect2(x, 201, 26, 50), canvas if restored else Color("#87755e"))
		draw_rect(Rect2(x + 7, 229, 12, 22), wood)
	_wiring_label(Vector2(433, 287), "Guild Barracks")
	_person(KEEPER, canvas)
	_wiring_label(KEEPER + Vector2(19, -12), "Quartermaster")
	if restored:
		draw_rect(SIGN, wood)
		for x in [783, 812]:
			draw_rect(Rect2(x, 286, 21, 28), ready_ink if sign_rebuilt else canvas, false, 3)
		_wiring_label(SIGN.position + Vector2(-4, -10), "Workshop")
		_person(ROAD_KEEPER, Color("#87b9d1"))
		_wiring_label(ROAD_KEEPER + Vector2(18, -12), "Patternmaker")
	if sign_rebuilt:
		draw_rect(WELL, wood)
		for x in [192, 225]:
			draw_rect(Rect2(x, 278, 22, 27), canvas, false, 3)
		draw_line(Vector2(210, 293), Vector2(236, 293 if boss_defeated else 282), ready_ink, 4)
		_wiring_label(WELL.position + Vector2(-4, -10), "Broken Module")
		_person(WELL_KEEPER, ready_ink)
		_wiring_label(WELL_KEEPER + Vector2(18, -12), "Inspector")


func _draw_state() -> void:
	var ink := Color("#26303e")
	var brass := Color("#e8bf79")
	var paper := Color("#a5d9c5")
	draw_rect(WALL, ink)
	for y in [202, 228]:
		draw_line(Vector2(433, y + 20), Vector2(551, y + 20), brass, 3)
		for x in [441, 458, 480, 505, 526]:
			draw_rect(Rect2(x, y, 10, 18), paper if restored else Color("#91867a"))
	_wiring_label(Vector2(442, 287), "Archives")
	_person(KEEPER, brass)
	_wiring_label(KEEPER + Vector2(19, -12), "Archivist")
	if restored:
		draw_rect(SIGN, ink)
		draw_circle(SIGN.get_center(), 15, paper if sign_rebuilt else brass)
		draw_circle(SIGN.get_center(), 7, ink)
		_wiring_label(SIGN.position + Vector2(-4, -10), "Vault")
		_person(ROAD_KEEPER, brass)
		_wiring_label(ROAD_KEEPER + Vector2(18, -12), "Vault keeper")
	if sign_rebuilt:
		draw_rect(WELL, ink)
		draw_rect(WELL.grow(-6), paper if boss_defeated else Color("#c2938a"), false, 3)
		draw_line(Vector2(220, 279), Vector2(220, 305), brass, 5)
		_wiring_label(WELL.position + Vector2(-4, -10), "Drifted Vault")
		_person(WELL_KEEPER, paper)
		_wiring_label(WELL_KEEPER + Vector2(18, -12), "Custodian")


func _draw_wiring() -> void:
	var ink := Color("#263b43")
	var brass := Color("#e5b767")
	var lit := Color("#8be1cc")
	draw_rect(WALL, ink)
	draw_rect(WALL.grow(-5), Color("#586961"))
	draw_line(Vector2(442, 227), Vector2(482, 227), brass, 5)
	if restored:
		draw_line(Vector2(482, 227), Vector2(542, 209), lit, 5)
		draw_line(Vector2(482, 227), Vector2(542, 246), lit, 5)
	for dot in [Vector2(442, 227), Vector2(542, 209), Vector2(542, 246)]:
		draw_circle(dot, 6, brass)
	_wiring_label(Vector2(426, 288), "Road Network")
	_person(KEEPER, brass)
	_wiring_label(KEEPER + Vector2(20, -12), "Roadwright")
	if restored:
		_wiring_label(SIGN.position + Vector2(-2, -10), "Gatehouse")
		draw_rect(SIGN, Color("#655d53"))
		draw_rect(SIGN.grow(-5), ink)
		for x in [782, 805, 828]:
			draw_line(Vector2(x, 285), Vector2(x, 316), brass, 4)
		draw_circle(Vector2(809, 300), 8, lit if sign_rebuilt else Color("#be816e"))
		_person(ROAD_KEEPER, Color("#e18e6b"))
		_wiring_label(ROAD_KEEPER + Vector2(18, -12), "Gatekeeper")
	if sign_rebuilt:
		_wiring_label(WELL.position + Vector2(-12, -10), "Circular Gate")
		draw_rect(WELL, ink)
		for center in [Vector2(202, 291), Vector2(239, 291)]:
			draw_circle(center, 16, brass)
			draw_circle(center, 11, lit if boss_defeated else Color("#665473"))
		_person(WELL_KEEPER, Color("#bc9bde"))
		_wiring_label(WELL_KEEPER + Vector2(18, -12), "West warden")


func _draw_production() -> void:
	var iron := Color("#30404a")
	var timber := Color("#e0ba7d")
	var lit := Color("#8bd6bf")
	draw_rect(WALL, Color("#476b78"))
	for x in [434, 534]:
		draw_rect(Rect2(x, 201, 15, 55), iron)
	draw_line(Vector2(433, 221), Vector2(486, 221), timber, 8)
	draw_line(Vector2(484, 221 if restored else 239), Vector2(551, 221), timber, 8)
	_wiring_label(Vector2(433, 287), "Broken Bridge")
	_person(KEEPER, timber)
	_wiring_label(KEEPER + Vector2(19, -12), "Bridgewright")
	if restored:
		draw_rect(SIGN, iron)
		for x in [779, 814]:
			draw_rect(Rect2(x, 284, 24, 31), lit if sign_rebuilt else timber, false, 3)
		_wiring_label(SIGN.position + Vector2(-4, -10), "Guild Hall")
		_person(ROAD_KEEPER, timber)
		_wiring_label(ROAD_KEEPER + Vector2(18, -12), "Guild steward")
	if sign_rebuilt:
		draw_rect(WELL, iron)
		for x in [192, 224]:
			for y in [276, 292]:
				draw_rect(Rect2(x, y, 22, 12), lit if boss_defeated else timber)
		_wiring_label(WELL.position + Vector2(-4, -10), "Legacy Monolith")
		_person(WELL_KEEPER, lit)
		_wiring_label(WELL_KEEPER + Vector2(18, -12), "Ledger keeper")
