"""draws the open spread of the Book of Bears (kazka «Пирожок») -> assets/spread.png"""
from PIL import Image,ImageDraw,ImageFont,ImageFilter; import math,os
W,H=1500,1000; im=Image.new('RGB',(W,H),'#fff3d8'); d=ImageDraw.Draw(im); F='/usr/share/fonts/truetype/liberation/LiberationSerif-%s.ttf'; ink='#7a4a2c'
for x0 in(0,750): d.rounded_rectangle((x0+45,45,x0+705,955),28,outline='#e2b15e',width=5); d.rounded_rectangle((x0+58,58,x0+692,942),22,outline='#efd29a',width=2)
# left: sun, dove, pie
cx,cy=375,430
for k in range(24):
    a=k*math.pi/12; r=250+(26 if k%2 else 0); d.line((cx+205*math.cos(a),cy+205*math.sin(a),cx+r*math.cos(a),cy+r*math.sin(a)),fill='#f0b95a',width=7)
d.ellipse((cx-190,cy-190,cx+190,cy+190),fill='#fbdca4',outline='#e9a94a',width=5)
dove=[(-120,-10),(-60,-45),(-20,-50),(-70,-150),(20,-95),(60,-40),(95,-62),(128,-48),(150,-36),(126,-28),(110,10),(50,45),(-20,40),(-70,20),(-140,38)]
d.polygon([(cx+x,cy-30+y) for x,y in dove],fill='#ffffff',outline='#b98a5a'); d.ellipse((cx+104,cy-82,cx+113,cy-73),fill='#3a6fb0')
py=cy+255; d.pieslice((cx-150,py-70,cx+150,py+110),180,360,fill='#e2a052',outline='#a8652b',width=4); d.polygon([(cx-165,py+20),(cx+165,py+20),(cx+125,py+80),(cx-125,py+80)],fill='#bcd8ea',outline='#6d93ad')
for k in range(-2,3): d.arc((cx+k*50-34,py-58,cx+k*50+34,py+40),200,340,fill='#a8652b',width=5)
hx,hy=cx,cy+385+70; 
f=ImageFont.truetype(F%'BoldItalic',62); d.text((375,860),'Пирожок',font=f,fill='#b4572f',anchor='mm')
# right: heading and lines of the tale
d.text((1125,140),'Книга Ведмедів',font=ImageFont.truetype(F%'BoldItalic',56),fill='#b4572f',anchor='mm'); f=ImageFont.truetype(F%'Regular',36)
import textwrap
T='Прибіг хлопчик на кухню, а там так смачно пахне пирогом! Обійняла його мама. А на підвіконні сидить білий голуб і дивиться просто в серце…'
y=230
d.text((840,y+22),'П',font=ImageFont.truetype(F%'Bold',120),fill='#5a76c4',anchor='lm')
for i,l in enumerate(textwrap.wrap(T[1:],30)): 
    d.text((945 if i<3 else 835,y-8 if 0 else y),l if i<3 else l,font=f,fill=ink,anchor='lm'); y+=62
a=[(1125+18*16*math.sin(t/20)**3/3,800-18*(13*math.cos(t/20)-5*math.cos(t/10)-2*math.cos(3*t/20)-math.cos(t/5))/3) for t in range(126)]; d.polygon(a,fill='#e98a94',outline='#b4572f')
im=im.filter(ImageFilter.GaussianBlur(.8)); os.makedirs('assets',exist_ok=True); im.save('assets/spread.png')
