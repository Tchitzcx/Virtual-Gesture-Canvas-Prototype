
import cv2
import mediapipe as mp
import numpy as np
import time

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

class GestureSystem:

    def __init__(self, add_button_area):
        self.cap = cv2.VideoCapture(0)
        self.camera_available = self.cap.isOpened()
        self.hands = mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.8,
            min_tracking_confidence=0.9
        )
        self.last_gesture_type = None
        self.last_gesture_time = 0
        self.gesture_cooldown = 1.0
        self.add_button_area = add_button_area
        self.latest_tip_pos = None
        self.gesture_confidence = {'o': 0, 'peace': 0}
        self.required_confidence = 4  

    def process_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            self.camera_available = False
            return False, None

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        gesture_triggered = False
        tip_pos = None
        self.latest_tip_pos = None
        current_gesture = None

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                h, w, _ = frame.shape
                lm = hand_landmarks.landmark

            # Get tip position
                tip = lm[mp_hands.HandLandmark.INDEX_FINGER_TIP]
                tip_x, tip_y = int(tip.x * w), int(tip.y * h)
                tip_pos = (tip_x, tip_y)
                self.latest_tip_pos = tip_pos

            #finger state detection
                def is_finger_up(tip_idx, pip_idx, mcp_idx=None):
                    #finger state detection
                    tip_to_pip = lm[tip_idx].y - lm[pip_idx].y
                    if mcp_idx:
                        pip_to_mcp = lm[pip_idx].y - lm[mcp_idx].y
                        return tip_to_pip < -0.05 and abs(pip_to_mcp) < 0.1
                    return tip_to_pip < -0.05

            # Get finger states with more reliable checks and additional constraints
                index_up = is_finger_up(
                    mp_hands.HandLandmark.INDEX_FINGER_TIP,
                    mp_hands.HandLandmark.INDEX_FINGER_PIP,
                    mp_hands.HandLandmark.INDEX_FINGER_MCP
                )
                middle_up = is_finger_up(
                    mp_hands.HandLandmark.MIDDLE_FINGER_TIP,
                    mp_hands.HandLandmark.MIDDLE_FINGER_PIP,
                    mp_hands.HandLandmark.MIDDLE_FINGER_MCP
                )
                ring_up = is_finger_up(
                    mp_hands.HandLandmark.RING_FINGER_TIP,
                    mp_hands.HandLandmark.RING_FINGER_PIP,
                    mp_hands.HandLandmark.RING_FINGER_MCP
                )
                pinky_up = is_finger_up(
                    mp_hands.HandLandmark.PINKY_TIP,
                    mp_hands.HandLandmark.PINKY_PIP,
                    mp_hands.HandLandmark.PINKY_MCP
                )
                
                # Additional checks for finger positions
                index_tip = lm[mp_hands.HandLandmark.INDEX_FINGER_TIP]
                middle_tip = lm[mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
                ring_tip = lm[mp_hands.HandLandmark.RING_FINGER_TIP]
                pinky_tip = lm[mp_hands.HandLandmark.PINKY_TIP]
                
                # Calculate distances between finger tips
                index_middle_dist = np.linalg.norm([index_tip.x - middle_tip.x, index_tip.y - middle_tip.y])
                middle_ring_dist = np.linalg.norm([middle_tip.x - ring_tip.x, middle_tip.y - ring_tip.y])
                ring_pinky_dist = np.linalg.norm([ring_tip.x - pinky_tip.x, ring_tip.y - pinky_tip.y])
                
                # Check if ring and pinky are closed (close to palm)
                ring_closed = ring_tip.y > lm[mp_hands.HandLandmark.RING_FINGER_MCP].y + 0.05
                pinky_closed = pinky_tip.y > lm[mp_hands.HandLandmark.PINKY_MCP].y + 0.05

            # Calculate thumb-to-index distance
                thumb_tip = lm[mp_hands.HandLandmark.THUMB_TIP]
                index_tip = lm[mp_hands.HandLandmark.INDEX_FINGER_TIP]
                dist = np.linalg.norm([thumb_tip.x - index_tip.x, thumb_tip.y - index_tip.y])
            
            # More robust palm width calculation
                palm_width = np.linalg.norm([
                    lm[mp_hands.HandLandmark.WRIST].x - lm[mp_hands.HandLandmark.MIDDLE_FINGER_MCP].x,
                    lm[mp_hands.HandLandmark.WRIST].y - lm[mp_hands.HandLandmark.MIDDLE_FINGER_MCP].y
                ])
                
                # Calculate hand orientation (angle of the hand)
                wrist = lm[mp_hands.HandLandmark.WRIST]
                middle_mcp = lm[mp_hands.HandLandmark.MIDDLE_FINGER_MCP]
                hand_angle = np.arctan2(wrist.y - middle_mcp.y, wrist.x - middle_mcp.x)
                
                # Normalize distance based on palm width
                norm_dist = dist / (palm_width + 1e-6)  # prevent division by zero

                current_time = time.time()
                if current_time - self.last_gesture_time > self.gesture_cooldown:
                    # More lenient O-sign detection
                    o_condition = (
                        # Thumb and index finger tips are close together
                        norm_dist < 0.5 and
                        # Middle finger should be down
                        not middle_up and
                        # More lenient with ring and pinky - only check if they're not fully up
                        (not ring_up or ring_tip.y > lm[mp_hands.HandLandmark.RING_FINGER_PIP].y) and
                        (not pinky_up or pinky_tip.y > lm[mp_hands.HandLandmark.PINKY_PIP].y)
                    )
                    
                    # Debug prints for O gesture
                    if abs(hand_angle) < 1.5:  # Only print if hand angle is somewhat reasonable
                        print("\nO Gesture Debug:")
                        print(f"  norm_dist: {norm_dist:.3f} (need <0.25)")
                        print(f"  thumb-index x-diff: {abs(lm[4].x - lm[8].x):.3f} (need <0.05)")
                        print(f"  index_up: {index_up}, middle_up: {middle_up} (both need False)")
                        print(f"  ring_closed: {ring_closed}, pinky_closed: {pinky_closed} (both need True)")
                        print(f"  hand_angle: {hand_angle:.3f} (abs need <1.0)")

                
                    if o_condition:
                        self.gesture_confidence['o'] += 1
                        self.gesture_confidence['peace'] = max(0, self.gesture_confidence['peace'] - 2)  # Faster decay for peace
                        print(f"  O-gesture confidence: {self.gesture_confidence['o']}/{self.required_confidence}")
                        if self.gesture_confidence['o'] >= self.required_confidence:
                            current_gesture = 'o'
                            print("O-sign detected with confidence:", self.gesture_confidence['o'])
                    else:
                        if self.gesture_confidence['o'] > 0:
                            print(f"  O-gesture confidence reset from {self.gesture_confidence['o']}")
                        self.gesture_confidence['o'] = max(0, self.gesture_confidence['o'] - 1)

                    # More lenient peace sign detection
                    peace_condition = (
                        # Both index and middle fingers must be up
                        index_up and 
                        middle_up and
                        # Ring and pinky should be down (more lenient check)
                        (not ring_up or ring_tip.y > lm[mp_hands.HandLandmark.RING_FINGER_PIP].y) and
                        (not pinky_up or pinky_tip.y > lm[mp_hands.HandLandmark.PINKY_PIP].y) and
                        # Fingers should be somewhat separated but not too far
                        0.02 < index_middle_dist < 0.8
                    )
                    
                    # Always show debug info when index and middle are up
                    if index_up and middle_up:
                        print("\nPeace Gesture Debug:")
                        print(f"  index_up: {index_up}, middle_up: {middle_up}")
                        print(f"  ring_up: {ring_up}, pinky_up: {pinky_up}")
                        print(f"  index_middle_dist: {index_middle_dist:.3f}")
                        print(f"  peace_condition: {peace_condition}")
                        print(f"  Current confidence: {self.gesture_confidence['peace']}/{self.required_confidence}")
                    
                    # Debug prints for Peace gesture
                    if index_up and middle_up:  # Only print if index and middle are up
                        print("\nPeace Gesture Debug:")
                        print(f"  index_up: {index_up}, middle_up: {middle_up} (both need True)")
                        print(f"  ring_up: {ring_up}, pinky_up: {pinky_up} (both need False)")
                        print(f"  index_middle_dist: {index_middle_dist:.3f} (need 0.015-0.3)")
                        print(f"  hand_angle: {hand_angle:.3f} (abs need <0.9)")

                
                    if peace_condition:
                        self.gesture_confidence['peace'] += 1
                        self.gesture_confidence['o'] = max(0, self.gesture_confidence['o'] - 2)  # Faster decay for 'o'
                        print(f"  Peace-gesture confidence: {self.gesture_confidence['peace']}/{self.required_confidence}")
                        if self.gesture_confidence['peace'] >= self.required_confidence:
                            current_gesture = 'peace'
                            print("Peace sign detected with confidence:", self.gesture_confidence['peace'])
                            print(f"Finger distances - Index-Middle: {index_middle_dist:.3f}, Ring-Pinky: {ring_pinky_dist:.3f}")
                            print(f"Hand angle: {np.degrees(hand_angle):.1f}°")
                    else:
                        if self.gesture_confidence['peace'] > 0:
                            print(f"  Peace-gesture confidence reset from {self.gesture_confidence['peace']}")
                        self.gesture_confidence['peace'] = max(0, self.gesture_confidence['peace'] - 1)

                    if current_gesture:
                        self.last_gesture_type = current_gesture
                        self.last_gesture_time = current_time
                        gesture_triggered = True
                        print(f"Gesture confirmed: {current_gesture}")
                        # Only reset confidence for the other gesture, keep current gesture's confidence
                        other_gesture = 'peace' if current_gesture == 'o' else 'o'
                        self.gesture_confidence[other_gesture] = 0

        return gesture_triggered, tip_pos

    def get_index_finger_pos(self):
        return self.latest_tip_pos

    def release(self):
        self.cap.release()
        cv2.destroyAllWindows()

# Singleton gesture system access
_gesture_system = None
_last_gesture_time = 0
_last_gesture_type_persist = None
def reset_gesture_states(self):
    """Reset all gesture detection states"""
    self.last_gesture_type = None
    # Addingg any other state variables that need resetting
    if hasattr(self, '_prev_canvas_tip'):
        self._prev_canvas_tip = None
def init_gesture_system(add_button_area):
    global _gesture_system
    if _gesture_system is None:
        _gesture_system = GestureSystem(add_button_area)
    return _gesture_system

def check_gesture():
    global _gesture_system
    if _gesture_system is None:
        return False
    gesture_triggered, _ = _gesture_system.process_frame()
    return gesture_triggered

def get_gesture_type():
    global _gesture_system, _last_gesture_time, _last_gesture_type_persist
    if _gesture_system is None:
        return None
    current = _gesture_system.last_gesture_type  
    if current:
        _last_gesture_type_persist = current
        _last_gesture_time = time.time()
        return current
    if time.time() - _last_gesture_time < 0.5:
        return _last_gesture_type_persist
    _last_gesture_type_persist = None
    return None

def get_index_finger_pos():
    global _gesture_system
    if _gesture_system is None:
        return None
    return _gesture_system.get_index_finger_pos()  


def is_camera_available():
    global _gesture_system
    return _gesture_system.camera_available if _gesture_system else False
