"""Banda de Cantuña: sprites nativos de 32 px y animación con colores sólidos."""
from pathlib import Path
import json
import math
import shutil
import zipfile

import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent if SCRIPT_DIR.name == 'banda_cantuna_32x32' else SCRIPT_DIR
OUT = ROOT / 'banda_cantuna_32x32'
HEX = [
    '000000', '211b1d', '30282d', '453b43', '5d5059', '776773',
    '985b3a', 'c68150', 'eaa66a', 'f7c58c',
    '89694f', 'b49472', 'ddc19a', 'f6e5c6', 'c6c4b6',
    '4b2b1b', '75401f', 'a25b22', 'cb7c19', 'f2aa23', 'ffd174',
    '723020', 'a44929', 'ca663d', 'e89560',
    '2e4d64', '5f8298', '9cb5bd', '656864', 'a8aea5', 'e2e3d6',
    '5b241d', 'f6ce61', '83b6ac', 'c9d9c0',
]
RGB = [tuple(bytes.fromhex(c)) for c in HEX]
PAL = sum((list(c) for c in RGB), []) + [0] * (768 - len(RGB) * 3)
SPECS = [
    ('01_guitarra', (80, 212, 442, 710)),
    ('02_percusion', (479, 226, 795, 709)),
    ('03_guitarrista_central', (859, 173, 1300, 709)),
    ('04_cantante', (1344, 210, 1705, 709)),
    ('05_contrabajo', (1743, 146, 2071, 709)),
]
FRAME_COUNT = 16
FRAME_MS = 90


def blank(size=(32, 32)):
    im = Image.new('P', size, 0)
    im.putpalette(PAL)
    im.info['transparency'] = 0
    return im


def paste(dst, src, xy=(0, 0)):
    dst.paste(src, xy, src.point(lambda v: 255 if v else 0, '1'))


def rgba(im):
    im.info['transparency'] = 0
    return im.convert('RGBA')


def polygon(draw, pts, fill, outline=1):
    draw.polygon(pts, fill=fill)
    if outline is not None:
        draw.line(pts + [pts[0]], fill=outline, width=1)


def arm(draw, pts, suit, hand, light=None):
    draw.line(pts, fill=1, width=5, joint='curve')
    draw.line(pts, fill=suit, width=3, joint='curve')
    if light is not None:
        a, b = pts[0], pts[1]
        draw.line([(a[0], a[1]-1), (b[0], b[1]-1)], fill=light, width=1)
    x, y = pts[-1]
    draw.rectangle((x-1, y-1, x+1, y+1), fill=hand)
    draw.point((x-1, y+1), fill=6)


def head(draw, x, y, style='short', singing=False):
    # Seven-pixel face, an unambiguous eye, nose and warm smile.
    polygon(draw, [(x,y+1),(x+5,y+1),(x+6,y+3),(x+7,y+4),
                   (x+6,y+5),(x+6,y+7),(x+2,y+8),(x,y+6)], 7)
    draw.rectangle((x+2,y+2,x+5,y+5), fill=8)
    draw.line([(x+2,y+2),(x+4,y+2)], fill=9)
    draw.point((x+6,y+4), fill=8)
    draw.point((x+4,y+3), fill=1)
    draw.point((x+2,y+5), fill=7)
    if singing:
        draw.rectangle((x+4,y+5,x+6,y+6), fill=31)
        draw.point((x+4,y+5), fill=13)
    else:
        draw.line([(x+3,y+6),(x+5,y+6)], fill=31)
        draw.line([(x+3,y+5),(x+5,y+5)], fill=13)
    if style == 'swept':
        polygon(draw, [(x-1,y+2),(x,y),(x+2,y-1),(x+5,y-1),
                       (x+6,y),(x+3,y),(x+1,y+2),(x+1,y+4),(x-1,y+5)], 2)
        draw.line([(x,y+1),(x+2,y),(x+4,y)], fill=4)
        draw.line([(x-1,y+3),(x-1,y+6)], fill=1)
    elif style == 'parted':
        polygon(draw, [(x-1,y+1),(x+1,y-1),(x+4,y-1),(x+6,y+1),
                       (x+3,y+1),(x+1,y+2),(x+1,y+4),(x-1,y+4)], 2)
        draw.line([(x,y),(x+2,y)], fill=4)
    else:
        polygon(draw, [(x-1,y+1),(x+1,y),(x+5,y),(x+6,y+2),
                       (x+1,y+2),(x+1,y+4),(x-1,y+4)], 2)
        draw.line([(x,y+1),(x+3,y+1)], fill=3)


