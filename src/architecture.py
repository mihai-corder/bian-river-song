"""Bian River Song | independent, batched architecture generator.

Call build() from Blender 4.5. Metres. The shop-local X axis follows its
frontage, +Y goes inside, and the local origin sits at the centre of the sill.
No external linked assets, no cut-out fronts or camera-only scenery.
"""
import bpy
import math
import os
import random
from math import cos, sin, pi, atan2, sqrt
from mathutils import Vector

R = random.Random(1103)
M = {}
LAYERS = {}
FONT = None


def _colour(h):
    rgb = [int(h[j:j+2], 16) / 255 for j in (0, 2, 4)]
    return tuple(v/12.92 if v < .04045 else ((v+.055)/1.055)**2.4 for v in rgb) + (1.,)


def _mat(key, label, lo, hi, rough=.8, size=1., stretch=None, bump=.13, emit=0.):
    m = bpy.data.materials.new("ARC • " + label)
    M[key] = m
    m.diffuse_color = _colour(hi)
    m.use_nodes = True
    n = m.node_tree.nodes
    link = m.node_tree.links.new
    bs = n.get("Principled BSDF")
    bs.inputs["Roughness"].default_value = rough
    if emit:
        bs.inputs["Emission Color"].default_value = _colour(hi)
        bs.inputs["Emission Strength"].default_value = emit
    if lo == hi:
        bs.inputs["Base Color"].default_value = _colour(lo)
        return
    tc = n.new("ShaderNodeTexCoord"); tc.location = (-980, 260)
    co = tc.outputs["Object"]
    if stretch:
        mul = n.new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"; mul.location = (-800, 250)
        mul.inputs[1].default_value = stretch
        link(co, mul.inputs[0]); co = mul.outputs[0]
    noise = n.new("ShaderNodeTexNoise"); noise.location = (-600, 240)
    noise.inputs["Scale"].default_value = size
    noise.inputs["Detail"].default_value = 4.
    noise.inputs["Roughness"].default_value = .65
    link(co, noise.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB"); ramp.location = (-380, 230)
    for e, at, h in zip(ramp.color_ramp.elements, (.23, .75), (lo, hi)):
        e.position = at; e.color = _colour(h)
    link(noise.outputs[0], ramp.inputs[0]); link(ramp.outputs[0], bs.inputs["Base Color"])
    if bump:
        b = n.new("ShaderNodeBump"); b.location = (-280, -120)
        b.inputs["Distance"].default_value = .013 if size < 6 else .003
        b.inputs["Strength"].default_value = bump
        link(noise.outputs[0], b.inputs["Height"]); link(b.outputs[0], bs.inputs["Normal"])


def _materials():
    _mat('p', 'Hemp lime plaster · sun bleached', '8a7c64', 'e0d5b9', .88, 2.2, (1.2,1.2,.7), .22)
    _mat('o', 'Earth and straw infill', '775b3f', 'c2a67e', .91, 2.7, (1.3,1.3,.8), .21)
    _mat('e', 'Rammed earth · lift strata', '665440', 'b8a17d', .94, 1.5, (1,1,6), .29)
    _mat('b', 'Grey fired brick', '504c46', '93897b', .87, 4., (1,1,1.8), .24)
    _mat('s', 'Doorstep · grey stone', '625e52', 'b0a895', .81, 4., bump=.31)
    _mat('m', 'Mortar, grime', '37352e', '5e5449', .91, 3.)
    _mat('w', 'Chestnut · vertical grain', '3e2b1c', '885f40', .67, 2.3, (12,12,.85), .18)
    _mat('h', 'Chestnut · lintels', '39271c', '8e6946', .72, 2.1, (.8,13,13), .19)
    _mat('d', 'Old pine · dark stain', '2b211a', '59432f', .72, 3., (1,1,5), .12)
    _mat('f', 'Shop counter · worn edges', '705135', 'b99a6d', .69, 2.7, (1,10,10), .18)
    _mat('r', 'Red ochre distemper', '532d21', '97432b', .72, 6., (2,2,.6), .1)
    _mat('t', 'Fired tile · blue grey', '373b3c', '72736a', .78, 3.6, bump=.18)
    _mat('u', 'Weathered ridge rolls', '464847', '808076', .74, 6., bump=.14)
    _mat('v', 'Repaired tile · smoke stain', '2b302f', '585b55', .78, 4., bump=.15)
    _mat('a', 'Reed and straw thatch', '584b33', 'ad905e', .94, 3., (16,1.2,1.1), .41)
    _mat('aa', 'Reed and straw · damp ends', '4e402d', '937b55', .93, 4., (13,1.,1.1), .42)
    _mat('ab', 'Reed and straw · sun stems', '6f5939', 'baa673', .92, 4., (20,1.2,1.), .42)
    _mat('c', 'Undyed hemp canvas', 'a28e66', 'd6c49c', .91, 6., bump=.15)
    _mat('i', 'Indigo hemp', '334345', '627778', .9, 7.)
    _mat('j', 'Madder cotton', '783e2d', 'af6546', .91, 7.)
    _mat('k', 'Ink', '201e1a', '201e1a', .84)
    _mat('l', 'Window paper', '887549', 'c9b182', .86, 5., bump=.05, emit=.075)
    _mat('x', 'Celadon bowls', '727559', 'acb293', .31, 9., bump=.025)
    _mat('y', 'Brown glazed ware', '352a21', '69442e', .34, 7., bump=.035)
    _mat('g', 'Unfired clay', '814732', 'b2734b', .83, 4.)
    _mat('z', 'Wick glow', 'ffbc62', 'ffbc62', .66, emit=2.7)


class B:
    """One local bmesh-like accumulator per building; all polygons opaque."""
    def __init__(self, name, layer, x, y, yaw=0, z=.92):
        self.name = name
        self.layer = layer
        self.loc = (x,y,z); self.yaw = yaw
        self.v=[]; self.f=[]; self.mi=[]; self.mats={}
        self.letters=[]; self.anchors=[]; self.awning=[]

    def poly(self, pts, mat):
        start = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(start, start+len(pts))))
        self.mi.append(self.mats.setdefault(mat,len(self.mats)))

    def block(self, pts, mat):
        start = len(self.v)
        self.v.extend(pts)
        self.f.extend(tuple(start+j for j in q) for q in
                      ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))
        self.mi.extend([self.mats.setdefault(mat,len(self.mats))]*6)

    def box(self, x,y,z, w,d,h, mat):
        u=x-w*.5; v=x+w*.5; q=y-d*.5; r=y+d*.5; t=z-h*.5; s=z+h*.5
        self.block([(u,q,t),(v,q,t),(v,r,t),(u,r,t),
                    (u,q,s),(v,q,s),(v,r,s),(u,r,s)],mat)

    def beam(self, a, b, w, h, mat):
        a=Vector(a); b=Vector(b); t=b-a
        if t.length < .0001: return
        t.normalize()
        u=t.cross(Vector((0,0,1)) if abs(t.z)<.98 else Vector((0,1,0))).normalized()*(w/2)
        v=t.cross(u).normalized()*(h/2)
        self.block([tuple(c+u*i+v*j) for c in (a,b) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],mat)

    def pot(self,x,y,z,rad,height,mat,kind='pot',n=9):
        profile={'pot':((.04,.60),(.33,1),(.74,.92),(.91,.57),(1,.65)),
                 'bowl':((0,.48),(.26,.67),(1,1),(.95,.82),(.5,.59)),
                 'bucket':((0,.84),(.91,1),(1,1.05)),
                 'post':((0,1),(1,1))}[kind]
        rows=[[(x+rad*rr*cos(i*2*pi/n),y+rad*rr*sin(i*2*pi/n),z+height*hh) for i in range(n)] for hh,rr in profile]
        for row,upper in zip(rows, rows[1:]):
            for i in range(n): self.poly([row[i-1],row[i],upper[i],upper[i-1]],mat)
        self.poly(rows[-1],mat if kind=='post' else 'd')

    def commit(self):
        me=bpy.data.meshes.new(self.name)
        me.from_pydata(self.v,[],self.f)
        for mat in self.mats: me.materials.append(M[mat])
        me.polygons.foreach_set('material_index',self.mi)
        me.update()
        ob=bpy.data.objects.new(self.name,me)
        LAYERS[self.layer].objects.link(ob)
        ob.location=self.loc; ob.rotation_euler[2]=self.yaw
        if self.awning and self.name.startswith(('S03 ','S05 ','S10 ','S11 ','N02 ','N03 ','N04 ','Quay 05 ','Cottage 04','Cottage 07')):
            basis=ob.shape_key_add(name='Awning at rest',from_mix=False)
            gust=ob.shape_key_add(name='Hemp • wind pressure',from_mix=False)
            for idx,dx,dy,dz in self.awning:
                gust.data[idx].co.xyz=basis.data[idx].co+Vector((dx,dy,dz))
            fcu=gust.driver_add('value')
            phase=(self.loc[0]*.71+self.loc[1]*.27)%6.283
            fcu.driver.expression='0.48+0.28*sin(frame*0.095+%.4f)+0.18*sin(frame*0.209+%.4f)'%(phase,phase*.31)
        for loc in self.anchors:
            em=bpy.data.objects.new('SMOKE_ANCHOR • '+self.name, None)
            LAYERS[self.layer].objects.link(em)
            em.empty_display_type='SPHERE'; em.empty_display_size=.14
            c,s=cos(self.yaw),sin(self.yaw)
            em.location=(self.loc[0]+loc[0]*c-loc[1]*s,self.loc[1]+loc[1]*c+loc[0]*s,self.loc[2]+loc[2])
        for letter in self.letters:
            _letters(ob, self.layer, *letter)
        return ob


