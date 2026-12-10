"""Idle, pasos y baile de los seis aldeanos a partir de sus modelos nativos."""
from pathlib import Path
from types import SimpleNamespace
import importlib.util
import math
import json
import shutil
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent if HERE.name=='aldeanos_quitenos_animaciones_32x32' else HERE
OUT=ROOT/'aldeanos_quitenos_animaciones_32x32'
CORE_PATH=HERE/'crear_modelos.py' if (HERE/'crear_modelos.py').exists() else ROOT/'create_villagers.py'
spec=importlib.util.spec_from_file_location('motion_models',CORE_PATH)
core=importlib.util.module_from_spec(spec);spec.loader.exec_module(core)
IDLE_PATH=HERE/'crear_idles.py' if (HERE/'crear_idles.py').exists() else ROOT/'create_villager_idles.py'
spec=importlib.util.spec_from_file_location('motion_idles',IDLE_PATH)
idle=importlib.util.module_from_spec(spec);spec.loader.exec_module(idle)
FEMALE={0,2,4,5}
BG=(84,99,90)
MODES={'idle':(8,150),'caminar':(8,100),'baile':(16,100)}

# Los números se refieren solo a las operaciones del cuerpo de cada modelo.
# Las caras, manos, sombreros y trenzas ya se registran por sus funciones.
PARTS=[
 {'skirt':list(range(12)),'torso':list(range(12,16))+[26,27,28],
  'left_arm':[16,17,18,22,23],'right_arm':[19,20,21,24,25],'hair':[29,30]},
 {'left_leg':[0,1,4],'right_leg':[2,3,5],'torso':list(range(6,17)),
  'left_arm':[17,18,19],'right_arm':[20,21,22],'cane':[23,24,25]},
 {'left_arm':[0,1,2,6,8,9,10,14,15,16],
  'right_arm':[3,4,5,7,11,12,13,17,18,19],'torso':[20],'head':[21]},
 {'left_leg':[0,1,4],'right_leg':[2,3,5],'torso':list(range(6,23)),
  'left_arm':[23],'right_arm':[24]},
 {'left_arm':[0,1,2,9],'right_arm':[3,4,5,10],
  'torso':list(range(6,9))+list(range(11,18))},
 {'skirt':[0,1],'left_arm':[2,3,4,5,10,11,12],'right_arm':[6,7,8,9]},
]


def capture(model):
    state={'part':'body','ops':[]}
    class Recorder:
        def __getattr__(self,name):
            def draw(xy,**kw):
                state['ops'].append({'op':name,'xy':xy,'kw':kw,'part':state['part']})
            return draw
    old_draw=core.ImageDraw
    helpers=['face','hair','fringe_hair','hat','braids','shoes','skirt','blouse','hand']
    old={n:getattr(core,n) for n in helpers}
    tags={'face':'head','hair':'hair','fringe_hair':'head','hat':'head',
          'braids':'braids','shoes':'shoes','skirt':'skirt','blouse':'torso'}
    def wrap(name,fn):
        def call(d,*args,**kw):
            previous=state['part']
            state['part']=('left_hand' if args[0]<16 else 'right_hand') if name=='hand' else tags[name]
            try:return fn(d,*args,**kw)
            finally:state['part']=previous
        return call
    try:
        core.ImageDraw=SimpleNamespace(Draw=lambda im:Recorder())
        for n in helpers:setattr(core,n,wrap(n,old[n]))
        core.RENDERERS[model]()
    finally:
        core.ImageDraw=old_draw
        for n in helpers:setattr(core,n,old[n])
    body=0
    for op in state['ops']:
        if op['part']=='body':
            op['part']=next((part for part,indices in PARTS[model].items() if body in indices),'torso')
            body+=1
    return state['ops']


