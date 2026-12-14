"""Pier-free woven Hongqiao and the Bian freight fleet.
Designed for a z=0 waterline and 24fps, in real metres, Blender 4.5.
The diagrammatic reconstruction and art-direction choices are documented
in docs/river_sources.md. This is a visual reconstruction, not engineering CAD.
"""
from math import sin, cos, tau, pi, sqrt, radians, exp, hypot, atan2
from random import Random
from array import array
import bpy
from mathutils import Vector

V=Vector
R=Random(14329)
Z=V((0,0,1))
X=V((1,0,0))
Y=V((0,1,0))
P={}
M={}
WOOD='Timber'
DECK='Bridge boards'
WET='Pitch'
MAT='Reed'
HEMP='Cordage'
STONE='Stone'
METAL='Iron'
POT='Ceramic'
OAK='8c6747'; FIR='ab8660'; DARK='654734'; OLD='775338'; RED='803c2e'
PITCH='48372e'; CANE='ad8a50'; ROPE='a58155'; CHAR='3f3731'; RICE='baa37a'
COL=None

def cy(x):return 3.1*sin(x/37)+max(0,x-26)**2*.009
def hw(x):return 10.2+1.2*sin(x/26)**2
def tint(h,mult=1):
    if h not in P:
        P[h]=tuple(((int(h[k:k+2],16)/255+.055)/1.055)**2.4 for k in (0,2,4))
    return (*[v*mult for v in P[h]],1.0)

def material(k):
    if k in M:return M[k]
    mat=bpy.data.materials.new('Bian / '+k)
    M[k]=mat;mat.use_nodes=True
    nodes=mat.node_tree.nodes;con=mat.node_tree.links.new
    bs=nodes.get('Principled BSDF');bs.location=(470,10)
    nd=nodes.new
    def node(kind,x,y,label=''):
        s=nd('ShaderNode'+kind);s.location=(x,y);s.label=label;return s
    colour=node('VertexColor',-390,440,'Hand-selected base tones');colour.layer_name='BianTint'
    uv=node('Attribute',-1150,40,'Longitudinal member grain, metres');uv.attribute_name='BianGrain'
    scale=node('VectorMath',-895,40);scale.operation='MULTIPLY'
    rough,grain,strength,distance={
        WOOD:(.72,(1.45,27.,29.),.32,.018),
        DECK:(.77,(1.93,32.,29.),.37,.021),
        WET:(.36,(1.05,20.,26.),.24,.020),
        STONE:(.85,(4.,4.,5.),.39,.045),
        MAT:(.89,(27.,38.,20.),.26,.008),
        HEMP:(.85,(28.,44.,44.),.32,.006),
        METAL:(.49,(7.,9.,10.),.14,.011),
        POT:(.27,(4.,4.,8.),.11,.012),
    }[k]
    scale.inputs[1].default_value=grain;con(uv.outputs['Vector'],scale.inputs[0])
    tex=node('TexNoise',-665,15,'Fibres / worn surface')
    for slot,val in [('Scale',1.),('Detail',3.),('Roughness',.62),('Distortion',.38)]:
        tex.inputs[slot].default_value=val
    con(scale.outputs[0],tex.inputs['Vector'])
    ramp=node('ValToRGB',-410,65,'Irregular patina')
    ramp.color_ramp.elements[0].position=.205
    ramp.color_ramp.elements[0].color=(.42,.39,.34,1)
    ramp.color_ramp.elements[1].position=.78
    ramp.color_ramp.elements[1].color=(1.19,1.17,1.12,1)
    con(tex.outputs['Fac'],ramp.inputs[0])
    mix=node('MixRGB',-58,265);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.
    con(colour.outputs['Color'],mix.inputs[1]);con(ramp.outputs[0],mix.inputs[2])
    # Local coordinates: larger stains stay on the wood even as the boats rock.
    finish=mix.outputs[0]
    if k in (WOOD,WET,DECK):
        tc=node('TexCoord',-1100,-420)
        rain=node('TexNoise',-836,-376,'Old rain and damp')
        rain.inputs['Scale'].default_value=2.25 if k!=DECK else 1.52
        rain.inputs['Detail'].default_value=4.0; rain.inputs['Roughness'].default_value=.73
        rain.inputs['Distortion'].default_value=.56
        con(tc.outputs['Object'],rain.inputs['Vector'])
        wash=node('ValToRGB',-579,-346,'Weathered patches')
        a,c=wash.color_ramp.elements
        a.position=.29; a.color=(.41,.45,.47,1) if k!=DECK else (.21,.18,.16,1)
        c.position=.594; c.color=(1.,1.,1.,1)
        con(rain.outputs['Fac'],wash.inputs['Fac'])
        pat=node('MixRGB',-261,-380);pat.blend_type='MULTIPLY'
        pat.inputs[0].default_value=.82
        con(finish,pat.inputs[1]);con(wash.outputs[0],pat.inputs[2]);finish=pat.outputs[0]
        if k==DECK:
            axis=node('SeparateXYZ',-832,-789);con(tc.outputs['Object'],axis.inputs[0])
            dist=node('Math',-578,-733);dist.operation='ABSOLUTE';con(axis.outputs[0],dist.inputs[0])
            fall=node('MapRange',-355,-730,'Dirt gathers at the foot of the rails')
            for name,val in [('From Min',2.24),('From Max',4.07),('To Min',0.),('To Max',.81)]:
                fall.inputs[name].default_value=val
            con(dist.outputs[0],fall.inputs[0])
            edge=node('MixRGB',34,-479);edge.blend_type='MULTIPLY'
            con(fall.outputs[0],edge.inputs[0]);con(finish,edge.inputs[1])
            edge.inputs[2].default_value=(.43,.43,.42,1);finish=edge.outputs[0]
    con(finish,bs.inputs['Base Color'])
    bump=node('Bump',50,-100);bump.inputs['Strength'].default_value=strength;bump.inputs['Distance'].default_value=distance
    con(tex.outputs['Fac'],bump.inputs['Height']);con(bump.outputs[0],bs.inputs['Normal'])
    bs.inputs['Roughness'].default_value=rough
    if k==METAL:bs.inputs['Metallic'].default_value=.56
    if k==POT and 'Coat Weight' in bs.inputs:bs.inputs['Coat Weight'].default_value=.35
    return mat

