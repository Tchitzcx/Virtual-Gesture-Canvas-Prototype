import pygame
import sys
from sys import exit
import math
import colorsys
import random
# For file save dialog and image saving
import tkinter as tk
from tkinter import filedialog
from PIL import Image
import numpy as np
from typing import List, Tuple, Optional, Union
import json
import os
from datetime import datetime
import base64
import zlib

def save_surface_with_dialog(surface):
    """
    Opens a native file save dialog for the user to choose PNG or JPEG and save location,
    then saves the given pygame Surface as the selected format.
    """
    # Hide main tkinter window
    root = tk.Tk()
    root.withdraw()
    filetypes = [
        ("PNG Image", "*.png"),
        ("JPEG Image", "*.jpg;*.jpeg"),
    ]
    filename = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=filetypes,
        title="Save Canvas As..."
    )
    root.destroy()
    if not filename:
        return False  # User cancelled
    # Convert pygame Surface to PIL Image
    width, height = surface.get_size()
    data = pygame.image.tostring(surface, "RGBA")
    image = Image.frombytes("RGBA", (width, height), data)
    # Remove alpha for JPEG
    ext = filename.split(".")[-1].lower()
    if ext in ["jpg", "jpeg"]:
        image = image.convert("RGB")
    image.save(filename)
    return True

def init_pygame(caption="Virtual Gesture Air Canvas"):
    pygame.init()
    display_info=pygame.display.Info()
    width,height=display_info.current_w,display_info.current_h
    screen= pygame.display.set_mode((width,height),pygame.RESIZABLE)
    pygame.display.set_caption(caption)
    clock=pygame.time.Clock()
    return screen,clock


def run_loop(screen, clock, draw_func, event_func=None, fps=60):
    while True:
        framerate = clock.tick(fps)
        events=pygame.event.get()
        pygame.display.flip()
        for event in events:
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        result = draw_func(screen,events)
        
        if result:
            return result
        pygame.display.update()
        

def add_image(path,name,width,height):
    try:
        image=pygame.image.load(path)
        image=pygame.transform.scale(image,(width,height))
    except Exception as e: 
        image=pygame.Surface((width,height))
        print(name+ " cannot be load",e)
        image.fill((200, 200, 200))
    return image

def add_text(text,size,color,x,y):
    try:
        font_path='asset/font/nbf.ttf'
        font=pygame.font.Font(font_path,size)
        
    except Exception as e:
        print("Failed to load font:", e)
        font=pygame.font.SysFont(None,size)
    text_to_display=font.render(text,True,color)
    return text_to_display

