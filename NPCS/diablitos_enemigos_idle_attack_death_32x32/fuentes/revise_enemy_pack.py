from pathlib import Path
import importlib.util
import json
import math
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT=Path(__file__).resolve().parent
loader=importlib.util.spec_from_file_location('enemy_core',ROOT/'build_enemy_pack.py')
core=importlib.util.module_from_spec(loader);loader.loader.exec_module(core)
OUT=core.OUT
OLD={k:v.copy() for k,v in core.BASES.items()}
Y,X=np.indices((32,32))
BG=core.BG
IDLE_TIMES=[140]*8
TIMES={
    '01_navajero':[80,80,80,100,40,40,60,80,80,100,100,140],
    '02_lancero':[80,80,100,120,40,50,70,80,100,100,100,160],
    '03_escudero':[80,100,100,100,50,60,80,80,100,100,100,160],
    '04_bruto':[100,120,140,180,50,40,100,100,140,140,120,180],
    '05_hechicero':[100,120,140,160,100,50,70,100,100,100,100,160],
    '06_alado':[80,80,100,120,40,40,60,80,100,100,100,160],
}
REST={}
RIGS={}
TAILS={
    '01_navajero':[(12,24),(9,24),(6,22),(6,18),(7,17)],
    '02_lancero':[(15,25),(12,25),(9,24),(9,22),(8,22)],
    '03_escudero':[(11,25),(8,25),(5,24),(5,22),(4,22)],
    '04_bruto':[(12,26),(9,27),(6,26),(5,24),(6,24)],
    '05_hechicero':[(11,27),(8,27),(6,26),(5,24),(6,24)],
    '06_alado':[(14,23),(11,24),(9,23),(9,22),(8,22)],
}
HIPS={
    '01_navajero':[(12,24),(17,24)],'02_lancero':[(16,24),(20,24)],
    '03_escudero':[(13,25),(19,25)],'04_bruto':[(13,25),(21,25)],
}
FEET={
    '01_navajero':[(8,29),(17,29)],'02_lancero':[(14,29),(21,29)],
    '03_escudero':[(10,29),(21,29)],'04_bruto':[(10,29),(22,29)],
}
FOOT_BANDS={
    '01_navajero':[(7,9),(16,18)],'02_lancero':[(13,14),(19,22)],
    '03_escudero':[(8,12),(19,23)],'04_bruto':[(8,12),(19,24)],
}


def image(a=None,size=(32,32)):return core.indexed(a,size)
def put(a,b,dx=0,dy=0):return core.paste(a,b,dx,dy)


def points_checked(points):
    points=[tuple(int(round(v)) for v in p) for p in points]
    assert all(0<=x<32 and 0<=y<32 for x,y in points),points
    return points


def translate(a,dx=0,dy=0):
    return put(image(),a,dx,dy)


def arm(im,shoulder,hand,thick=2,side=1,sleeve=False):
    sx,sy=shoulder;hx,hy=hand
    elbow=(round((sx+hx)/2)+side,max(sy,hy)+1)
    d=ImageDraw.Draw(im)
    d.line(points_checked([shoulder,elbow,hand]),fill=1,width=thick+2)
    d.line([shoulder,elbow],fill=8 if sleeve else 5,width=thick)
    d.line([elbow,hand],fill=27 if sleeve else 4,width=max(1,thick-1))
    if not sleeve:d.point(shoulder,fill=6)
    hand_pixels(im,hand)


def hand_pixels(im,hand):
    x,y=hand
    d=ImageDraw.Draw(im)
    d.rectangle((x-1,y-1,x+1,y+1),fill=1)
    d.rectangle((x-1,y-1,x,y),fill=5)
    d.point((x,y),fill=3)


