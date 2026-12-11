"""Live renderer using upstream SVG geometry and all three upstream GLSL shaders."""
import ast
import hashlib
import json
import math
import re
from pathlib import Path

import moderngl
import numpy as np
from PIL import Image
from svg_layers import prepare_layers
from detail import transforms

ROOT = Path(__file__).resolve().parent
SIZE = (960, 540)
VERTEX = '''#version 330
in vec2 corner; out vec2 uv;
uniform float camera_zoom;
uniform vec2 camera_pan;
void main(){uv=(corner*.5-camera_pan)/camera_zoom+.5; gl_Position=vec4(corner.x,-corner.y,0,1);}
'''
DETAIL_GLSL='''
uniform sampler2D detail_layer;
uniform vec4 detail_bounds;
uniform int detail_ready;
vec4 sample_detail(sampler2D base,vec2 p){
  vec2 q=(p-detail_bounds.xy)/max(detail_bounds.zw,vec2(0.000001));
  if(detail_ready==1 && all(greaterThanEqual(q,vec2(0.))) && all(lessThanEqual(q,vec2(1.))))
    return texture(detail_layer,q);
  return texture(base,p);
}
'''
SHADERS = ['animation_background.glsl', 'animation_layer.glsl', 'animation_sparks.glsl']

def metadata(project):
    tree = ast.parse((project / 'animate.py').read_text(encoding='utf-8'))
    result = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in {'CENTERS', 'ROTATION', 'FLOW'}:
                    result[target.id] = ast.literal_eval(node.value)
    centers = np.asarray(result['CENTERS'], dtype='f4')
    if centers.ndim != 2 or centers.shape[1] != 3 or not 1 <= len(centers) <= 32:
        raise ValueError('CENTERS must have 1 to 32 (x,y,r) entries')
    if not np.isfinite(centers).all() or (centers[:, 2] <= 0).any():
        raise ValueError('CENTERS must be finite with positive radii')
    result['CENTERS'] = centers
    return result

def prepare(project):
    meta = metadata(project)
    samples = sorted((project / 'samples').glob('*.svg'))
    if not samples:
        raise FileNotFoundError(f'No SVG in {project}')
    source = project / 'outputs' / samples[0].name
    if not source.exists():
        source = samples[0]
    digest = hashlib.sha256(source.read_bytes() + meta['CENTERS'].tobytes() + b'960-v1').hexdigest()[:20]
    cache = ROOT / '.cache' / digest
    count = len(meta['CENTERS']) + 3
    if (cache / 'ready.json').exists():
        viewbox = json.loads((cache / 'ready.json').read_text())
        images = [Image.open(cache / f'{i}.png').convert('RGBA') for i in range(count)]
    else:
        viewbox, images = prepare_layers(source, meta['CENTERS'], SIZE[0])
        cache.mkdir(parents=True, exist_ok=True)
        for i, im in enumerate(images):
            im.save(cache / f'{i}.png')
        (cache / 'ready.json').write_text(json.dumps(viewbox))
    return project, meta, viewbox, images

def set_uniform(program, name, value):
    if name in program:
        program[name].value = value