def create_button(screen, x, y, width, height, 
                 button_color=(255,255,255), 
                 hover_color=(150, 150, 150),
                 image=None, image_size=None, image_padding=0,
                 radius=0,
                 tooltip_text=None, tooltip_font_size=20, tooltip_color=(255, 255, 255),
                 tooltip_bg_color=(50, 50, 50), event_func=None,
                 gesture_checker=None,
                 finger_cursor_checker=None):
    """
    Modular button with optional gesture trigger.
    If gesture_checker is provided, it should be a function that takes (x, y, width, height) and returns True if the gesture is detected for this button.
    If finger_cursor_checker is provided, it should be a function that takes (x, y, width, height) and returns True if the finger cursor is over this button.
    """
    mouse_position=pygame.mouse.get_pos()
    mouse_click=pygame.mouse.get_pressed()
    is_hover=x<=mouse_position[0]<= x + width and y <=mouse_position[1]<=y+height

    color =  button_color
  
    button_rect= pygame.Rect(x,y,width,height)
    image_size=width, height
    pygame.draw.rect(screen,color,button_rect,border_radius=radius)

    if image:
        if image_size:
            image=pygame.transform.scale(image,(image_size))
        image_rect= image.get_rect()
        image_rect.left=x+image_padding
        image_rect.centery=y+height//2
        screen.blit(image,image_rect)
        text_x=image_rect.right+image_padding
    else:
        text_x=x+width //2

    if is_hover and tooltip_text:
        font = pygame.font.Font(None, tooltip_font_size)
        tooltip_surface = font.render(tooltip_text, True, tooltip_color)
        tooltip_rect = tooltip_surface.get_rect()
        # Position tooltip above button instead of at mouse
        tooltip_rect.midbottom = (x + width//2, y - 5)  

        padding = 5
        bg_rect = pygame.Rect(
            tooltip_rect.left - padding,
            tooltip_rect.top - padding,
            tooltip_rect.width + 2 * padding,
            tooltip_rect.height + 2 * padding
        )
        color = hover_color
        pygame.draw.rect(screen, tooltip_bg_color, bg_rect, border_radius=4)
        screen.blit(tooltip_surface, tooltip_rect)

    # --- GESTURE SUPPORT ---
    if gesture_checker and callable(gesture_checker):
        try:
            if gesture_checker(x, y, width, height):
                if event_func:
                    return event_func()
                return True
        except Exception:
            pass

    # --- FINGER CURSOR SUPPORT ---
    if finger_cursor_checker and callable(finger_cursor_checker):
        try:
            if finger_cursor_checker(x, y, width, height):
                if event_func:
                    return event_func()
                return True
        except Exception:
            pass

    # Check for mouse button down (not held) on hover
    if is_hover and pygame.mouse.get_pressed()[0]:
        # Only return True on the initial click, not while holding
        if not hasattr(create_button, 'mouse_was_down'):
            create_button.mouse_was_down = True
            if event_func:
                return event_func()
            return True
    else:
        create_button.mouse_was_down = False
 
    return False


def add_panel(screen,x,y,width,height,color,radius):
    panel_rect=pygame.Rect(x,y,width,height)
    pygame.draw.rect(screen,color,panel_rect,border_radius=radius)
    
def add_dashed_panel(screen, x, y, width, height, fill_color, dash_color, text='', text_color='black', font_size=20, dash_length=5, gap=5):
    import pygame
    
    panel_rect = pygame.Rect(x, y, width, height)
    pygame.draw.rect(screen, fill_color, panel_rect,border_radius=20)

    def draw_dashed_line(start_pos, end_pos, dash_color):
        x1, y1 = start_pos
        x2, y2 = end_pos

        dx = x2 - x1
        dy = y2 - y1
        length = max(abs(dx), abs(dy))
        if length == 0:
            return

        for i in range(0, length, dash_length + gap):
            start = (
                x1 + (dx * i) // length,
                y1 + (dy * i) // length
            )
            end = (
                x1 + (dx * min(i + dash_length, length)) // length,
                y1 + (dy * min(i + dash_length, length)) // length
            )
            pygame.draw.line(screen, dash_color, start, end)

    draw_dashed_line((x, y), (x + width, y), dash_color)
    draw_dashed_line((x, y + height), (x + width, y + height), dash_color)
    draw_dashed_line((x, y), (x, y + height), dash_color)
    draw_dashed_line((x + width, y), (x + width, y + height), dash_color)

    if text:
        font = pygame.font.SysFont(None, font_size)
        rendered_text = font.render(text, True, text_color)
        text_rect = rendered_text.get_rect(center=(x + width // 2, y + height // 2))
        screen.blit(rendered_text, text_rect)




def create_drawing_canvas(screen, canvas_pos=(0, 0), canvas_size=(1300, 700), dpi=100,
                         border_color=(0, 0, 0), border_thickness=4, shadow=False):
    """Create a drawing canvas with undo/redo functionality"""
    try:
        # Validate input parameters
        if not isinstance(screen, pygame.Surface):
            raise ValueError("screen must be a pygame.Surface")
        if not isinstance(canvas_pos, (tuple, list)) or len(canvas_pos) != 2:
            raise ValueError("canvas_pos must be a tuple/list of 2 integers")
        if not isinstance(canvas_size, (tuple, list)) or len(canvas_size) != 2:
            raise ValueError("canvas_size must be a tuple/list of 2 integers")
        if any(not isinstance(x, int) or x <= 0 for x in canvas_size):
            raise ValueError("canvas_size dimensions must be positive integers")
        if not isinstance(border_color, (tuple, list)) or len(border_color) != 3:
            raise ValueError("border_color must be a tuple/list of 3 integers (RGB)")
        if not isinstance(border_thickness, int) or border_thickness < 0:
            raise ValueError("border_thickness must be a non-negative integer")

        canvas_width, canvas_height = canvas_size
        try:
            canvas_surface = pygame.Surface(canvas_size)
            canvas_surface.fill((255, 255, 255))
        except pygame.error as e:
            raise RuntimeError(f"Failed to create canvas surface: {str(e)}")

        is_drawing = False
        last_pos = None
        
        # Undo/Redo stacks
        undo_stack = []
        redo_stack = []

        def draw_on_canvas(events, brush_color=(0, 0, 0), brush_size=3, is_eraser=False, eraser_size=10, brush_texture=None):
            """Handle drawing operations on the canvas"""
            nonlocal is_drawing, last_pos
            
            try:
                if not isinstance(events, list):
                    raise ValueError("events must be a list of pygame events")
                if not isinstance(brush_color, (tuple, list)) or len(brush_color) != 3:
                    raise ValueError("brush_color must be a tuple/list of 3 integers (RGB)")
                if not isinstance(brush_size, int) or brush_size <= 0:
                    raise ValueError("brush_size must be a positive integer")
                if not isinstance(eraser_size, int) or eraser_size <= 0:
                    raise ValueError("eraser_size must be a positive integer")

                for event in events:
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        try:
                            if pygame.Rect(canvas_pos, canvas_size).collidepoint(event.pos):
                                # Save canvas state before starting a new stroke
                                push_undo_state(canvas_surface, undo_stack, redo_stack)
                                is_drawing = True
                                last_pos = (event.pos[0] - canvas_pos[0], event.pos[1] - canvas_pos[1])
                        except (TypeError, AttributeError) as e:
                            print(f"Error handling MOUSEBUTTONDOWN: {str(e)}")

                    elif event.type == pygame.MOUSEBUTTONUP:
                        is_drawing = False
                        last_pos = None

                    elif event.type == pygame.MOUSEMOTION and is_drawing:
                        try:
                            if pygame.Rect(canvas_pos, canvas_size).collidepoint(event.pos):
                                current_pos = (event.pos[0] - canvas_pos[0], event.pos[1] - canvas_pos[1])
                                if last_pos:
                                    if is_eraser:
                                        pygame.draw.line(canvas_surface, (255, 255, 255), last_pos, current_pos, eraser_size)
                                    else:
                                        # Always use draw_brush_stroke for consistent color application
                                        dx = current_pos[0] - last_pos[0]
                                        dy = current_pos[1] - last_pos[1]
                                        dist = max(1, int((dx**2 + dy**2) ** 0.5))
                                        steps = dist
                                        for i in range(steps + 1):
                                            t = i / max(1, steps)
                                            x = int(last_pos[0] + dx * t)
                                            y = int(last_pos[1] + dy * t)
                                            draw_brush_stroke(canvas_surface, (x, y), brush_size, brush_color, brush_texture)
                                last_pos = current_pos
                        except (TypeError, pygame.error) as e:
                            print(f"Error handling MOUSEMOTION: {str(e)}")

                if shadow:
                    try:
                        shadow_offset = 5
                        shadow_rect = pygame.Rect(canvas_pos[0] + shadow_offset, canvas_pos[1] + shadow_offset,
                                                canvas_width, canvas_height)
                        pygame.draw.rect(screen, (200, 200, 200), shadow_rect, border_radius=5)
                    except pygame.error as e:
                        print(f"Error drawing shadow: {str(e)}")

                try:
                    pygame.draw.rect(screen, border_color, (*canvas_pos, canvas_width, canvas_height), border_thickness)
                    screen.blit(canvas_surface, canvas_pos)
                except pygame.error as e:
                    print(f"Error drawing canvas border: {str(e)}")

            except Exception as e:
                print(f"Error in draw_on_canvas: {str(e)}")

        def undo():
            """Undo the last drawing operation"""
            try:
                return undo_canvas(canvas_surface, undo_stack, redo_stack)
            except Exception as e:
                print(f"Error in undo: {str(e)}")
                return False
        
        def redo():
            """Redo the last undone operation"""
            try:
                return redo_canvas(canvas_surface, undo_stack, redo_stack)
            except Exception as e:
                print(f"Error in redo: {str(e)}")
                return False
        
        return draw_on_canvas, undo, redo

    except Exception as e:
        print(f"Error creating drawing canvas: {str(e)}")
        raise





def draw_brush_size_dialog(screen, brush_size, show_dialog, events, gesture_system=None):
    """Draw a dialog for adjusting brush size"""
    try:
        # Input validation
        if not isinstance(screen, pygame.Surface):
            raise ValueError("screen must be a pygame.Surface")
        if not isinstance(brush_size, list) or len(brush_size) < 1 or not isinstance(brush_size[0], int):
            raise ValueError("brush_size must be a list containing an integer")
        if not isinstance(show_dialog, list) or len(show_dialog) < 1 or not isinstance(show_dialog[0], bool):
            raise ValueError("show_dialog must be a list containing a boolean")
        if not isinstance(events, list):
            raise ValueError("events must be a list of pygame events")

        width, height = screen.get_size()
        dialog_w, dialog_h = 300, 150
        dialog_x = (width - dialog_w) // 2
        dialog_y = (height - dialog_h) // 2

        # Overlay
        try:
            overlay = pygame.Surface((width, height), pygame.SRCALPHA)
            overlay.fill((50, 50, 50, 128))
            screen.blit(overlay, (0, 0))

            # Dialog container
            dialog_rect = pygame.Rect(dialog_x, dialog_y, dialog_w, dialog_h)
            pygame.draw.rect(screen, (230, 230, 230), dialog_rect, border_radius=10)
            pygame.draw.rect(screen, (50, 50, 50), dialog_rect, 2, border_radius=10)
        except pygame.error as e:
            raise RuntimeError(f"Failed to create dialog background: {str(e)}")

        # Title
        try:
            font = pygame.font.SysFont(None, 24)
            text = font.render("Brush Size: " + str(brush_size[0]), True, (0, 0, 0))
            screen.blit(text, (dialog_x + 20, dialog_y + 20))
        except Exception as e:
            print(f"Error rendering title: {str(e)}")

        # Slider with gesture support
        try:
            slider_rect = pygame.Rect(dialog_x + 20, dialog_y + 60, dialog_w - 40, 20)
            pygame.draw.rect(screen, (180, 180, 180), slider_rect, border_radius=5)
        except Exception as e:
            print(f"Error drawing slider: {str(e)}")

        # Close button with gesture support
        close_rect = pygame.Rect(dialog_x + dialog_w - 70, dialog_y + dialog_h - 40, 60, 30)
        
        # Get input position (mouse or gesture)
        mx, my = pygame.mouse.get_pos()
        if gesture_system:
            try:
                gesture_pos = gesture_system.get_index_tip_pos(screen.get_size())
                if gesture_pos:
                    mx, my = gesture_pos
            except Exception as e:
                print(f"Error getting gesture position: {str(e)}")

        # Visual feedback
        try:
            if close_rect.collidepoint(mx, my):
                pygame.draw.rect(screen, (80, 80, 80), close_rect, border_radius=5)
            else:
                pygame.draw.rect(screen, (115, 115, 115), close_rect, border_radius=5)
            
            close_text = font.render("Close", True, (255, 255, 255))
            screen.blit(close_text, (close_rect.x + 10, close_rect.y + 5))
        except Exception as e:
            print(f"Error drawing close button: {str(e)}")

        # Handle interactions
        finger_down = False
        if gesture_system:
            try:
                finger_down = gesture_system.is_finger_down()
            except Exception as e:
                print(f"Error checking finger down: {str(e)}")
        
        mouse_down = any(event.type == pygame.MOUSEBUTTONDOWN for event in events)
        interacting = finger_down or mouse_down

        if interacting:
            try:
                if slider_rect.collidepoint(mx, my):
                    brush_size[0] = 1 + int((mx - slider_rect.x) / slider_rect.width * 49)
                    brush_size[0] = max(1, min(50, brush_size[0]))
                elif close_rect.collidepoint(mx, my):
                    show_dialog[0] = False
            except Exception as e:
                print(f"Error handling slider interaction: {str(e)}")

        # Draw slider handle after potential position update
        try:
            slider_pos = int((brush_size[0] - 1) / 49 * (slider_rect.width - 20)) + slider_rect.x
            handle_rect = pygame.Rect(slider_pos, dialog_y + 55, 20, 30)
            pygame.draw.rect(screen, (115, 115, 115), handle_rect, border_radius=5)
        except Exception as e:
            print(f"Error drawing slider handle: {str(e)}")

        # Gesture-specific interactions
        if gesture_system:
            try:
                swipe = gesture_system.detect_swipe_gesture()
                if swipe == 'left' and brush_size[0] > 1:
                    brush_size[0] -= 1
                elif swipe == 'right' and brush_size[0] < 50:
                    brush_size[0] += 1
                
                # Pinch gesture for fine adjustment
                zoom_delta, _ = gesture_system.get_pinch_zoom_and_pan(screen.get_size())
                if abs(zoom_delta) > 0.1:
                    brush_size[0] = max(1, min(50, brush_size[0] + int(zoom_delta * 5)))
            except Exception as e:
                print(f"Error handling gesture interactions: {str(e)}")

        # Handle keyboard events
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                show_dialog[0] = False
            elif event.type == pygame.MOUSEBUTTONDOWN and close_rect.collidepoint(event.pos):
                show_dialog[0] = False
                
        if gesture_system and show_dialog[0]:
            try:
                tip_pos = gesture_system.get_index_tip_pos(screen.get_size())
                if tip_pos:
                    # Draw cursor on top of dialog
                    pygame.draw.circle(screen, (255, 0, 0), tip_pos, 15, 3)
                    pygame.draw.circle(screen, (255, 255, 255), tip_pos, 10, 2)
                    
                    if gesture_system.is_finger_down():
                        progress = gesture_system.get_button_hold_progress()
                        pygame.draw.arc(screen, (255, 0, 0),
                                       (tip_pos[0]-20, tip_pos[1]-20, 40, 40),
                                       -np.pi/2, -np.pi/2 + 2*np.pi*progress, 4)
            except Exception as e:
                print(f"Error drawing gesture cursor: {str(e)}")

        return slider_rect, handle_rect, close_rect

    except Exception as e:
        print(f"Error in draw_brush_size_dialog: {str(e)}")
        raise


def draw_eraser_size_dialog(screen, eraser_size, show_dialog, events, gesture_system=None):
    """Draw a dialog for adjusting eraser size"""
    try:
        # Input validation
        if not isinstance(screen, pygame.Surface):
            raise ValueError("screen must be a pygame.Surface")
        if not isinstance(eraser_size, list) or len(eraser_size) < 1 or not isinstance(eraser_size[0], int):
            raise ValueError("eraser_size must be a list containing an integer")
        if not isinstance(show_dialog, list) or len(show_dialog) < 1 or not isinstance(show_dialog[0], bool):
            raise ValueError("show_dialog must be a list containing a boolean")
        if not isinstance(events, list):
            raise ValueError("events must be a list of pygame events")

        width, height = screen.get_size()
        dialog_w, dialog_h = 300, 150
        dialog_x = (width - dialog_w) // 2
        dialog_y = (height - dialog_h) // 2

        # Overlay
        try:
            overlay = pygame.Surface((width, height), pygame.SRCALPHA)
            overlay.fill((50, 50, 50, 128))
            screen.blit(overlay, (0, 0))

            # Dialog container
            dialog_rect = pygame.Rect(dialog_x, dialog_y, dialog_w, dialog_h)
            pygame.draw.rect(screen, (230, 230, 230), dialog_rect, border_radius=10)
            pygame.draw.rect(screen, (50, 50, 50), dialog_rect, 2, border_radius=10)
        except pygame.error as e:
            raise RuntimeError(f"Failed to create dialog background: {str(e)}")

        # Title
        try:
            font = pygame.font.SysFont(None, 24)
            text = font.render("Eraser Size: " + str(eraser_size[0]), True, (0, 0, 0))
            screen.blit(text, (dialog_x + 20, dialog_y + 20))
        except Exception as e:
            print(f"Error rendering title: {str(e)}")

        # Slider with gesture support
        try:
            slider_rect = pygame.Rect(dialog_x + 20, dialog_y + 60, dialog_w - 40, 20)
            pygame.draw.rect(screen, (180, 180, 180), slider_rect, border_radius=5)
        except Exception as e:
            print(f"Error drawing slider: {str(e)}")

        # Close button with gesture support
        close_rect = pygame.Rect(dialog_x + dialog_w - 70, dialog_y + dialog_h - 40, 60, 30)
        
        # Get input position (mouse or gesture)
        mx, my = pygame.mouse.get_pos()
        if gesture_system:
            try:
                gesture_pos = gesture_system.get_index_tip_pos(screen.get_size())
                if gesture_pos:
                    mx, my = gesture_pos
            except Exception as e:
                print(f"Error getting gesture position: {str(e)}")

        # Visual feedback
        try:
            if close_rect.collidepoint(mx, my):
                pygame.draw.rect(screen, (80, 80, 80), close_rect, border_radius=5)
            else:
                pygame.draw.rect(screen, (115, 115, 115), close_rect, border_radius=5)
            
            close_text = font.render("Close", True, (255, 255, 255))
            screen.blit(close_text, (close_rect.x + 10, close_rect.y + 5))
        except Exception as e:
            print(f"Error drawing close button: {str(e)}")

        # Handle interactions
        finger_down = False
        if gesture_system:
            try:
                finger_down = gesture_system.is_finger_down()
            except Exception as e:
                print(f"Error checking finger down: {str(e)}")
        
        mouse_down = any(event.type == pygame.MOUSEBUTTONDOWN for event in events)
        interacting = finger_down or mouse_down

        if interacting:
            try:
                if slider_rect.collidepoint(mx, my):
                    eraser_size[0] = 1 + int((mx - slider_rect.x) / slider_rect.width * 49)
                    eraser_size[0] = max(1, min(50, eraser_size[0]))
                elif close_rect.collidepoint(mx, my):
                    show_dialog[0] = False
            except Exception as e:
                print(f"Error handling slider interaction: {str(e)}")

        # Draw slider handle after potential position update
        try:
            slider_pos = int((eraser_size[0] - 1) / 49 * (slider_rect.width - 20)) + slider_rect.x
            handle_rect = pygame.Rect(slider_pos, dialog_y + 55, 20, 30)
            pygame.draw.rect(screen, (115, 115, 115), handle_rect, border_radius=5)
        except Exception as e:
            print(f"Error drawing slider handle: {str(e)}")

        # Gesture-specific interactions
        if gesture_system:
            try:
                swipe = gesture_system.detect_swipe_gesture()
                if swipe == 'left' and eraser_size[0] > 1:
                    eraser_size[0] -= 1
                elif swipe == 'right' and eraser_size[0] < 50:
                    eraser_size[0] += 1
                
                # Pinch gesture for fine adjustment
                zoom_delta, _ = gesture_system.get_pinch_zoom_and_pan(screen.get_size())
                if abs(zoom_delta) > 0.1:
                    eraser_size[0] = max(1, min(50, eraser_size[0] + int(zoom_delta * 5)))
            except Exception as e:
                print(f"Error handling gesture interactions: {str(e)}")

        # Handle keyboard events
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                show_dialog[0] = False
            elif event.type == pygame.MOUSEBUTTONDOWN and close_rect.collidepoint(event.pos):
                show_dialog[0] = False
                
        if gesture_system and show_dialog[0]:
            try:
                tip_pos = gesture_system.get_index_tip_pos(screen.get_size())
                if tip_pos:
                    # Draw cursor on top of dialog
                    pygame.draw.circle(screen, (255, 0, 0), tip_pos, 15, 3)
                    pygame.draw.circle(screen, (255, 255, 255), tip_pos, 10, 2)
                    
                    if gesture_system.is_finger_down():
                        progress = gesture_system.get_button_hold_progress()
                        pygame.draw.arc(screen, (255, 0, 0),
                                       (tip_pos[0]-20, tip_pos[1]-20, 40, 40),
                                       -np.pi/2, -np.pi/2 + 2*np.pi*progress, 4)
            except Exception as e:
                print(f"Error drawing gesture cursor: {str(e)}")

        return slider_rect, handle_rect, close_rect

    except Exception as e:
        print(f"Error in draw_eraser_size_dialog: {str(e)}")
        raise


# --- LAYER CLASS DEFINITION ---
class Layer:
    def __init__(self, name, size, visible=True):
        """Initialize a drawing layer"""
        try:
            if not isinstance(name, str):
                raise ValueError("name must be a string")
            if not isinstance(size, (tuple, list)) or len(size) != 2:
                raise ValueError("size must be a tuple/list of 2 integers")
            if not isinstance(visible, bool):
                raise ValueError("visible must be a boolean")

            self.name = name
            self.visible = visible
            try:
                self.surface = pygame.Surface(size, pygame.SRCALPHA)
            except pygame.error as e:
                raise RuntimeError(f"Failed to create layer surface: {str(e)}")
            self.strokes = []  
        except Exception as e:
            print(f"Error initializing Layer: {str(e)}")
            raise


# --- LAYER MANAGEMENT SYSTEM ---
layer_add_debounced = [False]  # Global debounce flag for layer add button

def draw_layer_dialog(screen, layers, active_layer_idx, show_layer_dialog, events, layer_add_debounced, gesture_system=None):
    """Draw a dialog for managing layers"""
    try:
        # Input validation
        if not isinstance(screen, pygame.Surface):
            raise ValueError("screen must be a pygame.Surface")
        if not isinstance(layers, list) or not all(isinstance(l, Layer) for l in layers):
            raise ValueError("layers must be a list of Layer objects")
        if not isinstance(active_layer_idx, int) or active_layer_idx < 0 or active_layer_idx >= len(layers):
            raise ValueError("active_layer_idx must be a valid index into layers")
        if not isinstance(show_layer_dialog, list) or len(show_layer_dialog) < 1 or not isinstance(show_layer_dialog[0], bool):
            raise ValueError("show_layer_dialog must be a list containing a boolean")
        if not isinstance(events, list):
            raise ValueError("events must be a list of pygame events")
        if not isinstance(layer_add_debounced, list) or len(layer_add_debounced) < 1 or not isinstance(layer_add_debounced[0], bool):
            raise ValueError("layer_add_debounced must be a list containing a boolean")

        width, height = screen.get_size()
        dialog_w, dialog_h = 400, 380
        dialog_x = (width - dialog_w) // 2
        dialog_y = (height - dialog_h) // 2

        # Overlay
        try:
            overlay = pygame.Surface((width, height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 120))
            screen.blit(overlay, (0, 0))

            # Dialog container
            dialog_rect = pygame.Rect(dialog_x, dialog_y, dialog_w, dialog_h)
            pygame.draw.rect(screen, (230, 230, 230), dialog_rect, border_radius=12)
            pygame.draw.rect(screen, (50, 50, 50), dialog_rect, 2, border_radius=12)
        except pygame.error as e:
            raise RuntimeError(f"Failed to create dialog background: {str(e)}")

        # Title
        try:
            font = pygame.font.SysFont(None, 28)
            title = font.render('Layer Management', True, (0, 0, 0))
            screen.blit(title, (dialog_x + 20, dialog_y + 15))
        except Exception as e:
            print(f"Error rendering title: {str(e)}")

        font_sm = pygame.font.SysFont(None, 22)
        layer_y = dialog_y + 60
        layer_h = 40
        button_w, button_h = 28, 28

        # Get input position (mouse or gesture)
        mx, my = pygame.mouse.get_pos()
        if gesture_system:
            try:
                gesture_pos = gesture_system.get_index_tip_pos(screen.get_size())
                if gesture_pos:
                    mx, my = gesture_pos
            except Exception as e:
                print(f"Error getting gesture position: {str(e)}")

        # Draw each layer entry with gesture support
        for i, layer in enumerate(layers):
            try:
                entry_rect = pygame.Rect(dialog_x + 20, layer_y + i * (layer_h + 10), dialog_w - 40, layer_h)
                bg_color = (220, 240, 255) if i == active_layer_idx else (235, 235, 235)
                pygame.draw.rect(screen, bg_color, entry_rect, border_radius=6)
                pygame.draw.rect(screen, (120, 120, 120), entry_rect, 1, border_radius=6)

                # Layer name
                name_surf = font_sm.render(layer.name, True, (0, 0, 0))
                screen.blit(name_surf, (entry_rect.x + 10, entry_rect.y + 7))
                
                # Visibility button with hover effect
                vis_rect = pygame.Rect(entry_rect.right - 90, entry_rect.y + 6, button_w, button_h)
                vis_color = (100, 200, 100) if layer.visible else (200, 100, 100)
                if vis_rect.collidepoint(mx, my):
                    vis_color = (150, 250, 150) if layer.visible else (250, 150, 150)
                pygame.draw.rect(screen, vis_color, vis_rect, border_radius=4)
                
                try:
                    eye = pygame.image.load("asset/img/show.png").convert_alpha()
                    eye_off = pygame.image.load("asset/img/hide.png").convert_alpha()
                    show = pygame.transform.scale(eye, (24, 24))
                    hide = pygame.transform.scale(eye_off, (24, 24))
                    icon_to_draw = show if layer.visible else hide
                    screen.blit(icon_to_draw, (vis_rect.x + 3, vis_rect.y + 1))
                except Exception as e:
                    print(f"Error loading visibility icons: {str(e)}")

                # Remove button with hover effect
                rm_rect = pygame.Rect(entry_rect.right - 45, entry_rect.y + 6, button_w, button_h)
                rm_color = (220, 100, 100) if rm_rect.collidepoint(mx, my) else (200, 80, 80)
                pygame.draw.rect(screen, rm_color, rm_rect, border_radius=4)
                try:
                    rm_icon = pygame.image.load("asset/img/remove.png").convert_alpha()
                    rm_icon = pygame.transform.scale(rm_icon, (24, 24))
                    screen.blit(rm_icon, (rm_rect.x + 3, rm_rect.y + 1))
                except Exception as e:
                    print(f"Error loading remove icon: {str(e)}")
            except Exception as e:
                print(f"Error drawing layer entry {i}: {str(e)}")

        # Add Layer Button with gesture support
        try:
            add_btn_rect = pygame.Rect(dialog_x + 30, dialog_y + dialog_h - 60, 140, 36)
            add_btn_color = (120, 200, 120) if add_btn_rect.collidepoint(mx, my) else (100, 180, 100)
            pygame.draw.rect(screen, add_btn_color, add_btn_rect, border_radius=8)
            add_txt = font_sm.render('+ Add Layer', True, (255, 255, 255))
            screen.blit(add_txt, (add_btn_rect.x + 10, add_btn_rect.y + 6))
        except Exception as e:
            print(f"Error drawing add layer button: {str(e)}")

        # Close Button with gesture support
        try:
            close_btn_rect = pygame.Rect(dialog_x + dialog_w - 110, dialog_y + dialog_h - 60, 80, 36)
            close_btn_color = (140, 140, 140) if close_btn_rect.collidepoint(mx, my) else (120, 120, 120)
            pygame.draw.rect(screen, close_btn_color, close_btn_rect, border_radius=8)
            close_txt = font_sm.render('Close', True, (255, 255, 255))
            screen.blit(close_txt, (close_btn_rect.x + 18, close_btn_rect.y + 6))
        except Exception as e:
            print(f"Error drawing close button: {str(e)}")

        # Handle interactions
        finger_down = False
        if gesture_system:
            try:
                finger_down = gesture_system.is_finger_down()
            except Exception as e:
                print(f"Error checking finger down: {str(e)}")
        
        mouse_down = any(event.type == pygame.MOUSEBUTTONDOWN for event in events)
        interacting = finger_down or mouse_down

        if interacting:
            try:
                # Check layer buttons
                for i, layer in enumerate(layers):
                    entry_rect = pygame.Rect(dialog_x + 20, layer_y + i * (layer_h + 10), dialog_w - 40, layer_h)
                    vis_rect = pygame.Rect(entry_rect.right - 90, entry_rect.y + 6, button_w, button_h)
                    rm_rect = pygame.Rect(entry_rect.right - 45, entry_rect.y + 6, button_w, button_h)

                    if vis_rect.collidepoint(mx, my):
                        layer.visible = not layer.visible
                    elif rm_rect.collidepoint(mx, my) and len(layers) > 1:
                        del layers[i]
                        if active_layer_idx >= len(layers):
                            active_layer_idx = len(layers) - 1
                        return active_layer_idx  # Early return to avoid index error
                    elif entry_rect.collidepoint(mx, my):
                        active_layer_idx = i

                # Check action buttons
                if add_btn_rect.collidepoint(mx, my):
                    if not layer_add_debounced[0]:
                        try:
                            layers.append(Layer(f'Layer {len(layers)+1}', layers[0].surface.get_size()))
                            layer_add_debounced[0] = True
                        except Exception as e:
                            print(f"Error adding new layer: {str(e)}")
                elif close_btn_rect.collidepoint(mx, my):
                    show_layer_dialog[0] = False
            except Exception as e:
                print(f"Error handling layer dialog interactions: {str(e)}")

        # Handle keyboard events
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                show_layer_dialog[0] = False
                
        if gesture_system and show_layer_dialog[0]:
            try:
                tip_pos = gesture_system.get_index_tip_pos(screen.get_size())
                if tip_pos:
                    # Draw cursor on top of dialog
                    pygame.draw.circle(screen, (255, 0, 0), tip_pos, 15, 3)
                    pygame.draw.circle(screen, (255, 255, 255), tip_pos, 10, 2)
                    
                    if gesture_system.is_finger_down():
                        progress = gesture_system.get_button_hold_progress()
                        pygame.draw.arc(screen, (255, 0, 0),
                                       (tip_pos[0]-20, tip_pos[1]-20, 40, 40),
                                       -np.pi/2, -np.pi/2 + 2*np.pi*progress, 4)
            except Exception as e:
                print(f"Error drawing gesture cursor: {str(e)}")

        return active_layer_idx

    except Exception as e:
        print(f"Error in draw_layer_dialog: {str(e)}")
        raise


def draw_color_dialog(screen, selected_color, show_color_dialog, events, gesture_system=None):
    """Draw a color selection dialog with consistent styling and cursor support"""
    try:
        # Input validation
        if not isinstance(screen, pygame.Surface):
            raise ValueError("screen must be a pygame.Surface")
        if not isinstance(selected_color, list) or len(selected_color) < 1 or not isinstance(selected_color[0], (tuple, list)):
            raise ValueError("selected_color must be a list containing a color tuple")
        if not isinstance(show_color_dialog, list) or len(show_color_dialog) < 1 or not isinstance(show_color_dialog[0], bool):
            raise ValueError("show_color_dialog must be a list containing a boolean")
        if not isinstance(events, list):
            raise ValueError("events must be a list of pygame events")

        # Dialog dimensions and positioning (consistent with layer dialog)
        dialog_width, dialog_height = 400, 420  
        dialog_x = (screen.get_width() - dialog_width) // 2
        dialog_y = (screen.get_height() - dialog_height) // 2
        center_x, center_y = dialog_x + dialog_width // 2 - 30, dialog_y + 160
        radius = 100

        # Create overlay and dialog container with consistent styling
        try:
            # Semi-transparent overlay
            fade = pygame.Surface((screen.get_width(), screen.get_height()), pygame.SRCALPHA)
            fade.fill((0, 0, 0, 120))
            screen.blit(fade, (0, 0))

            # Dialog container (light gray with dark gray border)
            dialog_rect = pygame.Rect(dialog_x, dialog_y, dialog_width, dialog_height)
            pygame.draw.rect(screen, (230, 230, 230), dialog_rect, border_radius=12)
            pygame.draw.rect(screen, (50, 50, 50), dialog_rect, 2, border_radius=12)
        except pygame.error as e:
            raise RuntimeError(f"Failed to create dialog background: {str(e)}")

        # Title with consistent styling
        try:
            font = pygame.font.SysFont(None, 28)  # Same as layer dialog
            title = font.render("Pick a Color", True, (0, 0, 0))
            screen.blit(title, (dialog_x + 20, dialog_y + 15))  # Same positioning as layer dialog
        except Exception as e:
            print(f"Error rendering title: {str(e)}")

        # Color wheel
        try:
            color_wheel_rect = pygame.Rect(center_x - radius, center_y - radius, radius*2, radius*2)
            for y in range(-radius, radius):
                for x in range(-radius, radius):
                    dx, dy = x, y
                    dist = math.sqrt(dx ** 2 + dy ** 2)
                    if dist <= radius:
                        angle = (math.atan2(dy, dx) + math.pi) / (2 * math.pi)
                        sat = dist / radius
                        r, g, b = [int(c * 255) for c in colorsys.hsv_to_rgb(angle, sat, 1)]
                        screen.set_at((center_x + x, center_y + y), (r, g, b))
        except Exception as e:
            print(f"Error drawing color wheel: {str(e)}")

        # Brightness slider
        try:
            gray_x = center_x + radius + 30
            gray_y = center_y - radius
            gray_width = 20
            gray_height = radius * 2
            brightness_slider_rect = pygame.Rect(gray_x, gray_y, gray_width, gray_height)
            for i in range(gray_height):
                brightness = i / gray_height
                val = int(brightness * 255)
                pygame.draw.rect(screen, (val, val, val), (gray_x, gray_y + i, gray_width, 1))
        except Exception as e:
            print(f"Error drawing brightness slider: {str(e)}")

        # Current color preview
        try:
            pygame.draw.rect(screen, selected_color[0], (dialog_x + 40, dialog_y + dialog_height - 100, 50, 50), border_radius=5)
            pygame.draw.rect(screen, (100, 100, 100), (dialog_x + 40, dialog_y + dialog_height - 100, 50, 50), 2, border_radius=5)

            hex_code = '#{:02X}{:02X}{:02X}'.format(*selected_color[0])
            hex_text = add_text(hex_code, 18, 'Black', 0, 0)
            screen.blit(hex_text, (dialog_x + 100, dialog_y + dialog_height - 85))
        except Exception as e:
            print(f"Error drawing color preview: {str(e)}")

        # Close button (consistent with layer dialog)
        close_rect = pygame.Rect(dialog_x + dialog_width - 110, dialog_y + dialog_height - 60, 80, 36)
        
        # Get input position (mouse or gesture)
        mx, my = pygame.mouse.get_pos()
        close_hovered = False
        if gesture_system:
            try:
                gesture_pos = gesture_system.get_index_tip_pos(screen.get_size())
                if gesture_pos:
                    mx, my = gesture_pos
                    close_hovered = close_rect.collidepoint(mx, my)
            except Exception as e:
                print(f"Error getting gesture position: {str(e)}")

        # Visual feedback for close button
        try:
            if close_rect.collidepoint(mx, my) or close_hovered:
                pygame.draw.rect(screen, (80, 80, 80), close_rect, border_radius=8)
            else:
                pygame.draw.rect(screen, (120, 120, 120), close_rect, border_radius=8)
            
            close_label = font.render("Close", True, (255, 255, 255))
            screen.blit(close_label, (close_rect.x + 18, close_rect.y + 6))
        except Exception as e:
            print(f"Error drawing close button: {str(e)}")

        # Handle interactions
        finger_down = False
        if gesture_system:
            try:
                finger_down = gesture_system.is_finger_down()
            except Exception as e:
                print(f"Error checking finger down: {str(e)}")
        
        mouse_down = any(event.type == pygame.MOUSEBUTTONDOWN for event in events)
        interacting = finger_down or mouse_down

        if interacting:
            try:
                dx, dy = mx - center_x, my - center_y
                dist = math.sqrt(dx ** 2 + dy ** 2)

                if dist <= radius:  # Color wheel selection
                    angle = (math.atan2(dy, dx) + math.pi) / (2 * math.pi)
                    sat = dist / radius
                    r, g, b = [int(c * 255) for c in colorsys.hsv_to_rgb(angle, sat, 1)]
                    selected_color[0] = (r, g, b)
                elif brightness_slider_rect.collidepoint(mx, my):  # Brightness slider
                    brightness = (my - gray_y) / gray_height
                    val = int(brightness * 255)
                    selected_color[0] = (val, val, val)
                elif close_rect.collidepoint(mx, my):  # Close button
                    show_color_dialog[0] = False
            except Exception as e:
                print(f"Error handling color selection: {str(e)}")

        # Gesture-specific interactions
        if gesture_system:
            try:
                swipe = gesture_system.detect_swipe_gesture()
                if swipe == 'left':
                    h, s, v = colorsys.rgb_to_hsv(*selected_color[0])
                    h = (h - 0.05) % 1.0
                    selected_color[0] = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, s, v))
                elif swipe == 'right':
                    h, s, v = colorsys.rgb_to_hsv(*selected_color[0])
                    h = (h + 0.05) % 1.0
                    selected_color[0] = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, s, v))
                
                if gesture_system.detect_circle_gesture():
                    selected_color[0] = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
            except Exception as e:
                print(f"Error handling gesture interactions: {str(e)}")

        # Handle keyboard events
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                show_color_dialog[0] = False

        if gesture_system:
            try:
                tip_pos = gesture_system.get_index_tip_pos(screen.get_size())
                if tip_pos:
                # Always draw gesture cursor regardless of show_color_dialog
                    pygame.draw.circle(screen, (255, 0, 0), tip_pos, 15, 3)
                    pygame.draw.circle(screen, (255, 255, 255), tip_pos, 10, 2)

                if gesture_system.is_finger_down():
                    try:
                        progress = gesture_system.get_button_hold_progress()
                        pygame.draw.arc(
                            screen, (255, 0, 0),
                            (tip_pos[0] - 20, tip_pos[1] - 20, 40, 40),
                            -np.pi / 2,
                            -np.pi / 2 + 2 * np.pi * progress,
                            4
                        )
                    except Exception as arc_error:
                        print(f"Error drawing hold progress arc: {arc_error}")
            except Exception as e:
                print(f"Error drawing gesture cursor: {str(e)}")



    except Exception as e:
        print(f"Error in draw_color_dialog: {str(e)}")
        raise
   

