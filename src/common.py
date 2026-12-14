"""Shared coordinate system and lightweight batch mesh and shader helpers."""
import bpy, math
from mathutils import Vector
from math import sin,cos,pi

def cy(x):
    return 3.1*sin(x/37)+max(0,x-26)**2*.009
def hw(x):
    return 10.2+1.2*sin(x/26)**2
def edge(x,s):
    return cy(x)+s*(hw(x)+.32*sin(x*.19)+.23*sin(x*.61))
def bank_z(x,y):
    d=abs(y-cy(x))-hw(x)
    f=min(1,max(0,(d+.30)/2.3))
    z=-.48+1.42*(f*f*(3-2*f))
    om=min(1,max(0,(d-1.8)/10))
    h=om*(.075*sin(x*.263+y*.13)+.086*sin(x*.091-y*.159)+.046*cos(x*.405+y*.398))
    if x<-62 and d>5:
        h+=sin((x+73)*.055)*-min(1.0, (d-5)*.092)+.13*sin(y*.096+x*.059)
    return z+h

def col(name):
    c=bpy.data.collections.get(name)
    if c is None:
        c=bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c

def mesh(name, vs, fs, coll, mats, inds=None, smooth=False):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    ob=bpy.data.objects.new(name,me);coll.objects.link(ob)
    for ma in mats: me.materials.append(ma)
    if inds is not None and len(inds):me.polygons.foreach_set('material_index',inds)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return ob

class Batch:
    def __init__(self):
        self.v=[];self.f=[];self.i=[]
    def add(self, vs, fs, ind=0):
        off=len(self.v); self.v.extend(vs);self.f.extend(tuple(off+j for j in f) for f in fs)
        self.i.extend([ind]*len(fs))
    def box(self,p,sz,i=0,angle=0):
        c,s=cos(angle),sin(angle);a,b,d=[k*.5 for k in sz]
        self.add([(p[0]+c*x-s*y,p[1]+s*x+c*y,p[2]+z) for x,y,z in ((-a,-b,-d),(a,-b,-d),(a,b,-d),(-a,b,-d),(-a,-b,d),(a,-b,d),(a,b,d),(-a,b,d))],
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],i)
    def tube(self,pts,rads,i=0,n=8,cap=True):
        P=[Vector(p) for p in pts]
        if len(P)<2:return
        vs=[];fs=[]
        for j,(p,r) in enumerate(zip(P,rads)):
            d=P[min(j+1,len(P)-1)]-P[max(j-1,0)]
            if d.length<1e-5:d=Vector((0,0,1))
            d.normalize();ref=Vector((0,0,1)) if abs(d.z)<.85 else Vector((0,1,0))
            a=d.cross(ref).normalized();b=d.cross(a).normalized()
            for k in range(n):
                th=2*pi*k/n;vs.append(p+r*(a*cos(th)+b*sin(th)))
        for j in range(len(P)-1):
            for k in range(n):
                nxt=(k+1)%n;u=j*n;fs.append((u+k,u+nxt,u+n+nxt,u+n+k))
        if cap:fs.extend((tuple(range(n-1,-1,-1)),tuple((len(P)-1)*n+k for k in range(n))))
        self.add(vs,fs,i)
    def out(self,name,coll,mats,smooth=False):
        if self.f:return mesh(name,self.v,self.f,coll,mats,self.i,smooth)

def material(name,base,rough=.65):
    m=bpy.data.materials.new(name);m.diffuse_color=(*base,1);m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*base,1);p.inputs['Roughness'].default_value=rough
    return m,n,l,p
def earth(name,base,dark,rough=.82,macro=1.7,grit=46,bump=.02,stretch=(1,1,1)):
    m,n,l,p=material(name,base,rough)
    t=n.new('ShaderNodeTexCoord');v=n.new('ShaderNodeVectorMath');v.operation='MULTIPLY'
    v.inputs[1].default_value=stretch;l.new(t.outputs['Object'],v.inputs[0])
    a=n.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=macro
    a.inputs['Detail'].default_value=4.;a.inputs['Roughness'].default_value=.72
    l.new(v.outputs['Vector'],a.inputs['Vector'])
    r=n.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position=.22;r.color_ramp.elements[0].color=(*dark,1)
    r.color_ramp.elements[1].position=.77;r.color_ramp.elements[1].color=(*base,1)
    l.new(a.outputs['Fac'],r.inputs['Fac']);l.new(r.outputs['Color'],p.inputs['Base Color'])
    g=n.new('ShaderNodeTexNoise');g.inputs['Scale'].default_value=grit
    g.inputs['Detail'].default_value=2.2;l.new(v.outputs['Vector'],g.inputs['Vector'])
    b=n.new('ShaderNodeBump');b.inputs['Distance'].default_value=bump;b.inputs['Strength'].default_value=.42
    l.new(g.outputs['Fac'],b.inputs['Height']);l.new(b.outputs['Normal'],p.inputs['Normal'])
    rr=n.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=max(.05,rough-.14);rr.inputs['To Max'].default_value=min(1.,rough+.10)
    l.new(g.outputs['Fac'],rr.inputs['Value']);l.new(rr.outputs[0],p.inputs['Roughness'])
    return m
