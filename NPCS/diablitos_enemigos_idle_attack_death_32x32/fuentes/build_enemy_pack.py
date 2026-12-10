from pathlib import Path
import json
import math
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'diablitos_enemigos_32x32'
OUT.mkdir(exist_ok=True)
SOURCES = json.loads((ROOT / 'enemy_sources.json').read_text())
REFERENCE = Image.open(ROOT / 'diablo_idle_partes_32x32/frames/idle_00.png')
COLORS = [tuple(REFERENCE.getpalette()[i:i+3]) for i in range(0, 69, 3)] + [
    (67, 77, 72), (111, 126, 113), (174, 190, 163),
    (73, 33, 56), (112, 48, 79), (146, 77, 104),
    (119, 108, 109), (163, 149, 137), (146, 92, 60),
]
PAL = [c for rgb in COLORS for c in rgb] + [0] * (768 - len(COLORS) * 3)
Y, X = np.indices((32, 32))
BG = (105, 116, 109)
SPECS = [
    {'id': '01_navajero', 'name': 'Navajero', 'role': 'Corte de machete', 'max_size': [26, 24], 'floor': 29},
    {'id': '02_lancero', 'name': 'Lancero', 'role': 'Estocada', 'max_size': [24, 27], 'floor': 29},
    {'id': '03_escudero', 'name': 'Escudero', 'role': 'Golpe de escudo', 'max_size': [27, 25], 'floor': 29},
    {'id': '04_bruto', 'name': 'Bruto', 'role': 'Martillazo', 'max_size': [27, 27], 'floor': 29},
    {'id': '05_hechicero', 'name': 'Hechicero', 'role': 'Bola de fuego', 'max_size': [26, 24], 'floor': 29},
    {'id': '06_alado', 'name': 'Alado', 'role': 'Embestida aérea', 'max_size': [29, 20], 'floor': 25},
]
ALLOWED = {
    '01_navajero': [1,2,3,4,5,6,8,9,10,12,13,14,17,18,22,23,24,25,31],
    '02_lancero': [1,2,3,4,5,6,8,9,10,12,13,14,16,17,18,22,23,24,25,31],
    '03_escudero': [1,2,3,4,5,6,8,9,10,12,13,14,17,18,22,23,24,25,29,30,31],
    '04_bruto': [1,2,3,4,5,6,8,9,10,11,12,13,14,17,18,22,29,30,31],
    '05_hechicero': [1,2,3,4,5,6,8,9,10,12,13,17,18,19,20,21,22,26,27,28],
    '06_alado': [1,2,3,4,5,6,8,9,10,11,12,13,17,18,22,26,27],
}


def indexed(a=None, size=(32, 32)):
    im = Image.fromarray(a.astype(np.uint8), 'P') if a is not None else Image.new('P', size)
    im.putpalette(PAL)
    im.info['transparency'] = 0
    return im


def paste(dst, src, dx=0, dy=0):
    a, b = np.array(dst), np.array(src)
    sy, sx = np.where(b > 0)
    tx, ty = sx + dx, sy + dy
    inside = (tx >= 0) & (tx < a.shape[1]) & (ty >= 0) & (ty < a.shape[0])
    assert np.all(inside), (dx, dy)
    a[ty, tx] = b[sy, sx]
    return indexed(a)


def load_base(spec, source):
    p = Path(source['path'])
    if not p.is_absolute():
        p = ROOT / p
    image = Image.open(p).convert('RGBA')
    pixels = np.array(image)
    opaque = pixels[:, :, 3] >= 128
    ys, xs = np.where(opaque)
    crop = image.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    mw, mh = spec['max_size']
    factor = min(mw / crop.width, mh / crop.height)
    size = (round(crop.width * factor), round(crop.height * factor))
    small = np.array(crop.resize(size, Image.Resampling.NEAREST))
    rgb = small[:, :, :3].astype(np.int32)
    candidates = ALLOWED[spec['id']]
    palette_rgb = np.array([COLORS[i] for i in candidates], np.int32)
    distance = ((rgb[:, :, None, :] - palette_rgb[None, None, :, :]) ** 2).sum(3)
    values = np.array(candidates, np.uint8)[distance.argmin(2)]
    values[small[:, :, 3] < 128] = 0
    a = np.zeros((32, 32), np.uint8)
    left = (32 - size[0]) // 2
    top = spec['floor'] - size[1] + 1
    a[top:top + size[1], left:left + size[0]] = values
    return a


