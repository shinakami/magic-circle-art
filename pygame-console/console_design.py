"""Procedural brass observatory UI. All marks and feedback are drawn live."""
import math
import pygame

INK=(14,19,19)
PAPER=(221,218,196)
BRASS=(210,174,102)
DIM=(139,151,136)
RULE=(58,65,57)
GREEN=(161,212,179)
RED=(211,113,85)
ART=pygame.Rect(26,174,1008,567)

def point(center,r,a):
    return (round(center[0]+r*math.cos(a)),round(center[1]+r*math.sin(a)))

def sigil(surface,center,r,phase,color):
    pygame.draw.circle(surface,color,center,r,1)
    pygame.draw.circle(surface,color,center,r-5,1)
    for n in range(6):
        a=phase+n*math.tau/6
        pygame.draw.line(surface,color,point(center,r-5,a),point(center,r-5,a+math.tau/3),1)
    pygame.draw.circle(surface,color,center,3,1)

def effects(app,art,target):
    """Each burst is attached to an actual center from the original source."""
    scene=app.current
    state=app.instrument
    if not scene or not state.impulses: return
    overlay=pygame.Surface(art.size,pygame.SRCALPHA)
    vw,vh=scene.viewbox
    for impulse in state.impulses:
        age=impulse['age']
        fade=max(0.,1-age/1.3)
        if not fade: continue
        for i,(cx,cy,source_radius) in enumerate(scene.meta['CENTERS']):
            z=app.camera.zoom
            center=(int((cx/vw-.5)*art.w*z+art.w*.5+app.camera.pan.x*art.w/ART.w),
                    int((cy/vh-.5)*art.h*z+art.h*.5+app.camera.pan.y*art.h/ART.h))
            base=source_radius/vw*art.w*z
            radius=max(2,int(base*(.65+age*1.5)))
            alpha=int(180*fade*fade)
            color=(*BRASS,alpha) if i%2==0 else (*GREEN,alpha)
            pygame.draw.circle(overlay,color,center,radius,2 if i==0 else 1)
            if i==0:
                pygame.draw.circle(overlay,(*BRASS,int(alpha*.22)),center,radius,9)
                for ray in range(24):
                    a=ray*math.tau/24+impulse['seed']*.25
                    p=point(center,radius,a)
                    q=point(center,radius+10+20*fade,a)
                    pygame.draw.line(overlay,color,p,q,2)
                # Traveling fragments, never unrelated particles over the code panes.
                for ray in range(18):
                    a=ray*2.39996+impulse['seed']
                    r=base*(.3+age*(1.1+(ray%4)*.2))
                    p=point(center,r,a)
                    pygame.draw.line(overlay,(*PAPER,alpha),p,point(center,r+8,a),2)
    target.blit(overlay,(0,0))

def dial(app,x,y,label,value,active):
    center=(x+27,y+32)
    color=BRASS if active else DIM
    for n in range(17):
        a=math.pi*.75+n*math.pi*1.5/16
        pygame.draw.line(app.canvas,RULE,point(center,25,a),point(center,29 if n%4==0 else 27,a))
    a=math.pi*.75+min(1,value/4.2)*math.pi*1.5
    pygame.draw.line(app.canvas,color,center,point(center,22,a),2)
    pygame.draw.circle(app.canvas,color,center,3)
    app.text(label,(x+65,y+7),color,'small')
    app.text(f'{value:04.2f}',(x+65,y+27),PAPER,'title')