class Scene:
    def __init__(self, ctx, prepared):
        self.ctx = ctx
        self.project, self.meta, self.viewbox, images = prepared
        self.textures = []
        self.programs = []
        self.quads = []
        self.details = {}
        self.alive = True
        self.vbo = ctx.buffer(np.array([[-1,-1],[1,-1],[-1,1],[-1,1],[1,-1],[1,1]], dtype='f4').tobytes())
        try:
            for im in images:
                tx = ctx.texture(im.size, 4, im.tobytes())
                tx.filter = (moderngl.LINEAR, moderngl.LINEAR)
                tx.repeat_x = tx.repeat_y = False
                self.textures.append(tx)
            self.reload()
        except Exception:
            self.release()
            raise

    def reload(self):
        programs, quads = [], []
        try:
            for name in SHADERS:
                fragment=(self.project/name).read_text(encoding='utf-8')
                if name=='animation_layer.glsl':
                    fragment=re.sub(r'texture\s*\(\s*layer\s*,', 'sample_detail(layer,',fragment)
                    first,rest=fragment.split('\n',1)
                    fragment=first+'\n'+DETAIL_GLSL+rest
                program = self.ctx.program(vertex_shader=VERTEX, fragment_shader=fragment)
                programs.append(program)
                quads.append(self.ctx.vertex_array(program, [(self.vbo, '2f', 'corner')]))
            positions = np.zeros((32,2), dtype='f4')
            radii = np.zeros(32, dtype='f4')
            centers = self.meta['CENTERS']
            positions[:len(centers)] = centers[:,:2] / self.viewbox
            radii[:len(centers)] = centers[:,2] * 960 / self.viewbox[0]
            if 'centers' in programs[2]:
                programs[2]['centers'].write(positions.tobytes())
            if 'radii' in programs[2]:
                programs[2]['radii'].write(radii.tobytes())
            set_uniform(programs[2], 'body_count', len(centers))
            set_uniform(programs[0], 'neb', 0)
            set_uniform(programs[1], 'layer', 1)
            set_uniform(programs[1], 'detail_layer', 2)
        except Exception:
            for resource in quads + programs:
                resource.release()
            raise
        for resource in self.quads + self.programs:
            resource.release()
        self.programs, self.quads = programs, quads

    def install_details(self,patches):
        prepared={}
        try:
            for index,(bounds,im) in patches.items():
                tx=self.ctx.texture(im.size,4,im.tobytes())
                tx.filter=(moderngl.LINEAR,moderngl.LINEAR)
                tx.repeat_x=tx.repeat_y=False
                prepared[index]=(bounds,tx)
        except Exception:
            for _,tx in prepared.values(): tx.release()
            raise
        self.clear_details()
        self.details=prepared

    def clear_details(self):
        for _,tx in self.details.values(): tx.release()
        self.details={}

    def render(self, fbo, phase, state, camera=(1.,(0.,0.))):
        fbo.use()
        self.ctx.viewport = (0, 0, *fbo.size)
        self.ctx.scissor=None
        fbo.clear(8/255,13/255,14/255,1.)
        z,pan=camera
        for program in self.programs:
            set_uniform(program,'camera_zoom',float(z))
            set_uniform(program,'camera_pan',tuple(float(v) for v in pan))
        w,h=fbo.size
        left=max(0,math.floor((.5+pan[0]-.5*z)*w))
        top=max(0,math.floor((.5+pan[1]-.5*z)*h))
        right=min(w,math.ceil((.5+pan[0]+.5*z)*w))
        bottom=min(h,math.ceil((.5+pan[1]+.5*z)*h))
        if right<=left or bottom<=top: return
        self.ctx.scissor=(left,h-bottom,right-left,bottom-top)
        bg, layer, sparks = self.programs
        self.ctx.disable(moderngl.BLEND)
        self.textures[0].use(0)
        set_uniform(bg, 'phase', phase)
        set_uniform(bg, 'flow_amount', float(self.meta.get('FLOW', 1)) * state['flow'])
        self.quads[0].render()
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        set_uniform(layer, 'phase', phase)
        def draw(index, center, angle, alpha, zoom, shine):
            tx=self.textures[index]
            tx.use(1)
            if index in self.details:
                bounds,detail=self.details[index]
                detail.use(2)
                set_uniform(layer,'detail_ready',1)
                set_uniform(layer,'detail_bounds',bounds)
            else:
                tx.use(2)
                set_uniform(layer,'detail_ready',0)
                set_uniform(layer,'detail_bounds',(0.,0.,1.,1.))
            for name, value in [('center',center), ('angle',angle), ('alpha',alpha), ('zoom',zoom), ('shine',shine)]:
                set_uniform(layer, name, value)
            self.quads[1].render()
        poses=transforms(self.meta,self.viewbox,phase,state)
        draw(1,*poses[0])
        for index,pose in enumerate(poses[2:],3): draw(index,*pose)
        draw(2,*poses[1])
        self.ctx.blend_func = moderngl.ONE, moderngl.ONE
        set_uniform(sparks, 'phase', phase + state['energy']*.12)
        self.quads[2].render()
        self.ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        self.ctx.scissor=None

    def release(self):
        self.alive=False
        self.clear_details()
        for resource in self.quads + self.programs + self.textures + [self.vbo]:
            resource.release()