BASES = {spec['id']: load_base(spec, source) for spec, source in zip(SPECS, SOURCES)}
# Keep the small yellow eye readable after the native-grid conversion.
BASES['04_bruto'][13, 20] = 18

FX_OFFSET = (16, 0)
FACE = {
    '01_navajero': (13, 6, 22, 16), '02_lancero': (14, 4, 22, 14),
    '03_escudero': (12, 5, 22, 15), '04_bruto': (14, 4, 24, 15),
    '05_hechicero': (10, 6, 22, 19), '06_alado': (12, 8, 22, 20),
}
CHEST = {
    '01_navajero': (11, 17, 17, 23), '02_lancero': (15, 15, 20, 22),
    '03_escudero': (17, 16, 22, 23), '04_bruto': (12, 16, 23, 23),
    '05_hechicero': (10, 20, 20, 26),
}
TAIL = {
    '01_navajero': (4, 15, 7, 23), '02_lancero': (8, 21, 10, 25),
    '03_escudero': (3, 21, 6, 25), '04_bruto': (4, 24, 7, 27),
    '05_hechicero': (4, 24, 7, 28), '06_alado': (7, 22, 10, 25),
}
ATTACK_TIMES = {
    '01_navajero': [100,70,80,100,40,40,70,80,70,80,90,140],
    '02_lancero': [100,80,80,100,50,50,70,80,80,90,100,140],
    '03_escudero': [100,80,100,100,50,50,80,90,90,100,100,150],
    '04_bruto': [100,100,100,160,80,60,60,90,100,100,110,160],
    '05_hechicero': [100,100,120,140,120,60,80,90,100,100,100,160],
    '06_alado': [100,80,80,110,60,60,60,80,90,100,100,140],
}


def rect(box):
    x0,y0,x1,y1 = box
    return (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)


def move_mask(a, mask, dx=0, dy=0):
    out = a.copy()
    mask = mask & (a > 0)
    sy, sx = np.where(mask)
    tx, ty = sx + dx, sy + dy
    assert np.all((tx >= 0) & (tx < 32) & (ty >= 0) & (ty < 32))
    out[mask] = 0
    out[ty,tx] = a[sy,sx]
    return out


def extract(a, mask):
    layer = np.zeros_like(a)
    layer[mask] = a[mask]
    return layer


def transformed(layer, src_pivot, dst_pivot, degrees=0):
    # Inverse nearest-neighbour sampling, only for articulated native layers.
    radians = math.radians(degrees)
    c,s = math.cos(radians), math.sin(radians)
    rotation = np.array([[c,-s],[s,c]])
    sy,sx = np.where(layer > 0)
    coords = np.column_stack((sx,sy)).astype(float)
    dest = np.array(dst_pivot, float)
    forward = (coords - np.array(src_pivot)) @ rotation.T + dest
    lo,hi = np.rint(forward).min(0),np.rint(forward).max(0)
    adjustment = np.maximum(0,-lo) - np.maximum(0,hi-31)
    dest += adjustment
    px,py = src_pivot
    dx,dy = dest
    matrix = (c,s,px-c*dx-s*dy,-s,c,py+s*dx-c*dy)
    im = indexed(layer).transform((32,32), Image.Transform.AFFINE, matrix,
                                  Image.Resampling.NEAREST, fillcolor=0)
    im.putpalette(PAL)
    im.info['transparency'] = 0
    return np.array(im), tuple(np.rint(dest).astype(int))


def body_pose(a, lean=0, drop=0):
    out = np.zeros_like(a)
    # Keep planted feet and lower legs fixed while the shoulders brace.
    out[Y >= 25] = a[Y >= 25]
    sy,sx = np.where((a > 0) & (Y < 25))
    tx,ty = sx+lean,sy+drop
    assert np.all((tx>=0)&(tx<32)&(ty>=0)&(ty<32)),(lean,drop)
    out[ty,tx] = a[sy,sx]
    return indexed(out)


