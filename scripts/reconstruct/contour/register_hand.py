"""Register complete Pixal skin volumes into the directed camera coordinate system."""
from fit import WORK,ROOT,K,np,cv2,Path
from PIL import Image
from scipy.spatial import cKDTree
import sys
from register import read_glb,fit_pose,align,visible_paint
def run(i):
    folder=WORK/f'register-{i}';folder.mkdir(exist_ok=True)
    a=np.array(Image.open(WORK/f'isolated-{i}.png'))
    mask=np.any(a!=232,axis=2)
    model,faces,uv,paint=read_glb(WORK/f'hand-{i}.glb')
    verts=fit_pose(model,faces,uv,paint,a,mask,K,3.0,folder)
    verts=align(verts,faces,uv,paint,a,mask,K)
    im,*_=visible_paint(verts,faces,uv,paint,K,mask.shape)
    Image.fromarray(im).save(folder/'fit.jpg')
    np.savez_compressed(folder/'donor.npz',xyz=verts,tri=faces,uv=uv)
    Image.fromarray(paint).save(folder/'paint.webp',quality=94)
if __name__=='__main__':
    for i in sys.argv[1:]:run(int(i))