def _letters(parent,layer,text,loc,size,yaw=0.):
    if not FONT: return
    curve=bpy.data.curves.new("Hand • "+text,'FONT')
    curve.body='\n'.join(text); curve.font=FONT
    curve.align_x='CENTER'; curve.align_y='CENTER'
    curve.size=size; curve.space_line=.98; curve.resolution_u=3
    curve.materials.append(M['k'])
    ob=bpy.data.objects.new("Shop sign • "+text,curve)
    LAYERS[layer].objects.link(ob)
    ob.parent=parent; ob.location=loc; ob.rotation_euler=(pi/2,0.,yaw)
    return ob



def roof(b,w,d,z,hi,mat='t',style='gable',level=1,mid=None,over=.64):
    """Ridged, shallow roof. Main planes are concave, end hips meet real ridges."""
    cy=d/2 if mid is None else mid
    a=w/2+over
    dep=d/2+over
    dhip=0 if style=='gable' else (min(dep*.82,a*.72) if style=='hip' else min(dep*.48,a*.54))
    top=1. if style!='half' else .59
    straw=(mat=='a')
    rim='a' if straw else 'u'
    lift = .04 if style=='gable' else .25 if style=='hip' else .145
    thick= .17 if straw else .105
    def rho(t): return a-dhip*min(t/top,1.)
    def zval(t,u): return z+hi*(.59*t+.41*t*t)+lift*abs(u)**6*(1-t)**2
    def xyz(u,t,sd): return (rho(t)*u,cy+sd*dep*(1-t),zval(t,u))
    def lower(p,h): return (p[0],p[1],p[2]-h)
    def up(p,h): return (p[0],p[1],p[2]+h)
    def face(pts,front,material): b.poly(pts if front else list(reversed(pts)),material)
    ts = [0,.30,.65,1.] if level else [0,.5,1.]
    if style=='half': ts=[0,.29,.59,.81,1.]
    seg=12 if level else 6
    for sd in (-1,1):
        for i in range(seg):
            u0,u1=-1+2*i/seg,-1+2*(i+1)/seg
            for t,t2 in zip(ts,ts[1:]):
                q=[xyz(u0,t,sd),xyz(u1,t,sd),xyz(u1,t2,sd),xyz(u0,t2,sd)]
                face(q,sd<0,mat)
                face([lower(p,thick) for p in q],sd>0,'d' if not straw else 'a')
            r,s=xyz(u0,0,sd),xyz(u1,0,sd)
            face([lower(r,thick),lower(s,thick),s,r],sd<0,'a' if straw else 'd')
        if straw:
            # Courses of overlapping cut sheaves. Isolate local variation from
            # the block-layout random stream so no doors or shutters move.
            rng=random.Random(round(b.loc[0]*139)+sd*4701)
            hero=b.name in ('Cottage 03','Cottage 04','Cottage 05','Cottage 06','Cottage 07')
            count=round(2*a/(.145 if hero else .273))
            courses=max(5,round(dep/.478))
            def surface(u,t,h,dx=0.):
                a0,a1=next(((p,q) for p,q in zip(ts,ts[1:]) if p<=t<=q), (ts[0],ts[1]) if t<0 else (ts[-2],1.))
                zz=zval(a0,u)+(zval(a1,u)-zval(a0,u))*(t-a0)/(a1-a0)
                return (u*a+dx,cy+sd*dep*(1-t),zz+h)
            for j in range(courses):
                t2=min(1.,(j+1.25)/courses)
                off=rng.uniform(-.54,.54)
                for k in range(count):
                    u0=max(-1.016,-1+2*(k+off-.104)/count)
                    u1=min(1.016,-1+2*(k+1+off+.107)/count)
                    if k==0: u0=-1.008
                    if k==count-1:u1=1.008
                    t0=(j-rng.uniform(.002,.178))/courses
                    tone=rng.choice(('a','a','a','aa','ab','aa','a'))
                    hh=rng.uniform(.092,.148)
                    dx=rng.uniform(-.054,.054)
                    p=surface(u0,t0,hh*.82)
                    q=surface(u1,t0+rng.uniform(-.014,.014),hh*.88)
                    m=surface((u0+u1)*.5,t0-.008,hh)
                    r=surface(u0,t2,.05,dx)
                    s=surface(u1,t2,.049,dx)
                    n=surface((u0+u1)*.5,t2,.082,dx)
                    face([p,m,n,r],sd<0,tone)
                    face([m,q,s,n],sd<0,tone)
                    face([lower(p,.074),lower(q,.074),q,m,p],sd<0,'aa')
                    for jj in range(4 if hero else 1):
                        u=rng.uniform(u0,u1); length=rng.uniform(.062,.128)
                        t=t0-rng.uniform(.003,.022); w=rng.uniform(.002,.005)
                        f=surface(u,t,hh+rng.uniform(-.031,.007))
                        g=surface(u-w,t+length,hh-.018,dx*.5)
                        r=surface(u+w,t+length,hh-.005,dx*.5)
                        face([f,r,g],sd<0,rng.choice(('a','ab','aa')))
            # Compact cap of dark folded straw with irregular bindings.
            for k in range(count):
                u=-1+2*k/count; v=u+2/count
                lip=.911+rng.uniform(-.025,.015)
                p=surface(u,lip,.137); q=surface(v,lip-.009,.154)
                r=surface(v,1,.225); s=surface(u,1,.225)
                face([p,q,r,s],sd<0,rng.choice(('a','aa','aa')))
                if k%4==0:
                    b.beam(surface(u,lip-.034,.179),surface(u,1,.24),.038,.032,'d')
        if level:
            # The fine ridges are long triangular tile rolls; avoid per-tile objects.
            rolls=max(8,round(2*a/(.25 if not straw else .19)))
            for i in range(rolls+1):
                u=-1+2*i/rolls
                tone=R.choice(['u','t','u',mat]) if not straw else R.choice(['a','a','o'])
                breadth=(.053 if not straw else .025)/a
                r_height=R.uniform(.039,.063) if not straw else R.uniform(.014,.043)
                for t,t2 in zip(ts,ts[1:]):
                    edge,far=up(xyz(u,t,sd),r_height),up(xyz(u,t2,sd),r_height)
                    for side in (-1,1):
                        x0,x1=xyz(u+side*breadth,t,sd),xyz(u+side*breadth,t2,sd)
                        face([x0,edge,far,x1],side*sd>0,tone)
                if not straw and (level>1 or b.name.startswith(('S07 ','S12 ','S13 ','S14 ','Quay 0'))):
                    # Staggered laps interrupt the barrel-tile rolls. Keep the lips
                    # on the true piecewise roof rather than a second smooth shell.
                    for j,(t,t2) in enumerate(zip(ts,ts[1:])):
                        n=max(1,round(dep*(t2-t)/.31))
                        def interp(px,py,f): return tuple(p+(q-p)*f for p,q in zip(px,py))
                        for k in range(n):
                            f=(k+.47+.166*sin(i*3.83+j*.9+k*.44))/n
                            ew=.037/(dep*(t2-t))
                            left=interp(xyz(u,t,sd),xyz(u,t2,sd),f)
                            right=interp(xyz(u,t,sd),xyz(u,t2,sd),f+ew)
                            for side in (-1,1):
                                uu=u+side*breadth
                                e0=interp(xyz(uu,t,sd),xyz(uu,t2,sd),f)
                                e1=interp(xyz(uu,t,sd),xyz(uu,t2,sd),f+ew)
                                face([up(e0,.012),up(left,r_height+.014),up(right,r_height+.002),up(e1,.001)],
                                     side*sd>0, 'u' if (i+j+k)%6 else 't')
                if level>1 and not straw:
                    p=xyz(u,0,sd)
                    b.poly([(p[0]+.059*cos(k*pi/4),p[1]+.013*sd,p[2]-.011+.054*sin(k*pi/4)) for k in (range(8) if sd<0 else range(7,-1,-1))],tone)
                if straw:
                    p=xyz(u,0,sd)
                    b.beam(lower(p,.04), (p[0]+R.uniform(-.05,.05),p[1]+sd*R.uniform(.045,.18),p[2]-R.uniform(.14,.28)), .065,.047,'a')
            nr=max(3,round(w/.49))
            for i in range(nr+1):
                u=(i/nr-.5)*w/a
                r=lower(xyz(u,0,sd),thick+.037)
                s=lower(xyz(u,.24,sd),thick+.035)
                b.beam(r,s,.076,.086,'h')
    for side in (-1,1):
        for sd in (-1,1):
            for t,t2 in zip(ts,ts[1:]):
                p,q=xyz(side,t,sd),xyz(side,t2,sd)
                if style=='gable' or t>=top:
                    face([lower(p,thick),lower(q,thick),q,p],sd*side<0,'h' if not straw else 'a')
                b.beam(up(p,.025),up(q,.025),.12 if not straw else .075,.095,rim)
        if dhip:
            # Side planes conform to the same two hip lines, not transparent cards.
            def hp(u,t):
                return (side*rho(t), cy+u*dep*(1-t), zval(t,1.)-lift*(1-abs(u)**5)*(1-t/top)**2)
            n=8
            for t,t2 in zip(ts,ts[1:]):
                if t>=top: break
                for j in range(n):
                    u=-1+j*2/n; v=-1+(j+1)*2/n
                    pts=[hp(u,t),hp(v,t),hp(v,t2)]
                    if t2<1: pts.append(hp(u,t2))
                    face(pts,side>0,mat)
                    face([lower(p,thick) for p in pts],side<0,'d')
                    if t==0:
                        p,q=pts[:2]
                        face([lower(p,thick),lower(q,thick),q,p],side>0,'h')
            if level:
                N=max(8,round(2*dep/.28))
                for j in range(1,N):
                    u=-1+2*j/N
                    for t,t2 in zip(ts,ts[1:]):
                        if t>=top: break
                        p,q=up(hp(u,t),.025),up(hp(u,t2),.025)
                        b.beam(p,q,.06,.052,rim)
            if style=='half':
                xx=side*rho(1)
                for sd in (-1,1):
                    p=xyz(side,top,sd); q=xyz(side,1,sd)
                    b.poly([(xx,p[1],p[2]-.01),(xx,cy,p[2]-.01),(xx,cy,q[2]-.04)],'p')
                    b.beam((xx,p[1],p[2]),(xx,cy,p[2]),.11,.14,'h')
        else:
            # The end wall is inset behind the projecting gable eave.
            x=side*(w/2-.05)
            gt=[over/dep]+[k for k in ts if k>over/dep+.00001]
            def gable_point(t,sd):
                a0,a1=next((t0,t1) for t0,t1 in zip(ts,ts[1:]) if t0<=t<=t1)
                u=x/a
                t0=(t-a0)/(a1-a0)
                return (x,cy+sd*dep*(1-t),zval(a0,u)*(1-t0)+zval(a1,u)*t0)
            for sd in (-1,1):
                for t,t2 in zip(gt,gt[1:]):
                    p,q=gable_point(t,sd),gable_point(t2,sd)
                    y0,y1=p[1],q[1]
                    face([(x,y0,z-.18),(x,y1,z-.18),(x,y1,q[2]-.025),(x,y0,p[2]-.025)],
                         sd*side<0,'o' if straw else 'p')
                    if level: b.beam((x+side*.06,y0,p[2]-.15),(x+side*.06,y1,q[2]-.15),.10,.10,'d')
                if side==1:
                    h= gable_point(gt[0],sd)[2]-z-thick+.032
                    b.box(0,cy+sd*(d*.5-.018),z+h*.5-.056,w-.014,.127,h+.115,'d')
            if level:
                for u in (-.22,0,.22):
                    ht=hi*(1-abs(u)*1.8)
                    b.box(x+side*.046,cy+u*d,z+ht*.5-.09,.104,.12,ht+.1,'w')
    rr=rho(1.)
    b.box(0,cy,z+hi+.04,rr*2+.30,.24,.16,'a' if straw else 'v')
    if not straw:
        b.box(0,cy,z+hi+.16,rr*2+.30,.135,.117,'u')
        if style!='gable' or level>1:
            for side in (-1,1):
                b.beam((side*(rr-.17),cy,z+hi+.12),(side*(rr+.19),cy,z+hi+.27),.18,.17,'v')
                if style=='hip':
                    b.beam((side*(rr+.19),cy,z+hi+.18),(side*(rr+.25),cy,z+hi+.66),.21,.27,'v')
                    b.beam((side*(rr+.25),cy,z+hi+.66),(side*(rr+.06),cy,z+hi+.84),.15,.20,'u')


