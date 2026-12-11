"""Idles discretos para los seis habitantes, con los ojos corregidos intactos."""
from pathlib import Path
from contextlib import contextmanager
import importlib.util
from types import SimpleNamespace
import json
import shutil
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent if HERE.name=='aldeanos_quitenos_idle_32x32' else HERE
OUT=ROOT/'aldeanos_quitenos_idle_32x32'
MODEL_SOURCE=HERE/'crear_modelos.py' if (HERE/'crear_modelos.py').exists() else ROOT/'create_villagers.py'
spec=importlib.util.spec_from_file_location('villager_models',MODEL_SOURCE)
core=importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
COUNT=8
MS=150
BG=(84,99,90)
BREATH=[0,0,-1,-1,-1,0,0,0]
LEFT=[0,0,0,-1,-1,-1,0,0]
RIGHT=[0,0,0,0,-1,-1,0,0]
WIND=[0,0,0,1,1,0,-1,0]
HAIR=[0,0,1,1,0,0,-1,0]
TIPS=[0,0,0,1,0,-1,0,0]
FEMALE={0,2,4,5}
OFFSETS=[0,1,3,2,5,4]


class IdleDraw:
    """Redraw polygons at integer coordinates rather than cutting the body into strips."""
    def __init__(self,im,model,frame):
        self.raw=ImageDraw.Draw(im)
        self.model=model
        self.frame=frame
        self.group='body'
        self.hand_x=0

    def transform(self,point):
        x,y=point
        f=self.frame
        if self.group=='fixed': return (x,y)
        if self.group=='hand':
            return (x,y+(LEFT[f] if self.hand_x<16 else RIGHT[f]))
        if self.group=='hair':
            return (x+(HAIR[f] if y>=13 else 0),y)
        if self.group=='braids':
            return (x+(HAIR[f] if y>=16 else 0),y+(BREATH[f] if y>=14 else 0))
        if self.group=='cloth_tip':
            return (x,y+BREATH[f]+(TIPS[f] if y>=23 else 0))
        # Fixed neckline and hem keep the breathing coherent with head and feet.
        dy=BREATH[f] if 13<=y<=23 else 0
        dx=WIND[f] if self.model in FEMALE and 23<=y<=29 else 0
        return (x+dx,y+dy)

    def polygon(self,xy,**kwargs):
        self.raw.polygon([self.transform(p) for p in xy],**kwargs)

    def rectangle(self,xy,**kwargs):
        x0,y0,x1,y1=xy
        a,b=self.transform((x0,y0)),self.transform((x1,y1))
        self.raw.rectangle((min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1])),**kwargs)

    def point(self,xy,**kwargs):
        color=kwargs.get('fill')
        x,y=xy
        if self.group=='body' and self.model==3 and color==20 and y in (23,24):
            self.raw.point((x,y+BREATH[self.frame]+TIPS[self.frame]),**kwargs)
        elif self.group=='body' and self.model==5 and color==26 and y==24:
            base=y+BREATH[self.frame]
            end=base+TIPS[self.frame]
            x+=WIND[self.frame]
            if end>=base:
                self.raw.line([(x,base),(x,end)],**kwargs)
            else:
                self.raw.point((x,end),**kwargs)
        else:
            self.raw.point(self.transform(xy),**kwargs)

    def line(self,xy,**kwargs):
        color=kwargs.get('fill')
        # The walking stick stays planted and its grip does not slide.
        cane=(self.model==1 and self.group=='body' and color in (30,31)
              and all(x>=23 and y>=20 for x,y in xy))
        if cane:
            self.raw.line(xy,**kwargs)
            return
        fringe=(self.model==2 and self.group=='body' and color==17
                and all(y>=22 for x,y in xy))
        previous=self.group
        if fringe: self.group='cloth_tip'
        self.raw.line([self.transform(p) for p in xy],**kwargs)
        self.group=previous


