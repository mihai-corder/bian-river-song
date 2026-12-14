"""Secondary genuine-geometry detail. No human meshes or cards."""
import bpy,math,random
from math import sin,cos,pi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from common import edge,bank_z,cy,col,mesh,earth,material,Batch
R=random.Random(1229)

def turned(batch,p,rz,mat,n=28):
    # Radial cross section allows a lip and actual vessel interior.
    x,y,z=p
    v=[(x+r*cos(2*pi*k/n),y+r*sin(2*pi*k/n),z+h) for r,h in rz for k in range(n)]
    f=[]
    for j in range(len(rz)-1):
        for k in range(n):
            q=(k+1)%n
            f.append((j*n+k,j*n+q,(j+1)*n+q,(j+1)*n+k))
    batch.add(v,f,mat)

def jar(batch,p,sc,mat=0):
    profile=[(.013,0),(.20,0),(.22,.045),(.255,.115),(.277,.25),(.257,.40),(.206,.47),(.134,.49),(.129,.525),(.151,.531),(.155,.56),(.131,.575),(.107,.566),(.111,.53),(.112,.49),(.185,.433),(.213,.35),(.223,.23),(.186,.075),(.12,.045),(.001,.043)]
    turned(batch,p,[(r*sc,z*sc) for r,z in profile],mat,24)

def cart(x,y,a,sc,mats):
    c=col("04 · Evidence of use | carts, baskets, pottery")
    z=bank_z(x,y)+.025;u=Vector((cos(a),sin(a),0));v=Vector((-sin(a),cos(a),0));origin=Vector((x,y,z))
    def f(a,b,h):return origin+sc*(u*a+v*b+Vector((0,0,h)))
    b=Batch();wood=0;trim=1;iron=2
    b.tube([f(0,-.95,.63),f(0,.95,.63)],[.075*sc,.075*sc],wood,12)
    for side in (-1,1):
        cy1=side*.77;center=f(0,cy1,.65)
        b.tube([f(0,cy1-.11,.65),f(0,cy1+.11,.65)],[.13*sc,.12*sc],trim,16)
        for k in range(13):
            th=2*pi*k/13
            b.tube([center,f(.54*cos(th),cy1,.65+.54*sin(th))],[.036*sc,.033*sc],wood,7)
        ps=[f(.582*cos(2*pi*k/30),cy1,.65+.582*sin(2*pi*k/30)) for k in range(31)]
        b.tube(ps,[.061*sc]*len(ps),wood,8,False)
        ps=[f(.64*cos(2*pi*k/32),cy1,.65+.64*sin(2*pi*k/32)) for k in range(33)]
        b.tube(ps,[.016*sc]*len(ps),iron,6,False)
        b.tube([f(-.97,side*.39,.73),f(.54,side*.39,.75),f(1.61,side*.63,.45),f(2.46,side*.71,.24)],
          [.062*sc,.068*sc,.043*sc,.03*sc],wood,9)
        for j in (-.85,-.28,.38,.82):
            b.tube([f(j,side*.51,.72),f(j,side*.58,1.29)],[.053*sc,.047*sc],trim,8)
        for j in range(4):
            b.box(f(-.03,side*.54,.89+j*.101),(1.76*sc,.038*sc,.083*sc),wood,a)
    for i in range(9):
        b.box(f(-.85+i*.20,0,.74),(.185*sc,1.10*sc,.063*sc),trim if i%4==1 else wood,a)
    for i in range(3):
        P=f(-.57+i*.41,.03,.79)
        b.box(P+Vector((0,0,.13*sc)),(.37*sc,.43*sc,.26*sc),3,a+.02*i)
    b.out("Handcart | axle, pegged rails, spokes and loads",c,mats)