def tail(im,key,wave=0,lean=0,drop=0):
    pts=[(x+lean,y+drop) for x,y in TAILS[key]]
    pts[-2]=(pts[-2][0],pts[-2][1]+wave)
    pts[-1]=(pts[-1][0],pts[-1][1]+wave)
    d=ImageDraw.Draw(im)
    d.line(points_checked(pts),fill=1,width=3)
    d.line(pts,fill=4,width=1)
    tip=pts[-1]
    d.point(tip,fill=5)
    d.point((tip[0]-1,tip[1]),fill=4)


def legs(im,key,lean=0,drop=0,step=0):
    d=ImageDraw.Draw(im)
    thick=3 if key=='04_bruto' else 2
    for j,(hip,foot) in enumerate(zip(HIPS[key],FEET[key])):
        hx,hy=hip[0]+lean,hip[1]+drop
        fx,fy=foot[0]+(step if j==1 else 0),foot[1]
        knee=(round((hx+fx)/2)+(1 if j else -1),max(hy+1,27))
        d.line(points_checked([(hx,hy),knee,(fx,fy-1)]),fill=1,width=thick+2)
        d.line([(hx,hy),knee],fill=4 if j else 3,width=thick)
        d.line([knee,(fx,fy-1)],fill=5 if j else 3,width=max(1,thick-1))
        if key=='02_lancero':d.line([(fx-1,27),(fx+1,27)],fill=13,width=1)
    # Reuse the actual original foot shapes, including the split hooves.
    a=np.array(im);a[28:30,6:27]=0
    for j,(x0,x1) in enumerate(FOOT_BANDS[key]):
        shift=step if j else 0
        a[28:30,x0+shift:x1+shift+1]=OLD[key][28:30,x0:x1+1]
    im.paste(image(a))


def clean_sources():
    for key,old in OLD.items():
        a=old.copy()
        if key=='01_navajero':
            a[(X>=18)&(Y>=18)&(Y<=25)]=0
            a[(X<=8)&(Y>=15)]=0
        elif key=='02_lancero':
            a[3:30,8:14]=0
            a[(X>=20)&(Y>=18)&(Y<=24)]=0
            a[(X<=13)&(Y>=21)]=0
        elif key=='03_escudero':
            a[(X<=19)&(Y>=15)&(Y<=27)]=0
            im=image(a);d=ImageDraw.Draw(im)
            d.polygon([(12,15),(18,15),(20,22),(17,25),(12,24)],fill=3,outline=1)
            d.polygon([(14,16),(17,16),(18,22),(15,24)],fill=4)
            a=np.array(im)
        elif key=='04_bruto':
            a[((X<=12)&(Y<=12))|((X>=9)&(X<=14)&(Y>=8)&(Y<=14))]=0
            a[(X<=14)&(Y>=12)&(Y<=23)]=0
            a[(X>=23)&(Y>=15)&(Y<=24)]=0
            a[(X<=10)&(Y>=23)]=0
        elif key=='05_hechicero':
            a[(X>=21)&(Y>=19)&(Y<=24)]=0
            a[(X>=23)&(Y<=18)]=0
            a[(X<=10)&(Y>=23)]=0
        else:
            a[(X<=11)&(Y<=20)]=0
            a[(X>=22)&(Y<=21)]=0
            a[(X<=13)&(Y>=21)]=0
        if key in HIPS:a[Y>=25]=0
        if key=='05_hechicero':a[Y>=25]=0
        RIGS[key]=a


def robe(im,lean=0,sway=0):
    d=ImageDraw.Draw(im)
    d.polygon(points_checked([(11+lean,23),(21+lean,23),(23+sway,28),(10+sway,28)]),fill=8,outline=1)
    d.line([(13+lean,24),(12+sway,27),(14+sway,28)],fill=27,width=1)
    d.line([(19+lean,24),(20+sway,27),(21+sway,28)],fill=27,width=1)
    d.point((13,29),fill=13);d.point((20,29),fill=13)


def body(key,lean=0,drop=0,wave=0,step=0,sway=0):
    im=image()
    tail(im,key,wave,0,0)
    if key in HIPS:legs(im,key,lean,drop,step)
    if key=='05_hechicero':robe(im,lean,sway)
    im=put(im,RIGS[key],lean,drop)
    return im


