"""Recover hidden material privately on CPU before unwrapping the permanent world surfaces."""
from pathlib import Path
import cv2
import numpy as np
from paths import CACHE


def complete(source, masks):
    model = CACHE / "models/lama.onnx"
    if not model.is_file():
        return None
    import onnxruntime as ort
    options=ort.SessionOptions()
    options.intra_op_num_threads=6;options.log_severity_level=3
    network=ort.InferenceSession(str(model),sess_options=options,providers=["CPUExecutionProvider"])
    painted=source.copy()
    for mask in masks:
        if not mask.any():continue
        img=cv2.dnn.blobFromImage(painted,1/255,(512,512))
        hole=cv2.dnn.blobFromImage(mask.astype(np.uint8),1,(512,512))
        output=network.run(None,{"image":img,"mask":(hole>0).astype(np.float32)})[0][0].transpose(1,2,0)
        out=cv2.resize(np.uint8(np.clip(output,0,255)),(source.shape[1],source.shape[0]),interpolation=cv2.INTER_CUBIC)
        distance=cv2.distanceTransform(mask.astype('u1'),cv2.DIST_L2,3)
        weight=np.clip(distance/2,0,1)[...,None]
        painted=np.uint8(painted*(1-weight)+out*weight)
    return painted
