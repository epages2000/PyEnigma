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

@export_group("Cono de Vision")
@export var cantidad_rayos: int = 30
@export_flags_2d_physics var mascara_paredes: int = 1
@export var distancia_fallback: float = 90.0
@export var angulo_fallback_grados: float = 35.0

var cono_vision: Area2D = null
var sprite: AnimatedSprite2D = null
var poly_visual: Polygon2D = null
var poly_colision: CollisionPolygon2D = null

var activo := false
var indice_giro := 0
var temporizador := 0.0
var atrapando := false

var _min_angulo: float = 0.0
var _max_angulo: float = 0.0
var _distancia: float = 90.0
var _rids_propios: Array[RID] = []


func _ready() -> void:
	add_to_group("diablos")
	cono_vision = get_node_or_null("ConoVision") as Area2D
	sprite = find_child("AnimatedSprite2D", true, false) as AnimatedSprite2D

	if cono_vision == null:
		push_error("Falta el nodo hijo ConoVision en " + name)
		return

	poly_visual = cono_vision.get_node_or_null("Polygon2D") as Polygon2D
	poly_colision = cono_vision.get_node_or_null("CollisionPolygon2D") as CollisionPolygon2D

	_leer_dimensiones_cono()
	_guardar_rids_propios()

	cono_vision.collision_mask = 0xFFFFFFFF
	cono_vision.body_entered.connect(_on_cono_vision_body_entered)

	if get_tree().root.get_meta("ladrillo_obtenido", false):
		activar()
	else:
		desactivar()


func _leer_dimensiones_cono() -> void:
	var primero := true
	if poly_visual != null:
		for p in poly_visual.polygon:
			if p.length() > 2.0:
				var ang := p.angle()
				var dist := p.length()
				if primero:
					_min_angulo = ang
					_max_angulo = ang
					_distancia = dist
					primero = false
				else:
					_min_angulo = minf(_min_angulo, ang)
					_max_angulo = maxf(_max_angulo, ang)
					_distancia = maxf(_distancia, dist)

	if primero or is_equal_approx(_min_angulo, _max_angulo):
		var medio := deg_to_rad(angulo_fallback_grados * 0.5)
		_min_angulo = -medio
		_max_angulo = medio
		_distancia = distancia_fallback


func _guardar_rids_propios() -> void:
	_rids_propios.clear()
	var yo: Object = self
	if yo is CollisionObject2D:
		_rids_propios.append(yo.get_rid())
	for nodo in find_children("*", "CollisionObject2D", true, false):
		if nodo is CollisionObject2D:
			_rids_propios.append(nodo.get_rid())


func activar() -> void:
	if cono_vision == null:
		return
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
	if cono_vision != null:
		cono_vision.set_deferred("monitoring", false)
		cono_vision.set_deferred("monitorable", false)
	_set_colisiones_desactivadas(true)
	if poly_visual != null:
		poly_visual.polygon = PackedVector2Array()
	if poly_colision != null:
		poly_colision.polygon = PackedVector2Array()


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


func _physics_process(_delta: float) -> void:
	if not activo or cono_vision == null or poly_visual == null or poly_colision == null:
		return

	_actualizar_cono_recortado()


func _actualizar_cono_recortado() -> void:
	var espacio := get_world_2d().direct_space_state
	if espacio == null:
		return

	var excluidos: Array[RID] = []
	excluidos.append_array(_rids_propios)
	for j in get_tree().get_nodes_in_group("jugador"):
		if j is CollisionObject2D:
			excluidos.append(j.get_rid())
	for d in get_tree().get_nodes_in_group("diablos"):
		if d is CollisionObject2D:
			excluidos.append(d.get_rid())

	var puntos := PackedVector2Array()
	puntos.append(Vector2.ZERO)

	var origen_global := cono_vision.global_position
	var total_rayos: int = maxi(cantidad_rayos, 4)

	for i in range(total_rayos + 1):
		var t: float = (1.0 * i) / total_rayos
		var angulo_local: float = lerpf(_min_angulo, _max_angulo, t)
		var punto_local_max: Vector2 = Vector2.from_angle(angulo_local) * _distancia
		var destino_global: Vector2 = cono_vision.to_global(punto_local_max)

		var consulta := PhysicsRayQueryParameters2D.create(
			origen_global,
			destino_global,
			mascara_paredes,
			excluidos
		)
		consulta.collide_with_areas = false
		consulta.collide_with_bodies = true

		var impacto := espacio.intersect_ray(consulta)
		if impacto.is_empty():
			puntos.append(punto_local_max)
		else:
			puntos.append(cono_vision.to_local(impacto.position))

	if puntos.size() >= 3:
		poly_visual.polygon = puntos
		poly_colision.polygon = puntos


func _aplicar_direccion() -> void:
	if cono_vision == null:
		return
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
