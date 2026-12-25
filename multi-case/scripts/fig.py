import subprocess,re,sys
from PIL import Image
# fig.py pdf pages(comma) dpi cols out
def r(pdf,p,dpi):
    subprocess.run(['pdftoppm','-f',str(p),'-l',str(p),'-r',str(dpi),'-png','-singlefile',pdf,'/tmp/_f']); return Image.open('/tmp/_f.png').convert('RGB')
a=sys.argv; ims=[r(q.split(':')[0],q.split(':')[1],int(a[2])) for q in a[1].split(',')]; c=int(a[3]); w=max(i.width for i in ims);h=max(i.height for i in ims); o=Image.new('RGB',(w*c,h*((len(ims)+c-1)//c)),'white')
for k,i in enumerate(ims): o.paste(i,((k%c)*w,k//c*h))
o.save(a[4]); print(o.size)
