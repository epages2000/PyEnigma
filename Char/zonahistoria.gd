extends Area2D

signal historia_terminada

@export var imagenes: Array[Texture2D] = []
@export var segundos_por_imagen: float = 4.0

@onready var historia: CanvasLayer = $Historia
@onready var imagen: TextureRect = $Historia/Imagen

var activada: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	historia.hide()
	body_entered.connect(_al_entrar)


func _al_entrar(cuerpo: Node2D) -> void:
	if activada or not cuerpo.is_in_group("jugador"):
		return

	if imagenes.size() != 4 or imagenes.has(null):
		push_error("Asigna las cuatro imágenes en ZonaHistoria.")
		return

	activada = true
	set_deferred("monitoring", false)

	var arbol := get_tree()
	var pausa_anterior := arbol.paused

	imagen.texture = imagenes[0]
	historia.show()
	arbol.paused = true

	for textura in imagenes:
		imagen.texture = textura
		await arbol.create_timer(segundos_por_imagen, true).timeout

	historia.hide()
	arbol.paused = pausa_anterior
	historia_terminada.emit()