def pose(mode,f,model):
    if mode=='caminar':
        bob=[0,0,-1,0,0,0,-1,0][f]
        angle=[0,10,18,10,0,-8,-16,-8][f]
        return dict(x=0,y=bob,left=angle,right=angle,
                    lx=[0,0,1,1,0,-1,-1,0][f],ly=[0,-1,-2,-1,0,0,0,0][f],
                    rx=[0,-1,-1,0,0,0,1,1][f],ry=[0,0,0,0,0,-1,-2,-1][f],
                    cloth=[0,0,1,1,0,0,-1,-1][f],hair=[0,0,0,1,1,0,0,-1][f])
    x=[0,-1,-1,-1,-1,0,0,0,0,1,1,1,1,0,0,0][f]
    y=[0,0,-1,-1,0,0,1,0,0,0,-1,-1,0,0,1,0][f]
    la=[0,18,35,55,65,55,35,18,0,-10,-15,-10,0,5,10,5][f]
    ra=[0,10,15,10,0,-10,-25,-40,-60,-65,-55,-40,-25,-10,-5,0][f]
    if model in {2,5}:la*=.42;ra*=.52
    if model==3:la*=.65;ra*=.78
    if model==4:la*=.60;ra*=.70
    if model==1:
        la*=.55
        ra=[0,2,4,4,2,0,-2,-2,0,2,4,4,2,0,-2,-2][f]
    lx=[0,-1,-2,-2,-1,0,0,0,0,0,0,0,0,0,0,0][f]
    ly=[0,0,-1,-2,-1,0,0,0,0,0,0,0,0,0,0,0][f]
    rx=[0,0,0,0,0,0,0,0,0,1,2,2,1,0,0,0][f]
    ry=[0,0,0,0,0,0,0,0,0,0,-1,-2,-1,0,0,0][f]
    return dict(x=x,y=y,left=la,right=ra,lx=lx,ly=ly,rx=rx,ry=ry,
                cloth=[0,0,0,-1,-1,-1,0,0,0,0,0,1,1,1,0,0][f],
                hair=[0,0,0,0,-1,-1,0,0,0,0,0,0,1,1,0,0][f])


def rotate(point,pivot,degrees):
    x,y=point;px,py=pivot;r=math.radians(degrees)
    return (px+(x-px)*math.cos(r)-(y-py)*math.sin(r),
            py+(x-px)*math.sin(r)+(y-py)*math.cos(r))


def transform(point,part,p,model):
    x,y=point;bx,by=p['x'],p['y']
    if part in {'head','torso'}:
        if model==3 and part=='torso' and y>=20:
            return (round(x+bx+p['cloth']*(y-20)/7),min(30,round(y+by)))
        return (round(x+bx),round(y+by))
    if part in {'hair','braids'}:
        lag=p['hair']*max(0,min(1,(y-12)/6))
        return (round(x+bx+lag),round(y+by))
    if part=='skirt':
        t=max(0,min(1,(y-20)/10))
        return (round(x+bx+p['cloth']*t),min(30,round(y+by*(1-t))))
    if part in {'left_arm','left_hand','right_arm','right_hand'}:
        left=part.startswith('left')
        pivot=(11,13) if left else (21,14)
        if model==3:pivot=(10,18) if left else (22,18)
        x,y=rotate((x,y),pivot,p['left' if left else 'right'])
        return (round(x+bx),round(y+by))
    if part in {'left_leg','right_leg','shoes'}:
        left=part=='left_leg' or (part=='shoes' and x<16)
        dx,dy=(p['lx'],p['ly']) if left else (p['rx'],p['ry'])
        t=1 if part=='shoes' else max(0,min(1,(y-21)/8))
        return (round(x+bx*(1-t)+dx*t),round(y+by*(1-t)+dy*t))
    if part=='cane':
        grip=transform((24,20),'right_hand',p,model)
        t=max(0,min(1,(y-20)/10))
        return (round(x+(grip[0]-24)*(1-t)+p['rx']*t),round(y+(grip[1]-20)*(1-t)))
    raise ValueError(part)


