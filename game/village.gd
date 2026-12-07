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
var save := Save.new()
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
	restored = "L01" in scroll.data.completed
	sign_rebuilt = restored and "L02" in scroll.data.completed
	boss_defeated = sign_rebuilt and "B01" in scroll.data.completed
	_build_solids()
	_update_progress()
	scroll.visibility_changed.connect(_scroll_visibility_changed)
	journal.visibility_changed.connect(_scroll_visibility_changed)
	journal.preferences.connect(_preferences)
	journal.summary_requested.connect(func(): journal.ending(scroll.data))
	$HUD/Settings.pressed.connect(func(): journal.menu(scroll.data, boss_defeated))
	scroll.rebuilt.connect(_rebuilt)
	scroll.save_warning.connect(func(message): notice = message)
	get_tree().auto_accept_quit = false
	if scroll.data.placement.is_empty():
		journal.menu(scroll.data, boss_defeated)


func _preferences(tier: String, placement: Dictionary) -> void:
	if scroll.data.tier != tier or scroll.data.placement != placement:
		scroll.data.tier = tier
		scroll.data.placement = placement
		scroll.dirty = true
		scroll.flush()


func _scroll_visibility_changed() -> void:
	var modal: bool = scroll.visible or journal.visible
	$HUD/Dimmer.visible = modal
	for control in [$HUD/Title, $HUD/Progress, $HUD/Prompt, $HUD/Settings]:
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
	_add_rect(player, PERSON)
	_add_rect($Solids, Rect2(KEEPER + PERSON.position, PERSON.size))
	_add_rect($Solids, WALL)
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
	if boss_defeated:
		$HUD/Progress.text = "2/2 rebuilt  |  Phantom Bucket defeated"
	elif sign_rebuilt:
		$HUD/Progress.text = "2/2 rebuilt  |  Boss: the well (west)"
	elif restored:
		$HUD/Progress.text = "1/2 rebuilt  |  Next: Signpost Square (east)"
	else:
		$HUD/Progress.text = "0/2 rebuilt  |  Next: Storehouse"
	$HUD/Progress.text = "%s XP   |   %s" % [Save.xp_text(scroll.data.xp), $HUD/Progress.text]


func nearby_level() -> String:
	if player.position.distance_to(KEEPER) < 90:
		return "L01"
	if restored and player.position.distance_to(ROAD_KEEPER) < 90:
		return "L02"
	if sign_rebuilt and player.position.distance_to(WELL_KEEPER) < 90:
		return "B01"
	return ""


func _dialogue(level: String) -> String:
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
		$HUD/Prompt.text = _dialogue(level) + "\nE: Open your Scroll."
		queue_redraw()
		return
	var prompt := "Walk with arrow keys or WASD. Find the keeper by the storehouse."
	if level == "L01":
		prompt = "E: Talk to the Storehouse keeper."
	elif level == "L02":
		prompt = "E: Talk to the Signpost Square keeper."
	elif level == "B01":
		prompt = "E: Talk to the Phantom Well keeper."
	elif sign_rebuilt and not boss_defeated:
		prompt = "Follow the road west to the well keeper."
	elif restored:
		prompt = "The road keeper is east of the storehouse, beside the signpost."
	$HUD/Prompt.text = notice + ("\n" if notice else "") + prompt
	queue_redraw()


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
	var first := true
	if level == "L01" and not restored:
		restored = true
		roof.points = PackedVector2Array(ROOF)
		_open_square()
	elif level == "L02" and restored and not sign_rebuilt:
		sign_rebuilt = true
		_open_well()
	elif level == "B01" and sign_rebuilt and not boss_defeated:
		boss_defeated = true
	else:
		first = false
	if first and level not in scroll.data.completed:
		var multiplier: float = {"guided": 1.0, "standard": 1.5, "expert": 2.0}[scroll.data.tier]
		scroll.data.xp += (25 if level == "B01" else 10) * multiplier
		if scroll.record_completion:
			scroll.data.completed.append(level)
		scroll.dirty = true
		scroll.flush()
	_update_progress()
	notice = message if not scroll.dirty else message + " (Could not save progress.)"
	queue_redraw()
	if first and boss_defeated:
		journal.ending(scroll.data)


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
	draw_rect(GRASS, Color("#638666"))
	draw_rect(Rect2(0, 330, 960, 65), Color("#c4ab80"))
	draw_rect(Rect2(465, 210, 54, 140), Color("#c4ab80"))
	for x in TREES:
		draw_rect(Rect2(x, 227, 8, 24), Color("#745642"))
		draw_circle(Vector2(x + 4, 215), 24, Color("#35654e"))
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