def draw_brush_texture_dialog(screen, brush_textures, show_dialog, events, selected_color=(0, 0, 0), gesture_system=None):
    """Draw a dialog for selecting brush textures with consistent styling and cursor support"""
    try:
        # Input validation
        if not isinstance(screen, pygame.Surface):
            raise ValueError("screen must be a pygame.Surface")
        if not isinstance(brush_textures, list) or not all(isinstance(t, pygame.Surface) for t in brush_textures):
            raise ValueError("brush_textures must be a list of pygame.Surface objects")
        if not isinstance(show_dialog, list) or len(show_dialog) < 1 or not isinstance(show_dialog[0], bool):
            raise ValueError("show_dialog must be a list containing a boolean")
        if not isinstance(selected_color, (tuple, list)) or len(selected_color) != 3:
            raise ValueError("selected_color must be a tuple/list of 3 integers (RGB)")
        if not isinstance(events, list):
            raise ValueError("events must be a list of pygame events")

        # Dialog dimensions and positioning (consistent with layer dialog)
        width, height = screen.get_size()
        dialog_w, dialog_h = 400, 380
        dialog_x = (width - dialog_w) // 2
        dialog_y = (height - dialog_h) // 2

        # Create overlay and dialog container with consistent styling
        try:
            # Semi-transparent overlay
            overlay = pygame.Surface((width, height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 120))
            screen.blit(overlay, (0, 0))

            # Dialog container (light gray with dark gray border)
            dialog_rect = pygame.Rect(dialog_x, dialog_y, dialog_w, dialog_h)
            pygame.draw.rect(screen, (230, 230, 230), dialog_rect, border_radius=12)
            pygame.draw.rect(screen, (50, 50, 50), dialog_rect, 2, border_radius=12)
        except pygame.error as e:
            raise RuntimeError(f"Failed to create dialog background: {str(e)}")

        # Title with consistent styling
        try:
            font = pygame.font.SysFont(None, 28)  # Same as layer dialog
            title = font.render("Choose Brush Texture", True, (0, 0, 0))
            screen.blit(title, (dialog_x + 20, dialog_y + 15))  # Same positioning as layer dialog
        except Exception as e:
            print(f"Error rendering title: {str(e)}")

        # Close button (consistent with layer dialog)
        close_rect = pygame.Rect(dialog_x + dialog_w - 110, dialog_y + dialog_h - 60, 80, 36)
        
        # Get input position (mouse or gesture)
        mx, my = pygame.mouse.get_pos()
        close_hovered = False
        if gesture_system:
            try:
                gesture_pos = gesture_system.get_index_tip_pos(screen.get_size())
                if gesture_pos:
                    mx, my = gesture_pos
                    close_hovered = close_rect.collidepoint(mx, my)
            except Exception as e:
                print(f"Error getting gesture position: {str(e)}")

        # Visual feedback for close button
        try:
            if close_rect.collidepoint(mx, my) or close_hovered:
                pygame.draw.rect(screen, (80, 80, 80), close_rect, border_radius=8)
            else:
                pygame.draw.rect(screen, (120, 120, 120), close_rect, border_radius=8)
            
            close_text = font.render("Close", True, (255, 255, 255))
            screen.blit(close_text, (close_rect.x + 18, close_rect.y + 6))
        except Exception as e:
            print(f"Error drawing close button: {str(e)}")

        # Texture selection
        img_w, img_h = 64, 64
        spacing = 10
        total_w = 5 * img_w + 4 * spacing
        start_x = dialog_x + (dialog_w - total_w) // 2
        y_img = dialog_y + 60

        selected_idx = None
        hovered_idx = None

        for i, img in enumerate(brush_textures):
            try:
                x_img = start_x + i * (img_w + spacing)
                img_rect = pygame.Rect(x_img, y_img, img_w, img_h)
                
                # Create colored version
                colored_img = img.copy()
                try:
                    colored_img.fill(selected_color, special_flags=pygame.BLEND_MULT)
                    screen.blit(colored_img, (x_img, y_img))
                except Exception as e:
                    print(f"Error coloring texture {i}: {str(e)}")
                
                # Highlight if hovered
                if img_rect.collidepoint(mx, my):
                    hovered_idx = i
                    pygame.draw.rect(screen, (100, 180, 255), img_rect, 3, border_radius=8)
                else:
                    pygame.draw.rect(screen, (180, 180, 180), img_rect, 2, border_radius=8)
            except Exception as e:
                print(f"Error drawing texture {i}: {str(e)}")

        # Handle interactions
        finger_down = False
        if gesture_system:
            try:
                finger_down = gesture_system.is_finger_down()
            except Exception as e:
                print(f"Error checking finger down: {str(e)}")
        
        mouse_down = any(event.type == pygame.MOUSEBUTTONDOWN for event in events)
        interacting = finger_down or mouse_down

        if interacting:
            try:
                if close_rect.collidepoint(mx, my):
                    show_dialog[0] = False
                    return None
                if hovered_idx is not None:
                    show_dialog[0] = False
                    return hovered_idx
            except Exception as e:
                print(f"Error handling texture selection: {str(e)}")

        # Gesture-specific interactions
        if gesture_system:
            try:
                swipe = gesture_system.detect_swipe_gesture()
                if swipe == 'left':
                    return (selected_idx - 1) % len(brush_textures) if selected_idx is not None else None
                elif swipe == 'right':
                    return (selected_idx + 1) % len(brush_textures) if selected_idx is not None else None
            except Exception as e:
                print(f"Error handling gesture swipe: {str(e)}")

        # Handle keyboard events
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                show_dialog[0] = False
                return None

        # Draw gesture cursor (consistent with layer dialog)
        if gesture_system and show_dialog[0]:
            try:
                tip_pos = gesture_system.get_index_tip_pos(screen.get_size())
                if tip_pos:
                    # Draw cursor on top of dialog
                    pygame.draw.circle(screen, (255, 0, 0), tip_pos, 15, 3)
                    pygame.draw.circle(screen, (255, 255, 255), tip_pos, 10, 2)
                    
                    if gesture_system.is_finger_down():
                        progress = gesture_system.get_button_hold_progress()
                        pygame.draw.arc(screen, (255, 0, 0),
                                       (tip_pos[0]-20, tip_pos[1]-20, 40, 40),
                                       -np.pi/2, -np.pi/2 + 2*np.pi*progress, 4)
            except Exception as e:
                print(f"Error drawing gesture cursor: {str(e)}")

        return None



    except Exception as e:
        print(f"Error in draw_brush_texture_dialog: {str(e)}")
        raise

