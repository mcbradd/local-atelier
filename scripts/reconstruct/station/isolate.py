"""Isolate the helmet from one released observation before local Pixal inference."""
import argparse
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

def helmet_mask(rgb):
    outer=[(650,245),(665,194),(680,157),(690,139),(714,116),(728,69),(757,60),(802,20),(849,0),(1025,0),(1083,26),(1134,79),(1163,135),(1180,215),(1178,290),(1163,364),(1153,397),(1174,402),(1171,423),(1135,440),(889,513),(770,544),(713,548),(682,532),(673,502),(672,476),(683,458),(710,453),(683,450),(671,430),(677,414),(659,378),(647,319)]
    poly=np.zeros(rgb.shape[:2],np.uint8);cv2.fillPoly(poly,[np.array(outer)],1)
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15))
    grab=np.where(cv2.dilate(poly,kernel),cv2.GC_PR_BGD,cv2.GC_BGD).astype('u1')
    grab[poly>0]=cv2.GC_PR_FGD;grab[cv2.erode(poly,kernel)>0]=cv2.GC_FGD
    cv2.grabCut(rgb,grab,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK)
    return grab%2>0

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('frame',type=Path);ap.add_argument('output',type=Path);args=ap.parse_args()
    rgb=np.array(Image.open(args.frame).convert('RGB'));mask=helmet_mask(rgb)
    donor=np.where(mask[:,:,None],rgb,235).astype('u1')
    patch=donor[:563,620:1200]
    tile=np.full((610,610,3),235,np.uint8);tile[22:585,15:595]=patch
    # Restore the small crown clipped by the upper image boundary.
    x=np.nonzero(mask[0] & (rgb[0,:,0].astype(float)>1.18*rgb[0,:,2]))[0];cx=.5*(x[0]+x[-1])
    for j in range(1,9):
        radius=.5*(x[-1]-x[0])*np.sqrt(1-j/9)
        xs=np.arange(round(cx-radius),round(cx+radius)+1)
        tile[22-j,xs-605]=donor[0,np.clip(xs,x[0],x[-1])]
    args.output.parent.mkdir(exist_ok=True,parents=True);Image.fromarray(tile).save(args.output)

