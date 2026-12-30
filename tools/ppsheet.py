import sys
from PIL import Image
t=sys.argv[1];G=['jupiter','neptune','pluto','mars','vulcan','mercury','diana','minerva']
for n,gs in(('1',G[:4]),('2',G[4:])):
    O=Image.new('RGB',(2000,1000))
    for i,g in enumerate(gs):
        O.paste(Image.open(f'/home/claude/aftertide/shots/{t}_{g}.png').convert('RGB').resize((500,500)),(i*500,0)); O.paste(Image.open(f'/home/claude/aftertide/shots/{t}h_{g}.png').convert('RGB').resize((500,500)),(i*500,500))
    O.save(f'/tmp/pp{n}.jpg',quality=90)
