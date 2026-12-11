extends CanvasLayer

signal abierto
signal aceptado
signal cerrado

@export_range(0.3, 3.0, 0.05) var segundos_apertura: float = 1.25
@export_range(0.3, 3.0, 0.05) var segundos_cierre: float = 0.95
@export var probar_al_iniciar: bool = false

const TAMANO := Vector2(720.0, 960.0)
const ALTO_ROLLO: float = 150.0
enum Estado { OCULTO, ABRIENDO, ABIERTO, CERRANDO }

var _estado: Estado = Estado.OCULTO
var _pausa_anterior: bool = false
var _foco_anterior: WeakRef
var _animacion: Tween
var _progreso: float = 0.0
var _fuego: FuegoPixelado

@onready var _pantalla: Control = $Pantalla
@onready var _marco: Control = $Pantalla/Marco
@onready var _documento: Control = $Pantalla/Marco/Documento
@onready var _hoja: Control = $Pantalla/Marco/Documento/Hoja
@onready var _papel: TextureRect = $Pantalla/Marco/Documento/Hoja/Papel
@onready var _rollo: TextureRect = $Pantalla/Marco/Documento/Rollo
@onready var _ok: Button = $Pantalla/Marco/Documento/OK


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	follow_viewport_enabled = false
	_pantalla.hide()
	_ok.hide()
	_ok.disabled = true
	_ok.pressed.connect(_al_pulsar_ok)
	get_viewport().size_changed.connect(_ajustar_tamano)
	_fuego = FuegoPixelado.new()
	_fuego.name = "ChispasDeFuego"
	_marco.add_child(_fuego)
	_ajustar_tamano()
	_desplegar(0.0)


func abrir() -> void:
	if _estado != Estado.OCULTO:
		return

	_estado = Estado.ABRIENDO
	_pausa_anterior = get_tree().paused
	var foco := get_viewport().gui_get_focus_owner()
	_foco_anterior = weakref(foco) if foco != null else null
	if foco != null:
		foco.release_focus()

	_ajustar_tamano()
	_desplegar(0.0)
	_ok.hide()
	_ok.disabled = true
	_documento.modulate.a = 0.0
	_documento.scale = Vector2.ONE * 0.96
	_pantalla.show()
	get_tree().paused = true

	_fuego.estallar(TAMANO * 0.5, 72, 280.0)

	_animacion = create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_animacion.tween_interval(0.10)
	_animacion.tween_property(_documento, "modulate:a", 1.0, 0.28)
	_animacion.parallel().tween_property(_documento, "scale", Vector2.ONE, 0.38).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_animacion.tween_interval(0.22)
	_animacion.tween_method(_desplegar, 0.0, 1.0, segundos_apertura).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	await _animacion.finished

	_estado = Estado.ABIERTO
	_ok.disabled = false
	_ok.show()
	_ok.grab_focus()
	abierto.emit()


func _al_pulsar_ok() -> void:
	cerrar()


func cerrar() -> void:
	if _estado != Estado.ABIERTO:
		return

	_estado = Estado.CERRANDO
	_ok.disabled = true
	_ok.hide()
	aceptado.emit()

	_animacion = create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_animacion.tween_method(_desplegar, 1.0, 0.0, segundos_cierre).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	_animacion.tween_callback(_despedida)
	_animacion.tween_property(_documento, "modulate:a", 0.0, 0.24)
	_animacion.parallel().tween_property(_documento, "scale", Vector2.ONE * 0.94, 0.24).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	_animacion.tween_interval(0.80)
	await _animacion.finished

	_pantalla.hide()
	_fuego.limpiar()
	_estado = Estado.OCULTO
	get_tree().paused = _pausa_anterior

	if _foco_anterior != null:
		var foco := _foco_anterior.get_ref() as Control
		if is_instance_valid(foco) and foco.is_visible_in_tree():
			foco.grab_focus()
	cerrado.emit()


func _despedida() -> void:
	_fuego.estallar(TAMANO * 0.5, 44, 260.0)


