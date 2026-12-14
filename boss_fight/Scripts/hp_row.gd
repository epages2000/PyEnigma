extends HBoxContainer
## Fila de vida estilo Undertale. Se pone en el HBoxContainer y controla a sus hijos:
##   NameLabel (Label)       -> nombre, ej. "Cantuña - El valiente" (lo editas tú en el Inspector)
##   HPTag     (Label)       -> texto "HP"
##   HPBar     (ProgressBar) -> la barra (se estiliza sola: amarillo sobre rojo)
##   HPLabel   (Label)       -> "92 / 92"

signal hp_changed(new_hp: int)
signal died

@export var max_hp: int = 92
@export var hp: int = 92
## Píxeles de ancho por cada punto de vida máxima (la barra crece con la vida máxima).
@export var pixels_per_hp: float = 1.0
@export var bar_height: int = 14
@export var color_hp := Color("ffff00")
@export var color_lost := Color("ff0000")

@onready var hp_bar: ProgressBar = $HPBar
@onready var hp_label: Label = $HPLabel


func _ready() -> void:
	hp = clampi(hp, 0, max_hp)

	var bg := StyleBoxFlat.new()
	bg.bg_color = color_lost
	var fill := StyleBoxFlat.new()
	fill.bg_color = color_hp
	hp_bar.add_theme_stylebox_override("background", bg)
	hp_bar.add_theme_stylebox_override("fill", fill)

	hp_bar.show_percentage = false
	hp_bar.min_value = 0
	hp_bar.step = 1
	hp_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_refresh()


func set_stats(new_max_hp: int, new_hp: int) -> void:
	max_hp = maxi(new_max_hp, 1)
	hp = clampi(new_hp, 0, max_hp)
	_refresh()


func take_damage(amount: int) -> void:
	_set_hp(hp - amount)


func heal(amount: int) -> void:
	_set_hp(hp + amount)


func _set_hp(value: int) -> void:
	var old := hp
	hp = clampi(value, 0, max_hp)
	_refresh()
	if hp != old:
		hp_changed.emit(hp)
	if hp == 0 and old > 0:
		died.emit()


func _refresh() -> void:
	hp_bar.max_value = max_hp
	hp_bar.value = hp  # cae de golpe, sin animación, como en Undertale
	hp_bar.custom_minimum_size = Vector2(roundf(max_hp * pixels_per_hp), bar_height)
	hp_label.text = "%d / %d" % [hp, max_hp]
