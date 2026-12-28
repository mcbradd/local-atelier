"""Calibrate the outer skin boundary. The known gemstone is an occluded interior."""
import os,sys
from pathlib import Path
import numpy as np
from PIL import Image
import torch
from transformers import SamModel,SamProcessor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from paths import CACHE,observations
def fit():
    folder=CACHE/'contour';files=observations('contour')
    model_name='Zigeng/SlimSAM-uniform-77'
    net=SamModel.from_pretrained(model_name,local_files_only=True).cpu().eval()
    proc=SamProcessor.from_pretrained(model_name,local_files_only=True)
    torch.set_num_threads(4)
    for t in [80,85,90,95,100,105,110,119,120,123,126,135,137,140,145,150,155,159]:
        if t in [80,159]:continue
        im=Image.open(files[t]).convert('RGB');mix=(t-80)/79
        box=[12+23*mix,5,841-132*mix,607]
        pts=[[168+50*mix,385],[373,496],[512,476],[121+38*mix,540],[608-75*mix,202],[845,411],[75,93],[882,596]]
        q=proc(images=im,input_boxes=[[box]],input_points=[[pts]],input_labels=[[[1,1,1,1,1,0,0,0]]],return_tensors='pt')
        with torch.inference_mode():o=net(**{k:v for k,v in q.items() if k not in ['original_sizes','reshaped_input_sizes']})
        masks=proc.image_processor.post_process_masks(o.pred_masks.cpu(),q.original_sizes,q.reshaped_input_sizes)[0][0].numpy()
        mask=masks[int(o.iou_scores[0,0].argmax())]
        np.save(folder/f'hand-mask-{t}.npy',mask)
if __name__=='__main__':fit()
