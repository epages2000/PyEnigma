extends Area2D

@export var escena_batalla: PackedScene
@export_range(0.05, 0.5, 0.01) var duracion_parpadeo: float = 0.14

var _activada: bool = false


func _ready() -> void:
	body_entered.connect(_intentar_entrar)


func _physics_process(_delta: float) -> void:
	if _activada or escena_batalla == null:
		return
	# También detecta a Cantuna si ya estaba cerca al terminar la cinemática.
	for cuerpo: Node2D in get_overlapping_bodies():
		_intentar_entrar(cuerpo)


func _intentar_entrar(cuerpo: Node2D) -> void:
	if _activada or escena_batalla == null:
		return
	if not cuerpo is CharacterBody2D or not _es_cantuna(cuerpo):
		return
	# La cinemática bloquea sus controles; esperamos a que se los devuelva.
	if not cuerpo.is_physics_processing() or not cuerpo.can_process():
		return
	_activada = true
	_entrar_a_batalla.call_deferred(cuerpo)


func _es_cantuna(cuerpo: Node2D) -> bool:
	if cuerpo.is_ancestor_of(self):
		return false
	var reloj: Node = get_tree().get_first_node_in_group("control_persecucion")
	if reloj != null:
		var jugador: CharacterBody2D = reloj.get("jugador") as CharacterBody2D
		if is_instance_valid(jugador):
			return cuerpo == jugador
	return str(cuerpo.name).to_lower() in ["cantuna", "cantuña"] or cuerpo.is_in_group("jugador")


func _entrar_a_batalla(jugador: CharacterBody2D) -> void:
	if not is_instance_valid(jugador) or escena_batalla == null:
		_activada = false
		return
	var arbol: SceneTree = get_tree()
	var destino: PackedScene = escena_batalla
	var estados: Array[bool] = [
		jugador.is_physics_processing(), jugador.is_processing(),
		jugador.is_processing_input(), jugador.is_processing_unhandled_input(),
		jugador.is_processing_unhandled_key_input()
	]
	jugador.velocity = Vector2.ZERO
	jugador.set_physics_process(false)
	jugador.set_process(false)
	jugador.set_process_input(false)
	jugador.set_process_unhandled_input(false)
	jugador.set_process_unhandled_key_input(false)

	var capa := CanvasLayer.new()
	capa.name = "ParpadeoBatalla"
	capa.layer = 1200
	add_child(capa)
	var negro := ColorRect.new()
	negro.name = "Negro"
	negro.color = Color.BLACK
	negro.mouse_filter = Control.MOUSE_FILTER_STOP
	capa.add_child(negro)
	negro.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for vuelta in range(2):
		negro.show()
		await arbol.create_timer(duracion_parpadeo).timeout
		negro.hide()
		await arbol.create_timer(duracion_parpadeo).timeout

	var resultado: Error = arbol.change_scene_to_packed(destino)
	if resultado != OK:
		capa.queue_free()
		if is_instance_valid(jugador):
			jugador.set_physics_process(estados[0])
			jugador.set_process(estados[1])
			jugador.set_process_input(estados[2])
			jugador.set_process_unhandled_input(estados[3])
			jugador.set_process_unhandled_key_input(estados[4])
		push_error("No se pudo abrir la escena asignada en Escena Batalla.")
