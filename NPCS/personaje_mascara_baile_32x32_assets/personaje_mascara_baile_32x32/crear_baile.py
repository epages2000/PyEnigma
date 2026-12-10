"""Baile lateral del personaje de máscara: 16 cuadros de 32×32 píxeles."""
from pathlib import Path
import importlib.util
import json
import shutil
import zipfile

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if HERE.name == 'personaje_mascara_baile_32x32' else HERE
OUT = ROOT / 'personaje_mascara_baile_32x32'
CORE_PATH = HERE/'crear_idle.py' if (HERE/'crear_idle.py').exists() else ROOT/'create_masked_idle.py'
spec = importlib.util.spec_from_file_location('masked_idle_source',CORE_PATH)
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
COUNT = 16
MS = 90
HIP = [0,-1,-1,-1,-1,0,0,0,0,1,1,1,1,0,0,0]
BOB = [0,1,0,-1,0,1,0,0]*2
FOOT_X = [0,-1,-2,-2,-2,-1,0,0]
FOOT_Y = [0,0,-1,-2,0,0,0,0]
ARM = [0,1,2,3,2,1,0,0]


def head_layer(f):
    """Reuse the approved mask and tassels without rotating or resampling its cells."""
    phase = (f//2) % 8
    src = core.sprite(phase)
    breath = [0,0,-1,-1,-1,0,0,0][phase]
    result = core.blank()
    source = np.array(src)
    a = np.zeros((32,32),dtype=np.uint8)
    for y in range(21):
        sy = y+breath
        if sy < 0:
            continue
        for x in range(32):
            c = int(source[sy,x])
            keep = y <= 17 or (11 <= x <= 22 and c in (7,14,15,17,18,19))
            if keep:
                a[y,x] = c
    result.putdata(a.ravel())
    return result


def legs(d,f):
    sx,bob = HIP[f],BOB[f]
    lx,ly = (FOOT_X[f],FOOT_Y[f]) if f<8 else (0,0)
    rx,ry = (-FOOT_X[f-8],FOOT_Y[f-8]) if f>=8 else (0,0)
    for hip,knee,ankle in [((13+sx,24+bob),(12+lx,26+ly//2),(12+lx,29+ly)),
                           ((20+sx,24+bob),(20+rx,26+ry//2),(20+rx,29+ry))]:
        d.line([hip,knee,ankle],fill=1,width=5)
        d.line([hip,knee,ankle],fill=2,width=3)
        d.line([(knee[0],knee[1]),(ankle[0],ankle[1]-1)],fill=3,width=1)
    # Alternate small side steps and lifted heels; one shoe remains planted.
    for x,y,side in [(11+lx,29+ly,-1),(19+rx,29+ry,1)]:
        d.rectangle((x-1,y-1,x+3,y+1),fill=1)
        d.rectangle((x,y,x+2,y+1),fill=22)
        d.line([(x-1 if side<0 else x,y+1),(x+2 if side<0 else x+4,y+1)],fill=23)


def poncho(f):
    im = core.blank()
    d = ImageDraw.Draw(im)
    core.outlined(d,[(10,17),(19,18),(23,20),(25,24),
                     (22,27),(15,26),(9,25),(6,23),(7,20)],2)
    d.polygon([(11,19),(15,20),(22,25),(21,26),(15,25),(10,23)],fill=3)
    d.line([(9,19),(8,21),(7,22),(10,23),(14,24),(18,26),(22,26)],fill=18)
    d.line([(10,19),(9,21),(8,22),(11,23),(15,24),(19,25),(22,25)],fill=12)
    d.line([(8,20),(7,21),(7,22)],fill=6)
    d.line([(21,20),(20,22),(21,24)],fill=6)
    d.point((22,23),fill=7)
    d.line([(13,20),(14,21),(13,22)],fill=6)
    d.line([(16,22),(17,23),(16,24)],fill=7)
    d.point((12,19),fill=7)
    # The lower fabric trails the hips by two frames and moves as connected rows.
    lag = [0,0,0,-1,-1,0,0,0,0,0,0,1,1,0,0,0][f]
    result = core.blank()
    for y in range(17,28):
        row = im.crop((0,y,32,y+1))
        shift = lag if y>=23 else 0
        core.paste(result,row,(HIP[f]+shift,y+BOB[f]))
    return result


def arms(d,f,front=False):
    sx,bob = HIP[f],BOB[f]
    right_lift = ARM[f] if f<8 else 0
    left_lift = ARM[f-8] if f>=8 else 0
    poses = [([(9+sx,19+bob),(5+sx,22+bob),(3+sx,21-left_lift)],-1),
             ([(22+sx,20+bob),(26+sx,23+bob),(27+sx,22-right_lift)],1)]
    for points,side in poses:
        x,y = points[-1]
        if not front:
            d.line(points,fill=1,width=5)
            d.line(points,fill=2,width=3)
            d.line([points[0],points[1]],fill=3,width=1)
            d.point((x-side,y+1),fill=12)
        else:
            d.rectangle((x-1,y-1,x+1,y+1),fill=1)
            d.rectangle((x-1,y-1,x,y),fill=20)
            d.point((x,y+1),fill=21)


def dance(f):
    im=core.blank()
    d=ImageDraw.Draw(im)
    legs(d,f)
    arms(d,f)
    core.paste(im,poncho(f))
    # The mask stays rigid; a small delayed sway accompanies the body.
    head_sway = [0,0,0,0,-1,0,0,0,0,0,0,0,1,0,0,0][f]
    core.paste(im,head_layer(f),(HIP[f]+head_sway,BOB[f]))
    arms(ImageDraw.Draw(im),f,front=True)
    return im


def export():
    (OUT/'frames').mkdir(parents=True,exist_ok=True)
    frames=[dance(f) for f in range(COUNT)]
    sheet=core.blank((128,128))
    for f,im in enumerate(frames):
        a=np.array(core.rgba(im))
        assert im.size==(32,32)
        assert set(np.unique(a[:,:,3]))=={0,255}
        assert len(np.unique(a.reshape(-1,4),axis=0))<=len(core.RGB)
        im.save(OUT/'frames'/f'baile_{f:02d}.png',transparency=0)
        core.paste(sheet,im,((f%4)*32,(f//4)*32))
    sheet.save(OUT/'mascara_baile_32x32.png',transparency=0)
    core.preview(sheet).save(OUT/'mascara_baile_vista_8x.png')
    previews=[core.preview(im) for im in frames]
    previews[0].save(OUT/'mascara_baile_animado_8x.gif',save_all=True,
                     append_images=previews[1:],duration=MS,loop=0,
                     optimize=False,disposal=2)
    meta={'animation':'baile','frames':COUNT,'frame_size':[32,32],
          'columns':4,'rows':4,'frame_duration_ms':MS,'fps':1000/MS,
          'loop':True,'file':'mascara_baile_32x32.png','ground_y':30,
          'transparent_background':True,'texture_filter':'nearest',
          'motions':['paso lateral alternado','rodillas flexionadas',
                     'brazos al ritmo','balanceo de la máscara',
                     'borlas con desfase','ondulación del poncho']}
    (OUT/'animacion.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'LEEME.txt').write_text(
        'PERSONAJE DE MÁSCARA — BAILE\n\n'
        '16 cuadros nativos de 32×32 px, con fondo transparente.\n'
        'La máscara, corona, colores y poncho conservan el diseño del idle.\n'
        'Pasos a los lados, alternando pies y flexionando las rodillas.\n'
        'Los brazos marcan el ritmo; la máscara, las borlas y el poncho acompañan.\n\n'
        'La hoja mascara_baile_32x32.png tiene 4 columnas y 4 filas.\n'
        'Cada cuadro dura 90 ms, aproximadamente 11.11 FPS.\n'
        'Bucle de 1.44 segundos. El GIF y la hoja de vista están ampliados por 8.\n'
        'En Godot: SpriteFrames, agregar desde hoja 4×4 por filas, activar Loop\n'
        'y usar 11.11 FPS. Texture Filter: Nearest; escalar por enteros.\n\n'
        'crear_baile.py reproduce el baile con Pillow y NumPy.\n'
        'crear_idle.py contiene el diseño aprobado usado como base del baile.\n',encoding='utf-8')
    if Path(__file__).resolve()!=(OUT/'crear_baile.py').resolve():
        shutil.copy2(__file__,OUT/'crear_baile.py')
    if CORE_PATH.resolve()!=(OUT/'crear_idle.py').resolve():
        shutil.copy2(CORE_PATH,OUT/'crear_idle.py')
    archive=ROOT/'personaje_mascara_baile_32x32_assets.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file(): z.write(p,Path(OUT.name)/p.relative_to(OUT))
    print(json.dumps({'frames':COUNT,'unique_frames':len({im.tobytes() for im in frames}),
                      'native_size':[32,32],'sheet_size':list(sheet.size),
                      'zip_bytes':archive.stat().st_size}))


if __name__=='__main__':
    export()
