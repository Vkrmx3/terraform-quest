extends Node2D

const Save := preload("res://save_store.gd")
const KEEPER := Vector2(490, 346)
var save := Save.new()
var player := Vector2(350, 370)
var restored := false
var notice := ""
var talking := false
@onready var scroll := $HUD/Scroll


func _ready() -> void:
	scroll.store = save
	scroll.data = save.load_data()
	restored = "L01" in scroll.data.completed
	scroll.rebuilt.connect(_rebuilt)
	scroll.save_warning.connect(func(message): notice = message)
	get_tree().auto_accept_quit = false


func _physics_process(delta: float) -> void:
	if scroll.visible:
		return
	var move := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	move += Vector2(
		int(Input.is_physical_key_pressed(KEY_D)) - int(Input.is_physical_key_pressed(KEY_A)),
		int(Input.is_physical_key_pressed(KEY_S)) - int(Input.is_physical_key_pressed(KEY_W))
	)
	player = (player + move.limit_length() * 205 * delta).clamp(Vector2(24, 108), Vector2(936, 525))
	if player.distance_to(KEEPER) >= 90:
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
			if player.distance_to(KEEPER) < 90
			else "Walk with arrow keys or WASD. Find the keeper by the storehouse."
		)
	)
	queue_redraw()


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if scroll.visible and event.keycode == KEY_ESCAPE:
			scroll.close()
			get_viewport().set_input_as_handled()
		elif not scroll.visible and event.keycode == KEY_E and player.distance_to(KEEPER) < 90:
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
	notice = message if not scroll.dirty else message + " (Could not save progress.)"
	queue_redraw()


func _person(at: Vector2, coat: Color) -> void:
	draw_circle(at + Vector2(0, 4), 15, Color("#374a3e"))
	draw_rect(Rect2(at - Vector2(9, 17), Vector2(18, 22)), coat)
	draw_circle(at - Vector2(0, 22), 9, Color("#edc19b"))


func _draw() -> void:
	draw_rect(Rect2(0, 80, 960, 463), Color("#638666"))
	draw_rect(Rect2(0, 330, 960, 65), Color("#c4ab80"))
	draw_rect(Rect2(465, 210, 54, 140), Color("#c4ab80"))
	for x in [65, 110, 150, 195, 735, 785, 840]:
		draw_rect(Rect2(x, 227, 8, 24), Color("#745642"))
		draw_circle(Vector2(x + 4, 215), 24, Color("#35654e"))
	draw_rect(Rect2(426, 190, 132, 72), Color("#bd9064") if restored else Color("#675f54"))
	if restored:
		draw_colored_polygon(
			PackedVector2Array([Vector2(411, 194), Vector2(492, 143), Vector2(573, 194)]),
			Color("#bc6449")
		)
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
	_person(player, Color("#78cbe7"))
