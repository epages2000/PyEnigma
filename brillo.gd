extends CharacterBody2D

@export var desplazamiento_deteccion := Vector2(0, 28)
@export var tamano_deteccion := Vector2(36, 48)

var jugador_cerca := false
var recogido := false


func _ready() -> void:
	add_to_group("ladrillo")

	if get_tree().root.get_meta("ladrillo_obtenido", false):
		recogido = true
		visible = false

	var area := Area2D.new()
	area.collision_mask = 0xFFFFFFFF

	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = tamano_deteccion
	shape.shape = rect
	shape.position = desplazamiento_deteccion

	area.add_child(shape)
	add_child(area)
	area.body_entered.connect(_on_body_entered)
	area.body_exited.connect(_on_body_exited)

func _on_body_entered(body: Node2D) -> void:
	if body.is_in_group("jugador"):
		jugador_cerca = true


func _on_body_exited(body: Node2D) -> void:
	if body.is_in_group("jugador"):
		jugador_cerca = false


func _unhandled_input(event: InputEvent) -> void:
	if recogido or not jugador_cerca:
		return

	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_E:
		coger_ladrillo()


func coger_ladrillo() -> void:
	recogido = true
	visible = false
	get_tree().root.set_meta("ladrillo_obtenido", true)
	get_tree().call_group("diablos", "activar")


func restaurar() -> void:
	recogido = false
	visible = true
	get_tree().root.set_meta("ladrillo_obtenido", false)