def native_machete(hand,angle):
    theta=math.radians(angle);c,s=math.cos(theta),math.sin(theta)
    def p(x,y):return (hand[0]+c*x-s*y,hand[1]+s*x+c*y)
    im=image();d=ImageDraw.Draw(im)
    d.line(points_checked([p(-2,0),p(2,0)]),fill=1,width=3)
    d.line(points_checked([p(-1,0),p(2,0)]),fill=13,width=1)
    outline=[p(1,-1),p(4,-1),p(6,-3),p(7,-3),p(7,-1),p(5,2),p(2,2),p(1,1)]
    d.polygon(points_checked(outline),fill=25,outline=1)
    d.polygon(points_checked([p(2,1),p(5,1),p(6,-1),p(4,0)]),fill=24)
    return im


def native_spear(butt,angle):
    theta=math.radians(angle);u=np.array([math.sin(theta),-math.cos(theta)])
    normal=np.array([math.cos(theta),math.sin(theta)])
    origin=np.array(butt,float);tip=origin+25*u;neck=origin+21*u
    im=image();d=ImageDraw.Draw(im)
    a,b=points_checked([origin,neck])
    shadow=points_checked([origin+normal,neck+normal])
    d.line(shadow,fill=1,width=1)
    d.line([a,b],fill=13,width=1)
    head=[tip,neck+1.5*u+1.5*normal,neck-u,neck+1.5*u-1.5*normal]
    d.polygon(points_checked(head),fill=25,outline=1)
    d.line(points_checked([neck,tip-u]),fill=17,width=1)
    return im,u


SHIELD=[
    '...#####...','..#sssss#..','.#swwWwws#.','#swWWWWWWs#',
    '#swWWwWWWs#','#swWWmmWWs#','#swWmMMmWs#','#swWWmmWWs#',
    '#swWWwWWWs#','.#swwWwws#.','..#sssss#..','...#####...',
]


def native_shield(center):
    assert all(len(row)==11 for row in SHIELD)
    im=image();d=ImageDraw.Draw(im)
    colors={'#':1,'s':29,'w':13,'W':31,'m':10,'M':30}
    cx,cy=center
    for y,row in enumerate(SHIELD):
        for x,char in enumerate(row):
            if char!='.':
                p=(cx-5+x,cy-6+y);points_checked([p]);d.point(p,fill=colors[char])
    return im


def native_hammer(head,hand):
    im=image();d=ImageDraw.Draw(im)
    h=np.array(head,float);g=np.array(hand,float)
    u=(g-h)/np.linalg.norm(g-h);butt=g+u*3
    d.line(points_checked([h,butt]),fill=1,width=3)
    d.line(points_checked([h,butt]),fill=13,width=1)
    x,y=head
    outer=[(x-2,y-4),(x+2,y-4),(x+4,y-2),(x+4,y+2),(x+2,y+4),(x-2,y+4),(x-4,y+2),(x-4,y-2)]
    d.polygon(points_checked(outer),fill=29,outline=1)
    d.polygon(points_checked([(x-2,y-3),(x+2,y-3),(x+2,y-1),(x,y),(x-3,y)]),fill=30)
    d.polygon(points_checked([(x+2,y),(x+3,y-1),(x+3,y+2),(x+1,y+3),(x-2,y+3)]),fill=10)
    return im


def native_flame(im,cx,cy,size,phase):
    d=ImageDraw.Draw(im)
    if size==2:rows=['.o.','oyo','.y.']
    elif size==3:rows=['..o..','.oyo.','oyyyo','.yyy.','..o..']
    else:rows=['...o...','..oyo..','.oyyyo.','oyyyyo.','.oyyyo.','..oyo..','...o...']
    for r,line in enumerate(rows):
        for c,char in enumerate(line):
            if char=='.':continue
            x=cx+c-len(line)//2;y=cy+r-len(rows)//2
            points_checked([(x,y)])
            color=18 if char=='y' else 20
            if char=='o' and r==len(rows)-1:color=21
            d.point((x,y),fill=color)
    if size>=3:d.point((cx,cy),fill=17 if phase%3==0 else 18)


