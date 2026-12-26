"""Terra Atlas • native Windows Tkinter geography trainer."""
import base64, io, json, math, random, re, sys, threading, urllib.request, os
from functools import lru_cache
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, filedialog, simpledialog
from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageOps, ImageFilter
import numpy as np

VERSION = "1.0.0"
BASE = Path(__file__).resolve().parent
# A JSON file can also be dropped onto the Windows executable.
DATA = Path(sys.argv[1]) if __name__=='__main__' and len(sys.argv)==2 and sys.argv[1].lower().endswith('.json') else BASE/'TerraAtlas.json'
try:
    DB=json.loads(DATA.read_text(encoding='utf8'))
    if DB.get('title')!='Terra Atlas' or not {'places','features','landmarks','cover','regions'}<=DB.keys():
        raise ValueError('Expected a Terra Atlas game file.')
except (ValueError,OSError,AttributeError) as error:
    messagebox.showerror('Terra Atlas','Could not read the game data. '+str(error))
    raise SystemExit(1)
P = DB['places']
REG = {'World':'World map','Globe':'Globe', **{k:v for k,v in DB['regions'].items() if k!='AQ'}}
BOUNDS = {'World':(-180,-60,180,85),'NA':(-172,6,-10,85),'SA':(-84,-57,-32,14),
          'AF':(-27,-36,57,39),'AS':(24,-12,181,80),'EU':(-26,34,62,72),'OC':(110,-49,207,11)}
TYPES = {'Rivers':'#147ba5','Ranges':'#855347','Lakes':'#334ba4','Deserts':'#ce7b1f','Volcanoes':'#c74632'}
INK,TEAL,MUTED,LINE,PAPER,WHITE,ORANGE = '#102f34','#106a60','#526c6c','#d9dfd9','#f4f4ed','#fffefa','#cf562c'
W,H=1240,780
MW,MH=858,604
MX,MY=32,110
def clamp(x,a,b):return max(a,min(x,b))
def photo(data):return Image.open(io.BytesIO(base64.b64decode(data))).convert('RGB')
@lru_cache(80)
def flag(k):return photo(P[k]['png'])
@lru_cache(32)
def view(i):return photo(DB['landmarks'][i]['jpeg'])
@lru_cache(90)
def font(size,style=''):
    return ImageFont.truetype({'b':'segoeuib.ttf','s':'georgiab.ttf','g':'georgia.ttf','':'segoeui.ttf','i':'seguisym.ttf'}[style],size)
def txt(d,x,y,string,size=16,color=INK,style='',anchor='lm',limit=None):
    string=str(string)
    while limit and size>10 and font(size,style).getlength(string)>limit:size-=1
    d.text((x,y),string,fill=color,font=font(size,style),anchor=anchor)
def wrap(d,x,y,string,width,size=16,col=MUTED,style='',center=False):
    line=''
    for word in string.split()+[None]:
        if word is None or (line and font(size,style).getlength(line+' '+word)>width):
            txt(d,x,y,line,size,col,style,'mm' if center else 'lm',width)
            line=''
            y+=size+6
        if word:line=(line+' '+word).strip()
    return y
def box(d,x,y,w,h,c,r=12,stroke=None,width=1):
    d.rounded_rectangle((x,y,x+w-1,y+h-1),r,fill=c,outline=stroke,width=width)
def tile(img,src,x,y,w,h,r=10):
    mask=Image.new('L',(w,h))
    box(ImageDraw.Draw(mask),0,0,w,h,255,r)
    img.paste(ImageOps.fit(src,(w,h),method=Image.Resampling.LANCZOS),(x,y),mask)
def sequence(k,region):
    if k=='RU' and region=='EU':return (41,56)
    if k=='RU' and region=='AS':return (100,62)
    return P[k]['point']
def belongs(k,reg):
    return reg=='Globe' or (reg=='World' and k!='AQ') or P[k]['region']==reg or (k=='RU' and reg=='AS')
def piece(k,w=204,h=150,reg=None,paint=None):
    # Normalize near the main landmass so distant islands cannot shrink the piece.
    a,b=sequence(k,reg)
    parts=[]
    for poly in P[k]['polygons']:
        shape=poly[0]
        dx=360*round((a-shape[0][0])/360)
        if k=='RU' and reg=='EU':
            if min(x+dx for x,y in shape)>60:continue
            shape=[(min(60,x+dx),y) for x,y in shape]
            dx=0
        if parts and (abs(shape[0][0]+dx-a)>24 or abs(shape[0][1]-b)>20):continue
        parts.append([(x+dx,-y*1.18) for x,y in shape])
    xs,ys=zip(*(v for part in parts for v in part))
    scale=min((w-6)/max(.0001,max(xs)-min(xs)),(h-6)/max(.0001,max(ys)-min(ys)))
    mask=Image.new('L',(w*3,h*3))
    for part in parts:
        ImageDraw.Draw(mask).polygon([(3*(w/2+(x-(max(xs)+min(xs))/2)*scale),3*(h/2+(y-(max(ys)+min(ys))/2)*scale)) for x,y in part],255)
    mask=mask.resize((w,h),Image.Resampling.LANCZOS)
    im=Image.new('RGBA',(w,h),TEAL)
    if paint:im.paste(flag(paint).resize((w,h)))
    im.putalpha(mask)
    return im

