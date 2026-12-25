import cv2,numpy as np,math
def rects(b,c,r):
    o=[]
    for x in b:
        p=np.array(x['p'],'float32'); m=p.mean(0)
        if math.dist(m,c)>r: continue
        (cx,cy),(w,h),a=cv2.minAreaRect(p)
        if min(w,h)<12 or max(w,h)>110: continue
        A=a if h>=w else a+90; w,h=min(w,h),max(w,h)
        o.append(dict(c=[round(float(cx),1),round(float(cy),1)],w=round(float(w),1),d=round(float(h),1),r=round(float(A),1)))
    return o
