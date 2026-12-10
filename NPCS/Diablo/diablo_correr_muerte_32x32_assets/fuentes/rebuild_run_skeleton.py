from pathlib import Path
import json
import math
import zipfile

import numpy as np
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parent
IDLE = ROOT / 'diablo_idle_partes_32x32' / 'frames'
SOURCE_IMAGES = [Image.open(IDLE / f'idle_{i:02d}.png') for i in range(8)]
BASE = np.array(SOURCE_IMAGES[0])
PAL = SOURCE_IMAGES[0].getpalette()
Y, X = np.indices((32, 32))
RUN = ROOT / 'diablo_correr_32x32'
DEATH = ROOT / 'diablo_muerte_32x32'
BG = (115, 127, 122)


def canvas(array=None):
    out = Image.fromarray(array.astype('uint8'), 'P') if array is not None else Image.new('P', (32, 32))
    out.putpalette(PAL)
    out.info['transparency'] = 0
    return out


def stamp(dst, src, dx=0, dy=0, mask=None):
    a, b = np.array(dst), np.array(src)
    mask = b > 0 if mask is None else mask & (b > 0)
    sy, sx = np.where(mask)
    tx, ty = sx + dx, sy + dy
    assert np.all((tx >= 0) & (tx < 32) & (ty >= 0) & (ty < 32)), (dx, dy)
    a[ty, tx] = b[sy, sx]
    return canvas(a)


def pattern(dst, lines, x, y, colors):
    assert len({len(line) for line in lines}) == 1
    d = ImageDraw.Draw(dst)
    for row, line in enumerate(lines):
        for col, key in enumerate(line):
            if key == '.':
                continue
            assert 0 <= x + col < 32 and 0 <= y + row < 32
            d.point((x + col, y + row), fill=colors[key])


def segment(dst, points, width, core, light=None):
    d = ImageDraw.Draw(dst)
    d.line(points, fill=1, width=width + 2)
    d.line(points, fill=core, width=width)
    if light is not None:
        d.line([(x, y - 1) for x, y in points[:-1]], fill=light, width=1)


def run_leg(dst, hip, knee, toe, near):
    # Same seven-pixel leg length as the approved idle. No scaling or rotation.
    d = ImageDraw.Draw(dst)
    segment(dst, [hip, knee], 3, 14 if near else 13)
    segment(dst, [knee, (toe[0], toe[1] - 1)], 2, 13 if near else 12)
    d.point((knee[0], knee[1] - 1), fill=15 if near else 14)
    fx, fy = toe
    d.rectangle((fx - 1, fy - 2, fx + 1, fy), fill=1)
    d.line([(fx - 1, fy - 1), (fx + 2, fy - 1)], fill=13 if near else 12, width=1)
    d.line([(fx - 1, fy), (fx + 2, fy)], fill=1, width=1)
    if near:
        d.point((fx, fy - 2), fill=14)


def tail(dst, phase, bob):
    d = ImageDraw.Draw(dst)
    wave = [0, 0, -1, -1, 0, 0, 1, 1][phase]
    points = [(15, 24 + bob), (12, 26 + bob), (9, 27 + bob), (6, 26 + bob + wave)]
    d.line(points, fill=1, width=3)
    d.line(points, fill=4, width=1)
    d.line([(8, 27 + bob), (6, 26 + bob + wave)], fill=5, width=1)
    d.polygon([(5, 26 + bob + wave), (7, 25 + bob + wave), (7, 28 + bob + wave)], fill=4)
    d.point((6, 26 + bob + wave), fill=5)


UPPER = BASE.copy()
UPPER[21:, :] = 0
UPPER[:, 23:] = 0
UPPER[14:, :10] = 0
UPPER[14:17, :12] = 0
UPPER[17:, :15] = 0
PELVIS = np.zeros_like(BASE)
PELVIS[21:24, 14:23] = BASE[21:24, 14:23]
CAPE_MASK = (Y >= 14) & (Y <= 26) & (X < 14) & np.isin(BASE, [1, 8, 9, 10, 11])
WEAPON_MASK = X >= 23

