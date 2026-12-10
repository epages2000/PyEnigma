from pathlib import Path
import json
import math
import zipfile

import numpy as np
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'diablo_idle_partes_32x32' / 'frames'
OUT = ROOT / 'diablo_giro_cetro_32x32'
for part in ['frames/personaje', 'frames/cetro']:
    (OUT / part).mkdir(parents=True, exist_ok=True)
IDLE_IMAGES = [Image.open(SOURCE / f'idle_{i:02d}.png') for i in range(8)]
IDLES = [np.array(im) for im in IDLE_IMAGES]
PALETTE = IDLE_IMAGES[0].getpalette()
Y, X = np.indices((32, 32))
BG = (115, 127, 122)
OFFSET = (8, 0)
FRAME_COUNT = 32
STEPS_PER_TURN = 16
# Two turns: a brief acceleration, followed by a fast fully charged turn.
DURATIONS = [40] * 4 + [30] * 8 + [20] * 20
CHARGE = [min(1.0, 0.25 + i / 16) for i in range(FRAME_COUNT)]
# The original full-sized staff gets its own native 32px layer, rather than
# being shortened to fit its circular path inside the character's canvas.
WRIST_X = [0, 0, 1, 1, 1, 1, 0, 0, -1, -1, -1, -1, 0, 0, 0, 0]
WRIST_Y = [0, -1, -1, -1, 0, 1, 1, 1, 0, -1, -1, 0, 1, 1, 1, 0]


def indexed(array=None, size=(32, 32)):
    im = Image.fromarray(array.astype(np.uint8), 'P') if array is not None else Image.new('P', size)
    im.putpalette(PALETTE)
    im.info['transparency'] = 0
    return im


def merge(dst, src, dx=0, dy=0):
    a, b = np.array(dst), np.array(src)
    sy, sx = np.where(b > 0)
    tx, ty = sx + dx, sy + dy
    assert np.all((tx >= 0) & (tx < a.shape[1]) & (ty >= 0) & (ty < a.shape[0]))
    a[ty, tx] = b[sy, sx]
    return indexed(a)


def grip(i):
    phase = i % STEPS_PER_TURN
    return 25 + WRIST_X[phase], 17 + WRIST_Y[phase]


