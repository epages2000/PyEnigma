extends Node2D


func _ready() -> void:
	$Cantuna.global_position = $InicioPersecucion.global_position
	$Cantuna.velocity = Vector2.ZERO
	$Cantuna/Camera2D.reset_smoothing()
