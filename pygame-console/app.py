"""Magic Circle / live coding instrument. Pygame UI + original OpenGL shaders."""
import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import random
import re
import subprocess
import sys
import textwrap
import time

import moderngl
import pygame
from engine import ROOT, SIZE, SHADERS, Scene, prepare
from camera import Camera
from console_design import ART
from detail import region_requests, patches_cover
from detail_worker import DetailPool

BG = (14, 19, 19)
PANEL = (20, 26, 25)
LINE = (58, 65, 57)
TEXT = (221, 218, 196)
MUTED = (139, 151, 136)
CYAN = (161, 212, 179)
GOLD = (210, 174, 102)
PURPLE = (213, 155, 122)

# Standard Zhuyin IME pre-edit symbols retain their physical QWERTY action.
IME_KEYS=dict(zip('ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙㄧㄨㄩㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦˊˇˋ˙',
                  '1qaz2wsxedcrfv5tgbyhnu jm8ik,9ol.0p;/-6347'.replace(' ','')))

class Instrument:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.values = dict(speed=1., rotation=1., bloom=.3, shine=1., flow=1., energy=0., spin=0.)
        self.targets = self.values.copy()
        self.events = 0
        self.phase = 0.
        self.last_key = 'READY'
        self.last_parameter = 'rotation'
        self.impulses=deque(maxlen=12)
        self.history=deque([0.]*180,maxlen=180)
        self.key_age=10.
        self.direction=1.

    def trigger(self, key):
        # Every ordinary key modifies the current scene, never its identity.
        groups={'rotation':'qwertyuiop','bloom':'asdfghjkl','flow':'zxcvbnm','speed':'1234567890'}
        name=next((name for name,letters in groups.items() if len(key)==1 and key in letters),'shine')
        ranges = {'speed':(.35,2.8), 'rotation':(.35,4.2), 'bloom':(.05,2.8), 'shine':(.25,1.5), 'flow':(.2,2.6)}
        self.targets[name] = self.rng.uniform(*ranges[name])
        self.values['energy'] = min(2.5, max(1.4,self.values['energy']+.85))
        self.direction=-1. if key in 'qaz13579' else 1.
        self.values['spin']+=self.direction*.11
        self.key_age=0.
        self.impulses.append({'age':0.,'seed':self.events,'power':self.values['energy']})
        if key=='space':
            self.values['energy']=2.5
            self.targets['bloom']=2.8
            self.targets['rotation']=3.8
        self.events += 1
        self.last_key, self.last_parameter = key, name
        return name, self.targets[name]

    def update(self, dt):
        for name in self.targets:
            if name not in {'energy','spin'}:
                self.values[name] += (self.targets[name]-self.values[name]) * (1-math.exp(-dt*5))
        self.key_age+=dt
        self.values['spin']+=self.direction*self.values['energy']*dt*.75
        self.values['energy'] *= math.exp(-dt*2.6)
        for impulse in self.impulses: impulse['age']+=dt
        while self.impulses and self.impulses[0]['age']>1.3: self.impulses.popleft()
        self.history.append(self.values['energy']*math.sin(self.key_age*38)*math.exp(-self.key_age*1.5))
        self.phase += dt * .52 * self.values['speed']

