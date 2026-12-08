extends Area2D

@export_file("*.tscn") var escena_destino: String
@export var marker_destino: String = ""
@export var duracion_fade := 0.15

func _ready() -> void:
	body_entered.connect(_on_body_entered)

func _on_body_entered(body: Node2D) -> void:
	if body.is_in_group("jugador") and not Transicion.en_transicion:
		Transicion.cambiar_escena(escena_destino, marker_destino, duracion_fade)
