"""Seis habitantes de Cantuña inspirados en las referencias de vestuario del usuario."""
from pathlib import Path
import json
import shutil
import zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent if HERE.name=='aldeanos_quitenos_32x32' else HERE
OUT=ROOT/'aldeanos_quitenos_32x32'
HEX=['000000','211a22','342a31','574650','9d633e','c68c5a','edb981',
     'ad9f81','dbcba8','f4e7ca','6d2542','9b3552','c04b68',
     '263647','47596b','66798c','235344','397953','5c9a67',
     '8f2c37','b74143','d56557','273c75','3756a3','5879c6',
     '235b5e','3b8a83','6caaa2','af4a76','d5899e',
     '4e342a','7e5339','a7764a','2b2b33','44414a','69626b',
     'c59b3b','4a4b3a','72715a']
RGB=[tuple(bytes.fromhex(c)) for c in HEX]
PAL=sum([list(c) for c in RGB],[])+[0]*(768-len(RGB)*3)
NAMES=['01_vestido_burdeos','02_caballero_traje','03_chalina_verde',
       '04_poncho_rojo','05_falda_azul','06_falda_roja']
LABELS=['Vestido burdeos','Caballero de traje','Chalina verde',
        'Poncho rojo','Falda azul','Falda roja y chalina']


def blank(size=(32,32)):
    im=Image.new('P',size,0); im.putpalette(PAL); im.info['transparency']=0
    return im


def polygon(d,pts,c,edge=1):
    d.polygon(pts,fill=c)
    if edge is not None: d.line(pts+[pts[0]],fill=edge,width=1)


def paste(dst,src,xy=(0,0)):
    dst.paste(src,xy,src.point(lambda v:255 if v else 0,'1'))


def face(d,y=6,x=12,beard=False,female=False):
    polygon(d,[(x,y),(x+5,y),(x+6,y+2),(x+7,y+3),
               (x+6,y+5),(x+3,y+6),(x,y+4)],4)
    d.polygon([(x+1,y+1),(x+5,y+1),(x+5,y+4),(x+3,y+5),(x+1,y+3)],fill=5)
    d.line([(x+2,y+1),(x+4,y+1)],fill=6)
    d.point((x+6,y+3),fill=6)
    if female:
        # A clear, warm face; the matching eyes have one extra row above.
        # The hair, outline and head position are kept on the approved grid.
        d.polygon([(x+1,y+1),(x+5,y+1),(x+6,y+2),(x+6,y+3),
                   (x+5,y+4),(x+3,y+5),(x+1,y+3)],fill=5)
        d.line([(x+3,y+1),(x+4,y+1)],fill=6)
        d.point((x+3,y+2),fill=6)
        for dx in (1,4):
            d.point((x+dx,y+2),fill=9)
            d.point((x+dx+1,y+2),fill=1)
            d.point((x+dx,y+3),fill=9)
            d.point((x+dx+1,y+3),fill=1)
        d.point((x+4,y+4),fill=6)
        d.point((x+3,y+5),fill=5)
        d.point((x+4,y+5),fill=4)
    else:
        d.point((x+1,y+2),fill=9); d.point((x+2,y+2),fill=1)
        d.point((x+4,y+2),fill=9); d.point((x+5,y+2),fill=1)
    if not female: d.point((x+4,y+5),fill=10 if not beard else 30)
    if beard:
        d.line([(x+1,y+4),(x+2,y+5),(x+5,y+5)],fill=30)
        d.line([(x+3,y+4),(x+5,y+4)],fill=30)


def hair(d,hat=False,long=False):
    if long:
        polygon(d,[(12,3),(17,3),(20,5),(21,10),(22,17),(19,19),
                   (10,18),(10,7)],2)
        d.line([(12,5),(13,4),(16,4)],fill=3)
        d.line([(11,8),(11,14)],fill=3)
    else:
        polygon(d,[(12,4),(18,4),(21,7),(20,12),(12,12),(10,9)],2)
        d.line([(12,5),(15,5)],fill=3)


