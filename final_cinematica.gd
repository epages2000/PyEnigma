extends Node2D

@export_file("*.tscn") var escena_taller: String = "res://Taller.tscn"
@export var avance_final: float = 140.0
@export var retroceso: float = 24.0
@export var velocidad_final: float = 85.0

@onready var introduccion: Node = get_parent()
@onready var jugador: CharacterBody2D = $"../Jugador"
@onready var animacion: AnimatedSprite2D = $"../Jugador/AnimatedSprite2D"
@onready var companero1: AnimatedSprite2D = $"../Companero1"
@onready var companero2: AnimatedSprite2D = $"../Companero2"
@onready var camara: Camera2D = $"../Camera2D"
@onready var bosque: Parallax2D = $"../BosqueDelante"

var iniciado: bool = false
var punto_caida: Vector2 = Vector2.ZERO
var abertura: float = 0.0
var pantalla: ColorRect


func _ready() -> void:
	z_index = 5

	var capa: CanvasLayer = CanvasLayer.new()
	capa.layer = 100
	add_child(capa)

	pantalla = ColorRect.new()
	pantalla.color = Color(0, 0, 0, 0)
	pantalla.mouse_filter = Control.MOUSE_FILTER_IGNORE
	capa.add_child(pantalla)
	pantalla.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func _process(_delta: float) -> void:
	if iniciado:
		camara.position.x = clampf(
			jugador.position.x + 140.0,
			320.0,
			2880.0
		)
	elif _paso_ultimo_arbol():
		iniciado = true
		_reproducir_final()


func _paso_ultimo_arbol() -> bool:
	var borde_final: float = -INF

	for nodo in bosque.get_children():
		if nodo is Sprite2D:
			var arbol: Sprite2D = nodo as Sprite2D

			if arbol.visible and arbol.texture != null:
				var borde: Vector2 = (
					arbol.get_global_transform_with_canvas()
					* arbol.get_rect().end
				)
				borde_final = maxf(borde_final, borde.x)

	if borde_final == -INF:
		return false

	var prota_pantalla: Vector2 = (
		jugador.get_global_transform_with_canvas().origin
	)

	return prota_pantalla.x > borde_final + 32.0 * camara.zoom.x


func _reproducir_final() -> void:
	introduccion.set_physics_process(false)
	jugador.set_physics_process(false)
	jugador.velocity = Vector2.ZERO

	# El protagonista sigue adelante sin darse cuenta.
	animacion.flip_h = false
	animacion.play("walk")

	var borde_izquierdo: float = (
		camara.get_screen_center_position().x
		- get_viewport_rect().size.x / (2.0 * camara.zoom.x)
	)

	var margen: float = 64.0

	for companero in [companero1, companero2]:
		var cuadro: Texture2D = (
			companero.sprite_frames.get_frame_texture("walk", 0)
		)
		margen = maxf(
			margen,
			cuadro.get_width() * absf(companero.global_scale.x) / 2.0 + 8.0
		)

	var distancia_salida: float = maxf(
		companero1.global_position.x,
		companero2.global_position.x
	) - borde_izquierdo + margen

	var rapidez: float = maxf(velocidad_final, 1.0)
	var tiempo_salida: float = maxf(
		1.4,
		distancia_salida / (rapidez * 2.0)
	)
	var recorrido: float = rapidez * tiempo_salida

	# Él camina a la derecha y ellos se marchan a la izquierda.
	var salir: Tween = create_tween().set_parallel(true)

	salir.tween_property(
		jugador,
		"global_position:x",
		jugador.global_position.x + recorrido,
		tiempo_salida
	)

	for companero in [companero1, companero2]:
		companero.modulate.a = 1.0
		companero.flip_h = true
		companero.play("walk")

		salir.tween_property(
			companero,
			"global_position:x",
			companero.global_position.x - recorrido,
			tiempo_salida
		)

	await salir.finished

	companero1.hide()
	companero2.hide()

	# Ahora se detiene y nota que ya no están.
	animacion.play("idle")
	await get_tree().create_timer(0.6).timeout

	animacion.flip_h = true
	await get_tree().create_timer(0.8).timeout

	await _caminar_hasta(jugador.global_position.x - retroceso)

	animacion.play("idle")
	await get_tree().create_timer(0.6).timeout

	# Continúa solo hacia la derecha.
	animacion.flip_h = false
	await get_tree().create_timer(0.2).timeout

	animacion.play("walk")

	while not _paso_ultimo_arbol():
		jugador.global_position.x += rapidez * get_process_delta_time()
		await get_tree().process_frame

	# Después de salir del bosque, avanza hasta el hueco.
	punto_caida = jugador.global_position + Vector2(avance_final, 0.0)

	await _caminar_hasta(punto_caida.x)

	animacion.play("idle")
	await get_tree().create_timer(0.15).timeout

	var caer: Tween = create_tween()
	caer.tween_method(_abrir_hueco, 0.0, 56.0, 0.35)
	caer.parallel().tween_property(
		jugador,
		"global_position:y",
		punto_caida.y + 260.0,
		0.9
	).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)

	await caer.finished
	jugador.hide()

	await _dos_parpadeos()

	var error: Error = get_tree().change_scene_to_file(escena_taller)

	if error != OK:
		push_error(
			"Selecciona Taller.tscn en Escena Taller de FinalCinematica."
		)

