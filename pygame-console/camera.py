"""Pointer-anchored camera in logical viewport pixels, independent of window size."""
import pygame

class Camera:
    def __init__(self):
        self.zoom=1.
        self.pan=pygame.Vector2()

    def reset(self):
        self.zoom=1.
        self.pan.update(0,0)

    def zoom_at(self,steps,anchor,size):
        old=self.zoom
        self.zoom=max(.35,min(6.,old*1.16**max(-20,min(20,steps))))
        offset=pygame.Vector2(anchor)-pygame.Vector2(size)/2
        self.pan=offset-(offset-self.pan)*(self.zoom/old)
