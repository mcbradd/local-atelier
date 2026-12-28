"""Extract joint positions from the authorized calibration pack using Google's local Hand Landmarker."""
import os
import sys
import json
from pathlib import Path
import numpy as np
import cv2
import mediapipe as mp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import CACHE, observations

def fit():
    folder = CACHE / "contour"
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(folder/"hand_landmarker.task")),
        num_hands=1, min_hand_detection_confidence=.12, min_hand_presence_confidence=.12)
    marks = {}
    with mp.tasks.vision.HandLandmarker.create_from_options(options) as model:
        for frame, file in sorted(observations("contour").items()):
            if 80 <= frame < 160:
                rgb=cv2.cvtColor(cv2.imread(str(file)),cv2.COLOR_BGR2RGB)
                # Allow detectors to place a wrist or hidden joint outside the frame.
                padded = cv2.copyMakeBorder(rgb,100,180,70,70,cv2.BORDER_REPLICATE)
                guess = model.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=padded))
                if not guess.hand_landmarks:
                    # Keep upright elongated digits within the detector's training scale.
                    for scale,angle in [(1,-35),(1,35),(.66,0),(.8,-62),(.8,62),(.7,145),(.65,-135)]:
                        affine=cv2.getRotationMatrix2D((456.,334.),angle,scale)
                        affine[:,2]+=[160,140]
                        canvas=cv2.warpAffine(rgb,affine,(1232,1048),borderMode=cv2.BORDER_REPLICATE)
                        trial=model.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=canvas))
                        if trial.hand_landmarks:
                            pts=np.array([[p.x*1232,p.y*1048,1] for p in trial.hand_landmarks[0]])
                            xy=pts@cv2.invertAffineTransform(affine).T
                            marks[frame]=[[round(x,2),round(y,2),round(-p.z*1232/scale,2)] for (x,y),p in zip(xy,trial.hand_landmarks[0])]
                            break
                if guess.hand_landmarks:
                    h,w=padded.shape[:2]
                    marks[frame]=[[round(p.x*w-70,2),round(p.y*h-100,2),round(-p.z*w,2)] for p in guess.hand_landmarks[0]]
    (folder/"landmarks.json").write_text(json.dumps(marks))
    print("Landmarked",sorted(marks))

if __name__=="__main__":fit()