def basket(batch,p,sc,index=1):
    cx,cy,z=p
    seg=38
    vstep=[(.14,.04),(.187,.13),(.226,.24),(.236,.32),(.237,.35)]
    turned(batch,p,[(0.005,0),(.126*sc,0),(.141*sc,.05*sc),(.234*sc,.34*sc),(.228*sc,.35*sc),(.219*sc,.33*sc),(.128*sc,.052*sc),(.004,.052*sc)],index,seg)
    for j in range(10):
        hh=.048+j*.029;rr=.139+(hh-.04)*.328
        pts=[(cx+sc*(rr+.003*sin(k*pi))*cos(2*pi*k/seg),cy+sc*rr*sin(2*pi*k/seg),z+sc*hh) for k in range(seg+1)]
        batch.tube(pts,[.0043*sc]*len(pts),index if j%4 else 2,4,False)
    for k in range(30):
        A=k*2*pi/30;pts=[(cx+sc*r*cos(A),cy+sc*r*sin(A),z+sc*h) for r,h in vstep]
        batch.tube(pts,[.007*sc]*len(pts),2,4,False)

def river_edging():
    c=col("04 · Evidence of use | carts, baskets, pottery")
    rock=[earth("P01 | wet limestone",(.154,.162,.142),(.047,.049,.040),.67,5,54,.021),earth("P02 | dry siltstone",(.207,.198,.155),(.072,.070,.051),.84,3.5,47,.027)]
    b=Batch()
    for ii in range(395):
        x=R.uniform(-129,123);s=R.choice((-1,1));phase=sin(x*.29+s)+cos(x*.17-s)*.5
        if phase<.05 or abs(x)<5.3:continue
        y=edge(x,s)+s*R.uniform(.18,3.9);z=bank_z(x,y)
        d=R.uniform(.04,.32);le=R.uniform(.7,1.75)*d;theta=R.uniform(0,pi)
        v=[]
        for j,zz in enumerate((-.32,.02,.30)):
            sz=(.71,1.,.52)[j]
            for k in range(7):
                th=theta+k*2*pi/7+rnd(.19)
                v.append((x+sz*le*cos(th),y+sz*d*sin(th),z+d*(zz+rnd(.06))))
        f=[tuple(range(6,-1,-1)),tuple(range(14,21))]
        for j in range(2):
            for k in range(7):
                n=(k+1)%7;u=7*j;f.append((u+k,u+n,u+7+n,u+7+k))
        b.add(v,f,int(y>edge(x,s)+s*.8 or R.random()<.35))
    b.out("Partly embedded stone, sherds and cobbles",c,rock,True)
def rnd(a):return R.uniform(-a,a)

def smoke(anchor):
    c=col("04 · Evidence of use | carts, baskets, pottery")
    p=anchor.matrix_world.translation;index=len(c.objects)
    sm=bpy.data.materials.new("S%02d | sparse rising woodsmoke"%index);sm.use_nodes=True
    n=sm.node_tree.nodes;l=sm.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');vol=n.new('ShaderNodeVolumePrincipled');l.new(vol.outputs['Volume'],out.inputs['Volume'])
    vol.inputs['Color'].default_value=(.52,.49,.43,1);vol.inputs['Anisotropy'].default_value=.25
    t=n.new('ShaderNodeTexCoord')
    v=n.new('ShaderNodeVectorMath');v.operation='DISTANCE'
    v.inputs[1].default_value=(.5,.5,.5);l.new(t.outputs['Generated'],v.inputs[0])
    fall=n.new('ShaderNodeMapRange');fall.clamp=True;fall.inputs['From Min'].default_value=.10;fall.inputs['From Max'].default_value=.49
    fall.inputs['To Min'].default_value=.22;fall.inputs['To Max'].default_value=0.;l.new(v.outputs['Value'],fall.inputs['Value'])
    tex=n.new('ShaderNodeTexNoise');tex.noise_dimensions='4D';tex.inputs['Scale'].default_value=5.8;tex.inputs['Detail'].default_value=2.5
    l.new(t.outputs['Generated'],tex.inputs['Vector'])
    tex.inputs['W'].driver_add('default_value').driver.expression='frame*.012+%s'%(index*.49)
    mult=n.new('ShaderNodeMath');mult.operation='MULTIPLY'
    l.new(fall.outputs[0],mult.inputs[0]);l.new(tex.outputs['Fac'],mult.inputs[1]);l.new(mult.outputs[0],vol.inputs['Density'])
    verts=[];faces=[];steps=10;radial=12
    for k in range(steps+1):
        t=k/steps;rr=.11+.49*t
        for j in range(radial):
            a=j*2*pi/radial
            verts.append((p.x+.84*t*t+rr*cos(a),p.y+.22*t+rr*sin(a),p.z+.08+t*2.9))
        if k:
            for j in range(radial):
                q=k*radial+j;nj=k*radial+(j+1)%radial
                faces.append((q-radial,nj-radial,nj,q))
    faces+=[tuple(range(radial-1,-1,-1)),tuple(steps*radial+k for k in range(radial))]
    mesh("Real volume | last hearth left glowing",verts,faces,c,[sm])