func _desplegar(progreso: float) -> void:
	_progreso = clampf(progreso, 0.0, 1.0)
	var avance := clampf(_progreso / 0.96, 0.0, 1.0)
	var alto_total := lerpf(ALTO_ROLLO, TAMANO.y, avance)
	var alto_tubo := lerpf(ALTO_ROLLO, ALTO_ROLLO * 0.58, avance)
	var alfa_rollo := 1.0 - smoothstep(0.78, 1.0, avance)
	var margen := (TAMANO.y - alto_total) * 0.5
	var solape := alto_tubo * 0.25 * minf(avance / 0.12, 1.0)
	var alto_hoja := maxf(alto_total - (alto_tubo - solape) * alfa_rollo, 0.0)

	# El rollo conserva grosor y se desvanece; nunca queda una raya aplastada.
	_hoja.position = Vector2(0.0, margen)
	_hoja.size = Vector2(TAMANO.x, alto_hoja)
	_hoja.visible = alto_hoja > 0.5
	_papel.position = Vector2.ZERO
	_rollo.position = Vector2(0.0, margen + alto_total - alto_tubo - 10.0 * (1.0 - alfa_rollo))
	_rollo.size = Vector2(TAMANO.x, alto_tubo)
	_rollo.modulate.a = alfa_rollo
	_rollo.visible = alfa_rollo > 0.02

var done = false

func _process(delta: float) -> void:
	if self.visible == true and done == false:
		abrir()
		done = true


func _ajustar_tamano() -> void:
	var ventana := get_viewport().get_visible_rect().size
	var factor := minf(ventana.x * 0.94 / TAMANO.x, ventana.y * 0.94 / TAMANO.y)
	_marco.scale = Vector2.ONE * factor
	_marco.position = ((ventana - TAMANO * factor) * 0.5).round()


func _unhandled_input(_event: InputEvent) -> void:
	if _estado != Estado.OCULTO:
		get_viewport().set_input_as_handled()


func _exit_tree() -> void:
	if _estado != Estado.OCULTO:
		if _animacion != null and _animacion.is_valid():
			_animacion.kill()
		get_tree().paused = _pausa_anterior


class FuegoPixelado extends Node2D:
	var particulas: Array[Dictionary] = []
	var aleatorio := RandomNumberGenerator.new()

	func _init() -> void:
		aleatorio.seed = 14729

	func estallar(centro: Vector2, cantidad: int, ancho: float) -> void:
		for i in range(cantidad):
			particulas.append({
				"posicion": centro + Vector2(aleatorio.randf_range(-ancho, ancho), aleatorio.randf_range(-40.0, 55.0)),
				"velocidad": Vector2(aleatorio.randf_range(-95.0, 95.0), aleatorio.randf_range(-210.0, -50.0)),
				"vida": aleatorio.randf_range(0.50, 1.00),
				"edad": 0.0,
				"tamano": float(aleatorio.randi_range(6, 10))
			})
		queue_redraw()

	func limpiar() -> void:
		particulas.clear()
		queue_redraw()

	func _process(delta: float) -> void:
		
		if particulas.is_empty():
			return
		for i in range(particulas.size() - 1, -1, -1):
			var p: Dictionary = particulas[i]
			p.edad += delta
			if p.edad >= p.vida:
				particulas.remove_at(i)
				continue
			p.velocidad.y += 70.0 * delta
			p.posicion += p.velocidad * delta
		queue_redraw()

	func visibles() -> Array[Dictionary]:
		var resultado: Array[Dictionary] = []
		for p in particulas:
			var t: float = float(p.edad) / float(p.vida)
			var color: Color
			if t < 0.25:
				color = Color(1.0, 0.88, 0.30, 1.0)
			elif t < 0.65:
				color = Color(1.0, 0.40, 0.05, 1.0)
			else:
				color = Color(0.80, 0.12, 0.02, 1.0)
			color.a = 1.0 - smoothstep(0.55, 1.0, t)
			var tamano: float = maxf(2.0, float(p.tamano) * (1.0 - t * 0.6))
			resultado.append({"posicion": (p.posicion as Vector2).round(), "tamano": tamano, "color": color})
		return resultado

	func _draw() -> void:
		for p in visibles():
			var tamano: float = p.tamano
			draw_rect(Rect2(p.posicion - Vector2.ONE * tamano * 0.5, Vector2.ONE * tamano), p.color)