def window(b,x,y,z,ww,hh,lit=False,level=1):
    b.box(x,y,z,ww,.065,hh,'l' if lit else 'd')
    for xx in (-ww/2,ww/2): b.box(x+xx,y-.055,z,.067,.075,hh+.08,'w')
    for zz in (-hh/2,hh/2): b.box(x,y-.055,z+zz,ww+.10,.09,.078,'h')
    if level:
        num=max(3,round(ww/.145))
        for i in range(1,num): b.box(x+ww*(i/num-.5),y-.045,z,.029,.044,hh,'w')
        for v in (-.22,.23): b.box(x,y-.052,z+v*hh,ww,.066,.035,'h')


def shade(b,x0,y0,z0,w,proj,col,height=2.25,level=1):
    # A canvas pitched from the front purlin; cloth between tie-downs sags.
    start=len(b.v)
    n=18 if level else 6
    def point(i,j):
        u=i/n; f=j/4
        return (x0+(u-.5)*w,y0-proj*f,z0-(z0-height)*f-.145*sin(pi*f)
                +.032*sin(u*9*pi+f*1.3)-.100*sin(u*pi)**2*f)
    for i in range(n):
        for j in range(4):
            b.poly([point(i,j+1),point(i+1,j+1),point(i+1,j),point(i,j)],col)
        p,q=point(i,4),point(i+1,4)
        b.poly([(p[0],p[1],p[2]-.105),(q[0],q[1],q[2]-.105),q,p],col)
    for idx in range(start,len(b.v)):
        xx,yy,zz=b.v[idx]
        edge=max(0.,1-(2*(xx-x0)/w)**2)
        drape=max(0.,(y0-yy)/proj)
        weight=edge*drape
        b.awning.append((idx,.009*weight,.043*weight,.073*weight*(.5+.5*sin(xx*3+yy))))
    for side in (-1,1):
        a=(x0+side*(w*.5-.09),y0-proj+.045,height)
        b.beam((a[0]+side*.06,a[1]-.08,.005),a,.065,.07,'w')
        b.beam(a,(a[0],y0,z0),.078,.06,'f')
    b.box(x0,y0-proj+.045,height-.046,w+.24,.071,.063,'h')