def draw_console(app,dt):
    c=app.canvas
    s=app.instrument
    energy=min(1.,s.values['energy']/2)
    c.fill(INK)
    # Technical drawing registration marks and sparse ruled margins.
    for x in (14,1047,1466):
        pygame.draw.line(c,RULE,(x,14),(x,852))
    for y in (14,92,154,753,852):
        pygame.draw.line(c,RULE,(14,y),(1466,y))
    for x in (14,1047,1466):
        for y in (14,92,154,753,852):
            pygame.draw.line(c,BRASS,(x-3,y),(x+3,y))
            pygame.draw.line(c,BRASS,(x,y-3),(x,y+3))

    sigil(c,(52,53),24,s.phase*.12,BRASS)
    app.text('ARCANE / SCIENCE',(94,25),PAPER,'serif')
    app.text('魔術力学研究所',(620,31),BRASS,'jp_title')
    app.text('INSTITUTE OF THAUMIC DYNAMICS',(562,64),DIM,'small')
    app.text('EXPERIMENT  /  07   v0.5',(1070,33),BRASS,'small')
    app.text('LIVE MATTER SYNTHESIS',(1070,56),DIM,'small')
    hovered=app.exit_rect.collidepoint(app.canvas_position(pygame.mouse.get_pos()))
    pygame.draw.rect(c,(62,40,32) if hovered else INK,app.exit_rect)
    pygame.draw.rect(c,BRASS if hovered else RULE,app.exit_rect,1)
    label=app.fonts['cjk'].render('終了 / EXIT',True,BRASS)
    c.blit(label,label.get_rect(center=app.exit_rect.center))

    title=app.current.project.name.replace('-',' ').upper() if app.current else 'PREPARING SPECIMEN'
    app.text('I.   OBSERVATION CHAMBER',(28,105),BRASS,'small')
    app.text(title,(28,125),PAPER,'body')
    app.text('観測室',(290,104),DIM,'cjk')
    app.text('KEYBOARD / '+('ACTIVE' if pygame.key.get_focused() else 'CLICK TO FOCUS'),(730,105),GREEN,'small')
    app.text(f'{app.clock.get_fps():04.1f} Hz  |  {len(app.scenes):02}/05 specimens',(730,128),DIM,'small')
    app.text('II.   INCANTATION ENGINE',(1068,111),BRASS,'small')
    app.text('KEYSTROKE -> GEOMETRY -> PHOTON',(1068,133),DIM,'small')

    if app.current:
        art=app.scene_surface(app.current)
        if app.previous and app.fade<1:
            previous=app.scene_surface(app.previous)
            art.set_alpha(round(255*app.fade)); previous.blit(art,(0,0)); art=previous
        app.last_frame=art
        effects(app,pygame.Rect((0,0),art.get_size()),art)
        # Canvas copy is for the UI preview/export; the native-resolution image
        # is composited directly to the display below without this downscale.
        c.blit(pygame.transform.smoothscale(art,ART.size),ART)
    else:
        app.text('Separating the original geometry...',(250,420),BRASS,'title')
    # Copper viewport corners and calibrated edge scales.
    for x,y,dx,dy in [(ART.left,ART.top,1,1),(ART.right,ART.top,-1,1),(ART.left,ART.bottom,1,-1),(ART.right,ART.bottom,-1,-1)]:
        pygame.draw.lines(c,BRASS,False,[(x,y+22*dy),(x,y),(x+22*dx,y)],2)
    for n in range(41):
        x=ART.x+n*ART.w/40
        pygame.draw.line(c,RULE,(x,ART.y-7),(x,ART.y-3-(3 if n%5==0 else 0)))
    # Camera controls remain fixed; only the animated artwork and its effects move.
    pygame.draw.rect(c,INK,(ART.x+8,710,760,24))
    app.text(f'{app.camera.zoom:.2f}x | WHEEL: ZOOM | LMB: PAN | {app.detail_status}',(ART.x+15,716),BRASS,'small')
    pygame.draw.rect(c,INK,app.reset_rect)
    pygame.draw.rect(c,RULE,app.reset_rect,1)
    app.text('RESET / リセット',(app.reset_rect.x+10,app.reset_rect.y+3),BRASS,'cjk')
    # The impulse receipt is large and changes on the very first key frame.
    key=s.last_key.upper()
    key=key if len(key)<=8 else key[:8]
    pygame.draw.rect(c,(int(25+energy*28),int(30+energy*20),24),(1068,173,384,106))
    pygame.draw.line(c,BRASS,(1068,173),(1068,279),3)
    app.text('INPUT / 入力', (1082,185),DIM,'cjk')
    key_font='key' if len(key)<=4 else 'title'
    if any(ord(char)>255 for char in key): key_font='jp_title'
    app.text(key,(1080,207),BRASS if energy>.1 else PAPER,key_font)
    app.text(f'IMPULSE {s.events:05}',(1270,185),BRASS,'small')
    app.text(s.last_parameter.upper(),(1270,211),PAPER,'body')
    app.text(f'+{s.values["energy"]:.2f} / FIELD',(1270,240),GREEN,'small')
    app.py_pane.draw(app,pygame.Rect(1068,292,384,212),'01 / PYTHON : invocation',dt)
    app.gl_pane.draw(app,pygame.Rect(1068,516,384,225),'02 / GLSL : transmutation',dt)

    # Analog telemetry rather than dashboard statistic cards.
    for i,(name,label) in enumerate([('speed','FREQUENCY'),('rotation','TORSION'),('bloom','DILATION'),('shine','RADIANCE'),('flow','FLUX')]):
        dial(app,28+i*202,772,label,s.values[name],s.last_parameter==name and s.key_age<1)
    app.text('III.  RESONANCE / 共鳴',(1068,765),BRASS,'cjk')
    wave=pygame.Rect(1068,790,384,48)
    for x in range(wave.left,wave.right,24): pygame.draw.line(c,(28,39,34),(x,wave.top),(x,wave.bottom))
    pygame.draw.line(c,RULE,(wave.left,wave.centery),(wave.right,wave.centery))
    points=[(wave.left+i*wave.w/179,wave.centery-v*10) for i,v in enumerate(s.history)]
    pygame.draw.lines(c,GREEN,False,points,2)

    # Keybank is a tactile legend, each segment lights on contact.
    groups=[('Q - P','TORSION','rotation'),('A - L','DILATION','bloom'),('Z - M','FLUX','flow'),('0 - 9','FREQUENCY','speed'),('SPACE','SURGE','shine')]
    for i,(keys,meaning,param) in enumerate(groups):
        x=28+i*202
        lit=s.key_age<.45 and (s.last_parameter==param or (s.last_key=='space' and i==4))
        if lit: pygame.draw.rect(c,BRASS,(x,861,184,27))
        app.text(keys,(x+5,867),INK if lit else PAPER,'small')
        app.text(meaning,(x+72,867),INK if lit else DIM,'small')
    app.text('F4 FULLSCREEN   F8 HOLD   ESC EXIT',(1068,867),BRASS,'small')

    # Compact source feedback stays visible without taking over the artwork.
    if 'ERROR' in app.status:
        app.text(app.status[:48],(560,125),RED,'small')
    else:
        remaining=max(0,app.interval-app.elapsed)
        app.text(('AUTO / %02ds'%remaining) if app.auto else 'SPECIMEN HELD',(560,125),DIM,'small')
    view=app.viewport()
    app.screen.fill(INK)
    app.screen.blit(pygame.transform.smoothscale(c,view.size),view.topleft)
    if app.current:
        # Avoid scaling a 1480x900 UI bitmap over the high-resolution artwork.
        native=app.art_screen_rect()
        old_clip=app.screen.get_clip()
        app.screen.set_clip(native.inflate(-4,-4))
        app.screen.blit(art,native)
        # Camera buttons are UI, not part of the shader image.
        strip=pygame.Rect(ART.x,710,ART.w,ART.bottom-710)
        dest=pygame.Rect(native.x,round(view.y+710*view.h/900),native.w,round(strip.h*view.h/900))
        app.screen.blit(pygame.transform.smoothscale(c.subsurface(strip),dest.size),dest)
        app.screen.set_clip(old_clip)
    pygame.display.flip()
