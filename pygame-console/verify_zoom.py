"""Real GPU/SVG zoom validation and a reproducible before/after artifact."""
import json
import tempfile
import time
from pathlib import Path
import moderngl
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from engine import ROOT,SIZE,SHADERS,Scene,prepare
from detail import DETAIL_BUDGET,region_requests,build_patches

STATE=dict(speed=1.,rotation=1.,bloom=.3,shine=1.,flow=1.,energy=0.,spin=0.)

def capture(scene,fbo,camera):
    scene.render(fbo,.7,STATE,camera)
    return Image.frombytes('RGB',fbo.size,fbo.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

def main():
    ctx=moderngl.create_standalone_context(require=330)
    fbo=ctx.simple_framebuffer((1440,810))
    baseline=ctx.simple_framebuffer(SIZE)
    results={}
    scene=None
    try:
        for project in sorted((ROOT/'upstream/projects').iterdir()):
            if not (project/'animate.py').exists(): continue
            scene=Scene(ctx,prepare(project))
            baseline_image=capture(scene,baseline,(1.,(0.,0.)))
            entries=[]
            for zoom in (1.,3.,6.):
                camera=(zoom,(.12,-.08))
                requests=region_requests(scene.meta,scene.viewbox,.7,STATE,camera,fbo.size,.3)
                start=time.perf_counter()
                patches=build_patches(project,scene.meta['CENTERS'],requests)
                seconds=time.perf_counter()-start
                size_bytes=sum(im.width*im.height*4 for bounds,im in patches.values())
                assert size_bytes<=DETAIL_BUDGET
                scene.install_details(patches)
                frame=capture(scene,fbo,camera)
                assert np.asarray(frame).std()>2
                entries.append({'zoom':zoom,'patches':len(patches),'detail_MiB':round(size_bytes/2**20,2),'svg_seconds':round(seconds,3)})
                print(project.name,entries[-1],flush=True)
                if project.name=='original-reference' and zoom==3:
                    # Same camera and phase. Before: magnify the old 960x540 final image.
                    w,h=baseline_image.size
                    z=zoom; px,py=camera[1]
                    box=((.5+(-.5-px)/z)*w,(.5+(-.5-py)/z)*h,
                         (.5+(.5-px)/z)*w,(.5+(.5-py)/z)*h)
                    old=baseline_image.resize(fbo.size,Image.Resampling.BILINEAR,box=box)
                    old.save(ROOT/'zoom-before.png'); frame.save(ROOT/'zoom-after.png')
                    comparison=Image.new('RGB',(1440,450),(14,19,19))
                    comparison.paste(old.resize((720,405),Image.Resampling.LANCZOS),(0,45))
                    comparison.paste(frame.resize((720,405),Image.Resampling.LANCZOS),(720,45))
                    draw=ImageDraw.Draw(comparison)
                    font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',18)
                    draw.text((18,12),'BEFORE / 960px bitmap magnified 3x',font=font,fill=(210,174,102))
                    draw.text((738,12),'AFTER / GPU camera + SVG region redraw',font=font,fill=(161,212,179))
                    comparison.save(ROOT/'zoom-comparison.png')
            # Rapid camera changes remain drawable even before the next patches arrive.
            for camera in [(6.,(.7,-.8)),(.35,(0.,0.)),(2.,(12.,12.))]:
                frame=capture(scene,fbo,camera)
            assert np.asarray(frame).std(axis=(0,1)).max()<1, 'Outside artwork should be a flat empty field'
            # Failed shader compile must preserve the valid patched program.
            programs=scene.programs.copy(); source=scene.project
            with tempfile.TemporaryDirectory() as folder:
                temporary=Path(folder)
                for name in SHADERS: (temporary/name).write_bytes((source/name).read_bytes())
                (temporary/SHADERS[1]).write_text('#version 330\ninvalid')
                scene.project=temporary
                try:
                    try: scene.reload()
                    except Exception: pass
                    else: raise AssertionError('Invalid shader accepted')
                    assert scene.programs==programs
                finally: scene.project=source
            capture(scene,fbo,(3.,(0.,0.)))
            results[project.name]=entries
            print(project.name,entries,flush=True)
            scene.release(); scene=None
        report={'result':'PASS','render_size':fbo.size,'detail_budget_MiB':DETAIL_BUDGET/2**20,
                'five_scenes':results,'checks':['1x/3x/6x GPU camera + SVG region patches','bounded detail memory',
                'pan/zoom while patches lag','empty field outside artwork','failed shader compile rollback']}
        (ROOT/'zoom-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    finally:
        if scene: scene.release()
        fbo.release(); baseline.release(); ctx.release()

if __name__=='__main__': main()
