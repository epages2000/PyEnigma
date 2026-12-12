extends Node2D

@export var velocidad: float = 85.0

@onready var jugador: CharacterBody2D = $Jugador
@onready var animacion: AnimatedSprite2D = $Jugador/AnimatedSprite2D
@onready var camara: Camera2D = $Camera2D


func _ready() -> void:
	animacion.play("idle")
	camara.position = Vector2(320.0, 180.0)


func _physics_process(_delta: float) -> void:
	var caminar: bool = Input.is_physical_key_pressed(KEY_RIGHT)

	jugador.velocity = Vector2(
		velocidad if caminar else 0.0,
		0.0
	)
	jugador.move_and_slide()

	if caminar:
		animacion.play("walk")
	else:
		animacion.play("idle")

	camara.position.x = clampf(
		jugador.position.x + 140.0,
		320.0,
		2240.0
	)
