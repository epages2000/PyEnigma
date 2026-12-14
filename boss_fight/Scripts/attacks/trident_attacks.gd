extends Node2D
## Manejador de ataques de tridentes (Godot 4). Se adjunta al nodo "attacks".
##
## Estructura (la que ya tienes):
##   attacks                 <- este script
##     lower_side            <- una "oleada" (cada hijo directo de attacks)
##       Trident6, ...       <- los tridentes, cada uno con su Area2D para hacer daño
##
## Los tiempos y combinaciones se editan en "Rounds" (Inspector):
##   Rounds[0] = combinación tras el 1.er clic, Rounds[1] = tras el 2.º, etc.
##   Cada Round tiene Steps; cada Step lanza una oleada con sus propios tiempos.

signal player_hit(damage: int)
signal wave_started(wave_name: StringName)
signal round_started(index: int)
signal round_finished(index: int)
signal attack_finished

@export_group("Turnos (combinaciones)")
@export var rounds: Array[AttackRound] = []
## Qué hacer cuando ya no quedan turnos definidos.
@export_enum("Repetir el último", "Volver al primero", "Aleatorio") var when_rounds_run_out: int = 0
## Siguiente turno que se jugará con start_next_round().
@export var round_index: int = 0

@export_group("Movimiento")
## Hacia dónde apunta la punta del tridente en su textura SIN rotar (la textura apunta ARRIBA).
@export var forward_local: Vector2 = Vector2.UP

@export_group("Tiempo de vida (despawn)")
## Segundos que el tridente se queda en pantalla al terminar su recorrido, antes de eliminarse.
## Clave = nombre de la oleada. Las que no estén aquí desaparecen al terminar (0 s).
## Mientras espera, su hitbox sigue activa (hace de obstáculo).
## Cámbialo por código: attacks.set_despawn_delay("sides", 3.0)
@export var despawn_delay_by_wave: Dictionary = {"sides": 2.0}

@export_group("Daño")
@export var damage: int = 5
## Segundos de invulnerabilidad tras un golpe (en Undertale, ~1 s).
@export var invincibility: float = 0
@export var player_group: StringName = &"jugador"

var running: bool = false

var _waves: Dictionary = {}        # nombre de oleada -> Array[CanvasItem]
var _start_pos: Dictionary = {}    # tridente -> posición global inicial
var _all_tridents: Array[CanvasItem] = []
var _in_use: Dictionary = {}       # tridente -> true mientras está en vuelo
var _damage_of: Dictionary = {}    # tridente -> daño del paso que lo lanzó
var _generation: int = 0           # sube al detener, para cancelar corutinas viejas
var _active: int = 0               # oleadas todavía en pantalla
var _invulnerable: bool = false


func _ready() -> void:
	for wave in get_children():
		var list: Array[CanvasItem] = []
		for t in wave.get_children():
			if t is CanvasItem:
				list.append(t)
				_all_tridents.append(t)
				_start_pos[t] = t.global_position
				t.visible = false
				var areas := _areas_of(t)
				if areas.is_empty():
					push_warning("%s no tiene Area2D: no hará daño." % t.name)
				for area in areas:
					area.monitoring = false
					area.body_entered.connect(_on_body_entered.bind(t))
		_waves[wave.name] = list


# ---------------------------------------------------------------- API pública

## Juega el turno que toca y avanza el contador. Llámalo en cada clic de botón.
func start_next_round() -> void:
	if running:
		return
	var i := round_index
	round_index += 1
	await start_round(i)


## Juega un turno concreto (0 = el primero).
func start_round(index: int) -> void:
	if running:
		return
	var rnd := _get_round(index)
	if rnd == null:
		return
	running = true
	var gen := _generation
	_active = 0
	round_started.emit(index)

	for step in rnd.steps:
		if step == null:
			continue
		if step.start_delay > 0.0:
			await _wait(step.start_delay)
			if gen != _generation:
				return
		if not _waves.has(_wave_key(step)):
			push_warning("No existe la oleada '%s'. Oleadas disponibles: %s" % [step.wave, _waves.keys()])
			continue
		wave_started.emit(_wave_key(step))
		if step.wait_for_end:
			await _play_step(step, gen)
			if gen != _generation:
				return
		else:
			_play_step(step, gen)   # sin await: se superpone con el siguiente paso
		if step.after_delay > 0.0:
			await _wait(step.after_delay)
			if gen != _generation:
				return

	# Esperar a las oleadas superpuestas que sigan en pantalla
	while _active > 0:
		await get_tree().process_frame
		if gen != _generation:
			return
	running = false
	round_finished.emit(index)
	attack_finished.emit()


## Cambia (en código) cuánto tarda en eliminarse un tridente de esa oleada tras su recorrido.
func set_despawn_delay(wave_name: String, seconds: float) -> void:
	despawn_delay_by_wave[wave_name] = maxf(seconds, 0.0)