# A short eight-key cycle: reach, support, pass, lift. Opposite leg is four
# phases away; knees and boots are drawn at their real native sprite size.
KNEE = [(2, 3), (1, 3), (0, 3), (-1, 3), (-2, 2), (-1, 1), (1, 1), (2, 2)]
TOE = [(3, 7), (1, 7), (-1, 7), (-3, 6), (-3, 4), (-1, 3), (2, 4), (4, 5)]
BOB = [-1, 0, 0, -1, -1, 0, 0, -1]
HANDS = [(12, 21), (11, 22), (10, 23), (9, 23), (9, 22), (10, 21), (11, 20), (12, 20)]
run_frames = []
for i in range(8):
    bob = BOB[i]
    img = canvas()
    tail(img, i, bob)
    # Use the original cape pixels, with only the bottom fold moving one pixel.
    flap = [0, -1, -1, 0, 1, 1, 0, 0][i]
    img = stamp(img, BASE, dy=bob, mask=CAPE_MASK & (Y < 21))
    img = stamp(img, BASE, dx=flap, dy=bob, mask=CAPE_MASK & (Y >= 21))
    for near, phase, hx in [(False, (i + 4) % 8, 16), (True, i, 20)]:
        ky = KNEE[phase]
        fy = TOE[phase]
        # Ground contact stays at y=29 even as the pelvis compresses by 1 px.
        foot_y = 29 if phase in (0, 1, 2) else 22 + bob + fy[1]
        run_leg(img, (hx, 22 + bob), (hx + ky[0], 22 + bob + ky[1]),
                (hx + fy[0], foot_y), near)
    img = stamp(img, PELVIS, dy=bob)
    img = stamp(img, UPPER, dy=bob)
    # Keep the accepted grip, three-pronged flame and original weapon pixels.
    weapon_source = np.array(SOURCE_IMAGES[i])
    img = stamp(img, weapon_source, dy=bob, mask=WEAPON_MASK)
    hx, hy = HANDS[i]
    hy += bob
    elbow = (11 if hx >= 11 else 10, 19 + bob)
    segment(img, [(13, 16 + bob), elbow], 3, 5)
    segment(img, [elbow, (hx, hy)], 2, 4)
    d = ImageDraw.Draw(img)
    d.point((12, 17 + bob), fill=6)
    d.rectangle((hx - 1, hy - 1, hx + 1, hy + 1), fill=1)
    d.line([(hx - 1, hy - 1), (hx - 1, hy + 1)], fill=5)
    d.point((hx, hy), fill=4)
    d.point((hx + 1, hy - 1), fill=17)
    d.point((hx + 1, hy + 1), fill=17)
    frame = np.array(img)
    assert frame[11 + bob, 18] == 18
    run_frames.append(frame)


BONE = {'#': 1, 'A': 15, 'B': 16, 'C': 17}
SKULL = [
    '..####..',
    '.#CCCB#.',
    '#CCCCBB#',
    '#BBC##B#',
    '.#BBBC##',
    '.#B#B#..',
    '..#CC#..',
    '...##...',
]
RIBS = [
    '.CCCBCCC.',
    'C...B...C',
    '.CCCBCCC.',
    'B...B...B',
    '.BBBCBBB.',
    '..AABAA..',
    '...ABA...',
]
SMALL_RIBS = ['.CCBC.', 'C..B.C', '.BBCB.', '..ABA.']
PILE_SKULL = ['.#####..', '#CCCBB#.', '#CC##B##', '.#CBBC#.', '..B#B#..', '...##...']
HORNS = (Y <= 10) & (X <= 22) & np.isin(BASE, [1, 8, 9, 10, 11]) & (BASE > 0)


def bone_line(dst, points, highlight=True):
    d = ImageDraw.Draw(dst)
    d.line(points, fill=1, width=3)
    d.line(points, fill=16, width=1)
    if highlight:
        for x, y in (points[0], points[-1]):
            d.point((x, y), fill=17)


