from pathlib import Path
import json
import math
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageSequence


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'diablo_idle_partes_32x32' / 'frames'
OUT = ROOT / 'diablo_ataque_32x32'
for sub in ('frames/personaje', 'frames/fuego'):
    (OUT / sub).mkdir(parents=True, exist_ok=True)
ORIGINAL = Image.open(SOURCE / 'idle_00.png')
BASE = np.array(ORIGINAL)
PALETTE = ORIGINAL.getpalette()
Y, X = np.indices((32, 32))
BG = (115, 127, 122)
FX_OFFSET = (24, 0)


def indexed(a=None, size=(32, 32)):
    img = Image.fromarray(a.astype(np.uint8), 'P') if a is not None else Image.new('P', size, 0)
    img.putpalette(PALETTE)
    img.info['transparency'] = 0
    return img


def overlay(dst, src, dx=0, dy=0, mask=None):
    a, b = np.array(dst), np.array(src)
    valid = b > 0 if mask is None else mask & (b > 0)
    sy, sx = np.where(valid)
    tx, ty = sx + dx, sy + dy
    assert np.all((tx >= 0) & (tx < a.shape[1]) & (ty >= 0) & (ty < a.shape[0])), (dx, dy)
    a[ty, tx] = b[sy, sx]
    return indexed(a)


def pixel_pattern(dst, lines, x, y, color_map):
    assert len(set(map(len, lines))) == 1
    d = ImageDraw.Draw(dst)
    for r, line in enumerate(lines):
        for c, v in enumerate(line):
            if v != '.':
                assert 0 <= x + c < dst.width and 0 <= y + r < dst.height
                d.point((x + c, y + r), fill=color_map[v])


LEAN = [0, -1, -1, -1, -1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0]
DROP = [0, 0, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0]
ANGLES = [0, 0, 20, 50, 80, 90, 90, 80, 55, 30, 10, 0, 0, 0, 0, 0]
GRIP = [(25, 18), (25, 18), (24, 18), (22, 19), (20, 20),
        (24, 19), (24, 19), (23, 19), (22, 19), (24, 18),
        (25, 18), (25, 18), (25, 18), (25, 18), (25, 18), (25, 18)]
ELBOW = [(23, 19), (23, 19), (22, 20), (22, 21), (22, 20),
         (23, 18), (23, 18), (23, 20), (22, 20), (23, 19),
         (23, 19), (23, 19), (23, 19), (23, 19), (23, 19), (23, 19)]
SUPPORT = [(11, 23), (11, 23), (14, 23), (16, 24), (15, 21),
           (19, 19), (19, 19), (18, 20), (17, 22), (14, 23),
           (12, 23), (11, 23), (11, 23), (11, 23), (11, 23), (11, 23)]
FLAME_HEIGHT = [5, 5, 6, 5, 5, 2, 2, 3, 4, 4, 5, 5, 5, 5, 5, 5]
TIMES = [100, 80, 80, 80, 100, 60, 60, 70, 80, 80, 80, 80, 80, 80, 80, 100]


def pose_body(i):
    body = BASE.copy()
    # Clear the old weapon, gripping hand and free forearm before redrawing.
    body[:, 24:] = 0
    body[15:22, 22:24] = 0
    body[(X >= 23) & (Y < 15)] = 0
    body[18:25, 9:15] = 0
    cape = (Y >= 18) & (Y <= 24) & (X >= 9) & (X <= 13) & np.isin(BASE, [1, 8, 9, 10, 11])
    body[cape] = BASE[cape]
    # Move native pixels by one cell; head, face and muscles retain their shape.
    img = indexed()
    upper = (Y < 22) & (body > 0)
    img = overlay(img, body, dx=LEAN[i], dy=DROP[i], mask=upper)
    img = overlay(img, body, mask=(Y >= 22))
    if 4 <= i <= 7:
        a = np.array(img)
        flutter = (X <= 8) & (Y >= 19) & (Y <= 25) & np.isin(a, [1, 8, 9, 10, 11]) & (a > 0)
        sy, sx = np.where(flutter)
        a[flutter] = 0
        a[sy, sx - 1] = np.array(img)[sy, sx]
        img = indexed(a)
    return img


def limb(img, shoulder, elbow, hand):
    d = ImageDraw.Draw(img)
    d.line([shoulder, elbow], fill=1, width=5)
    d.line([shoulder, elbow], fill=5, width=3)
    d.line([elbow, hand], fill=1, width=4)
    d.line([elbow, hand], fill=4, width=2)
    d.point((shoulder[0] - 1, shoulder[1] + 1), fill=6)
    d.point((elbow[0], elbow[1] + 1), fill=3)


