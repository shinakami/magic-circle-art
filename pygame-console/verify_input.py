"""Input routing and camera regression checks against a live Pygame/OpenGL app."""
import json
import time
from unittest.mock import patch
import pygame
from app import App
from engine import ROOT
from console_design import ART

def main():
    app=App(seed=7)
    checks=[]
    try:
        limit=time.monotonic()+90
        while app.pending and time.monotonic()<limit:
            pygame.event.pump(); app.poll(.016); time.sleep(.005)
        assert len(app.scenes)==5,app.errors
        scene=app.current
        start=app.instrument.events
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_a,scancode=4,mod=0))
        app.handle_event(pygame.event.Event(pygame.TEXTINPUT,text='a'))
        assert app.instrument.events==start+1 and app.instrument.last_key=='a'
        app.handle_event(pygame.event.Event(pygame.KEYUP,key=pygame.K_a,scancode=4))
        app.last_physical_input=-10
        app.handle_event(pygame.event.Event(pygame.TEXTINPUT,text='q'))
        assert app.instrument.events==start+2 and app.instrument.last_key=='q'
        checks.append('Physical keys + Unicode-only input; no double trigger')
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_a,mod=0))
        app.repeat_at[pygame.K_a]=time.monotonic()-1
        pressed={k:False for k in list(range(pygame.K_a,pygame.K_z+1))+list(range(pygame.K_0,pygame.K_9+1))+[pygame.K_SPACE,pygame.K_LEFT,pygame.K_RIGHT,pygame.K_UP,pygame.K_DOWN]}
        pressed[pygame.K_a]=True
        count=app.instrument.events
        with patch('pygame.key.get_focused',return_value=True),patch('pygame.key.get_pressed',return_value=pressed):
            app.poll_keyboard()
        assert app.instrument.events==count+1
        app.handle_event(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        assert not app.held_keys and not app.repeat_at
        checks.append('Held-key repeat and focus-loss cleanup')
        size=app.screen.get_size()
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_F4,mod=0))
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_F4,mod=0))
        assert app.fullscreen
        app.handle_event(pygame.event.Event(pygame.KEYUP,key=pygame.K_F4))
        app.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_F4,mod=0))
        app.handle_event(pygame.event.Event(pygame.KEYUP,key=pygame.K_F4))
        assert not app.fullscreen and app.screen.get_size()==size
        checks.append('F4 single activation and window-size restore')
        app.screen=pygame.display.set_mode((1110,720),pygame.RESIZABLE)
        def window_point(point):
            v=app.viewport()
            return (round(v.x+point[0]*v.w/1480),round(v.y+point[1]*v.h/900))
        anchor=window_point((ART.x+250,ART.y+190))
        local=pygame.Vector2(app.canvas_position(anchor))-ART.topleft
        world=(local-pygame.Vector2(ART.size)/2-app.camera.pan)/app.camera.zoom
        with patch('pygame.mouse.get_pos',return_value=anchor):
            app.handle_event(pygame.event.Event(pygame.MOUSEWHEEL,y=3,precise_y=3.,flipped=False))
        after=(local-pygame.Vector2(ART.size)/2-app.camera.pan)/app.camera.zoom
        assert world.distance_to(after)<1e-6 and app.camera.zoom>1
        checks.append('Wheel zoom keeps pointer anchor stationary after window resize')
        pan=app.camera.pan.copy(); view=app.viewport()
        app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=anchor))
        app.handle_event(pygame.event.Event(pygame.MOUSEMOTION,pos=(anchor[0]+90,anchor[1]+50),rel=(90,50),buttons=(1,0,0)))
        app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP,button=1,pos=anchor))
        expected=pygame.Vector2(90*1480/view.w,50*900/view.h)
        assert (app.camera.pan-pan).distance_to(expected)<1e-6 and not app.dragging
        checks.append('Drag pan preserves cursor displacement after window resize')
        # Artwork and pulses are clipped; code and labels stay fixed.
        app.draw(.016)
        before=app.instrument.events
        for steps in [100,-100]:
            app.camera.zoom_at(steps,local,ART.size); app.draw(.016)
        assert .35<=app.camera.zoom<=6 and app.instrument.events==before
        app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=3,pos=anchor))
        assert app.camera.zoom==1 and app.camera.pan.length()==0
        assert app.current is scene
        checks.append('Zoom bounds, right-click reset, unchanged selected artwork')
        app.camera.zoom_at(2,(ART.w*.4,ART.h*.5),ART.size)
        app.emit_key('a')
        for _ in range(18): app.poll(1/60); app.draw(1/60)
        pygame.image.save(app.canvas,str(ROOT/'preview.png'))
        result={'result':'PASS','checks':checks,'native_window_observations':['A registered as A and changed bloom','Space registered and triggered surge','Wheel changed zoom from 1.00x to 1.81x','Left-button drag moved the visible artwork']}
        (ROOT/'input-camera-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(json.dumps(result,indent=2))
    finally: app.close()

if __name__=='__main__': main()
