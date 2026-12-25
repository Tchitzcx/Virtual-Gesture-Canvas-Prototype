from utils import init_pygame
import pygame
from landingpage import landingpage
from collection import collection
from canvas import canvas

def main():
    screen, clock = init_pygame()
    current_page = 'landingpage'
    gesture_system = None
    
    while True:
        if current_page == 'landingpage':
            current_page = landingpage(screen,clock)
        elif current_page == 'collection':
            current_page = collection(screen, clock, gesture_system)
            gesture_system = None  # Reset for next time
            
        elif current_page == 'canvas':
            result = canvas(screen, clock, gesture_system)
            if isinstance(result, tuple) and result[0] == 'collection':
                current_page, gesture_system = result
            else:
                break
                
    # Only cleanup when completely exiting
    if gesture_system and hasattr(gesture_system, 'cleanup'):
        gesture_system.cleanup()
    pygame.quit()

if __name__ == "__main__":
    main()