class CodePane:
    def __init__(self):
        self.lines = []
        self.cursor = 0.
        self.text = ''

    def set(self, text):
        if text == self.text:
            self.cursor = min(len(text), self.cursor + 100)
            return
        self.text = text
        self.cursor = 0.

    def draw(self, app, rect, title, dt):
        pygame.draw.rect(app.canvas, PANEL, rect)
        pygame.draw.line(app.canvas, GOLD, rect.topleft,(rect.x+36,rect.y),2)
        app.text(title, (rect.x+12,rect.y+13), GOLD, 'small')
        pygame.draw.line(app.canvas, LINE, (rect.x+12,rect.y+38),(rect.right-12,rect.y+38))
        self.cursor = min(len(self.text),self.cursor+dt*210)
        lines = self.text[:int(self.cursor)].splitlines()
        rows=[]
        for number,line in enumerate(lines,1):
            chunks=textwrap.wrap(line,width=max(20,(rect.w-58)//8),replace_whitespace=False,drop_whitespace=False,subsequent_indent='  ') or ['']
            rows.extend((f'{number:02}' if index==0 else '  ',chunk) for index,chunk in enumerate(chunks))
        capacity = (rect.h-66)//19
        start = max(0,len(rows)-capacity)
        old_clip = app.canvas.get_clip()
        app.canvas.set_clip(rect.inflate(-16,-4))
        for i,(number,line) in enumerate(rows[start:]):
            y=rect.y+48+i*19
            app.text(number,(rect.x+16,y),MUTED,'code')
            x=rect.x+49
            for token in re.findall(r'//.*|#.*|"[^"]*"|\b\d+(?:\.\d+)?\b|\b\w+\b|[^\w]',line):
                color = TEXT
                if token.startswith(('#','//')): color=MUTED
                elif token in {'def','return','float','vec2','vec4','uniform','void','if','for','in'}: color=PURPLE
                elif token.startswith('"') or token[:1].isdigit(): color=GOLD
                elif token in {'angle','phase','shine','zoom','rotation','energy','speed'}: color=CYAN
                font=app.fonts['cjk'] if any(ord(c)>255 for c in token) else app.fonts['code']
                surf=font.render(token,True,color)
                app.canvas.blit(surf,(x,y)); x+=surf.get_width()
            if i == len(rows[start:])-1 and int(time.monotonic()*2)%2 == 0:
                pygame.draw.rect(app.canvas,CYAN,(x+2,y+1,7,15))
        app.canvas.set_clip(old_clip)

class App:
    def __init__(self, interval=32, seed=None):
        pygame.init()
        pygame.key.set_repeat(0)
        pygame.display.set_caption('ARCANE 0.5 / Native Zoom - EN / JP')
        self.screen = pygame.display.set_mode((1480,900),pygame.RESIZABLE)
        self.ime_contexts={}
        self.configure_input()
        self.canvas = pygame.Surface((1480,900))
        self.fonts={name:pygame.font.SysFont('consolas',size) for name,size in [('code',14),('small',14),('body',17),('title',28),('big',43)]}
        self.fonts['cjk']=pygame.font.SysFont('yugothic,meiryo,msgothic',14)
        self.fonts['serif']=pygame.font.SysFont('georgia',46)
        self.fonts['key']=pygame.font.SysFont('georgia',56)
        self.fonts['jp_title']=pygame.font.SysFont('yugothic,meiryo,msgothic',24)
        self.held_keys=set()
        self.last_physical_input=-10.
        self.composition=''
        self.repeat_at={}
        self.camera=Camera()
        self.dragging=False
        self.drag_position=None
        self.reset_rect=pygame.Rect(864,710,156,24)
        self.ctx=moderngl.create_standalone_context(require=330)
        self.fbo=self.ctx.simple_framebuffer(SIZE)
        self.instrument=Instrument(seed)
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.detail_pool=DetailPool()
        self.detail_job=None
        self.detail_signature=None
        self.detail_stable=0.
        self.detail_check=0.
        self.detail_status='PREVIEW'
        self.projects=sorted((ROOT/'upstream'/'projects').glob('*'))
        self.projects=[p for p in self.projects if (p/'animate.py').exists()]
        if not self.projects: raise RuntimeError('Run sync_source.py first')
        self.scenes={}
        self.pending={}
        self.errors={}
        self.current=None
        self.previous=None
        self.fade=1.
        self.interval=max(5,interval)
        self.elapsed=0.
        self.auto=True
        self.running=True
        self.fullscreen=False
        self.windowed_size=self.screen.get_size()
        self.exit_rect=pygame.Rect(1332,28,120,36)
        self.logs=deque(maxlen=6)
        self.py_pane=CodePane(); self.gl_pane=CodePane()
        self.watch={}
        self.watch_time=0.
        self.build=None
        self.build_log=None
        self.status='PREPARING SVG LAYERS'
        self.clock=pygame.time.Clock()
        self.frame_count=0
        self.last_frame=None
        order=self.projects.copy(); self.instrument.rng.shuffle(order)
        for p in order: self.pending[p]=self.pool.submit(prepare,p)
        self.log('SOURCE > native SVG + GLSL / loading')
        self.py_pane.set((ROOT/'app.py').read_text(encoding='utf-8').split('class Instrument:')[1].split('class CodePane:')[0].strip())
        for p in self.projects:
            for f in list(p.glob('*.py'))+list(p.glob('*.glsl'))+list(p.glob('samples/*.svg'))+list(p.glob('outputs/*.svg')):
                self.watch[f]=f.stat().st_mtime_ns

    def text(self,text,pos,color=TEXT,font='body'):
        self.canvas.blit(self.fonts[font].render(str(text),True,color),pos)

    def configure_input(self):
        # Keep Unicode accessibility input, but make this game window use direct
        # keys instead of an IME composition session. Other apps are unaffected.
        pygame.key.start_text_input()
        if sys.platform=='win32':
            import ctypes
            hwnd=pygame.display.get_wm_info().get('window')
            if hwnd:
                associate=ctypes.windll.imm32.ImmAssociateContext
                associate.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
                associate.restype=ctypes.c_void_p
                previous=associate(hwnd,None)
                if previous and hwnd not in self.ime_contexts:
                    self.ime_contexts[hwnd]=previous

    def log(self,message):
        self.logs.append((time.strftime('%H:%M:%S'),str(message).replace('\n',' ')[:122]))

    def snippets(self):
        state=self.instrument
        name=state.last_parameter
        header=f'# {self.current.project.name} / live trace'
        if not self.py_pane.text.startswith(header):
            self.py_pane.set(header+'\n')
        trace='\n'.join([
            f'\n# [{state.events:04}] key: {state.last_key}',
            f'targets["{name}"] = {state.targets[name]:.3f}',
            f'energy = {state.values["energy"]:.3f}',
            f'spin = {state.values["spin"]:.3f}',
            'zoom = breathing + energy * 0.055',
            'render(phase, spin, zoom, energy)',
        ])
        self.py_pane.text+=trace+'\n'
        if len(self.py_pane.text)>3200:
            cut=self.py_pane.text.index('\n',len(self.py_pane.text)-2400)+1
            self.py_pane.text=header+'\n'+self.py_pane.text[cut:]
            self.py_pane.cursor=max(0,self.py_pane.cursor-cut+len(header)+1)
        self.py_pane.cursor=max(self.py_pane.cursor,len(self.py_pane.text)-360)
        shader=(self.current.project/'animation_layer.glsl').read_text(encoding='utf-8')
        # The text below is the actual original shader, not generated filler.
        self.gl_pane.set("\n".join(line for line in shader.splitlines() if not line.lstrip().startswith("//")))

    def select(self,scene):
        self.previous=self.current
        self.current=scene
        self.fade=0. if self.previous else 1.
        self.elapsed=0.
        self.status='LIVE / GPU LINKED'
        self.log(f'LINK > {scene.project.name} / {len(scene.meta["CENTERS"])} seals / 3 shaders OK')
        self.snippets()

    def key(self,key):
        if key==pygame.K_ESCAPE:
            self.running=False; return
        if key in (pygame.K_F4,pygame.K_F11):
            if not self.fullscreen:
                self.windowed_size=self.screen.get_size()
            self.fullscreen=not self.fullscreen
            self.screen=pygame.display.set_mode((0,0) if self.fullscreen else self.windowed_size,pygame.FULLSCREEN if self.fullscreen else pygame.RESIZABLE)
            self.configure_input()
            return
        if key==pygame.K_F8:
            self.auto=not self.auto
            self.log('AUTO > '+('random rotation enabled' if self.auto else 'current scene held'))
            return
        if key==pygame.K_F5:
            self.reload_shaders(); return
        if key==pygame.K_F6:
            if self.current: self.start_build(self.current.project)
            return
        self.emit_key(pygame.key.name(key))

    def emit_key(self,label):
        name,value=self.instrument.trigger(label)
        self.log(f'KEY {self.instrument.last_key.upper()} > Python targets.{name}={value:.3f} > GPU uniforms')
        if self.current: self.snippets()

    def reload_shaders(self,project=None):
        scene=self.scenes.get(project) if project else self.current
        if not scene: return
        try:
            scene.reload()
            self.status='LIVE / COMPILE OK'
            self.log(f'GLSL > {scene.project.name} / compile + link OK')
            if scene is self.current: self.snippets()
        except Exception as exc:
            self.status='SHADER ERROR / LAST GOOD FRAME ACTIVE'
            (ROOT/'shader-error.log').write_text(str(exc),encoding='utf-8')
            self.log('GLSL ERROR > previous program retained; see shader-error.log')

    def start_build(self,project):
        if self.build:
            self.log('BUILD > already running; retry after completion'); return
        self.build_log=(ROOT/'build.log').open('w',encoding='utf-8')
        process=subprocess.Popen([sys.executable,str(project/'build.py'),'--static'],cwd=project,stdout=self.build_log,stderr=subprocess.STDOUT,
                                 creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        self.build=(process,project)
        self.status='PYTHON / REBUILDING GEOMETRY'
        self.log(f'PYTHON > executing {project.name}/build.py --static')

    def poll(self,dt):
        for project,future in list(self.pending.items()):
            if not future.done(): continue
            del self.pending[project]
            try:
                scene=Scene(self.ctx,future.result())
                old=self.scenes.get(project)
                self.scenes[project]=scene
                if self.current is None or self.current is old: self.select(scene)
                if old:
                    if self.previous is old: self.previous=None; self.fade=1.
                    old.release()
                self.log(f'READY > {project.name}')
            except Exception as exc:
                self.errors[project.name]=str(exc)
                self.log(f'LOAD ERROR > {project.name}: {exc}')
                (ROOT/'load-errors.json').write_text(json.dumps(self.errors,indent=2),encoding='utf-8')
        if self.build and self.build[0].poll() is not None:
            process,project=self.build
            self.build_log.close(); self.build_log=None; self.build=None
            if process.returncode==0:
                self.pending[project]=self.pool.submit(prepare,project)
                self.log('PYTHON > build OK; preparing new geometry')
            else:
                self.status='BUILD ERROR / PREVIOUS GEOMETRY ACTIVE'
                self.log('PYTHON ERROR > see build.log; previous geometry retained')
        self.watch_time+=dt
        if self.watch_time>1:
            self.watch_time=0
            changed=set()
            for f,stamp in list(self.watch.items()):
                try: new=f.stat().st_mtime_ns
                except OSError: continue
                if new!=stamp:
                    self.watch[f]=new; changed.add(f)
            for project in self.projects:
                files=[f for f in changed if project in f.parents]
                if any(f.name in SHADERS for f in files): self.reload_shaders(project)
                if any(f.suffix=='.py' and f.name not in {'animate.py','loop_renderer.py','launch.py'} or f.name=='background.glsl' for f in files):
                    self.start_build(project)
                elif any(f.name=='animate.py' or f.suffix=='.svg' for f in files) and project not in self.pending:
                    self.pending[project]=self.pool.submit(prepare,project)
        self.instrument.update(dt)
        self.fade=min(1.,self.fade+dt/1.8)
        if self.fade==1 and self.previous:
            if self.previous is not self.current: self.previous.clear_details()
            self.previous=None
        if self.current and self.auto:
            self.elapsed+=dt
            choices=[s for s in self.scenes.values() if s is not self.current]
            if self.elapsed>=self.interval and choices:
                self.select(self.instrument.rng.choice(choices))
        self.poll_detail(dt)

    def art_screen_rect(self):
        view=self.viewport()
        x=round(view.x+ART.x*view.w/1480); y=round(view.y+ART.y*view.h/900)
        right=round(view.x+ART.right*view.w/1480); bottom=round(view.y+ART.bottom*view.h/900)
        return pygame.Rect(x,y,max(1,right-x),max(1,bottom-y))

    def camera_uniforms(self):
        return self.camera.zoom,(self.camera.pan.x/ART.w,self.camera.pan.y/ART.h)

    def poll_detail(self,dt):
        if self.detail_job:
            scene,future=self.detail_job
            if future.done():
                self.detail_job=None
                try:
                    patches=future.result()
                    if scene.alive and scene is self.current:
                        scene.install_details(patches)
                        self.detail_status='DETAIL READY'
                except Exception as exc:
                    self.detail_status='PREVIEW / DETAIL ERROR'
                    self.log(f'DETAIL > {exc}')
        signature=(self.current,self.art_screen_rect().size,round(self.camera.zoom,5),tuple(self.camera.pan))
        if signature!=self.detail_signature:
            self.detail_signature=signature
            self.detail_stable=0.
        else: self.detail_stable+=dt
        self.detail_check+=dt
        if not self.current or self.detail_job or self.dragging or self.detail_stable<.3 or self.detail_check<.5:
            return
        self.detail_check=0.
        scene=self.current
        required=region_requests(scene.meta,scene.viewbox,self.instrument.phase,self.instrument.values,
                                 self.camera_uniforms(),self.art_screen_rect().size)
        if patches_cover(scene.details,required):
            self.detail_status='DETAIL READY'
            return
        padded=region_requests(scene.meta,scene.viewbox,self.instrument.phase,self.instrument.values,
                               self.camera_uniforms(),self.art_screen_rect().size,padding=.3)
        self.detail_status='REFINING SVG'
        try:
            self.detail_job=(scene,self.detail_pool.submit(scene.project,scene.meta['CENTERS'].copy(),padded))
        except Exception as exc:
            self.detail_status='PREVIEW / DETAIL ERROR'
            self.log(str(exc))

    def scene_surface(self,scene):
        size=self.art_screen_rect().size
        if self.fbo.size!=size:
            replacement=self.ctx.simple_framebuffer(size)
            self.fbo.release(); self.fbo=replacement
        scene.render(self.fbo,self.instrument.phase,self.instrument.values,self.camera_uniforms())
        raw=self.fbo.read(components=3,alignment=1)
        return pygame.image.frombytes(raw,size,'RGB',True)

    def viewport(self):
        sw,sh=self.screen.get_size()
        scale=min(sw/1480,sh/900)
        width,height=max(1,int(1480*scale)),max(1,int(900*scale))
        return pygame.Rect((sw-width)//2,(sh-height)//2,width,height)

    def canvas_position(self,position):
        view=self.viewport()
        if not view.collidepoint(position):
            return (-1,-1)
        return ((position[0]-view.x)*1480/view.w,(position[1]-view.y)*900/view.h)

    @staticmethod
    def event_key(event):
        # SDL scancodes identify physical letter keys regardless of IME/layout.
        scan=getattr(event,'scancode',-1)
        if 4<=scan<=29: return pygame.K_a+scan-4
        if 30<=scan<=38: return pygame.K_1+scan-30
        if scan==39: return pygame.K_0
        return event.key

    def press(self,key):
        if key in self.held_keys: return
        self.held_keys.add(key)
        self.repeat_at[key]=time.monotonic()+.26
        self.last_physical_input=time.monotonic()
        self.key(key)

    def release_inputs(self):
        self.held_keys.clear()
        self.repeat_at.clear()
        self.dragging=False
        self.drag_position=None
        self.composition=''

    def poll_keyboard(self):
        if not pygame.key.get_focused():
            self.release_inputs()
            return
        # Recover missed key events while focused; normal KEYDOWN remains immediate.
        pressed=pygame.key.get_pressed()
        keys=list(range(pygame.K_a,pygame.K_z+1))+list(range(pygame.K_0,pygame.K_9+1))+[pygame.K_SPACE,pygame.K_LEFT,pygame.K_RIGHT,pygame.K_UP,pygame.K_DOWN]
        for key in keys:
            if pressed[key] and key not in self.held_keys: self.press(key)
            elif not pressed[key]:
                self.held_keys.discard(key)
                self.repeat_at.pop(key,None)
        controls={pygame.K_ESCAPE,pygame.K_F4,pygame.K_F11,pygame.K_F5,pygame.K_F6,pygame.K_F8}
        now=time.monotonic()
        for key in list(self.held_keys):
            if key not in controls and now>=self.repeat_at.get(key,now+1):
                self.key(key)
                self.repeat_at[key]=now+.1

    def handle_event(self,event):
        if event.type==pygame.QUIT:
            self.running=False
        elif event.type==pygame.KEYDOWN:
            key=self.event_key(event)
            if key==pygame.K_F4 and getattr(event,'mod',0)&pygame.KMOD_ALT:
                self.running=False
            else:
                self.press(key)
        elif event.type==pygame.KEYUP:
            key=self.event_key(event)
            self.held_keys.discard(key)
            self.repeat_at.pop(key,None)
        elif event.type in (pygame.TEXTINPUT,pygame.TEXTEDITING):
            # Some layouts/IME and Unicode input supply text without KEYDOWN.
            text=event.text
            controls={pygame.K_ESCAPE,pygame.K_F4,pygame.K_F11,pygame.K_F5,pygame.K_F6,pygame.K_F8}
            recent=time.monotonic()-self.last_physical_input<.15 or bool(self.held_keys-controls)
            if event.type==pygame.TEXTEDITING:
                if text and text!=self.composition and not recent:
                    char=text[-1].lower()
                    self.emit_key(IME_KEYS.get(char,char))
                self.composition=text
            else:
                if not recent and text!=self.composition:
                    for char in text:
                        self.emit_key('space' if char==' ' else IME_KEYS.get(char,char.lower()))
                self.composition=''
        elif event.type==pygame.WINDOWFOCUSLOST:
            self.release_inputs()
        elif event.type==pygame.WINDOWFOCUSGAINED:
            self.release_inputs()
            self.configure_input()
        elif event.type==pygame.MOUSEWHEEL:
            position=self.canvas_position(pygame.mouse.get_pos())
            if ART.collidepoint(position):
                steps=getattr(event,'precise_y',event.y)
                if getattr(event,'flipped',False): steps=-steps
                self.camera.zoom_at(steps,(position[0]-ART.x,position[1]-ART.y),ART.size)
        elif event.type==pygame.MOUSEBUTTONDOWN:
            position=self.canvas_position(event.pos)
            if event.button==1:
                self.configure_input()
                if self.exit_rect.collidepoint(position): self.running=False
                elif self.reset_rect.collidepoint(position): self.camera.reset()
                elif ART.collidepoint(position):
                    self.dragging=True
                    self.drag_position=pygame.Vector2(position)
            elif event.button==3 and ART.collidepoint(position):
                self.camera.reset()
        elif event.type==pygame.MOUSEBUTTONUP and event.button==1:
            self.dragging=False
            self.drag_position=None
        elif event.type==pygame.MOUSEMOTION and self.dragging:
            view=self.viewport()
            # Use relative motion so dragging outside the artwork does not jump.
            self.camera.pan+=pygame.Vector2(event.rel[0]*1480/view.w,event.rel[1]*900/view.h)
        elif event.type==pygame.WINDOWRESIZED and not self.fullscreen:
            self.windowed_size=self.screen.get_size()

    def draw(self,dt):
        from console_design import draw_console
        draw_console(self,dt)

    def close(self):
        if sys.platform=='win32':
            import ctypes
            associate=ctypes.windll.imm32.ImmAssociateContext
            associate.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
            associate.restype=ctypes.c_void_p
            hwnd=pygame.display.get_wm_info().get('window')
            if hwnd in self.ime_contexts:
                associate(hwnd,self.ime_contexts[hwnd])
        pygame.display.quit()
        if self.build:
            process=self.build[0]
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            self.build_log.close()
        self.detail_pool.shutdown()
        self.pool.shutdown(wait=True,cancel_futures=True)
        for scene in self.scenes.values(): scene.release()
        self.fbo.release(); self.ctx.release(); pygame.quit()

    def run(self,seconds=0,screenshot=None,demo=False):
        start=time.monotonic(); next_key=2.
        try:
            while self.running:
                dt=min(.1,self.clock.tick(60)/1000)
                age=time.monotonic()-start
                for event in pygame.event.get():
                    self.handle_event(event)
                    if not self.running: break
                if not self.running: break
                self.poll_keyboard()
                if demo and age>=next_key:
                    self.key(ord('a')+self.instrument.events%26); next_key=age+2
                self.poll(dt); self.draw(dt); self.frame_count+=1
                if seconds and age>seconds and not self.pending:
                    if screenshot: pygame.image.save(self.canvas,str(screenshot))
                    break
        finally: self.close()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--interval',type=float,default=32,help='Random scene interval in seconds')
    parser.add_argument('--seconds',type=float,default=0,help='Close after this many seconds (0 = unlimited)')
    parser.add_argument('--screenshot',type=Path)
    parser.add_argument('--demo',action='store_true')
    args=parser.parse_args()
    App(args.interval).run(args.seconds,args.screenshot,args.demo)

if __name__=='__main__': main()
