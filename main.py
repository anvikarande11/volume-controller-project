import cv2
import mediapipe as mp
import math
import numpy as np
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

# --- 1. ENHANCED AUDIO SETUP ---
volume = None
volBar = 400
volPer = 0

try:
    # This finds the device currently playing audio (Default Multimedia)
    devices = AudioUtilities.GetDeviceEnumerator()
    interface = devices.GetDefaultAudioEndpoint(0, 1) 
    activate_interface = interface.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    volume = cast(activate_interface, POINTER(IAudioEndpointVolume))
    print(f"✅ Connected to Active Output: {interface.GetFriendlyName()}")
except Exception as e:
    print(f"❌ Audio Setup Error: {e}")

# --- 2. MEDIAPIPE SETUP ---
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(model_complexity=0, min_detection_confidence=0.7, min_tracking_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

cap = cv2.VideoCapture(0)

while True:
    success, img = cap.read()
    if not success: break
    
    img = cv2.flip(img, 1) # Mirror view
    imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(imgRGB)
    
    lmList = []
    if results.multi_hand_landmarks:
        for handLms in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, handLms, mp_hands.HAND_CONNECTIONS)
            for id, lm in enumerate(handLms.landmark):
                h, w, c = img.shape
                cx, cy = int(lm.x * w), int(lm.y * h)
                lmList.append([id, cx, cy])

        if len(lmList) >= 9:
            # Thumb (4) and Index (8)
            x1, y1 = lmList[4][1], lmList[4][2]
            x2, y2 = lmList[8][1], lmList[8][2]
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

            # Visual cues
            cv2.circle(img, (x1, y1), 10, (255, 0, 255), cv2.FILLED)
            cv2.circle(img, (x2, y2), 10, (255, 0, 255), cv2.FILLED)
            cv2.line(img, (x1, y1), (x2, y2), (255, 0, 255), 3)

            # Distance Logic
            length = math.hypot(x2 - x1, y2 - y1)

            # Mapping distance (50-180) to Volume/Bar/Percent
            # Using Scalar (0.0 to 1.0) is much more stable
            vol_scalar = np.interp(length, [50, 180], [0.0, 1.0])
            volBar = np.interp(length, [50, 180], [400, 150])
            volPer = np.interp(length, [50, 180], [0, 100])

            if volume is not None:
                volume.SetMasterVolumeLevelScalar(vol_scalar, None)
            
            # Show "Mute/Touch" indicator
            if length < 50:
                cv2.circle(img, (cx, cy), 10, (0, 255, 0), cv2.FILLED)

    # --- 3. UI OVERLAY ---
    # Draw Background Bar
    cv2.rectangle(img, (50, 150), (85, 400), (200, 200, 200), 3)
    # Draw Filled Level
    cv2.rectangle(img, (50, int(volBar)), (85, 400), (255, 0, 0), cv2.FILLED)
    # Display %
    cv2.putText(img, f'{int(volPer)}%', (40, 450), cv2.FONT_HERSHEY_COMPLEX, 1, (255, 0, 0), 2)

    cv2.imshow("Hand Volume Control", img)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()