def suit_body(draw, dy=0, suit=3, light=4, cream=False, x=0):
    # Feet stay on one common ground line through the whole loop.
    polygon(draw, [(x+11,22),(x+16,22),(x+14,29),(x+10,29)], suit)
    polygon(draw, [(x+16,22),(x+20,22),(x+21,29),(x+17,29)], suit)
    draw.line([(x+12,25),(x+11,28)], fill=light)
    draw.line([(x+18,25),(x+19,28)], fill=light)
    draw.rectangle((x+8,29,x+13,30), fill=1)
    draw.rectangle((x+17,29,x+22,30), fill=1)
    polygon(draw, [(x+10,12+dy),(x+14,11+dy),(x+18,11+dy),
                   (x+21,13+dy),(x+21,23+dy),(x+17,24+dy),
                   (x+15,22+dy),(x+11,24+dy),(x+9,22+dy)], suit)
    draw.polygon([(x+11,13+dy),(x+13,13+dy),(x+15,20+dy),
                  (x+11,22+dy)], fill=light)
    draw.rectangle((x+14,11+dy,x+17,14+dy), fill=13)
    draw.line([(x+16,12+dy),(x+16,17+dy)], fill=25)
    draw.point((x+16,13+dy), fill=26)
    draw.line([(x+13,12+dy),(x+15,16+dy),(x+11,14+dy)], fill=2 if not cream else 10)
    draw.line([(x+18,12+dy),(x+17,17+dy),(x+20,14+dy)], fill=2 if not cream else 10)


def guitar(draw, dy=0, golden=True):
    base, shade, shine = (19,18,20) if golden else (18,17,12)
    polygon(draw, [(11,15+dy),(15,15+dy),(17,16+dy),(17,18+dy),
                   (19,19+dy),(20,21+dy),(18,24+dy),(15,25+dy),
                   (10,24+dy),(8,22+dy),(8,19+dy),(10,18+dy),
                   (10,16+dy)], base, 15)
    draw.line([(9,20+dy),(9,22+dy),(11,23+dy),(15,24+dy)], fill=shade, width=1)
    draw.line([(11,16+dy),(14,16+dy)], fill=shine)
    draw.line([(11,23+dy),(14,23+dy)], fill=shine)
    draw.line([(15,19+dy),(25,12+dy)], fill=15, width=3)
    draw.line([(15,19+dy),(25,12+dy)], fill=16, width=1)
    polygon(draw, [(24,10+dy),(26,9+dy),(28,11+dy),(25,14+dy),(23,13+dy)], 16, 15)
    draw.line([(25,11+dy),(26,11+dy)], fill=12)
    draw.rectangle((13,18+dy,15,20+dy), fill=15)
    draw.point((14,18+dy), fill=1)
    draw.line([(12,22+dy),(25,12+dy)], fill=20 if golden else 12, width=1)
    draw.line([(11,22+dy),(13,22+dy)], fill=15, width=1)


def guitarist(frame, central=False):
    im = blank()
    d = ImageDraw.Draw(im)
    phase = (frame + (0 if central else 2)) % 8
    dy = -1 if phase in (3,4) else 0
    suit, light = (3,4) if central else (11,12)
    suit_body(d, dy, suit, light, cream=not central)
    arm(d, [(19,13+dy),(23,16+dy),(24,13+dy)], suit, 8, light)
    d.rectangle((14,10+dy,17,12+dy), fill=7)
    head(d, 13, 3+dy, 'swept' if central else 'parted')
    guitar(d, dy, central)
    # The fretting hand grips the neck; it never floats away from the instrument.
    d.rectangle((23,12+dy,25,14+dy), fill=7)
    d.point((24,12+dy), fill=9)
    stroke = [0,1,2,1][frame % 4]
    arm(d, [(10,13+dy),(8,17+dy),(13,18+dy+stroke)], suit, 8, light)
    d.point((14,18+dy+stroke), fill=9)
    # White shirt cuff at the wrist.
    d.point((11,17+dy+stroke), fill=13)
    return im