def bracket(b,x,y,z,sign=1,dy=1.,scale=1.):
    # Compact stepped corbel sets; restricted to upper-status landmarks.
    s=scale
    for i in range(3):
        yy=y-dy*sign*s*i*.205
        b.box(x,yy,z+s*.19*i,s*(.32+i*.14),s*(.31+.13*i),.14*s,'r')
        b.box(x,yy,z+s*(.19*i+.108),s*(.66+.25*i),s*.14,.103*s,'h')
        if i>0:
            for dx in [-1,1]:
                b.box(x+s*dx*(.18+.10*i),yy,z+s*(.19*i+.17),s*.13,s*.18,s*.125,'r')



def table(b,x,y,z,w,d,h,detail=1,stock=True):
    b.box(x,y,z+h-.054,w,d,.106,'f')
    for i in (-1,1):
        for j in (-1,1):
            b.box(x+i*(w*.5-.094),y+j*(d*.5-.07),z+h*.47,.083,.077,h*.94,'w')
    if detail:
        b.box(x,y,z+.20,w-.14,.095,.074,'d')
        if stock:
            for k in range(max(2,int(w/.4))):
                xx=x-w/2+.235+k*.40
                b.pot(xx,y+R.uniform(-.064,.064),z+h,.155,R.uniform(.105,.155),R.choice(['x','y','x']),'bowl',8)


def wheel(b,x,y,z,rad):
    n=16
    for i in range(n):
        q=2*pi*i/n; r=2*pi*(i+1)/n
        c=(x+rad*cos(q),y,z+rad*sin(q))
        b.beam(c,(x+rad*cos(r),y,z+rad*sin(r)),.083,.084,'d')
        if i%2==0: b.beam((x,y,z),c,.048,.037,'f')
    b.box(x,y,z,.16,.36,.16,'h')


def hang(b,txt,x,yy,top,sw=.53):
    if not txt: return
    ht=min(2.08,.45*len(txt)+.19)
    zz=top-ht*.5
    b.box(x,yy+.19,top+.095,.096,.58,.116,'h')
    b.box(x,yy,zz,sw+.093,.088,ht+.075,'d')
    b.box(x,yy-.048,zz,sw,.017,ht,'c')
    for side in (-1,1):
        b.box(x+side*(sw*.5-.021),yy-.064,zz,.022,.017,ht-.035,'r')
    b.letters.append((txt,(x,yy-.065,zz),min(sw*.79,(ht-.075)/len(txt)*.95)))


def lantern(b,x,y,z):
    b.box(x,y,z,.285,.26,.48,'l')
    for dy in (-.133,.133):
        for dx in (-.146,.146): b.box(x+dx,y+dy,z,.022,.027,.50,'d')
    for dz in (-.26,.26): b.box(x,y,z+dz,.345,.30,.047,'h')
    b.box(x,y,z+.34,.025,.021,.145,'d')


def _cloth(b,x,y,top,w,h,colour,phase=0.,swing=.04):
    # A real hanging remnant, hemmed edge and folds; the wind falls off at the peg.
    k=len(b.v)
    def q(i,j):
        u=i/12; v=j/5
        return (x+(u-.5)*w*(1+.047*v)+.023*sin(v*3.8+phase)*v,
                y+(.012+.022*v)*sin(u*14+phase+v*.9)-.044*v*v,
                top-h*v-.032*sin(u*pi)*v+.021*sin(u*8+phase)*v)
    for i in range(12):
        for j in range(5):
            b.poly([q(i,j+1),q(i+1,j+1),q(i+1,j),q(i,j)],colour)
    if swing:
        for i in range(k,len(b.v)):
            xx,yy,zz=b.v[i]
            weight=max(0.,(top-zz)/h)**1.6
            b.awning.append((i,swing*.19*weight,-swing*weight*(1+.35*sin(xx*7)),swing*.32*weight*sin(xx*4+zz)))


def _winejar(b,x,y,z,r,h,colour):
    # A storage jar weighted at the foot, tied cloth cover over a flared neck.
    b.pot(x,y,z-.035*h,r,h,'y','pot',24)
    for j in range(20):
        def q(i,f):
            t=2*pi*i/20
            rr=r*((.79+.058*sin(7*t))*f+.67*(1-f))
            return (x+rr*cos(t),y+rr*sin(t),z+h*(.99-.19*f)-.023*f*sin(t*5))
        b.poly([q(j+1,0),q(j,0),q(j,1),q(j+1,1)],colour)
    b.pot(x,y,z+.99*h,r*.67,.014,colour,'post',20)
    b.pot(x,y,z+.911*h,r*.754,.021,'a','post',20)
    for k in (-1,1): b.beam((x,y-r*.752,z+.918*h),(x+k*.066,y-r*.957,z+.65*h),.019,.012,'a')


def _rack(b,x,y,w,top):
    # A freestanding clothes horse with forked feet, not attached to the camera.
    for side in (-1,1):
        xx=x+side*w*.45
        for s in (-1,1):
            b.beam((xx,y+s*.315,-.128),(xx,y-s*.014,top+.109),.049,.052,'w')
        b.box(xx,y,.286,.049,.569,.045,'h')
    b.box(x,y,top,w+.32,.072,.061,'f')