def draw_brush_stroke(canvas_surface, pos, brush_size, brush_color, brush_texture=None):
    """Draw a single brush stroke at the given position"""
    try:
        if not isinstance(canvas_surface, pygame.Surface):
            raise ValueError("canvas_surface must be a pygame.Surface")
        if not isinstance(pos, (tuple, list)) or len(pos) != 2:
            raise ValueError("pos must be a tuple/list of 2 integers")
        if not isinstance(brush_size, int) or brush_size <= 0:
            raise ValueError("brush_size must be a positive integer")
        if not isinstance(brush_color, (tuple, list)) or len(brush_color) != 3:
            raise ValueError("brush_color must be a tuple/list of 3 integers (RGB)")

        x, y = pos

        if brush_texture:
            try:
                # Use improved per-pixel colorization
                colored_texture = apply_color_to_texture(brush_texture, brush_color, brush_size)
                canvas_surface.blit(colored_texture, (x - brush_size // 2, y - brush_size // 2))
            except Exception as e:
                print(f"Error drawing textured brush stroke: {str(e)}")
                # Fall back to simple circle if texture fails
                pygame.draw.circle(canvas_surface, brush_color, (x, y), brush_size // 2)
        else:
            # Draw a simple colored circle
            pygame.draw.circle(canvas_surface, brush_color, (x, y), brush_size // 2)

    except Exception as e:
        print(f"Error in draw_brush_stroke: {str(e)}")
        raise


def push_undo_state(canvas_surface, undo_stack, redo_stack, max_undo=20):
    """Save the current canvas state to the undo stack"""
    try:
        if not isinstance(canvas_surface, pygame.Surface):
            raise ValueError("canvas_surface must be a pygame.Surface")
        if not isinstance(undo_stack, list):
            raise ValueError("undo_stack must be a list")
        if not isinstance(redo_stack, list):
            raise ValueError("redo_stack must be a list")
        if not isinstance(max_undo, int) or max_undo <= 0:
            raise ValueError("max_undo must be a positive integer")

        # Save a copy of the current canvas state
        try:
            undo_stack.append(canvas_surface.copy())
        except pygame.error as e:
            raise RuntimeError(f"Failed to copy canvas surface: {str(e)}")
        
        # Limit undo stack size to prevent memory issues
        if len(undo_stack) > max_undo:
            undo_stack.pop(0)
        
        # Clear redo stack when new action is performed
        redo_stack.clear()
    
    except Exception as e:
        print(f"Error in push_undo_state: {str(e)}")
        raise


def undo_canvas(canvas_surface, undo_stack, redo_stack):
    """Undo the last drawing operation on canvas"""
    try:
        if not isinstance(canvas_surface, pygame.Surface):
            raise ValueError("canvas_surface must be a pygame.Surface")
        if not isinstance(undo_stack, list):
            raise ValueError("undo_stack must be a list")
        if not isinstance(redo_stack, list):
            raise ValueError("redo_stack must be a list")

        if undo_stack:
            # Save current state to redo stack
            try:
                redo_stack.append(canvas_surface.copy())
            except pygame.error as e:
                raise RuntimeError(f"Failed to copy canvas surface: {str(e)}")
            
            # Restore previous state
            prev_state = undo_stack.pop()
            try:
                canvas_surface.fill((255, 255, 255))  # Clear canvas
                canvas_surface.blit(prev_state, (0, 0))  # Restore previous state
            except pygame.error as e:
                raise RuntimeError(f"Failed to restore canvas state: {str(e)}")
            
            return True
 
        return False
    except Exception as e:
        print(f"Error in undo_canvas: {str(e)}")
        return False


def redo_canvas(canvas_surface, undo_stack, redo_stack):
    """Redo the last undone action on canvas"""
    try:
        if not isinstance(canvas_surface, pygame.Surface):
            raise ValueError("canvas_surface must be a pygame.Surface")
        if not isinstance(undo_stack, list):
            raise ValueError("undo_stack must be a list")
        if not isinstance(redo_stack, list):
            raise ValueError("redo_stack must be a list")

        if redo_stack:
            # Save current state to undo stack
            try:
                undo_stack.append(canvas_surface.copy())
            except pygame.error as e:
                raise RuntimeError(f"Failed to copy canvas surface: {str(e)}")
            
            # Restore next state
            next_state = redo_stack.pop()
            try:
                canvas_surface.fill((255, 255, 255))  # Clear canvas
                canvas_surface.blit(next_state, (0, 0))  # Restore next state
            except pygame.error as e:
                raise RuntimeError(f"Failed to restore canvas state: {str(e)}")
            return True
        return False
    except Exception as e:
        print(f"Error in redo_canvas: {str(e)}")
        return False


def apply_color_to_texture(texture, color, size):
    """Apply color to a texture while preserving its alpha pattern"""
    try:
        if not isinstance(texture, pygame.Surface):
            raise ValueError("texture must be a pygame.Surface")
        if not isinstance(color, (tuple, list)) or len(color) != 3:
            raise ValueError("color must be a tuple/list of 3 integers (RGB)")
        if not isinstance(size, int) or size <= 0:
            raise ValueError("size must be a positive integer")

        # Scale the texture to desired size
        try:
            scaled = pygame.transform.smoothscale(texture, (size, size)).convert_alpha()
        except pygame.error as e:
            raise RuntimeError(f"Failed to scale texture: {str(e)}")
        
        # Create a colored version
        try:
            colored = pygame.Surface((size, size), pygame.SRCALPHA)
        except pygame.error as e:
            raise RuntimeError(f"Failed to create colored surface: {str(e)}")
        
        # Apply color while preserving original alpha
        try:
            for x in range(size):
                for y in range(size):
                    _, _, _, alpha = scaled.get_at((x, y))
                    if alpha > 0:  # Only color non-transparent pixels
                        # Blend the color with the texture's existing color
                        r = min(255, color[0])
                        g = min(255, color[1])
                        b = min(255, color[2])
                        colored.set_at((x, y), (r, g, b, alpha))
        except pygame.error as e:
            raise RuntimeError(f"Failed to color texture pixels: {str(e)}")
        
        return colored
    except Exception as e:
        print(f"Error in apply_color_to_texture: {str(e)}")
        raise
    
def save_draft(layers, active_layer_idx, draft_folder="drafts"):
    """Save the current drawing as a draft in JSON format"""
    try:
        # Create drafts folder if it doesn't exist
        if not os.path.exists(draft_folder):
            os.makedirs(draft_folder)
            
        # Generate timestamp for filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{draft_folder}/draft_{timestamp}.json"
        
        # Prepare data to save
        draft_data = {
            "timestamp": timestamp,
            "active_layer": active_layer_idx,
            "layers": []
        }
        
        # Convert each layer to a serializable format
        for layer in layers:
            # Get all pixel data as bytes
            pixel_bytes = pygame.image.tostring(layer.surface, 'RGBA')
            
            # Compress the data
            compressed = zlib.compress(pixel_bytes)
            
            # Convert to base64 for JSON serialization
            encoded = base64.b64encode(compressed).decode('ascii')
            
            layer_data = {
                "name": layer.name,
                "visible": layer.visible,
                "width": layer.surface.get_width(),
                "height": layer.surface.get_height(),
                "pixels": encoded  # Store compressed, encoded pixel data
            }
            
            draft_data["layers"].append(layer_data)
        
        # Save to JSON file
        with open(filename, 'w') as f:
            json.dump(draft_data, f, indent=2)
            
        return True
    except Exception as e:
        print(f"Error saving draft: {e}")
        return False
            
