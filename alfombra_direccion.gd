extends Sprite2D

signal exited_scene

enum Direccion { ARRIBA, ABAJO, IZQUIERDA, DERECHA }

@export var direccion_activacion: Direccion = Direccion.ABAJO
@export var duracion_fade := 0.15
@export_file("*.tscn") var escena_destino: String = ""
@export var marker_destino: String = ""
@export var usar_regresar := false

var jugador_encima := false
var jugador_nodo: Node2D = null
var activada := false


func _ready() -> void:
	var area := Area2D.new()
	area.collision_mask = 0xFFFFFFFF

	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	var tam: Vector2 = texture.get_size() if texture else Vector2(16, 16)
	rect.size = tam + Vector2(8, 8)

	shape.shape = rect
	shape.position = offset + (Vector2.ZERO if centered else tam / 2.0)

	area.add_child(shape)
	add_child(area)
	area.body_entered.connect(_on_body_entered)
	area.body_exited.connect(_on_body_exited)


func _on_body_entered(body: Node2D) -> void:
	if body.is_in_group("jugador"):
		jugador_encima = true
		jugador_nodo = body


func _on_body_exited(body: Node2D) -> void:
	if body.is_in_group("jugador"):
		jugador_encima = false
		jugador_nodo = null
		activada = false


func _process(_delta: float) -> void:
	if activada or not jugador_encima or Transicion.en_transicion:
		return

	if _presionando_direccion():
		activada = true
		exited_scene.emit()
		if escena_destino != "":
			if usar_regresar:
				Transicion.regresar(escena_destino, marker_destino, duracion_fade)
			else:
				Transicion.cambiar_escena(escena_destino, marker_destino, duracion_fade)
		elif marker_destino != "" and jugador_nodo != null:
			_teletransportar_con_fade(jugador_nodo)


func _teletransportar_con_fade(jugador: Node2D) -> void:
	var destino := get_tree().current_scene.find_child(marker_destino, true, false) as Node2D
	if destino == null:
		activada = false
		return

	Transicion.en_transicion = true

	var capa := CanvasLayer.new()
	capa.layer = 100
	var rect := ColorRect.new()
	rect.color = Color(0, 0, 0, 0)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	capa.add_child(rect)
	get_tree().root.add_child(capa)

	var tween_out := create_tween()
	tween_out.tween_property(rect, "color:a", 1.0, duracion_fade)
	await tween_out.finished

	if is_instance_valid(jugador) and is_instance_valid(destino):
		jugador.global_position = destino.global_position
		if jugador is CharacterBody2D:
			jugador.velocity = Vector2.ZERO

		var camara := get_viewport().get_camera_2d()
		if camara != null:
			camara.reset_smoothing()
			camara.force_update_scroll()

	await get_tree().process_frame

	var tween_in := create_tween()
	tween_in.tween_property(rect, "color:a", 0.0, duracion_fade)
	await tween_in.finished

	capa.queue_free()
	Transicion.en_transicion = false


func _presionando_direccion() -> bool:
	match direccion_activacion:
		Direccion.ARRIBA:
			return Input.is_action_pressed("ui_up")
		Direccion.ABAJO:
			return Input.is_action_pressed("ui_down")
		Direccion.IZQUIERDA:
			return Input.is_action_pressed("ui_left")
		Direccion.DERECHA:
			return Input.is_action_pressed("ui_right")
	return false