def skeleton_pose(pose=0):
    img = canvas()
    d = ImageDraw.Draw(img)
    if pose <= 2:
        drop = [0, 2, 6][pose]
        img = stamp(img, BASE, dy=drop, mask=HORNS)
        if pose == 0:
            bone_line(img, [(15, 22), (15, 25), (14, 28)])
            bone_line(img, [(20, 22), (22, 25), (22, 28)])
            bone_line(img, [(13, 16), (11, 19), (11, 23)])
            bone_line(img, [(21, 16), (23, 19), (25, 20)])
            pattern(img, RIBS, 13, 16, BONE)
            pattern(img, ['.CBCBC.', 'B..B..B', '.B...B.'], 14, 22, BONE)
            d = ImageDraw.Draw(img)
            d.line([(13, 28), (15, 28)], fill=16)
            d.line([(21, 28), (24, 28)], fill=16)
        elif pose == 1:
            bone_line(img, [(15, 24), (12, 26), (15, 28)])
            bone_line(img, [(20, 24), (23, 26), (22, 28)])
            bone_line(img, [(13, 19), (10, 22), (12, 26)])
            bone_line(img, [(21, 19), (24, 22), (24, 25)])
            pattern(img, RIBS[:5], 13, 19, BONE)
            pattern(img, ['.CBCBC.', 'B..B..B'], 14, 24, BONE)
            bone_line(img, [(18, 17), (18, 19)])
        else:
            bone_line(img, [(16, 26), (13, 28), (11, 28)])
            bone_line(img, [(20, 26), (24, 28), (27, 28)])
            bone_line(img, [(14, 23), (11, 25), (10, 28)])
            bone_line(img, [(21, 23), (24, 25), (25, 27)])
            pattern(img, SMALL_RIBS, 15, 23, BONE)
            bone_line(img, [(18, 21), (18, 23)])
        pattern(img, SKULL, 14, 8 + drop, BONE)
    elif pose == 3:
        # The skull sinks into the collapsing ribs; bones separate at joints.
        img = stamp(img, BASE, dy=11, mask=HORNS)
        bone_line(img, [(10, 28), (14, 27), (18, 28)])
        bone_line(img, [(21, 27), (24, 29), (27, 28)])
        bone_line(img, [(12, 26), (10, 27), (8, 28)])
        pattern(img, ['.C.C.C.', 'CBABABC', '.C.C.C.'], 12, 26, BONE)
        pattern(img, SKULL, 14, 19, BONE)
    else:
        # Hand-drawn resting pile; never rotate or squeeze the whole character.
        bone_line(img, [(7, 28), (11, 27), (14, 29)])
        bone_line(img, [(20, 29), (24, 28), (28, 29)])
        bone_line(img, [(10, 29), (12, 28), (15, 29)], False)
        pattern(img, ['.C.C.C.', 'CBABABC', '.C.C.C.'], 9, 26, BONE)
        d = ImageDraw.Draw(img)
        # Short curved horns attached to the skull remain recognizable.
        for pts in [[(14, 24), (12, 22), (12, 20), (13, 19)],
                    [(21, 24), (23, 22), (23, 20), (22, 19)]]:
            d.line(pts, fill=1, width=3)
            d.line(pts, fill=9, width=1)
            d.point(pts[1], fill=10)
        pattern(img, PILE_SKULL, 14, 23, BONE)
        img = stamp(canvas(), img, dy=-1)
    return img


FLAMES = [
    ['..o.', '..y.', '.oyo', '.yyo', 'oyyo', '.yy.'],
    ['.o..', '.yo.', 'oyy.', 'oyyo', '.yyo', '.yy.'],
    ['...o', '..yo', '.yyo', 'oyy.', 'oyyo', '.yy.'],
    ['.o..', '.y.o', '.yyo', 'oyyo', 'oyy.', '.yy.'],
]


def flame(dst, x, bottom, phase, size=6):
    lines = FLAMES[phase % 4]
    if size < 6:
        lines = lines[-size:]
    pattern(dst, lines, x, bottom - len(lines) + 1, {'o': 20, 'y': 18})
    d = ImageDraw.Draw(dst)
    d.point((x + 1, bottom), fill=19)


def burn_fire(img, i):
    # Six compact, changing tongues around the silhouette; all on the 32px grid.
    points = [(8, 22), (20, 19), (13, 13), (16, 26), (22, 24), (10, 29)]
    counts = {1: 1, 2: 3, 3: 5, 4: 6, 5: 5, 6: 3, 7: 1}
    sizes = {1: 3, 2: 4, 3: 5, 4: 6, 5: 5, 6: 3, 7: 2}
    for j, (x, y) in enumerate(points[:counts.get(i, 0)]):
        flame(img, x, y, i + j, sizes[i])
    if 2 <= i <= 8:
        d = ImageDraw.Draw(img)
        particles = [(9, 14), (22, 7), (15, 4), (7, 25), (24, 16)]
        for j, (x, y) in enumerate(particles[:4 if i < 6 else 2]):
            d.point((x + ((i + j) % 2), max(1, y - (i % 3))), fill=20 if i < 7 else 21)


