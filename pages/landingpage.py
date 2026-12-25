#import
import pygame
import sys
from sys import exit
from collection import collection
from utils import *

def landingpage(screen, clock):
    width,height = screen.get_size()

    background = pygame.Surface((width, height))
    background.fill('White')

    
    #adding font
    heading=add_text('Virtual Gesture Air Canvas',40,'Black', 200, 250)

    #adding a loading background
    try:
        loading_bg = pygame.image.load('asset/img/loading_bg.png')
        loading_bg = pygame.transform.scale(loading_bg, (200, 20))
        #loading_bg_rect = loading_bg.get_rect(topleft=(200, 300))
    except Exception as e:
        print("Failed to load loading_bg.png:", e)
        loading_bg = pygame.Surface((200, 20))
        loading_bg.fill((100, 100, 100))
    loading_bg_rect = loading_bg.get_rect(topleft=(200, 300))

#adding a loading bar
    try:
        loading_bar = pygame.image.load('asset/img/progressbar.png')
        loading_bar = pygame.transform.scale(loading_bar, (200, 20))
        #loading_bg_rect = loading_bg.get_rect(topleft=(200, 300))
    except Exception as e:
        print("Failed to load progressbar.png:", e)
        loading_bar = pygame.Surface((200, 20))
        loading_bar.fill((0, 255, 0))
    loading_bar_rect = loading_bar.get_rect(topleft=(200, 300))


#variables for loading process
    loading_finished = False
    loading_progress = 0
    work = 10000
    work_done = 0

#drawing a main screen 
    def draw(screen, events):
        nonlocal work_done, loading_finished, loading_progress
        loading_bar_w = 0
        screen.blit(background, (0, 0))
        screen.blit(image, (1000, 0))
        screen.blit(heading, (200, 250))

        if not loading_finished:
            work_done += 100
        if work_done >= work:
            work_done = work
            loading_finished = True

        loading_progress = work_done
        loading_bar_w = int(loading_progress / work * 200)

        if loading_bar_w > 0:
            cropped_bar = loading_bar.subsurface((0, 0, loading_bar_w, 20))
            screen.blit(loading_bg, loading_bg_rect)
            screen.blit(cropped_bar, loading_bar_rect)

        if loading_finished:
            
            return 'collection'
            

    return run_loop(screen, clock, draw_func=draw)
