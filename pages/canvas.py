import pygame
import sys
import numpy as np
from utils import *
from canvas_gesture_system import CanvasGestureSystem
import collection
import time
def canvas(screen, clock):
    """Main canvas function with gesture controls"""
    from utils import Layer, draw_layer_dialog, draw_brush_size_dialog, draw_eraser_size_dialog, draw_color_dialog
    
    
    # ===== STATE VARIABLES =====
    show_color_dialog = [False]
    selected_color = [(0, 0, 0)]
    brush_size = [10]
    eraser_size = [10]
    size_mode = ["brush"]
    drawing_mode = ["brush"]
    is_drawing = [False]
    last_pos = [None]
    zoom_level = [1.0]
    scroll_offset = [0, 0]
    mouse_was_pressed = [False]
    current_button_focus = [0]
    show_size_dialog = [False]
    show_brush_texture_dialog = [False]
    show_layer_dialog = [False]  # Track if layer dialog is open
    dragging = [False]  # For size dialog dragging
    layer_add_debounced = [False]  # Prevent multiple layer additions
    home_clicked=False
    peace_gesture_start_time = 0
    peace_gesture_confirmed = False
    PEACE_GESTURE_HOLD_TIME = 1.5  # seconds required to hold peace sign
    # Add brush texture variables
    brush_textures = []
    TEXTURE_SIZE = 64
    for i in range(1, 6):  
        try:
            tex = pygame.image.load(f'asset/img/texture_{i}.png').convert_alpha()
            tex = pygame.transform.smoothscale(tex, (TEXTURE_SIZE, TEXTURE_SIZE))
            brush_textures.append(tex)
        except Exception as e :
            # Fallback texture if loading fails
            fallback = pygame.Surface((TEXTURE_SIZE, TEXTURE_SIZE), pygame.SRCALPHA)
            pygame.draw.circle(fallback, (255, 255, 255, 128), 
                             (TEXTURE_SIZE//2, TEXTURE_SIZE//2), 
                             TEXTURE_SIZE//3)
            brush_textures.append(fallback)
    current_brush_texture = [0]  # Default to first texture
    
    # ===== STATE VARIABLES ===== 
    last_clicked_button = [None]  # Track last clicked button
    click_display_time = [0]      # Track how long to show the message
    CLICK_DISPLAY_DURATION = 2.0  # Show message for 2 seconds

# ===== HELPER FUNCTION ===== 
    def draw_click_feedback(screen):
        """Draw which button was last clicked"""
        if last_clicked_button[0] is not None and time.time() - click_display_time[0] < CLICK_DISPLAY_DURATION:
            button_name = labels[last_clicked_button[0]]
            feedback_text = f"Clicked: {button_name}"
            text_surf = add_text(feedback_text, 24, (0, 0, 0), 0, 0)
        
        # Draw at bottom center of screen
            screen_width = screen.get_width()
            screen.blit(text_surf, (screen_width//2 - text_surf.get_width()//2, 
                    screen.get_height() - 50))
        
        # Draw progress bar
            progress = 1 - (time.time() - click_display_time[0]) / CLICK_DISPLAY_DURATION
            pygame.draw.rect(screen, (180, 180, 180), 
                        (screen_width//2 - 100, screen.get_height() - 20, 
                        200 * progress, 5))

    # ===== CANVAS SETUP =====
    width, height = screen.get_size()
    PANEL_HEIGHT = 80
    CANVAS_ORIG_SIZE = (width, height - PANEL_HEIGHT)
    CANVAS_POS = (0, PANEL_HEIGHT)

    # Initialize layers
    layers = [Layer("Layer 1", CANVAS_ORIG_SIZE)]
    layers[0].surface.fill((255, 255, 255))
    active_layer_idx = 0

    # ===== UNDO/REDO SYSTEM =====
    MAX_UNDO = 20
    global_undo_stack = []
    global_redo_stack = []

    def snapshot_layers(layers, active_layer_idx):
        """Create a snapshot of all layers and their current state"""
        snap = []
        for layer in layers:
            # Create a new layer with the same properties
            new_layer = Layer(layer.name, layer.surface.get_size(), layer.visible)
            # Copy the surface content
            new_layer.surface.blit(layer.surface, (0, 0))
            snap.append(new_layer)
        return (snap, active_layer_idx)

    def restore_layers(snapshot):
        """Restore layers from a snapshot"""
        snap_layers, snap_active_idx = snapshot
        restored = []
        for layer in snap_layers:
            # Create a new layer with the same properties
            new_layer = Layer(layer.name, layer.surface.get_size(), layer.visible)
            # Copy the surface content
            new_layer.surface.blit(layer.surface, (0, 0))
            restored.append(new_layer)
        return restored, snap_active_idx

    def push_undo_state_global(clear_redo=True):
        """Save current state to undo stack"""
        snap = snapshot_layers(layers, active_layer_idx)
        global_undo_stack.append(snap)
        if len(global_undo_stack) > MAX_UNDO:
            global_undo_stack.pop(0)
        # Clear redo stack when making new changes
        if clear_redo:
            global_redo_stack.clear()

    def undo_global():
        """Undo the last action"""
        nonlocal layers, active_layer_idx
        if global_undo_stack:
        # Save current state to redo stack
            global_redo_stack.append(snapshot_layers(layers, active_layer_idx))
        # Restore previous state
            snap = global_undo_stack.pop()
            layers, active_layer_idx = restore_layers(snap)

    def redo_global():
        """Redo the last undone action"""
        nonlocal layers, active_layer_idx
        if global_redo_stack:
        # Save current state to undo stack
            global_undo_stack.append(snapshot_layers(layers, active_layer_idx))
        # Restore the undone state
            snap = global_redo_stack.pop()
            layers, active_layer_idx = restore_layers(snap)


    # ===== SAVE FUNCTION =====
    def save_current_drawing():
        """Save the current drawing to a file"""
        # Create a composite surface of all visible layers
        merged_surface = pygame.Surface(CANVAS_ORIG_SIZE, pygame.SRCALPHA)
        for layer in layers:
            if layer.visible:
                merged_surface.blit(layer.surface, (0, 0))
        
        # Show save dialog
        save_surface_with_dialog(merged_surface)

    # ===== UI ELEMENTS =====
    ICON_SIZE = 40
    ICON_SPACING = 70
    icons = [
        add_image('asset/img/draft.png', 'home_icon', ICON_SIZE, ICON_SIZE),
        add_image('asset/img/undo.png', 'undo_icon', ICON_SIZE, ICON_SIZE),
        add_image('asset/img/redo.png', 'redo_icon', ICON_SIZE, ICON_SIZE),
        add_image('asset/img/save.png', 'save_icon', ICON_SIZE, ICON_SIZE),
        add_image('asset/img/pencil.png', 'pencil_icon', ICON_SIZE, ICON_SIZE),
        add_image('asset/img/Eraser.png', 'eraser_icon', ICON_SIZE, ICON_SIZE),
        add_image('asset/img/paintbrush.png', 'brush_icon', ICON_SIZE, ICON_SIZE),
        add_image('asset/img/color_wheel.png', 'color_icon', ICON_SIZE, ICON_SIZE),
        add_image('asset/img/layer.png', 'layer_icon', ICON_SIZE, ICON_SIZE),
        add_image('asset/img/zIn.png', 'zIn_icon', ICON_SIZE, ICON_SIZE),
        add_image('asset/img/zOut.png', 'zOut_icon', ICON_SIZE, ICON_SIZE),
        add_image('asset/img/exit_button.png', 'exit_icon', ICON_SIZE, ICON_SIZE)
    ]

    labels = ['Draft', 'Undo', 'Redo', 'Save', 'Draw', 'Erase','Brush' ,'Colors', 'Layers', 'Zoom in', 'Zoom out', 'Exit']
    tooltips = [
        'Add to draft', 'Undo last action', 'Redo last action', 'Save current drawing',
        'Drawing mode', 'Eraser mode','Choose brush', 'Color picker', 'Layer management',
        'Zoom in', 'Zoom out', 'Exit application'
    ]

    # Create button areas for gesture control
    panel_button_areas = [
        pygame.Rect(20 + i*ICON_SPACING, 20, ICON_SIZE, ICON_SIZE) 
        for i in range(len(icons))
    ]

    # ===== GESTURE SYSTEM =====
    gesture_system = CanvasGestureSystem(
        panel_button_areas,
        pygame.Rect(CANVAS_POS[0], CANVAS_POS[1], CANVAS_ORIG_SIZE[0], CANVAS_ORIG_SIZE[1]),
        texture_count=5,
        camera_res=(480, 270)
    )
    if gesture_system is None:
        from gesturesystem import init_gesture_system
        gesture_system = init_gesture_system((800, 30, 47, 47))
    def apply_color_to_texture(texture, color, size):
        """Apply color to a grayscale texture while preserving alpha"""
        colored = texture.copy()
        r, g, b = color
        for x in range(size):
            for y in range(size):
                _, _, _, a = colored.get_at((x, y))
                colored.set_at((x, y), (r, g, b, a))
        return colored

    def draw_panel_bar():
        """Draw the control panel with buttons"""
        nonlocal mouse_was_pressed, current_button_focus

        # Get mouse state
        mouse_pos = pygame.mouse.get_pos()
        mouse_clicked = pygame.mouse.get_pressed()[0]
        
        if not mouse_clicked:
            mouse_was_pressed[0] = False

        # Draw panel background
        add_panel(screen, 0, 0, width, PANEL_HEIGHT, (180, 180, 180), 0)

        # Process gestures
        gesture_system.process_frame()
        #get gesture-pressed button
        pressed_btn=gesture_system.get_pressed_panel_button((width,height))
        if pressed_btn is not None:
            handle_button_click(pressed_btn)
        
        swipe = gesture_system.detect_swipe_gesture()
        if swipe == 'left':
            current_button_focus[0] = (current_button_focus[0] - 1) % len(panel_button_areas)
        elif swipe == 'right':
            current_button_focus[0] = (current_button_focus[0] + 1) % len(panel_button_areas)

     

        # Draw buttons
        for i, (icon, label, tooltip) in enumerate(zip(icons, labels, tooltips)):
            btn_rect = panel_button_areas[i]
            is_hovered = btn_rect.collidepoint(mouse_pos)
            is_focused = (i == current_button_focus[0])
            is_being_clicked = is_hovered and mouse_clicked
            is_gesture_pressed = (i == pressed_btn)
            # Button color based on state
            if is_being_clicked or is_gesture_pressed:
            # Pressed state (darker color)
                btn_color = (80, 80, 80)  # Dark gray when pressed
                border_color = (60, 60, 60)  # Even darker border
            elif is_focused:
                btn_color = (100, 180, 255)  # Blue for focused
            elif is_hovered:
                btn_color = (200, 200, 200)  # Light gray for hover
            else:
                btn_color = (150, 150, 150)  # Gray for normal

            # Draw button
            pygame.draw.rect(screen, btn_color, btn_rect, border_radius=8)
            screen.blit(icon, (btn_rect.x, btn_rect.y))
            
            # Draw label
            label_surf = add_text(label, 14, 'Black', 0, 0)
            screen.blit(label_surf, (btn_rect.centerx - label_surf.get_width()//2, 
                                   btn_rect.bottom + 5))
            
            # Draw tooltip if hovered
            if is_hovered and not any([show_color_dialog[0], show_size_dialog[0], show_brush_texture_dialog[0], show_layer_dialog[0]]):
                tooltip_surf = add_text(tooltip, 16, 'White', 0, 0)
                tooltip_rect = tooltip_surf.get_rect(center=(btn_rect.centerx, btn_rect.y - 20))
                pygame.draw.rect(screen, (80, 80, 80), tooltip_rect.inflate(10, 5), border_radius=5)
                screen.blit(tooltip_surf, tooltip_rect)
            
            # Handle click
            if is_hovered and mouse_clicked and not mouse_was_pressed[0]:
                mouse_was_pressed[0] = True
                handle_button_click(i)

    def handle_button_click(button_index):
        """Handle button actions"""
        nonlocal home_clicked, last_clicked_button, click_display_time
        # Update click feedback
        last_clicked_button[0] = button_index
        click_display_time[0] = time.time()
        if button_index == 0:  # Draft
            try:
                #  save the project JSON
                from project_save import save_project_as_json
                json_path = save_project_as_json(layers, active_layer_idx, folder="json")
                print(f"Project saved to {json_path}")
                
                # Create and save a merged image of all visible layers
                merged_surface = pygame.Surface(CANVAS_ORIG_SIZE, pygame.SRCALPHA)
                for layer in layers:
                    if layer.visible:
                        merged_surface.blit(layer.surface, (0, 0), special_flags=pygame.BLEND_ALPHA_SDL2)
                
                # Save the merged image with the same name as the JSON but with .png extension
                import os
                image_path = os.path.splitext(json_path)[0] + '.png'
                pygame.image.save(merged_surface, image_path)
                print(f"Merged image saved to {image_path}")
                
                home_clicked = True
                
                
            except Exception as e:
                print(f"Error saving project: {e}")
            return None
        elif button_index == 1:  # Undo
            undo_global()
        elif button_index == 2:  # Redo
            redo_global()
        elif button_index == 3:  # Save
            save_current_drawing()
        elif button_index == 4:  # Draw
            drawing_mode[0] = "brush"
            show_size_dialog[0] = True
            size_mode[0] = "brush"
        elif button_index == 5:  # Erase
            drawing_mode[0] = "eraser"
            show_size_dialog[0] = True
            size_mode[0] = "eraser"
        elif button_index == 6:  # brush
            show_brush_texture_dialog[0] = True
        elif button_index == 7:  # Colors
            show_color_dialog[0] = True
        elif button_index == 8:  # Layers
            show_layer_dialog[0] = True
        elif button_index == 9:  # Zoom in
            zoom_level[0] = min(zoom_level[0] * 1.25, 4.0)
        elif button_index == 10:  # Zoom out
            zoom_level[0] = max(zoom_level[0] / 1.25, 0.25)
        elif button_index == 11:  # Exit
            gesture_system.cleanup()
            pygame.quit()
            sys.exit()
        return True

    def draw_canvas():
        """Draw the canvas content with zoom and pan"""
        # Create composite of all visible layers
        canvas_surface = pygame.Surface(CANVAS_ORIG_SIZE)
        canvas_surface.fill((255, 255, 255))
        for layer in layers:
            if layer.visible:
                canvas_surface.blit(layer.surface, (0, 0))
        
        # Apply zoom and scroll
        zoom = zoom_level[0]
        if zoom != 1.0:
            new_size = (int(CANVAS_ORIG_SIZE[0] * zoom), int(CANVAS_ORIG_SIZE[1] * zoom))
            scaled = pygame.transform.smoothscale(canvas_surface, new_size)
            
            # Calculate scroll boundaries
            max_scroll_x = max(0, new_size[0] - CANVAS_ORIG_SIZE[0])
            max_scroll_y = max(0, new_size[1] - CANVAS_ORIG_SIZE[1])
            scroll_offset[0] = min(max_scroll_x, max(0, scroll_offset[0]))
            scroll_offset[1] = min(max_scroll_y, max(0, scroll_offset[1]))
            
            # Draw the visible portion
            screen.blit(scaled, (CANVAS_POS[0] - scroll_offset[0], 
                                CANVAS_POS[1] - scroll_offset[1]))
        else:
            screen.blit(canvas_surface, CANVAS_POS)
        
        # Draw canvas border
        pygame.draw.rect(screen, (100, 100, 100), 
                        (CANVAS_POS[0], CANVAS_POS[1], 
                         CANVAS_ORIG_SIZE[0], CANVAS_ORIG_SIZE[1]), 2)

    def handle_drawing(events):
        """Handle drawing on canvas with mouse or gestures"""
        is_eraser = (drawing_mode[0] == "eraser")
        size = eraser_size[0] if is_eraser else brush_size[0]
        color = (255, 255, 255) if is_eraser else selected_color[0]
        
        # Mouse drawing
        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                if pygame.Rect(CANVAS_POS[0], CANVAS_POS[1], 
                              CANVAS_ORIG_SIZE[0], CANVAS_ORIG_SIZE[1]).collidepoint(event.pos):
                    # Save state before drawing starts
                    push_undo_state_global()
                    is_drawing[0] = True
                    last_pos[0] = (event.pos[0] - CANVAS_POS[0], 
                                  event.pos[1] - CANVAS_POS[1])
            
            elif event.type == pygame.MOUSEBUTTONUP:
                is_drawing[0] = False
                last_pos[0] = None
            
            elif event.type == pygame.MOUSEMOTION and is_drawing[0]:
                current_pos = (event.pos[0] - CANVAS_POS[0], 
                              event.pos[1] - CANVAS_POS[1])
                
                if last_pos[0]:
                    # Calculate distance between points
                    dx = current_pos[0] - last_pos[0][0]
                    dy = current_pos[1] - last_pos[0][1]
                    distance = max(1, int((dx**2 + dy**2) ** 0.5))
                    
                    # Draw interpolated points for smooth stroke
                    for i in range(distance + 1):
                        t = i / max(1, distance)
                        x = int(last_pos[0][0] + dx * t)
                        y = int(last_pos[0][1] + dy * t)
                        
                        if not is_eraser and current_brush_texture[0] is not None:
                            # Use textured brush
                            texture = brush_textures[current_brush_texture[0]]
                            scaled_texture = pygame.transform.smoothscale(texture, (size, size))
                            colored_texture = apply_color_to_texture(scaled_texture, color, size)
                            layers[active_layer_idx].surface.blit(colored_texture, 
                                                               (x - size//2, y - size//2))
                        else:
                            # Fallback to solid circle
                            pygame.draw.circle(layers[active_layer_idx].surface, 
                                            color, (x, y), size//2)
                
                last_pos[0] = current_pos
        
        # Gesture drawing
        if gesture_system.should_draw((width, height))[0]:
            tip_pos = gesture_system.get_tip_pos_raw((width, height))
            if tip_pos:
                # Map to canvas coordinates
                canvas_x = int((tip_pos[0] - CANVAS_POS[0]) / zoom_level[0])
                canvas_y = int((tip_pos[1] - CANVAS_POS[1]) / zoom_level[0])
                
                if 0 <= canvas_x < CANVAS_ORIG_SIZE[0] and 0 <= canvas_y < CANVAS_ORIG_SIZE[1]:
                    prev_pos = getattr(gesture_system, '_prev_canvas_tip', None)
                    
                    # Save state at the start of a new gesture stroke
                    if prev_pos is None:
                        push_undo_state_global()
                    
                    if prev_pos:
                        # Interpolate between previous and current position
                        dx = canvas_x - prev_pos[0]
                        dy = canvas_y - prev_pos[1]
                        distance = max(1, int((dx**2 + dy**2) ** 0.5))
                        
                        for i in range(distance + 1):
                            t = i / max(1, distance)
                            x = int(prev_pos[0] + dx * t)
                            y = int(prev_pos[1] + dy * t)
                            
                            if not is_eraser and current_brush_texture[0] is not None:
                                texture = brush_textures[current_brush_texture[0]]
                                scaled_texture = pygame.transform.smoothscale(texture, (size, size))
                                colored_texture = apply_color_to_texture(scaled_texture, color, size)
                                layers[active_layer_idx].surface.blit(colored_texture, 
                                                                   (x - size//2, y - size//2))
                            else:
                                pygame.draw.circle(layers[active_layer_idx].surface, 
                                                color, (x, y), size//2)
                    
                    # Draw current position
                    if not is_eraser and current_brush_texture[0] is not None:
                        texture = brush_textures[current_brush_texture[0]]
                        scaled_texture = pygame.transform.smoothscale(texture, (size, size))
                        colored_texture = apply_color_to_texture(scaled_texture, color, size)
                        layers[active_layer_idx].surface.blit(colored_texture, 
                                                           (canvas_x - size//2, canvas_y - size//2))
                    else:
                        pygame.draw.circle(layers[active_layer_idx].surface, 
                                        color, (canvas_x, canvas_y), size//2)
                    
                    gesture_system._prev_canvas_tip = (canvas_x, canvas_y)
        else:
            if hasattr(gesture_system, '_prev_canvas_tip'):
                gesture_system._prev_canvas_tip = None

    def draw_gesture_cursor():
        """Draw the gesture cursor on screen with peace gesture detection"""
        nonlocal peace_gesture_start_time, peace_gesture_confirmed, home_clicked
        tip_pos = gesture_system.get_tip_pos_raw((width, height))
        
        if tip_pos:
            # Check for peace gesture using the gesture system's detection
            if gesture_system.detect_peace_gesture():
                current_time = time.time()

                # Start or continue peace gesture timer
                if peace_gesture_start_time == 0:
                    peace_gesture_start_time = current_time
                
                # Calculate progress (0-1)
                progress = min(1.0, (time.time() - peace_gesture_start_time) / PEACE_GESTURE_HOLD_TIME)
                
                # Draw progress circle
                pygame.draw.arc(screen, (255, 0, 0), 
                            (tip_pos[0]-15, tip_pos[1]-15, 30, 30),
                            -np.pi/2, -np.pi/2 + 2*np.pi*progress, 3)
                
                # Draw exit text above cursor
                exit_text = add_text("Exit", 16, (255, 0, 0), 0, 0)
                screen.blit(exit_text, (tip_pos[0] - exit_text.get_width()//2, 
                                    tip_pos[1] - 30))
                
                # Check if hold time is complete
                if progress >= 1.0 and not peace_gesture_confirmed:
                    peace_gesture_confirmed = True
                    sys.exit("Peace gesture confirmed.")
                    pygame.quit()
            else:
                # Reset peace gesture state if not detected
                peace_gesture_start_time = 0
                peace_gesture_confirmed = False
                
                # Draw normal cursor
                pygame.draw.circle(screen, (0, 255, 0), tip_pos, 10, 2)
                
                # Draw selection progress if holding
                if gesture_system.is_finger_down():
                    progress = gesture_system.get_button_hold_progress()
                    pygame.draw.arc(screen, (0, 255, 0), 
                                 (tip_pos[0]-15, tip_pos[1]-15, 30, 30),
                                 -np.pi/2, -np.pi/2 + 2*np.pi*progress, 3)
        else:
            # Reset peace gesture state if no hand detected
            peace_gesture_start_time = 0
            peace_gesture_confirmed = False

    def draw(screen, events):
        """Main drawing function"""
        nonlocal layers, active_layer_idx, home_clicked, peace_gesture_start_time, peace_gesture_confirmed
        
        screen.fill((40, 40, 40))  # Dark background
     
        # Draw canvas first
        draw_canvas()
        
        # Handle drawing
        if not any([show_layer_dialog[0], show_brush_texture_dialog[0], show_color_dialog[0], show_size_dialog[0]]):
            handle_drawing(events)
        
        # Draw panel (on top of canvas)
        draw_panel_bar()
        
        # Draw gesture cursor
        draw_gesture_cursor()
        dialog_open = False
        # Handle dialogs last (on top of everything)
        if show_layer_dialog[0]:
            old_idx = active_layer_idx
            old_layers = snapshot_layers(layers, active_layer_idx)
            active_layer_idx = draw_layer_dialog(
                            screen, layers, active_layer_idx, show_layer_dialog, events, layer_add_debounced,gesture_system  # Optional gesture system parameter
                            )
            dialog_open = True
            # Check if layers changed and push to undo stack if they did
            if (active_layer_idx != old_idx) or (len(layers) != len(old_layers[0])) or any(l1.visible != l2.visible for l1, l2 in zip(layers, old_layers[0])):
                push_undo_state_global()
            
            # Reset debounce if mouse is up
            for event in events:
                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    layer_add_debounced[0] = False
                    
        elif show_brush_texture_dialog[0]:
            selected_index = draw_brush_texture_dialog(screen, brush_textures, show_brush_texture_dialog, events, selected_color[0],gesture_system)
            if selected_index is not None:
                current_brush_texture[0] = selected_index
            dialog_open = True
        
        elif show_color_dialog[0]:
            draw_color_dialog(screen, selected_color, show_color_dialog, events,gesture_system)
            dialog_open = True
        elif show_size_dialog[0]:
            if size_mode[0] == "brush":
                slider_rect, handle_rect, close_rect = draw_brush_size_dialog(
                    screen, brush_size, show_size_dialog, events, gesture_system
                )
            else:
                slider_rect, handle_rect, close_rect = draw_eraser_size_dialog(
                    screen, eraser_size, show_size_dialog, events, gesture_system
                )
            dialog_open = True
    
    # Handle dragging for size dialog
            for event in events:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if close_rect.collidepoint(event.pos):
                        show_size_dialog[0] = False
                    elif slider_rect.collidepoint(event.pos):
                        dragging[0] = True
                elif event.type == pygame.MOUSEBUTTONUP:
                    dragging[0] = False
                elif event.type == pygame.MOUSEMOTION and dragging[0]:
                    rel_x = event.pos[0] - slider_rect.x
                    rel_x = max(0, min(rel_x, slider_rect.width - 20))
                    size_val = int(rel_x / (slider_rect.width - 20) * 49) + 1
                    if size_mode[0] == "brush":
                        brush_size[0] = size_val
                    else:
                        eraser_size[0] = size_val
        if dialog_open:
        # Clear any ongoing drawing when dialog opens
            is_drawing[0] = False
            last_pos[0] = None
            if hasattr(gesture_system, '_prev_canvas_tip'):
                gesture_system._prev_canvas_tip = None
        draw_click_feedback(screen)

    # Main loop
    return run_loop(screen, clock, draw_func=draw)
    