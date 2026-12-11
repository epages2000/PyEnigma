extends Node2D

@export var velocidad: float = 85.0

@onready var jugador: CharacterBody2D = $Jugador
@onready var animacion_prota: AnimatedSprite2D = $Jugador/AnimatedSprite2D
@onready var companero1: AnimatedSprite2D = $Companero1
@onready var companero2: AnimatedSprite2D = $Companero2

var comenzo: bool = false


func _ready() -> void:
	animacion_prota.play("idle")

	companero1.hide()
	companero2.hide()

	companero1.position.x = jugador.position.x - 42.0
	companero2.position.x = jugador.position.x - 84.0


func _physics_process(_delta: float) -> void:
	var caminar: bool = Input.is_physical_key_pressed(KEY_RIGHT)

	if caminar and not comenzo:
		comenzo = true
		companero1.show()
		companero2.show()

	jugador.velocity = Vector2(velocidad if caminar else 0.0, 0.0)
	jugador.move_and_slide()

	var animacion: String = "walk" if caminar else "idle"
	animacion_prota.play(animacion)

	if comenzo:
		companero1.position.x = jugador.position.x - 42.0
		companero2.position.x = jugador.position.x - 84.0

		companero1.play(animacion)
		companero2.play(animacion)
