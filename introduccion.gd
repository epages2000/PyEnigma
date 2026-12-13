extends Node2D

@export var velocidad: float = 85.0
@export var distancia_al_prota: float = 55.0
@export var distancia_entre_companeros: float = 32.0
@export var velocidad_entrada: float = 420.0

@onready var jugador: CharacterBody2D = $Jugador
@onready var animacion: AnimatedSprite2D = $Jugador/AnimatedSprite2D
@onready var camara: Camera2D = $Camera2D
@onready var companero1: AnimatedSprite2D = $Companero1
@onready var companero2: AnimatedSprite2D = $Companero2

var comenzo: bool = false


func _ready() -> void:
	animacion.play("idle")
	camara.position = Vector2(320.0, 180.0)

	for companero in [companero1, companero2]:
		companero.global_scale = animacion.global_scale
		companero.hide()


func _physics_process(delta: float) -> void:
	var caminar: bool = Input.is_physical_key_pressed(KEY_RIGHT)

	jugador.velocity = Vector2(
		velocidad if caminar else 0.0,
		0.0
	)
	jugador.move_and_slide()

	animacion.play("walk" if caminar else "idle")

	if caminar and not comenzo:
		comenzo = true
		_iniciar_companeros()

	if comenzo:
		_mover_companero(companero1, distancia_al_prota, delta)
		_mover_companero(
			companero2,
			distancia_al_prota + distancia_entre_companeros,
			delta
		)

	camara.position.x = clampf(
		jugador.position.x + 140.0,
		320.0,
		2240.0
	)


func _iniciar_companeros() -> void:
	var borde_izquierdo: float = (
		camara.get_screen_center_position().x
		- get_viewport_rect().size.x / (2.0 * camara.zoom.x)
	)

	companero1.global_position = Vector2(
		borde_izquierdo - 35.0,
		animacion.global_position.y
	)
	companero2.global_position = (
		companero1.global_position
		- Vector2(distancia_entre_companeros, 0.0)
	)

	companero1.show()
	companero2.show()


func _mover_companero(
	companero: AnimatedSprite2D,
	distancia: float,
	delta: float
) -> void:
	var x_anterior: float = companero.global_position.x
	var objetivo: float = animacion.global_position.x - distancia

	var nueva_x: float = move_toward(
		x_anterior,
		objetivo,
		velocidad_entrada * delta
	)

	companero.global_position = Vector2(
		nueva_x,
		animacion.global_position.y
	)

	var moviendose: bool = absf(nueva_x - x_anterior) > 0.001
	companero.play("walk" if moviendose else "idle")
