from pathlib import Path
import importlib.util
import hashlib
import json
import math
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageSequence


ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('enemy_revision',ROOT/'revise_enemy_pack.py')
rv=importlib.util.module_from_spec(spec);spec.loader.exec_module(rv)
rv.clean_sources()
core=rv.core
OUT=ROOT/'diablitos_enemigos_32x32'
if not (OUT/'01_navajero/frames/idle/idle_00.png').exists() and (ROOT.parent/'01_navajero/frames/idle/idle_00.png').exists():
    OUT=ROOT.parent
BASE={s['id']:np.array(Image.open(OUT/s['id']/'frames/idle/idle_00.png')) for s in core.SPECS}
Y,X=np.indices((32,32))
FRAME_COUNT=16
FX_OFFSET=(16,0)
BG=core.BG
DESCRIPTIONS={
    '01_navajero':'Explota y se le escapa el machete',
    '02_lancero':'Explota: la lanza sale como cohete',
    '03_escudero':'Cae de espaldas; le cae el escudo',
    '04_bruto':'Se vuelve esqueleto y se desarma',
    '05_hechicero':'Su propia magia le explota',
    '06_alado':'Da una voltereta y cae de cara',
}
TIMES={
    '01_navajero':[120,100,100,80,70,90,90,90,100,100,100,100,100,100,150,500],
    '02_lancero':[120,100,100,80,70,90,90,90,100,100,100,100,100,100,150,500],
    '03_escudero':[120,100,100,100,90,70,80,100,100,100,100,100,100,100,150,500],
    '04_bruto':[120,100,100,80,90,100,120,180,180,120,100,120,120,100,150,500],
    '05_hechicero':[120,100,120,100,70,70,90,100,100,100,100,100,100,100,150,500],
    '06_alado':[120,100,90,80,80,80,80,90,100,100,100,100,100,100,150,500],
}


def im(a=None,size=(48,32)):return core.indexed(a,size)


def over(dst,src,dx=0,dy=0,clip=False):
    a,b=np.array(dst),np.array(src)
    sy,sx=np.where(b>0);tx,ty=sx+dx,sy+dy
    ok=(tx>=0)&(tx<a.shape[1])&(ty>=0)&(ty<a.shape[0])
    if not clip:assert np.all(ok),(b.shape,dx,dy)
    a[ty[ok],tx[ok]]=b[sy[ok],sx[ok]]
    return im(a)


def pixel(dst,x,y,color):
    if 0<=x<dst.width and 0<=y<dst.height:ImageDraw.Draw(dst).point((x,y),fill=color)


def pattern(dst,rows,x,y,colors):
    assert len({len(r) for r in rows})==1
    for yy,row in enumerate(rows):
        for xx,char in enumerate(row):
            if char!='.':
                assert 0<=x+xx<dst.width and 0<=y+yy<dst.height
                pixel(dst,x+xx,y+yy,colors[char])


def close_eye(a):
    result=a.copy();result[result==18]=1
    return result


def recolor_skin(a,mode):
    out=a.copy()
    maps={
        'flash':{2:21,3:20,4:19,5:18,6:17},
        'char':{2:1,3:8,4:9,5:9,6:10},
        'magic':{2:26,3:27,4:28,5:20,6:18},
    }
    for old,new in maps[mode].items():out[a==old]=new
    return out


def soot(dst,cx=16):
    d=ImageDraw.Draw(dst)
    d.line([(cx-3,29),(cx+3,29)],fill=8)
    d.line([(cx-1,28),(cx+1,28)],fill=9)


