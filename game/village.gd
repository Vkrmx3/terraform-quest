extends Node2D

const Save := preload("res://save_store.gd")
const KEEPER := Vector2(490, 346)
const GRASS := Rect2(0, 80, 960, 463)
const PERSON := Rect2(-15, -31, 30, 50)
const TREES := [65, 110, 150, 195, 735, 785, 840]
const WALL := Rect2(426, 190, 132, 72)
const ROOF := [Vector2(411, 194), Vector2(492, 143), Vector2(573, 194)]
const RUIN := [Vector2(417, 196), Vector2(466, 162), Vector2(493, 200)]
var save := Save.new()
var restored := false
var notice := ""
var talking := false
var roof := ConvexPolygonShape2D.new()
@onready var player: CharacterBody2D = $Player
@onready var scroll := $HUD/Scroll


func _ready() -> void:
	scroll.store = save
	scroll.data = save.load_data()
	restored = "L01" in scroll.data.completed
	_build_solids()
	scroll.visibility_changed.connect(_scroll_visibility_changed)
	scroll.rebuilt.connect(_rebuilt)
	scroll.save_warning.connect(func(message): notice = message)
	get_tree().auto_accept_quit = false


func _scroll_visibility_changed() -> void:
	$HUD/Dimmer.visible = scroll.visible
	$HUD/Title.visible = not scroll.visible
	$HUD/Prompt.visible = not scroll.visible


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


func _physics_process(_delta: float) -> void:
	if scroll.visible:
		return
	var move := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	move += Vector2(
		int(Input.is_physical_key_pressed(KEY_D)) - int(Input.is_physical_key_pressed(KEY_A)),
		int(Input.is_physical_key_pressed(KEY_S)) - int(Input.is_physical_key_pressed(KEY_W))
	)
	player.velocity = move.limit_length() * 205
	player.move_and_slide()
	player.position = player.position.clamp(GRASS.position - PERSON.position, GRASS.end - PERSON.end)
	if player.position.distance_to(KEEPER) >= 90:
		talking = false
	if talking:
		$HUD/Prompt.text = (
			"Keeper: The harvest is here, but our storehouse lies in ruins. "
			+ "The key reads village-storehouse. Can you plan us a new one?\nE: Open your Scroll."
		)
		queue_redraw()
		return
	$HUD/Prompt.text = (
		notice
		+ ("\n" if notice else "")
		+ (
			"E: Talk to the Storehouse keeper and open the Scroll."
			if player.position.distance_to(KEEPER) < 90
			else "Walk with arrow keys or WASD. Find the keeper by the storehouse."
		)
	)
	queue_redraw()


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if scroll.visible and event.keycode == KEY_ESCAPE:
			scroll.close()
			get_viewport().set_input_as_handled()
		elif not scroll.visible and event.keycode == KEY_E and player.position.distance_to(KEEPER) < 90:
			get_viewport().set_input_as_handled()
			if talking:
				talking = false
				scroll.open()
			else:
				talking = true


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and is_node_ready():
		scroll.flush()
		get_tree().quit()


func _rebuilt(message: String) -> void:
	restored = true
	roof.points = PackedVector2Array(ROOF)
	notice = message if not scroll.dirty else message + " (Could not save progress.)"
	queue_redraw()


func _person(at: Vector2, coat: Color) -> void:
	draw_circle(at + Vector2(0, 4), 15, Color("#374a3e"))
	draw_rect(Rect2(at - Vector2(9, 17), Vector2(18, 22)), coat)
	draw_circle(at - Vector2(0, 22), 9, Color("#edc19b"))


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
	_person(player.position, Color("#78cbe7"))
