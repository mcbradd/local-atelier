"""Extract separate permanent wood/glass surface charts and measure wall illumination."""
from fit import WORK,DEST,rgb,readmask,pad,tex,save,dilate,cv2,np
from scipy.interpolate import RBFInterpolator
def fit():
    im=rgb(80);m=readmask(80);mask=dilate(m['hand']|m['signet'],15)
    y,x=np.indices(mask.shape)
    clean=pad(im,~mask)
    # Finite solids of a sash window. Charts cover exclusively the wood, glass
    # or paint on the indicated part. Unseen edges extend the nearest material.
    props=[
        ['glass',[-140,-180,65,165],[-2,0,64,164]],
        ['vertical-jamb',[54,-180,169,217],[54,0,169,216]],
        ['cross-jamb',[-140,154,121,225],[0,154,121,225]],
        ['window-sill',[-140,207,166,264],[0,207,166,264]]]
    for name,(l,t,r,b),(cl,ct,cr,cb) in props:
        if name in ['window-sill','cross-jamb']:
            X,Y=np.meshgrid(np.linspace(l,r,256),np.linspace(t,b,96))
            # The sill recedes towards the wall at the right.
            Y-=X*.148
        else:X,Y=np.meshgrid(np.linspace(l,r,160),np.linspace(t,b,220))
        a=cv2.remap(clean,X.astype('f').clip(max(0,cl),cr),Y.astype('f').clip(ct,cb),cv2.INTER_LINEAR)
        tex(name,a)
    # A low-frequency illumination field on plaster. Its coefficients are fit
    # solely to unoccluded plaster, independent of the wrist and glass.
    mask=~mask & ((x>169)|(y>272-x*.148))
    nodes=[];colors=[]
    for cy in range(0,660,50):
        for cx in range(0,970,50):
            box=mask&(abs(x-cx)<23)&(abs(y-cy)<23)
            if box.sum()>120:
                nodes.append([cx,cy]);colors.append(np.median(im[box],axis=0))
    rbf=RBFInterpolator(np.array(nodes),np.array(colors),smoothing=580,kernel='thin_plate_spline')
    X,Y=np.meshgrid(np.linspace(-250,1230,160),np.linspace(-230,880,128));sample=np.c_[X.ravel(),Y.ravel()]
    result=rbf(np.clip(sample,[0,0],[911,607])).reshape(128,160,3)
    tex('plaster',np.clip(result,0,255))
if __name__=='__main__':fit()