def arm(im, shoulder, elbow, hand, thick=False, claws=True):
    d = ImageDraw.Draw(im)
    width = 3 if thick else 2
    d.line([shoulder,elbow,hand],fill=1,width=width+2)
    d.line([shoulder,elbow],fill=5,width=width)
    d.line([elbow,hand],fill=4,width=max(1,width-1))
    d.point((shoulder[0],shoulder[1]),fill=6)
    d.rectangle((hand[0]-1,hand[1]-1,hand[0]+1,hand[1]+1),fill=1)
    d.rectangle((hand[0]-1,hand[1]-1,hand[0],hand[1]),fill=5)
    d.point(hand,fill=3)
    if claws:
        d.point((hand[0]+1,hand[1]-1),fill=17)


def fingers(im, hand, claws=True):
    d = ImageDraw.Draw(im)
    x,y = hand
    d.rectangle((x-1,y-1,x+1,y+1),fill=1)
    d.rectangle((x-1,y-1,x,y),fill=5)
    d.point((x,y),fill=3)
    if claws:
        d.point((x+1,y-1),fill=17)


def fire(im, cx, bottom, height=3, phase=0):
    patterns = {
        2: ['o','y'], 3: ['.o.','oyo','.y.'],
        4: ['.o.','oyo','oyy','.y.'],
        5: ['..o..','.yo..','oyy.o','.yyy.','..y..'],
    }
    pat = patterns[height]
    d = ImageDraw.Draw(im)
    for r,line in enumerate(pat):
        for col,v in enumerate(line):
            if v=='.': continue
            x = cx+col-len(line)//2+(phase%2 if r==0 and height>=4 else 0)
            y = bottom-len(pat)+1+r
            assert 0<=x<32 and 0<=y<32
            d.point((x,y),fill=18 if v=='y' else 20)


def fx_line(im, world_points, color=25, width=1):
    points = [(x-FX_OFFSET[0],y) for x,y in world_points]
    assert all(0<=x<32 and 0<=y<32 for x,y in points),points
    ImageDraw.Draw(im).line(points,fill=color,width=width)


def bat_pose(phase=0, flare=False, fold=0):
    a = BASES['06_alado']
    left = (X <= 11) & (Y <= 20)
    right = (X >= 22) & (Y <= 21)
    body = a.copy()
    body[left | right] = 0
    im = indexed()
    angle = [0,5,8,5,0,-5,-8,-5][phase%8]
    if flare: angle *= 1.5
    l,_ = transformed(extract(a,left),(12,17),(12+fold,17),angle)
    r,_ = transformed(extract(a,right),(22,17),(22-fold,17),-angle)
    im = paste(im,l)
    im = paste(im,r)
    im = paste(im,body)
    result = np.array(im)
    head = rect(FACE['06_alado']) & (a > 0)
    result[head] = a[head]
    return result


def idle_frames(spec):
    key = spec['id']
    base = BASES[key]
    frames = []
    for i in range(8):
        if i==0:
            frames.append(base.copy())
            continue
        if key=='06_alado':
            a = bat_pose(i)
        else:
            a = move_mask(base,rect(CHEST[key]),dy=[0,0,-1,-1,0,0,1,0][i])
            # Preserve the skin or cloth behind a moving chest fold. A breath
            # must never open a transparent stripe through the torso.
            gaps = rect(CHEST[key]) & (base > 0) & (a == 0)
            a[gaps] = base[gaps]
        a = move_mask(a,rect(TAIL[key]),dy=[0,1,1,0,-1,-1,0,0][i])
        if key=='05_hechicero':
            clear = (X>=23)&(Y<=18)&np.isin(a,[18,19,20,21])
            a[clear] = 0
            im = indexed(a)
            fire(im,25,17,[3,3,4,4,3,3,4,3][i],i)
            a = np.array(im)
        face = rect(FACE[key]) & (base > 0)
        a[face] = base[face]
        a[28:30] = base[28:30]
        frames.append(a)
    return frames