class Batch:
    def __init__(self):
        self.v=[];self.f=[];self.c=array('f');self.g=array('f')
        self.mat=[];self.s=[];self.slots={}
    def add(self,verts,faces,h=OAK,kind=WOOD,grain=None,smooth=False,variation=.13):
        if not verts or not faces:return
        n=len(self.v)
        self.v.extend(verts)
        self.f.extend(tuple(n+j for j in f) for f in faces)
        self.mat.extend([self.slots.setdefault(kind,len(self.slots))]*len(faces))
        self.s.extend([smooth]*len(faces))
        self.c.extend(tint(h,R.uniform(1-variation,1+variation))*len(verts))
        off=R.uniform(0,46)
        for x,y,z in (verts if grain is None else grain):self.g.extend((x+off,y,z))
    def finish(self,name):
        if not self.v:return None
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f);me.update()
        for kind in self.slots:me.materials.append(material(kind))
        me.polygons.foreach_set('material_index',self.mat)
        me.polygons.foreach_set('use_smooth',self.s)
        me.color_attributes.new(name='BianTint',type='FLOAT_COLOR',domain='POINT')
        me.color_attributes['BianTint'].data.foreach_set('color',self.c)
        me.attributes.new('BianGrain','FLOAT_VECTOR','POINT')
        me.attributes['BianGrain'].data.foreach_set('vector',self.g)
        ob=bpy.data.objects.new(name,me);COL.objects.link(ob)
        return ob
    def span(self,a,b,section,h=OAK,kind=WOOD,smooth=False,up=Z):
        a=V(a);b=V(b);d=b-a
        if d.length<.00001:return
        length=d.length;d.normalize();u=up.cross(d)
        if u.length<.01:u=X.cross(d)
        if u.length<.01:u=Y.cross(d)
        u.normalize();v=d.cross(u)
        points=[cen+u*p+v*q for cen in (a,b) for p,q in section]
        coords=[(s,p,q) for s in (0,length) for p,q in section]
        n=len(section)
        faces=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        faces.extend((tuple(reversed(range(n))),tuple(range(n,2*n))))
        self.add(points,faces,h,kind,coords,smooth)
        if smooth:self.s[-1:]=[False];self.s[-2]=False
    def bar(self,a,b,w,d,h=OAK,kind=WOOD,bevel=.008,up=Z):
        x=w/2;y=d/2;r=min(bevel,x*.39,y*.39)
        sec=[(-x,-y),(x,-y),(x,y),(-x,y)] if r<=0 else [
          (-x+r,-y),(x-r,-y),(x,-y+r),(x,y-r),(x-r,y),(-x+r,y),(-x,y-r),(-x,-y+r)]
        self.span(a,b,sec,h,kind,up=up)
    def box(self,p,dims,h=OAK,kind=WOOD,bevel=.008):
        x,y,z=p;a,b,c=dims
        self.bar((x-a/2,y,z),(x+a/2,y,z),b,c,h,kind,bevel)
    def pole(self,a,b,r,h=OAK,kind=WOOD,n=10):
        self.span(a,b,[(r*cos(i*tau/n),r*sin(i*tau/n)) for i in range(n)],h,kind,True)
    def cord(self,points,r=.018,h=ROPE,kind=HEMP,n=6):
        pts=[V(p) for p in points];v=[];g=[];f=[];last=None;length=0
        for i,c in enumerate(pts):
            t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            if i:length+=(c-pts[i-1]).length
            if last is None:
                u=t.cross(Z if abs(t.z)<.95 else X).normalized()
            else:u=(last-t*t.dot(last)).normalized()
            if u.length<.5:u=t.cross(Y if abs(t.y)<.95 else X).normalized()
            w=t.cross(u);last=u
            for j in range(n):
                a=tau*j/n;v.append(c+r*(cos(a)*u+sin(a)*w));g.append((length,r*cos(a),r*sin(a)))
                if i:
                    b=(i-1)*n;k=(j+1)%n;f.append((b+j,b+k,b+k+n,b+j+n))
        self.add(v,f,h,kind,g,True)
    def line(self,a,b,sag=.16,r=.018,h=ROPE,kind=HEMP,n=12):
        a=V(a);b=V(b)
        self.cord([a.lerp(b,i/n)-Z*(4*sag*(i/n)*(1-i/n)) for i in range(n+1)],r,h,kind)
    def coil(self,p,r=.23,h=ROPE,turns=4):
        x,y,z=p
        pts=[]
        for i in range(turns*16+1):
            a=tau*i/16;rad=r-.031*i/16
            pts.append((x+rad*cos(a),y+rad*.84*sin(a),z+.008*sin(a*3)+.004*i/16))
        self.cord(pts,.016,h)
    def revolve(self,p,profile,h,kind,n=14,aspect=1.,crimp=0.):
        x,y,z=p
        v=[];f=[]
        for i,(w,t) in enumerate(profile):
            for j in range(n):
                a=tau*j/n;q=w*(1+crimp*(cos(a*3.0+t*3.2)+.48*sin(a*5.)))
                v.append((x+q*cos(a),y+q*aspect*sin(a),z+t))
                if i:
                    k=(j+1)%n;b=(i-1)*n;f.append((b+j,b+k,b+k+n,b+j+n))
        f.append(tuple(reversed(range(n))));f.append(tuple(range(len(v)-n,len(v))))
        self.add(v,f,h,kind,smooth=True)
    def sack(self,p,r=.22,h=RICE):
        x,y,z=p
        self.revolve(p,[(r*.81,0),(r,.065),(r*.98,r*1.46),(r*.82,r*1.77),
            (r*.20,r*2.18),(r*.31,r*2.39)],h,MAT,12,.81,.08)
        self.pole((x,y,z+r*2.13),(x,y,z+r*2.23),r*.29,DARK,HEMP)
    def jar(self,p,r=.15,h='73604b'):
        self.revolve(p,[(r*.56,0),(r*.58,r*.11),(r,r*1.15),(r*.92,r*1.53),
            (r*.55,r*1.76),(r*.52,r*1.9),(r*.63,r*1.93),(r*.62,r*2.03),
            (r*.48,r*2.03),(r*.43,r*1.78)],h,POT,16)
    def crate(self,p,dims,h=FIR):
        x,y,z=p;l,w,d=dims
        self.box((x,y,z+d*.5),(l,w,d),h)
        for off in (-.33,.33):
            xx=x+off*l
            self.box((xx,y,z+d+.012),(.037,w+.015,.02),ROPE,HEMP,.003)
            for s in (-1,1):self.box((xx,y+s*w*.5,z+d*.5),(.036,.024,d),ROPE,HEMP,.003)
        for j in (-1,1):
            self.box((x,y+j*w*.18,z+d+.002),(l,.006,.004),DARK,WOOD,0)


def _lerp_profile(knots,y):
    y=abs(y)
    for (a,b),(c,d) in zip(knots,knots[1:]):
        if y<c:return b+(y-a)/(c-a)*(d-b)
    return knots[-1][1]

