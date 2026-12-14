import bpy,math,random
from math import sin,cos,pi
from mathutils import Vector
from common import cy,hw,edge,bank_z,col,mesh,Batch,earth,material
from ground_shader import masked_ground,apply_float

R=random.Random(614)
def lerp(a,b,t):return a+(b-a)*t
def jitter(x,y,amp):return amp*(sin(x*.733+y*.986)+.55*sin(x*2.21-y*1.37))*.5

def road_at(x,y):
    paths=[]
    if -139<x<-9:
        t=max(0,min(1,(x+139)/130))
        paths.append((abs(y-(-21+5*min(1,t*3)+.59*sin(t*pi*2.4)*(1-t))),1.9))
    if -21<x<123:
        t=max(0,min(1,(x+21)/144))
        paths.append((abs(y-(-24+5*(1-min(1,t*2.5))+.24*sin(x*.109)*max(0,1-t*1.4))),2.15))
    if -86<x<50: paths.append((abs(y-(edge(x,1)+3.15+.52*sin(x*.11))),.96))
    if -8<x<57: paths.append((abs(y-(-33-.12*(x+8))),1.15))
    if 65<x<122: paths.append((abs(y-(-33-(x-65)*.095)),1.35))
    if 11.2<abs(y)<24.6:
        paths.append((abs(x-(-.034*max(0,abs(y)-13)**2 if y<0 else .38)),2.55))
    packing=rut=0.
    for d,w in paths:
        edge_rough=.10*sin(x*.65+y*.83)+.07*sin(x*.54-y*.72)
        q=d/(w*(.98+.12*sin(x*.10)+edge_rough))
        f=max(0,min(1.,(1.2-q)*2.2))
        packing=max(packing,f*f*(3-2*f)*.87)
        v=max(0,1-abs(q-.49)*8.3)*(.64+.31*sin(x*.11+y*.27))
        rut=max(rut,v)
    return packing,rut

def land():
    c=col("01 · Bian river valley | earth, tracks and seepage")
    soils=[
      earth("E01 | submerged olive silt",(.062,.052,.026),(.023,.026,.014),.65,.78,32,.012),
      earth("E02 | fresh wet bank / umber",(.142,.100,.056),(.053,.034,.018),.61,1.75,47,.032),
      earth("E03 | dry bank cut / reed roots",(.235,.165,.092),(.106,.071,.039),.82,1.4,54,.036),
      earth("E04 | trampled loess and straw",(.250,.196,.119),(.101,.088,.049),.90,1.7,52,.033),
      earth("E05 | patchy floodplain meadow",(.148,.180,.085),(.062,.070,.031),.91,.62,62,.040),
      earth("E06 | fallow tilled alluvium",(.165,.115,.074),(.073,.043,.021),.86,.85,38,.031),
      earth("E07 | puddled wheel-rut loam",(.108,.087,.058),(.041,.032,.020),.40,3.,42,.012)
    ]
    terrain_material=masked_ground()
    for side in [-1,1]:
        vs=[];face=[];inds=[];shore=[];lush=[];traffic=[];ruts=[];offsets=[-1.4,-.65,-.35,0,.32,.62,1.0,1.45,2.,2.7]+[3.2+j*.43 for j in range(66)]+[35,41,49,58,69,86,102]
        offsets += [118,136,158,182,209,239,273,310,352,402,462]
        nx=700;ny=len(offsets)
        for j in range(nx+1):
            x=-410+j
            for k,d in enumerate(offsets):
                # End-to-end mesh; jitter shifts edge profile without creating overlapping polygons.
                xx=x+(.14*sin(k*.77+j*1.69) if 0<j<nx else 0)
                y=edge(xx,side)+side*(d+.11*sin(k*.86+xx*.69))
                z=bank_z(xx,y)+jitter(xx,y,.062 if d>1.1 else .025)
                if d < -.4:z=min(-.075,z)
                if d>5 and abs(y+24)<4 and xx>12:z=lerp(z,.93,.55)
                paved,rut=road_at(xx,y);z-=.060*rut+.020*paved
                vs.append((xx,y,z));traffic.append(paved);ruts.append(rut)
                shore.append(max(0,min(1.,(d+.5)/7.4)))
                urban=(1.0 if (side<0 and -51<x<115 and y>-52) or (side>0 and -47<x<39 and d<12) else .22)
                lust=max(0,min(1.,(d-.95)/4.5))*(1-.67*urban)
                lush.append(lust)
            if j==0:continue
            for k in range(ny-1):
                q=(j-1)*ny+k
                ff=(q,q+ny,q+ny+1,q+1);face.append(ff if side==1 else ff[::-1])
                d=(offsets[k]+offsets[k+1])*.5
                if d<-.25:m=0
                elif d<.47:m=1
                elif d<1.8:m=2
                elif d<5.9:m=3 if (x>-61 or sin(x*.19+d*.79)>.17) else 4
                else: 
                    yn=cy(x)+side*(hw(x)+d)
                    urban=x>-21 and yn<0 or (x>44 and yn<cy(x)+24)
                    m=3 if urban else (5 if sin(x*.077+d*.17)+cos(d*.46+x*.16)>.70 else 4)
                inds.append(m)
        ob=mesh(("SOUTH" if side<0 else "NORTH")+" | connected bank relief",vs,face,c,[terrain_material],smooth=True)
        apply_float(ob,'shore_mask',shore);apply_float(ob,'grass_mask',lush);apply_float(ob,'traffic_mask',traffic);apply_float(ob,'rut_mask',ruts)
    # Bed physically continues across the river, visible at the shallows via transmission.
    b=[];f=[]
    for j in range(701):
        x=-410+j
        for k in range(7):
            a=k/6; y=lerp(edge(x,-1),edge(x,1),a);z=-.43-1.78*sin(pi*a)**.67
            b.append((x,y,z))
            if j and k:
                q=j*7+k;f.append((q-8,q-1,q,q-7))
    mesh("Continuous irregular riverbed",b,f,c,soils[:1],smooth=True)