@contextmanager
def animated_helpers(model,frame):
    original_module=core.ImageDraw
    originals={n:getattr(core,n) for n in ['face','hair','fringe_hair','hat','braids','shoes','hand']}
    core.ImageDraw=SimpleNamespace(Draw=lambda im:IdleDraw(im,model,frame))

    def wrap(name,group):
        old=originals[name]
        def wrapped(draw,*args,**kwargs):
            previous=draw.group
            draw.group=group
            try: return old(draw,*args,**kwargs)
            finally: draw.group=previous
        return wrapped

    core.face=wrap('face','fixed')
    core.hat=wrap('hat','fixed')
    core.fringe_hair=wrap('fringe_hair','fixed')
    core.shoes=wrap('shoes','fixed')
    core.hair=wrap('hair','hair')
    core.braids=wrap('braids','braids')

    def hand(draw,x,y):
        previous=draw.group
        fixed_grip=model==1 and x>=23
        draw.group='fixed' if fixed_grip else 'hand'
        draw.hand_x=x
        motion=0 if fixed_grip else (LEFT[frame] if x<16 else RIGHT[frame])
        # Fill a wrist seam when the hand follows the sleeve a frame later.
        if not fixed_grip and motion>BREATH[frame]:
            draw.raw.rectangle((x,y+BREATH[frame],x+1,y+motion),fill=5)
        try: return originals['hand'](draw,x,y)
        finally: draw.group=previous

    core.hand=hand
    try:
        yield
    finally:
        core.ImageDraw=original_module
        for n,old in originals.items(): setattr(core,n,old)


def render(model,frame,base):
    with animated_helpers(model,frame):
        im=core.RENDERERS[model]()
    # Preserve every head pixel, including the four corrected pairs of eyes.
    im.paste(base.crop((0,0,32,13)),(0,0))
    # Feet and the ivory hem share one fixed ground line.
    im.paste(base.crop((0,30,32,32)),(0,30))
    im.info['transparency']=0
    return im


def rgba(im):
    im.info['transparency']=0
    return im.convert('RGBA')