def fist(img, pos):
    d = ImageDraw.Draw(img)
    hx, hy = pos
    d.rectangle((hx - 1, hy - 1, hx + 1, hy + 1), fill=1)
    d.rectangle((hx - 1, hy - 1, hx, hy + 1), fill=5)
    d.point((hx - 1, hy + 1), fill=3)
    d.point((hx + 1, hy - 1), fill=17)
    d.point((hx + 1, hy + 1), fill=17)


FIRE = {
    2: ['OYO', '.Y.'],
    3: ['.O.', 'OYO', '.Y.'],
    4: ['.O.', 'OYO', 'YYY', '.Y.'],
    5: ['..O..', 'O.Y.O', 'O.Y.O', '.YYY.', '..Y..'],
    6: ['..O..', '..O..', 'O.Y.O', 'O.Y.O', '.YYY.', '..Y..'],
}


def weapon_geometry(i):
    angle = math.radians(ANGLES[i])
    ux, uy = math.sin(angle), -math.cos(angle)
    hx, hy = GRIP[i]
    root = (round(hx + 6 * ux), round(hy + 6 * uy))
    butt = (round(hx - 11 * ux), round(hy - 11 * uy))
    return root, butt, (ux, uy), (math.cos(angle), math.sin(angle))


def draw_weapon(img, i):
    root, butt, u, cross = weapon_geometry(i)
    d = ImageDraw.Draw(img)
    d.line([butt, root], fill=1, width=3)
    d.line([butt, root], fill=13, width=1)
    template = FIRE[FLAME_HEIGHT[i]]
    width = len(template[0])
    for row, line in enumerate(template):
        for col, value in enumerate(line):
            if value == '.':
                continue
            up = len(template) - row - 1
            across = col - width // 2
            x = round(root[0] + up * u[0] + across * cross[0])
            y = round(root[1] + up * u[1] + across * cross[1])
            assert 0 <= x < 32 and 0 <= y < 32, (i, x, y, root)
            d.point((x, y), fill=18 if value == 'Y' else 20)
    return root, butt


def build_actor(i):
    if i == 0 or i >= 11:
        return BASE.copy()
    img = pose_body(i)
    # Supporting hand travels to the shaft, then the front grip drives it.
    sx, sy = (13 + LEAN[i], 16 + DROP[i])
    support = SUPPORT[i]
    elbow = (12 + LEAN[i], 20 + DROP[i]) if i < 4 else (14 + LEAN[i], 20 + DROP[i])
    limb(img, (sx, sy), elbow, support)
    limb(img, (21 + LEAN[i], 16 + DROP[i]), ELBOW[i], GRIP[i])
    # The shaft crosses in front of the forearms, with the fingers in front of
    # the shaft, so the thrust reads as a two-handed weapon attack.
    draw_weapon(img, i)
    fist(img, GRIP[i])
    fist(img, support)
    # Tail tip follows through by one cell during the lunge.
    if i in (5, 6, 7):
        a = np.array(img)
        tip = (X >= 4) & (X <= 9) & (Y >= 26) & (Y <= 29) & (a > 0)
        sy, sx = np.where(tip)
        a[tip] = 0
        a[sy - 1, sx] = np.array(img)[sy, sx]
        img = indexed(a)
    a = np.array(img)
    # The angled butt of the shaft passes behind the planted boots.
    boots = (Y >= 28) & (Y <= 29) & (X >= 13) & (X <= 23) & (BASE > 0)
    a[boots] = BASE[boots]
    assert a[11 + DROP[i], 18 + LEAN[i]] == 18
    return a


FIRE_COLORS = {'o': 20, 'y': 18, 'a': 19, 'r': 21}
BOLT_SMALL = [
    '..o....', '.o.y...', 'o.yyo..', 'oyyyyo.', '.oyyo..', '..oy...', '...o...',
]
BOLT = [
    '...rr......', '.....oo....', '..o...ao...', '...oo.yyo..', '.r..oayyo..',
    'rooayyyyo..', '.r..oayyo..', '...oo.yyo..', '..o...ao...', '.....oo....', '...rr......',
]


