extends CanvasLayer
## OK -> espera -> tres imágenes -> pantalla negra -> escena de destino.
## Añade este nodo como hermano de Contrato en la escena del atrio.

signal terminada
signal imagen_mostrada(numero: int)
signal pantalla_negra_iniciada

@export_group("Conectar con el contrato")
## Arrastra aquí el nodo Contrato de tu escena.
@export var contrato: Node
## Opcional: se busca automáticamente un botón llamado OK dentro de Contrato.
@export var boton_ok: BaseButton

@export_group("Tus tres imágenes, en orden")
@export var imagen_1: Texture2D
@export var imagen_2: Texture2D
@export var imagen_3: Texture2D

@export_group("Tiempos")
@export_range(0.0, 30.0, 0.1) var espera_tras_ok: float = 2.0
@export_range(0.1, 30.0, 0.1) var segundos_por_imagen: float = 3.0
@export_range(0.0, 2.0, 0.05) var duracion_fundido: float = 0.3

@export_group("Pantalla negra y transporte")
## Segundos de negro completo después de la tercera imagen, antes del transporte.
@export_range(0.0, 30.0, 0.1) var segundos_pantalla_negra: float = 1.5
## Arrastra aquí el archivo .tscn de la escena a la que quieres ir.
@export var escena_siguiente: PackedScene

var _pantalla: Control
var _imagen: TextureRect
var _arbol: SceneTree
var _iniciada: bool = false
var _vio_contrato: bool = false
var _tiempo_busqueda: float = 0.0
var _pausa_anterior: bool = false
var _guarda_pausa: bool = false
var _trasladando_capa: bool = false


func _ready() -> void:
	_arbol = get_tree()
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 100
	follow_viewport_enabled = false
	_crear_pantalla()
	hide()

	if contrato == null:
		contrato = get_parent().get_node_or_null("Contrato")
	if is_instance_valid(contrato):
		# El cierre también cubre contratos que aceptan con Enter sin usar Button.
		if contrato is CanvasLayer or contrato is CanvasItem:
			_vio_contrato = _contrato_visible()
			contrato.connect("visibility_changed", _al_cambiar_visibilidad)
		_buscar_boton_ok()
	if is_instance_valid(boton_ok):
		_conectar_boton(boton_ok)
	elif not is_instance_valid(contrato):
		push_warning("HistoriaConstruccion: asigna Contrato o Boton OK en el Inspector.")


func _process(delta: float) -> void:
	if _iniciada:
		return
	# Algunos contratos crean el botón únicamente al terminar su animación.
	_tiempo_busqueda += delta
	if _tiempo_busqueda >= 0.2:
		_tiempo_busqueda = 0.0
		_buscar_boton_ok()


func _buscar_boton_ok() -> void:
	if is_instance_valid(boton_ok):
		_conectar_boton(boton_ok)
		return
	if not is_instance_valid(contrato):
		return
	if contrato is BaseButton and _es_ok(contrato as BaseButton):
		_conectar_boton(contrato as BaseButton)
	for nodo in contrato.find_children("*", "BaseButton", true, false):
		var boton := nodo as BaseButton
		if _es_ok(boton):
			_conectar_boton(boton)


func _es_ok(boton: BaseButton) -> bool:
	var nombre := String(boton.name).to_lower().replace("_", "").replace(" ", "").replace("-", "")
	if nombre in ["ok", "botonok", "buttonok", "okbutton", "btnok"]:
		return true
	if boton is Button:
		var texto := (boton as Button).text.strip_edges().to_lower().replace("&", "")
		return texto in ["ok", "ok.", "ok!", "okay"]
	return false


func _conectar_boton(boton: BaseButton) -> void:
	if not boton.pressed.is_connected(iniciar):
		# Se deja terminar al código original que cierra el contrato.
		boton.pressed.connect(iniciar, CONNECT_DEFERRED)


func _contrato_visible() -> bool:
	if contrato is CanvasLayer:
		return (contrato as CanvasLayer).visible
	if contrato is CanvasItem:
		return (contrato as CanvasItem).is_visible_in_tree()
	return false


func _al_cambiar_visibilidad() -> void:
	if _iniciada:
		return
	if _contrato_visible():
		_vio_contrato = true
	elif _vio_contrato:
		iniciar.call_deferred()


