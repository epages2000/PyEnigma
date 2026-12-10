"""Máscara y poncho: un idle de 8 cuadros nativos de 32×32, sin suavizado."""
from pathlib import Path
import json
import math
import shutil
import zipfile

import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent if SCRIPT_DIR.name == 'personaje_mascara_idle_32x32' else SCRIPT_DIR
OUT = ROOT / 'personaje_mascara_idle_32x32'
HEX = ['000000', '211a20', '30252e', '49343d', '795643', 'af8262',
       'dfc9a3', 'f7ebcf', '3f214e', '763484', '26316c', '185da4',
       '1a9dba', '216244', '43a23c', 'f4d337', 'bb931d', 'ec8526',
       'ce2643', '8e2037', 'dfa46d', '905b3f', '593d32', '90603f']
RGB = [tuple(bytes.fromhex(c)) for c in HEX]
PALETTE = sum([list(c) for c in RGB], []) + [0]*(768-3*len(RGB))
COUNT = 8
DURATION = 150
BG = (84,99,90)


def blank(size=(32,32)):
    im = Image.new('P',size,0)
    im.putpalette(PALETTE)
    im.info['transparency'] = 0
    return im


def outlined(d, points, fill, edge=1):
    d.polygon(points, fill=fill)
    d.line(points+[points[0]], fill=edge, width=1)


def paste(dst, src, pos=(0,0)):
    dst.paste(src,pos,src.point(lambda v:255 if v else 0,'1'))


