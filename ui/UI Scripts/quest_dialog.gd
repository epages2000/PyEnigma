extends Control
## Cuadro de diálogo de misión (abajo de la pantalla) con el tema de misiones.
## Compatible con el NPC existente: emite op1 (aceptar) y op2 ("...").

signal op1   # botón de aceptar ("Acepto el trabajo!")
signal op2   # botón "..."

@export var speaker_name: String = "Maestro constructor"   # vacío = sin banner
@export_multiline var message: String = "Necesito un constructor para la Iglesia de San Francisco! El más hábil de los trabajadores!\nSólo por recomendación del dueño del taller te permitiré intentarlo..."
@export var accept_text: String = "Acepto el trabajo!"
@export var more_text: String = "..."
@export var chars_per_second: float = 45.0   # efecto máquina de escribir (0 = instantáneo)
@export var grab_focus_on_open: bool = true

@onready var speaker: Label = %Speaker
@onready var text_label: RichTextLabel = %Text
@onready var accept_button: Button = %AcceptButton
@onready var more_button: Button = %MoreButton

var _tween: Tween


func _ready() -> void:
	accept_button.pressed.connect(func(): op1.emit())
	more_button.pressed.connect(func(): op2.emit())
	# El NPC quita y vuelve a poner el canvas: reiniciamos el texto cada vez que entra al árbol.
	tree_entered.connect(_start)
	_start()


## Opcional: cambiar el contenido por código.
func open(npc_name: String, new_message: String, new_accept_text: String = "") -> void:
	speaker_name = npc_name
	message = new_message
	if new_accept_text != "":
		accept_text = new_accept_text
	_start()


func _start() -> void:
	speaker.text = speaker_name
	speaker.visible = speaker_name != ""
	accept_button.text = accept_text
	more_button.text = more_text
	text_label.text = message
	if _tween:
		_tween.kill()
	if chars_per_second > 0.0:
		text_label.visible_ratio = 0.0
		_tween = create_tween()
		_tween.tween_property(text_label, "visible_ratio", 1.0, maxf(message.length() / chars_per_second, 0.05))
	else:
		text_label.visible_ratio = 1.0
	if grab_focus_on_open:
		accept_button.grab_focus.call_deferred()