def deck(y):
    # Hermite easements from a steep working span into the approach roads.
    y=abs(y)
    knots=((0,5.61,0),(3.65,5.14,-.265),(7.05,3.64,-.586),(10.6,1.33,-.39),(12.8,.96,0))
    for (x0,z0,m0),(x1,z1,m1) in zip(knots,knots[1:]):
        if y<=x1:
            d=x1-x0;t=(y-x0)/d
            return z0+(3*t*t-2*t**3)*(z1-z0)+d*(t*(1-t)**2*m0+(t-1)*t*t*m1)
    return .96

def _bridge_marker(b,x,y):
    z=deck(y)
    b.box((x,y,z+.21),(.42,.43,.43),'827463',STONE,.025)
    b.pole((x,y,z+.3),(x,y,z+6.18),.102,RED,WOOD,14)
    for level in (.55,1.,4.57,5.06,5.91,6.10):
        b.pole((x,y,z+level),(x,y,z+level+.052),.123,CHAR,METAL,12)
    for d in (X,Y):
        p=V((x,y,z+5.21))
        b.bar(p-.79*d,p+.79*d,.07,.109,'ad6e46')
        for s in (-1,1):
            off=.71*s*d
            b.bar(p+off-.1*Z,p+off+.15*Z,.072,.07,'a95e39')
            b.line(p+off-.1*Z,p+off-.53*Z+V((.052,-.043,0)),.018,.015,'92553e',MAT)
    # Small carved crane-shaped finial. Its precise function is debated.
    p=V((x,y,z+6.18))
    for a in (-.074,.074):b.pole(p+X*a,p+X*a+.27*Z,.013,CHAR,METAL,7)
    b.revolve(p+Z*.209,[(.052,0),(.127,.062),(.119,.137),(.059,.19)],'b4aa92',WOOD,12,.7)
    b.cord([p+V((.07,0,.34)),p+V((.18,0,.40)),p+V((.136,0,.53)),p+V((.214,0,.58))],.031,'baad94',WOOD,7)
    b.pole(p+V((.207,0,.58)),p+V((.355,0,.54)),.019,DARK,WOOD,7)
    b.bar(p+V((-.04,0,.329)),p+V((-.30,0,.36)),.112,.037,CHAR,WOOD,.005)

def _bridge_stall(b,x,y,umbrella,h):
    z=deck(y);side=1 if x>0 else -1
    for sx in (-.38,.38):
        for sy in (-.58,.58):
            b.bar((x+sx,y+sy,deck(y+sy)-.055),(x+sx,y+sy,z+.74),.066,.073,DARK)
    for board in (-.32,0,.32):
        b.bar((x+board,y-.72,z+.745),(x+board,y+.72,z+.745),.315,.07,h)
    if umbrella:
        ux=x+.32*side;uy=y+.035;peak=z+2.86
        b.pole((ux,uy,deck(uy)),(ux,uy,peak+.092),.035,CANE)
        n=18
        for j in range(n):
            a=tau*j/n;a1=tau*(j+1)/n
            def p(t,r):
                return (ux+r*cos(t),uy+r*sin(t),peak-.295*r-.09*r*r)
            b.add([p(a,.013),p(a,.61),p(a,1.14),p(a1,1.14),p(a1,.61),p(a1,.013)],
                [(0,1,4,5),(1,2,3,4)],'b09b6c' if j%3 else 'bba47d',MAT)
            b.cord([p(a,.035),p(a,.61),p(a,1.155)],.012,FIR,WOOD,5)
            b.line(p(a,1.14),p(a1,1.14),.022,.013,DARK,HEMP,4)
            if j%3==0:b.pole((ux,uy,peak-.79),p(a,.66),.013,FIR,WOOD,6)
    b.jar((x-.21,y+.39,z+.785),.133,'7e8b6c')
    for j in range(3):
        for k in range(2):
            b.revolve((x-.2+k*.36,y-.47+j*.2,z+.785),[(.067,0),(.085,.015),(.072,.04),(.029,.055)],
                'b88044' if k else 'b99b65',MAT,10)
    b.box((x+.22,y+.25,z+.826),(.25,.34,.08),OLD)
    b.jar((x+.22,y+.35,z+.866),.082,'544e3a')

def _workstall(b,x,y,h,cover=True):
    """A bench of dyed bolts or a potter's table, with asymmetric tied awning."""
    s=1 if x>0 else -1;z=deck(y)
    def p(a,t,k):return V((x+s*a,y+t,z+k))
    for u in (-.48,.48):
        for v in (-.75,.75):
            b.bar((x+s*u,y+v,deck(y+v)-.042),p(u,v,.72),.075,.076,OLD)
        b.bar(p(u,-.86,.65),p(u,.86,.65),.086,.103,DARK)
    for i in range(5):
        t=(i-2)*.248
        b.bar(p(t,-.90,.739),p(t,.90,.739),.244,.071,OLD)
    if cover:
        # Uneven old cloth. Real, sagging surface and raised hems.
        def roof(u,v):
            return p(-.982+1.753*u,2.58*(v-.5),2.03+.42*u-.079*sin(pi*v)
                     -.087*sin(pi*u)+.021*sin(19*v+u*.97)+.028*v)
        def sheet(fn,m,n,h):
            v=[fn(i/m,j/n) for i in range(m+1) for j in range(n+1)]
            faces=[]
            for i in range(m):
                for j in range(n):
                    a=i*(n+1)+j;faces.append((a,a+n+1,a+n+2,a+1))
            b.add(v,faces,h,MAT,smooth=True,variation=.04)
        sheet(roof,10,28,h)
        for u in (0,1):
            b.cord([roof(u,j/28) for j in range(29)],.014,'c2b594',MAT)
            for v in (.089,.91):
                q=roof(.09+.84*u,v)
                b.pole((q.x,q.y,deck(q.y)-.07),q,.042,'806245')
                for h0 in (.039,.072,.098):
                    b.pole(q-Z*h0,q-Z*(h0+.024),.055,'534432',HEMP,8)
                b.pole(q-.47*Z,q-X*s*(u-.5)*.78-.04*Z,.027,OLD)
        for v in (.089,.91):
            b.cord([roof(i/10,v)-Z*.028 for i in range(11)],.032,'826049',WOOD)
        for v in (0.,.333,.666,1.):
            b.cord([roof(i/10,v)+Z*.004 for i in range(11)],.010,'ab9677',HEMP)
        for i in range(3):
            def hem(u,v):
                t=(i+.018+.966*v)/3
                return roof(0,t)+V((-.048*s*u+.019*sin(11*v)*u,.024*u,-u*(.118+.11*sin(pi*v)+.028*i)))
            sheet(hem,3,10,h);b.cord([hem(1,j/10) for j in range(11)],.011,'ad9770',HEMP)
        p0=p(.32,-.71,1.53)
        b.pole(p0,p(.32,.71,1.53),.028,CANE)
        for v in (-.71,.71):b.pole(p(.32,v,.75),p(.32,v,1.56),.029,OLD)
        for i,fabric in enumerate(('9e5e49','a49873','435e5f')):
            def cloth(u,v):
                return p(.32-u*.09+.026*sin(11*v),-.648+.432*i+.361*v,1.53-(.32+.082*i)*u-.032*u*sin(pi*v))
            sheet(cloth,4,10,fabric)
        for i,fabric in enumerate(('7a4334','b89865','657777','b4997b','9d6853')):
            a=p(-.51,-.634+i*.306,.872)
            b.pole(a,a+X*s*.60,.097,fabric,MAT,13)
            b.pole(a+X*s*.29,a+X*s*.316,.099,'4d4436',HEMP)
    else:
        for i in range(6):
            for j in range(2):
                b.jar(p(-.31+.53*j,-.68+.271*i,.774),R.uniform(.083,.13),
                    R.choice(('7b7058','5b6451','405657','95735a','b2a17a')))
    # Direct evidence of temporary storage: spare basket, two sealed crocks.
    for i in range(2):
        q=p(-.29+.53*i,.36,.0);q.z=deck(q.y)-.015
        b.jar(q,.187,'665642' if i else '775236')

