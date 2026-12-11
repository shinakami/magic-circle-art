"""Bounded, asynchronous SVG detail patches in source coordinates."""
from functools import lru_cache
import math
import numpy as np
from svg_layers import split_layers, raster_svg

DETAIL_BUDGET=96*1024*1024
MAX_SIDE=2560

def source_svg(project):
    sample=next(iter(sorted((project/'samples').glob('*.svg'))))
    output=project/'outputs'/sample.name
    return output if output.exists() else sample

@lru_cache(maxsize=2)
def document(path,stamp,centers):
    return split_layers(path,centers)

def transforms(meta,viewbox,phase,state):
    result=[((.5,.5),0.,.92,1.,.6),((.5,.5),0.,1.,1.,0.)]
    for i,(cx,cy,r) in enumerate(meta['CENTERS']):
        angle=float(meta.get('ROTATION',.16))*state['rotation']*math.sin(phase+i*.65)+.025*math.sin(2*phase+i)
        angle+=state.get('spin',0.)*(1 if i%2==0 else -.7)
        zoom=1+(.012+state['bloom']*.025)*math.sin(phase+i*.8)+state['energy']*.055
        result.append(((float(cx/viewbox[0]),float(cy/viewbox[1])),angle,
                       min(1.,.91+.07*math.sin(phase+i)+state['energy']*.1),zoom,
                       min(3.,state['shine']+state['energy']*1.1)))
    return result

def region_requests(meta,viewbox,phase,state,camera,size,padding=0.):
    zoom,pan=camera
    corners=(np.array([[0,0],[1,0],[0,1],[1,1]],dtype=float)-.5-pan)/zoom+.5
    density=np.array(size)*zoom
    result={}
    for index,(center,angle,alpha,scale,shine) in enumerate(transforms(meta,viewbox,phase,state),1):
        center=np.array(center)
        p=(corners-center)*[1600,900]
        rot=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]])
        t=center+(p@rot.T)/scale/[1600,900]
        lo=t.min(axis=0); hi=t.max(axis=0)
        margin=(hi-lo)*padding+12/density
        lo-=margin; hi+=margin
        if index>=3:
            cx,cy,r=meta['CENTERS'][index-3]
            # All geometry assigned by the original partitioner fits within 2r.
            lo=np.maximum(lo,[(cx-2*r)/viewbox[0],(cy-2*r)/viewbox[1]])
            hi=np.minimum(hi,[(cx+2*r)/viewbox[0],(cy+2*r)/viewbox[1]])
        lo=np.maximum(lo,0); hi=np.minimum(hi,1)
        if np.any(hi<=lo): continue
        extent=hi-lo
        pixels=np.maximum(8,np.ceil(extent*density*scale*1.15)).astype(int)
        factor=min(1.,MAX_SIDE/max(pixels))
        pixels=np.maximum(8,(pixels*factor).astype(int))
        result[index]=(tuple(lo)+tuple(extent),tuple(pixels))
    total=sum(w*h*4 for _,(w,h) in result.values())
    factor=min(1.,math.sqrt(DETAIL_BUDGET/max(1,total)))
    return {i:(bounds,tuple(max(8,int(v*factor)) for v in size)) for i,(bounds,size) in result.items()}

def build_patches(project,centers,requests):
    source=source_svg(project)
    viewbox,layers=document(source,source.stat().st_mtime_ns,tuple(tuple(float(v) for v in c) for c in centers))
    patches={}
    for index,(bounds,size) in requests.items():
        x,y,w,h=bounds
        im=raster_svg(layers[index],size,(x*viewbox[0],y*viewbox[1],w*viewbox[0],h*viewbox[1]))
        patches[index]=(bounds,im)
    return patches

def patches_cover(patches,requests):
    for index,(bounds,size) in requests.items():
        if index not in patches: return False
        old,texture=patches[index]
        x,y,w,h=bounds; ox,oy,ow,oh=old
        # Allow a small fringe to use the baseline while the next patch prepares.
        if x<ox-.02*w or y<oy-.02*h or x+w>ox+ow+.02*w or y+h>oy+oh+.02*h: return False
        if texture.size[0]/ow < size[0]/w*.8: return False
    return True