def navajero_attack(i):
    key = '01_navajero'; base = BASES[key]
    if i in (0,11): return base.copy(),np.zeros_like(base)
    weapon_mask = (X>=21)&(Y>=19)&(Y<=26)
    weapon = extract(base,weapon_mask)
    body = base.copy();body[weapon_mask] = 0
    body[(X>=18)&(X<=22)&(Y>=20)&(Y<=25)] = 0
    lean = [0,0,-1,-1,0,1,1,1,0,0,0,0][i]
    drop = [0,0,0,-1,-1,0,1,1,0,0,0,0][i]
    hands = [(21,23),(20,22),(19,20),(20,19),(22,19),(23,22),(23,24),(21,24),(20,23),(21,23),(21,23),(21,23)]
    angles = [0,-20,-65,-90,-30,45,70,55,20,0,0,0]
    layer,hand = transformed(weapon,(21,23),hands[i],angles[i])
    im = body_pose(body,lean,drop)
    arm(im,(17+lean,19+drop),(19+lean,21+drop),hand)
    im = paste(im,layer);fingers(im,hand)
    effect = indexed()
    if i in (4,5,6):
        paths = {4:[(25,16),(28,18),(30,21)],5:[(26,17),(30,20),(30,25),(27,27)],6:[(30,23),(28,27),(25,28)]}
        fx_line(effect,paths[i],25)
        if i==5: fx_line(effect,[(27,19),(29,21),(29,24)],24)
    return np.array(im),np.array(effect)


def spear(im,hand,degrees):
    theta = math.radians(degrees)
    u = np.array([math.sin(theta),-math.cos(theta)])
    cross = np.array([math.cos(theta),math.sin(theta)])
    pivot = np.array(hand,float)
    root = pivot+9*u;butt=pivot-12*u
    points = [root+4*u,root+1.5*u+1.6*cross,root-1*u,root+1.5*u-1.6*cross]
    rounded = [tuple(np.rint(p).astype(int)) for p in points]
    assert all(0<=x<32 and 0<=y<32 for x,y in rounded),rounded
    d = ImageDraw.Draw(im)
    d.line([tuple(np.rint(butt).astype(int)),tuple(np.rint(root).astype(int))],fill=1,width=3)
    d.line([tuple(np.rint(butt).astype(int)),tuple(np.rint(root).astype(int))],fill=13,width=1)
    d.polygon(rounded,fill=25,outline=1)
    d.line([rounded[0],tuple(np.rint(root).astype(int))],fill=17,width=1)


def lancero_attack(i):
    key='02_lancero';base=BASES[key]
    if i in (0,11):return base.copy(),np.zeros_like(base)
    body=base.copy();body[4:30,9:14]=0
    tail=(X<=13)&(Y>=21)&np.isin(base,[2,3,4,5,6])
    body[tail]=base[tail]
    lean=[0,0,-1,-1,0,1,1,1,0,0,0,0][i]
    drop=[0,0,0,1,1,0,0,1,1,0,0,0][i]
    hand=[(11,17),(11,17),(12,17),(14,18),(16,18),(17,18),(18,18),(17,18),(15,18),(13,17),(11,17),(11,17)][i]
    angle=[0,10,35,65,85,90,90,85,65,35,0,0][i]
    im=body_pose(body,lean,drop)
    arm(im,(16+lean,16+drop),(14+lean,20+drop),hand)
    spear(im,hand,angle);fingers(im,hand)
    effect=indexed()
    if i in (5,6):
        fx_line(effect,[(29,15),(33,15)],25)
        fx_line(effect,[(30,21),(35,21)],23)
    elif i==7:
        fx_line(effect,[(33,17),(36,18)],25)
    return np.array(im),np.array(effect)