def _shop_details(b,w,d,base,height):
    if b.name.startswith('N03 '):
        # Dyed cloth, linen and silk. The unoccupied central bay is the entrance.
        _rack(b,2.19,-.88,1.94,1.95)
        for i,(xx,ww,hh,ma) in enumerate(((1.61,.61,1.38,'i'),(2.235,.45,.86,'c'),(2.73,.40,1.17,'j'))):
            _cloth(b,xx,-.924,1.978,ww,hh,ma,i*1.8,.091)
        xx=-w/3
        for j in range(7):
            b.box(xx+.63+.033*cos(j),.341,base+.89+j*.074,.67-.021*j,.348,.072,('i','c','c','j','c','i','c')[j])
        _cloth(b,xx+.61,-.105,base+1.374,.61,.924,'i',1.6,.021)
        b.box(xx+.61,.127,base+1.37,.61,.46,.025,'i')
        for j in range(5):
            b.beam((xx-.629+j*.22,.8,base+.14),(xx-.45+j*.22,.39,base+1.56+.101*j),.153,.186,('c','a','c','i','c')[j])
        b.box(-w*.166,.17,base+height-.39,w*.313,.067,.062,'h')
        # Split cane roller blind catches fine glancing highlights above the counter.
        for j in range(17):
            b.box(xx,.15,base+height-.45-j*.038,w*.265,.029,.031,'a' if j%4 else 'f')
        for side in (-1,1): b.box(xx+side*.682,.119,base+height-.761,.015,.022,.672,'d')
        b.box(xx,.116,base+height-1.09,w*.275,.087,.089,'f')
    elif b.name.startswith('N04 '):
        # Tied jars on a shallow timber sleeper, with a tasting bench and used cup.
        b.box(-2.88,-.985,.067,1.736,1.012,.148,'d')
        for i in range(5): b.box(-2.88,-1.39+i*.201,.153,1.83,.19,.061,'f')
        for i,(x,y,r,h) in enumerate(((-3.359,-.776,.302,.84),(-2.593,-.783,.312,.869),(-2.997,-1.253,.235,.634))):
            _winejar(b,x,y,.184,r,h,'j' if i!=1 else 'c')
        table(b,2.87,-.958,.0,1.325,.762,.774,0,False)
        table(b,2.74,-1.694,-.038,1.055,.284,.49,0,False)
        b.pot(2.591,-.874,.775,.134,.333,'y','pot',16)
        for xx,yy in ((2.982,-1.112),(3.232,-.926)):
            b.pot(xx,yy,.775,.081,.076,'x','bowl',16)
        b.beam((2.329,-1.201,.784),(2.678,-1.1,.784),.013,.012,'h')
        b.beam((2.32,-1.18,.784),(2.67,-1.066,.784),.013,.012,'h')
        # An unadorned two-sided wine board projects perpendicular to the facade.
        xx=w/2-.124; zz=base+height-.765
        b.box(xx,-.682,zz+.626,.091,1.651,.112,'h')
        b.beam((xx,-.07,zz+.091),(xx,-.65,zz+.585),.067,.061,'w')
        for yy in (-.653,-1.27):
            b.box(xx,yy,zz+.485,.029,.036,.218,'m')
        b.box(xx,-.951,zz,.084,.764,.803,'d')
        for s in (-1,1):
            b.box(xx+s*.047,-.951,zz,.021,.695,.727,'c')
            b.letters.append(('酒',(xx+s*.061,-.951,zz),.589,s*pi/2))
        # Short hanging curtain just inside the entrance, tucked above head height.
        b.box(.123,.62,base+height-.276,2.316,.062,.066,'f')
        for i in range(4): _cloth(b,-.71+.55*i,.589,base+height-.264,.501,.673-.024*i,'i',i*.62,.035)
    elif b.name.startswith('S11 '):
        table(b,2.214,-.833,.0,1.75,.749,.756,0,False)
        for x in (1.661,2.643):
            b.pot(x,-.893,.758,.137,.097,'x','bowl',16)
            b.pot(x,-.893,.863,.085,.056,'c','bowl',14)
        b.pot(2.026,-.777,.758,.176,.265,'m','pot',16)
        b.pot(2.026,-.777,1.028,.106,.027,'h','post',16)
        b.beam((2.158,-.776,.932),(2.355,-.798,1.007),.068,.071,'m')
        for k in range(12):
            def at(i): return (2.026+.155*cos(pi*i/12),-.777,.993+.185*sin(pi*i/12))
            b.beam(at(k),at(k+1),.016,.019,'w')
        b.box(2.85,-.967,.769,.276,.489,.021,'c')
        _cloth(b,2.85,-1.231,.775,.281,.373,'c',.85,.036)
        table(b,2.19,-1.56,-.034,1.15,.252,.461,0,False)
        b.pot(-2.15,-.902,-.035,.326,.64,'f','bucket',16)
        for z in (.158,.522):
            b.pot(-2.15,-.902,z,.321,.028,'m','post',16)
    elif b.name in ('Cottage 04','Cottage 06','Cottage 07'):
        # Drying frames and split fuel marks, away from the passage.
        if b.name != 'Cottage 06':
            _rack(b,1.55,-.89,1.832,1.65)
            _cloth(b,1.27,-.92,1.681,.867,1.127,'c',.2,.051)
            _cloth(b,2.019,-.92,1.681,.445,.938,'i',1.35,.071)
        for j in range(6):
            for i in range(7-j):
                yy=-.39-i*.116-j*.06; zz=.022+j*.104
                b.beam((-w*.464-.074*sin(j*11),yy,zz),(-w*.245+.111*sin(i*41+j),yy+.055*sin(j),zz+.031),.106,.098,'h' if (i+j)%3 else 'f')


def _bend():
    # Beyond the axial shopping street, a staggered junction leads to both alleys.
    # Six four-sided buildings: no backdrops, image cards or one-sided facades.
    for i,(x,y,theta,w,d,h,kind,st,can) in enumerate((
        (120.17,-18.23,-.117,5.26,4.57,2.85,'market',1,1),
        (120.48,-31.12,pi+.098,5.34,5.17,3.15,'house',1,0),
        (130.14,-35.26,-1.48,8.31,5.61,3.11,'warehouse',1,0),
        (128.53,-24.06,-1.534,9.63,5.86,3.28,'market',2,1),
        (129.76,-13.39,-1.66,8.04,5.45,2.96,'house',1,0),
        (128.39,-4.62,-1.478,5.72,5.02,3.16,'market',1,1))):
        house('Bend %02d • lane return'%(i+1),'town',x,y,theta,w,d,h,kind,st,1,'',can,False,i==3)