def build():
    c=col("04 · Evidence of use | carts, baskets, pottery")
    cart_mats=[
      earth("P03 | cart timber heartwood",(.184,.122,.063),(.055,.031,.014),.72,3.4,49,.015,(.32,2,2)),
      earth("P04 | worn edge and axle timber",(.233,.164,.081),(.086,.054,.026),.75,2.5,44,.019,(.45,2.3,2.8)),
      earth("P05 | thin weathered tire",(.088,.073,.059),(.022,.015,.010),.63,8,76,.008),
      earth("P06 | woven hemp packing",(.237,.171,.099),(.108,.081,.043),.91,5.1,103,.012)
    ]
    cart(-87,-18.9,.08,.91,cart_mats);cart(50,-27.15,.13,.83,cart_mats);cart(95,-21.8,pi+.25,.86,cart_mats)
    ceramics=[
      earth("P07 | smoky russet earthenware",(.205,.082,.035),(.063,.027,.013),.68,5.6,65,.010),
      earth("P08 | straw basket ribs",(.243,.176,.073),(.078,.060,.029),.88,5.3,62,.009),
      earth("P09 | darker woven lashings",(.147,.099,.042),(.062,.043,.023),.84,7.5,78,.008),
      earth("P10 | subdued green ceramic glaze",(.146,.177,.100),(.048,.073,.044),.32,5.2,50,.009)
    ]
    p3=Batch();w3=Batch()
    deps=bpy.context.evaluated_depsgraph_get()
    bank_trees=[BVHTree.FromObject(o,deps) for o in bpy.data.objects if 'connected bank relief' in o.name]
    def seat(x,y):
        hits=[tree.ray_cast(Vector((x,y,5)),Vector((0,0,-1)),8)[0] for tree in bank_trees]
        valid=[v.z for v in hits if v is not None]
        return (max(valid) if valid else bank_z(x,y))-.009
    for x,y in [(-85,-20),(-42,-14.8),(-30,edge(-30,1)+3.15),(-13,-15.6),(11,-15.4),(19,edge(19,1)+2.85),(36,-21.01),(51,-21.08),(71,-27.25),(84,-21.9),(100,-27.05)]:
        for j in range(R.randrange(2,5)):
            xx=x+R.uniform(-.77,.77);yy=y+R.uniform(-.35,.35);zz=seat(xx,yy)
            if j%3==0:basket(w3,(xx,yy,zz),R.uniform(.65,1.27))
            else:jar(p3,(xx,yy,zz),R.uniform(.55,1.22),0 if j%4 else 3)
    p3.out("Earthenware and glazed jars | thrown lips and hollow interiors",c,ceramics,True)
    w3.out("Used wicker baskets | individually modeled stakes and reeds",c,ceramics,True)
    river_edging()
    for a in [obj for obj in bpy.data.objects if obj.name.startswith('SMOKE_ANCHOR')][:5]:smoke(a)