def build_projectile(i):
    img = indexed()
    d = ImageDraw.Draw(img)
    if i < 5 or i > 13:
        return np.array(img)
    cx = {5: 7, 6: 10, 7: 13, 8: 16, 9: 19, 10: 22, 11: 24, 12: 26, 13: 27}[i]
    cy = 19
    if i == 5:
        pixel_pattern(img, BOLT_SMALL, cx - 3, cy - 3, FIRE_COLORS)
    elif i <= 8:
        pixel_pattern(img, BOLT, cx - 5, cy - 5, FIRE_COLORS)
        # A few native sparks lag behind the advancing crescent.
        d = ImageDraw.Draw(img)
        for x, y in [(cx - 6, cy - 3 - i % 2), (cx - 5, cy + 4), (cx - 7, cy + 1)]:
            d.point((x, y), fill=20)
    elif i == 9:
        # The front remains curved as the solid center tears into embers.
        pts = [(cx - 2, 13), (cx + 1, 15), (cx + 2, 18), (cx + 2, 20), (cx + 1, 23), (cx - 2, 25)]
        d.line(pts, fill=20, width=1)
        for x, y in [(cx + 1, 16), (cx + 2, 19), (cx + 1, 22), (cx - 4, 17), (cx - 4, 22)]:
            d.point((x, y), fill=18)
        for x, y in [(cx - 5, 13), (cx - 7, 19), (cx - 5, 25), (cx - 2, 17), (cx - 2, 22)]:
            d.point((x, y), fill=20)
    elif i == 10:
        for x, y, c in [(cx, 13, 20), (cx + 2, 16, 20), (cx + 3, 19, 18),
                        (cx + 2, 22, 20), (cx, 25, 20), (cx - 4, 15, 21),
                        (cx - 2, 19, 20), (cx - 4, 24, 21), (cx - 6, 21, 20)]:
            d.point((x, y), fill=c)
    elif i == 11:
        for x, y in [(cx, 12), (cx + 3, 17), (cx + 3, 23), (cx - 1, 26), (cx - 5, 19)]:
            d.point((x, y), fill=20)
    elif i == 12:
        for x, y in [(cx + 2, 15), (cx + 2, 25), (cx - 4, 20)]:
            d.point((x, y), fill=21)
    else:
        d.point((cx, 23), fill=21)
    return np.array(img)


actors = [build_actor(i) for i in range(16)]
effects = [build_projectile(i) for i in range(16)]


def save_layer(frames, basename, frame_subdir):
    sheet_a = np.zeros((128, 128), np.uint8)
    for i, a in enumerate(frames):
        row, col = divmod(i, 4)
        sheet_a[row * 32:(row + 1) * 32, col * 32:(col + 1) * 32] = a
        indexed(a).save(OUT / frame_subdir / f'{basename}_{i:02d}.png', transparency=0)
    sheet = indexed(sheet_a)
    sheet.save(OUT / f'{basename}_32x32.png', transparency=0)
    large = sheet.resize((1024, 1024), Image.Resampling.NEAREST)
    large.save(OUT / f'{basename}_vista_8x.png', transparency=0)
    rgba = np.array(sheet.convert('RGBA'))
    assert set(np.unique(rgba[:, :, 3])) <= {0, 255}
    assert np.array_equal(np.array(large.convert('RGBA')), rgba.repeat(8, 0).repeat(8, 1))
    return sheet


actor_sheet = save_layer(actors, 'diablo_ataque', 'frames/personaje')
effect_sheet = save_layer(effects, 'fuego_ataque', 'frames/fuego')
combined = []
for body, fx in zip(actors, effects):
    img = indexed(size=(56, 32))
    img = overlay(img, body)
    img = overlay(img, fx, *FX_OFFSET)
    combined.append(img)

preview_palette = PALETTE.copy()
preview_palette[:3] = list(BG)
previews = []
for img in combined:
    large = img.resize((448, 256), Image.Resampling.NEAREST)
    large.putpalette(preview_palette)
    large.info.pop('transparency', None)
    previews.append(large)
display_times = TIMES.copy()
display_times[0] = 400
display_times[-1] = 900
previews[0].save(OUT / 'diablo_ataque_animado_8x.gif', save_all=True,
                 append_images=previews[1:], duration=display_times,
                 loop=0, disposal=2, background=0, optimize=False)

