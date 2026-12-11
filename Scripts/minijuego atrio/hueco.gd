class_name HuecoConstruible
extends Node2D

@export var colision_bloque: CollisionShape2D

var construido: bool = false

func _ready() -> void:
	add_to_group("huecos")

func puede_construir(jugador: Node2D) -> bool:
	return not construido and $Area2D.overlaps_body(jugador)

func construir() -> void:
	construido = true
	$Marca.hide()
	$PiedraColocada.show()
	colision_bloque.set_deferred("disabled", false)
