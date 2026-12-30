import sys
from PIL import Image
out,c,w,h=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]);f=sys.argv[5:]
r=-(-len(f)//c);o=Image.new('RGB',(c*w,r*h))
for i,x in enumerate(f):o.paste(Image.open(x).convert('RGB').resize((w,h)),(w*(i%c),h*(i//c)))
o.save(out,quality=92)
