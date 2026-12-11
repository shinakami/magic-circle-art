"""Integration checks with a real OpenGL context; no mocked renderer."""
import hashlib
import json
import tempfile
import time
from pathlib import Path
import pygame
from app import App
from engine import ROOT, SHADERS

def main():
    app=App(interval=5,seed=17)
    results={}
    try:
        deadline=time.monotonic()+120
        while app.pending and time.monotonic()<deadline:
            pygame.event.pump()
            app.poll(.016)
            time.sleep(.01)
        assert len(app.scenes)==5, app.errors
        results['five_scenes_loaded']=True
        hashes={}
        for project,scene in app.scenes.items():
            app.select(scene)
            first=pygame.image.tobytes(app.scene_surface(scene),'RGB')
            app.key(pygame.K_a)
            for _ in range(30): app.instrument.update(1/60)
            second=pygame.image.tobytes(app.scene_surface(scene),'RGB')
            assert first!=second, project.name
            assert app.current is scene, 'Ordinary key changed scene'
            hashes[project.name]=hashlib.sha256(second).hexdigest()
        assert len(set(hashes.values()))==5
        results['all_five_render_and_animate']=hashes
        before=app.current
        for key in [pygame.K_SPACE,pygame.K_RETURN,pygame.K_LEFT,pygame.K_LSHIFT,pygame.K_0]: app.key(key)
        assert app.current is before
        results['ordinary_keys_do_not_switch_scene']=True
        app.elapsed=app.interval+.1; app.poll(.016)
        assert app.current is not before
        results['timer_changes_scene_without_repeat']=True
        app.key(pygame.K_F8)
        before=app.current; app.elapsed=99; app.poll(.016)
        assert app.current is before
        results['hold_blocks_timer']=True
        scene=app.current
        old_programs=scene.programs.copy()
        source=scene.project
        with tempfile.TemporaryDirectory() as folder:
            temporary=Path(folder)
            for name in SHADERS: (temporary/name).write_bytes((source/name).read_bytes())
            (temporary/SHADERS[1]).write_text('#version 330\ninvalid_shader')
            scene.project=temporary
            try:
                try: scene.reload()
                except Exception: pass
                else: raise AssertionError('Invalid shader accepted')
                assert scene.programs==old_programs
                app.scene_surface(scene)
            finally: scene.project=source
        scene.reload(); app.scene_surface(scene)
        results['shader_failure_retains_working_program']=True
        results['valid_shader_recompiles']=True
        # Rebuild original Python geometry in its own subprocess.
        project=next(p for p in app.projects if p.name=='orbital-station')
        app.start_build(project)
        process=app.build[0]
        deadline=time.monotonic()+120
        while (app.build or app.pending) and time.monotonic()<deadline:
            pygame.event.pump(); app.poll(.016); time.sleep(.02)
        assert process.returncode==0, 'Original Python build failed: see build.log'
        assert not app.pending
        results['original_python_rebuild']=True
        app.select(app.scenes[project])
        for _ in range(120): app.poll(1/60); app.draw(1/60)
        pygame.image.save(app.canvas,str(ROOT/'preview.png'))
        results['gpu']=app.ctx.info['GL_RENDERER']
        results['result']='PASS'
        (ROOT/'verification.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
        print(json.dumps(results,indent=2))
    finally: app.close()

if __name__=='__main__': main()