def house(name,layer,x,y,theta,w,d,height,kind='market',storeys=1,level=1,
          sign='',canopy=False,chimney=False,hip=False):
    try:
        from common import bank_z
        ground=bank_z(x,y)-.02
    except ImportError:
        ground=.92
    b=B(name,layer,x,y,theta,ground)
    village=(kind=='rural')
    shop=kind in ['market','wine','herb','wheel','food']
    inn=kind in ['wine','herb']
    warehouse=(kind=='warehouse')
    sz=.22 if inn or warehouse else .16
    lf=R.choice(['p','p','o']) if not village else 'o'
    base=.215 if not village else .172
    corners= w*.5
    cap=height*storeys+base
    roofs='a' if village else R.choice(['t','t','t','v'])
    floor='s' if inn else 'b'
    # Threshold, foundation, and independent posted structure.
    b.box(0,d/2,base*.5-.42,w+.21,d+.20,base+.84,'m')
    b.box(0,d/2,base-.069,w+.25,d+.25,.138,floor)
    if shop or warehouse:
        b.box(0,-.26,base*.23,w-.13,.38,.103,'s')
        b.box(0,-.105,base-.039,w-.06,.24,.088,'f')
    num=max(2,round(w/(2.54 if inn else 2.95)))
    colfaces=[-corners+w*j/num for j in range(num+1)]
    for j,xx in enumerate(colfaces):
        for yy in (0,d):
            b.box(xx,yy,base+.07,sz+.14,sz+.12,.15,'s')
            b.box(xx,yy,(cap+base)*.5,sz,sz,cap-base,'w' if not inn else 'r')
        if level:
            for sg in (-1,1):
                if (j==0 and sg<0) or (j==num and sg>0): continue
                b.beam((xx,0,base+height-.70),(xx+sg*.47,0,base+height-.23),.081,.104,'h')
        if inn:
            bracket(b,xx,0,cap-.76,scale=.78)
    # Back wall, side planes, visible side framing.
    b.box(0,d,(base+cap)/2-.058,w,.141,cap-base-.115,lf)
    for side in (-1,1):
        xx=side*corners
        b.box(xx,d/2,(base+cap)/2-.055,.134,d,cap-base-.105,lf)
        b.box(xx,d/2,base+.126,.165,d,.25,'m')
        b.box(xx,d/2,(base+cap)/2,.195,.179,cap-base,'w')
        for storey in range(storeys):
            b.box(xx,d*.5,base+height*(storey+1)-.19,.205,d+.16,.187,'d')
        if level and not village:
            zz=base+height*.61
            b.box(xx+side*.080,d*.733,zz,.054,d*.32,.85,'d')
            for i in range(7):
                b.box(xx+side*.106,d*(.585+.049*i),zz,.052,.04,.88,'w')
            for k in [-1,1]:
                b.box(xx+side*.092,d*.73,zz+k*.437,.09,d*.35,.068,'h')
    for st in range(storeys):
        top=base+height*(st+1)
        b.box(0,0,top-.196,w+.34,.213,.24,'h')
        b.box(0,d,top-.196,w+.33,.214,.23,'h')
        if st<storeys-1: b.box(0,d/2,top-.025,w+.065,d+.2,.155,'h')
        if st and level:
            for aa,cc in zip(colfaces,colfaces[1:]):
                xm=(aa+cc)*.5; width=cc-aa
                b.box(xm,0,top-height*.5,width-.13,.103,height-.18,lf)
                window(b,xm,-.084,top-height*.486,width*.71,height*.50,R.random()<.6,1)
    if storeys>1:
        # Front gallery, projecting beams and real balusters.
        z=base+height
        b.box(0,-.502,z-.07,w+.48,1.1,.188,'h')
        for j in range(num*4+1):
            xx=-corners+w*j/(num*4)
            b.box(xx,-1.018,z+.418,.079,.068,.826,'w')
            if j%4==0:
                b.box(xx,-.538,z-.204,.137,1.29,.15,'h')
                b.beam((xx,-.08,z-.83),(xx,-.87,z-.23),.113,.097,'w')
                b.box(xx,-.981,z+(height-.18)*.5,sz*.70,sz*.70,height-.16,'r' if inn else 'w')
        for zz in (.20,.84): b.box(0,-1.018,z+zz,w+.17,.088,.092,'h')
        # Offset gallery eave, gently pitched, not a flat slab.
        b.beam((0,.07,z+height-.15),(0,-1.42,z+height-.51),w+.42,.106,'v')
        b.box(0,-1.41,z+height-.55,w+.45,.087,.102,'h')
    if shop:
        # Counter and goods occupy only one bay. Main shop access remains open.
        xx=(colfaces[0]+colfaces[1])*.5; ww=w/num-.29
        table(b,xx,.232,base,ww,.58,.84,level,kind!='wheel')
        shelves=(level>0)
        if shelves:
            dx=-w*.23; yy=d-.44
            for side in (-1,1):
                b.box(dx+side*w*.188,yy,base+1.18,.084,.47,2.34,'d')
            for row in range(3):
                zz=base+.56+row*.66
                b.box(dx,yy,zz,w*.396,.47,.074,'f')
                for j in range(3):
                    bx=dx+w*(j-1)*.105
                    b.pot(bx,yy,zz+.039,.16,R.uniform(.27,.49),R.choice(['y','g','x']),'pot',7)
            bx=w*.218; dy=d*.52
            if kind=='wheel':
                wheel(b,bx,.28,base+.592,.58)
                wheel(b,bx+.8,.363,base+.422,.40)
                for j in range(4): b.box(bx,1.06,base+.10+j*.16,1.61,.21,.15,'f')
            else:
                table(b,bx,dy,base,min(1.47,w*.33),.785,.735,level)
                for k in (-1,1):
                    table(b,bx+R.uniform(-.09,.09),dy+.64*k,base,1.09,.285,.43,0)
            # Partially opened shop shutters, propped just inside the post.
            for j in range(3):
                b.box(w*.5-.22-j*.098,.433,base+1.063,.079,.722,2.08,'f' if j==0 else 'w')
            for zz in (base+.29,base+1.81):
                b.box(w*.5-.32,.435,zz,.36,.056,.097,'d')
        if kind=='wine':
            # A single post-and-banner ceremonial entrance, not a street-wide stone gate.
            h=base+height+.66; wid=w*.47
            for sg in (-1,1):
                sx=sg*wid*.5
                b.box(sx,-.905,h/2,.154,.159,h,'r')
                b.box(sx,-.905,.17,.36,.348,.34,'s')
                b.box(sx,-.905,h+.095,.20,.211,.22,'d')
                lantern(b,sx-sg*.248,-.93,h-.705)
            b.box(0,-.9,h-.18,wid+.619,.216,.196,'r')
            for j in range(5):
                hx=-wid/2+wid*(j+.50)/5
                _cloth(b,hx,-1.019,h-.251,wid/5-.048,.421+.04*sin(j*1.71),['c','j','c','i','c'][j],j*.8,.065)
        elif level and (inn or kind=='food') and height>2.8:
            lantern(b,w*.5-.47,-.23,base+height-.65)
        if canopy:
            width=w*R.uniform(.65,.903)
            shade(b,w*R.uniform(-.042,.042),-.13,base+height-.30,width,R.uniform(1.29,1.70),
                  R.choice(['c','c','i','j','c']),height=min(2.28,base+height-.46))
        if sign:
            sx= -w/2+.26
            hang(b,sign,sx,-.56,base+height-.291,.57 if len(sign)>1 else .75)
    else:
        if warehouse:
            b.box(0,.032,base+height*.46,w-.07,.141,height-.29,'w')
            for xx in (-w*.26,w*.26):
                b.box(xx,-.047,base+height*.37,w*.33,.112,height*.74,'d')
                for i in range(7):
                    b.box(xx+w*(i-3)*.045,-.15,base+height*.36,w*.044,.115,height*.70,'w')
                for jj in (.15,.54):
                    b.box(xx,-.212,base+height*jj,w*.31,.065,.105,'f')
        else:
            b.box(0,.022,base+height*.46,w-.125,.09,height-.24,lf)
            b.box(-w*.196,-.048,base+height*.36,min(w*.26,1.21),.104,height*.72,'w')
            b.box(-w*.196,-.10,base+height*.731,min(w*.3,1.38),.152,.125,'h')
            window(b,w*.228,-.071,base+height*.56,w*.28,height*.32,R.random()<.32,level)
    for j in range(1,num):
        b.box(colfaces[j],d*.5,cap-.145,.184,d+.38,.175,'d')
    _shop_details(b,w,d,base,height)
    over=.72 if shop else .56
    hi=(d*.5+over)*R.uniform(.345,.454) if not village else (d*.5+over)*.56
    roof(b,w,d,cap,hi,roofs,'half' if hip else 'gable',level=level,over=over)
    if chimney:
        xx=w*.264; yy=d*.76; zt=cap+hi+.37
        b.box(xx,yy,zt-.64,.342,.38,1.37,'b')
        b.box(xx,yy,zt+.014,.45,.49,.129,'m')
        b.box(xx,yy,zt+.145,.37,.389,.163,'e')
        b.box(xx,yy,zt+.232,.269,.286,.024,'k')
        b.anchors.append((xx,yy,zt+.281))
    return b.commit()