def charred_base(level):
    a = BASE.copy()
    # Solid contiguous shadow clusters, not random dithering.
    red = np.isin(a, [2, 3, 4, 5, 6, 7])
    if level == 1:
        patch = (Y >= 16) & (X <= 14) & red
    elif level == 2:
        patch = (((Y >= 14) & (X <= 17)) | ((X >= 20) & (Y >= 12))) & red
    else:
        patch = red
    remap = {2: 1, 3: 8, 4: 9, 5: 9, 6: 10, 7: 11}
    for old, new in remap.items():
        a[patch & (BASE == old)] = new
    return a


death_frames = []
skeleton = np.array(skeleton_pose(0))
for i in range(16):
    if i == 0:
        a = BASE.copy()
        img = canvas(a)
    elif i <= 5:
        a = charred_base(i)
        if i >= 3:
            # Head first, then ribs and limbs become exposed as the fire rises.
            reveal = ((X >= 13) & (X <= 22) & (Y >= 8) & (Y <= (15 if i == 3 else 22)))
            if i == 5:
                reveal = (X >= 10) & (X <= 25) & (Y >= 8)
            a[reveal] = skeleton[reveal]
        if i >= 4:
            # Cape and trident break away in solid fragments, then disappear.
            a[(X >= 24) | ((X < 10) & (Y >= 19))] = 0
        if i == 5:
            a[(Y >= 25) & (X < 10)] = 0
            a[(X < 12) & (Y < 27) & (Y > 15)] = 0
        img = canvas(a)
        burn_fire(img, i)
    elif i == 6:
        img = skeleton_pose(0)
        burn_fire(img, i)
    elif i in (7, 8):
        img = skeleton_pose(1)
        burn_fire(img, i)
    elif i == 9:
        img = skeleton_pose(2)
    elif i == 10:
        img = skeleton_pose(3)
    else:
        img = skeleton_pose(4)
        if i in (11, 12):
            d = ImageDraw.Draw(img)
            for x, y in ([(8, 23), (25, 22), (11, 18)] if i == 11 else [(8, 21), (25, 20)]):
                d.point((x, y), fill=9)
    death_frames.append(np.array(img))


def export(folder, name, frames, times, loop, description, extras):
    folder.mkdir(exist_ok=True)
    (folder / 'frames').mkdir(exist_ok=True)
    images = [canvas(f) for f in frames]
    count = len(images)
    rows = math.ceil(count / 4)
    sheet_data = np.zeros((rows * 32, 128), dtype='uint8')
    for i, frame in enumerate(frames):
        row, col = divmod(i, 4)
        sheet_data[row * 32:(row + 1) * 32, col * 32:(col + 1) * 32] = frame
        images[i].save(folder / 'frames' / f'{name}_{i:02d}.png', transparency=0)
    sheet = canvas(sheet_data)
    sheet.save(folder / f'diablo_{name}_32x32.png', transparency=0)
    sheet.resize((sheet.width * 8, sheet.height * 8), Image.Resampling.NEAREST).save(
        folder / f'diablo_{name}_vista_8x.png', transparency=0)
    preview = []
    for image in images:
        p = image.resize((256, 256), Image.Resampling.NEAREST)
        palette = PAL.copy()
        palette[:3] = list(BG)
        p.putpalette(palette)
        p.info.pop('transparency', None)
        preview.append(p)
    display_times = times.copy()
    if not loop:
        display_times[0] = 450
        display_times[-1] = 1500
    preview[0].save(folder / f'diablo_{name}_animado_8x.gif', save_all=True,
                    append_images=preview[1:], duration=display_times,
                    loop=0, disposal=2, background=0, optimize=False)
    metadata = {
        'animation': name, 'frame_width': 32, 'frame_height': 32,
        'frame_count': count, 'columns': 4, 'rows': rows,
        'frame_order': 'left_to_right_top_to_bottom', 'loop': loop,
        'fps': 1000 / times[0], 'frame_durations_ms': times,
        'pixel_filter': 'nearest', 'preview_scale': 8,
        'preview_repeats_for_review': True, 'revision': 2, **extras,
    }
    (folder / 'sprite.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    (folder / 'LEEME.txt').write_text(
        f'DIABLO — {name.upper()}\n\n{description}\n\n'
        f'{count} cuadros reales de 32×32 píxeles.\n'
        f'Hoja de 4 columnas y {rows} filas; orden de izquierda a derecha y de arriba abajo.\n'
        'PNG con transparencia; filtro nearest en Godot.\n'
        'Los tiempos por cuadro están en sprite.json.\n'
        'frames/ incluye los cuadros individuales.\n'
        'El GIF es una ampliación 8× para revisión, sin suavizado.\n'
        + ('Repetir la carrera en bucle.\n' if loop else
           'La muerte se reproduce UNA VEZ y mantiene el último cuadro.\n'
           'El GIF de revisión se repite con una pausa al final.\n'), encoding='utf-8')
    rgba = np.array(sheet.convert('RGBA'))
    assert all(f.shape == (32, 32) and f.dtype == np.uint8 for f in frames)
    assert set(np.unique(rgba[:, :, 3])) <= {0, 255}
    assert set(np.unique(sheet_data)) <= set(range(23))
    assert len(np.unique(sheet_data)) <= 23
    enlarged = np.array(Image.open(folder / f'diablo_{name}_vista_8x.png').convert('RGBA'))
    assert np.array_equal(enlarged, rgba.repeat(8, 0).repeat(8, 1))
    return metadata