def water():
    c=col("02 · Bian River | water, bank eddies and submerged bed")
    m,n,l,p=material("W01 | live silty canal, twin advected ripples",(.087,.105,.064),.22)
    p.inputs['IOR'].default_value=1.333
    p.inputs['Transmission Weight'].default_value=.17
    p.inputs['Specular IOR Level'].default_value=.56
    t=n.new('ShaderNodeTexCoord')
    timer=n.new('ShaderNodeValue')
    fc=timer.outputs[0].driver_add('default_value');fc.driver.expression='(frame-1)/24'
    normals=[]
    for j,(st,vel,scale,dist,amp) in enumerate([((.66,2.18,1),.24,1.04,.049,.47),((1.03,2.05,1),-.16,4.15,.012,.28)]):
        a=n.new('ShaderNodeVectorMath');a.operation='MULTIPLY';a.inputs[1].default_value=st;l.new(t.outputs['Object'],a.inputs[0])
        v=n.new('ShaderNodeMath');v.operation='MULTIPLY';v.inputs[1].default_value=vel;l.new(timer.outputs[0],v.inputs[0])
        xyz=n.new('ShaderNodeCombineXYZ');l.new(v.outputs[0],xyz.inputs['X'])
        add=n.new('ShaderNodeVectorMath');add.operation='ADD';l.new(a.outputs[0],add.inputs[0]);l.new(xyz.outputs[0],add.inputs[1])
        no=n.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=scale;no.inputs['Detail'].default_value=2 if j else 3
        no.inputs['Roughness'].default_value=.60;l.new(add.outputs[0],no.inputs['Vector'])
        bu=n.new('ShaderNodeBump');bu.inputs['Strength'].default_value=amp;bu.inputs['Distance'].default_value=dist;l.new(no.outputs['Fac'],bu.inputs['Height'])
        if normals:l.new(normals[-1],bu.inputs['Normal'])
        normals.append(bu.outputs['Normal'])
        if j:
            rr=n.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=.085;rr.inputs['To Max'].default_value=.26
            l.new(no.outputs['Fac'],rr.inputs[0]);l.new(rr.outputs[0],p.inputs['Roughness'])
    l.new(normals[-1],p.inputs['Normal'])
    tint=n.new('ShaderNodeTexNoise');tint.inputs['Scale'].default_value=.28;tint.inputs['Detail'].default_value=3
    l.new(t.outputs['Object'],tint.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.034,.043,.024,1)
    ramp.color_ramp.elements[1].color=(.115,.132,.084,1)
    l.new(tint.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs['Color'],p.inputs['Base Color'])
    vs=[];fs=[];w=25
    for j in range(935):
        x=-410+j*.75
        for k in range(w):
            q=k/(w-1);y=lerp(edge(x,-1)-1.14,edge(x,1)+1.14,q)
            z=.006*sin(x*.76+y*.40)+.008*cos(x*.33-y*.86)
            vs.append((x,y,z))
            if j and k:
                p0=j*w+k;fs.append((p0-w-1,p0-1,p0,p0-w))
    ob=mesh("Navigable continuous 3D water surface",vs,fs,c,[m],smooth=True)
    ob["waterline_m"]=0.;ob["motion"]="Two procedurally advected normal fields at 24 fps"
    # Eevee's optional planar probe; Cycles ignores it.
    try:
        data=bpy.data.lightprobes.new("Water mirror reference | Eevee",'PLANE')
        ref=bpy.data.objects.new(data.name,data);c.objects.link(ref);ref.location=(7,0,.045)
        ref.scale=(122,25,1);data.influence_distance=2
    except (RuntimeError,AttributeError,TypeError):pass