def gate():
    b=B("City gate • land entrance and timber hall",'gate',54.,-24.,-pi/2)
    # The single passage is a radial brick vault, not a black opening on a wall.
    dep=8.; a=7.57; rise=3.22; rad=3.32; cap=7.73
    for side in (-1,1):
        b.box(side*(a+rad)/2,dep/2,(cap-.32)/2,a-rad,dep,cap+.32,'b')
    n=34
    for i in range(n):
        p=i*pi/n; q=(i+1)*pi/n
        def at(t,y,r=rad): return (r*cos(t),y,rise+r*sin(t))
        p0,p1,p2,p3=at(p,0),at(p,dep),at(q,dep),at(q,0)
        b.poly([p0,p3,p2,p1],'m')
        for yy in (0,dep):
            pp,qq=at(p,yy),at(q,yy)
            pts=[qq,pp,(pp[0],yy,cap),(qq[0],yy,cap)]
            b.poly(pts if yy==0 else list(reversed(pts)),'b')
            j=.006
            yy1=yy+(.125 if yy else -.125)
            b.block([at(t,y,r) for r in (rad-.014,rad+.40)
                     for t,y in ((p+j,yy),(q-j,yy),(q-j,yy1),(p+j,yy1))],
                    R.choice(['s','s','b']))
    b.box(0,dep/2,cap+.011,2*a+.265,dep+.245,.183,'s')
    # Brick courses and voussoirs are modelled around both entrances.
    for yy,side in ((-.026,-1),(dep+.026,1)):
        for j in range(34):
            zz=(j+.5)*cap/34
            for sg in (-1,1):
                inner=rad+.40 if zz<=rise else sqrt(max(0,(rad+.41)**2-max(0,zz-rise-.115)**2))
                xx=inner
                while xx<a-.10:
                    wi=min(a-xx,R.uniform(.48,.72))
                    if wi>.105:
                        b.box(sg*(xx+wi/2),yy+side*R.uniform(.008,.018),zz,wi-.012,.057,cap/34-.012,R.choice(['b','b','b','b','b','s']))
                    xx+=wi
        for sg in (-1,1):
            for row in range(10):
                b.box(sg*(rad+.18),yy+side*.025,(row+.5)*rise/10,.42,.20,rise/10-.018,'s')
            b.box(sg*(a+rad)/2,yy+side*.095,.188,a-rad+.14,.34,.38,'s')
        b.box(0,yy+side*.088,cap-.250,2*a+.16,.26,.222,'s')
    # A pair of doors folded against the jambs; metal studs remain clear of travel.
    for sg in (-1,1):
        for k in range(9):
            y=.56+(k+.5)*.339
            b.box(sg*(rad-.074),y,2.43,.175,.330,4.80,'w')
        for ht in (.65,2.13,3.74):
            b.box(sg*(rad-.20),2.085,ht,.123,3.115,.166,'d')
            for k in range(5):
                b.box(sg*(rad-.28),.92+k*.58,ht,.07,.077,.077,'k')
    # Fortified platform, restrained timber pavilion and exposed corbels.
    z=cap+.138; ww=12.16; dd=5.68; y0=(dep-dd)*.5; h=3.26
    for sg in (-1,1):
        b.box(sg*(a-.16),dep*.5,z+.31,.34,dep,.68,'s')
        b.box(sg*(a-.16),dep*.5,z+.708,.405,dep+.1,.095,'b')
        b.box(sg*ww*.5,dep*.5,z+h*.45,.195,dd,h*.93,'o')
        for y in (y0,dep*.5,y0+dd):
            b.pot(sg*ww*.5,y,z,.173,h-.334,'r','post',12)
        for i in range(6):
            xp=-ww*.5+ww*i/5
            yy=dep*.5+sg*dd*.5
            b.pot(xp,yy,z,.185,h-.30,'r','post',12)
            b.box(xp,yy,z+.112,.429,.429,.225,'s')
            bracket(b,xp,yy,z+h-.65,sign=-sg,scale=1.02)
            if i<5:
                cx=xp+ww*.1
                b.box(cx,yy,z+.46,ww/5-.18,.161,.91,'r')
                if i!=2:
                    window(b,cx,yy,z+1.674,ww/5-.315,1.43,False,1)
                    if sg>0:
                        for k in range(1,12): b.box(xp+ww/5*k/12,yy+.082,z+1.655,.051,.069,1.504,'w')
        by=dep*.5+sg*dd*.5
        b.box(0,by,z+h-.675,ww+.43,.345,.217,'r')
        b.box(0,by+sg*.41,z+h-.135,ww+1.105,.303,.207,'h')
        b.box(0,by+sg*.74,z+.735,ww+.715,.129,.126,'r')
        b.box(0,by+sg*.74,z+.196,ww+.715,.135,.137,'h')
        for j in range(25):
            b.box((j/24-.5)*(ww+.56),by+sg*.74,z+.444,.069,.07,.823,'r')
    # Drum on a timber trestle visible through the central bay.
    for sign in (-1,1):
        b.box(.72*sign,4.,z+1.24,.147,.157,2.47,'h')
        b.beam((.72*sign,3.5,z),(.72*sign,4.,z+.91),.102,.122,'w')
    b.box(0,4.,z+2.4,1.72,.19,.187,'w')
    for i in range(16):
        p,q=2*pi*i/16,2*pi*(i+1)/16
        def ring(t,yy,r):return (cos(t)*r,yy,z+1.61+sin(t)*r)
        for y1,y2,r1,r2 in ((3.535,4.,.544,.637),(4.,4.465,.637,.544)):
            b.poly([ring(p,y1,r1),ring(q,y1,r1),ring(q,y2,r2),ring(p,y2,r2)],'r')
    for yy in (3.535,4.465):
        b.poly([ring(pi*j/8,yy,.544) for j in range(16)],'c')
    roof(b,ww,dd,z+h,2.31,'t','hip',2,mid=4.,over=1.37)
    b.commit()
    # Low, slightly battered earthen curtains; earth is not a grey masonry wall.
    for name,front,back in [('north',-12.,-16.58),('south',-31.42,-95.5)]:
        mid=(front+back)*.5; length=front-back
        w=B("City wall • "+name+" curtain",'gate',58.,mid,0)
        ht=6.36
        for j in range(6):
            u=j/6;v=(j+1)/6
            zs=-.39+u*(ht+.39);zt=-.39+v*(ht+.39)
            w.block([(i*(3.40-f*.86),k*length/2,zz) for f,zz in ((u,zs),(v,zt))
                     for i,k in ((-1,-1),(1,-1),(1,1),(-1,1))],'e')
        w.box(0,0,ht+.03,5.258,length,.17,'s')
        w.box(-2.32,0,ht+.446,.425,length,.761,'e')
        w.box(-2.32,0,ht+.85,.484,length,.105,'s')
        w.box(2.36,0,ht+.315,.31,length,.54,'e')
        w.box(2.36,0,ht+.613,.358,length,.087,'s')
        w.commit()


def _yard(x,y,w,d,theta,layer,seed):
    b=B("Courtyard • "+str(seed),layer,x,y,theta)
    hh=R.uniform(1.735,2.21)
    for k in (-1,1):
        b.box(k*w/2,d/2,hh*.5-.08,.19,d,hh+.16,'o')
        b.box(k*w/2,d/2,.181,.26,d,.363,'m')
        b.box(k*w/2,d/2,hh+.035,.301,d+.22,.137,'v')
    b.box(0,d,hh*.5-.08,w,.19,hh+.16,'o')
    b.box(0,d,hh+.035,w+.28,.31,.14,'v')
    for i in range(3):
        b.pot(-w*.34+i*.68,d*.57,0,R.uniform(.21,.33),R.uniform(.41,.69),R.choice(['y','g']),'pot',8)
    return b.commit()