def sheet(frames):
    result=core.blank((128,64))
    for i,im in enumerate(frames): core.paste(result,im,((i%4)*32,(i//4)*32))
    return result


def preview(im,scale=8):
    bg=Image.new('RGB',im.size,BG)
    src=rgba(im)
    bg.paste(src,(0,0),src)
    return bg.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)


def save_gif(path,frames):
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=MS,
                   loop=0,optimize=False,disposal=2)


def gallery(all_frames,frame):
    out=Image.new('RGB',(768,592),BG)
    d=ImageDraw.Draw(out); d.fontmode='1'
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
    for model,label in enumerate(core.LABELS):
        im=all_frames[model][(frame+OFFSETS[model])%COUNT]
        fg=rgba(im).resize((256,256),Image.Resampling.NEAREST)
        x,y=(model%3)*256,(model//3)*296
        out.paste(fg,(x,y),fg)
        text=f'{model+1:02d}  {label}'
        d.text((x+(256-d.textlength(text,font=font))/2,y+266),text,
               font=font,fill=(244,231,202))
    return out


def export():
    OUT.mkdir(exist_ok=True)
    bases=[f() for f in core.RENDERERS]
    all_frames=[]
    meta=[]
    atlas=core.blank((256,192))
    for model,(name,base) in enumerate(zip(core.NAMES,bases)):
        folder=OUT/name
        (folder/'frames').mkdir(parents=True,exist_ok=True)
        frames=[render(model,f,base) for f in range(COUNT)]
        assert np.array_equal(np.array(frames[0]),np.array(base))
        for f,im in enumerate(frames):
            a=np.array(rgba(im))
            assert a.shape==(32,32,4)
            assert set(np.unique(a[:,:,3]))=={0,255}
            assert np.array_equal(a[:13],np.array(rgba(base))[:13])
            assert np.array_equal(a[30:],np.array(rgba(base))[30:])
            im.save(folder/'frames'/f'idle_{f:02d}.png',transparency=0)
            core.paste(atlas,im,(f*32,model*32))
        s=sheet(frames)
        s.save(folder/f'{name}_idle_32x32.png',transparency=0)
        preview(s).save(folder/f'{name}_idle_vista_8x.png')
        save_gif(folder/f'{name}_idle_animado_8x.gif',[preview(im) for im in frames])
        base.save(folder/f'{name}_base_32x32.png',transparency=0)
        all_frames.append(frames)
        meta.append({'name':name,'file':f'{name}/{name}_idle_32x32.png',
                     'frames':8,'frame_size':[32,32],'columns':4,'rows':2,
                     'frame_duration_ms':MS,'loop':True,'ground_y':30,
                     'unique_frames':len({im.tobytes() for im in frames}),
                     'atlas_row':model})
    atlas.save(OUT/'aldeanos_idle_atlas_32x32.png',transparency=0)
    atlas.resize((2048,1536),Image.Resampling.NEAREST).save(OUT/'aldeanos_idle_atlas_vista_8x.png',transparency=0)
    galleries=[gallery(all_frames,f) for f in range(COUNT)]
    save_gif(OUT/'aldeanos_idle_animados_8x.gif',galleries)
    galleries[0].save(OUT/'aldeanos_idle_vista_8x.png')
    (OUT/'animaciones.json').write_text(json.dumps({
        'characters':meta,'fps':1000/MS,'texture_filter':'nearest',
        'transparent_background':True,'atlas':{'file':'aldeanos_idle_atlas_32x32.png',
            'size':[256,192],'columns':8,'rows':6,'tile_size':[32,32]},
        'preview_phase_offsets':OFFSETS,'preserved':'Diseños y ojos corregidos de los seis habitantes.'
    },ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'LEEME.txt').write_text(
        'IDLE DE LOS SEIS HABITANTES DE CANTUÑA\n\n'
        'Cada personaje tiene ocho cuadros de 32×32 px con fondo transparente.\n'
        'Duración: 150 ms por cuadro, bucle de 1.2 s, aproximadamente 6.67 FPS.\n'
        'Respiración de un píxel, manos con un pequeño desfase, movimiento\n'
        'suave de faldas, chalinas, flecos y puntas del cabello o las trenzas.\n'
        'Los ojos corregidos conservan sus píxeles y su posición.\n'
        'Los pies y el apoyo del bastón permanecen en el suelo.\n\n'
        'ARCHIVOS\n'
        'Cada carpeta contiene la hoja idle 4×2, ocho PNG individuales,\n'
        'el modelo base y vistas ampliadas en PNG y GIF.\n'
        'El atlas general tiene ocho columnas y seis filas; cada fila\n'
        'corresponde a un habitante y se lee de izquierda a derecha.\n'
        'La vista de conjunto inicia a cada uno en una fase distinta del bucle.\n\n'
        'GODOT\n'
        'En SpriteFrames crear idle, cargar la hoja individual, dividir en 4×2\n'
        'y seleccionar por filas. Activar Loop y usar 6.67 FPS.\n'
        'Texture Filter: Nearest. Escalar por números enteros.\n'
        'Las vistas 8× sirven para revisión; los PNG de juego son nativos.\n\n'
        'crear_idles.py reproduce las animaciones con Pillow y NumPy.\n'
        'crear_modelos.py contiene los seis diseños aprobados con ojos corregidos.\n',encoding='utf-8')
    if Path(__file__).resolve()!=(OUT/'crear_idles.py').resolve():
        shutil.copy2(__file__,OUT/'crear_idles.py')
    if MODEL_SOURCE.resolve()!=(OUT/'crear_modelos.py').resolve():
        shutil.copy2(MODEL_SOURCE,OUT/'crear_modelos.py')
    # Four key poses of each model for internal visual review.
    contact=core.blank((128,192))
    for model,frames in enumerate(all_frames):
        for col,f in enumerate([0,2,4,6]): core.paste(contact,frames[f],(col*32,model*32))
    preview(contact,4).save(ROOT/'tmp'/'aldeanos_idle_poses.png')
    archive=ROOT/'aldeanos_quitenos_idle_32x32_assets.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file(): z.write(p,Path(OUT.name)/p.relative_to(OUT))
    print(json.dumps({'characters':6,'frames_each':8,'native_frame_size':[32,32],
                      'unique_frames':[c['unique_frames'] for c in meta],
                      'archive_bytes':archive.stat().st_size}))


if __name__=='__main__': export()