# Each texel holds a place ID. Rendering and picking use the same projection.
D=28
KEY=['']+list(P)
ID={k:i for i,k in enumerate(KEY)}
@lru_cache(1)
def texture():
    img=Image.new('L',(360*D,180*D))
    draw=ImageDraw.Draw(img)
    def ring(path,val):
        draw.polygon([((x+180)*D,(90-y)*D) for x,y in path],val)
    for path in DB.get('context',[]):ring(path,250)
    for k in sorted(P,key=lambda k:-P[k]['area']):
        for outer,*holes in P[k]['polygons']:
            ring(outer,ID[k])
            for hole in holes:ring(hole,0)
    for path in DB.get('lakes',[]):ring(path,0)
    return img
@lru_cache(1)
def earth_array():
    return np.asarray(texture())
class Map:
    def __init__(self,game):
        self.g=game
        self.reg=game.region
        self.globe=self.reg=='Globe'
        self.reset()
    def reset(self):
        self.zoom=1
        if self.globe:self.lon,self.lat=12,16
        else:
            l,b,r,t=BOUNDS[self.reg]
            self.lon,self.lat=(l+r)/2,(b+t)/2
            self.aspect=1.12 if self.reg=='World' else 1.45 if self.reg=='EU' else 1.18
            self.scale=min((MW-34)/(r-l),(MH-34)/(t-b)/self.aspect)
    def project(self,x,y):
        if self.globe:
            a,b,c=map(math.radians,(x-self.lon,y,self.lat))
            if math.sin(b)*math.sin(c)+math.cos(b)*math.cos(c)*math.cos(a)<0:return None
            return (MW/2+self.rad*math.cos(b)*math.sin(a),MH/2-self.rad*(math.cos(c)*math.sin(b)-math.sin(c)*math.cos(b)*math.cos(a)))
        shift=360*round((self.lon-x)/360) if self.reg in ['OC','AS','NA'] else 0
        return MW/2+(x+shift-self.lon)*self.s,MH/2+(self.lat-y)*self.s*self.aspect
    def move(self,dx,dy):
        s=self.rad*math.pi/180 if self.globe else self.s
        self.lon-=dx/s
        self.lat+=dy/s/(1 if self.globe else self.aspect)
        self.lat=clamp(self.lat,-90,90)
        if self.globe:self.lon=(self.lon+180)%360-180
        else:self.lon=clamp(self.lon,-180,210 if self.reg=='OC' else 180)
    def magnify(self,f,x=MW/2,y=MH/2):
        z=clamp(self.zoom*f,1,12)
        if z==1:self.reset()
        else:
            self.move((x-MW/2)*(self.zoom/z-1),(y-MH/2)*(self.zoom/z-1))
            self.zoom=z
    def raster(self,fast):
        self.rad=(MH/2-16)*self.zoom
        factor=(.5 if self.globe else 1) if fast else 2
        w,h=int(MW*factor),int(MH*factor)
        tex=texture()
        if not self.globe:
            self.s=self.scale*self.zoom
            step=self.s*factor
            ox=(self.lon+180)*D-w/2*D/step
            oy=(90-self.lat)*D-h/2*D/(step*self.aspect)
            data=tex.transform((w,h),Image.Transform.AFFINE,(D/step,0,ox,0,D/(step*self.aspect),oy))
            if self.reg in ['OC','AS','NA']:
                for shift in [-tex.width,tex.width]:
                    start=max(0,math.ceil((shift-ox)*step/D))
                    end=min(w,math.floor((shift+tex.width-ox)*step/D))
                    if end>start:
                        data.paste(tex.transform((end-start,h),Image.Transform.AFFINE,(D/step,0,ox+start*D/step-shift,0,D/(step*self.aspect),oy)),(start,0))
            ids=np.array(data)
            ids[ids==ID['AQ']]=0
            grid=(np.abs(((ox+np.arange(w)*D/step)/D+10)%20-10)<.4/self.s)[None,:] | (np.abs(((oy+np.arange(h)*D/(step*self.aspect))/D+10)%20-10)<.4/self.s)[:,None]
            return ids,grid,None
        # Orthographic projection, including both poles.
        x=(np.arange(w,dtype='f')-w/2)/(self.rad*factor)
        y=(h/2-np.arange(h,dtype='f')[:,None])/(self.rad*factor)
        z=1-x*x-y*y
        outside=z<0
        np.sqrt(np.maximum(z,0),out=z)
        c=math.cos(math.radians(self.lat))
        s=math.sin(math.radians(self.lat))
        a=np.degrees(np.arctan2(x,c*z-s*y))+self.lon
        b=np.degrees(np.arcsin(np.clip(c*y+s*z,-1,1)))
        ids=earth_array()[np.clip(((90-b)*D).astype('i'),0,180*D-1),((180+a)*D).astype('i')%(360*D)]
        ids[outside]=0
        grid=((np.abs((a+10)%20-10)<.12/self.zoom)|(np.abs((b+10)%20-10)<.12/self.zoom)) & ~outside if not fast else np.zeros_like(outside)
        return ids,grid,outside
    def render(self,fast=False):
        g=self.g
        ids,grid,outside=self.raster(fast)
        F=1 if fast else 2
        if not fast:self.ids=Image.fromarray(ids[::F,::F].copy())
        pal=np.zeros((256,3),np.uint8)
        pal[:]=[195,210,200]
        pal[0]=[198,227,231]
        for k in g.valid:
            pal[ID[k]]=[249,244,220] if k not in g.placed else [110,193,165]
        rgb=pal[ids]
        rgb[grid&(ids==0)]=[171,211,218]
        if outside is not None:rgb[outside]=[22,56,66]
        border=ids.copy()
        if g.mode==2:
            remap=np.arange(256,dtype='uint8')
            for k in g.valid-g.placed:remap[ID[k]]=249
            border=remap[ids]
        edge=np.zeros_like(ids,bool)
        edge[:,1:]=border[:,1:]!=border[:,:-1]
        edge[1:]|=border[1:]!=border[:-1]
        rgb[edge]=[83,122,120]
        if F==2:rgb[:-1][edge[1:]]=[108,142,134]
        im=Image.fromarray(rgb)
        self.base=im.resize((MW,MH),Image.Resampling.LANCZOS if not fast else Image.Resampling.BILINEAR) if im.size!=(MW,MH) else im
        self.pins={}
        self.paths={}
        if g.mode==3:
            for i in g.pool:
                obj=DB['features'][i]
                self.pins[i]=self.project(*obj['point'])
                self.paths[i]=[]
                for path in obj.get('lines',[]):
                    run=[]
                    for point in path:
                        p=self.project(*point)
                        if not p or (run and math.dist(run[-1],p)>MW/2):
                            if len(run)>1:self.paths[i].append(run)
                            run=[]
                        if p:run.append(p)
                    if len(run)>1:self.paths[i].append(run)
            self.pins={k:v for k,v in self.pins.items() if v}
        else:
            s=self.rad*math.pi/180 if self.globe else self.s
            for k in sorted(g.valid):
                if P[k]['area']*s*s<80 or k in ('VA','SM','MC','LI','AD','MT','SG'):
                    pt=self.project(*sequence(k,self.reg))
                    if pt:self.pins[k]=pt
        self.dots(ImageDraw.Draw(self.base))
        self.base_drawn=True
    def dots(self,d):
        for i,segments in self.paths.items():
            for run in segments:d.line(run,TYPES['Rivers'],2)
        for k,(x,y) in self.pins.items():
            feature=self.g.mode==3
            c=TYPES[DB['features'][k]['kind']] if feature else '#386a70'
            if k in self.g.placed:c='#178759'
            r=5 if feature else 3
            d.ellipse((x-r,y-r,x+r,y+r),c,outline=WHITE)
    def pick(self,x,y):
        if not (0<=x<MW and 0<=y<MH):return None
        best=min(((math.hypot(x-a,y-b),k) for k,(a,b) in self.pins.items()),default=(100,None))
        if best[0]<=(9 if self.g.mode==3 else 3.65):return best[1]
        if self.g.mode==3:
            dist,found=7,None
            for i,segments in self.paths.items():
                for run in segments:
                    for (a,b),(u,v) in zip(run,run[1:]):
                        if min(a,u)-7<=x<=max(a,u)+7 and min(b,v)-7<=y<=max(b,v)+7:
                            q=clamp(((x-a)*(u-a)+(y-b)*(v-b))/max(.0001,(u-a)**2+(v-b)**2),0,1)
                            length=math.hypot(x-a-q*(u-a),y-b-q*(v-b))
                            if length<dist:dist,found=length,i
            return found
        n=self.ids.getpixel((int(x),int(y)))
        if n<len(KEY) and KEY[n] in self.g.valid:return KEY[n]
    def highlight(self,k,showflag=False):
        im=self.base.copy()
        d=ImageDraw.Draw(im)
        if self.g.mode==3:
            for run in self.paths.get(k,[]):d.line(run,ORANGE,4)
        else:
            mask=self.ids.point([255 if n==ID[k] else 0 for n in range(256)])
            rect=mask.getbbox()
            if rect:
                x,y,r,b=rect
                w,h=r-x,b-y
                m=mask.crop(rect)
                fill=Image.new('RGB',(w,h),'#40b49b')
                if showflag:
                    pic=flag(self.g.target)
                    if h>w*1.15:pic=pic.transpose(Image.Transpose.ROTATE_270)
                    # Focus on the main landmass if overseas territory stretches the bounding box.
                    if not self.globe and k in ('US','FR','NL','NO','GB','RU','DK','ES','PT','NZ','CL','AU'):
                        pts=[self.project(*v) for v in P[k]['polygons'][0][0]]
                        xx,yy=zip(*pts)
                        l,t=max(0,int(min(xx))-x),max(0,int(min(yy))-y)
                        rw,rh=min(w,int(max(xx))-x+1)-l,min(h,int(max(yy))-y+1)-t
                        if rw>0 and rh>0:
                            pic=flag(self.g.target)
                            if rh>rw*1.15:pic=pic.transpose(Image.Transpose.ROTATE_270)
                            fill=pic.resize((w,h))
                            fill.paste(pic.resize((rw,rh)),(l,t))
                        else:fill=pic.resize((w,h))
                    else:fill=pic.resize((w,h))
                left,top=max(0,x-2),max(0,y-2)
                rim=mask.crop((left,top,min(MW,r+2),min(MH,b+2))).filter(ImageFilter.MaxFilter(3))
                im.paste(INK,(left,top,left+rim.width,top+rim.height),rim)
                im.paste(fill,(x,y),m)
        pt=self.pins.get(k)
        if pt:
            x,y=pt
            if self.g.mode!=3:
                magnified=piece(k,44,44,self.reg,self.g.target if showflag else None)
                d.ellipse((x-25,y-25,x+25,y+25),WHITE,outline=TEAL,width=2)
                im.paste(magnified,(round(x)-22,round(y)-22),magnified)
            else:d.ellipse((x-10,y-10,x+10,y+10),outline=ORANGE,width=4)
        return im