def percussionist(frame):
    im = blank()
    d = ImageDraw.Draw(im)
    dy = -1 if frame % 8 in (3,4) else 0
    suit_body(d, dy, 12, 13, cream=True)
    head(d, 13, 4+dy, 'short')
    # Stands, then two drums with flat three-tone wood shading.
    d.line([(10,26),(10,29),(8,30)], fill=28, width=1)
    d.line([(22,26),(22,29),(25,30)], fill=28, width=1)
    d.line([(10,28),(22,28)], fill=28, width=1)
    for x in (7,19):
        polygon(d, [(x,20),(x+7,20),(x+6,27),(x+2,27),(x+1,25)], 22)
        d.rectangle((x+2,22,x+3,25), fill=23)
        d.line([(x+1,21),(x+1,24)], fill=21)
        d.rectangle((x-1,20,x+8,21), fill=28)
        d.rectangle((x,19,x+7,20), fill=13)
        d.line([(x+1,19),(x+6,19)], fill=20)
    left = [0,-1,-2,-1,0,0,0,0][frame % 8]
    right = [0,0,0,0,0,-1,-2,-1][frame % 8]
    arm(d, [(10,14+dy),(8,16+dy),(10,18+left)], 12, 8, 13)
    arm(d, [(21,14+dy),(24,16+dy),(22,18+right)], 12, 8, 13)
    d.point((10,19+left), fill=9)
    d.point((22,19+right), fill=9)
    return im


def singer(frame):
    im = blank()
    d = ImageDraw.Draw(im)
    dy = -1 if frame % 8 in (3,4) else 0
    suit_body(d, dy)
    head(d, 12, 4+dy, 'parted', singing=frame % 8 < 5)
    gesture = [0,0,-1,-1,-2,-1,-1,0][frame % 8]
    arm(d, [(19,14+dy),(22,18+dy),(26,16+gesture)], 3, 8, 4)
    d.point((27,15+gesture), fill=9)
    arm(d, [(10,14+dy),(10,18+dy),(17,17)], 3, 8, 4)
    # The microphone stand is stationary, independent of the singer's breath.
    d.rectangle((21,14,22,29), fill=28)
    d.line([(22,15),(22,28)], fill=29)
    d.line([(18,30),(25,30)], fill=1)
    d.line([(19,29),(24,29)], fill=29)
    polygon(d, [(20,9),(22,9),(23,10),(23,14),(22,15),(20,15),(19,14),(19,10)], 28)
    d.rectangle((20,10,22,11), fill=30)
    d.line([(20,13),(22,13)], fill=29)
    return im


def bassist(frame):
    im = blank()
    d = ImageDraw.Draw(im)
    dy = -1 if frame % 8 in (3,4) else 0
    suit_body(d, dy, x=-3)
    head(d, 9, 4+dy, 'short')
    # Far arm behind the bass neck, near arm plucking the strings below.
    fret = -1 if frame % 8 in (2,3,4) else 0
    arm(d, [(16,13+dy),(21,16+dy),(23,10+fret)], 3, 8, 4)
    polygon(d, [(21,14),(25,14),(27,16),(26,19),(28,22),
                (28,27),(26,29),(20,29),(17,27),(17,23),
                (19,20),(18,17)], 22, 15)
    d.line([(18,24),(18,26),(20,28),(24,28)], fill=21)
    d.line([(26,22),(26,26),(25,27)], fill=23)
    d.rectangle((22,4,24,22), fill=16)
    d.line([(22,5),(22,22)], fill=15)
    polygon(d, [(24,0),(26,0),(27,2),(26,4),(23,5),(23,2)], 22, 15)
    d.point((25,2), fill=23)
    d.line([(23,5),(23,26)], fill=12)
    d.line([(22,25),(24,25)], fill=15)
    d.rectangle((22,27,24,28), fill=15)
    d.line([(23,29),(23,30)], fill=28)
    d.line([(20,23),(19,24),(20,25)], fill=15)
    d.line([(26,23),(25,24),(26,25)], fill=15)
    d.rectangle((22,9+fret,24,11+fret), fill=7)
    d.point((23,9+fret), fill=9)
    pluck = 1 if frame % 4 in (1,2) else 0
    arm(d, [(8,14+dy),(10,19+dy),(20+pluck,20)], 3, 8, 4)
    d.point((21+pluck,20), fill=9)
    return im


