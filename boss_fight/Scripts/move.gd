extends CharacterBody2D

const SPEED := 500.0
@onready var sprite: Sprite2D = $Sprite2D

var on_fight: bool = false

func _ready() -> void:
	sprite.offset = Vector2(0, 0)  # los pies quedan en el origen del nodo

func _physics_process(_delta: float) -> void:
	if on_fight == true:
		self.visible = true
		var input := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
		velocity = input * SPEED
		move_and_slide()


func _on_boss_ui_fight() -> void:
	on_fight = true
