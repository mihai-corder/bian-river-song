"""Subtle field microtopography and props for the countryside establishing shot."""
import math,random
from math import sin,cos,pi
from mathutils import Vector
from common import col,Batch,earth,bank_z,edge
R=random.Random(91512)

def build():
    c=col("05 · Countryside | worked earth and habitation")
    soil=[earth("F01 | freshly turned loess",(.183,.122,.074),(.059,.040,.023),.91,1.5,72,.022),
          earth("F02 | drier furrow lip",(.215,.157,.093),(.077,.058,.025),.93,2.05,69,.024)]
    b=Batch();leaf=Batch()
    greens=[earth("F03 | new plants",(.139,.171,.055),(.037,.055,.015),.83,2.69,64,.010),
            earth("F04 | straw and reeds",(.235,.183,.082),(.101,.074,.027),.88,3.16,71,.010)]
    # Hand-worked belts with inconsistent lengths, widths and height, not a patterned plough grid.
    for j, (x0,y0,L,w) in enumerate([(-125.7,-34.55,18.7,5.80),(-99.7,-36.81,16.5,5.32),(-72.2,-40.9,15.04,4.67),(-119.9,20.2,16.73,4.48),(-90.2,27.8,13.29,4.78)]):
        rows=max(5,int(w/.38))
        for i in range(rows):
            yr=y0+i*.375+R.uniform(-.04,.04)
            x=x0+R.uniform(-.8,.8)
            le=L-R.uniform(.25,2.78)
            n=int(le/.29);v=[];f=[]
            for k in range(n+1):
                xx=x+le*k/n
                yy=yr+.13*sin(xx*.19+j)+.10*(k/n)**2+.027*sin(xx*1.8+i)
                h=(.055+R.uniform(0,.044))*min(k/4,(n-k)/4,1)
                for off,fac in [(-.21,-.10),(-.11,.68),(.014,1),(.13,.61),(.22,-.04)]:
                    y=yy+off
                    v.append((xx,y,bank_z(xx,y)+h*fac))
                if k and k%4 and R.random()>.52:
                    for ll in range(R.randrange(3,7)):
                        theta=R.uniform(0,2*pi)
                        B=Vector((xx+R.uniform(-.11,.11),yy+R.uniform(-.047,.047),bank_z(xx,yy)+h*.59))
                        T=B+Vector((.13*cos(theta),.13*sin(theta),R.uniform(.08,.19)))
                        W=Vector((-.009*sin(theta),.009*cos(theta),0))
                        pt=B.lerp(T,.56)+Vector((0,0,.027))
                        leaf.add([B-W,B+W,pt+W,T,pt-W],[(0,1,2,4),(4,2,3)],0)
                if k:
                    for q in range(4):
                        v0=(k-1)*5+q;f.append((v0,v0+5,v0+6,v0+1))
            b.add(v,f,i%4==0)
    b.out("Hand cultivated plots | varied planted ridges, not flat patterns",c,soil,True)
    leaf.out("Fresh shoots emerging through worked earth",c,greens,True)

    wood=earth("F05 | lopped split fence wood",(.149,.101,.058),(.048,.031,.016),.80,3.1,55,.021,(1.7,1.7,.35))
    lash=earth("F06 | twig and straw rope",(.248,.190,.081),(.054,.048,.019),.85,6.6,66,.019)
    F=Batch()
    for x,y,length,theta in [(-114.8,-34.6,14.0,.07),(-98.4,-31.75,9.0,-.20),(-70.5,-38.16,12.31,.07),(-103,20.45,9.47,.24)]:
        seq=[]
        for i in range(max(6,int(length/1.1))):
            a=i*1.15+R.uniform(-.16,.16)
            xx=x+a*cos(theta);yy=y+a*sin(theta);z=bank_z(xx,yy)-.13
            v=Vector((xx,yy,z));d=v+Vector((R.uniform(-.098,.12),R.uniform(-.09,.085),R.uniform(.77,1.02)))
            F.tube([v,v.lerp(d,.70),d],[.051,.045,.028],0,7);seq.append((v,d))
        for i in range(len(seq)-1):
            if i%9==7:continue
            (a,b),(d,e)=seq[i:i+2]
            for u in [.34,.72]:
                p=a.lerp(b,u);q=d.lerp(e,u)+Vector((0,0,.055*sin(i)))
                M=p.lerp(q,.53)+Vector((0,0,-.037-R.random()*.057))
                F.tube([p,M,q],[.023,.022,.017],0,6)
                ring=[q+Vector((.063*cos(k*pi/7),.063*sin(k*pi/7),.014*(k/7-1))) for k in range(15)]
                F.tube(ring,[.0055]*len(ring),1,5,False)
    F.out("Short splitwood paddock and wattled ties",c,[wood,lash],True)

    straw=Batch()
    for x,y,s in [(-108.2,-24.9,.86),(-83.3,-31.7,.72),(-96,11.55,.63),(-64.72,-24.68,.95)]:
        if abs(y)<abs(edge(x,-1))+.68:continue
        G=Vector((x,y,bank_z(x,y)))
        angle=R.uniform(0,pi*2);D=Vector((cos(angle),sin(angle),.22));colr=1
        for k in range(46):
            offset=Vector((R.uniform(-.10,.10)*s,R.uniform(-.10,.10)*s,R.uniform(.05,.29)*s))
            end1=G+offset+D*R.uniform(.21,.38)*s
            end2=G+offset-D*R.uniform(.22,.37)*s
            straw.tube([end1,G+offset+Vector((0,0,-.022)),end2],[.004,.006,.003],colr,4,False)
    straw.out("Recently cut and bundled reeds",c,greens,True)