## También puedes conectar aquí una señal de cierre propia del contrato.
func iniciar() -> void:
	if _iniciada or not is_inside_tree():
		return
	if imagen_1 == null or imagen_2 == null or imagen_3 == null:
		push_error("HistoriaConstruccion: asigna Imagen 1, Imagen 2 e Imagen 3 en el Inspector.")
		return
	if escena_siguiente == null:
		push_error("HistoriaConstruccion: arrastra la escena de destino a Escena Siguiente en el Inspector.")
		return
	_iniciada = true
	set_process(false)

	# Durante esta espera se ve el mapa y el contrato puede terminar de cerrarse.
	if espera_tras_ok > 0.0:
		await _esperar(espera_tras_ok)

	_pausa_anterior = _arbol.paused
	_guarda_pausa = true
	_arbol.paused = true
	show()
	_pantalla.show()
	_pantalla.modulate.a = 0.0
	_imagen.modulate.a = 1.0
	_imagen.texture = imagen_1
	imagen_mostrada.emit(1)
	await _fundir(_pantalla, 1.0)
	await _esperar(segundos_por_imagen)

	var restantes: Array[Texture2D] = [imagen_2, imagen_3]
	for indice in range(restantes.size()):
		await _fundir(_imagen, 0.0)
		_imagen.texture = restantes[indice]
		imagen_mostrada.emit(indice + 2)
		await _fundir(_imagen, 1.0)
		await _esperar(segundos_por_imagen)

	# Desaparece solamente la imagen: el fondo continúa negro y opaco.
	await _fundir(_imagen, 0.0)
	pantalla_negra_iniciada.emit()
	if segundos_pantalla_negra > 0.0:
		await _esperar(segundos_pantalla_negra)
	await _transportar()


func _transportar() -> void:
	# Mantener la capa fuera del atrio evita que se elimine al cambiar de escena.
	# Así la nueva escena se prepara cubierta por la misma pantalla negra.
	_trasladando_capa = true
	if _arbol.current_scene == self:
		_arbol.current_scene = null
	if get_parent() != _arbol.root:
		reparent(_arbol.root)
	_trasladando_capa = false

	var error := _arbol.change_scene_to_packed(escena_siguiente)
	if error == OK:
		await _arbol.scene_changed
		await _arbol.process_frame
	else:
		push_error("HistoriaConstruccion: no se pudo abrir Escena Siguiente. Código: " + str(error))

	# Retirar el negro solo cuando la escena de destino ya está preparada.
	await _fundir(_pantalla, 0.0)
	_pantalla.hide()
	hide()
	_restaurar_pausa()
	terminada.emit()
	queue_free()


func _esperar(segundos: float) -> void:
	# Sigue funcionando si el contrato ya había pausado el juego.
	await _arbol.create_timer(maxf(segundos, 0.0), true, false, true).timeout


func _fundir(elemento: CanvasItem, alfa: float) -> void:
	if duracion_fundido <= 0.0:
		elemento.modulate.a = alfa
		return
	var transicion := create_tween()
	transicion.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	transicion.set_ignore_time_scale(true)
	transicion.tween_property(elemento, "modulate:a", alfa, duracion_fundido)
	await transicion.finished


func _crear_pantalla() -> void:
	_pantalla = Control.new()
	_pantalla.name = "PantallaHistoria"
	add_child(_pantalla)
	_pantalla.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_pantalla.mouse_filter = Control.MOUSE_FILTER_STOP
	_pantalla.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_pantalla.gui_input.connect(_consumir_clic)

	var fondo := ColorRect.new()
	fondo.color = Color.BLACK
	fondo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pantalla.add_child(fondo)
	fondo.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	_imagen = TextureRect.new()
	_imagen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_imagen.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_imagen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pantalla.add_child(_imagen)
	_imagen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_pantalla.hide()


func _consumir_clic(_evento: InputEvent) -> void:
	_pantalla.accept_event()


func _input(_evento: InputEvent) -> void:
	if _guarda_pausa:
		get_viewport().set_input_as_handled()


func _restaurar_pausa() -> void:
	if _guarda_pausa and is_instance_valid(_arbol):
		_arbol.paused = _pausa_anterior
	_guarda_pausa = false


func _exit_tree() -> void:
	if not _trasladando_capa:
		_restaurar_pausa()