def burst(dst,cx,cy,radius,phase,magic=False,ring=False):
    d=ImageDraw.Draw(dst)
    outer=[];inside=[]
    for j in range(16):
        angle=math.tau*j/16+(phase%2)*0.08
        r=radius if j%2==0 else radius-2
        outer.append((round(cx+math.cos(angle)*r),round(cy+math.sin(angle)*r)))
        ri=max(1,r-2)
        inside.append((round(cx+math.cos(angle)*ri),round(cy+math.sin(angle)*ri)))
    d.polygon(outer,fill=26 if magic else 21)
    d.polygon(inside,fill=27 if magic else 20)
    if ring:
        hole=max(1,radius-4)
        d.polygon([(cx,cy-hole),(cx+hole,cy),(cx,cy+hole),(cx-hole,cy)],fill=0)
        for k in range(4):
            a=phase*0.4+k*math.pi/2
            pixel(dst,round(cx+math.cos(a)*(radius-2)),round(cy+math.sin(a)*(radius-2)),28 if magic else 18)
    else:
        hot=max(1,radius-4)
        d.polygon([(cx,cy-hot),(cx+hot,cy),(cx,cy+hot),(cx-hot,cy)],fill=18)
        if radius>=6:d.rectangle((cx-1,cy-1,cx+1,cy+1),fill=17)