def escudero_attack(i):
    key='03_escudero';base=BASES[key]
    if i in (0,11):return base.copy(),np.zeros_like(base)
    mask=(X>=9)&(X<=19)&(Y>=15)&(Y<=26)
    shield=extract(base,mask)
    body=base.copy();body[mask]=0
    under=indexed(body);d=ImageDraw.Draw(under)
    d.polygon([(13,15),(18,16),(19,22),(16,25),(12,23)],fill=3,outline=1)
    body=np.array(under)
    lean=[0,-1,-1,0,1,2,2,1,0,0,0,0][i]
    drop=[0,0,1,1,1,0,1,1,1,0,0,0][i]
    push=[0,-1,-1,0,2,4,4,2,1,0,0,0][i]
    rise=[0,0,0,-1,-1,-1,0,0,0,0,0,0][i]
    im=body_pose(body,lean,drop)
    target=(14+lean+push,21+rise)
    arm(im,(11+lean,17+drop),(11+lean,21+drop),target)
    shield,_=transformed(shield,(14,21),target,[-0,-3,-5,-3,0,0,0,0,0,0,0,0][i])
    im=paste(im,shield)
    effect=indexed()
    if i in (5,6,7):
        d=ImageDraw.Draw(effect)
        points={5:[(28,18),(30,20),(29,23)],6:[(30,17),(32,20),(31,24)],7:[(32,17),(34,22)]}[i]
        for x,y in points:
            d.point((x-16,y),fill=17 if i==5 else 25)
    return np.array(im),np.array(effect)


def bruto_attack(i):
    key='04_bruto';base=BASES[key]
    if i in (0,11):return base.copy(),np.zeros_like(base)
    mask=((X<=12)&(Y<=12))|((X>=9)&(X<=14)&(Y>=8)&(Y<=14))
    hammer=extract(base,mask)
    body=base.copy();body[mask]=0
    body[(X<=13)&(Y>=14)&(Y<=21)]=0
    lean=[0,0,-1,-1,0,1,1,1,1,0,0,0][i]
    drop=[0,0,0,0,0,0,1,2,1,1,0,0][i]
    grips=[(13,13),(13,13),(14,14),(14,15),(15,15),(16,15),(17,19),(17,21),(16,18),(14,15),(13,13),(13,13)]
    angles=[0,0,25,50,80,110,140,150,120,65,15,0]
    weapon,hand=transformed(hammer,(13,13),grips[i],angles[i])
    im=body_pose(body,lean,drop)
    arm(im,(13+lean,16+drop),(13+lean,19+drop),hand,thick=True)
    im=paste(im,weapon);fingers(im,hand)
    effect=indexed()
    if i in (6,7,8,9):
        d=ImageDraw.Draw(effect)
        sets={6:[(25,28),(28,28),(30,29)],7:[(23,29),(27,30),(31,28),(33,29)],8:[(22,28),(29,29),(34,27)],9:[(29,27),(35,26)]}
        for x,y in sets[i]:
            d.point((x-16,y),fill=30 if i<8 else 29)
    return np.array(im),np.array(effect)


def hechicero_attack(i):
    key='05_hechicero';base=BASES[key]
    if i in (0,11):return base.copy(),np.zeros_like(base)
    body=base.copy()
    body[(X>=23)&(Y<=18)&np.isin(body,[18,19,20,21])]=0
    lean=[0,0,-1,-1,-1,1,1,0,0,0,0,0][i]
    im=body_pose(body,lean,0)
    if i<=4:
        fire(im,25+lean,17,[3,3,4,5,5][i],i)
    elif i>=9:
        fire(im,25,17,2 if i==9 else 3,i)
    effect=indexed()
    if 5<=i<=10:
        world_x={5:29,6:33,7:37,8:41,9:44,10:45}[i]
        if i<=8:
            fire(effect,world_x-16,18,5 if i<8 else 4,i)
            d=ImageDraw.Draw(effect)
            d.point((world_x-19,16),fill=20)
            d.point((world_x-20,20),fill=21)
        else:
            d=ImageDraw.Draw(effect)
            for dx,dy in [(-2,-3),(1,0),(-2,4)]:
                d.point((world_x-16+dx,17+dy),fill=20 if i==9 else 21)
    return np.array(im),np.array(effect)


