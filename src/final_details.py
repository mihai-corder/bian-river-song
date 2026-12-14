"""Final close-range weathering, two practical lamps and unoccupied shop life."""
import bpy, random
from math import pi,sin,cos
from mathutils import Vector
from common import col,Batch,earth,bank_z,edge,material
R=random.Random(2411)

def lamp(x,y,z,beam_height,group,mats):
    b=Batch()
    # Quiet linen/paper lantern. Small, unpainted and sheltered.
    vs=[];fs=[];V=10
    for h,r in [(-.195,.127),(-.146,.168),(.139,.154),(.187,.126)]:
        for k in range(V):
            a=k*2*pi/V;vs.append((x+r*cos(a),y+r*sin(a),z+h))
    for j in range(3):
        for k in range(V):
            m=(k+1)%V;u=j*V;fs.append((u+k,u+m,u+V+m,u+V+k))
    b.add(vs,fs,2)
    for h,r in [(-.195,.127),(-.146,.168),(.139,.154),(.187,.126)]:
        ps=[(x+r*cos(k*pi/8),y+r*sin(k*pi/8),z+h) for k in range(17)]
        b.tube(ps,[.012]*len(ps),0,6,False)
    for k in range(8):
        a=k*pi/4
        b.tube([(x+r*cos(a),y+r*sin(a),z+h) for h,r in [(-.195,.127),(-.146,.168),(.139,.154),(.187,.126)]],[.008]*4,0,5)
    b.tube([(x,y,z+.181),(x+.018,y+.014,beam_height)],[.006,.005],1,6)
    b.tube([(x-.22,y-.12,beam_height),(x+.22,y+.12,beam_height)],[.023,.028],0,6)
    b.tube([(x,y,z-.18),(x+.014,y-.010,z-.292)],[.009,.007],1,6)
    b.out("Small hanging lamp | linen, cane and wick",group,mats,True)
    d=bpy.data.lights.new("Warm wick bounce | near-field only",'POINT')
    d.color=(1,.55,.26);d.energy=7.5;d.shadow_soft_size=.12
    o=bpy.data.objects.new(d.name,d);group.objects.link(o);o.location=(x,y+.04,z-.226)
    o.data.energy=11.0;o.data.keyframe_insert('energy',frame=1)
    o.data.energy=14.0;o.data.keyframe_insert('energy',frame=537)
    o.data.energy=12.8;o.data.keyframe_insert('energy',frame=1470)

def build():
    group=col("06 · Fine weathering and two sheltered oil lamps")
    stick=earth("J01 | split hoop and old kiosk wood",(.141,.083,.037),(.049,.027,.013),.82,4.0,68,.014)
    cord=earth("J02 | darkened twisted hemp",(.118,.084,.043),(.036,.027,.012),.88,6.7,94,.010)
    white,n,l,p=material("J03 | lamp shade unbleached oiled paper",(.491,.294,.113),.67)
    p.inputs['Emission Color'].default_value=(.68,.238,.051,1)
    p.inputs['Emission Strength'].default_value=.62
    p.inputs['Subsurface Weight'].default_value=.05
    lamp(45.35,-17.57,2.68,3.55,group,[stick,cord,white])
    lamp(37.15,-17.77,2.52,3.37,group,[stick,cord,white])
    mats=[
      earth("J04 | dry curled leaves and husks",(.184,.122,.052),(.073,.042,.015),.85,5.1,58,.009),
      earth("J05 | embedded roof sherd",(.233,.109,.062),(.072,.037,.027),.84,7.5,51,.009),
      earth("J06 | discarded grey cobble",(.189,.175,.139),(.069,.064,.049),.84,9,61,.012)
    ]
    b=Batch()
    for ox,oy,rr,ct in [(33.7,-20.35,.65,52),(39.2,-20.31,.58,54),(45.7,-20.8,.75,71),(47.3,-21.59,.79,68),(51.9,-24.8,.86,44),(-89,-17.93,1.3,98),(-51,edge(-51,1)+2.57,1.7,99)]:
        for k in range(ct):
            x=ox+R.uniform(-rr,rr);y=oy+R.uniform(-rr*.47,rr*.47);z=bank_z(x,y)+R.uniform(.014,.040)
            a=R.uniform(0,2*pi);u=Vector((cos(a),sin(a),0));v=Vector((-sin(a),cos(a),0));P=Vector((x,y,z))
            if k%6:
                le=R.uniform(.019,.098);w=le*R.uniform(.16,.40);h=R.uniform(.006,.022)
                b.add([P,P+u*.36*le+v*w+Vector((0,0,h*.61)),P+u*le+Vector((0,0,h*.77)),P+u*.63*le-v*w*.81,P+u*.49*le+Vector((0,0,h))],
                    [(0,1,4),(4,1,2),(4,2,3),(4,3,0)],0)
            elif k%5:
                s=R.uniform(.023,.064)
                b.add([P-u*s,P-v*s*.43,P+u*s*.67,P+v*s*.51,P+Vector((0,0,s*.42))],
                    [(0,1,4),(1,2,4),(2,3,4),(3,0,4)],R.choice([1,2]))
    b.out("Lived-in street edge | dry leaves, pottery fragments and grit",group,mats,True)