func get_despawn_delay(wave_name: String) -> float:
	return float(despawn_delay_by_wave.get(wave_name, 0.0))


## Vuelve a empezar la progresión de turnos.
func reset_progress() -> void:
	round_index = 0


## Cancela todo y devuelve los tridentes a su sitio (úsalo, por ejemplo, al morir).
func stop_attack() -> void:
	_generation += 1
	running = false
	_active = 0
	for t in _all_tridents:
		_reset(t)


# ----------------------------------------------------------------- internos

func _get_round(index: int) -> AttackRound:
	if rounds.is_empty():
		# Sin turnos configurados: lanza todas las oleadas con tiempos por defecto.
		var r := AttackRound.new()
		for wave_name in _waves.keys():
			r.steps.append(AttackStep.make(wave_name))
		return r
	if index < rounds.size():
		return rounds[index]
	match when_rounds_run_out:
		0: return rounds[rounds.size() - 1]
		1: return rounds[index % rounds.size()]
		_: return rounds[randi() % rounds.size()]


func _play_step(step: AttackStep, gen: int) -> void:
	_active += 1
	var all: Array = _waves[_wave_key(step)]
	var list: Array = []
	if step.trident_indices.is_empty():
		list = all.duplicate()
	else:
		for i in step.trident_indices:
			if i >= 0 and i < all.size():
				list.append(all[i])
	match step.order:
		1: list.reverse()
		2: list.shuffle()

	for k in list.size():
		_launch_trident(list[k], k * step.stagger, step, gen)   # sin await: en paralelo

	var total := maxf(list.size() - 1, 0) * step.stagger \
		+ step.telegraph_time + step.travel_distance / maxf(step.speed, 1.0) \
		+ get_despawn_delay(_wave_name(step))
	await _wait(total + 0.05)
	if gen == _generation:
		_active -= 1


func _launch_trident(t: CanvasItem, delay: float, step: AttackStep, gen: int) -> void:
	if delay > 0.0:
		await _wait(delay)
		if gen != _generation:
			return
	if _in_use.get(t, false):
		push_warning("%s ya está en vuelo; se omite en '%s'." % [t.name, step.wave])
		return
	_in_use[t] = true
	_damage_of[t] = damage if step.damage < 0 else step.damage

	var start: Vector2 = _start_pos[t]
	var dir := t.get_global_transform().basis_xform(forward_local).normalized()

	# 1) Aviso: aparece con fundido y se echa hacia atrás
	t.global_position = start
	t.modulate.a = 0.0
	t.visible = true
	var tw := create_tween()
	tw.tween_property(t, "modulate:a", 1.0, step.telegraph_time * 0.4)
	tw.parallel().tween_property(t, "global_position", start - dir * step.windup_distance, step.telegraph_time)
	await tw.finished
	if gen != _generation:
		return

	# 2) Disparo: acelera hacia delante con la hitbox activa
	_set_hitbox(t, true)
	var tw2 := create_tween()
	tw2.tween_property(t, "global_position", start + dir * step.travel_distance,
			step.travel_distance / maxf(step.speed, 1.0)) \
		.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	await tw2.finished
	if gen != _generation:
		return

	# 3) Despawn: se queda un tiempo (según la oleada) y luego se elimina
	var linger := get_despawn_delay(_wave_name(step))
	if linger > 0.0:
		await _wait(linger)
		if gen != _generation:
			return
	_reset(t)


## Nombre de la oleada del paso, tolerante a espacios y a un "&" suelto.
func _wave_name(step: AttackStep) -> String:
	return String(step.wave).strip_edges().trim_prefix("&")


func _wave_key(step: AttackStep) -> StringName:
	return StringName(_wave_name(step))


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds).timeout


func _reset(t: CanvasItem) -> void:
	_set_hitbox(t, false)
	_in_use[t] = false
	t.visible = false
	t.modulate.a = 1.0
	if _start_pos.has(t):
		t.global_position = _start_pos[t]


func _set_hitbox(t: Node, on: bool) -> void:
	for area in _areas_of(t):
		area.set_deferred("monitoring", on)


func _areas_of(t: Node) -> Array[Area2D]:
	var result: Array[Area2D] = []
	if t is Area2D:
		result.append(t)
	for a in t.find_children("*", "Area2D", true, false):
		result.append(a as Area2D)
	return result


func _on_body_entered(body: Node, t: CanvasItem) -> void:
	if _invulnerable:
		return
	if not (body.is_in_group(player_group) or body.name == &"Heart"):
		return
	_invulnerable = true
	player_hit.emit(_damage_of.get(t, damage))
	await get_tree().create_timer(invincibility).timeout
	_invulnerable = false