meta = {
    'animation': 'ataque_trinche_llamarada', 'direction': 'three_quarter_screen_right',
    'frame_width': 32, 'frame_height': 32, 'frame_count': 16,
    'columns': 4, 'rows': 4, 'loop': False,
    'frame_order': 'left_to_right_top_to_bottom', 'frame_durations_ms': TIMES,
    'stages': {'prepare': [1, 2, 3, 4], 'thrust': [5, 6],
               'recover': [7, 8, 9, 10, 11], 'projectile_dissolve': [9, 10, 11, 12, 13]},
    'projectile_spawn_frame': 5, 'melee_active_frames': [5, 6],
    'eye_count': 1, 'pixel_filter': 'nearest',
    'layers': [
        {'sheet': 'diablo_ataque_32x32.png', 'offset': [0, 0]},
        {'sheet': 'fuego_ataque_32x32.png', 'offset': list(FX_OFFSET)},
    ],
    'weapon_angles_degrees': ANGLES,
    'preview_composite_size': [56, 32], 'preview_scale': 8,
    'preview_repeats_with_pause': True,
}
(OUT / 'sprite.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
(OUT / 'LEEME.txt').write_text(
    'DIABLO — ATAQUE DE TRINCHE Y LLAMARADA\n\n'
    '16 cuadros por capa; cada cuadro mide exactamente 32×32 píxeles.\n'
    'Las dos hojas tienen 4 columnas y 4 filas (128×128).\n'
    'Orden: izquierda a derecha; de arriba hacia abajo.\n\n'
    '1. diablo_ataque_32x32.png: personaje y trinche.\n'
    '2. fuego_ataque_32x32.png: llamarada separada y sus partículas.\n'
    'Superponer las capas con el fuego 24 píxeles a la derecha del personaje.\n'
    'Reproducir ambas con los mismos números y tiempos de cuadro.\n'
    'Así el fuego puede avanzar y el personaje conserva sus 32×32 píxeles.\n\n'
    'En Godot, usar filtro Nearest. Si ambas AnimatedSprite2D están centradas,\n'
    'la capa de fuego se coloca en posición (24, 0) respecto al personaje.\n'
    'Desactivar Loop en ambas. La animación termina en el mismo idle inicial.\n'
    'El disparo comienza en el cuadro 05 (numeración desde cero).\n'
    'Tiempos y etapas en sprite.json.\n\n'
    'frames/personaje y frames/fuego: PNG individuales con transparencia.\n'
    'El GIF une ambas capas y las amplía 8×, sin suavizado.\n'
    'La vista GIF se repite con una pausa para revisarla.\n', encoding='utf-8')

# Inspect the action at four times native size without a transparent background.
review = Image.new('RGB', (56 * 4 * 4, 32 * 4 * 4), BG)
for i, img in enumerate(combined):
    row, col = divmod(i, 4)
    big = img.convert('RGBA').resize((224, 128), Image.Resampling.NEAREST)
    review.paste(big, (col * 224, row * 128), big)
review.save(ROOT / 'review_ataque.png')

# Verify the actual animation and native raster invariants.
assert np.array_equal(actors[0], BASE) and np.array_equal(actors[-1], BASE)
assert all(a.shape == (32, 32) and a.dtype == np.uint8 for a in actors + effects)
assert all(set(np.unique(a)) <= set(range(23)) for a in actors + effects)
boots = (Y >= 28) & (Y <= 29) & (X >= 13) & (X <= 23) & (BASE > 0)
assert all(np.array_equal(a[boots], BASE[boots]) for a in actors)
assert not any(np.any(a) for a in effects[:5])
assert not np.any(effects[-1])
assert not np.array_equal(actors[3], actors[5])
assert len({np.array(img).tobytes() for img in combined[:14]}) == 14
assert len({a.tobytes() for a in effects[5:14]}) == 9
fronts = [np.where(a > 0)[1].max() for a in effects[5:11]]
assert fronts == sorted(fronts), fronts
gif = Image.open(OUT / 'diablo_ataque_animado_8x.gif')
assert gif.size == (448, 256) and gif.n_frames >= 15

bundle = ROOT / 'diablo_ataque_32x32_assets.zip'
with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.rglob('*')):
        if p.is_file():
            z.write(p, p.relative_to(OUT))
    z.write(Path(__file__), 'fuentes/create_fire_attack.py')
    z.write(SOURCE / 'idle_00.png', 'fuentes/diablo_idle_partes_32x32/frames/idle_00.png')
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None

print(json.dumps({'character_frames': 16, 'fire_frames': 16, 'frame_size': [32, 32],
                  'sheet_size': [128, 128], 'one_visible_eye': True,
                  'projectile_spawn_frame': 5, 'fx_offset': list(FX_OFFSET),
                  'gif_frames': gif.n_frames, 'checks': 'passed', 'bundle': str(bundle)}, indent=2))
