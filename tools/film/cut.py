import subprocess,glob,os,numpy as np
from PIL import Image,ImageDraw,ImageFont
from fontTools.ttLib import TTFont
for w in('400','700'):TTFont(f'/home/claude/web/pub/fonts/gfs-neohellenic-latin-{w}-normal.woff2').save(f'n{w}.ttf')
O=['wide','mars','pluto','diana','fightA','fightB','wall','water','hands','moon','cut','forge','sky','end'];F=[];ix={}
for s in O:
  g=sorted(glob.glob(f'f/{s}_*.jpg'));ix[s]=(len(F),len(g));F+=g
W,H=1280,720
def card(items):
  im=Image.new('RGBA',(W,H),(0,0,0,0));sh=Image.new('L',(W,H),0);d=ImageDraw.Draw(im);s=ImageDraw.Draw(sh)
  for t,sz,w,x,y in items:
    f=ImageFont.truetype(f'n{w}.ttf',sz);s.text((x,y+2),t,255,f);d.text((x,y),t,(240,238,230,255),f)
  from PIL import ImageFilter
  b=Image.new('RGBA',(W,H),(4,14,20,255));b.putalpha(sh.filter(ImageFilter.GaussianBlur(9)).point(lambda v:min(255,int(v*1.5))));b.alpha_composite(im);return b
C=[]
def add(shot,a,b,items):
  o,n=ix[shot]
  if n:C.append((o+a,o+min(b,n) if b else o+n,card(items),b is None))
add('wide',14,66,[('Eight gods. One plaza.',58,'700',72,580)])
add('mars',6,40,[('Mars',76,'700',72,560)]);add('pluto',4,34,[('Pluto',76,'700',72,560)]);add('diana',4,34,[('Diana',76,'700',72,560)])
add('end',8,None,[('Wrath of the Gods',116,'700',68,440),('Download for Mac and Windows at rohaniyer.com',34,'400',74,590)])
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-f','s16le','-ar','44100','-ac','2','-i','mix.raw','-c:v','libx264','-preset','slow','-crf','20','-maxrate','7M','-bufsize','14M','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest','wrath-of-the-gods-trailer.mp4'],stdin=subprocess.PIPE)
N=len(F);ex=36
for i in range(N+ex):
  im=Image.open(F[min(i,N-1)]).convert('RGB')
  for a,b,c,hold in C:
    if a<=i and (i<b or hold):
      k=min(1,(i-a)/8,1 if hold else (b-i)/8);L=c.copy();L.putalpha(L.getchannel('A').point(lambda v:int(v*max(0,k))));im.paste(L,(0,0),L)
  k=min(1,i/14)*min(1,max(0,(N+ex-1-i)/22))
  if k<1:im=Image.fromarray((np.asarray(im)*k).astype('u1'))
  p.stdin.write(im.tobytes())
p.stdin.close();print('ffmpeg',p.wait(),N,'frames');