def players(frame):
    return [guitarist(frame), percussionist(frame), guitarist(frame, True),
            singer(frame), bassist(frame)]


NOTE = [
    ['..X..','..XX.','..X.X','..X..','XXX..','XXX..'],
    ['..XXXXX','..X...X','..X...X','..X...X','XXX.XXX','XXX.XXX'],
]


def music_notes(frame):
    im = blank((160,56))
    d = ImageDraw.Draw(im)
    for index, (x, phase) in enumerate([(18,0),(44,7),(77,3),(108,11),(143,6)]):
        age = (frame + phase) % FRAME_COUNT
        if age in (14,15):
            continue
        y = 18 - age
        x += (age // 4) % 2
        color = 32 if index % 2 == 0 else 33
        shape = NOTE[index % 2]
        if age == 0:
            d.rectangle((x,y+3,x+1,y+4), fill=color)
            continue
        for j, row in enumerate(shape):
            for k, v in enumerate(row):
                if v == 'X':
                    d.point((x+k,y+j), fill=color)
        # A single bright corner on each note, still a solid native pixel.
        d.point((x+2,y), fill=20 if color == 32 else 34)
    return im


def sheet(frames, cols=4):
    w,h = frames[0].size
    result = blank((w*cols, h*math.ceil(len(frames)/cols)))
    for index, frame in enumerate(frames):
        paste(result, frame, ((index%cols)*w,(index//cols)*h))
    return result


def check_native(frames):
    for frame in frames:
        assert frame.mode == 'P'
        ar = np.array(rgba(frame))
        assert set(np.unique(ar[:,:,3])).issubset({0,255})
        assert len(np.unique(ar.reshape(-1,4),axis=0)) <= len(RGB)


def write_gif(path, frames, scale=6, hold_ms=FRAME_MS):
    previews = []
    for frame in frames:
        bg = Image.new('RGB', frame.size, (82,101,90))
        fg = rgba(frame)
        bg.paste(fg,(0,0),fg)
        previews.append(bg.resize((frame.width*scale,frame.height*scale),Image.Resampling.NEAREST))
    previews[0].save(path,save_all=True,append_images=previews[1:],
                     duration=hold_ms,loop=0,optimize=False,disposal=2)


def export():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob('*base_32x32.png'):
        old.unlink()
    group_frames, note_frames = [], []
    individual = [[] for _ in SPECS]
    for f in range(FRAME_COUNT):
        frame = blank((160,56))
        musicians = players(f)
        for i, musician in enumerate(musicians):
            paste(frame, musician, (i*32,24))
            individual[i].append(musician)
        notes = music_notes(f)
        note_frames.append(notes)
        paste(frame,notes)
        group_frames.append(frame)
    check_native(group_frames+note_frames+sum(individual,[]))
    for name, frames, cols in [('banda_tocando_160x56',group_frames,4),
                               ('notas_musicales_160x56',note_frames,4)]:
        folder = OUT / ('frames_banda' if name.startswith('banda') else 'frames_notas')
        folder.mkdir(exist_ok=True)
        for i, frame in enumerate(frames):
            frame.save(folder / f'{i:02d}.png', transparency=0)
        sheet(frames, cols).save(OUT / f'{name}.png', transparency=0)
    for (name,_), frames in zip(SPECS,individual):
        folder = OUT / name
        (folder/'frames').mkdir(parents=True,exist_ok=True)
        for f, frame in enumerate(frames):
            frame.save(folder/'frames'/f'{f:02d}.png',transparency=0)
        sheet(frames).save(folder/f'{name}_tocando_32x32.png',transparency=0)
        write_gif(folder/f'{name}_vista_8x.gif',frames,8)
    sheet(group_frames,4).resize((2560,896),Image.Resampling.NEAREST).save(
        OUT / 'banda_fotogramas_vista_4x.png', transparency=0)
    rgba(group_frames[0]).resize((960,336),Image.Resampling.NEAREST).save(OUT/'banda_vista_6x.png')
    write_gif(OUT/'banda_tocando_vista_6x.gif',group_frames,6)
    meta = {
        'version':1,'frames':FRAME_COUNT,'frame_duration_ms':FRAME_MS,
        'fps':1000/FRAME_MS,'loop':True,'filter':'nearest','alpha':'binary 0 or 255',
        'group':{'file':'banda_tocando_160x56.png','frame_size':[160,56],
                 'columns':4,'rows':4,'ground_y':54},
        'notes':{'file':'notas_musicales_160x56.png','frame_size':[160,56],
                 'columns':4,'rows':4,'included_in_group':True},
        'musicians':[{'name':name,'file':f'{name}/{name}_tocando_32x32.png',
                      'frame_size':[32,32],'columns':4,'rows':4,
                      'position_in_group':[32*i,24], 'ground_y':30}
                     for i,(name,_) in enumerate(SPECS)],
        'reference':'Guitarrista central inspirado en la segunda foto del usuario; '
                    'banda y vestuario inspirados en la primera foto.',
    }
    (OUT/'animaciones.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'LEEME.txt').write_text(
        'BANDA DE CANTUÑA — TOCANDO\n\n'
        'Cinco músicos: guitarra, percusión, guitarrista central, cantante y contrabajo.\n'
        'El guitarrista central se inspira en la segunda foto: cabello negro, traje\n'
        'oscuro, camisa blanca, corbata azul y guitarra clásica dorada.\n\n'
        'Cada músico: 16 cuadros de 32×32 px. Hoja: 4 columnas × 4 filas.\n'
        'Banda con notas: 16 cuadros de 160×56 px. Hoja: 4 columnas × 4 filas.\n'
        'Duración por cuadro: 90 ms (aprox. 11.11 FPS). Reproducción en bucle.\n'
        'Fondo transparente. Colores planos. Un píxel nativo por celda.\n'
        'El GIF es una vista ampliada por 6, sobre fondo verde grisáceo.\n\n'
        'GODOT\n'
        'Crear una animación tocando en AnimatedSprite2D/SpriteFrames.\n'
        'Agregar cuadros desde la hoja, Hframes=4, Vframes=4.\n'
        'Seleccionar los 16 cuadros por filas, activar Loop y poner 11.11 FPS.\n'
        'Para el grupo usar banda_tocando_160x56.png. Los músicos también\n'
        'están separados para ubicarlos individualmente en el escenario.\n'
        'Texture Filter: Nearest. Escalar por números enteros.\n'
        'La hoja del grupo ya incluye notas: no superponer otra copia de notas.\n'
        'La hoja de notas es opcional para componer músicos separados.\n\n'
        'DISEÑO\n'
        'Referencia visual inicial generada con el generador de imágenes integrado.\n'
        'Sprites finales construidos y animados en una cuadrícula nativa de 32 px.\n'
        'Prompt del diseño: banda de cinco músicos de traje, estilo retro de 16 bits,\n'
        'guitarrista de la segunda foto al centro con guitarra clásica dorada;\n'
        'guitarra, bongós, voz y contrabajo; píxeles grandes, sombreado de tres tonos,\n'
        'contornos oscuros y fondo transparente. Las manos tocan y las notas suben.\n',encoding='utf-8')
    shutil.copy2(__file__,OUT/'crear_banda.py')
    # A clean key-pose contact sheet for internal review.
    review = blank((160,56*4))
    for row,f in enumerate([0,3,6,11]):
        paste(review,group_frames[f],(0,row*56))
    bg = Image.new('RGB',review.size,(82,101,90))
    bg.paste(rgba(review),(0,0),rgba(review))
    bg.resize((960,1344),Image.Resampling.NEAREST).save(OUT/'revision_poses.png')
    excluded = {'revision_poses.png','base_vista.png'}
    archive = ROOT/'banda_cantuna_animada_32x32.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for path in sorted(OUT.rglob('*')):
            if path.is_file() and path.name not in excluded:
                z.write(path,Path(OUT.name)/path.relative_to(OUT))
    report = {'musicians':len(SPECS),'frames_per_musician':FRAME_COUNT,
              'group_frame_size':[160,56],'sprite_frame_size':[32,32],
              'group_unique_frames':len({bytes(f.tobytes()) for f in group_frames}),
              'musician_unique_frames':[len({bytes(f.tobytes()) for f in frames}) for frames in individual],
              'palette_opaque_colors':len(RGB)-1,'zip_bytes':archive.stat().st_size}
    (OUT/'validacion.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    export()
