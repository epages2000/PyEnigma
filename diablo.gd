extends CharacterBody2D

@export var velocidad: float = 150.0

@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D

var mirando: String = "down"

const CAMINAR = {
	"down": "walk_down",
	"up": "walk_up",
	"left_down": "walk_left_down",
	"left_up": "walk_left_up_1",
	"right_down": "wal_right_down",
	"right_up": "walk_right_up"
}


func _ready() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	sprite.play("idle_down")


func _physics_process(_delta: float) -> void:
	# Leer las flechas del teclado.
	var direccion := Input.get_vector(
		"ui_left", "ui_right", "ui_up", "ui_down"
	)

	# Mover al personaje respetando las colisiones.
	velocity = direccion * velocidad
	move_and_slide()

	# Si está quieto, conservar la última orientación.
	if direccion == Vector2.ZERO:
		sprite.play("idle_" + mirando)
		return

	# Elegir hacia dónde mira.
	if direccion.x < 0:
		if direccion.y < 0:
			mirando = "left_up"
		else:
			mirando = "left_down"

	elif direccion.x > 0:
		if direccion.y < 0:
			mirando = "right_up"
		else:
			mirando = "right_down"

	elif direccion.y < 0:
		mirando = "up"

	else:
		mirando = "down"

	# Reproducir la animación de caminar.
	sprite.play(CAMINAR[mirando])
