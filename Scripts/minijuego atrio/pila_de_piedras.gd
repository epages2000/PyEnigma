extends Area2D

@export var piedra_cargada: Sprite2D
@export var colision_bloque: CollisionShape2D
@export var hueco: Area2D
@export var Presionar_: CanvasLayer
@export var cinematica_diablo: Node2D

var jugador_cerca: bool = false
var cerca_del_hueco: bool = false
var hueco_construido: bool = false
var tiene_piedra: bool = false
var count: int = 0
var _minijuego_terminado: bool = false

@onready var panel: Panel = $Panel
var night_counter: int = 0

func animar_alpha_fondo(nuevo_alpha_255: int, duracion: float = 1.0) -> void:
	var p := get_node_or_null("Panel") as Panel
	if p == null:
		return

	var estilo := p.get_theme_stylebox("panel") as StyleBoxFlat
	if estilo:
		var tween := create_tween()
		tween.tween_property(estilo, "bg_color:a8", nuevo_alpha_255, duracion)

func _ready() -> void:
	body_entered.connect(_cuando_entra)
	body_exited.connect(_cuando_sale)

	piedra_cargada.hide()

	if cinematica_diablo == null:
		push_error("Asigna CinematicaDiablo en el Inspector del nodo de las piedras.")


func _cuando_entra(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		jugador_cerca = true


func _cuando_sale(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		jugador_cerca = false


func _input(event: InputEvent) -> void:
	if _minijuego_terminado:
		return

	if event is InputEventKey:
		if event.pressed and not event.echo and event.keycode == KEY_E:
			if tiene_piedra:
				colocar_piedra()
			elif jugador_cerca:
				tiene_piedra = true
				piedra_cargada.show()


func _entra_al_hueco(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		cerca_del_hueco = true


func _sale_del_hueco(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		cerca_del_hueco = false


func colocar_piedra() -> void:
	if _minijuego_terminado or not tiene_piedra:
		return

	var jugador: Node2D = piedra_cargada.get_parent() as Node2D
	var elegido: HuecoConstruible = null
	var distancia_menor: float = INF

	for nodo in get_tree().get_nodes_in_group("huecos"):
		var candidato: HuecoConstruible = nodo as HuecoConstruible

		if candidato != null and candidato.puede_construir(jugador):
			var distancia: float = jugador.global_position.distance_to(
				candidato.global_position
			)

			if distancia < distancia_menor:
				distancia_menor = distancia
				elegido = candidato

	if elegido == null:
		return

	elegido.construir()
	tiene_piedra = false
	piedra_cargada.hide()

	# Una piedra colocada equivale a un punto.
	count += 1
	# Se hace más oscuro
	night_counter += 38
	animar_alpha_fondo(night_counter, 1)
	
	
	if count >= 5:
		_minijuego_terminado = true
	
		var dialog_label := Presionar_.find_child("Dialog", true, false) as Label
		if dialog_label:
			dialog_label.text = "Te das cuenta que no vas a terminar... Negociar con el diablo se vuelve tú única opción"
		

		if cinematica_diablo == null:
			push_error("Falta asignar CinematicaDiablo en el Inspector de las piedras.")
			return
		
		await cinematica_diablo.call("iniciar", jugador as CharacterBody2D)
