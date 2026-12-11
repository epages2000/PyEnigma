extends CanvasLayer
## AUTOLOAD "QuestHUD": las misiones activas viven aquí, así que sobreviven
## a los cambios de escena (interior -> exterior, etc.).
##
## Project > Project Settings > Globals (Autoload):
##   Path: res://ui/quest/quest_hud.gd   |   Node Name: QuestHUD   |   Enable: ON

const QUEST_THEME := preload("res://ui/quest/quest_theme.tres")

var _active: Dictionary = {}   # id -> nodo de UI de la misión
var _done: Dictionary = {}     # id -> true (misiones terminadas)


func _ready() -> void:
	layer = 10   # igual que el canvas del NPC; ajústalo respecto a tu capa de fundido


func is_active(id: String) -> bool:
	return _active.has(id)


## true si la misión ya fue aceptada o completada (para que el NPC no la ofrezca de nuevo)
func is_known(id: String) -> bool:
	return _active.has(id) or _done.has(id)


func start_quest(id: String, scene: PackedScene) -> void:
	if is_known(id):
		return
	var ui := scene.instantiate()
	if ui is Control:
		ui.theme = QUEST_THEME
	add_child(ui)
	_active[id] = ui


func complete_quest(id: String) -> void:
	if _active.has(id):
		_active[id].queue_free()
		_active.erase(id)
	_done[id] = true