def fringe_hair(d,y=5):
    d.line([(12,y),(15,y),(14,y+1),(12,y+2)],fill=2,width=1)
    d.line([(11,y+2),(11,y+5)],fill=2)
    # Keep the added upper eye row visible beneath the diagonal fringe.
    d.point((13,y+2),fill=9)


def hat(d,olive=False):
    a,b=(37,38) if olive else (33,34)
    polygon(d,[(12,1),(18,1),(20,3),(20,4),(23,5),(23,6),
               (8,6),(8,5),(11,4),(11,2)],a)
    d.line([(13,2),(17,2)],fill=b)
    d.line([(11,4),(19,4)],fill=1)
    d.line([(9,5),(21,5)],fill=b)


def braids(d,tie=20,start=11):
    for x in (11,20):
        d.line([(x,start),(x,start+6)],fill=1,width=2)
        for y in range(start,start+6,2): d.point((x,y),fill=3)
        d.line([(x-1,start+5),(x+1,start+5)],fill=tie)
        d.point((x,start+7),fill=2)


def hand(d,x,y):
    d.rectangle((x,y,x+2,y+2),fill=1)
    d.rectangle((x,y,x+1,y+1),fill=5)
    d.point((x,y),fill=6)
    d.point((x+1,y+2),fill=4)


def shoes(d):
    d.rectangle((11,29,14,30),fill=30)
    d.line([(11,29),(13,29)],fill=31)
    d.rectangle((18,29,22,30),fill=30)
    d.line([(19,29),(21,29)],fill=31)


def blouse(d):
    polygon(d,[(12,12),(18,12),(22,14),(22,19),(20,21),
               (12,21),(9,19),(9,14)],8)
    d.rectangle((13,13,19,19),fill=9)
    d.line([(14,12),(16,14),(18,12)],fill=5)
    d.line([(13,15),(13,18)],fill=7)
    d.line([(19,16),(19,19)],fill=8)


def skirt(d,colors=(13,14,15),top=20,bottom=29):
    shadow,base,light=colors
    polygon(d,[(12,top),(20,top),(22,top+3),(25,bottom),
               (7,bottom),(9,top+3)],base)
    d.polygon([(12,top+1),(13,top+1),(12,bottom),(9,bottom)],fill=shadow)
    d.line([(16,top+1),(15,bottom-1)],fill=shadow)
    d.polygon([(19,top+1),(20,top+2),(23,bottom-1),(21,bottom-1)],fill=light)
    d.line([(10,bottom-1),(14,bottom-1)],fill=light)


def dress_burgundy():
    im=blank(); d=ImageDraw.Draw(im)
    shoes(d); hair(d,long=True)
    # Broad ivory petticoat, with only a few connected fold clusters.
    polygon(d,[(11,19),(20,19),(24,25),(27,29),(24,30),(7,30),(5,29),(8,24)],8)
    d.polygon([(14,21),(17,20),(19,29),(11,29)],fill=9)
    d.line([(9,25),(8,29)],fill=7)
    d.line([(21,24),(23,29)],fill=7)
    polygon(d,[(11,18),(16,19),(13,25),(10,27),(6,28),(7,24)],11)
    polygon(d,[(17,19),(20,18),(22,23),(25,27),(21,27),(18,24)],11)
    d.line([(10,21),(8,24),(10,24),(13,22)],fill=12)
    d.line([(19,21),(21,24),(23,25)],fill=12)
    d.line([(10,26),(12,25),(14,22)],fill=10)
    # Cream bodice and burgundy sleeves.
    polygon(d,[(12,12),(19,12),(20,18),(18,20),(12,19)],11)
    d.rectangle((14,13,18,18),fill=9)
    d.line([(14,14),(17,15),(14,16),(17,17)],fill=10)
    polygon(d,[(10,12),(12,13),(12,17),(10,19),(8,18),(8,14)],11)
    d.line([(9,14),(9,17)],fill=12)
    polygon(d,[(20,13),(22,14),(23,18),(20,19),(19,16)],11)
    d.line([(21,14),(22,17)],fill=12)
    d.rectangle((8,18,11,19),fill=9); d.point((9,18),fill=8)
    d.rectangle((20,18,23,19),fill=9); d.point((22,18),fill=8)
    hand(d,8,20); hand(d,21,20)
    d.line([(12,19),(20,19)],fill=10)
    d.line([(14,18),(16,19),(18,18)],fill=12)
    d.point((16,20),fill=10)
    face(d,y=5,female=True); fringe_hair(d,5)
    d.line([(11,9),(11,15)],fill=2)
    d.line([(20,9),(20,15)],fill=2)
    return im