def draw_op(draw,op,p,model):
    xy=op['xy'];part=op['part'];kind=op['op'];kw=op['kw']
    tr=lambda pt:transform(pt,part,p,model)
    if kind=='point':draw.point(tr(xy),**kw)
    elif kind=='rectangle':
        x0,y0,x1,y1=xy
        pts=[tr(q) for q in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]]
        if part in {'left_arm','right_arm','left_hand','right_hand'}:
            draw.polygon(pts,**kw)
        else:
            xs,ys=zip(*pts);draw.rectangle((min(xs),min(ys),max(xs),max(ys)),**kw)
    else:getattr(draw,kind)([tr(q) for q in xy],**kw)


def poncho_sleeves(draw,p,model):
    for part,pts in [('left_arm',[(9,17),(11,18),(10,24),(7,25),(6,22)]),
                     ('right_arm',[(21,17),(23,18),(26,23),(25,25),(22,23)])]:
        tr=[transform(q,part,p,model) for q in pts]
        core.polygon(draw,tr,9)
        draw.line(tr[:3],fill=8)


def motion(model,mode,f,ops,base):
    if f==0 or (mode=='caminar' and f==4):return base.copy()
    p=pose(mode,f,model)
    im=core.blank();d=ImageDraw.Draw(im)
    sleeves=False
    for op in ops:
        if model==3 and not sleeves and op['part']=='torso':
            poncho_sleeves(d,p,model);sleeves=True
        draw_op(d,op,p,model)
    if model in FEMALE:
        # Shoes peek out alternately from beneath the hem, rather than stretching the dress.
        for op in ops:
            if op['part']=='shoes':draw_op(d,op,p,model)
    im.info['transparency']=0
    return im


def rgba(im):
    im.info['transparency']=0
    return im.convert('RGBA')


def preview(im,scale=8):
    src=rgba(im);bg=Image.new('RGB',im.size,BG);bg.paste(src,(0,0),src)
    return bg.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)


def gif(path,frames,ms):
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=ms,loop=0,
                   disposal=2,optimize=False)


