"""Continuous terrain, moisture and traffic masks sampled on real terrain."""
from common import earth

def layer(m,attr,control):
    n=m.node_tree.nodes;l=m.node_tree.links
    a=n.new('ShaderNodeAttribute');a.attribute_name=attr
    ramp=n.new('ShaderNodeValToRGB');rm=ramp.color_ramp
    rm.elements.remove(rm.elements[-1])
    for i,(at,v) in enumerate(control):
        el=rm.elements[0] if i==0 else rm.elements.new(at);el.position=at;el.color=(*v,1)
    l.new(a.outputs['Fac'],ramp.inputs['Fac'])
    return ramp.outputs['Color']

def masked_ground():
    m=earth("E08 | Continuous wet bank, packed loess and alluvial meadow",(.301,.236,.144),(.096,.077,.045),.84,1.65,57,.026)
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    base=p.inputs['Base Color'].links[0].from_socket
    s=layer(m,'shore_mask',[(0,(.15,.20,.14)),(.055,(.53,.48,.33)),(.122,(.89,.84,.71)),(.32,(.93,.94,.85)),(.63,(.79,.82,.71)),(1,(.81,.85,.73))])
    x=n.new('ShaderNodeMixRGB');x.blend_type='MULTIPLY';x.inputs[0].default_value=.88;l.new(base,x.inputs[1]);l.new(s,x.inputs[2])
    f=n.new('ShaderNodeAttribute');f.attribute_name='grass_mask'
    t=n.new('ShaderNodeTexCoord')
    q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=.82;q.inputs['Detail'].default_value=5
    l.new(t.outputs['Object'],q.inputs['Vector'])
    mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';l.new(f.outputs['Fac'],mul.inputs[0]);l.new(q.outputs['Fac'],mul.inputs[1])
    rg=n.new('ShaderNodeMapRange');rg.clamp=True;rg.inputs['From Min'].default_value=.17;rg.inputs['From Max'].default_value=.70
    l.new(mul.outputs[0],rg.inputs[0])
    m2=n.new('ShaderNodeMixRGB');m2.blend_type='MULTIPLY';l.new(rg.outputs[0],m2.inputs[0]);l.new(x.outputs[0],m2.inputs[1]);m2.inputs[2].default_value=(.39,.61,.27,1)
    road=n.new('ShaderNodeAttribute');road.attribute_name='traffic_mask'
    warm=n.new('ShaderNodeMixRGB');warm.blend_type='MIX';l.new(road.outputs['Fac'],warm.inputs[0]);l.new(m2.outputs[0],warm.inputs[1]);l.new(base,warm.inputs[2])
    rt=n.new('ShaderNodeAttribute');rt.attribute_name='rut_mask'
    gr=n.new('ShaderNodeMath');gr.operation='MULTIPLY';l.new(q.outputs['Fac'],gr.inputs[0]);l.new(rt.outputs['Fac'],gr.inputs[1])
    ruts=n.new('ShaderNodeMixRGB');ruts.blend_type='MULTIPLY';l.new(gr.outputs[0],ruts.inputs[0]);l.new(warm.outputs[0],ruts.inputs[1]);ruts.inputs[2].default_value=(.50,.46,.39,1)
    l.new(ruts.outputs[0],p.inputs['Base Color'])
    return m

def apply_float(ob,name,vals):
    a=ob.data.attributes.new(name=name,type='FLOAT',domain='POINT')
    a.data.foreach_set('value',vals)