WING_STATES={
    'up':([ (12,18),(8,13),(5,7),(2,10),(1,17),(4,15),(6,18),(9,17)],
          [(22,17),(24,12),(27,8),(29,11),(30,17),(27,15),(26,19),(24,17)]),
    'spread':([(12,18),(8,14),(4,11),(1,13),(1,19),(4,17),(6,20),(9,18)],
              [(22,18),(25,13),(28,11),(30,14),(30,20),(27,18),(25,20),(24,18)]),
    'down':([(12,18),(9,16),(6,16),(4,18),(4,23),(7,21),(9,23),(11,20)],
            [(22,18),(24,16),(27,16),(29,18),(29,23),(27,21),(25,23),(23,20)]),
    'fold':([(12,18),(9,15),(7,14),(6,17),(7,21),(9,20),(10,22),(12,20)],
            [(22,18),(23,15),(24,14),(25,17),(25,21),(24,20),(23,22),(22,20)]),
}


def native_bat(state='spread',dx=0,dy=0,wave=0,claws=False):
    im=image();d=ImageDraw.Draw(im)
    for j,poly in enumerate(WING_STATES[state]):
        shifted=points_checked([(x+dx,y+dy) for x,y in poly])
        d.polygon(shifted,fill=2 if j else 3,outline=1)
        d.line([shifted[0],shifted[1],shifted[2]],fill=9,width=1)
        d.line([shifted[0],shifted[4]],fill=1,width=1)
        d.line([shifted[0],shifted[6]],fill=4,width=1)
    tail(im,'06_alado',wave,dx,dy)
    im=put(im,RIGS['06_alado'],dx,dy)
    d=ImageDraw.Draw(im)
    if claws:
        d.rectangle((22+dx,19+dy,24+dx,21+dy),fill=4)
        d.point((25+dx,19+dy),fill=17)
        d.point((25+dx,21+dy),fill=17)
    return im


def idle_pose(key,i):
    wave=[0,0,1,1,0,-1,-1,0][i]
    lift=[0,0,-1,-1,0,0,1,0][i]
    if key=='01_navajero':
        hand=(20,23+lift);im=body(key,wave=wave)
        arm(im,(17,19),hand,side=1)
        im=put(im,native_machete(hand,[-8,-8,-12,-12,-8,-8,-4,-8][i]));hand_pixels(im,hand)
    elif key=='02_lancero':
        butt=(11,29+lift);weapon,u=native_spear(butt,0)
        hand=(11,17+lift);im=body(key,wave=wave)
        im=put(im,weapon);arm(im,(16,16),hand,side=-1)
        arm(im,(20,17),(22,22),side=1)
        im=put(im,weapon);hand_pixels(im,hand)
    elif key=='03_escudero':
        center=(14,21+(1 if i in (2,3,4) else 0));im=body(key,wave=wave)
        arm(im,(11,17),(14,21),side=-1)
        im=put(im,native_shield(center))
    elif key=='04_bruto':
        head=(7,7+lift);hand=(13,14);weapon=native_hammer(head,hand)
        im=put(image(),weapon);im=put(im,body(key,wave=wave))
        arm(im,(13,16),hand,thick=3,side=-1)
        arm(im,(23,18),(25,23),thick=3,side=1)
        im=put(im,weapon);hand_pixels(im,hand)
    elif key=='05_hechicero':
        im=body(key,wave=wave,sway=[0,0,1,1,0,0,-1,0][i])
        hand=(25,20+lift);arm(im,(20,21),hand,thick=3,sleeve=True)
        native_flame(im,25,16+lift,2 if i in (0,1,4,7) else 3,i)
    else:
        state=['spread','up','spread','down','spread','up','spread','down'][i]
        im=native_bat(state,wave=wave)
    return np.array(im)