def gentleman():
    im=blank(); d=ImageDraw.Draw(im)
    shoes(d)
    polygon(d,[(12,21),(16,21),(15,29),(11,29)],33)
    polygon(d,[(17,21),(20,21),(22,29),(18,29)],33)
    d.line([(13,25),(12,28)],fill=34); d.line([(19,24),(20,28)],fill=34)
    polygon(d,[(12,12),(19,12),(22,15),(22,24),(18,24),
               (16,21),(14,24),(10,24),(10,15)],33)
    d.polygon([(12,14),(14,14),(16,19),(13,22),(11,22)],fill=34)
    d.polygon([(18,14),(20,15),(20,22),(18,23)],fill=34)
    d.rectangle((14,14,18,21),fill=35)
    d.line([(16,17),(16,20)],fill=34)
    d.point((16,17),fill=1); d.point((16,20),fill=1)
    d.polygon([(14,12),(18,12),(17,16),(15,16)],fill=9)
    d.line([(14,14),(18,14)],fill=1)
    d.point((16,13),fill=1)
    polygon(d,[(10,14),(12,15),(10,21),(8,22),(7,20)],34)
    d.rectangle((8,21,10,22),fill=9); hand(d,8,23)
    polygon(d,[(21,14),(23,17),(24,19),(21,20),(19,17)],34)
    d.rectangle((22,18,24,19),fill=9)
    d.line([(25,20),(25,30)],fill=30,width=2)
    d.line([(25,21),(25,29)],fill=31)
    d.line([(23,20),(25,20)],fill=31)
    hand(d,23,18)
    hair(d,hat=True); face(d,y=6,beard=True); hat(d)
    return im


def green_shawl():
    im=blank(); d=ImageDraw.Draw(im)
    shoes(d); skirt(d,(13,14,15),top=20)
    blouse(d)
    polygon(d,[(11,12),(13,14),(12,19),(9,22),(6,22),(7,16)],17)
    d.line([(9,15),(8,18),(7,20)],fill=18)
    polygon(d,[(19,13),(22,14),(25,20),(24,23),(20,21),(18,16)],17)
    d.line([(21,15),(22,17),(24,20)],fill=18)
    d.line([(7,20),(11,19)],fill=16); d.line([(21,18),(24,21)],fill=16)
    for x,y in [(9,16),(22,17)]:
        d.line([(x-1,y),(x+1,y)],fill=9)
        d.line([(x,y-1),(x,y+1)],fill=9)
        d.point((x,y),fill=36)
    for x in (7,9,11): d.line([(x,22),(x,23)],fill=17)
    for x in (21,23,25): d.line([(x,22),(x,24)],fill=17)
    hand(d,10,19); hand(d,21,20)
    hair(d,hat=True); face(d,y=6,female=True); braids(d,tie=20,start=11); hat(d)
    d.line([(14,13),(16,14),(18,13)],fill=20)
    d.point((10,11),fill=20)
    return im