def debris(dst,center,phase,magic=False):
    cx,cy=center
    count=max(1,12-phase)
    for j in range(count):
        theta=j*2.399+0.3
        r=6+phase
        x=round(cx+math.cos(theta)*r)
        y=round(cy+math.sin(theta)*r-phase//2)
        pixel(dst,x,y,(28 if magic else 20) if phase<8 else (26 if magic else 21))
        if phase<7:pixel(dst,x,y+1,18 if not magic else 27)


def smoke(dst,center,phase,magic=False):
    d=ImageDraw.Draw(dst);cx,cy=center
    for j in range(max(0,11-phase)):
        x=cx+[-5,3,-1,6][j%4]+(phase-7)*(1 if j%2 else -1)
        y=cy-((j*3+phase)%9)-(phase-6)
        color=(27 if magic else 10) if phase<9 else (26 if magic else 9)
        if phase<9:d.rectangle((x,y,x+1,y+1),fill=color)
        else:pixel(dst,x,y,color)


def unlucky_knife(stage):
    drop=1 if stage==1 else 2
    actor=rv.body('01_navajero',drop=drop,wave=0)
    hand=(20,23 if stage==1 else 22)
    rv.arm(actor,(17,19+drop),hand)
    actor=rv.put(actor,rv.native_machete(hand,-10 if stage==1 else -40))
    rv.hand_pixels(actor,hand)
    return np.array(actor)


def knife_death(i):
    scene=im()
    if i==0:return over(scene,BASE['01_navajero'])
    if i<=3:
        actor=unlucky_knife(i)
        if i==3:actor=recolor_skin(actor,'flash')
        scene=over(scene,actor)
    if 3<=i<=7:
        radius={3:3,4:7,5:11,6:10,7:9}[i]
        burst(scene,16,19,radius,i,ring=i>=6)
    if 6<=i<=10:debris(scene,(16,19),i)
    if 7<=i<=10:smoke(scene,(16,21),i)
    if i>=10:soot(scene)
    if i>=4:
        positions={4:(25,12,-70),5:(28,9,0),6:(31,9,80),7:(33,12,160),
                   8:(34,17,230),9:(34,22,270),10:(33,25,0),11:(32,22,90),
                   12:(32,23,65),13:(32,26,20),14:(32,27,0),15:(32,27,0)}
        x,y,angle=positions[i]
        prop=rv.native_machete((12,12),angle)
        scene=over(scene,prop,x-12,y-12,clip=True)
    return scene


def spear_death(i):
    scene=im()
    if i==0:return over(scene,BASE['02_lancero'])
    if i<=3:
        actor=BASE['02_lancero'].copy()
        if i==2:actor=recolor_skin(actor,'flash')
        if i==3:actor=recolor_skin(actor,'char')
        scene=over(scene,actor)
    if 3<=i<=7:burst(scene,17,20,{3:4,4:8,5:11,6:10,7:8}[i],i,ring=i>=6)
    if 6<=i<=10:debris(scene,(17,20),i)
    if 7<=i<=10:smoke(scene,(17,22),i)
    if i>=3:
        prop,_=rv.native_spear((11,29),0)
        lift={3:0,4:3,5:7,6:13,7:21,8:29}.get(i,36)
        if lift<34:
            scene=over(scene,prop,0,-lift,clip=True)
            if i>=4:
                y=29-lift
                for dx,dy,c in [(0,1,18),(-1,2,20),(1,2,20),(0,3,21)]:pixel(scene,11+dx,y+dy,c)
    if i>=10:
        soot(scene,17)
        for x in [14,21]:
            ImageDraw.Draw(scene).rectangle((x-1,28,x+1,29),fill=1)
            pixel(scene,x,28,13)
    return scene


def guard_compact():
    actor=np.array(rv.body('03_escudero',drop=2))
    actor[(X<8)&(Y>=19)]=0
    actor[(X>=22)&(Y>=16)]=0
    a=core.indexed(close_eye(actor))
    rv.arm(a,(11,19),(14,22),side=-1)
    rv.arm(a,(20,19),(18,22),side=1)
    return a


def native_rotation(actor,degrees,center=16,ground=30):
    crop=actor.crop(actor.getbbox())
    rotated=crop.rotate(degrees,Image.Resampling.NEAREST,expand=True,fillcolor=0)
    rotated=rotated.crop(rotated.getbbox())
    assert rotated.width<=32 and rotated.height<=ground+1,(degrees,rotated.size)
    left=round(center-rotated.width/2)
    left=max(0,min(32-rotated.width,left))
    scene=im()
    return over(scene,rotated,left,ground-rotated.height+1)


FLAT_SHIELD=['...#######...','.##sWWWWWs##.','#sWWWmMmWWWs#','.##sWWWWWs##.','...#######...']


def flat_shield(scene,cx,cy):
    pattern(scene,FLAT_SHIELD,cx-6,cy-2,{'#':1,'s':29,'W':31,'m':10,'M':30})


def guard_death(i):
    if i==0:return over(im(),BASE['03_escudero'])
    if i==1:return over(im(),BASE['03_escudero'],-1,0)
    angles=[0,0,0,12,28,50,75,94,88,92,90,90,90,90,90,90]
    ground=30 if i<11 else 29
    scene=native_rotation(guard_compact(),angles[i],center=16,ground=ground)
    centers={2:(14,20),3:(16,15),4:(19,13),5:(22,15)}
    if i<=5:scene=over(scene,rv.native_shield(centers[i]))
    elif i==6:
        d=ImageDraw.Draw(scene)
        d.line([(22,13),(22,23)],fill=1,width=3)
        d.line([(22,14),(22,22)],fill=29,width=1)
    else:
        x,y={7:(20,21),8:(19,24),9:(18,23),10:(18,25),11:(18,24),12:(18,25),13:(18,25),14:(18,25),15:(18,25)}[i]
        flat_shield(scene,x,y)
    if i in (7,8):
        for x,y in [(4,29),(28,29),(6,27)]:pixel(scene,x,y,29)
    if i>=10:
        d=ImageDraw.Draw(scene)
        d.line([(27,28),(30,28)],fill=25,width=1);pixel(scene,26,28,13)
    return scene


BONES={'#':1,'A':15,'B':16,'C':17}
SKULL=['..####..','.#CCCB#.','#CCCCBB#','#CBC##B#','.#BBCB##','.#B#B#..','..#CC#..','...##...']
SKULL_SMALL=['.#####..','#CCCBB#.','#CC##B##','.#CBBC#.','..B#B#..','...##...']
RIBS=['.CCCBCCC.','C...B...C','.CCCBCCC.','B...B...B','.BBBCBBB.','..AABAA..','...ABA...']


def bone_line(scene,points):
    d=ImageDraw.Draw(scene)
    d.line(points,fill=1,width=3);d.line(points,fill=16,width=1)
    for p in [points[0],points[-1]]:d.point(p,fill=17)


def skeleton(pose=0,jaw=False):
    scene=im()
    if pose<3:
        drop=[0,3,8][pose]
        d=ImageDraw.Draw(scene)
        for pts in [[(16,10+drop),(14,8+drop),(13,5+drop),(14,4+drop)],
                    [(21,10+drop),(23,8+drop),(23,5+drop),(22,4+drop)]]:
            d.line(pts,fill=1,width=3);d.line(pts,fill=9,width=1)
        if pose==0:
            bone_line(scene,[(15,24),(12,27),(10,29)])
            bone_line(scene,[(21,24),(22,27),(23,29)])
            bone_line(scene,[(14,18),(12,21),(13,24)])
            bone_line(scene,[(22,18),(24,21),(24,24)])
            pattern(scene,RIBS,14,17,BONES)
            pattern(scene,['.CBCBC.','B..B..B','.B...B.'],15,24,BONES)
        elif pose==1:
            bone_line(scene,[(16,26),(12,28),(14,29)])
            bone_line(scene,[(21,26),(25,28),(23,29)])
            bone_line(scene,[(14,21),(12,24),(14,27)])
            bone_line(scene,[(22,21),(24,24),(23,27)])
            pattern(scene,RIBS[:5],14,20,BONES)
            bone_line(scene,[(19,18),(19,20)])
        else:
            bone_line(scene,[(15,27),(11,29),(10,29)])
            bone_line(scene,[(21,27),(26,29),(28,29)])
            bone_line(scene,[(15,24),(12,26),(13,28)])
            pattern(scene,['.CCBC.','C..B.C','.BBCB.','..ABA.'],16,24,BONES)
        pattern(scene,SKULL,15 if pose<2 else 16,8+drop,BONES)
        if jaw and pose==0:
            d=ImageDraw.Draw(scene)
            d.rectangle((17,14,20,15),fill=0)
            pattern(scene,['#CC#'],17,16,BONES)
    else:
        bone_line(scene,[(11,29),(15,27),(17,29)])
        bone_line(scene,[(21,29),(25,28),(28,29)])
        pattern(scene,['.C.C.C.','CBABABC','.C.C.C.'],11,26,BONES)
        d=ImageDraw.Draw(scene)
        for pts in [[(18,24),(16,22),(16,20)],[(24,24),(26,22),(26,20)]]:
            d.line(pts,fill=1,width=3);d.line(pts,fill=9,width=1)
        pattern(scene,SKULL_SMALL,17,23,BONES)
    return scene


def flame_cluster(scene,x,bottom,size,phase):
    # Native solid pixels, never soft alpha around the fire.
    temp=core.indexed()
    core.fire(temp,x,bottom,size,phase)
    return over(scene,temp)


def skeleton_death(i):
    if i==0:return over(im(),BASE['04_bruto'])
    if i<=2:
        body=BASE['04_bruto'].copy()
        if i==2:body=recolor_skin(body,'char')
        scene=over(im(),body)
    elif i<=6:
        body=np.array(rv.body('04_bruto'))
        actor=core.indexed(recolor_skin(body,'char'))
        rv.arm(actor,(13,16),(13,20),thick=3,side=-1)
        rv.arm(actor,(23,18),(24,23),thick=3,side=1)
        a=np.array(actor);bones=np.array(skeleton(0))[:,:32]
        if i==3:reveal=(X>=15)&(X<=23)&(Y>=8)&(Y<=16)
        elif i==4:reveal=(X>=13)&(X<=24)&(Y>=8)&(Y<=24)
        else:reveal=(Y>=8)
        a[reveal]=bones[reveal]
        if i==6:a=bones
        scene=over(im(),a)
        for j,(x,y) in enumerate([(12,22),(21,21),(17,14)]):
            scene=flame_cluster(scene,x,y,5 if i<5 else 3,i+j)
    elif i in (7,8):scene=skeleton(0,jaw=i==8)
    elif i==9:scene=skeleton(1)
    elif i==10:scene=skeleton(2)
    else:scene=skeleton(3)
    if i>=3:
        centers={3:((7,9),(13,15)),4:((6,12),(13,16)),5:((6,16),(14,18)),
                 6:((7,21),(15,22)),7:((7,25),(15,25)),8:((7,23),(15,23))}
        head,hand=centers.get(i,((7,25),(15,25)))
        scene=over(scene,rv.native_hammer(head,hand))
    if i in (7,9):
        for p in [(3,29),(11,30)]:pixel(scene,*p,29)
    return scene


def empty_hood(scene):
    d=ImageDraw.Draw(scene)
    d.polygon([(10,28),(14,25),(16,22),(18,26),(22,28)],fill=8,outline=1)
    d.line([(14,27),(16,24),(18,27)],fill=27,width=1)
    d.line([(11,29),(22,29)],fill=1,width=1)


def mage_death(i):
    scene=im()
    if i==0:return over(scene,BASE['05_hechicero'])
    if i<=3:
        actor,_=rv.mage_attack(min(4,i+1))
        scene=over(scene,actor)
    elif i==4:scene=over(scene,recolor_skin(BASE['05_hechicero'],'magic'))
    if 3<=i<=8:
        burst(scene,24,17,{3:3,4:7,5:11,6:11,7:9,8:7}[i],i,magic=True,ring=i>=6)
    if 6<=i<=10:debris(scene,(24,17),i,magic=True)
    if 7<=i<=10:smoke(scene,(23,20),i,magic=True)
    if i>=10:empty_hood(scene)
    return scene


def bat_faceplant(kick=0):
    scene=im();d=ImageDraw.Draw(scene)
    # Flattened wings and a round belly are new native key poses. The head
    # keeps its pixel dimensions while turning nose-down against the ground.
    d.polygon([(11,24),(6,24),(3,27),(5,28),(4,29),(9,29),(14,27)],fill=2,outline=1)
    d.line([(5,27),(10,26),(13,26)],fill=9,width=1)
    d.polygon([(17,25),(21,24),(25,26),(27,28),(22,29),(17,28)],fill=2,outline=1)
    d.line([(9,25),(8,22-kick),(10,20-kick)],fill=1,width=3)
    d.line([(9,25),(8,22-kick),(10,20-kick)],fill=4,width=1)
    d.line([(13,25),(13,23),(15,22)],fill=1,width=3)
    d.line([(13,25),(13,23),(15,22)],fill=4,width=1)
    d.line([(9,20-kick),(11,20-kick)],fill=1,width=1)
    d.line([(14,22),(16,22)],fill=1,width=1)
    d.polygon([(9,25),(12,24),(17,25),(19,27),(18,29),(10,29),(8,28)],fill=4,outline=1)
    d.line([(11,28),(17,28)],fill=3,width=1)
    d.line([(12,25),(15,25)],fill=5,width=1)
    source=BASE['06_alado']
    mask=((X>=14)&(X<=22)&(Y>=8)&(Y<=11))|((X>=14)&(X<=22)&(Y>=12)&(Y<=20)&np.isin(source,[1,2,3,4,5,6,7,18]))
    head=np.zeros_like(source);head[mask]=source[mask]
    head=core.indexed(close_eye(head));head=head.crop(head.getbbox())
    head=head.rotate(-90,Image.Resampling.NEAREST,expand=True,fillcolor=0)
    head=head.crop(head.getbbox())
    scene=over(scene,head,17,30-head.height)
    return scene


def bat_death(i):
    if i==0:return over(im(),BASE['06_alado'])
    if i==1:
        return over(im(),rv.native_bat('up',dy=-1))
    actor=rv.native_bat('fold')
    actor=core.indexed(close_eye(np.array(actor)))
    angles=[0,0,10,55,115,195,285,375,430,450,445,450,450,450,450,450]
    ground=30 if i<10 else 29
    scene=native_rotation(actor,-angles[i],center=17,ground=ground) if i<10 else bat_faceplant(1 if i in (11,12) else 0)
    if 9<=i<=12:
        for j,(x,y) in enumerate([(10,15),(14,13),(18,15)]):
            if (i+j)%3!=0:
                pixel(scene,x,y,18 if i<11 else 19)
                pixel(scene,x+1,y,20)
    if i in (9,10):
        for p in [(6,29),(27,29),(30,28)]:pixel(scene,*p,29)
    return scene


GENERATORS={'01_navajero':knife_death,'02_lancero':spear_death,'03_escudero':guard_death,
            '04_bruto':skeleton_death,'05_hechicero':mage_death,'06_alado':bat_death}


def split_scene(scene):
    a=np.array(scene);body=a[:,:32].copy()
    fx=np.zeros((32,32),np.uint8)
    fx[:,16:32]=a[:,32:48]
    return body,fx


def combined(body,fx):
    result=over(im(),body)
    return over(result,fx,*FX_OFFSET)


def gallery(items):
    view=Image.new('RGB',(832,968),BG);d=ImageDraw.Draw(view);d.fontmode='1'
    d.text((20,12),'DIABLITOS — DEATH',font=core.font(24,True),fill=core.COLORS[17])
    for j,(s,item) in enumerate(zip(core.SPECS,items)):
        row,col=divmod(j,2);x=col*416+12;y=52+row*302
        p=item.convert('RGBA').resize((384,256),Image.Resampling.NEAREST)
        view.paste(p,(x,y),p)
        d.text((x+6,y+257),s['name'],font=core.font(20,True),fill=core.COLORS[17])
        d.text((x+6,y+282),DESCRIPTIONS[s['id']],font=core.font(13),fill=(213,217,204))
    return view


def main():
    # The existing, approved idle and attack rasters are never regenerated.
    protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.rglob('*.png')
               if '_idle_' in p.name or '_attack_' in p.name or p.parent.name in ('idle','attack','attack_fx')}
    all_animations={}
    for s in core.SPECS:
        key=s['id'];folder=OUT/key
        scenes=[GENERATORS[key](i) for i in range(FRAME_COUNT)]
        pairs=[split_scene(scene) for scene in scenes]
        bodies=[p[0] for p in pairs];effects=[p[1] for p in pairs]
        assert np.array_equal(bodies[0],BASE[key]),key
        assert np.array_equal(bodies[14],bodies[15]) and np.array_equal(effects[14],effects[15]),key
        assert not np.any(np.isin(bodies[-1],[18,19,20,21])),key
        assert len({np.array(scn).tobytes() for scn in scenes})>=10,key
        sheet=core.save_sheet(folder,'death',bodies)
        fx_sheet=core.save_sheet(folder,'death_fx',effects)
        views=[combined(a,b) for a,b in pairs]
        core.save_gif(folder/f'{key}_death_8x.gif',views,TIMES[key],pause=True)
        block={'sheet':sheet,'frames':16,'columns':4,'rows':4,'loop':False,
               'frame_durations_ms':TIMES[key],'effects_sheet':fx_sheet,'effects_offset':list(FX_OFFSET),
               'finish':'hold_last_frame','description':DESCRIPTIONS[key],
               'effects_layer_contains':'only_overflow_beyond_character_canvas'}
        metadata=json.loads((folder/'sprite.json').read_text())
        metadata['revision']=3;metadata['animations']['death']=block
        (folder/'sprite.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
        (folder/'death.json').write_text(json.dumps(block,ensure_ascii=False,indent=2),encoding='utf-8')
        all_animations[key]={'scenes':views,'metadata':metadata}
    for path,digest in protected.items():assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,path
    manifest=json.loads((OUT/'pack.json').read_text())
    manifest['revision']=3;manifest['death_frames_per_model']=16
    manifest['models']=[all_animations[s['id']]['metadata'] for s in core.SPECS]
    (OUT/'pack.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    boards=[];pal=rv.board_palette()
    cycle=math.ceil((max(map(sum,TIMES.values()))+600)/40)*40
    for t in range(0,cycle,40):
        items=[]
        for s in core.SPECS:
            key=s['id'];elapsed=max(0,t-160)
            idx=min(15,int(np.searchsorted(np.cumsum(TIMES[key]),elapsed,side='right')))
            items.append(all_animations[key]['scenes'][idx])
        boards.append(gallery(items).quantize(palette=pal,dither=Image.Dither.NONE))
    boards[0].save(OUT/'diablitos_death_vista.gif',save_all=True,append_images=boards[1:],
                   duration=[40]*len(boards),loop=0,disposal=2,optimize=False)
    review=Image.new('RGB',(768,864),BG);d=ImageDraw.Draw(review)
    for j,s in enumerate(core.SPECS):
        d.text((4,j*144),s['name'],font=core.font(13),fill=core.COLORS[17])
        for col,i in enumerate([0,5,7,15]):
            p=all_animations[s['id']]['scenes'][i].convert('RGBA').resize((192,128),Image.Resampling.NEAREST)
            review.paste(p,(col*192,j*144+16),p)
    review.save(ROOT/'review_enemy_deaths.png')
    (OUT/'LEEME_DEATH.txt').write_text(
        'DIABLITOS — MUERTES CÓMICAS\n\n'
        'Seis muertes distintas, 16 cuadros de 32×32 por enemigo.\n'
        'Hojas de 4 columnas y 4 filas; orden de izquierda a derecha y de arriba abajo.\n'
        'PNG con transparencia binaria; filtro Nearest; sin suavizado.\n'
        'Loop DESACTIVADO. Conservar el último cuadro hasta retirar al enemigo.\n'
        'Los tiempos de cada cuadro están en sprite.json y death.json.\n\n'
        'La hoja death_fx va sincronizada, en posición (16,0) respecto al personaje.\n'
        'Contiene solamente la parte que sobrepasa el lienzo del personaje hacia la derecha.\n'
        'Ambas AnimatedSprite2D centradas. El personaje conserva siempre sus 32×32.\n'
        'La lanza abandona intencionalmente el cuadro por arriba, como un cohete.\n'
        'Los GIF individuales y la vista conjunta se repiten para revisar.\n\n'
        +'\n'.join(f"{s['name']}: {DESCRIPTIONS[s['id']]}" for s in core.SPECS)+
        '\n\nEste paquete incluye los idle y attack existentes, sin cambiar sus PNG.\n'
        'Para reconstruir las muertes: fuentes/create_enemy_deaths.py (Pillow y NumPy).\n',encoding='utf-8')
    previous_readme=OUT/'LEEME_IDLE_ATTACK.txt'
    if not previous_readme.exists():
        previous_readme.write_text((OUT/'LEEME.txt').read_text(),encoding='utf-8')
    (OUT/'LEEME.txt').write_text(
        'DIABLITOS — PAQUETE COMPLETO: IDLE, ATTACK Y DEATH\n\n'
        'Seis enemigos, tres animaciones por enemigo. Cuadros reales de 32×32.\n'
        'Las hojas usan 4 columnas; orden de izquierda a derecha y de arriba abajo.\n\n'
        'IDLE: 8 cuadros, 2 filas, en bucle.\n'
        'ATTACK: 12 cuadros, 3 filas, reproducir una vez.\n'
        'DEATH: 16 cuadros, 4 filas, reproducir una vez y conservar el último cuadro.\n'
        'Cada sprite.json contiene los tiempos por cuadro y las hojas correspondientes.\n\n'
        'Las capas FX usan cuadros de 32×32, sincronizados con el personaje.\n'
        'Colocarlas en (16,0) respecto al personaje; ambas AnimatedSprite2D centradas.\n'
        'Filtro Nearest, transparencia binaria y colores sólidos.\n'
        'Los PNG individuales y las vistas GIF están dentro de cada carpeta.\n'
        'Los GIF de revisión se repiten; Attack y Death del juego van sin bucle.\n\n'
        'Detalles de las muertes en LEEME_DEATH.txt.\n'
        'Detalles de las animaciones anteriores en LEEME_IDLE_ATTACK.txt.\n',encoding='utf-8')
    bundle=ROOT/'diablitos_enemigos_idle_attack_death_32x32.zip'
    with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file() and 'fuentes' not in p.relative_to(OUT).parts and p.resolve()!=bundle.resolve():
                z.write(p,p.relative_to(OUT))
        for name in ['create_enemy_deaths.py','revise_enemy_pack.py','build_enemy_pack.py']:
            z.write(ROOT/name,'fuentes/'+name)
        z.write(ROOT/'diablo_idle_partes_32x32/frames/idle_00.png','fuentes/diablo_idle_partes_32x32/frames/idle_00.png')
        records=[]
        for source in core.SOURCES:
            records.append({**source,'path':f"ilustraciones/{source['key']}.png"})
            p=Path(source['path']);p=p if p.is_absolute() else ROOT/p
            z.write(p,f"fuentes/ilustraciones/{source['key']}.png")
        z.writestr('fuentes/enemy_sources.json',json.dumps(records,indent=2))
    with zipfile.ZipFile(bundle) as z:assert z.testzip() is None
    print(json.dumps({'new_death_animations':6,'death_frames_per_model':16,'native_size':[32,32],
                      'idle_and_attack_preserved':True,'final_frames_still':True,
                      'checks':'passed','bundle':str(bundle)},indent=2))


if __name__=='__main__':main()