def effect_line(effect,pts,color=25):core.fx_line(effect,pts,color)


def knife_attack(i):
    key='01_navajero';wave=[0,0,0,-1,-1,0,1,1,0,0,0,0][i]
    lean=[0,-1,-1,-1,0,1,1,1,1,0,0,0][i]
    drop=[0,0,1,1,0,0,1,1,1,0,0,0][i]
    hands=[(20,23),(19,23),(19,21),(20,20),(22,20),(22,22),(21,23),(21,24),(20,24),(20,23),(20,23),(20,23)]
    angles=[-8,-20,-65,-85,-30,45,75,65,35,5,-8,-8]
    hand=hands[i];weapon=native_machete(hand,angles[i])
    im=body(key,lean,drop,wave,step=1 if 5<=i<=7 else 0)
    arm(im,(17+lean,19+drop),hand,side=1)
    im=put(im,weapon);hand_pixels(im,hand)
    fx=image()
    if i==4:effect_line(fx,[(25,16),(28,18),(30,21)])
    if i==5:
        effect_line(fx,[(26,17),(30,20),(30,24),(27,27)],25)
        effect_line(fx,[(27,19),(29,21),(29,24)],24)
    if i==6:effect_line(fx,[(30,24),(28,27),(25,28)],24)
    return np.array(im),np.array(fx)


def spear_attack(i):
    key='02_lancero'
    lean=[0,0,-1,-1,0,1,1,1,0,0,0,0][i]
    drop=[0,0,1,1,1,0,1,1,1,0,0,0][i]
    angle=[0,8,25,60,85,90,90,85,60,25,0,0][i]
    butt=[(11,29),(10,29),(6,28),(4,24),(4,20),(6,19),(6,19),(5,20),(5,24),(7,28),(11,29),(11,29)][i]
    weapon,u=native_spear(butt,angle)
    rear=tuple(np.rint(np.array(butt)+(12 if i<=2 or i>=9 else 8)*u).astype(int))
    front=tuple(np.rint(np.array(butt)+13*u).astype(int)) if 3<=i<=8 else (22+lean,22+drop)
    im=body(key,lean,drop,wave=-1 if i in (3,4) else 0,step=1 if i in (5,6,7) else 0)
    arm(im,(16+lean,16+drop),rear,side=-1)
    arm(im,(20+lean,17+drop),front,side=1)
    im=put(im,weapon);hand_pixels(im,rear);hand_pixels(im,front)
    fx=image()
    if i in (5,6):
        effect_line(fx,[(31,16),(35,16)],25);effect_line(fx,[(31,22),(35,22)],24)
    if i==7:effect_line(fx,[(35,18),(37,19)],24)
    return np.array(im),np.array(fx)


def shield_attack(i):
    key='03_escudero';lean=[0,-1,-1,-1,0,2,2,1,1,0,0,0][i]
    drop=[0,0,1,1,1,0,1,1,1,0,0,0][i]
    push=[0,-1,-1,-1,0,2,2,1,0,0,0,0][i]
    center=(14+lean+push,21+(1 if i in (2,3,7,8) else 0))
    im=body(key,lean,drop,wave=-1 if i in (3,4) else 0,step=1 if i in (5,6,7) else 0)
    arm(im,(11+lean,17+drop),(center[0],center[1]),side=-1)
    im=put(im,native_shield(center));fx=image()
    if i==5:
        effect_line(fx,[(25,19),(25,23)],17)
        effect_line(fx,[(23,21),(27,21)],17)
    if i==6:
        for p in [(26,18),(28,21),(26,24)]:effect_line(fx,[p],25)
    if i==7:
        for p in [(29,17),(31,22)]:effect_line(fx,[p],24)
    return np.array(im),np.array(fx)