def sheet(frames,cols=4):
    im=core.blank((32*cols,32*math.ceil(len(frames)/cols)))
    for f,frame in enumerate(frames):core.paste(im,frame,((f%cols)*32,(f//cols)*32))
    return im


def gallery(all_frames,mode,t):
    im=Image.new('RGB',(768,592),BG);d=ImageDraw.Draw(im);d.fontmode='1'
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
    for m,name in enumerate(core.NAMES):
        count,ms=MODES[mode];f=(t//ms)%count
        frame=rgba(all_frames[m][mode][f]).resize((256,256),Image.Resampling.NEAREST)
        x=m%3*256;y=m//3*296;im.paste(frame,(x,y),frame)
        title=f'{m+1:02d} {core.LABELS[m]}'
        d.text((x+(256-d.textlength(title,font=font))/2,y+266),title,font=font,fill=(244,231,202))
    return im


def overview(all_frames,t):
    im=Image.new('RGB',(768,532),BG);d=ImageDraw.Draw(im);d.fontmode='1'
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
    for m,label in enumerate(['01 Vestido','02 Traje','03 Chalina','04 Poncho','05 Falda azul','06 Falda roja']):
        d.text((m*128+(128-d.textlength(label,font=font))/2,5),label,font=font,fill=(244,231,202))
    for row,mode in enumerate(['idle','caminar','baile']):
        y=27+row*168
        d.text((8,y),mode.upper(),font=font,fill=(244,231,202))
        count,ms=MODES[mode]
        for m in range(6):
            frame=all_frames[m][mode][(t//ms)%count]
            fg=rgba(frame).resize((128,128),Image.Resampling.NEAREST)
            im.paste(fg,(m*128,y+20),fg)
    return im


def spriteframes_resource(name):
    lines=['[gd_resource type="SpriteFrames" load_steps=36 format=3]','']
    for n,mode in enumerate(MODES):
        lines.append(f'[ext_resource type="Texture2D" path="res://aldeanos_quitenos_animaciones_32x32/{name}/{name}_{mode}_32x32.png" id="{n+1}_{mode}"]')
    lines.append('')
    for n,(mode,(count,ms)) in enumerate(MODES.items()):
        for f in range(count):
            lines.extend([f'[sub_resource type="AtlasTexture" id="Atlas_{mode}_{f:02d}"]',
                f'atlas = ExtResource("{n+1}_{mode}")',f'region = Rect2({f%4*32}, {f//4*32}, 32, 32)',''])
    lines.extend(['[resource]','animations = ['])
    for n,(mode,(count,ms)) in enumerate(MODES.items()):
        lines.append('{"frames": [')
        for f in range(count):
            lines.append('{"duration": 1.0, "texture": SubResource("Atlas_'+mode+f'_{f:02d}")'+'}'+(',' if f<count-1 else ''))
        lines.append('], "loop": true, "name": &"'+mode+'", "speed": '+str(1000/ms)+'}'+(',' if n<len(MODES)-1 else ''))
    lines.extend([']',''])
    return '\n'.join(lines)


def export():
    OUT.mkdir(parents=True,exist_ok=True)
    all_frames=[];characters=[];general=core.blank((512,384))
    for model,name in enumerate(core.NAMES):
        base=core.RENDERERS[model]();ops=capture(model)
        folder=OUT/name;folder.mkdir(exist_ok=True)
        base.save(folder/f'{name}_base_32x32.png',transparency=0)
        modes={};meta=[];combined=[]
        for mode,(count,ms) in MODES.items():
            path=folder/mode;(path/'frames').mkdir(parents=True,exist_ok=True)
            frames=[idle.render(model,f,base) if mode=='idle' else motion(model,mode,f,ops,base) for f in range(count)]
            for f,im in enumerate(frames):
                a=np.array(rgba(im))
                assert a.shape==(32,32,4) and set(np.unique(a[:,:,3]))=={0,255}
                im.save(path/'frames'/f'{mode}_{f:02d}.png',transparency=0)
                offset=0 if mode=='idle' else 8 if mode=='caminar' else 16
                global_f=offset+f
                core.paste(general,im,((global_f%16)*32,(model*2+global_f//16)*32))
            s=sheet(frames)
            s.save(folder/f'{name}_{mode}_32x32.png',transparency=0)
            gif(folder/f'{name}_{mode}_animado_8x.gif',[preview(im) for im in frames],ms)
            modes[mode]=frames;combined+=frames
            meta.append({'name':mode,'file':f'{name}/{name}_{mode}_32x32.png','frames':count,
                         'columns':4,'rows':count//4,'frame_size':[32,32],
                         'duration_ms':ms,'fps':1000/ms,'loop':True,
                         'unique_frames':len({im.tobytes() for im in frames})})
        sheet(combined,8).save(folder/f'{name}_todas_32x32.png',transparency=0)
        (folder/f'{name}_spriteframes.tres').write_text(spriteframes_resource(name),encoding='utf-8')
        characters.append({'name':name,'label':core.LABELS[model],'animations':meta,
                           'all_sheet':f'{name}/{name}_todas_32x32.png',
                           'all_sheet_layout':'8 columnas: fila 0 idle, fila 1 caminar, filas 2 y 3 baile',
                           'godot':f'{name}/{name}_spriteframes.tres'})
        all_frames.append(modes)
    general.save(OUT/'aldeanos_animaciones_atlas_32x32.png',transparency=0)
    for mode,(count,ms) in MODES.items():
        loop=[gallery(all_frames,mode,t*ms) for t in range(count)]
        gif(OUT/f'aldeanos_{mode}_juntos_8x.gif',loop,ms)
        loop[0].save(OUT/f'aldeanos_{mode}_vista_8x.png')
    gif(OUT/'aldeanos_idle_caminar_baile_vista.gif',[overview(all_frames,t) for t in range(0,4800,100)],100)
    overview(all_frames,300).save(OUT/'aldeanos_animaciones_vista.png')
    data={'characters':characters,'native_frame_size':[32,32],'transparent_background':True,
          'texture_filter':'nearest','view':'Frontal, conservando la vista de los modelos aprobados.',
          'atlas':{'file':'aldeanos_animaciones_atlas_32x32.png','columns':16,'rows':12,
                   'layout':'Dos filas por personaje. Primera: idle (8) + caminar (8). Segunda: baile (16).'}}
    (OUT/'animaciones.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'LEEME.txt').write_text(
        'SEIS ALDEANOS QUITEÑOS — IDLE, CAMINAR Y BAILE\n\n'
        'Cuatro aldeanas con los ojos aprobados y los dos aldeanos originales.\n'
        'Cada cuadro mide 32×32 píxeles reales, con transparencia y colores sólidos.\n'
        'Se conservan las caras con su fila superior de ojos y la ropa de cada modelo.\n'
        'La caminata conserva la orientación frontal de los modelos.\n\n'
        'IDLE: 8 cuadros, 150 ms por cuadro (6.67 FPS).\n'
        'Respiración suave, manos, ropa, trenzas y cabello con pequeños desfases.\n'
        'CAMINAR: 8 cuadros, 100 ms por cuadro (10 FPS).\n'
        'Pasos alternados, rodillas y brazos en contratiempo; la ropa acompaña.\n'
        'BAILE: 16 cuadros, 100 ms por cuadro (10 FPS).\n'
        'Pasos laterales, talones levantados y brazos que se alternan al ritmo.\n'
        'El caballero conserva el bastón y lo usa de apoyo mientras baila.\n\n'
        'ARCHIVOS\n'
        'Cada carpeta de personaje contiene los tres PNG de animación,\n'
        'sus tres GIF de vista, el modelo base y una hoja con todos los cuadros.\n'
        'En cada subcarpeta de animación están los PNG individuales de los cuadros.\n'
        'Las hojas individuales se dividen en 4 columnas: idle/caminar 4×2, baile 4×4.\n'
        'La hoja de todas las poses de un personaje usa 8 columnas y 4 filas.\n'
        'El atlas general usa 16 columnas y 12 filas: dos filas por personaje.\n'
        'Los GIF son vistas ampliadas, no las texturas que se importan en Godot.\n\n'
        'GODOT\n'
        'Copia esta carpeta completa a la raíz de tu proyecto para que quede\n'
        'res://aldeanos_quitenos_animaciones_32x32/.\n'
        'En AnimatedSprite2D, arrastra el archivo *_spriteframes.tres del personaje\n'
        'a Sprite Frames. Ya incluye idle, caminar y baile con su velocidad y bucle.\n'
        'Usar Texture Filter: Nearest y escalas enteras.\n'
        'Estas animaciones no desplazan al personaje por el mapa: el movimiento\n'
        'de CharacterBody2D se controla desde el script del juego.\n\n'
        'crear_animaciones.py reproduce los dibujos a partir de crear_modelos.py\n'
        'y crear_idles.py. Requiere Pillow y NumPy.\n',encoding='utf-8')
    for source,target in [(Path(__file__),'crear_animaciones.py'),(CORE_PATH,'crear_modelos.py'),(IDLE_PATH,'crear_idles.py')]:
        if source.resolve()!=(OUT/target).resolve():shutil.copy2(source,OUT/target)
    # Contactos de poses para comprobar pies, brazos y continuidad del vestuario.
    contact=core.blank((32*8,32*12))
    for model in range(6):
        for row,mode in enumerate(['caminar','baile']):
            for col,f in enumerate([0,1,2,3,4,5,6,7] if mode=='caminar' else [0,2,3,4,6,8,10,12]):
                core.paste(contact,all_frames[model][mode][f],(col*32,(model*2+row)*32))
    (ROOT/'tmp').mkdir(exist_ok=True)
    preview(contact,3).save(ROOT/'tmp/aldeanos_movimientos_revision.png')
    archive=ROOT/'aldeanos_quitenos_animaciones_32x32_assets.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for path in sorted(OUT.rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts:z.write(path,Path(OUT.name)/path.relative_to(OUT))
    print(json.dumps({'characters':6,'animations':['idle','caminar','baile'],'frames_each':[8,8,16],
                      'unique':[[a['unique_frames'] for a in c['animations']] for c in characters],
                      'native_size':[32,32],'zip_bytes':archive.stat().st_size}))


if __name__=='__main__':export()
