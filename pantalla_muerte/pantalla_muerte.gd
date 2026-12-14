extends CanvasLayer

@onready var pergamino: PanelContainer = $UI/Pergamino
@onready var volver: Button = _buscar_boton()

var _cambiando: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS

	if volver == null:
		push_error("Falta el boton para reintentar en PantallaMuerte.")
		return

	var tema: Theme = $UI.theme.duplicate() as Theme
	var pixel: FontFile = tema.default_font.duplicate() as FontFile

	pixel.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	pixel.hinting = TextServer.HINTING_NONE
	pixel.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	pixel.fixed_size = 8
	pixel.fixed_size_scale_mode = TextServer.FIXED_SIZE_SCALE_INTEGER_ONLY
	pixel.generate_mipmaps = false

	tema.default_font = pixel
	$UI.theme = tema
	$UI.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

	if volver.text.strip_edges() == "Volver al inicio":
		volver.text = "Reintentar"

	if not volver.pressed.is_connected(_reintentar):
		volver.pressed.connect(_reintentar)

	get_viewport().size_changed.connect(_adaptar)
	pergamino.resized.connect(_centrar_pivote)

	_adaptar.call_deferred()
	volver.grab_focus.call_deferred()


func configurar(_ruta_inicio: String = "") -> void:
	# Compatible con el reloj, pero ya no usa la ruta del menu.
	pass


func _reintentar() -> void:
	if _cambiando:
		return

	_cambiando = true
	volver.disabled = true

	var arbol: SceneTree = get_tree()
	var estaba_pausado: bool = arbol.paused

	arbol.paused = false

	# Recarga toda la escena de Persecucion.
	var resultado: Error = arbol.reload_current_scene()

	if resultado != OK:
		arbol.paused = estaba_pausado
		_cambiando = false
		volver.disabled = false

		push_error(
			"No se pudo reiniciar Persecucion: "
			+ error_string(resultado)
		)


func _volver_al_inicio() -> void:
	# Compatible con una conexion anterior del boton.
	_reintentar()


func _buscar_boton() -> Button:
	var botones: Array[Node] = find_children(
		"*", "Button", true, false
	)

	return null if botones.is_empty() else botones[0] as Button


func _adaptar() -> void:
	var pantalla: Vector2 = get_viewport().get_visible_rect().size

	var factor: float = maxf(
		0.2,
		minf(pantalla.x / 1152.0, pantalla.y / 648.0)
	)

	pergamino.scale = Vector2.ONE * factor
	_centrar_pivote()


func _centrar_pivote() -> void:
	pergamino.pivot_offset = pergamino.size * 0.5