func _caminar_hasta(destino_x: float) -> void:
	animacion.play("walk")

	var tiempo: float = (
		absf(destino_x - jugador.global_position.x)
		/ maxf(velocidad_final, 1.0)
	)

	var mover: Tween = create_tween()
	mover.tween_property(jugador, "global_position:x", destino_x, tiempo)
	await mover.finished


func _dos_parpadeos() -> void:
	for _i in range(2):
		var parpadeo: Tween = create_tween()
		parpadeo.tween_property(pantalla, "color:a", 1.0, 0.08)
		parpadeo.tween_interval(0.08)
		parpadeo.tween_property(pantalla, "color:a", 0.0, 0.08)
		parpadeo.tween_interval(0.10)
		await parpadeo.finished


func _abrir_hueco(valor: float) -> void:
	abertura = floorf(valor / 4.0) * 4.0
	queue_redraw()


func _draw() -> void:
	if abertura < 1.0:
		return

	var centro: Vector2 = to_local(punto_caida)
	var a: float = abertura
	var puntos: PackedVector2Array

	if a < 16.0:
		puntos = PackedVector2Array([
			Vector2(-a, -2),
			Vector2(a, -2),
			Vector2(a, 180),
			Vector2(-a, 180)
		])
	else:
		puntos = PackedVector2Array([
			Vector2(-a, 6),
			Vector2(-a + 4, 6),
			Vector2(-a + 4, 2),
			Vector2(-a + 12, 2),
			Vector2(-a + 12, -2),
			Vector2(a - 12, -2),
			Vector2(a - 12, 2),
			Vector2(a - 4, 2),
			Vector2(a - 4, 6),
			Vector2(a, 6),
			Vector2(a, 180),
			Vector2(-a, 180)
		])

	for i in range(puntos.size()):
		puntos[i] += centro

	draw_colored_polygon(puntos, Color("#17131e"))

	if a >= 16.0:
		for lado in [-1.0, 1.0]:
			var borde: PackedVector2Array = PackedVector2Array([
				centro + Vector2(lado * (a - 4), 6),
				centro + Vector2(lado * (a + 4), 6),
				centro + Vector2(lado * (a + 4), 76),
				centro + Vector2(lado * a, 76),
				centro + Vector2(lado * a, 32),
				centro + Vector2(lado * (a - 4), 32)
			])
			draw_colored_polygon(borde, Color("#633c30"))

		draw_rect(
			Rect2(centro + Vector2(-a - 4, -2), Vector2(8, 4)),
			Color("#9ecb35")
		)
		draw_rect(
			Rect2(centro + Vector2(a - 4, -2), Vector2(8, 4)),
			Color("#9ecb35")
		)