class Game:
    def __init__(self,root):
        self.root=root
        root.title('Terra Atlas    •    Geography practice')
        root.configure(bg=INK)
        sw,sh=root.winfo_screenwidth(),root.winfo_screenheight()
        width=min(W,sw-40,int((sh-95)*W/H))
        root.geometry(f'{width}x{round(width*H/W)}')
        root.minsize(830,525)
        root.iconphoto(True,ImageTk.PhotoImage(view(77).resize((48,48))))
        self.c=tk.Canvas(root,bg=INK,highlightthickness=0)
        self.c.pack(fill='both',expand=True)
        self.canvas_item=self.c.create_image(0,0,anchor='nw')
        self.ghost=self.c.create_image(0,0,anchor='nw')
        self.mode=0
        self.region='World'
        self.count=10
        self.kinds=set(TYPES)
        self.named=True
        self.scale=1
        self.ox=self.oy=0
        self.buttons=[]
        self.cover=photo(DB['cover'])
        self.page='home'
        self.drag=self.pan=None
        self.resizejob=None
        self.c.bind('<Configure>',self.resize)
        self.c.bind('<Motion>',self.motion)
        self.c.bind('<ButtonPress-1>',self.down)
        self.c.bind('<ButtonRelease-1>',self.up)
        self.c.bind('<MouseWheel>',self.wheel)
        root.bind('<Escape>',lambda e:self.home())
        root.bind('<Return>',lambda e:self.next() if self.page=='game' and self.solved else self.start() if self.page=='home' else None)
        root.bind('<Key>',self.key)
        self.home()
    def resize(self,event):
        if self.resizejob:self.root.after_cancel(self.resizejob)
        self.resizejob=self.root.after(50,self.refit)
    def refit(self):
        self.resizejob=None
        w,h=self.c.winfo_width(),self.c.winfo_height()
        self.scale=min(w/W,h/H)
        self.ox=(w-W*self.scale)/2
        self.oy=(h-H*self.scale)/2
        self.display()
    def display(self):
        pic=self.frame
        if self.scale!=1:pic=pic.resize((max(1,round(W*self.scale)),max(1,round(H*self.scale))),Image.Resampling.BILINEAR)
        self.tkpic=ImageTk.PhotoImage(pic)
        self.c.itemconfigure(self.canvas_item,image=self.tkpic)
        self.c.coords(self.canvas_item,self.ox,self.oy)
    def new(self,page):
        self.page=page
        self.buttons=[]
        self.frame=Image.new('RGB',(W,H),PAPER)
        self.d=d=ImageDraw.Draw(self.frame)
        box(d,0,0,W,74,WHITE,0)
        d.line((0,73,W,73),LINE)
        d.ellipse((35,15,78,58),TEAL)
        d.ellipse((54,22,66,34),'#ffc370')
        d.polygon([(38,47),(50,29),(57,39),(64,32),(75,47)],WHITE)
        txt(d,92,36,'Terra Atlas',27,INK,'s')
        self.hit(28,10,240,54,self.home)
        if page=='home':
            txt(d,1013,37,'v'+VERSION,14,MUTED,'b','rm')
            self.button(1032,17,172,40,'Check for updates',self.updates)
        else:self.button(1050,17,155,40,'Back to setup',self.home)
        return d
    def hit(self,x,y,w,h,cb):self.buttons.append((x,y,w,h,cb))
    def button(self,x,y,w,h,text,cb,selected=False,main=False):
        col=TEAL if main else '#def0e8' if selected else WHITE
        box(self.d,x,y,w,h,col,10,TEAL if selected else LINE if not main else None,2 if selected else 1)
        txt(self.d,x+w/2,y+h/2-1,text,18 if main else 15,WHITE if main else TEAL if selected else INK,'b','mm',w-12)
        if cb:self.hit(x,y,w,h,cb)
    def home(self):
        self.drag=self.pan=None
        self.c.itemconfigure(self.ghost,image='')
        d=self.new('home')
        tile(self.frame,self.cover,36,95,1168,181,18)
        shade=Image.new('RGB',(630,181),INK)
        alpha=Image.new('L',shade.size)
        for i in range(630):ImageDraw.Draw(alpha).line((i,0,i,180),int(200*(1-(i/630)**2)))
        shape=Image.new('L',(1168,181))
        box(ImageDraw.Draw(shape),0,0,1168,181,255,18)
        alpha.paste(0,mask=ImageOps.invert(shape.crop((0,0,630,181))))
        self.frame.paste(shade,(36,95),alpha)
        txt(d,69,134,'WORLD GEOGRAPHY    /    FIELD GUIDE  01',14,'#ffcf92','b')
        txt(d,67,184,'Where to next?',45,WHITE,'s')
        txt(d,70,234,'200 places     •     102 physical features     •     225 landmarks',17,WHITE)
        txt(d,36,307,'Choose an activity',23,INK,'s')
        cards=[('Flags','Match a flag to its shape',11),('Country names','Find the named country',8),('Country puzzle','Fit the missing pieces',77),('Physical features','Find rivers and landforms',76),('Landmarks','Place illustrated sights',3)]
        for i,(title,caption,art) in enumerate(cards):
            x=36+i*236
            chosen=self.mode==i
            box(d,x,333,224,157,WHITE,14,TEAL if chosen else LINE,3 if chosen else 1)
            tile(self.frame,view(art),x+6,339,212,84,9)
            if i==0:
                for j,k in enumerate(['SE','CA','JP']):
                    box(d,x+31+51*j,361,56,43,WHITE,4)
                    self.frame.paste(flag(k).resize((50,37)),(x+34+51*j,364))
            if i==2:
                for k,l in [('BR',0),('AR',1)]:
                    a=piece(k,67,70)
                    self.frame.paste(a,(x+53+l*50,346),a)
            if chosen:
                d.ellipse((x+183,345,x+212,374),TEAL,outline=WHITE,width=2)
                d.line([(x+191,359),(x+196,364),(x+205,354)],WHITE,3)
            txt(d,x+15,443,title,19,TEAL if chosen else INK,'b')
            txt(d,x+15,468,caption,14,MUTED,limit=197)
            self.hit(x,333,224,157,lambda n=i:self.choose(n))
        txt(d,36,520,'Map',21,INK,'s')
        txt(d,1203,521,'Antarctica is on the globe only.' if self.mode!=2 else 'Puzzle pieces use continent maps.',15,MUTED,'','rm')
        mapping=list(REG)[2:] if self.mode==2 else list(REG)
        cell=1176//len(mapping)
        for j,k in enumerate(mapping):
            self.button(36+j*cell,545,cell-8,43,REG[k],lambda key=k:self.setvalue('region',key),self.region==k)
        if self.mode==3:
            txt(d,37,628,'Include',16,INK,'b')
            for j,k in enumerate(TYPES):
                x=120+j*181
                self.button(x,607,168,43,k,lambda key=k:self.toggle(key),k in self.kinds)
                box(d,x+12,620,17,17,TYPES[k] if k in self.kinds else WHITE,4,TYPES[k])
                if k in self.kinds:d.line([(x+15,628),(x+19,632),(x+26,624)],WHITE,2)
            txt(d,1201,629,str(len(self.deck()))+' available',15,MUTED,'b','rm')
        elif self.mode==2:
            self.button(36,607,209,44,'With country names',lambda:self.setvalue('named',True),self.named)
            self.button(255,607,180,44,'Outlines only',lambda:self.setvalue('named',False),not self.named)
            txt(d,454,628,'Drag each piece onto the blank continent. It snaps into place.',16,MUTED)
        else:
            txt(d,37,628,['Drag the flag across the map to see it fill each shape. Drop it on its home country.',
                          'Move over a country to highlight it. Click to answer. Zoom in for small islands and enclaves.',
                          '','','Drag the picture to the country where you would find this landmark.'][self.mode],17,MUTED)
        d.line((36,673,1204,673),LINE,2)
        txt(d,36,720,'Round length',17,INK,'b')
        for j,num in enumerate((5,10,25,0)):
            self.button(167+j*82,698,73,45,str(num or 'All'),lambda k=num:self.setvalue('count',k),self.count==num)
        size=len(self.deck())
        n=min(size,self.count or size)
        txt(d,511,720,f'{n} of {size} cards',15,MUTED)
        if size:self.button(947,693,257,56,'Start practice    →',self.start,main=True)
        else:txt(d,1200,721,'Choose a feature available on this map.',16,ORANGE,'b','rm')
        self.display()
    def setvalue(self,attr,value):
        setattr(self,attr,value)
        self.home()
    def choose(self,i):
        self.mode=i
        if i==2 and self.region in ('Globe','World'):self.region='SA'
        self.home()
    def toggle(self,k):
        self.kinds.symmetric_difference_update({k})
        self.home()
    def deck(self):
        if self.mode==3:
            return [i for i,v in enumerate(DB['features']) if v['kind'] in self.kinds and (v['region']==self.region or self.region=='Globe' or self.region=='World' and v['region']!='AQ')]
        if self.mode==4:return [i for i,v in enumerate(DB['landmarks']) if belongs(v['place'],self.region)]
        return [k for k in P if belongs(k,self.region)]
    def start(self,review=None):
        self.pool=self.deck()
        if not self.pool:return
        self.valid={k for k in P if belongs(k,self.region)}
        self.questions=(review or self.pool).copy()
        random.shuffle(self.questions)
        if self.count and not review:self.questions=self.questions[:self.count]
        self.missed=[]
        self.placed=set()
        self.index=0
        self.score=0
        self.board=Map(self)
        self.load()
    def load(self):
        self.solved=self.used=self.skipped=False
        self.drag=self.pan=None
        self.hover=None
        self.message=''
        self.item=i=self.questions[self.index]
        self.target=DB['landmarks'][i]['place'] if self.mode==4 else i
        self.obj=DB['features'][i] if self.mode==3 else P[self.target]
        self.answer=self.obj['name']
        self.position=self.obj['point'] if self.mode==3 else sequence(self.target,self.region)
        self.board.reset()
        # Keep the initial globe orientation neutral so the camera gives no clues.
        self.board.render()
        self.paint()
    def paint(self):
        d=self.new('game')
        txt(d,278,36,DB['activities'][self.mode] if self.mode!=3 else 'Physical features',20,TEAL,'b')
        txt(d,792,36,'First try',15,MUTED,'','rm')
        txt(d,806,36,f'{self.score} / {len(self.questions)}',19,INK,'b')
        txt(d,1025,36,REG[self.region],16,INK,'b','rm')
        box(d,30,108,MW+4,MH+4,LINE,14)
        self.drawmap()
        box(d,912,110,296,MH,WHITE,16,LINE)
        txt(d,934,142,f'CARD   {self.index+1:02}   /   {len(self.questions):02}',14,TEAL,'b')
        box(d,934,165,252,6,'#e2ece4',3)
        box(d,934,165,max(6,int(252*(self.index+1)/len(self.questions))),6,TEAL,3)
        m=self.mode
        label=['Place this flag','Find this place','Place this piece','Find the feature','Place this sight'][m]
        txt(d,1060,205,label,22,INK,'s','mm')
        self.object_img=None
        self.area=(930,228,260,228)
        if m==0:
            self.object_img=flag(self.target).resize((204,153),Image.Resampling.LANCZOS)
            box(d,956,247,208,157,LINE,2)
            self.frame.paste(self.object_img,(958,249))
            txt(d,1060,431,'Drag the flag to the map',15,MUTED,'b','mm')
        elif m==4:
            self.object_img=view(self.item).resize((176,176),Image.Resampling.LANCZOS)
            tile(self.frame,self.object_img,972,227,176,176)
            wrap(d,1060,425,DB['landmarks'][self.item]['name'],255,16,INK,'b',True)
        elif m==2:
            self.object_img=piece(self.target,195,153,self.region)
            self.frame.paste(self.object_img,(963,242),self.object_img)
            txt(d,1060,425,self.answer if self.named or self.solved else 'Mystery outline',20,INK,'b','mm',254)
        else:
            box(d,932,241,256,178,'#eff4ec',14)
            kind='COUNTRY OR REGION' if m==1 else self.obj['kind'].upper()
            txt(d,1060,271,kind,13,TEAL,'b','mm')
            wrap(d,1060,316,self.answer,232,23,INK,'s',True)
            txt(d,1060,440,'Click the shape' if m==1 else 'Click its dot or river line',15,MUTED,'b','mm')
        d.line((934,466,1186,466),LINE)
        if self.solved:
            txt(d,934,493,('Revealed' if self.skipped else 'Correct')+'  •  '+self.answer,18,TEAL,'b','lm',250)
            if m==3:fact=self.obj['fact']
            elif self.target=='AQ':fact='Antarctica is a continent. Its blue and white emblem is an unofficial flag design.'
            elif m==4:fact=DB['landmarks'][self.item]['name']+' is in '+self.answer+', '+DB['regions'][self.obj['region']]+'.'
            else:
                sight=next(a['name'] for a in DB['landmarks'] if a['place']==self.target)
                fact=DB['regions'][self.obj['region']]+'   •   Look for '+sight+' here.'
            wrap(d,934,525,fact,250,16)
            self.button(934,637,252,52,'See results   →' if self.index+1==len(self.questions) else 'Next card   →',self.next,main=True)
        else:
            instructions=['Drop the flag on its country. You can also click to answer.','Move over the map to highlight a country. Tiny places expand as you hover.','Drop the outline in the right place on the blank map.','Match the name to a marker. Zoom in to separate nearby features.','Drag the picture to its country or click a country to answer.']
            wrap(d,934,499,self.message or instructions[m],250,16,ORANGE if self.message else MUTED,'b' if self.message else '')
            if m==3:
                d.ellipse((934,595,946,607),TYPES[self.obj['kind']])
                txt(d,956,600,self.obj['kind']+' layer',15,MUTED)
            self.button(934,637,120,52,'Hint',self.hint)
            self.button(1065,637,121,52,'Reveal',self.reveal)
        txt(d,33,747,('Drag to rotate' if self.board.globe else 'Drag to pan')+'     •     Scroll to zoom     •     Arrow keys to move',15,MUTED)
        for n,(s,action) in enumerate([('−',lambda:self.zoom(.7)),('+',lambda:self.zoom(1.45)),('Reset',self.reset)]):
            self.button(700+55*n,727,49 if n!=2 else 80,40,s,action)
        txt(d,1060,746,'Enter to continue' if self.solved else 'Esc returns to setup',14,MUTED,'','mm')
        self.display()
    def drawmap(self):
        k=self.target if self.solved else self.hover
        show=k is not None and (self.mode!=2 or self.solved)
        im=self.board.highlight(k,self.mode==0) if show else self.board.base
        corners=Image.new('L',(MW,MH))
        box(ImageDraw.Draw(corners),0,0,MW,MH,255,12)
        self.frame.paste(im,(MX,MY),corners)
        if (self.used and self.message.startswith('Look')) or self.solved:
            p=self.board.project(*self.position)
            if p and 17<p[0]<MW-17 and 17<p[1]<MH-17:
                x,y=p[0]+MX,p[1]+MY
                self.d.ellipse((x-16,y-16,x+16,y+16),outline=ORANGE,width=3)
        box(self.d,MX+14,MY+14,76,34,WHITE,9)
        txt(self.d,MX+52,MY+30,f'{self.board.zoom:.1f}×',15,TEAL,'b','mm')
    def hint(self):
        self.used=True
        self.message='Look inside the orange ring. Try placing it there.'
        self.center()
    def center(self):
        self.board.lon,self.board.lat=self.position
        self.board.zoom=max(2,self.board.zoom)
        if self.mode!=3 and P[self.target]['area']<2:self.board.zoom=max(self.board.zoom,7)
        self.redraw()
    def reveal(self):
        self.skipped=self.used=True
        self.complete()
        self.center()
    def answer_at(self,k):
        if k is None or self.solved:return
        if k==self.target:self.complete()
        else:
            self.used=True
            wrong=DB['features'][k]['name'] if self.mode==3 else P[k]['name']
            self.message='That’s '+wrong+'. Try again.' if self.mode!=2 or self.named else 'That piece fits somewhere else. Try again.'
            self.paint()
    def complete(self):
        self.solved=True
        self.placed.add(self.target)
        if self.used:self.missed.append(self.item)
        else:self.score+=1
        self.redraw()
    def next(self):
        self.index+=1
        if self.index<len(self.questions):self.load()
        else:self.results()
    def results(self):
        d=self.new('results')
        tile(self.frame,self.cover,36,97,1168,258,16)
        box(d,259,284,722,433,WHITE,22,LINE)
        txt(d,620,332,'ROUND COMPLETE',16,TEAL,'b','mm')
        txt(d,620,402,f'{self.score} / {len(self.questions)}',65,INK,'s','mm')
        txt(d,620,466,'correct on the first try',21,MUTED,'','mm')
        txt(d,620,520,f'{len(self.missed)} cards to review' if self.missed else 'Every card correct without a hint!',18,TEAL,'b','mm')
        self.button(357,572,250,55,'New round',self.start,main=not self.missed)
        self.button(632,572,250,55,'Retry missed cards' if self.missed else 'Choose an activity',lambda:self.start(self.missed) if self.missed else self.home(),main=bool(self.missed))
        txt(d,620,670,'Hinted and revealed cards are included in review.',15,MUTED,'','mm')
        self.display()

    def redraw(self):
        self.hover=None
        self.board.render()
        self.paint()
    def reset(self):
        self.board.reset()
        self.redraw()
    def zoom(self,f,x=MW/2,y=MH/2):
        self.board.magnify(f,x,y)
        self.redraw()
    def coords(self,e):return ((e.x-self.ox)/self.scale,(e.y-self.oy)/self.scale)
    def action(self,x,y):
        for a,b,w,h,cb in self.buttons:
            if a<=x<a+w and b<=y<b+h:return cb
    def down(self,e):
        x,y=self.coords(e)
        action=self.action(x,y)
        if action:
            action()
            return
        if self.page!='game':return
        a,b,w,h=self.area
        if not self.solved and self.object_img and a<=x<a+w and b<=y<b+h:
            self.drag=True
            im=self.object_img.copy()
            im.thumbnail((int(98*self.scale),int(86*self.scale)))
            self.tkghost=ImageTk.PhotoImage(im)
            self.c.itemconfigure(self.ghost,image=self.tkghost)
            self.motion(e)
        elif MX<=x<MX+MW and MY<=y<MY+MH:self.pan=(x,y,self.board.lon,self.board.lat,False)
    def motion(self,e):
        x,y=self.coords(e)
        if self.drag:self.c.coords(self.ghost,e.x+12,e.y+12)
        if self.page!='game':
            self.c.config(cursor='hand2' if self.action(x,y) else '')
            return
        if self.pan:
            a,b,u,v,moved=self.pan
            if moved or math.hypot(x-a,y-b)>4:
                self.pan=(a,b,u,v,True)
                self.board.lon,self.board.lat=u,v
                self.board.move(x-a,y-b)
                self.hover=None
                self.board.render(True)
                self.drawmap()
                self.display()
            return
        can_drag=not self.solved and self.object_img and 930<=x<1190 and 228<=y<456
        k=None if self.solved else self.board.pick(x-MX,y-MY)
        self.c.config(cursor='crosshair' if self.drag else 'hand2' if self.action(x,y) or k is not None or can_drag else 'fleur' if MX<x<MX+MW and MY<y<MY+MH else '')
        if k!=self.hover:
            self.hover=k
            self.drawmap()
            self.display()
    def up(self,e):
        if self.page!='game':return
        x,y=self.coords(e)
        if self.drag or self.pan:
            moved=self.pan and self.pan[4]
            self.c.itemconfigure(self.ghost,image='')
            self.drag=self.pan=None
            if moved:self.redraw()
            else:self.answer_at(self.board.pick(x-MX,y-MY))
    def wheel(self,e):
        if self.page!='game':return
        x,y=self.coords(e)
        if MX<=x<MX+MW and MY<=y<MY+MH:self.zoom(1.35 if e.delta>0 else 1/1.35,x-MX,y-MY)
    def key(self,e):
        if self.page!='game':return
        keys={'Left':(85,0),'Right':(-85,0),'Up':(0,85),'Down':(0,-85)}
        if e.keysym in keys:
            self.board.move(*keys[e.keysym])
            self.redraw()
        if e.keysym in ('plus','equal','minus'):self.zoom(.7 if e.keysym=='minus' else 1.45)
    def updates(self):
        kind=messagebox.askyesnocancel('Check for updates','Installed version '+VERSION+'\n\nYes  —  Choose a local release JSON file.\nNo  —  Enter a publisher’s HTTPS release URL.\n\nNo update site is configured. This only checks the version.')
        if kind is None:return
        if kind:
            path=filedialog.askopenfilename(title='Choose release JSON',filetypes=[('Release file','*.json')])
            if not path:return
            try:
                with open(path,'rb') as f:result=check(f.read(65537))
            except Exception as ex:result='Cannot check this file. '+str(ex)
            messagebox.showinfo('Terra Atlas updates',result)
        else:
            url=simpledialog.askstring('Release address','HTTPS address of the Terra Atlas release JSON')
            if not url:return
            if not url.startswith('https://'):
                messagebox.showerror('Invalid address','Please enter an HTTPS address.')
                return
            def run():
                try:
                    with urllib.request.urlopen(url,timeout=8) as f:
                        if not f.url.startswith('https://'):raise ValueError('Insecure redirect.')
                        result=check(f.read(65537))
                except Exception as ex:result='Update check failed. '+str(ex)
                self.root.after(0,lambda:messagebox.showinfo('Terra Atlas updates',result))
            threading.Thread(target=run,daemon=True).start()