def hammer_attack(i):
    key='04_bruto';lean=[0,0,-1,-1,0,1,1,1,1,0,0,0][i]
    drop=[0,0,1,1,0,0,2,2,1,1,0,0][i]
    heads=[(7,7),(7,6),(10,5),(16,5),(21,9),(25,20),(26,25),(26,25),(24,23),(20,13),(12,7),(7,7)]
    grips=[(13,14),(13,14),(15,14),(17,14),(18,16),(18,20),(18,22),(18,22),(17,21),(16,18),(14,15),(13,14)]
    head,hand=heads[i],grips[i];weapon=native_hammer(head,hand)
    u=np.array(hand,float)-np.array(head,float);u/=np.linalg.norm(u)
    second=tuple(np.rint(np.array(hand)+u*2).astype(int)) if 2<=i<=9 else (25+lean,23+drop)
    im=body(key,lean,drop,wave=-1 if i in (2,3,4) else 0)
    if i<=4:
        behind=put(image(),weapon);im=put(behind,im)
    arm(im,(13+lean,16+drop),hand,thick=3,side=-1)
    arm(im,(23+lean,18+drop),second,thick=3,side=1)
    if i>=5:im=put(im,weapon)
    hand_pixels(im,hand);hand_pixels(im,second)
    fx=image()
    if i==5:effect_line(fx,[(25,9),(28,14),(30,19)],29)
    if i in (6,7,8,9):
        points={6:[(23,29),(28,29),(31,28)],7:[(22,28),(28,30),(33,28)],8:[(24,27),(31,29),(35,27)],9:[(31,27),(36,26)]}[i]
        for p in points:effect_line(fx,[p],30 if i<8 else 29)
    return np.array(im),np.array(fx)


def mage_attack(i):
    key='05_hechicero';lean=[0,0,-1,-1,-1,1,1,0,0,0,0,0][i]
    im=body(key,lean,0,wave=-1 if i in (3,4) else 0,sway=1 if i in (5,6,7) else 0)
    hand=[(25,20),(24,20),(23,20),(23,19),(24,19),(27,19),(27,20),(26,20),(25,20),(25,20),(25,20),(25,20)][i]
    arm(im,(20+lean,21),hand,thick=3,sleeve=True)
    if i<=4:native_flame(im,hand[0]+1,hand[1]-4,2 if i<2 else (3 if i<4 else 4),i)
    if i==10:native_flame(im,25,16,2,i)
    fx=image()
    if 5<=i<=9:
        world={5:30,6:34,7:38,8:42,9:45}[i]
        if i<=8:
            native_flame(fx,world-16,17,4 if i<8 else 3,i)
            effect_line(fx,[(world-5,16),(world-3,17)],20)
        else:
            for p in [(43,14),(46,18),(43,21)]:effect_line(fx,[p],21)
    return np.array(im),np.array(fx)


def bat_attack(i):
    dx=[0,-1,-1,0,1,3,4,3,2,1,0,0][i]
    dy=[0,-1,-1,-2,-1,0,1,1,1,1,0,0][i]
    state=['spread','up','up','up','fold','fold','fold','fold','down','spread','down','spread'][i]
    im=native_bat(state,dx,dy,wave=-1 if i<5 else 1,claws=i in (5,6,7))
    fx=image()
    if i in (5,6):
        effect_line(fx,[(31,18),(34,21),(32,24)],17)
        effect_line(fx,[(33,18),(36,21),(34,24)],25)
    if i==7:effect_line(fx,[(35,21),(37,23)],24)
    return np.array(im),np.array(fx)


ATTACKS={'01_navajero':knife_attack,'02_lancero':spear_attack,'03_escudero':shield_attack,
         '04_bruto':hammer_attack,'05_hechicero':mage_attack,'06_alado':bat_attack}