def make_body(i):
    # Retain the accepted head, muscles, free hand, cape and tail animation.
    src = IDLES[i // 4]
    a = src.copy()
    a[:, 24:] = 0
    a[(X >= 23) & (Y < 15)] = 0
    a[15:22, 22:24] = 0
    im = indexed(a)
    d = ImageDraw.Draw(im)
    hand = grip(i)
    shoulder = (21, 16)
    elbow = (23, 19 + (1 if WRIST_Y[i % STEPS_PER_TURN] > 0 else 0))
    d.line([shoulder, elbow], fill=1, width=5)
    d.line([shoulder, elbow], fill=5, width=3)
    d.line([elbow, hand], fill=1, width=4)
    d.line([elbow, hand], fill=4, width=2)
    d.point((20, 17), fill=6)
    d.point((23, elbow[1] + 1), fill=3)
    # A quarter-turn of the fingers follows the wrist; every cell stays solid.
    fingers = np.array([[5, 5, 17], [5, 3, 1], [3, 5, 17]], dtype=np.uint8)
    quarter = ((i + 2) // 4) % 4
    fingers = np.rot90(fingers, -quarter)
    a = np.array(im)
    hx, hy = hand
    a[hy - 1:hy + 2, hx - 1:hx + 2] = fingers
    face = (Y <= 14) & (X <= 22)
    assert np.sum(a[face] == 18) == 1
    return a


FIRE = {
    5: ['..O..', 'O.Y.O', 'O.Y.O', '.YYY.', '..Y..'],
    6: ['..O..', '..O..', 'O.Y.O', 'O.Y.O', '.YYY.', '..Y..'],
    7: ['...O...', '..OO...', 'O..Y..O', 'OO.Y.OO', '.O.Y.O.', '..YYY..', '...Y...'],
}


def make_staff(i, body):
    angle = math.tau * (i % STEPS_PER_TURN) / STEPS_PER_TURN
    u = np.array([math.sin(angle), -math.cos(angle)])
    across = np.array([math.cos(angle), math.sin(angle)])
    hand = np.array(grip(i))
    pivot = hand - np.array(OFFSET)
    head = np.rint(pivot + 6 * u).astype(int)
    butt = np.rint(pivot - 11 * u).astype(int)
    im = indexed()
    d = ImageDraw.Draw(im)
    # Short solid-colour traces trail the head, with no blur or alpha fades.
    strength = CHARGE[i]
    lag_count = round(4 + 8 * strength)
    for age in range(lag_count):
        lag = 12 + 13 * age
        a0 = angle - math.radians(lag)
        a1 = angle - math.radians(lag + 7 + 2 * strength)
        radius = 9.5 + strength
        p0 = np.rint(pivot + radius * np.array([math.sin(a0), -math.cos(a0)])).astype(int)
        p1 = np.rint(pivot + radius * np.array([math.sin(a1), -math.cos(a1)])).astype(int)
        color = 19 if age < 2 else (20 if age < lag_count - 3 else 21)
        d.line([tuple(p0), tuple(p1)], fill=color, width=1)
    if strength >= 0.7:
        # Small outer sparks reinforce the charge, using the existing palette.
        for lag in [25, 84, 137]:
            phi = angle - math.radians(lag)
            pos = np.rint(pivot + 11.5 * np.array([math.sin(phi), -math.cos(phi)])).astype(int)
            d.point(tuple(pos), fill=20 if lag < 100 else 21)
    # Rasterize every angle directly on the native grid, with a fixed 17px shaft.
    d.line([tuple(butt), tuple(head)], fill=1, width=3)
    d.line([tuple(butt), tuple(head)], fill=13, width=1)
    height = 5 if strength < 0.5 else (6 if strength < 0.85 or i % 4 < 2 else 7)
    fire = FIRE[height]
    for row, line in enumerate(fire):
        for col, value in enumerate(line):
            if value == '.':
                continue
            forward = len(fire) - row - 1
            side = col - len(line) // 2
            pos = np.rint(head + forward * u + side * across).astype(int)
            assert 1 <= pos[0] <= 30 and 1 <= pos[1] <= 30, (i, pos)
            d.point(tuple(pos), fill=18 if value == 'Y' else 20)
    raw = np.array(im)
    # The head and fingers sit in front of the rotating pole when it passes
    # them. Bake the overlap mask into the staff layer for a two-layer import.
    staff = raw.copy()
    hx, hy = grip(i)
    for ly, lx in zip(*np.where(staff > 0)):
        gx, gy = lx + OFFSET[0], ly + OFFSET[1]
        if gx >= 32:
            continue
        protected_head = gx <= 22 and gy <= 14 and body[gy, gx] > 0
        protected_hand = hx - 1 <= gx <= hx + 1 and hy - 1 <= gy <= hy + 1
        if protected_head or protected_hand:
            staff[ly, lx] = 0
    assert not np.any(raw[0]) and not np.any(raw[-1])
    assert not np.any(raw[:, 0]) and not np.any(raw[:, -1])
    record = {
        'angle_degrees': round(math.degrees(angle), 1),
        'grip_character_xy': hand.tolist(),
        'head_staff_layer_xy': head.tolist(),
        'butt_staff_layer_xy': butt.tolist(),
        'shaft_length_pixels': round(float(np.linalg.norm(head - butt)), 2),
        'charge_strength': strength,
        'duration_ms': DURATIONS[i],
    }
    return staff, record


bodies = [make_body(i) for i in range(FRAME_COUNT)]
weapons, poses = [], []
for i, body in enumerate(bodies):
    staff, record = make_staff(i, body)
    weapons.append(staff)
    poses.append(record)


def export_layer(frames, name, subdir, destination=OUT):
    rows = math.ceil(len(frames) / 4)
    array = np.zeros((rows * 32, 128), np.uint8)
    for i, frame in enumerate(frames):
        row, col = divmod(i, 4)
        array[row * 32:(row + 1) * 32, col * 32:(col + 1) * 32] = frame
        (destination / subdir).mkdir(parents=True, exist_ok=True)
        indexed(frame).save(destination / subdir / f'{name}_{i:02d}.png', transparency=0)
    sheet = indexed(array)
    sheet.save(destination / f'{name}_32x32.png', transparency=0)
    big = sheet.resize((1024, rows * 32 * 8), Image.Resampling.NEAREST)
    big.save(destination / f'{name}_vista_8x.png', transparency=0)
    rgba = np.array(sheet.convert('RGBA'))
    assert set(np.unique(rgba[:, :, 3])) <= {0, 255}
    assert np.array_equal(np.array(big.convert('RGBA')), rgba.repeat(8, 0).repeat(8, 1))


export_layer(bodies, 'diablo_giro_cetro', 'frames/personaje')
export_layer(weapons, 'cetro_giro', 'frames/cetro')
combined = []
for body, staff in zip(bodies, weapons):
    im = indexed(size=(40, 32))
    im = merge(im, body)
    im = merge(im, staff, *OFFSET)
    combined.append(im)

preview_palette = PALETTE.copy()
preview_palette[:3] = list(BG)
previews = []
for im in combined:
    p = im.resize((320, 256), Image.Resampling.NEAREST)
    p.putpalette(preview_palette)
    p.info.pop('transparency', None)
    previews.append(p)
previews[0].save(OUT / 'diablo_giro_cetro_animado_8x.gif', save_all=True,
                 append_images=previews[1:], duration=DURATIONS,
                 loop=0, disposal=2, background=0, optimize=False)

# Once charged, these two synchronized 16-frame sheets sustain the fast spin.
HOLD = OUT / 'carga_en_bucle'
export_layer(bodies[16:], 'diablo_cargado', 'frames/personaje', HOLD)
export_layer(weapons[16:], 'cetro_cargado', 'frames/cetro', HOLD)
previews[16].save(HOLD / 'carga_rapida_animada_8x.gif', save_all=True,
                  append_images=previews[17:], duration=[20] * 16,
                  loop=0, disposal=2, background=0, optimize=False)

metadata = {
    'animation': 'carga_de_ataque_giro_del_cetro', 'frame_width': 32, 'frame_height': 32,
    'frame_count': FRAME_COUNT, 'columns': 4, 'rows': 8, 'loop': False,
    'frame_order': 'left_to_right_top_to_bottom', 'frame_durations_ms': DURATIONS,
    'rotation_degrees_per_sequence': 720,
    'fully_charged_from_frame': 16, 'charged_turn_duration_ms': 320,
    'direction': 'clockwise', 'pixel_filter': 'nearest', 'eye_count': 1,
    'layers': [
        {'sheet': 'diablo_giro_cetro_32x32.png', 'offset': [0, 0]},
        {'sheet': 'cetro_giro_32x32.png', 'offset': list(OFFSET)},
    ],
    'preview_composite_size': [40, 32], 'preview_scale': 8,
    'preview_repeats_for_review': True,
    'sustain': {'directory': 'carga_en_bucle', 'frame_count': 16,
                'duration_ms': 20, 'loop': True, 'columns': 4, 'rows': 4,
                'layers': [
                    {'sheet': 'diablo_cargado_32x32.png', 'offset': [0, 0]},
                    {'sheet': 'cetro_cargado_32x32.png', 'offset': list(OFFSET)},
                ]},
    'poses': poses,
}
(OUT / 'sprite.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
(HOLD / 'sprite.json').write_text(json.dumps(metadata['sustain'], indent=2), encoding='utf-8')
(OUT / 'LEEME.txt').write_text(
    'DIABLO — CARGA RÁPIDA DE ATAQUE CON EL CETRO\n\n'
    '32 cuadros: dos vueltas completas, con aceleración y fuego creciente.\n'
    'El cuadro pasa de 40 ms a 30 ms y termina en 20 ms.\n'
    'Una vuelta cargada dura 320 ms; antes duraba 1280 ms.\n'
    'Reproducir la carga una vez. Para mantenerla, usar carga_en_bucle/:\n'
    '16 cuadros a 20 ms, con Loop activado. Termina al lanzar el ataque.\n'
    'No duplicar el primer cuadro al final.\n'
    'El brazo y la muñeca acompañan el giro; la capa y la cola siguen el idle.\n'
    'La llama crece y la estela se alarga conforme aumenta la carga.\n'
    'Todos los colores siguen siendo sólidos, sin difuminado.\n\n'
    'Cada cuadro de CADA CAPA mide exactamente 32×32 píxeles.\n'
    'Hojas principales: 4 columnas y 8 filas (128×256), con transparencia.\n'
    'Hojas de carga_en_bucle/: 4 columnas y 4 filas (128×128).\n'
    'Orden: izquierda a derecha, de arriba hacia abajo.\n\n'
    'diablo_giro_cetro_32x32.png: personaje.\n'
    'cetro_giro_32x32.png: cetro con su fuego y estela.\n'
    'Reproducir ambas hojas sincronizadas, con el cetro delante del personaje.\n'
    'Posición de la capa del cetro respecto al personaje: (8, 0).\n'
    'En Godot, ambas AnimatedSprite2D centradas; cetro como hijo en (8, 0).\n'
    'Filtro Nearest. Loop desactivado en la carga y activado en el bucle rápido.\n'
    'La capa del cetro ya respeta la superposición de la cabeza y los dedos.\n\n'
    'El GIF une las capas y las amplía 8× sin suavizado.\n'
    'frames/ incluye los PNG individuales. sprite.json contiene los detalles.\n', encoding='utf-8')

review_indices = [0, 4, 8, 12, 16, 20, 24, 28]
review = Image.new('RGB', (640, 256), BG)
for j, i in enumerate(review_indices):
    im = combined[i]
    row, col = divmod(j, 4)
    p = im.convert('RGBA').resize((160, 128), Image.Resampling.NEAREST)
    review.paste(p, (col * 160, row * 128), p)
review.save(ROOT / 'review_giro_cetro.png')

# Native raster, identity, full revolution and continuous loop checks.
assert all(a.shape == (32, 32) and a.dtype == np.uint8 for a in bodies + weapons)
assert all(set(np.unique(a)) <= set(range(23)) for a in bodies + weapons)
assert len({np.array(im).tobytes() for im in combined}) == FRAME_COUNT
assert [p['angle_degrees'] for p in poses] == [(i % 16) * 22.5 for i in range(FRAME_COUNT)]
assert all(16 <= p['shaft_length_pixels'] <= 18 for p in poses)
for i, body in enumerate(bodies):
    src = IDLES[i // 4]
    assert np.array_equal(body[:15, :23], src[:15, :23])
    assert np.array_equal(body[28:30, 13:24], src[28:30, 13:24])
    combined_a = np.array(combined[i])
    face = (Y <= 14) & (X <= 22) & (body > 0)
    assert np.array_equal(combined_a[:, :32][face], body[face])
gif = Image.open(OUT / 'diablo_giro_cetro_animado_8x.gif')
assert gif.n_frames == FRAME_COUNT and gif.size == (320, 256)
assert gif.info['loop'] == 0
assert sum(DURATIONS[16:]) == 320
assert DURATIONS[0] > DURATIONS[8] > DURATIONS[-1]
assert CHARGE[0] < CHARGE[16] == CHARGE[-1]

bundle = ROOT / 'diablo_giro_cetro_32x32_assets.zip'
with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_DEFLATED) as z:
    for path in sorted(OUT.rglob('*')):
        if path.is_file():
            z.write(path, path.relative_to(OUT))
    z.write(Path(__file__), 'fuentes/create_scepter_spin.py')
    for i in range(8):
        p = SOURCE / f'idle_{i:02d}.png'
        z.write(p, f'fuentes/diablo_idle_partes_32x32/frames/{p.name}')
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None

print(json.dumps({'frames': FRAME_COUNT, 'native_frame_size': [32, 32],
                  'sequence_revolution_degrees': 720, 'eye_count': 1,
                  'charged_turn_duration_ms': 320, 'previous_turn_duration_ms': 1280,
                  'charged_speed_multiplier': 4, 'charge_duration_ms': sum(DURATIONS),
                  'layers': 2, 'staff_offset': list(OFFSET),
                  'gif_frames': gif.n_frames, 'checks': 'passed',
                  'bundle': str(bundle)}, indent=2))
