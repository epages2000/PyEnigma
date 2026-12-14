extends Node2D

enum Direccion { ABAJO, IZQUIERDA, ARRIBA, DERECHA }

@export var secuencia_giro: Array[Direccion] = [
	Direccion.ABAJO,
	Direccion.DERECHA,
	Direccion.ARRIBA,
	Direccion.IZQUIERDA
]
@export var tiempo_por_giro: float = 1.5
@export var marker_inicio: String = "InteriorIglesia"
@export var reiniciar_ladrillo_al_perder: bool = true

@onready var cono_vision: Area2D = $ConoVision

var sprite: AnimatedSprite2D = null
var activo := false
var indice_giro := 0
var temporizador := 0.0
var atrapando := false


func _ready() -> void:
	add_to_group("diablos")
	sprite = find_child("AnimatedSprite2D", true, false) as AnimatedSprite2D

	var poly_visual := cono_vision.get_node_or_null("Polygon2D") as Polygon2D
	var poly_colision := cono_vision.get_node_or_null("CollisionPolygon2D") as CollisionPolygon2D
	if poly_visual != null and poly_colision != null:
		poly_colision.polygon = poly_visual.polygon

	cono_vision.collision_mask = 0xFFFFFFFF
	cono_vision.body_entered.connect(_on_cono_vision_body_entered)

	if get_tree().root.get_meta("ladrillo_obtenido", false):
		activar()
	else:
		desactivar()


func activar() -> void:
	activo = true
	atrapando = false
	visible = true
	indice_giro = 0
	temporizador = 0.0
	_set_colisiones_desactivadas(false)
	cono_vision.set_deferred("monitoring", true)
	cono_vision.set_deferred("monitorable", true)
	_aplicar_direccion()


func desactivar() -> void:
	activo = false
	visible = false
	cono_vision.set_deferred("monitoring", false)
	cono_vision.set_deferred("monitorable", false)
	_set_colisiones_desactivadas(true)


func _set_colisiones_desactivadas(estado: bool) -> void:
	for nodo in find_children("*", "CollisionShape2D", true, false):
		nodo.set_deferred("disabled", estado)
	for nodo in find_children("*", "CollisionPolygon2D", true, false):
		nodo.set_deferred("disabled", estado)


func _process(delta: float) -> void:
	if not activo or atrapando or secuencia_giro.is_empty():
		return

	temporizador += delta
	if temporizador >= tiempo_por_giro:
		temporizador = 0.0
		indice_giro = (indice_giro + 1) % secuencia_giro.size()
		_aplicar_direccion()


func _aplicar_direccion() -> void:
	var dir := secuencia_giro[indice_giro]
	match dir:
		Direccion.DERECHA:
			cono_vision.rotation_degrees = 0
			_poner_animacion("idle_right", false)
		Direccion.ABAJO:
			cono_vision.rotation_degrees = 90
			_poner_animacion("idle_down", false)
		Direccion.IZQUIERDA:
			cono_vision.rotation_degrees = 180
			_poner_animacion("idle_left", true)
		Direccion.ARRIBA:
			cono_vision.rotation_degrees = 270
			_poner_animacion("idle_up", false)


func _poner_animacion(nombre: String, voltear_h: bool) -> void:
	if sprite == null or sprite.sprite_frames == null:
		return
	if sprite.sprite_frames.has_animation(nombre):
		sprite.play(nombre)
	else:
		sprite.flip_h = voltear_h


func _on_cono_vision_body_entered(body: Node2D) -> void:
	if not activo or atrapando or Transicion.en_transicion:
		return

	if body.is_in_group("jugador"):
		_reiniciar_al_inicio(body)


func _reiniciar_al_inicio(jugador: Node2D) -> void:
	atrapando = true
	Transicion.en_transicion = true

	var capa := CanvasLayer.new()
	capa.layer = 100
	var rect := ColorRect.new()
	rect.color = Color(0.6, 0, 0, 0)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	capa.add_child(rect)
	get_tree().root.add_child(capa)

	var tween_out := create_tween()
	tween_out.tween_property(rect, "color:a", 0.85, 0.2)
	await tween_out.finished

	var inicio := get_tree().current_scene.find_child(marker_inicio, true, false) as Node2D
	if is_instance_valid(jugador) and inicio != null:
		jugador.global_position = inicio.global_position
		if jugador is CharacterBody2D:
			jugador.velocity = Vector2.ZERO

		var camara := get_viewport().get_camera_2d()
		if camara != null:
			camara.reset_smoothing()
			camara.force_update_scroll()

	if reiniciar_ladrillo_al_perder:
		get_tree().call_group("diablos", "desactivar")
		get_tree().call_group("ladrillo", "restaurar")

	await get_tree().process_frame

	var tween_in := create_tween()
	tween_in.tween_property(rect, "color:a", 0.0, 0.2)
	await tween_in.finished

	capa.queue_free()
	Transicion.en_transicion = false
	atrapando = false
