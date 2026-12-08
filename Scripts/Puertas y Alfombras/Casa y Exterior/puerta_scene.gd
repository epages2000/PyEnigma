extends StaticBody2D

signal puerta_abierta

@export var textura_abierta: Texture2D
@export var espera_apertura := 0.12
@export var duracion_fade := 0.15

@export_file("*.tscn") var escena_destino: String
@export var marker_destino: String = "SpawnInterior"

@export_group("Opciones de interior compartido")
@export var interior_compartido := false
@export var marker_regreso: String = ""

@onready var sprite: Sprite2D = $Sprite2D
@onready var zona: Area2D = $ZonaInteraccion

var jugador_cerca := false
var abierta := false

func _ready() -> void:
	zona.body_entered.connect(_on_body_entered)
	zona.body_exited.connect(_on_body_exited)

func _on_body_entered(body: Node2D) -> void:
	if body.is_in_group("jugador"):
		jugador_cerca = true

func _on_body_exited(body: Node2D) -> void:
	if body.is_in_group("jugador"):
		jugador_cerca = false

func _process(_delta: float) -> void:
	if jugador_cerca and not abierta and not Transicion.en_transicion and Input.is_action_pressed("ui_up"):
		abrir()

func abrir() -> void:
	abierta = true
	if textura_abierta:
		sprite.texture = textura_abierta
	puerta_abierta.emit()

	await get_tree().create_timer(espera_apertura).timeout

	if interior_compartido:
		Transicion.entrar_y_recordar(escena_destino, marker_destino, marker_regreso, duracion_fade)
	else:
		Transicion.cambiar_escena(escena_destino, marker_destino, duracion_fade)