def red_poncho():
    im=blank(); d=ImageDraw.Draw(im)
    shoes(d)
    polygon(d,[(11,22),(16,22),(15,29),(10,29)],8)
    polygon(d,[(17,22),(21,22),(22,29),(18,29)],9)
    d.line([(12,25),(11,28)],fill=7); d.line([(20,26),(20,28)],fill=8)
    d.line([(16,23),(16,27)],fill=30)
    d.point((16,24),fill=17); d.point((16,26),fill=20)
    polygon(d,[(12,12),(18,12),(22,14),(25,21),(24,23),
               (17,25),(8,23),(6,21),(9,14)],20)
    d.polygon([(10,15),(11,15),(10,21),(14,23),(12,24),(8,22)],fill=19)
    d.line([(19,15),(22,20),(24,21)],fill=21)
    d.line([(7,20),(16,23),(24,20)],fill=13)
    d.line([(7,21),(16,24),(24,21)],fill=17)
    for x in range(8,25,3): d.point((x,24 if 12<=x<=20 else 23),fill=20)
    d.line([(13,12),(15,14),(17,14),(19,12)],fill=9)
    d.point((16,15),fill=8)
    d.rectangle((7,23,9,24),fill=9); hand(d,7,25)
    d.rectangle((23,22,25,23),fill=9); hand(d,23,24)
    hair(d,hat=True); face(d,y=6); hat(d)
    return im


def blue_skirt():
    im=blank(); d=ImageDraw.Draw(im)
    shoes(d); skirt(d,(22,23,24),top=21)
    blouse(d)
    polygon(d,[(10,13),(12,14),(11,19),(9,21),(7,20),(8,15)],8)
    d.line([(9,15),(8,19)],fill=9)
    polygon(d,[(20,13),(22,14),(24,20),(22,21),(20,18)],8)
    d.line([(21,15),(23,19)],fill=9)
    d.line([(13,13),(15,15),(18,14),(20,13)],fill=28)
    d.point((15,13),fill=26); d.point((18,15),fill=26)
    d.line([(8,19),(10,19)],fill=28); d.line([(22,19),(24,19)],fill=28)
    d.rectangle((12,20,20,21),fill=28)
    for x in range(12,21,2): d.point((x,20),fill=26)
    d.line([(12,21),(20,21)],fill=9)
    hand(d,7,21); hand(d,23,21)
    hair(d,long=False); face(d,y=5,female=True); fringe_hair(d,5); braids(d,tie=28,start=11)
    return im


def red_skirt():
    im=blank(); d=ImageDraw.Draw(im)
    shoes(d); skirt(d,(19,20,21),top=20)
    # The two cream hem bands remain distinct on the native grid.
    d.line([(9,25),(23,25)],fill=9)
    d.line([(8,27),(24,27)],fill=9)
    blouse(d)
    polygon(d,[(11,12),(14,14),(12,18),(9,23),(6,23),(7,16)],26)
    d.line([(10,15),(8,20),(7,22)],fill=27)
    d.line([(12,17),(9,21)],fill=25)
    polygon(d,[(19,13),(22,14),(25,21),(23,23),(20,20),(18,16)],26)
    d.line([(21,15),(24,21)],fill=27)
    d.line([(21,18),(23,21)],fill=25)
    for x in (6,8,10): d.point((x,24),fill=26)
    hand(d,10,20); hand(d,23,23)
    hair(d,hat=True); face(d,y=6,female=True); braids(d,tie=29,start=11); hat(d,olive=True)
    return im


RENDERERS=[dress_burgundy,gentleman,green_shawl,red_poncho,blue_skirt,red_skirt]


