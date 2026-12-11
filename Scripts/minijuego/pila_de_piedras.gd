extends Area2D

@export var piedra_cargada: Sprite2D
@export var cinematica_diablo: Node

@export var colision_bloque: CollisionShape2D
@export var hueco: Area2D

var jugador_cerca: bool = false
var cerca_del_hueco: bool = false
var hueco_construido: bool = false

var tiene_piedra: bool = false
var construccion_finalizada: bool = false


func _ready() -> void:
	body_entered.connect(_cuando_entra)
	body_exited.connect(_cuando_sale)

	if piedra_cargada != null:
		piedra_cargada.hide()
	else:
		push_error("Asigna Piedra Cargada en la pila de piedras.")


func _cuando_entra(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		jugador_cerca = true


func _cuando_sale(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		jugador_cerca = false


func _entra_al_hueco(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		cerca_del_hueco = true


func _sale_del_hueco(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		cerca_del_hueco = false


func _input(event: InputEvent) -> void:
	if construccion_finalizada or piedra_cargada == null:
		return

	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_E:
			if tiene_piedra:
				colocar_piedra()
			elif jugador_cerca:
				tiene_piedra = true
				piedra_cargada.show()


func colocar_piedra() -> void:
	if construccion_finalizada or piedra_cargada == null:
		return

	var jugador := piedra_cargada.get_parent() as CharacterBody2D

	if jugador == null:
		push_error(
            "PiedraCargada debe ser hija del CharacterBody2D de Cantuna."
		)
		return

	var elegido: HuecoConstruible = null
	var distancia_menor: float = INF

	# Buscar el hueco vacío más cercano.
	for nodo in get_tree().get_nodes_in_group("huecos"):
		var candidato := nodo as HuecoConstruible

		if candidato != null and candidato.puede_construir(jugador):
			var distancia := jugador.global_position.distance_to(
				candidato.global_position
			)

			if distancia < distancia_menor:
				distancia_menor = distancia
				elegido = candidato

	if elegido == null:
		print("Acércate a un hueco vacío.")
		return

	elegido.construir()
	tiene_piedra = false
	piedra_cargada.hide()

	# Revisar si todavía queda algún hueco sin construir.
	for nodo in get_tree().get_nodes_in_group("huecos"):
		var candidato := nodo as HuecoConstruible

		if candidato != null and not candidato.construido:
			return

	# Todos los huecos están construidos.
	construccion_finalizada = true
	set_process_input(false)

	if cinematica_diablo == null or not cinematica_diablo.has_method("iniciar"):
		push_error(
            "Asigna el nodo CinematicaDiablo en el Inspector de la pila."
		)
		return

	cinematica_diablo.call_deferred("iniciar", jugador)
