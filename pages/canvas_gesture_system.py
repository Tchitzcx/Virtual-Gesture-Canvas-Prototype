import cv2
import mediapipe as mp
import numpy as np
import pygame

# --- OPTIMIZED GESTURE SYSTEM FOR CANVAS ---
class CanvasGestureSystem:
    def __init__(self, panel_button_areas, canvas_rect, texture_count=5, camera_res=(320, 240), camera_index=0):
        self.camera_index = camera_index
        self.cap = cv2.VideoCapture(self.camera_index)
        if not self.cap.isOpened():
            print(f"Error: Could not open camera {self.camera_index}")
            self.cap = None
        else:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, camera_res[0])
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, camera_res[1])
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(static_image_mode=False, max_num_hands=1,
                                         min_detection_confidence=0.7, min_tracking_confidence=0.5)  # Increased confidence
        self.panel_button_areas = panel_button_areas  # List of pygame.Rect
        self.canvas_rect = canvas_rect  # pygame.Rect
        self.prev_tip = None
        self.drawing = False
        self.last_gesture_frame = None
        self.texture_count = texture_count
        self.selected_texture = 0
        self.last_button = None
        self.button_hold_time = 0
        self.button_trigger_threshold = 10  # frames
        self.last_finger_down = False
        self.last_frame_landmarks = None
        self.frame_count = 0
        self.gesture_cache = None
        self.camera_res = camera_res
        self.detection_scale = 20  # Default scale factor for virtual detection area
        self.virtual_res = (int(camera_res[0] * self.detection_scale), int(camera_res[1] * self.detection_scale))
        self.GESTURE_MARGIN = 50
        self.expanded_canvas_rect = pygame.Rect(
            self.canvas_rect.x - self.GESTURE_MARGIN,
            self.canvas_rect.y - self.GESTURE_MARGIN,
            self.canvas_rect.w + 2 * self.GESTURE_MARGIN,
            self.canvas_rect.h + 2 * self.GESTURE_MARGIN
        )
        
    def process_frame(self):
        # Only call this ONCE per loop!
        if self.cap is None:
            print("[DEBUG] Camera not available for process_frame.")
            self.gesture_cache = None
            return None
        ret, frame = self.cap.read()
        if not ret:
            self.gesture_cache = None
            return None
        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)
        hand_detected = bool(results.multi_hand_landmarks)
        # Debug camera feed with overlay
        debug_frame = frame.copy()
        if not hand_detected:
            cv2.putText(debug_frame, 'NO HAND DETECTED', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
            cv2.rectangle(debug_frame, (0,0), (debug_frame.shape[1]-1, debug_frame.shape[0]-1), (0,0,255), 3)
        else:
            cv2.putText(debug_frame, 'Hand Detected', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
        cv2.imshow('Debug Camera', debug_frame)
        cv2.waitKey(1)
        print("[DEBUG] Landmarks available:", hand_detected)
        self.gesture_cache = results
        self.last_frame_landmarks = results.multi_hand_landmarks[0] if hand_detected else None
        # --- Track tip position history for swipe detection ---
        if not hasattr(self, '_tip_history'):
            self._tip_history = []
        tip = None
        if hand_detected and self.last_frame_landmarks:
            lm = self.last_frame_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
            cam_w, cam_h = self.camera_res
            tip = (int(lm.x * cam_w), int(lm.y * cam_h))
        if tip:
            self._tip_history.append((tip, pygame.time.get_ticks()))
            if len(self._tip_history) > 20:
                self._tip_history.pop(0)
        else:
            self._tip_history.clear()
        return results
    def detect_swipe_gesture(self, min_distance=120, max_time=350):
        
        """Detects a left or right swipe gesture based on tip history. Returns 'left', 'right', or None."""
        if not hasattr(self, '_tip_history') or len(self._tip_history) < 6:
            return None

    def is_open_palm(self):
        """Detect open palm gesture (all fingers extended)."""
        if not self.gesture_cache or not self.last_frame_landmarks:
            return False
        lm = self.last_frame_landmarks.landmark
        def is_finger_up(tip, pip):
            return lm[tip].y < lm[pip].y - 0.03
        return (
            is_finger_up(self.mp_hands.HandLandmark.INDEX_FINGER_TIP, self.mp_hands.HandLandmark.INDEX_FINGER_PIP)
            and is_finger_up(self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP, self.mp_hands.HandLandmark.MIDDLE_FINGER_PIP)
            and is_finger_up(self.mp_hands.HandLandmark.RING_FINGER_TIP, self.mp_hands.HandLandmark.RING_FINGER_PIP)
            and is_finger_up(self.mp_hands.HandLandmark.PINKY_TIP, self.mp_hands.HandLandmark.PINKY_PIP)
            and is_finger_up(self.mp_hands.HandLandmark.THUMB_TIP, self.mp_hands.HandLandmark.THUMB_IP)
        )

    def is_fist(self):
        """Detect fist gesture (all fingers curled)."""
        if not self.gesture_cache or not self.last_frame_landmarks:
            return False
        lm = self.last_frame_landmarks.landmark
        def is_finger_down(tip, pip):
            return lm[tip].y > lm[pip].y + 0.03
        return (
            is_finger_down(self.mp_hands.HandLandmark.INDEX_FINGER_TIP, self.mp_hands.HandLandmark.INDEX_FINGER_PIP)
            and is_finger_down(self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP, self.mp_hands.HandLandmark.MIDDLE_FINGER_PIP)
            and is_finger_down(self.mp_hands.HandLandmark.RING_FINGER_TIP, self.mp_hands.HandLandmark.RING_FINGER_PIP)
            and is_finger_down(self.mp_hands.HandLandmark.PINKY_TIP, self.mp_hands.HandLandmark.PINKY_PIP)
            and is_finger_down(self.mp_hands.HandLandmark.THUMB_TIP, self.mp_hands.HandLandmark.THUMB_IP)
        )

    def is_rock_sign(self):
        """Detect rock sign (index and pinky up, others down)."""
        if not self.gesture_cache or not self.last_frame_landmarks:
            return False
        lm = self.last_frame_landmarks.landmark
        def is_finger_up(tip, pip):
            return lm[tip].y < lm[pip].y - 0.03
        def is_finger_down(tip, pip):
            return lm[tip].y > lm[pip].y + 0.03
        return (
            is_finger_up(self.mp_hands.HandLandmark.INDEX_FINGER_TIP, self.mp_hands.HandLandmark.INDEX_FINGER_PIP)
            and is_finger_up(self.mp_hands.HandLandmark.PINKY_TIP, self.mp_hands.HandLandmark.PINKY_PIP)
            and is_finger_down(self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP, self.mp_hands.HandLandmark.MIDDLE_FINGER_PIP)
            and is_finger_down(self.mp_hands.HandLandmark.RING_FINGER_TIP, self.mp_hands.HandLandmark.RING_FINGER_PIP)
        )

    def is_right_hand(self):
        """Detect if the detected hand is right hand (using handedness if available)."""
        if not self.gesture_cache or not hasattr(self.gesture_cache, 'multi_handedness'):
            return True  # Default to right if unknown
        return self.gesture_cache.multi_handedness[0].classification[0].label == 'Right'

    def is_left_hand(self):
        if not self.gesture_cache or not hasattr(self.gesture_cache, 'multi_handedness'):
            return False
        return self.gesture_cache.multi_handedness[0].classification[0].label == 'Left'
        
    def is_index_extended(self):
        """Check if only index finger is extended (drawing gesture)"""
        if not self.gesture_cache or not self.last_frame_landmarks:
            return False
            
        lm = self.last_frame_landmarks.landmark
        # Index finger must be extended
        index_extended = lm[self.mp_hands.HandLandmark.INDEX_FINGER_TIP].y < \
                         lm[self.mp_hands.HandLandmark.INDEX_FINGER_PIP].y
        
        # Other fingers should be down (not extended)
        middle_down = lm[self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP].y > \
                      lm[self.mp_hands.HandLandmark.MIDDLE_FINGER_PIP].y
        ring_down = lm[self.mp_hands.HandLandmark.RING_FINGER_TIP].y > \
                    lm[self.mp_hands.HandLandmark.RING_FINGER_PIP].y
        pinky_down = lm[self.mp_hands.HandLandmark.PINKY_TIP].y > \
                     lm[self.mp_hands.HandLandmark.PINKY_PIP].y
        
        return index_extended and middle_down and ring_down and pinky_down
        
    def should_draw(self, screen_size):
        """Returns (should_draw, tip_pos) - only when index finger is clearly extended"""
        if not self.is_index_extended():
            return False, None
            
        tip_pos = self.get_index_tip_pos(screen_size)
        if not tip_pos:
            return False, None
            
        # Check if in canvas area
        if self.canvas_rect.collidepoint(tip_pos):
            return True, tip_pos
        return False, tip_pos


    def get_index_tip_pos(self, screen_size):
        # Returns (x, y) in pygame coordinates, mapped from camera space
        if not self.gesture_cache or not self.last_frame_landmarks:
            return None
        cam_w, cam_h = self.camera_res
        win_w, win_h = screen_size[0], screen_size[1]
        lm = self.last_frame_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        cam_x, cam_y = int(lm.x * cam_w), int(lm.y * cam_h)
        # Map to window coordinates (like collection.py)
        mapped_x = int(cam_x * win_w / cam_w)
        mapped_y = int(cam_y * win_h / cam_h)
        print(f"[DEBUG] Finger tip camera: ({cam_x},{cam_y}) mapped: ({mapped_x},{mapped_y}) window: ({win_w},{win_h})")
        return mapped_x, mapped_y
    def is_finger_down(self):
        """Return True if index finger is extended (tip above DIP joint)."""
        if not self.gesture_cache or not self.last_frame_landmarks:
            return False
        tip = self.last_frame_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        dip = self.last_frame_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_DIP]
        # Only check if tip is above DIP (more lenient)
        return tip.y < dip.y

    def get_pressed_panel_button(self, screen_size):
        # Returns button index if finger tip is over a panel button
        tip_pos = self.get_index_tip_pos(screen_size)
        if not tip_pos:
            self.last_button = None
            self.button_hold_time = 0
            return None
        for idx, rect in enumerate(self.panel_button_areas):
            if rect.collidepoint(*tip_pos):
                if self.last_button == idx:
                    self.button_hold_time += 1
                else:
                    self.last_button = idx
                    self.button_hold_time = 1
                if self.button_hold_time >= self.button_trigger_threshold:
                    return idx
                return None
        self.last_button = None
        self.button_hold_time = 0
        return None

    def get_button_hold_progress(self):
        # Returns a float 0.0-1.0 for the current button hold
        return min(1.0, self.button_hold_time / self.button_trigger_threshold) if self.last_button is not None else 0.0

    def set_detection_scale(self, scale):
        """Adjust how much of the physical space is mapped to screen"""
        self.detection_scale = max(1.0, min(scale, 3.0))  # Keep between 1-3x
        self.virtual_res = (int(self.camera_res[0] * self.detection_scale), int(self.camera_res[1] * self.detection_scale))

    def switch_camera(self, new_index=None):
        # Release current camera
        if self.cap is not None:
            self.cap.release()
        # Switch to next camera index or provided index
        if new_index is None:
            self.camera_index += 1
        else:
            self.camera_index = new_index
        self.cap = cv2.VideoCapture(self.camera_index)
        if not self.cap.isOpened():
            print(f"Error: Could not open camera {self.camera_index}")
            self.cap = None
        else:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.camera_res[0])
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.camera_res[1])

    def get_tip_pos_raw(self, screen_size):
        """Maps camera coordinates to expanded virtual space, then to screen coordinates"""
        if not self.gesture_cache or not self.last_frame_landmarks:
            return None
        lm = self.last_frame_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        virt_x = int(lm.x * self.virtual_res[0])
        virt_y = int(lm.y * self.virtual_res[1])
        screen_x = int(virt_x * screen_size[0] / self.virtual_res[0])
        screen_y = int(virt_y * screen_size[1] / self.virtual_res[1])
        return screen_x, screen_y

    def is_over_panel(self, screen_size):
        """Check if finger is over panel area (top section)"""
        tip_pos = self.get_tip_pos_raw(screen_size)
        return tip_pos and tip_pos[1] < self.canvas_rect.y

    def should_draw(self, screen_size):
        """Returns (should_draw, tip_pos) - only when index finger is clearly extended alone"""
        # First check for peace gesture (which should override drawing)
        if self.detect_peace_gesture():
            return False, None
        
        tip_pos = self.get_tip_pos_raw(screen_size)
        if not tip_pos:
            return False, None
    
        if not self.gesture_cache or not self.last_frame_landmarks:
            return False, None
    
        lm = self.last_frame_landmarks.landmark
    
    # Only index finger must be extended
        index_extended = lm[self.mp_hands.HandLandmark.INDEX_FINGER_TIP].y < \
                     lm[self.mp_hands.HandLandmark.INDEX_FINGER_PIP].y - 0.05
    
    # Other fingers should be down
        middle_down = lm[self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP].y > \
                  lm[self.mp_hands.HandLandmark.MIDDLE_FINGER_PIP].y + 0.03
        ring_down = lm[self.mp_hands.HandLandmark.RING_FINGER_TIP].y > \
                lm[self.mp_hands.HandLandmark.RING_FINGER_PIP].y + 0.03
        pinky_down = lm[self.mp_hands.HandLandmark.PINKY_TIP].y > \
                 lm[self.mp_hands.HandLandmark.PINKY_PIP].y + 0.03
    
    # Only return true if index is up and others are clearly down
        if index_extended and middle_down and ring_down and pinky_down:
            if self.canvas_rect.collidepoint(tip_pos):
                return True, tip_pos
        return False, tip_pos
    
    def release(self):
        self.drawing = False
        self.prev_tip = None
    def cleanup(self):
        self.cap.release()
        cv2.destroyAllWindows()

    
    def detect_peace_gesture(self):
        """Detects peace sign with index and middle fingers extended and close together"""
        if not self.gesture_cache or not self.last_frame_landmarks:
            return False

        lm = self.last_frame_landmarks.landmark

        # Check finger extension states
        index_up = lm[self.mp_hands.HandLandmark.INDEX_FINGER_TIP].y < \
                lm[self.mp_hands.HandLandmark.INDEX_FINGER_PIP].y - 0.1
    
        middle_up = lm[self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP].y < \
                    lm[self.mp_hands.HandLandmark.MIDDLE_FINGER_PIP].y - 0.1
    
    # Other fingers should be down
        ring_down = lm[self.mp_hands.HandLandmark.RING_FINGER_TIP].y > \
                    lm[self.mp_hands.HandLandmark.RING_FINGER_PIP].y + 0.05

        pinky_down = lm[self.mp_hands.HandLandmark.PINKY_TIP].y > \
                 lm[self.mp_hands.HandLandmark.PINKY_PIP].y + 0.05

    # Thumb should not be extended
        thumb_down = lm[self.mp_hands.HandLandmark.THUMB_TIP].x > \
                 lm[self.mp_hands.HandLandmark.THUMB_IP].x + 0.05

    # Calculate distance between index and middle fingertips
        index_tip = np.array([lm[8].x, lm[8].y])
        middle_tip = np.array([lm[12].x, lm[12].y])
        finger_distance = np.linalg.norm(index_tip - middle_tip)

    # All conditions must be met
        return (index_up and middle_up and ring_down and pinky_down and thumb_down 
            and finger_distance < 0.15)  # Fingers should be close together