def alado_attack(i):
    key='06_alado';base=BASES[key]
    if i in (0,11):return base.copy(),np.zeros_like(base)
    dx=[0,-1,-1,0,1,2,3,2,1,0,0,0][i]
    dy=[0,-1,-2,-2,-1,0,1,2,2,1,0,0][i]
    folded=2 if 4<=i<=8 else 0
    a=bat_pose([0,2,3,2,1,5,6,5,4,3,1,0][i],flare=True,fold=folded)
    im=indexed()
    im=paste(im,a,dx,dy)
    if i in (5,6,7):
        d=ImageDraw.Draw(im)
        d.line([(23,20+dy),(26+min(dx,2),20+dy)],fill=1,width=3)
        d.line([(23,20+dy),(26+min(dx,2),20+dy)],fill=5,width=1)
        d.point((28+min(dx,1),20+dy),fill=17)
    effect=indexed()
    if i in (5,6,7):
        fx_line(effect,[(30,18),(33,21),(31,24)],17 if i==6 else 25)
    return np.array(im),np.array(effect)


ATTACKERS={'01_navajero':navajero_attack,'02_lancero':lancero_attack,
           '03_escudero':escudero_attack,'04_bruto':bruto_attack,
           '05_hechicero':hechicero_attack,'06_alado':alado_attack}


def save_sheet(folder, name, frames):
    rows=math.ceil(len(frames)/4)
    sheet=np.zeros((rows*32,128),np.uint8)
    (folder/'frames'/name).mkdir(parents=True,exist_ok=True)
    for i,a in enumerate(frames):
        row,col=divmod(i,4)
        sheet[row*32:(row+1)*32,col*32:(col+1)*32]=a
        indexed(a).save(folder/'frames'/name/f'{name}_{i:02d}.png',transparency=0)
    filename=f'{folder.name}_{name}_32x32.png'
    indexed(sheet).save(folder/filename,transparency=0)
    assert all(a.shape==(32,32) and a.dtype==np.uint8 for a in frames)
    assert all(set(np.unique(a))<=set(range(len(COLORS))) for a in frames)
    rgba=np.array(indexed(sheet).convert('RGBA'))
    assert set(np.unique(rgba[:,:,3]))<={0,255}
    return filename


def composited(body,effect=None):
    im=indexed(size=(48,32))
    im=paste(im,body)
    if effect is not None: im=paste(im,effect,*FX_OFFSET)
    return im


def save_gif(path,frames,times,scale=8,pause=False):
    palette=PAL.copy();palette[:3]=list(BG)
    images=[]
    for a in frames:
        p=a.resize((a.width*scale,a.height*scale),Image.Resampling.NEAREST)
        p.putpalette(palette);p.info.pop('transparency',None)
        images.append(p)
    display=times.copy()
    if pause:
        display[0]=220;display[-1]=650
    images[0].save(path,save_all=True,append_images=images[1:],duration=display,
                   loop=0,disposal=2,background=0,optimize=False)


def font(size,bold=False):
    name='DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/'+name,size)


def gallery_frame(items,title):
    # Labels sit outside the sprites; all sprite cells use exact 6x scaling.
    view=Image.new('RGB',(888,570),BG)
    d=ImageDraw.Draw(view)
    d.fontmode='1'
    d.text((22,12),title,font=font(22,True),fill=COLORS[17])
    for j,(spec,item) in enumerate(zip(SPECS,items)):
        row,col=divmod(j,3)
        left=col*296+4;top=46+row*260
        rgba=item.convert('RGBA').resize((288,192),Image.Resampling.NEAREST)
        view.paste(rgba,(left,top),rgba)
        d.text((col*296+22,top+194),spec['name'],font=font(19,True),fill=COLORS[17])
        d.text((col*296+22,top+219),spec['role'],font=font(15),fill=(213,217,204))
    return view


