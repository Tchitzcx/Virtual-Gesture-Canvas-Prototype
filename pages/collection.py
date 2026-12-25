from asyncio import events
from fileinput import filename
from importlib.resources import files
import pygame
import sys 
from sys import exit
from utils import *
from canvas import canvas
from gesturesystem import *
import time
import numpy as np
import os


class SimpleGestureSystem:
    """Fallback when real gesture system fails"""
    def __init__(self):
        self.last_gesture_type = None
    
    def process_frame(self):
        return False, (0, 0)
    
    def camera_available(self):
        return False
    
    def cleanup(self):
        pass
    def reset_gesture_states(self):
        self.last_gesture_type = None
    def get_index_finger_pos(self):
        return None
def collection(screen, clock, gesture_system=None):
    """
    Collection screen with scrollable draft display and gesture scrolling
    
    Args:
        screen: The pygame surface to draw on
        clock: The pygame clock for frame rate control
        gesture_system: Optional gesture system instance to reuse (will create new if None)
    """
    
     # Initialize or reuse gesture system
    if gesture_system is None or not hasattr(gesture_system, 'camera_available') or not gesture_system.camera_available():
        try:
            from gesturesystem import init_gesture_system
            gesture_system = init_gesture_system((800, 30, 47, 47))
        except Exception as e:
            print(f"Gesture system init failed: {e}")
            gesture_system = SimpleGestureSystem()
    # Screen setup
    width, height = screen.get_size()
    background = pygame.Surface((width, height))
    background.fill('White')
    heading = add_text('Collections', 30, 'Black', 350, 30)
    add_icon = add_image('asset/img/add_button.png', 'add_icon', 50, 50)
    exit_icon = add_image('asset/img/exit_button.png', 'exit_icon', 50, 50)
    
   

    # JSON file display parameters
    JSON_FOLDER = "json"
    ITEMS_PER_ROW = 5
    ITEM_WIDTH = 200
    ITEM_HEIGHT = 200
    ITEM_MARGIN = 30
    START_Y = 100
    SCROLL_SPEED = 20
    scroll_offset = 0
    max_scroll = 0
    scroll_velocity = 0
    SCROLL_FRICTION = 0.9
    last_scroll_time = 0

    # Gesture system
    
    # State variables
    gesture_state = {
        'active': False,
        'type': None,
        'start_time': 0,
        'progress': 0,
        'target': None,
        'position': (0, 0),
        'scroll_start': None,
        'last_gesture_check': 0,
        'gesture_cooldown': 0.2,
        'draft_hold': {
            'active': False,
            'start_time': 0,
            'draft_name': None,
            'position': (0, 0),
            'preview_surface': None
        }
    }
    selected_draft = [None]
    draft_rects = []
    GESTURE_HOLD_TIME = 1.5
    FEEDBACK_RADIUS = 30
    PREVIEW_HOLD_TIME = 0.5  # Time to show preview
    PREVIEW_SIZE = (200, 200)  # Size of draft preview

   
    def get_image_files():
        """Get list of PNG files in the folder"""
        IMAGE_FOLDER = "json"  
        if not os.path.exists(IMAGE_FOLDER):
            os.makedirs(IMAGE_FOLDER)
        files = [f for f in os.listdir(IMAGE_FOLDER) if f.endswith('.png')]
        # Calculate max scroll based on number of items
        nonlocal max_scroll
        rows = len(files) // ITEMS_PER_ROW + (1 if len(files) % ITEMS_PER_ROW else 0)
        content_height = START_Y + rows * (ITEM_HEIGHT + ITEM_MARGIN) - height
        max_scroll = max(0, content_height)
        return files
    def draw_image_items(screen, image_files, finger_pos):
        """Draw the image file items grid with scroll support"""
        nonlocal selected_draft, draft_rects, scroll_offset
        draft_rects = []
        font = pygame.font.SysFont(None, 24)
    
    # Create a surface for the scrollable content
        rows = len(image_files) // ITEMS_PER_ROW + (1 if len(image_files) % ITEMS_PER_ROW else 0)
        content_height = START_Y + rows * (ITEM_HEIGHT + ITEM_MARGIN)
        content_surface = pygame.Surface((width, content_height), pygame.SRCALPHA)
        content_surface.fill((0, 0, 0, 0))
    
    # Draw heading on fixed position
        screen.blit(heading, (350, 30))

        for i, filename in enumerate(image_files):
            row = i // ITEMS_PER_ROW
            col = i % ITEMS_PER_ROW
        
            x = ITEM_MARGIN + col * (ITEM_WIDTH + ITEM_MARGIN)
            y = START_Y + row * (ITEM_HEIGHT + ITEM_MARGIN) - scroll_offset
            item_rect = pygame.Rect(x, y, ITEM_WIDTH, ITEM_HEIGHT)
            draft_rects.append((filename, item_rect))
        
        # Only draw items that are visible
            if y + ITEM_HEIGHT > 0 and y < height:
                # Draw item background
                is_selected = selected_draft[0] == filename
                bg_color = (200, 230, 255) if is_selected else (230, 230, 230)
                border_color = (100, 180, 255) if is_selected else (180, 180, 180)
            
                pygame.draw.rect(content_surface, bg_color, 
                           (x, y + scroll_offset, ITEM_WIDTH, ITEM_HEIGHT), 
                           border_radius=10)
                pygame.draw.rect(content_surface, border_color, 
                           (x, y + scroll_offset, ITEM_WIDTH, ITEM_HEIGHT), 
                           2, border_radius=10)
            
            # Draw filename
                truncated = filename if len(filename) < 20 else filename[:17] + "..."
                name_text = font.render(truncated, True, (0, 0, 0))
                content_surface.blit(name_text, (x + 10, y + 10 + scroll_offset))
            
                preview_rect = pygame.Rect(x + 10, y + 40 + scroll_offset, 
                                         ITEM_WIDTH - 20, ITEM_HEIGHT - 60)
            # Load and draw image preview
                try:
                    img_path = os.path.join("json", filename)  # Change folder as needed
                    img = pygame.image.load(img_path).convert_alpha()
                
                # Scale image to fit preview area while maintaining aspect ratio
                   
                
                # Calculate scaling while maintaining aspect ratio
                    img_ratio = img.get_width() / img.get_height()
                    preview_ratio = preview_rect.width / preview_rect.height
                
                    if img_ratio > preview_ratio:
                    # Image is wider than preview area
                        scale = preview_rect.width / img.get_width()
                    else:
                    # Image is taller than preview area
                        scale = preview_rect.height / img.get_height()
                
                    new_width = int(img.get_width() * scale)
                    new_height = int(img.get_height() * scale)
                    scaled_img = pygame.transform.smoothscale(img, (new_width, new_height))
                
                # Center the scaled image in the preview area
                    offset_x = (preview_rect.width - new_width) // 2
                    offset_y = (preview_rect.height - new_height) // 2
                
                    content_surface.blit(scaled_img, 
                                   (preview_rect.x + offset_x, 
                                    preview_rect.y + offset_y))
                
                except Exception as e:
                    print(f"Error loading image {filename}: {e}")
                # Draw error placeholder
                    pygame.draw.rect(content_surface, (255, 200, 200), preview_rect)
                    error_text = font.render("Error", True, (255, 0, 0))
                    content_surface.blit(error_text, 
                                   (preview_rect.centerx - error_text.get_width()//2,
                                    preview_rect.centery - error_text.get_height()//2))
    
    # Draw the scrollable content
        screen.blit(content_surface, (0, scroll_offset))

    # Draw highlights and tooltips
        if finger_pos:
            for filename, rect in draft_rects:
                if rect.collidepoint(finger_pos):
                    pygame.draw.rect(screen, (100, 180, 255, 150), 
                               (rect.x, rect.y, rect.width, rect.height), 
                               border_radius=10)
                
                # Show tooltip
                    tooltip = pygame.Surface((ITEM_WIDTH - 40, 40), pygame.SRCALPHA)
                    tooltip.fill((0, 0, 0, 180))
                    tip_text = font.render("Hold to preview", True, (255, 255, 255))
                    tooltip.blit(tip_text, (tooltip.get_width()//2 - tip_text.get_width()//2,
                                      tooltip.get_height()//2 - tip_text.get_height()//2))
                    screen.blit(tooltip, (rect.x + 20, rect.y - 50))

    def show_message(screen, message, duration=2.0):
        """Show a temporary message on screen"""
        font = pygame.font.SysFont(None, 36)
        text = font.render(message, True, (255, 255, 255))
        text_rect = text.get_rect(center=(screen.get_width()//2, screen.get_height()//2))
        
        bg = pygame.Surface((text_rect.width + 40, text_rect.height + 20), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 180))
        
        screen.blit(bg, (text_rect.x - 20, text_rect.y - 10))
        screen.blit(text, text_rect)
        pygame.display.flip()
        
        start_time = time.time()
        while time.time() - start_time < duration:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
            pygame.time.delay(50)

    def show_image_preview(screen, filename, position):
        """Show a preview of the image at the given position"""
        try:
        # Load the image
            img_path = os.path.join("json", filename)
            img = pygame.image.load(img_path).convert_alpha()
        
        # Create dialog surface
            dialog_width = min(800, img.get_width() + 60)
            dialog_height = min(600, img.get_height() + 80)
            dialog = pygame.Surface((dialog_width, dialog_height), pygame.SRCALPHA)
            dialog.fill((245, 245, 250, 250))
        
        # Draw border
            pygame.draw.rect(dialog, (220, 220, 235, 255), 
                        pygame.Rect(0, 0, dialog_width, dialog_height), 
                        border_radius=15)
            pygame.draw.rect(dialog, (180, 180, 200, 255), 
                        pygame.Rect(0, 0, dialog_width, dialog_height), 
                        2, border_radius=15)
        # Scale image to fit dialog
            max_img_width = dialog_width - 40
            max_img_height = dialog_height - 80
            scale = min(max_img_width / img.get_width(), max_img_height / img.get_height(), 1.0)
            scaled_img = pygame.transform.smoothscale(img, 
                                                (int(img.get_width() * scale), 
                                                 int(img.get_height() * scale)))
        
        # Center image in dialog
            img_x = (dialog_width - scaled_img.get_width()) // 2
            img_y = 20
        
        # Draw image with border
            pygame.draw.rect(dialog, (255, 255, 255), 
                       (img_x - 5, img_y - 5, 
                        scaled_img.get_width() + 10, 
                        scaled_img.get_height() + 10), 
                       border_radius=8)
            dialog.blit(scaled_img, (img_x, img_y))
        
        # Draw filename
            font = pygame.font.SysFont('Arial', 16, bold=True)
            truncated = filename if len(filename) < 30 else filename[:27] + "..."
            name_text = font.render(truncated, True, (40, 40, 60))
            dialog.blit(name_text, 
                    (dialog_width//2 - name_text.get_width()//2, 
                    dialog_height - 30))
            dialog_x = min(max(position[0] - dialog_width//2, 10), 
                    width - dialog_width - 10)
            dialog_y = min(max(position[1] - 20, 10), 
                    height - dialog_height - 10)

            shadow = pygame.Surface((dialog_width + 6, dialog_height + 6), pygame.SRCALPHA)
            shadow.fill((0, 0, 0, 100))
            screen.blit(shadow, (dialog_x - 3, dialog_y - 3))
            screen.blit(dialog, (dialog_x, dialog_y))
            return pygame.Rect(dialog_x, dialog_y, dialog_width, dialog_height)
    
            
        except Exception as e:
            print(f"Error showing image preview: {e}")
            show_message(screen, f"Error loading image: {str(e)}")

    
    

    def draw(screen, events):
        nonlocal gesture_system, gesture_state, selected_draft, scroll_offset, scroll_velocity, last_scroll_time
        finger_pos = None
        preview_dialog_rect = None
        # Handle scroll events
        current_time = time.time()
        delta_time = current_time - last_scroll_time if last_scroll_time else 0.016
        last_scroll_time = current_time
        
        for event in events:
            if event.type == pygame.MOUSEWHEEL:
                scroll_velocity -= event.y * SCROLL_SPEED * 2
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left mouse button
                    gesture_state['scroll_start'] = pygame.mouse.get_pos()
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:  # Left mouse button
                    gesture_state['scroll_start'] = None
            elif event.type == pygame.MOUSEMOTION:
                if gesture_state['scroll_start']:
                    _, start_y = gesture_state['scroll_start']
                    _, current_y = pygame.mouse.get_pos()
                    scroll_velocity = (start_y - current_y) * 0.5
                    gesture_state['scroll_start'] = (_, current_y)
        
        # Apply scroll velocity
        scroll_offset += scroll_velocity
        scroll_offset = max(0, min(scroll_offset, max_scroll))
        scroll_velocity *= SCROLL_FRICTION
        if abs(scroll_velocity) < 0.5:
            scroll_velocity = 0

        # Draw background
        screen.fill('White')
        
        # Check camera availability
        #if not is_camera_available():
            #dialog = pygame.Surface((400, 140), pygame.SRCALPHA)
            #dialog.fill((240, 80, 80, 230))
            #pygame.draw.rect(dialog, (120, 0, 0), (0, 0, 400, 140), 4, border_radius=14)
            #font = pygame.font.SysFont(None, 28)
            #msg = font.render("Camera not available!", True, (255, 255, 255))
            #dialog.blit(msg, (200 - msg.get_width()//2, 50))
            #.blit(dialog, ((width-400)//2, (height-140)//2))
            #return

        # Get finger position
        finger_cam_pos = get_index_finger_pos()
        if finger_cam_pos:
            finger_pos = (int(finger_cam_pos[0] * width / 640), 
                         int(finger_cam_pos[1] * height / 480))

        # Get current gesture
        gesture_triggered, tip_pos = gesture_system.process_frame()
        gesture_type = gesture_system.last_gesture_type or get_gesture_type()

        
        # Update draft selection
        if finger_pos:
            selected_draft[0] = None
            for filename, rect in draft_rects:
                if rect.collidepoint(finger_pos):
                    selected_draft[0] = filename
                    break

        # Draw drafts
        image_files = get_image_files()
        draw_image_items(screen, image_files, finger_pos)

        # Handle gesture detection
        if finger_pos:
            # Handle peace sign gesture (for exit)
            if gesture_type == 'peace' and not gesture_state['active'] and abs(scroll_velocity) < 5:
                if finger_pos[0] < width - 100:  # Don't trigger exit near scrollbar

                    gesture_state.update({
                        'active': True,
                        'type': 'peace',
                        'start_time': current_time,
                        'progress': 0,
                        'target': 'exit',
                        'position': finger_pos
                    })
            
            # Handle 'o' gesture for new canvas
            elif gesture_type == 'o' and not gesture_state['active'] and abs(scroll_velocity) < 5:
                if finger_pos[0] < width - 50:  # Don't trigger near right edge
                    gesture_state.update({
                        'active': True,
                        'type': 'o',
                        'start_time': current_time,
                        'progress': 0,
                        'target': 'new_canvas',
                        'position': finger_pos
                    })
            
            # Handle scroll gestures
            elif gesture_type == 'scroll_down':
                scroll_velocity = -SCROLL_SPEED * 2
            elif gesture_type == 'scroll_up':
                scroll_velocity = SCROLL_SPEED * 2
            
            # Handle draft hold preview
            if not gesture_state['active'] and abs(scroll_velocity) < 5:
                for filename, rect in draft_rects:
                    if rect.collidepoint(finger_pos):
                        if not gesture_state['draft_hold']['active']:
                            gesture_state['draft_hold'].update({
                                'active': True,
                                'start_time': current_time,
                                'draft_name': filename,
                                'position': finger_pos
                            })
                        break
                else:
                    gesture_state['draft_hold']['active'] = False

        # Show preview if holding long enough
        if (gesture_state['draft_hold']['active'] and 
            current_time - gesture_state['draft_hold']['start_time'] > PREVIEW_HOLD_TIME):

            preview_dialog_rect = show_image_preview(screen, 
                             gesture_state['draft_hold']['draft_name'], 
                             gesture_state['draft_hold']['position'])
            mouse_clicked = False
            for event in events:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    mouse_clicked = True
    
            if preview_dialog_rect and (mouse_clicked or 
                               (finger_pos and not preview_dialog_rect.collidepoint(finger_pos))):
        # Click occurred outside dialog or finger moved away - close preview
                gesture_state['draft_hold']['active'] = False
                preview_dialog_rect = None

        # Handle active gestures
        if gesture_state['active']:
            elapsed = current_time - gesture_state['start_time']
            gesture_state['progress'] = min(elapsed / GESTURE_HOLD_TIME, 1.0)
            
            # Draw gesture feedback
            if gesture_state['type'] != 'click':
                pos_x, pos_y = gesture_state['position']
                arc_color = (0, 180, 0) if gesture_state['type'] in ['o', 'press'] else (180, 0, 0)
                pygame.draw.arc(
                    screen, arc_color,
                    (pos_x - FEEDBACK_RADIUS, pos_y - FEEDBACK_RADIUS, 
                     FEEDBACK_RADIUS * 2, FEEDBACK_RADIUS * 2),
                    -0.5 * np.pi, (-0.5 + 2 * gesture_state['progress']) * np.pi, 5
                )

            # Trigger when hold time reached
            if elapsed >= GESTURE_HOLD_TIME:
                if gesture_state['type'] == 'peace' and gesture_state.get('target') == 'exit':
                    # Clean up gesture system before exiting
                    if hasattr(gesture_system, 'cleanup'):
                        gesture_system.cleanup()
                    pygame.quit()
                    sys.exit()
                elif gesture_state['target'] == 'new_canvas':
                    # Clean up gesture system before switching to canvas
                    if hasattr(gesture_system, 'cleanup'):
                        gesture_system.cleanup()
                    # Go to canvas
                    result = canvas(screen, clock)
                    # Reinitialize gesture system when returning from canvas
                    if result == 'collection':
                        from gesturesystem import init_gesture_system
                        add_btn_area = (800, 30, 47, 47)
                        gesture_system = init_gesture_system(add_btn_area)
                    return result
                
                gesture_state['active'] = False

        # Draw finger cursor
        if finger_pos:
            pygame.draw.circle(screen, (40, 40, 40), finger_pos, 7)
            pygame.draw.circle(screen, (0, 0, 0), finger_pos, 7, 2)

        # Draw buttons
        def is_finger_over(x, y, w, h):
            if not finger_pos: return False
            return (x <= finger_pos[0] <= x+w and y <= finger_pos[1] <= y+h)


            # Get mouse state
        mouse_pos = pygame.mouse.get_pos()
        mouse_clicked = pygame.mouse.get_pressed()[0]
        if create_button(
            screen=screen,
            x=800,
            y=30,
            width=47,
            height=47,
            button_color=(255,255,255),
            image=add_icon,  
            radius=50,
            tooltip_text='Make O gesture to add canvas',
            finger_cursor_checker=lambda x=800,y=30,w=47,h=47: is_finger_over(x,y,w,h)
        ) or (mouse_clicked and pygame.Rect(800, 30, 47, 47).collidepoint(mouse_pos)):
            # Clean up gesture system before switching to canvas
            if hasattr(gesture_system, 'cleanup'):
                gesture_system.cleanup()
            # Go to canvas
            result = canvas(screen, clock)
            # Reinitialize gesture system when returning from canvas
            if result == 'collection':
                from gesturesystem import init_gesture_system
                add_btn_area = (800, 30, 47, 47)
                gesture_system = init_gesture_system(add_btn_area)
            return result

        if create_button(
            screen=screen,
            x=900,
            y=30,
            width=47,
            height=47,
            button_color=(255,255,255),
            image=exit_icon,
            radius=50,
            tooltip_text='Make Peace Sign to Exit',
            finger_cursor_checker=lambda x=900,y=30,w=47,h=47: is_finger_over(x,y,w,h)
        ) or (mouse_clicked and pygame.Rect(900, 30, 47, 47).collidepoint(mouse_pos)):
            
            pygame.quit()
            sys.exit()

        # Draw scrollbar if needed
        if max_scroll > 0:
            scrollbar_width = 10
            scrollbar_height = height * (height / (height + max_scroll))
            scrollbar_y = (scroll_offset / max_scroll) * (height - scrollbar_height)
            
            pygame.draw.rect(screen, (200, 200, 200), 
                           (width - scrollbar_width - 5, 0, scrollbar_width, height))
            pygame.draw.rect(screen, (150, 150, 150), 
                           (width - scrollbar_width - 5, scrollbar_y, 
                            scrollbar_width, scrollbar_height), 
                           border_radius=5)
        font = pygame.font.SysFont(None, 24)
        text = font.render(f"Gesture: {gesture_type}", True, (0, 0, 0))
        screen.blit(text, (10, 10))
    
    return run_loop(screen, clock, draw_func=draw)