def export():
    OUT.mkdir(exist_ok=True)
    models=[f() for f in RENDERERS]
    atlas=blank((96,64))
    gallery=Image.new('RGB',(768,592),(84,99,90))
    d=ImageDraw.Draw(gallery); d.fontmode='1'
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
    stats=[]
    for i,(name,label,im) in enumerate(zip(NAMES,LABELS,models)):
        im.info['transparency']=0
        a=np.array(im.convert('RGBA'))
        assert im.size==(32,32)
        assert set(np.unique(a[:,:,3]))=={0,255}
        assert not np.any(a[31,:,3])
        im.save(OUT/f'{name}_32x32.png',transparency=0)
        im.resize((256,256),Image.Resampling.NEAREST).save(OUT/f'{name}_vista_8x.png',transparency=0)
        paste(atlas,im,((i%3)*32,(i//3)*32))
        fg=im.convert('RGBA').resize((256,256),Image.Resampling.NEAREST)
        x,y=(i%3)*256,(i//3)*296
        gallery.paste(fg,(x,y),fg)
        caption=f'{i+1:02d}  {label}'
        d.text((x+(256-d.textlength(caption,font=font))/2,y+266),caption,font=font,fill=(244,231,202))
        stats.append({'name':name,'file':f'{name}_32x32.png','frame_size':[32,32],
                      'atlas_column':i%3,'atlas_row':i//3,
                      'opaque_colors':len(np.unique(a[a[:,:,3]>0,:3],axis=0))})
    atlas.save(OUT/'aldeanos_atlas_32x32.png',transparency=0)
    atlas.resize((768,512),Image.Resampling.NEAREST).save(OUT/'aldeanos_atlas_vista_8x.png',transparency=0)
    gallery.save(OUT/'aldeanos_vista_8x.png')
    meta={'characters':stats,'atlas':{'file':'aldeanos_atlas_32x32.png',
          'size':[96,64],'columns':3,'rows':2,'tile_size':[32,32]},
          'background':'transparent','texture_filter':'nearest','ground_y':30,
          'kind':'modelos en pose de reposo','animation_frames_per_character':1,
          'reference':'Vestuario inspirado en las cinco fotos que compartió el usuario.'}
    (OUT/'personajes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'LEEME.txt').write_text(
        'HABITANTES DE CANTUÑA\n\n'
        'Seis modelos inspirados en las referencias de vestuario del usuario.\n'
        '01 Vestido burdeos y marfil, corpiño y puños claros.\n'
        '02 Caballero de traje, sombrero y bastón.\n'
        '03 Sombrero, trenzas, chalina verde bordada y falda azul oscuro.\n'
        '04 Sombrero, poncho rojo y pantalón marfil.\n'
        '05 Blusa bordada, faja y falda azul.\n'
        '06 Sombrero, chalina verde azulada y falda roja con dos franjas marfil.\n\n'
        'Cada PNG individual tiene 32×32 píxeles reales y fondo transparente.\n'
        'Son modelos estáticos en pose de reposo, una imagen por personaje.\n'
        'El atlas mide 96×64 px, con 3 columnas y 2 filas de 32×32.\n'
        'Las vistas 8× son ampliaciones con vecino más cercano.\n'
        'En Godot usar Texture Filter: Nearest y escalar por números enteros.\n'
        'Los nombres de los archivos y sus posiciones están en personajes.json.\n\n'
        'El diseño inicial de cada modelo se creó con el generador de imágenes\n'
        'integrado a partir de su fotografía de referencia. Los sprites finales\n'
        'se adaptaron a la cuadrícula nativa; crear_aldeanos.py los reproduce\n'
        'con Pillow y NumPy. Los detalles son una interpretación para el juego.\n',encoding='utf-8')
    if Path(__file__).resolve()!=(OUT/'crear_aldeanos.py').resolve():
        shutil.copy2(__file__,OUT/'crear_aldeanos.py')
    archive=ROOT/'aldeanos_quitenos_32x32_assets.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file(): z.write(p,Path(OUT.name)/p.relative_to(OUT))
    print(json.dumps({'characters':6,'native_size':[32,32],
                      'atlas_size':[96,64],'colors_per_character':[s['opaque_colors'] for s in stats],
                      'zip_bytes':archive.stat().st_size}))


if __name__=='__main__': export()
