import subprocess,numpy as np,sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W,H=1920,1080;RAW='/mnt/user-data/uploads/Downloads/wotg-trailer-raw.h264'
def rd(args,w=W,h=H):return subprocess.Popen(['ffmpeg','-v','error',*args,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
# brightness curves of the original, for its fade in and its white-out
r=rd(['-i','ref.mp4','-vf','scale=96:54']).stdout.read();L=np.frombuffer(r,'u1').reshape(-1,54,96,3).mean((1,2,3))
full=next(i for i in range(980,1030) if L[i]>252);print('white from',full,np.round(L[975:1030:3]),'in',np.round(L[:30:3]))
full=1018;WH=1005
fin=np.minimum(1,L[:40]/L[30:60].mean());fin[24:]=1
def fsize(t,w):
  return min(range(14,140),key=lambda s:abs((lambda b:b[2]-b[0])(ImageFont.truetype('n7.ttf',s).getbbox(t))-w))
def card(t,w,x,y,a=255): # x = left ink edge, y = baseline
  f=ImageFont.truetype('n7.ttf',fsize(t,w));b=f.getbbox(t,anchor='ls');im=Image.new('RGBA',(W,H));s=Image.new('L',(W,H));ImageDraw.Draw(s).text((x-b[0]+3,y+3),t,210,f,anchor='ls');sh=Image.new('RGBA',(W,H),(6,10,14,0));sh.putalpha(s.filter(ImageFilter.GaussianBlur(1.6)));im.alpha_composite(sh);ImageDraw.Draw(im).text((x-b[0],y),t,(255,255,255,255),f,anchor='ls');q=np.asarray(im).astype('f4');bb=im.getbbox();return q[bb[1]:bb[3],bb[0]:bb[2]],bb,a/255
m=lambda t:ImageFont.truetype('n7.ttf',100).getbbox(t)[2]*.52
T=[(7,62,card('Eight gods.',404,114,934)),(70,108,card('Mars',118,112,947)),(118,163,card('Pluto',118*m('Pluto')/m('Mars'),112,947)),(170,215,card('Diana',118*m('Diana')/m('Mars'),112,947)),(226,270,card('Jupiter',118*m('Jupiter')/m('Mars'),112,947)),(278,355,card('One ruined plaza.',632,112,934)),(875,926,card('Nothing left standing.',404*m('Nothing left standing.')/m('Eight gods.'),114,934))]
tag=card('In-game footage',210,1640,1012,190)
def put(a,c,k):
  q,b,al=c;v=a[b[1]:b[3],b[0]:b[2]];A=q[...,3:]/255*al*k;v[:]=v*(1-A)+q[...,:3]*A
# a light grade: a little more contrast and depth, darker corners
x=np.arange(256)/255.;s=x*x*(3-2*x);lut=(255*(x*.80+s*.20)**.97).clip(0,255)
yy,xx=np.mgrid[0:H,0:W];vg=(1-.20*np.clip((((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2)-.55,0,1.45))[...,None].astype('f4')
isle=(255*np.clip((x-.10)/.80,0,1)**1.25)
N=1149;p=rd(['-r','24','-i',RAW]);e=rd(['-i','ref.mp4','-vf',f"select='gte(n,{full})'",'-vsync','0'])
out=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-i','ref.mp4','-map','0:v','-map','1:a','-c:a','copy','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','slow','-crf','18','-maxrate','14M','-bufsize','28M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','Wrath-of-the-Gods-Trailer.mp4'],stdin=subprocess.PIPE)
n=0
for i in range(N):
  b=p.stdout.read(W*H*3) if i<1007 else b''
  if len(b)==W*H*3:n+=1
  if i>=full:
    out.stdin.write(e.stdout.read(W*H*3));continue
  if i>=1007:
    out.stdin.write(b'\xfe'*(W*H*3));continue
  a=np.frombuffer(b,'u1').reshape(H,W,3);a=(isle if i<66 else lut)[a].astype('f4')
  g=a.mean(2,keepdims=True);a=g+(a-g)*(.84 if 66<=i<111 else 1.05);a=a*(1.14 if 111<=i<165 else 1.10 if 273<=i<357 else 1);a*=vg
  if i>=972:
    k=np.clip((i-972)/(WH-972),0,1);k=k*k;bl=Image.fromarray(a.clip(0,255).astype('u1')).resize((240,135)).filter(ImageFilter.GaussianBlur(9)).resize((W,H));a=a*(1+2.2*k)+np.asarray(bl)*1.6*k+255*k**2.2
  for s0,e0,c in T:
    if s0<=i<=e0:put(a,c,min(1,(i-s0+1)/7,(e0-i+1)/5))
  if 12<i<990:put(a,tag,1)
  if i<24:a*=fin[i]
  out.stdin.write(a.clip(0,255).astype('u1').tobytes())
out.stdin.close();print('rc',out.wait(),'game frames',n)