def check(data):
    if len(data)>65536:raise ValueError('Choose the small release file, not the game data.')
    obj=json.loads(data)
    value=obj['version']
    if obj.get('app')!='Terra Atlas' or not re.fullmatch(r'\d+\.\d+\.\d+',value):raise ValueError('Invalid release file.')
    newer=tuple(map(int,value.split('.')))>tuple(map(int,VERSION.split('.')))
    return ('Update available' if newer else 'No newer version in this release file')+'\n\nInstalled  '+VERSION+'\nRelease    '+value+'\n\n'+str(obj.get('notes',''))[:380]
if __name__=='__main__':
    root=tk.Tk()
    if '--self-test' in sys.argv:root.withdraw()
    game=Game(root)
    if '--self-test' in sys.argv:
        assert all(item['region'] in DB['regions'] for item in P.values())
        assert len(DB['landmarks'])==225 and len(DB['features'])==102
        assert set(P)=={item['place'] for item in DB['landmarks']}
        for mode in range(5):
            game.choose(mode)
            game.start()
            game.hint()
            game.answer_at(game.target)
            assert game.solved
        game.region='Globe'
        game.mode=1
        game.start(['AQ'])
        game.center()
        assert game.board.pick(MW/2,MH/2)=='AQ'
        root.destroy()
        print('Self-test passed')
    else:root.mainloop()