def run_pack():
    base_exports()
    animations={}
    for spec in SPECS:
        key=spec['id'];folder=OUT/key;folder.mkdir(exist_ok=True)
        idle=idle_frames(spec)
        pairs=[ATTACKERS[key](i) for i in range(12)]
        attack=[p[0] for p in pairs];effects=[p[1] for p in pairs]
        names={'idle':save_sheet(folder,'idle',idle),
               'attack':save_sheet(folder,'attack',attack),
               'attack_fx':save_sheet(folder,'attack_fx',effects)}
        idle_composites=[composited(a) for a in idle]
        attack_composites=[composited(a,f) for a,f in zip(attack,effects)]
        save_gif(folder/f'{key}_idle_8x.gif',idle_composites,[100]*8)
        save_gif(folder/f'{key}_attack_8x.gif',attack_composites,ATTACK_TIMES[key],pause=True)
        assert np.array_equal(attack[0],BASES[key]) and np.array_equal(attack[-1],BASES[key])
        assert not np.any(effects[0]) and not np.any(effects[-1])
        assert len({a.tobytes() for a in idle})>=4,key
        assert len({a.tobytes() for a in attack})>=8,key
        for a in idle:
            head=rect(FACE[key]) & (BASES[key] > 0)
            assert np.array_equal(a[head],BASES[key][head]),key
        meta={'id':key,'name':spec['name'],'suggested_attack':spec['role'],
              'frame_width':32,'frame_height':32,'columns':4,
              'pixel_filter':'nearest','alpha':'binary','palette':'../paleta_comun.png',
              'animations':{
                  'idle':{'sheet':names['idle'],'frames':8,'rows':2,'loop':True,'frame_duration_ms':100},
                  'attack':{'sheet':names['attack'],'frames':12,'rows':3,'loop':False,
                            'frame_durations_ms':ATTACK_TIMES[key],
                            'effects_sheet':names['attack_fx'],'effects_offset':list(FX_OFFSET),
                            'active_frames':[5,6] if key!='04_bruto' else [6,7]},
              }}
        (folder/'sprite.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
        animations[key]={'idle':idle,'attack':attack,'fx':effects,
                         'idle_composites':idle_composites,'attack_composites':attack_composites,
                         'metadata':meta}
    # Simultaneous idle previews, eight native keys, exactly 100 ms per key.
    idle_views=[]
    for i in range(8):
        idle_views.append(gallery_frame([animations[s['id']]['idle_composites'][i] for s in SPECS],
                                        'DIABLITOS — IDLE'))
    idle_views[0].save(OUT/'diablitos_idle_vista.gif',save_all=True,append_images=idle_views[1:],
                       duration=[100]*8,loop=0,disposal=2,optimize=False)
    # Synchronize the comparison board by action phase; individual GIFs keep
    # their own precise anticipation and impact timings from the metadata.
    attack_views=[]
    for i in range(12):
        attack_views.append(gallery_frame([animations[s['id']]['attack_composites'][i] for s in SPECS],
                                          'DIABLITOS — ATTACK'))
    attack_views[0].save(OUT/'diablitos_attack_vista.gif',save_all=True,append_images=attack_views[1:],
                         duration=[300,100,110,150,70,70,100,100,110,110,120,750],
                         loop=0,disposal=2,optimize=False)
    gallery_frame([composited(BASES[s['id']]) for s in SPECS],'DIABLITOS — MODELOS').save(
        OUT/'diablitos_modelos_vista.png')
    # Per-model action strips for visual review of preparation, hit and recovery.
    review=Image.new('RGB',(768,864),BG)
    d=ImageDraw.Draw(review)
    for j,spec in enumerate(SPECS):
        d.text((4,j*144),spec['name'],font=font(13),fill=COLORS[17])
        for k,i in enumerate([0,3,5,7]):
            im=animations[spec['id']]['attack_composites'][i].convert('RGBA').resize((192,128),Image.Resampling.NEAREST)
            review.paste(im,(k*192,j*144+16),im)
    review.save(ROOT/'review_diablitos_attacks.png')
    # Swatches and manifest retain the shared palette and native import layout.
    swatches=np.array([list(range(1,len(COLORS)))],np.uint8)
    indexed(swatches).save(OUT/'paleta_comun.png')
    manifest={'models':[animations[s['id']]['metadata'] for s in SPECS],
              'native_size':[32,32],'model_count':6,'idle_frames_per_model':8,
              'attack_frames_per_model':12,'model_sheet':'diablitos_modelos_32x32.png',
              'model_sheet_columns':3,'model_sheet_rows':2}
    (OUT/'pack.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    (OUT/'LEEME.txt').write_text(
        'DIABLITOS PARA CANTUÑA — SEIS ENEMIGOS\n\n'
        'Cada enemigo tiene IDLE y ATTACK. Todos los cuadros son de 32×32.\n'
        'PNG con transparencia binaria y colores sólidos, sin suavizado.\n'
        'Las seis carpetas incluyen hojas, cuadros sueltos, vistas GIF y sprite.json.\n\n'
        'IDLE: 8 cuadros, 4 columnas y 2 filas; Loop activado, 100 ms por cuadro.\n'
        'ATTACK: 12 cuadros, 4 columnas y 3 filas; reproducir una vez.\n'
        'Tiempos por enemigo en su sprite.json. Los GIF individuales conservan esos tiempos.\n'
        'Los GIF de ataque hacen una pausa al final y se repiten para revisarlos.\n\n'
        'Cada ataque tiene una hoja FX de 32×32 por cuadro, sincronizada con el cuerpo.\n'
        'Colocar su AnimatedSprite2D en (16, 0) respecto al del personaje, ambos centrados.\n'
        'Así pueden avanzar proyectiles y estelas sin agrandar el sprite del personaje.\n'
        'Filtro Nearest en Godot. Orden: de izquierda a derecha y de arriba abajo.\n\n'
        'Navajero: corte rápido de machete. Lancero: estocada.\n'
        'Escudero: golpe de escudo. Bruto: martillazo contra el suelo.\n'
        'Hechicero: carga y dispara una bola de fuego. Alado: embestida con garras.\n'
        'Las acciones son assets visuales; el juego define daño, colisiones y aparición aleatoria.\n',encoding='utf-8')
    bundle=ROOT/'diablitos_enemigos_idle_attack_32x32.zip'
    with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(OUT))
        z.write(Path(__file__),'fuentes/build_enemy_pack.py')
        z.write(ROOT/'diablo_idle_partes_32x32/frames/idle_00.png',
                'fuentes/diablo_idle_partes_32x32/frames/idle_00.png')
        source_records=[]
        for source in SOURCES:
            source_records.append({**source,'path':f"ilustraciones/{source['key']}.png"})
            z.write(source['path'],f"fuentes/ilustraciones/{source['key']}.png")
        z.writestr('fuentes/enemy_sources.json',json.dumps(source_records,indent=2))
    with zipfile.ZipFile(bundle) as z:assert z.testzip() is None
    print(json.dumps({'models':6,'animations':12,'native_character_frames':120,
                      'frame_size':[32,32],'shared_palette':True,'checks':'passed',
                      'bundle':str(bundle)},indent=2))
    return animations