def _baskets(b,x,y):
    for i in range(4):
        a=x+.545*(i%2);t=y+.60*(i//2)
        z=deck(t)-.024
        b.revolve((a,t,z),[(.163,0),(.22,.20),(.238,.28),(.213,.30),(.192,.16)],'aa8857',MAT,15,.94)
        for level,r in ((.045,.181),(.165,.212),(.28,.24)):
            b.cord([(a+r*cos(j*tau/16),t+r*.94*sin(j*tau/16),z+level) for j in range(17)],.014,'6c5034',HEMP)
        for k in range(12):
            angle=k*2.4;rad=(k/12)**.5*.166
            fruit=R.choice(('9e8045','b89448','948147')) if i%2 else R.choice(('695f37','7a7d43','52613c'))
            b.revolve((a+rad*cos(angle),t+rad*sin(angle),z+.281-rad*.44),
               [(.034,0),(.053,.041),(.037,.083),(.012,.091)],fruit,MAT,8)

def build_bridge():
    ab=Batch();frame=Batch();road=Batch();rail=Batch();street=Batch()
    for sign in (-1,1):
        # Stepped buttresses. Only bank-side piers; the navigation opening is free.
        for course in range(6):
            z=-.72+course*.293
            for j in range(10):
                x=-4.68+(j+.5)*.936+(.228 if course%2 else -.228)
                depth=1.35+R.uniform(-.04,.04)
                y=sign*(10.815+.025*course)
                ab.box((x,y,z),(.93,depth,.286),R.choice(('756e61','938677','817a6d','716d62','938779')),STONE,.028)
        for side in (-1,1):
            x=side*4.40
            for j in range(5):
                y=sign*(10.18+j*.6)
                ab.box((x,y,.34),(.43,.59,1.07),R.choice(('7c7664','8c816f')),STONE,.032)
            for j in range(6):
                x0=side*(4.46+.32*j)
                y0=sign*(10.05+.085*j)
                ab.pole((x0,y0,-.67),(x0+.037,y0,.88+R.uniform(-.1,.1)),.121,DARK,WET,11)
        for i in range(11):
            x=-4.25+i*.85
            ab.pole((x,sign*10.1,-.71),(x+.022,sign*10.08,.88),.10,DARK,WET,10)
        for z in (.10,.72):ab.pole((-4.50,sign*9.97,z),(4.50,sign*9.97,z),.073,DARK,WET)
    ab.finish('虹桥 / Stone seats · tied revetment')
    a3=((0,4.55),(3.65,4.55),(10.60,.36))
    a4=((0,5.078),(7.05,3.038),(10.60,.36))
    # 21 alternating longitudinal ribs, woven over and under five cross-keys.
    for i in range(21):
        x=(i-10)*.389
        if i%2:
            ys=(-10.60,-3.65,3.65,10.6);profile=a3
        else:
            ys=(-10.60,-7.05,0.,7.05,10.6);profile=a4
        for ya,yb in zip(ys,ys[1:]):
            start=V((x,ya,_lerp_profile(profile,ya)));end=V((x,yb,_lerp_profile(profile,yb)))
            d=(end-start).normalized()
            frame.pole(start-d*.053,end+d*.053,.142,R.choice((OAK,OLD,'815939','735339')),WOOD,13)
        # Short solid bearing blocks under deck where the two profiles diverge.
        if i%2==0:
            for y0 in (-9.1,-5.45,-1.83,1.83,5.45,9.1):
                bottom=_lerp_profile(profile,y0)+.075;top=deck(y0)-.222
                if top>bottom:
                    frame.bar((x,y0,bottom),(x,y0,top),.162,.168,DARK)
    for y in (-7.05,-3.65,0.,3.65,7.05):
        z=(_lerp_profile(a3,y)+_lerp_profile(a4,y))*.5
        frame.pole((-4.37,y,z),(4.37,y,z),.131,'7e5537',WOOD,16)
        for s in (-1,1):
            xx=s*3.895
            for t in (-.064,-.023,.018,.059):
                frame.cord([(xx+t+.17*cos(q*tau/16),y+.20*sin(q*tau/16),z+.46*sin(q*tau/16))
                    for q in range(17)],.0155,'785b3a',HEMP,6)
            frame.pole((s*4.14,y,z),(s*4.23,y,z),.14,'4e4235',METAL,13)
            frame.pole((s*4.368,y,z),(s*4.378,y,z),.121,'987553',WOOD,14)
    frame.finish('虹桥 / 3+4 segment timber ribs · five transverse keys')
    # Long bearers and transverse boards, each laid on the local tangent.
    for i in range(11):
        x=(i-5)*.795
        for j in range(32):
            y0=-12.8+j*.80;y1=y0+.80
            road.bar((x,y0,deck(y0)-.188),(x,y1,deck(y1)-.188),.195,.206,R.choice((OLD,OLD,DARK)))
    n=102
    for j in range(n):
        y=-12.8+25.6*(j+.5)/n;z=deck(y)
        tilt=(deck(y+.02)-deck(y-.02))/.04
        up=V((0,-tilt,1)).normalized()
        # Slight irregularity at the outside edge only; no loose ends on the roadway.
        base=V((0,y,z))-up*.057
        edge_left=-4.125+R.uniform(-.026,.028);edge_right=4.125+R.uniform(-.03,.028)
        cuts=[edge_left,edge_right]
        if R.random()<.38:cuts.insert(1,R.choice((-3,-2,-1,1,2,3))*.795)
        for a,c in zip(cuts,cuts[1:]):
            road.bar(base+X*(a+.004),base+X*(c-.004),.249*sqrt(1+tilt*tilt),.112,
                R.choice(('8a6f54','9a7e5d','83674c','896c50','917259','806a51')),DECK,.008,up)
        # Iron heads and occasional doubled fasteners at scarf repairs.
        pins=[-3.18,3.18]+([-1.59,1.59] if j%2==0 else [-.795,.795])
        if len(cuts)==3:pins.extend((cuts[1]-.048,cuts[1]+.048))
        for x in pins:
            if R.random()<.08:continue
            top=base+X*(x+R.uniform(-.019,.019))+up*.061+up.cross(X)*R.uniform(-.067,.067)
            road.pole(top-up*.014,top,R.uniform(.011,.021),R.choice((CHAR,'57483b','413d35')),METAL,7)
        if R.random()<.66:
            sign=R.choice((-1,1))
            tip=base+X*sign*4.112+up*.0562+up.cross(X)*R.uniform(-.059,.059)
            road.add([tip,tip+up.cross(X)*.015,tip-X*sign*R.uniform(.17,.61)+up.cross(X)*.022],
                     [(0,1,2)],'463e31',WET)
    # Last sill meets the local ground, with a tapered edge below the ruts.
    for s in (-1,1):
        for i in range(4):
            y=s*(12.8+.21*(i+.5));h=.96-.037*i
            road.bar((-4.115,y,h-.063),(4.115,y,h-.063),.21,.116,OLD,DECK,.007,V((0,.17*s,1)).normalized())
    road.finish('虹桥 / Deck boards · stringers · iron pins')
    for s in (-1,1):
        x=s*4.011
        for j in range(23):
            y=-12.5+j*25/22;z=deck(y)
            rail.bar((x,y,z-.11),(x,y,z+.975),.122,.130,RED)
            rail.box((x,y,z+.969),(.163,.159,.074),RED)
            rail.pole((x,y,z+.99),(x,y,z+1.068),.058,'925538',WOOD,10)
            if j:
                y0=y-25/22
                for off,w,h in ((.11,.131,.119),(.48,.065,.062),(.881,.11,.092)):
                    rail.bar((x,y0,deck(y0)+off),(x,y,z+off),w,h,RED)
                for f in (1/3,2/3):
                    yy=y0+f*(y-y0)
                    rail.bar((x,yy,deck(yy)+.11),(x,yy,deck(yy)+.89),.039,.049,'74382d',WOOD,.004)
        for end in (-1,1):_bridge_marker(rail,s*3.917,9.85*end)
    rail.finish('虹桥 / Faded red railings · four bird-topped approach poles')
    for x,y,cover in ((-3.18,-4.25,True),(3.15,-1.83,False),(3.11,4.48,True)):
        _bridge_stall(street,x,y,cover,R.choice((OLD,FIR,OAK)))
    _workstall(street,-3.04,-1.49,'62736c')
    _workstall(street,-3.08,1.11,'b7986b',False)
    _workstall(street,3.055,1.29,'b09768')
    _baskets(street,2.26,-.734)
    _baskets(street,-3.54,2.62)
    _baskets(street,-2.85,-6.63)
    for s in (-1,1):
        for i in range(3):
            x=s*(3.01+i*.31);y=s*(-5.7+.24*i)
            street.sack((x,y,deck(y)-.022),.155,'ad9062')
    street.finish('虹桥 / Roadside food stalls · parasols · stalls left open')



def _sheer(t,length):
    # Shallow river craft: wide bottom, taper at both ends, raised blunt transoms.
    return (.65+.235*t**4+.095*t**3)*min(1.10,.62+length*.027)

def _beam(t,width):
    return width*.5*(1-.22*t*t-.44*t**6-.10*t**3)

def _hull(b,L,W,hero):
    count=26 if hero else 17
    stations=[-1+2*i/count for i in range(count+1)]
    bands=[(-.715,.65),(-.50,.82),(-.25,.895),(-.035,.944),(.137,.961),(.34,.982),(.57,.997),(.79,1.),(1.,1.)]
    def skin(t,k,s):
        z,w=bands[k]
        return V((L*t*.5,s*_beam(t,W)*w,z*_sheer(t,L)))
    for s in (-1,1):
        for k in range(len(bands)-1):
            verts=[];faces=[];coords=[]
            for j,t in enumerate(stations):
                p=skin(t,k,s);q=skin(t,k+1,s);verts.extend((p,q))
                coords.extend(((p.x,0,p.z),(q.x,0,q.z)))
                if j:
                    a=2*j-2;f=(a,a+2,a+3,a+1)
                    faces.append(f[::-1] if s>0 else f)
            h=R.choice(('493b30','514034','4e3b2b')) if k<=3 else R.choice(('775c46','755744','745a47','7d624d','705641'))
            b.add(verts,faces,h,WET if k<=3 else WOOD,coords)
            if k>=2:
                b.cord([skin(t,k,s)+V((0,.0035*s,0)) for t in stations],.0045 if hero else .004,'463b31',WET,5)
        gun=[skin(t,-1,s) for t in stations]
        for p,q in zip(gun,gun[1:]):
            b.bar(p,q,.117,.105,'694431',WOOD,.012)
        b.cord([skin(t,5,s)+V((0,.024*s,0)) for t in stations],.045,'543929',WOOD,8)
        for j,t in enumerate(stations[1:-1]):
            if j%(2 if hero else 3):continue
            p=skin(t,7,s);q=skin(t,3,s)
            b.bar(p+V((0,.016*s,0)),q+V((0,.016*s,0)),.029,.034,'5b4735',WOOD,.005)
            if hero:
                for k in (4,6,7):
                    p=skin(t,k,s)
                    b.pole(p,p+Y*s*.024,.017,'382e27',METAL,7)
        # A shallow rake at the bow; exposed transom edges have grain and seams.
        t=s
        for k in range(len(bands)-1):
            verts=[skin(t,k,-1),skin(t,k,1),skin(t,k+1,1),skin(t,k+1,-1)]
            b.add(verts,[(0,1,2,3) if s>0 else (3,2,1,0)],'674735' if k>3 else PITCH,WET if k<=3 else WOOD)
        b.bar(skin(t,-1,-1),skin(t,-1,1),.13,.117,'6e4b32')
    bottom=[skin(t,0,s) for t in stations for s in (-1,1)]
    b.add(bottom,[(a,a+1,a+3,a+2) for a in range(0,len(bottom)-2,2)],PITCH,WET)
    # Real crossboards, cut to sheer, over a dark caulking bed.
    boards=max(25,int(L/.229))
    for j in range(boards):
        t0=-1+2*j/boards;t1=-1+2*(j+1)/boards;t=(t0+t1)*.5
        w=min(_beam(t0,W),_beam(t1,W))
        z=_sheer(t,L)
        b.bar((t*L*.5,-w,z-.085),(t*L*.5,w,z-.085),L/boards-.004,.086,
              R.choice(('856d55','8d765e','7f674f','89735c')),WOOD,.005)
    verts=[skin(t,-1,s)-.093*Z for t in stations for s in (-1,1)]
    b.add(verts,[(a,a+2,a+3,a+1) for a in range(0,len(verts)-2,2)],'47342b')
    # Wooden stern rudder blade, fulcrum, tiller and sweep.
    stern=-L*.5;margin=_sheer(-1,L)
    b.pole((stern-.255,0,-.71),(stern-.255,0,margin+.61),.083,DARK,WOOD,11)
    b.bar((stern-.37,0,-.65),(stern-.37,0,.29),.146,.39,DARK,WET,.021,up=Y)
    b.bar((stern-.255,0,margin+.50),(stern+L*.115,.12*W,margin+.61),.084,.076,FIR)
    b.bar((stern+.19,0,margin+.012),(stern-.39,0,margin+.073),.18,.16,OLD)
    for s in (-1,1):
        loc=V((stern+L*.082,W*.23*s,_sheer(-.836,L)))
        b.pole(loc,loc+Z*.42,.058,DARK)
        if s==1:
            end=loc+V((-L*.195,.31*W,-.69))
            b.pole(end,loc+V((L*.083,-.11*W,.63)),.035,OLD,WOOD,8)
            b.bar(end,end+V((.66,-.16,.20)),.19,.043,'60432d')
    for t in (-.74,.73):
        for s in (-1,1):
            x=t*L*.5;y=s*_beam(t,W)*.82;z=_sheer(t,L)
            b.pole((x,y,z-.09),(x,y,z+.25),.056,OLD)
            for k in range(3):
                b.pole((x,y,z+.075+.027*k),(x,y,z+.098+.027*k),.071,ROPE,HEMP,9)
    if hero:
        for s in (-1,1):
            for a in (-.6,-.23,.24,.55):
                loc=V((a*L*.5,s*_beam(a,W),_sheer(a,L)+.01))
                # Protective bundled reed fenders hung from the sheer strake.
                b.cord([loc-.12*Y*s,loc+.10*Y*s,loc+.16*Y*s-.29*Z],.014)
                b.pole(loc+.13*Y*s-.18*Z-.14*X,loc+.13*Y*s-.18*Z+.14*X,.088,'97754f',HEMP,9)
                for k in (-.085,.085):
                    c=loc+.13*Y*s-.18*Z+k*X
                    b.pole(c-.013*X,c+.013*X,.092,DARK,HEMP,9)
                    b.cord([c+.085*Y*s,c+.075*Y*s+.071*Z,loc+k*X+Y*s*.057+.057*Z,
                        loc+k*X-Y*s*.072+.046*Z,loc+k*X-Y*s*.107-.041*Z],.017,'463b30',HEMP,6)

def _canopy(b,x0,x1,w,z,height,h,hero=False):
    # Woven reed covering draped over curved hoops; genuine open ends and ribs.
    n=14 if hero else 10;segments=max(3,round((x1-x0)/.9))
    def curve(x,t,extra=0):
        return V((x,(w*.5+extra)*sin(t),(z+height*.28)+(height*.72+extra)*cos(t)))
    for j in range(segments):
        ax=x0+(x1-x0)*j/segments;bx=x0+(x1-x0)*(j+1)/segments
        xs=(ax,(ax+bx)*.5,bx);verts=[];f=[]
        for k,x in enumerate(xs):
            for i in range(n+1):
                t=pi*(i/n-.5)
                verts.append(curve(x,t,-.012 if k==1 else 0))
                if i and k:
                    off=k*(n+1)+i
                    f.append((off-n-2,off-1,off,off-n-1))
        b.add(verts,f,h,MAT,smooth=True,variation=.106)
        for s in (-1,1):
            y=s*w/2
            b.add([(ax,y,z),(ax,y,z+height*.28),(bx,y,z+height*.28),(bx,y,z)],[(0,1,2,3)],h,MAT)
    for j in range(segments+1):
        x=x0+(x1-x0)*j/segments
        b.cord([curve(x,pi*(i/n-.5),.019) for i in range(n+1)],.023 if j not in (0,segments) else .036,'87663e',WOOD,7)
        for s in (-1,1):
            b.pole((x,s*w*.5,z-.05),(x,s*w*.5,z+height*.31),.032,OLD,WOOD,8)
    for ang in (-1.55,-.87,0,.87,1.55):
        p=curve(x0-.025,ang,.026);q=curve(x1+.025,ang,.026)
        b.pole(p,q,.012 if abs(ang)<1.3 else .026,'85643f',WOOD,6)
    for s in (-1,1):b.bar((x0,s*w*.5,z+.04),(x1,s*w*.5,z+.04),.063,.103,OLD)
    # Reed roll at the open doorway, looped back with two narrow straps.
    lip=z+height*.73
    b.pole((x1+.045,-w*.36,lip),(x1+.045,w*.36,lip),.082,h,MAT,12)
    for side in (-1,1):
        p=V((x1+.045,w*.21*side,lip))
        b.pole(p-Y*.026,p+Y*.026,.087,DARK,HEMP,8)
    if hero:
        for i in range(13):
            t=(i-6)*.087*pi/2
            p=curve(x0,t,-.04);b.pole(p,(x0,p.y,z+.06),.038,'876e46',MAT,7)
        for side in (-1,1):
            for j in range(4):
                y=w*.5*side;s=z+.045+.061*j
                b.bar((x0,y,s),(x1,y,s),.034,.052,'8e6a46',MAT,.004)

def _rig(b,L,W,xm,mode):
    # Bipod (人字) mast rotates around a transverse foot. On the passage
    # vessel both spars lie down outside the mat hood, toward the stern.
    foot=_sheer(2*xm/L,L)
    root=V((xm,0,foot))
    if mode=='down':
        root.z+=.36
        for s in (-1,1):
            loc=root+Y*(s*W*.39)
            b.bar(loc-Z*.40,loc+Z*.05,.18,.166,DARK)
        top=V((-L*.43,0,foot+3.57));spread=.038
    else:
        top=V((xm-.33,0,foot+min(L*.56,9.15)));spread=.067
    b.pole(root-Y*(W*.43),root+Y*(W*.43),.09,OLD,WOOD)
    for s in (-1,1):
        p=root+Y*(s*W*.39);q=top+Y*(s*spread)
        b.pole(p,q,.069 if mode=='down' else .077,'875f38',WOOD,11)
        b.box(p+Z*.05,(.27,.20,.23),'61452d')
        b.pole(p-Y*.128+Z*.047,p+Y*.128+Z*.047,.04,CHAR,METAL,9)
        b.line(q-Z*.08,(L*.365,_beam(.73,W)*.82*s,_sheer(.73,L)+.15),.068 if mode=='down' else .29,.018)
        start=root.lerp(top,.64)+Y*(s*(W*.39*.36+spread*.64))
        # Stern stays reach the quarter bitts outside the canopy, not through its end.
        t=-.905
        end=V((L*t*.5,_beam(t,W)*.88*s,_sheer(t,L)+.22))
        b.pole(end-Z*.31,end+Z*.086,.045,OLD)
        b.line(start,end,.045,.013,'927449')
    b.pole(top-Y*.22,top+Y*.22,.092,DARK,WOOD)
    for frac in (.95,.97,.99):
        middle=root.lerp(top,frac);offset=W*.39*(1-frac)+spread*frac
        b.pole(middle-Y*(offset+.038),middle+Y*(offset+.038),.086,'856c42',HEMP,10)
    if mode!='down':
        # Secured lifting line, cargo tackles and a furled sail/yards on deck.
        b.line(top-Y*.145,root+Y*.41+Z*.18,.041,.013,'a28355')
        b.line(top+Y*.145,root-Y*.41+Z*.18,.079,.012,'a28355')
        for s in (-1,1):
            b.line(top-Z*.16,(-L*.4525,s*_beam(-.905,W)*.88,_sheer(-.905,L)+.24),.14,.016,'957345')
    y=W*.425
    x0=-L*.265;x1=L*.19;z=_sheer(.45,L)+.066
    b.pole((x0,y,z),(x1,y,z),.067,'ab9872',MAT,11)
    for i in range(7):
        x=x0+(x1-x0)*(.06+.88*i/6)
        b.pole((x-.022,y,z),(x+.022,y,z),.073,'695235',HEMP,8)

def _cargo(b,L,W,style,hero):
    base=_sheer(.0,L)-.036
    if style in ('passage','freight','cabin'):
        x0=-.325*L;x1=(.045 if style!='cabin' else .21)*L
        z=base
        _canopy(b,x0,x1,.68*W,z,min(1.52,.414*W),
                {'passage':'a28a5c','freight':'907a57','cabin':'b19d76'}[style],hero)
        # A short open-work cabin wall inset from the end of the awning.
        if style=='cabin':
            for s in (-1,1):
                y=s*W*.324
                for i in range(8):
                    p=V((x0+(x1-x0)*i/7,y,z))
                    b.bar(p,p+Z*.84,.067,.061,DARK)
                b.bar((x0,y,z+.26),(x1,y,z+.26),.09,.08,RED)
                b.bar((x0,y,z+.83),(x1,y,z+.83),.09,.08,DARK)
        # A few stacked sacks visible in shade through the open end.
        for j in range(2):
            for i in range(3):
                b.sack((x1-.28-j*.44,(i-1)*.38,z),.207,R.choice((RICE,'a18b64','b29870')))
        if style=='passage' or style=='freight':
            for i in range(3):
                x=L*(.106+i*.047)
                for s in (-1,1):
                    b.sack((x,.32*s,base+.012),.218,R.choice(('b4996e','c0a371','a18d66')))
            b.crate((L*.291,-W*.115,_sheer(.582,L)-.031),(.67,.62,.41),'997249')
            b.jar((L*.296,W*.16,_sheer(.592,L)-.03),.165,'62583e')
            b.jar((L*.276,W*.24,_sheer(.552,L)-.032),.118,'87613f')
        _rig(b,L,W,L*.245,'down' if style=='passage' else 'up')
    elif style=='lighter':
        for j in range(4):
            x=(-.24+.14*j)*L
            for side in (-1,1):
                z=_sheer(x*2/L,L)-.04
                b.crate((x,side*.174*W,z),(.12*L,.25*W,.38),R.choice((FIR,OLD,OAK)))
        for i in range(3):
            b.sack((L*.315,(i-1)*W*.19,_sheer(.63,L)-.026),min(.22,.12*W))
    else:
        _canopy(b,-L*.295,-L*.024,.66*W,base,min(.94,.52*W),'997b49')
        for i in range(2):
            b.jar((L*.146,-.24+.42*i,base),.147,'675a43')
    # A hand-spliced line coil, mooring bitts, long pole set down after work.
    b.coil((L*.337,-W*.045,_sheer(.674,L)),min(.226,W*.095),ROPE,3)
    b.coil((-L*.39,-W*.105,_sheer(-.78,L)),min(.195,W*.094),'92764e',3)
    for k in range(2):
        y=W*(-.426+.025*k);h=.081+.055*k
        b.pole((-L*.29,y,_sheer(-.58,L)+h),(L*.29,y,_sheer(.58,L)+h),.028,
            '917041' if k else '937a42',WOOD,7)
    if hero:
        # Cleated pine cask, hoop bands, and thin lashing on forward deck.
        x=L*.373;y=W*.153;z=_sheer(.746,L)-.02
        b.revolve((x,y,z),[(.178,0),(.194,.12),(.197,.264),(.185,.4),(.161,.424)],'835735',WOOD,12)
        for dz in (.055,.325):
            b.pole((x,y,z+dz),(x,y,z+dz+.032),.199,'41352b',METAL,12)
        b.line((x-.32,y-.15,z+.03),(x+.16,y-.27,z+.08),.021,.013)


def _wharf_and_lines(b,L,W,x,y,angle,side,hero):
    # Local Y points to the bank for side=+1. Dynamic end of line is on the boat,
    # far end terminates inside the timber post even across the small sway.
    wh=Batch()
    a=W*.5+.45;depth=max(4.5,hw(x)+2.4-(abs(y-cy(x))+a));v=a+depth
    half=L*.51
    z=.94
    lx=half*2
    for yy in (a+.04,(a+v)*.5,v-.14):
        wh.bar((-half,side*yy,.752),(half,side*yy,.752),.206,.203,OLD)
    for j in range(9):
        u=-half+lx*j/8
        for yy in (a+.11,v-.28):
            p=V((u,side*yy,.81))
            wh.pole(p-Z*1.72,p+Z*.065,.115,'594233',WET,10)
            wh.bar(p-V((.0,0,.58)),p+X*(.64 if j<8 else -.64),.113,.115,OLD)
        wh.bar((u,side*a,.793),(u,side*v,.793),.14,.143,OLD)
    number=round(lx/.245)
    for j in range(number):
        u=-half+(j+.5)*lx/number
        wh.bar((u,side*(a+R.uniform(-.018,.018)),.893),(u,side*v,.893),
          lx/number-.006,.093,R.choice(('826246','9a7651','916a49','76573e')),WOOD,.007)
        if hero and j%2==0:
            for yy in (a+.13,a+depth*.5):
                wh.pole((u,side*yy,.936),(u,side*yy,.945),.014,CHAR,METAL,6)
    for direction in (-1,1):
        px=direction*L*.424;py=(a+.075)*side
        wh.pole((px,py,-.82),(px,py,1.398),.138,'624735',WET,12)
        wh.pole((px,py,1.385),(px,py,1.418),.15,DARK,WOOD,12)
        for j in range(4):
            wh.pole((px,py,1.075+j*.038),(px,py,1.108+j*.038),.151,'8d704c',HEMP,11)
        t=.73 if direction>0 else -.74
        p=(t*L*.5,side*_beam(t,W)*.82,_sheer(t,L)+.14)
        b.line(p,(px,py,1.135),.23,.021,'8d714a')
        wh.coil((px-direction*.42,py+side*.32,z+.023),.228)
    # Cross the narrow water gap with raised battens on a two-plank gangway.
    u=L*.27
    for dx in (-.167,.167):
        wh.bar((u+dx,side*W*.32,_sheer(.54,L)+.085),(u+dx,side*(a+.79),z+.066),
               .32,.052,R.choice((FIR,OAK)))
    for j in range(5):
        f=(j+.58)/5
        yj=side*(W*.32+(a+.79-W*.32)*f)
        zz=(_sheer(.54,L)+.085)*(1-f)+(z+.066)*f+.036
        wh.bar((u-.323,yj,zz),(u+.323,yj,zz),.038,.028,OLD,WOOD,.004)
    # Leave a working aisle and a ragged, freshly unloaded cargo cluster.
    for j in range(6):
        for k in range(3 if j<4 else 2):
            sx=-L*.315+.49*j+R.uniform(-.04,.04)
            sy=side*(a+.62+.40*k+R.uniform(-.03,.03))
            wh.sack((sx,sy,z),R.uniform(.201,.239),R.choice(('ab9369','b69e76','99825a','b8a483')))
            if j<3 and k==1:
                wh.sack((sx-.014,sy,z+.395),.187,'ad9066')
    for j in range(3):
        sx=.025*L+.70*j
        wh.crate((sx,side*(a+1.37),z),(.666,.58,.42),R.choice((FIR,OLD,OAK)))
        if j==0:wh.crate((sx,side*(a+1.36),z+.42),(.6,.57,.38),'986939')
        wh.jar((sx+.14,side*(a+.56),z),.17,R.choice(('635a42','77775a','8a6246')))
    for j in range(5):
        wh.pole((-half+.1,side*(a+2.04+.095*j),z+.065),(half*.13,side*(a+2.04+.095*j),z+.065),
            .046,'a28552',WOOD,8)
    dock=wh.finish('汴岸 / '+('North' if y>cy(x) else 'South')+' cargo stage %+.0f'%x)
    dock.location=(x,y,0.);dock.rotation_euler[2]=angle

def _boat(number,x,offset,L,W,yaw,style,wharf=False,hero=False):
    y=cy(x)+offset
    b=Batch()
    _hull(b,L,W,hero)
    _cargo(b,L,W,style,hero)
    side=(1 if offset>0 else -1)*(1 if cos(yaw)>0 else -1)
    if wharf:_wharf_and_lines(b,L,W,x,y,yaw,side,hero)
    elif style!='passage':
        # Secondary moorings. End the line just inside a real vertical stake.
        anchor=Batch()
        u=-.405*L;v=side*min(W*.5+1.0,hw(x)-abs(offset)+.68)
        anchor.pole((u,v,-.79),(u,v,1.21),.108,'5f4938',WET,9)
        for j in range(3):anchor.pole((u,v,.85+.036*j),(u,v,.878+.036*j),.122,ROPE,HEMP,9)
        bit=anchor.finish('汴岸 / Mooring stake %02d'%number)
        bit.location=(x,y,0);bit.rotation_euler[2]=yaw
        b.line((-.37*L,side*_beam(-.74,W)*.82,_sheer(-.74,L)+.13),(u,v,.89),.22,.019)
    ob=b.finish('汴舟 %02d / '%number+{
        'freight':'Freight · bipod mast','passage':'Rainbow passage · lowered mast',
        'lighter':'Hatch cargo lighter','cabin':'Covered cabin boat','skiff':'Work skiff'}[style])
    ob['length_m']=L;ob['beam_m']=W;ob['art_direction']='Inferred shallow river hull; not a measured vessel'
    ob.rotation_mode='XYZ'
    phase=number*1.871
    for f in list(range(-12,1458,18))+[1476]:
        t=(f-1)/24.
        dx=.014*sin(.76*t+phase)
        dy=.018*cos(.79*t+phase*.5)
        dz=.018*sin(1.30*t+phase)+.008*cos(2.9*t+.6*phase)
        bank=.0048*sin(t*1.37+.3*phase)+.0013*sin(t*2.04+phase)
        pitch=.0021*cos(t*1.16+phase)
        ob.location=(x+dx,y+dy,dz)
        ob.rotation_euler=(bank,pitch,yaw+.0019*sin(.61*t+phase))
        ob.keyframe_insert(data_path='location',frame=f,group='Moored movement')
        ob.keyframe_insert(data_path='rotation_euler',frame=f,group='Moored movement')
    return ob

def build():
    global COL
    R.seed(14329);M.clear()
    scene=bpy.context.scene
    parent=bpy.data.collections.new('Bian River | 汴水舟桥')
    scene.collection.children.link(parent)
    COL=bpy.data.collections.new('01 · Rainbow timber bridge / 虹桥')
    parent.children.link(COL);build_bridge()
    COL=bpy.data.collections.new('02 · Boats and river trade / 漕运')
    parent.children.link(COL)
    specs=[
        # x, offset from channel centre, length, beam, yaw, type, wharf?, detailed?
        (-10.40,-3.40,15.0,3.65,.190,'passage',False,True),
        (-30.75, 5.46,15.7,3.84,.052,'freight',True,True),
        ( 15.55, 5.10,13.9,3.42,.079,'cabin',True,True),
        ( 24.70,-5.74,11.4,3.05,pi+.105,'lighter',False,False),
        (-49.55,-5.81,10.5,2.94,pi+.058,'lighter',False,False),
        (-52.9,  6.18, 7.8,2.23,.052,'skiff',False,False),
        (-70.2,  5.04,15.9,3.54,pi-.022,'cabin',False,False),
        (-85.3, -6.23, 8.5,2.08,-.047,'skiff',False,False),
        ( 39.1,  5.16,11.2,3.13,pi+.27,'freight',False,False),
        ( 45.5, -5.78,10.3,2.73,.39,'lighter',False,False),
        ( 59.2,  5.10, 8.9,2.31,.541,'skiff',False,False),
        ( 73.5, -5.29,13.9,3.30,pi+.689,'freight',False,False),
        ( 87.4,  5.14, 9.0,2.27,.809,'skiff',False,False),
    ]
    for i,sp in enumerate(specs):_boat(i+1,*sp)
    scene.frame_set(scene.frame_current)
    print('Bian River: five bridge batches,',len(specs),'animated boats, two loading stages.',flush=True)
    return parent