def sprite(f):
    im = blank()
    d = ImageDraw.Draw(im)
    breath = [0,0,-1,-1,-1,0,0,0][f]
    left_hand = [0,0,0,-1,-1,-1,0,0][f]
    right_hand = [0,0,0,0,-1,-1,-1,0][f]
    fabric = [0,0,0,0,1,1,0,0][f]
    fringe = [0,0,1,1,0,0,-1,0][f]

    # Static soles and legs anchor the idle to the ground.
    outlined(d,[(11,24),(15,24),(15,28),(13,29),(10,29)],2)
    d.line([(12,26),(12,28)],fill=3)
    outlined(d,[(18,24),(22,25),(21,29),(18,29)],2)
    d.point((19,28),fill=3)
    d.rectangle((11,29,14,30),fill=22)
    d.line([(10,30),(14,30)],fill=23)
    d.rectangle((18,29,21,30),fill=22)
    d.line([(18,30),(22,30)],fill=23)

    # The poncho is one solid piece; its marks follow its small breathing motion.
    y = breath
    outlined(d,[(10,17+y),(19,18+y),(23,20+y),(25,24+y),
                (22,27+y),(15,26+y),(9,25+y),(6,23+y),
                (7,20+y)],2)
    d.polygon([(11,19+y),(15,20+y),(22,25+y),(21,26+y),
               (15,25+y),(10,23+y)],fill=3)
    d.line([(9,19+y),(8,21+y),(7,22+y),(10,23+y),
            (14,24+y),(18,26+y),(22,26+y)],fill=18)
    d.line([(10,19+y),(9,21+y),(8,22+y),(11,23+y),
            (15,24+y),(19,25+y),(22,25+y)],fill=12)
    d.line([(8,20+y),(7,21+y),(7,22+y)],fill=6)
    d.line([(21,20+y),(20,22+y),(21,24+y)],fill=6)
    d.point((22,23+y),fill=7)
    # Large cream motifs instead of tiny texture or dithering.
    d.line([(13,20+y),(14,21+y),(13,22+y)],fill=6)
    d.line([(16,22+y),(17,23+y),(16,24+y)],fill=7)
    d.point((12,19+y),fill=7)
    d.line([(20,26+y),(22,26+y+fabric)],fill=18)
    d.line([(19,25+y),(21,25+y+fabric)],fill=12)

    # Hands move one native pixel, slightly after the chest.
    for x,yy in [(7,23+left_hand),(23,24+right_hand)]:
        d.rectangle((x-1,yy,x+1,yy+2),fill=1)
        d.rectangle((x,yy,x+1,yy+1),fill=20)
        d.point((x,yy+2),fill=21)

    # Braided side loops, drawn before the mask and ending in ivory tassels.
    sway_left = [0,0,0,1,1,0,0,0][f]
    sway_right = [0,0,-1,-1,0,0,0,0][f]
    d.line([(10,8+y),(8,9+y),(7,11+y),(7,13+y),
            (8+sway_left,14+y)],fill=1,width=3)
    d.line([(10,8+y),(8,9+y),(7,11+y),(7,13+y),
            (8+sway_left,14+y)],fill=4,width=1)
    for x,yy in [(8,9+y),(7,11+y),(7,13+y)]:
        d.point((x,yy),fill=5)
    d.line([(22,10+y),(24,12+y),(25,14+y),
            (24+sway_right,16+y)],fill=1,width=3)
    d.line([(22,10+y),(24,12+y),(25,14+y),
            (24+sway_right,16+y)],fill=4,width=1)
    d.point((24,12+y),fill=5)
    d.point((25,14+y),fill=5)
    for x,yy in [(8+sway_left,15+y),(24+sway_right,17+y)]:
        d.rectangle((x-1,yy,x+1,yy+1),fill=7)
        d.point((x,yy+2),fill=6)

    # A rainbow fan of short woven ornaments. The outer tips sway by one pixel.
    tassels=[(6,6,15),(8,4,14),(11,3,12),(14,2,18),
             (17,2,17),(20,3,15),(23,4,14),(25,6,11),(26,8,18)]
    tip_motion = [0,0,0,1,1,0,-1,0][f]
    for i,(x,top,col) in enumerate(tassels):
        top += y
        side = -1 if i<3 else 1 if i>5 else 0
        tx = x + side*tip_motion
        attach=(max(11,min(21,x)),8+y)
        d.line([attach,(x,top+2),(tx,top)],fill=1,width=3)
        d.line([attach,(x,top+2),(tx,top)],fill=col,width=1)
        d.line([(tx-1,top+1),(tx+1,top+1)],fill=col)
        if i in (1,3,5,7):
            d.point((tx,top),fill=col)

    # Mask silhouette and distinct flat bands.
    outlined(d,[(11,6+y),(19,6+y),(22,8+y),(23,15+y),
                (21,18+y),(12,17+y),(10,15+y),(10,9+y)],8)
    d.polygon([(11,7+y),(19,7+y),(21,8+y),(11,9+y)],fill=9)
    d.line([(11,9+y),(21,10+y)],fill=11,width=2)
    d.line([(11,10+y),(21,11+y)],fill=14,width=1)
    d.line([(11,11+y),(21,12+y)],fill=15,width=1)
    d.line([(11,12+y),(21,13+y)],fill=18,width=2)
    d.line([(11,14+y),(21,15+y)],fill=10,width=2)
    d.line([(11,15+y),(21,16+y)],fill=12,width=1)
    d.line([(11,16+y),(21,17+y)],fill=14,width=1)
    d.line([(22,11+y),(22,15+y)],fill=8,width=1)

    # Ivory eyebrow curls and yellow-edged human eye openings.
    d.line([(11,8+y),(12,9+y),(14,9+y),(15,8+y)],fill=7)
    d.line([(19,9+y),(20,10+y),(22,10+y),(23,9+y)],fill=7)
    d.rectangle((12,10+y,15,12+y),fill=15)
    d.line([(13,11+y),(14,11+y)],fill=1)
    d.point((14,11+y),fill=21)
    d.rectangle((19,11+y,22,13+y),fill=15)
    d.line([(20,12+y),(21,12+y)],fill=1)
    d.point((20,12+y),fill=21)
    # Long red nose, mouth and ivory cheek/moustache ornament.
    d.rectangle((16,9+y,17,13+y),fill=18)
    d.line([(17,10+y),(17,13+y)],fill=19)
    d.line([(15,14+y),(18,14+y)],fill=15)
    d.rectangle((15,15+y,18,16+y),fill=15)
    d.line([(16,15+y),(17,15+y)],fill=1)
    d.point((17,15+y),fill=21)
    d.line([(16,17+y),(18,17+y),(19,18+y)],fill=7)

    # Yellow, orange and red fringe, with a tiny independent ripple.
    d.line([(11,17+y),(12,18+y),(15,18+y)],fill=15)
    d.line([(11,18+y),(14,19+y),(21,19+y)],fill=17)
    d.line([(12,19+y),(15,20+y),(20,20+y)],fill=18)
    for x,base in [(12,19),(14,20),(17,20),(20,20)]:
        flutter = fringe if x in (12,20) else 0
        d.point((x,base+y+flutter),fill=18)
    return im