def gallery(items,title):
    view=Image.new('RGB',(832,968),BG);d=ImageDraw.Draw(view);d.fontmode='1'
    d.text((20,12),title,font=core.font(24,True),fill=core.COLORS[17])
    for j,(spec,item) in enumerate(zip(core.SPECS,items)):
        row,col=divmod(j,2);x=col*416+12;y=52+row*302
        rgba=item.convert('RGBA').resize((384,256),Image.Resampling.NEAREST)
        view.paste(rgba,(x,y),rgba)
        d.text((x+6,y+257),spec['name'],font=core.font(20,True),fill=core.COLORS[17])
        d.text((x+6,y+281),spec['role'],font=core.font(14),fill=(213,217,204))
    return view


def board_palette():
    colors=core.COLORS+[BG,(213,217,204)]
    p=Image.new('P',(1,1));p.putpalette([c for rgb in colors for c in rgb]+[0]*(768-len(colors)*3))
    return p


def main():
    clean_sources()
    for spec in core.SPECS:
        key=spec['id'];REST[key]=idle_pose(key,0);core.BASES[key]=REST[key]
    core.base_exports()
    animations={}
    for spec in core.SPECS:
        key=spec['id'];folder=OUT/key
        idle=[idle_pose(key,i) for i in range(8)]
        pairs=[ATTACKS[key](i) for i in range(12)]
        attack=[p[0] for p in pairs];effects=[p[1] for p in pairs]
        attack[0]=REST[key].copy();attack[-1]=REST[key].copy()
        effects[0][:]=0;effects[-1][:]=0
        paths={'idle':core.save_sheet(folder,'idle',idle),
               'attack':core.save_sheet(folder,'attack',attack),
               'attack_fx':core.save_sheet(folder,'attack_fx',effects)}
        ic=[core.composited(a) for a in idle]
        ac=[core.composited(a,f) for a,f in zip(attack,effects)]
        core.save_gif(folder/f'{key}_idle_8x.gif',ic,IDLE_TIMES)
        core.save_gif(folder/f'{key}_attack_8x.gif',ac,TIMES[key],pause=True)
        meta={'id':key,'name':spec['name'],'revision':2,'frame_width':32,'frame_height':32,
              'pixel_filter':'nearest','alpha':'binary','columns':4,
              'animations':{
                'idle':{'sheet':paths['idle'],'frames':8,'rows':2,'loop':True,'frame_durations_ms':IDLE_TIMES},
                'attack':{'sheet':paths['attack'],'frames':12,'rows':3,'loop':False,
                          'frame_durations_ms':TIMES[key],'effects_sheet':paths['attack_fx'],
                          'effects_offset':[16,0],'active_frames':[6,7] if key=='04_bruto' else [5,6]}}}
        (folder/'sprite.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
        animations[key]={'idle':idle,'attack':attack,'effects':effects,'ic':ic,'ac':ac,'meta':meta}
        assert np.array_equal(idle[0],attack[0]) and np.array_equal(attack[-1],idle[0])
        assert len({a.tobytes() for a in idle})>=4,key
        assert len({a.tobytes() for a in attack})>=8,key
        # The eyes stay in the same face coordinates throughout every idle.
        eye=(REST[key]==18)&(X<23)&(Y<20)
        assert all(np.all(a[eye]==18) for a in idle),key
        assert all(a.shape==(32,32) and set(np.unique(a))<=set(range(len(core.COLORS))) for a in idle+attack+effects)
    pal=board_palette()
    idle_boards=[gallery([animations[s['id']]['ic'][i] for s in core.SPECS],'DIABLITOS — IDLE') for i in range(8)]
    idle_boards=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in idle_boards]
    idle_boards[0].save(OUT/'diablitos_idle_vista.gif',save_all=True,append_images=idle_boards[1:],
                        duration=IDLE_TIMES,loop=0,disposal=2,optimize=False)
    attack_boards=[]
    for t in range(0,2080,40):
        frames=[]
        for spec in core.SPECS:
            key=spec['id'];elapsed=max(0,t-160)
            idx=min(11,int(np.searchsorted(np.cumsum(TIMES[key]),elapsed,side='right')))
            frames.append(animations[key]['ac'][idx])
        attack_boards.append(gallery(frames,'DIABLITOS — ATTACK').quantize(palette=pal,dither=Image.Dither.NONE))
    attack_boards[0].save(OUT/'diablitos_attack_vista.gif',save_all=True,append_images=attack_boards[1:],
                          duration=[40]*len(attack_boards),loop=0,disposal=2,optimize=False)
    gallery([core.composited(REST[s['id']]) for s in core.SPECS],'DIABLITOS — MODELOS').save(OUT/'diablitos_modelos_vista.png')
    manifest={'revision':2,'native_size':[32,32],'models':[animations[s['id']]['meta'] for s in core.SPECS],
              'model_count':6,'idle_frames_per_model':8,'attack_frames_per_model':12}
    (OUT/'pack.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    image(np.array([list(range(1,len(core.COLORS)))],np.uint8)).save(OUT/'paleta_comun.png')
    (OUT/'LEEME.txt').write_text(
        'DIABLITOS — IDLE Y ATTACK, REVISIÓN 2\n\n'
        'Seis enemigos, cada uno con idle y ataque. Todos los cuadros son de 32×32.\n'
        'Los brazos, armas, escudos, martillo y alas se dibujan sobre la rejilla nativa.\n'
        'Idle: 8 cuadros, 4 columnas y 2 filas; 140 ms por cuadro; Loop activado.\n'
        'Attack: 12 cuadros, 4 columnas y 3 filas; reproducir una vez.\n'
        'Los tiempos de preparación, impacto y recuperación varían por enemigo.\n'
        'Leer los frame_durations_ms de cada sprite.json.\n\n'
        'La hoja attack_fx se sincroniza con el personaje y se coloca en (16,0).\n'
        'Ambas AnimatedSprite2D centradas; filtro Nearest.\n'
        'Los PNG individuales están en frames/. Los GIF individuales muestran sus tiempos.\n'
        'Los GIF de comparación se repiten para revisar; la acción del juego va una sola vez.\n'
        'Las vistas de ataque usan el ritmo real de cada enemigo, con una pausa entre ciclos.\n'
        'Para reconstruir los archivos: fuentes/revise_enemy_pack.py (Pillow y NumPy).\n',encoding='utf-8')
    # Native key-pose review sheet: rest, anticipation, hit, follow-through.
    review=Image.new('RGB',(768,864),BG);d=ImageDraw.Draw(review)
    for j,spec in enumerate(core.SPECS):
        d.text((4,j*144),spec['name'],font=core.font(13),fill=core.COLORS[17])
        for col,i in enumerate([0,3,5,7]):
            p=animations[spec['id']]['ac'][i].convert('RGBA').resize((192,128),Image.Resampling.NEAREST)
            review.paste(p,(col*192,j*144+16),p)
    review.save(ROOT/'review_diablitos_v2_attacks.png')
    bundle=ROOT/'diablitos_enemigos_idle_attack_32x32.zip'
    with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(OUT))
        z.write(Path(__file__),'fuentes/revise_enemy_pack.py')
        z.write(ROOT/'build_enemy_pack.py','fuentes/build_enemy_pack.py')
        z.write(ROOT/'diablo_idle_partes_32x32/frames/idle_00.png','fuentes/diablo_idle_partes_32x32/frames/idle_00.png')
        records=[]
        for source in core.SOURCES:
            records.append({**source,'path':f"ilustraciones/{source['key']}.png"})
            source_path=Path(source['path'])
            if not source_path.is_absolute():source_path=ROOT/source_path
            z.write(source_path,f"fuentes/ilustraciones/{source['key']}.png")
        z.writestr('fuentes/enemy_sources.json',json.dumps(records,indent=2))
    with zipfile.ZipFile(bundle) as z:assert z.testzip() is None
    print(json.dumps({'models':6,'animations':12,'revision':2,'native_size':[32,32],
                      'native_character_frames':120,'checks':'passed','bundle':str(bundle)},indent=2))


if __name__=='__main__':main()