def plant_materials():
    bark=earth("V01 | split willow bark",(.137,.109,.069),(.036,.030,.018),.83,2.9,38,.025,(2.0,2.0,.32))
    twig=earth("V02 | flexible willow twig",(.145,.133,.065),(.045,.051,.024),.79,3.9,47,.010,(1.4,1.4,.35))
    greens=[]
    for i,(rgb,dk) in enumerate([((.183,.221,.071),(.052,.063,.019)),((.237,.280,.105),(.065,.094,.021)),((.128,.165,.044),(.028,.052,.013)),((.316,.287,.100),(.106,.114,.031)),((.145,.215,.096),(.040,.061,.026))]):
        ma=earth("V%02d | spring leaf"% (3+i),rgb,dk,.68,1.8,24,.005)
        ma.use_backface_culling=False
        greens.append(ma)
    return [bark,twig]+greens

def leaves(batch,origin,axis,rad,n,material_index):
    p=Vector(origin);A=Vector(axis).normalized()
    for k in range(n):
        pos=p+Vector((R.uniform(-rad,rad),R.uniform(-rad,rad),R.uniform(-rad*.7,rad*.7)))
        if (p-pos).length>rad*1.19:continue
        d=(A*.55+Vector((R.uniform(-1,1),R.uniform(-1,1),R.uniform(-1,1)))).normalized()
        u=d.cross(Vector((0,0,1))).normalized();u.rotate(Vector((1,.2,.2)).rotation_difference(Vector((.95,.2,.3))))
        le=R.uniform(.065,.21);wi=le*R.uniform(.13,.24);q=pos+d*le
        mid=pos+d*le*.52;cup=Vector((0,0,wi*.3))
        batch.add([pos,mid+u*wi,q,mid-u*wi,mid+cup],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],material_index+R.randrange(0,3))

def willow(x,y,scale,key,mats,willow=True):
    c=col("03 · Early spring willows and floodplain vegetation")
    z=bank_z(x,y)-.08
    trunk=Batch();twig=Batch();fol=Batch();field=random.Random(key)
    h=scale*field.uniform(4.4,6.6);lean=scale*field.uniform(.18,.7)
    a=field.uniform(-pi,pi);base=Vector((x,y,z))
    pts=[base+Vector((lean*cos(a)*pow(j/6,1.5),lean*sin(a)*pow(j/6,1.3),h*j/6)) for j in range(7)]
    rr=field.uniform(.21,.34)*scale
    trunk.tube(pts,[rr*(1-j/6)**.70+.028 for j in range(7)],0,11)
    for k in range(6):
        aa=k*pi/3+field.uniform(-.25,.25)
        f=base+Vector((.53*scale*cos(aa),.53*scale*sin(aa),.033))
        trunk.tube([base+Vector((0,0,.27*scale)),lerp(base,f,.64)+Vector((0,0,.09)),f],[rr*.47,rr*.29,.018],0,7)
    for k in range(field.randrange(9,14)):
        th=field.uniform(0,pi*2);level=field.randrange(2,6)
        root=pts[level];rad=field.uniform(1.25,2.95)*scale*(1.07 if willow else .84)
        gain=(.28+(6-level)*.17)*h*field.uniform(.56,1.05)
        bv=Vector((cos(th),sin(th),0))
        elbow=root+bv*rad*.44+Vector((0,0,gain*.62))
        tip=root+bv*rad+Vector((0,0,gain*.92))
        trunk.tube([root,elbow,tip],[rr*.43*(1.2-level*.10),rr*.18,.017*scale],0,8)
        for q in range(field.randrange(7,12)):
            kf=(q+2)/13;tail=lerp(elbow,tip,kf)
            th2=th+field.uniform(-1.32,1.32);rv=field.uniform(.27,.91)*scale
            add=Vector((cos(th2)*rv,sin(th2)*rv,field.uniform(.22,.87)*scale))
            crest=tail+add*.64
            strand=field.uniform(.46,2.04)*scale if willow else field.uniform(.18,.67)*scale
            fall=tail+add-Vector((0,0,strand))
            twig.tube([tail,crest,tail+add*.90-Vector((0,0,strand*.35)),fall],[.018*scale,.013*scale,.008*scale,.003],1,5)
            for n0 in range(2,7):
                center=lerp(crest,fall,n0/7)
                leaves(fol,center,fall-crest,.29*scale,field.randrange(8,16) if scale>.8 else 8,2+field.randrange(0,3))
    trunk.out("Willow %02d | age-cracked trunk and buttresses"%key,c,mats,True)
    twig.out("Willow %02d | branchlets in space"%key,c,mats,True)
    obj=fol.out("Willow %02d | individual 3D spring leaves"%key,c,mats,True)
    if obj and abs(x)<70:
        b=obj.shape_key_add(name="Rest")
        adv=obj.shape_key_add(name="Modest gust | only leaf canopy")
        for v in adv.data:
            fall=(v.co.z-z)/max(.01,h)
            softness=max(0,fall-.40)*.28
            v.co.x+=softness*(.9+.28*sin(v.co.y*2))
            v.co.y+=softness*.33*cos(v.co.x)
        d=adv.driver_add("value").driver;d.expression=".52+.33*sin(frame*.036+%s)+.13*sin(frame*.083)"%(key*.55)