def rgba(im):
    im.info['transparency']=0
    return im.convert('RGBA')


def preview(frame,scale=8):
    bg=Image.new('RGB',frame.size,BG)
    src=rgba(frame)
    bg.paste(src,(0,0),src)
    return bg.resize((frame.width*scale,frame.height*scale),Image.Resampling.NEAREST)


def export():
    (OUT/'frames').mkdir(parents=True,exist_ok=True)
    frames=[sprite(f) for f in range(COUNT)]
    for f,im in enumerate(frames):
        assert im.size==(32,32)
        ar=np.array(rgba(im))
        assert set(np.unique(ar[:,:,3]))=={0,255}
        im.save(OUT/'frames'/f'idle_{f:02d}.png',transparency=0)
    frames[0].save(OUT/'personaje_mascara_32x32.png',transparency=0)
    s=blank((128,64))
    for f,im in enumerate(frames):
        paste(s,im,((f%4)*32,(f//4)*32))
    s.save(OUT/'mascara_idle_32x32.png',transparency=0)
    preview(s).save(OUT/'mascara_idle_vista_8x.png')
    preview(frames[0]).save(OUT/'personaje_mascara_vista_8x.png')
    previews=[preview(im) for im in frames]
    previews[0].save(OUT/'mascara_idle_animado_8x.gif',save_all=True,
                     append_images=previews[1:],loop=0,duration=DURATION,
                     optimize=False,disposal=2)
    meta={'animation':'idle','frames':COUNT,'frame_size':[32,32],
          'columns':4,'rows':2,'frame_duration_ms':DURATION,
          'fps':1000/DURATION,'loop':True,'texture_filter':'nearest',
          'file':'mascara_idle_32x32.png','ground_y':30,
          'motions':['respiración de un píxel','manos con pequeño desfase',
                     'borlas de la corona','bucles laterales','flecos del poncho'],
          'transparent_background':True,'palette_opaque_colors':len(RGB)-1}
    (OUT/'animacion.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'LEEME.txt').write_text(
        'PERSONAJE DE MÁSCARA MULTICOLOR — IDLE\n\n'
        'Basado en la máscara, corona de borlas y poncho de la foto compartida.\n'
        'Ocho cuadros de 32×32 píxeles reales, con fondo transparente.\n'
        'La hoja tiene 4 columnas y 2 filas. Duración: 150 ms por cuadro.\n'
        'Bucle de 1.2 segundos, aproximadamente 6.67 FPS.\n'
        'Respiración y manos suaves, borlas y tela con un pequeño desfase.\n'
        'Los pies permanecen apoyados. Los ojos acompañan la cabeza.\n\n'
        'En Godot: importar la hoja en SpriteFrames, dividir en 4×2, seleccionar\n'
        'por filas, activar Loop y usar 6.67 FPS. Filtro de textura: Nearest.\n'
        'Usar escalas enteras, por ejemplo 2×, 3× o 4×.\n'
        'El GIF y las vistas son ampliaciones por 8 para revisión.\n\n'
        'El diseño de referencia se creó con el generador de imágenes integrado.\n'
        'La versión final se adaptó y animó sobre una cuadrícula nativa de 32 px.\n'
        'El script crear_idle.py reproduce todos los cuadros con Pillow y NumPy.\n',encoding='utf-8')
    if Path(__file__).resolve()!=(OUT/'crear_idle.py').resolve():
        shutil.copy2(__file__,OUT/'crear_idle.py')
    archive=ROOT/'personaje_mascara_idle_32x32_assets.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file(): z.write(p,Path(OUT.name)/p.relative_to(OUT))
    print(json.dumps({'frames':COUNT,'unique_frames':len({im.tobytes() for im in frames}),
                      'native_size':[32,32],'sheet_size':list(s.size),
                      'zip_bytes':archive.stat().st_size}))


if __name__=='__main__':
    export()
