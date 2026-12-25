"""海陸遮罩：從底圖水色由外海邊界做連通填滿，區分海面(255)、內陸水域(128)、陸地(0)。"""
import cv2,numpy as np,sys
def mask(f,out,size,seedcol=(223,211,170),tol=14,close=9):
    im=cv2.imread(f); im=cv2.resize(im,size,interpolation=cv2.INTER_AREA)
    w=(np.abs(im.astype(int)-np.array(seedcol)).max(2)<tol).astype(np.uint8)*255
    w=cv2.morphologyEx(w,cv2.MORPH_CLOSE,np.ones((close,close),np.uint8))
    n,lab=cv2.connectedComponents(cv2.erode(w,np.ones((3,3),np.uint8)))
    ids=set(np.unique(lab[:,0]))-{0}
    big=max(ids,key=lambda i:(lab==i).sum()); sea=cv2.dilate((lab==big).astype(np.uint8)*255,np.ones((3,3),np.uint8))
    m=np.where(sea>0,255,np.where(w>0,128,0)).astype(np.uint8); cv2.imwrite(out,m); return m
if __name__=='__main__':
    for a in sys.argv[2:]:
        f,o=a.split(':'); w,h=map(int,sys.argv[1].split('x')); m=mask(f,o,(w,h)); print(f,(m==255).mean(),(m==128).mean())