def _layout():
    # South-bank market. Each tuple is a plot, not a random tower scatter.
    groups=[
      # x, frontage y, width, depth, eave per floor, type, floors, sign, shade, smoke, roof, yaw offset
      (-54.8,-29.1,7.15,5.51,3.14,'warehouse',1,'',0,0,0,-.08),
      (-44.5,-30.2,8.81,6.72,3.68,'warehouse',1,'',0,0,0,.044),
      (-34.2,-29.85,7.48,5.3,3.23,'food',1,'茶',1,1,0,.008),
      (-23.55,-30.51,8.58,5.95,3.06,'market',1,'',1,0,0,-.025),
      (-13.85,-29.2,7.18,6.87,2.97,'food',1,'',1,0,0,.081),
      (-4.65,-30.1,7.11,6.04,3.12,'market',1,'香',0,0,0,.046),
      (5.0,-29.62,8.59,7.01,3.22,'wine',2,'正店',0,0,1,.001),
      (14.88,-29.39,7.15,5.51,2.96,'market',1,'',1,0,0,-.037),
      (24.14,-29.93,7.49,6.23,3.22,'market',1,'',1,0,0,.003),
      (33.67,-29.77,7.48,5.68,3.17,'wheel',1,'',1,0,0,-.055),
      (43.4,-29.42,8.75,6.14,3.09,'food',1,'茶',1,1,0,.016),
      (69.7,-30.6,9.22,6.53,3.10,'market',1,'解',1,0,0,.029),
      (79.52,-29.56,6.3,5.43,3.18,'food',1,'',1,0,0,-.058),
      (91.66,-29.8,7.27,6.53,3.06,'wine',2,'腳店',0,0,1,.032),
      (101.62,-29.91,8.53,6.42,3.17,'market',1,'',1,0,0,-.038),
      (111.94,-30.6,7.85,6.39,3.26,'market',1,'',0,0,0,-.062)]
    for i,(x,y,w,d,h,k,st,sign,can,smk,hip,dev) in enumerate(groups):
        house("S%02d • %s"%(i+1,k),'market' if x<57 else 'town',x,y,pi+dev,w,d,h,k,st,
              2 if 26<x<56 else 1,sign,can,smk,hip)
    for i,v in enumerate([
       (13.77,-19.33,7.12,4.45,2.89,'market',1,'',1,0,0,-.022),
       (23.31,-19.50,7.41,4.74,3.12,'food',1,'茶',1,0,0,.03),
       (35.99,-18.76,7.33,5.16,2.96,'market',1,'',1,0,0,-.013),
       (45.42,-18.80,8.23,6.17,3.12,'wine',2,'腳店',0,0,1,.025),
       (69.66,-18.3,9.78,6.12,3.22,'wine',2,'正店',0,0,1,.018),
       (79.32,-18.35,6.2,6.02,3.17,'herb',1,'趙太丞家',0,0,0,-.019),
       (92.75,-18.7,9.21,6.76,3.34,'food',1,'香湯',1,1,0,-.055),
       (103.0,-18.46,7.49,5.7,2.97,'market',1,'',0,0,0,.058),
       (112.15,-18.61,6.7,5.95,3.15,'market',1,'',1,0,0,-.02)]):
        x,y,w,d,h,k,st,sg,ca,sm,hip,de=v
        house("N%02d • %s"%(i+1,k),'town' if x>58 else 'market',x,y,de,w,d,h,k,st,
              2 if x<82 else 1,sg,ca,sm,hip)
    # Riverside depots and sales bays follow the changing bank tangent.
    for i,(x,offset,w,d,kind,st,can,sm) in enumerate([
        (-62.,7.2,8.33,6.1,'warehouse',1,False,False),(-50.7,6.7,9.72,7.9,'warehouse',1,False,False),
        (-39.2,6.15,9.63,7.05,'warehouse',1,False,False),(-26.1,7.11,7.75,5.40,'food',1,True,True),
        (-15.1,6.32,8.6,6.01,'market',1,True,False),
        (13.88,6.64,7.96,5.83,'food',1,True,False),(23.33,6.31,6.92,5.43,'market',1,True,False),
        (34.36,7.73,8.90,6.04,'market',1,True,False),(46.36,8.14,8.42,6.42,'market',1,False,False),
        (57.66,9.25,9.83,6.02,'warehouse',1,False,False),(71.,10.11,9.03,6.30,'warehouse',1,False,False)]):
        ya=3.1*sin(x/37)+max(0,x-26)**2*.009+10.2+1.2*sin(x/26)**2
        dy=3.1/37*cos(x/37)+.018*max(0,x-26)+1.2/26*sin(2*x/26)
        theta=atan2(dy,1)+R.uniform(-.054,.054)
        house("Quay %02d • %s"%(i+1,kind),'dock',x,ya+offset,theta,w,d,
              R.uniform(2.92,3.58),kind,st,1,'茶' if i==3 else '',can,sm)
    for i,(x,y,theta,w,d) in enumerate([
        (-126.,-24.,-.15,7.1,5.28),(-116.,-19.55,3.274,6.91,4.96),(-106.,-28.18,.19,5.58,4.5),
        (-98.,-23.3,.22,6.91,5.2),(-87.4,-30.2,3.34,5.6,4.6),(-76.,-25.05,3.10,6.41,5.06),
        (-66.5,-33.,3.23,8.2,5.74),(-100.,13.7,-.28,6.4,4.85),(-88.,13.8,-.22,6.83,5.19),
        (-77.,18.1,.409,5.68,4.89),(-66.,25.4,.21,6.77,5.9),(-57.,28.6,.10,5.81,4.42)]):
        house("Cottage %02d"%(i+1),'rural',x,y,theta,w,d,R.uniform(2.49,2.86),'rural',1,1,'',False,i in (4,8))
    # Irregular rear lanes and one-to-two court cells complete the set in reverse.
    for k in range(3):
        for i,x in enumerate(( -49,-36,-22,-10,3,17,31,44,69,79,94,107,119)):
            if k==1 and x<66:continue
            if k==2 and x>41:continue
            x+=R.uniform(-1.01,1.01)
            yo=R.uniform(-1.5,1.5)
            y=(-43.31+yo if k==0 else -4.3+yo if k==1 else 29.+yo+max(0,x-15)**2*.011)
            theta=R.uniform(-.157,.157)+(pi if k==0 else 0.)
            ww=R.uniform(6.3,8.2);dd=R.uniform(4.9,6.38)
            house("Lane %d.%02d • dwelling"%(k+1,i+1),'yard',x,y,theta,ww,dd,
                  R.uniform(2.83,3.47),'house',1+(1 if R.random()<.12 else 0),1 if x>50 else 0)
            if k<2 and i%2==0: _yard(x,y,ww-.3,4.1,theta+pi,'yard',str(k)+'.'+str(i))



def build():
    global FONT
    R.seed(1103)
    M.clear(); LAYERS.clear()
    parent = bpy.data.collections.new("04 | Song architecture • buildings and streets")
    bpy.context.scene.collection.children.link(parent)
    for key,label in [('gate','Land gate and earthen curtain walls'),('market','Riverside street'),
                      ('dock','North bank and granaries'),('town','Within the gate'),
                      ('rural','Cottages'),('yard','Courts and rear lanes')]:
        c = bpy.data.collections.new('ARC | '+label)
        parent.children.link(c); LAYERS[key]=c
    FONT = None
    for path in [os.environ.get('BIAN_CJK_FONT',''),os.path.join(os.environ.get('WINDIR',''),'Fonts','simkai.ttf'),
                 os.path.join(os.environ.get('WINDIR',''),'Fonts','simfang.ttf'),'/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc']:
        if path and os.path.isfile(path):
            try: FONT = bpy.data.fonts.load(path,check_existing=True);break
            except RuntimeError: pass
    _materials()
    gate(); _layout(); _bend()
    # Freeze the lettering as geometry. The final file does not need a Windows font.
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    text_objects=[o for o in parent.all_objects if o.type=='FONT']
    for old in text_objects:
        evaluated=old.evaluated_get(deps)
        me=bpy.data.meshes.new_from_object(evaluated, depsgraph=deps)
        glyph=bpy.data.objects.new(old.name+' (ink mesh)',me)
        old.users_collection[0].objects.link(glyph)
        glyph.parent=old.parent
        glyph.matrix_basis=old.matrix_basis.copy()
        if not me.materials: me.materials.append(M['k'])
        cu=old.data
        bpy.data.objects.remove(old,do_unlink=True)
        if not cu.users: bpy.data.curves.remove(cu)
    if FONT and not bpy.data.user_map(subset=[FONT]).get(FONT):
        bpy.data.fonts.remove(FONT,do_unlink=True)
    FONT=None
    print('Architecture: %s objects, %s faces'%(len(parent.all_objects),sum(len(o.data.polygons) for o in parent.all_objects if o.type=='MESH')), flush=True)
    return parent