run_data = export(RUN, 'correr', run_frames, [90] * 8, True,
                  'Zancada corta, apoyo de los pies y balanceo moderado del brazo.\n'
                  'Conserva cabeza, torso, agarre y trinche del idle aprobado.',
                  {'eye_count': 1, 'stride': 'compact', 'original_torso_preserved': True})
death_times = [110, 100, 100, 110, 120, 120, 150, 110, 110, 110, 100, 120, 120, 150, 150, 500]
death_data = export(DEATH, 'muerte', death_frames, death_times, False,
                    'El fuego consume al diablo y revela su esqueleto.\n'
                    'Los huesos se desploman y queda un cráneo con cuernos junto a los huesos.',
                    {'stages': ['burn', 'reveal_skeleton', 'collapse', 'bone_pile'],
                     'skeleton_frame': 6, 'final_bone_pile_frame': 13,
                     'fire_extinguished_from_frame': 9})

# Behavioral checks on the actual pixels, besides format and palette validation.
assert np.array_equal(death_frames[0], BASE)
assert len({f.tobytes() for f in run_frames}) == 8
assert np.array_equal(death_frames[13], death_frames[15])
assert not np.isin(death_frames[-1], [2, 3, 4, 5, 6, 7, 18, 19, 20, 21]).any()
assert np.sum(np.isin(death_frames[6], [16, 17])) >= 60
assert np.sum(np.isin(death_frames[-1], [16, 17])) >= 25
assert np.max(np.where(death_frames[-1] > 0)[0]) == 30 or np.max(np.where(death_frames[-1] > 0)[0]) == 29

bundle = ROOT / 'diablo_correr_muerte_32x32_assets.zip'
with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_DEFLATED) as z:
    for folder, label in [(RUN, 'correr'), (DEATH, 'muerte')]:
        for path in sorted(folder.rglob('*')):
            if path.is_file():
                z.write(path, Path(label) / path.relative_to(folder))
    z.write(Path(__file__), 'fuentes/rebuild_run_skeleton.py')
    for i in range(8):
        p = IDLE / f'idle_{i:02d}.png'
        z.write(p, f'fuentes/diablo_idle_partes_32x32/frames/{p.name}')

# Neutral backgrounds for visual inspection only; native deliverables stay clear.
for folder, name in [(RUN, 'correr'), (DEATH, 'muerte')]:
    sheet = Image.open(folder / f'diablo_{name}_vista_8x.png').convert('RGBA')
    bg = Image.new('RGBA', sheet.size, (*BG, 255))
    bg.alpha_composite(sheet)
    bg.save(ROOT / f'review_{name}_v2.png')

print(json.dumps({'run_frames': len(run_frames), 'death_frames': len(death_frames),
                  'native_size': [32, 32], 'bone_pile': True,
                  'palette_preserved': True, 'checks': 'passed',
                  'bundle': str(bundle)}, indent=2))