def base_exports():
    sheet = np.zeros((64, 96), np.uint8)
    for i, spec in enumerate(SPECS):
        folder = OUT / spec['id']
        folder.mkdir(exist_ok=True)
        a = BASES[spec['id']]
        indexed(a).save(folder / f"{spec['id']}_base_32x32.png", transparency=0)
        row, col = divmod(i, 3)
        sheet[row*32:(row+1)*32, col*32:(col+1)*32] = a
    indexed(sheet).save(OUT / 'diablitos_modelos_32x32.png', transparency=0)
    view = Image.new('RGB', (768, 512), BG)
    rgba = indexed(sheet).convert('RGBA').resize((768, 512), Image.Resampling.NEAREST)
    view.paste(rgba, (0, 0), rgba)
    view.save(ROOT / 'review_diablitos_base.png')
    # A coordinate grid for native layer selection during production only.
    grid = Image.new('RGB', (96*12, 64*12), BG)
    art = indexed(sheet).convert('RGBA').resize(grid.size, Image.Resampling.NEAREST)
    grid.paste(art, (0, 0), art)
    d = ImageDraw.Draw(grid)
    for x in range(0, grid.width, 12):
        d.line((x, 0, x, grid.height), fill=(132, 140, 133))
    for y in range(0, grid.height, 12):
        d.line((0, y, grid.width, y), fill=(132, 140, 133))
    grid.save(ROOT / 'review_diablitos_grid.png')


if __name__ == '__main__':
    run_pack()