def green():
    mats=plant_materials();c=col("03 · Early spring willows and floodplain vegetation")
    fixed=[(-106,-15,.95),(-98,-6.5,1.00),(-87,-16,1.17),(-78,14,1.13),(-67,-17,.85),(-56,12,1.02),(-44,-14,1.19),(-29,13,.99),(-18,-14,1.03),(-8,13,.83),(7,-14,.95),(17,13,1.11),(30,-13,1.07),(40,21,1.12),(57,25,.94),(75,39,.98),(86,55,1.14),(100,65,1.06)]
    for k,(x,y,sc) in enumerate(fixed):
        if abs(y-cy(x))>hw(x)+.8:willow(x,y,sc,k,mats)
    for i in range(24):
        x=R.uniform(-145,132);s=R.choice((-1,1));y=edge(x,s)+s*R.uniform(21,62)
        if s==-1 and x>-53 and y>-50:continue
        willow(x,y,R.uniform(.62,1.25),30+i,mats,R.random()>.33)
    # Reed banks: genuine blades with seed heads, sparse at trading berths.
    blades=Batch();heads=Batch()
    for j in range(925):
        x=R.uniform(-129,114);s=R.choice((-1,1));p=sin(x*.43+s)+.6*cos(x*.81+.5*s)
        if p<-.12 or abs(x)<5 or (x>-51 and x<18 and p<.44):continue
        y=edge(x,s)+s*R.uniform(.37,2.5);z=bank_z(x,y)-.02
        for k in range(R.randrange(3,9)):
            theta=R.uniform(0,2*pi);h=R.uniform(.25,1.36);r=R.uniform(.03,.22)
            q=Vector((x+r*cos(theta),y+r*sin(theta),z));d=Vector((cos(theta),sin(theta),0))
            w=Vector((-d.y,d.x,0));wid=R.uniform(.010,.028);tip=q+d*R.uniform(.19,.46)+Vector((0,0,h));mid=lerp(q,tip,.62)+Vector((0,0,.10*h))
            blades.add([q-w*wid*.7,q+w*wid*.7,mid+w*wid,tip,mid-w*wid],[(0,1,2,4),(4,2,3)],R.randrange(2,7))
            if h>1.10 and R.random()<.6:
                v=tip+Vector((d.x*.05,d.y*.05,.13))
                heads.tube([q,mid,tip],[.009,.007,.004],1,5)
                heads.tube([tip,lerp(tip,v,.53),v],[.017,.023,.006],5,6)
    for j in range(4850):
        x=R.uniform(-144,127);s=R.choice((-1,1));d=R.uniform(1.5,23)
        y=edge(x,s)+s*d
        if road_at(x,y)[0]>.36 or (x>-56 and d>3.5 and R.random()<.79):continue
        q=Vector((x,y,bank_z(x,y)+jitter(x,y,.062)-.025))
        for k in range(R.randrange(3,6)):
            a=R.uniform(0,2*pi);le=R.uniform(.055,.25); b=Vector((cos(a),sin(a),0))
            m=q+b*R.uniform(.03,.13)+Vector((0,0,le));w=Vector((-b.y,b.x,0))*R.uniform(.008,.028)
            blades.add([q-w*.5,q+w*.5,lerp(q,m,.5)+w,m,lerp(q,m,.5)-w],[(0,1,2,4),(4,2,3)],2+R.randrange(0,5))
    blades.out("Grasses | varied 3D leaf blades with natural gaps",c,mats,True)
    heads.out("Sedge stems and seed panicles",c,mats,True)

def build():
    land();water();green()
