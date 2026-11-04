"""Express Boot / former George Webb Factory — model v3 (Claude, 1 Nov 2026: Codex v2 with solid bell gables and the yard wall joined).

Run: blender -b -P build_express_v2.py.  Whole OSM relation 11611586, not a
facade-only model.  Supplied Street View/Earth images are visual reference only.
"""
import bpy, math, sys
from pathlib import Path
P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from lm_build import *

s = reset_scene(samples=24)
M = materials({
 'brick':('Express Boot red brick',(.48,.175,.105)), 'dark':('Express Boot blue-black plinth',(.10,.12,.14)),
 'mortar':('Express Boot mortar',(.25,.09,.06)), 'stone':('Express Boot limestone',(.70,.64,.53)),
 'frame':('Express Boot metal frames',(.30,.34,.35)), 'glass':('Express Boot matt glass',(.14,.19,.20),.55),
 'door':('Express Boot dark doors',(.075,.09,.095)), 'roof':('Express Boot Welsh slate',(.16,.18,.185)),
 'ridge':('Express Boot lead ridges',(.29,.30,.30),.65), 'iron':('Express Boot balcony iron',(.055,.065,.07),.55),
 'gutter':('Express Boot cast iron',(.045,.05,.05),.55), 'lead':('Express Boot flat lead',(.12,.13,.14)),
})
B=Builder(); World=Frame.along(B,(0,0),(1,0),inside='left'); root=bpy.data.objects.new('EXPRESS BOOT FACTORY - ARTISTS IMPRESSION V3',None); bpy.context.collection.objects.link(root)
root['label']="Artist's impression: supplied photos and OSM footprint"; root['source']='HER MNN136808; supplied private reference images; OSM relation 11611586'
root['coordinates']='+X south-east along Bunting Road; +Y into works; metres'
EAVE=10.15; BAS=(.28,1.20); GRD=(1.80,4.45); FST=(5.25,8.65)

def win(F,n,c,w,zz,cols=3,rows=4,head='seg',rise=.16,sill='stone',arch=True):
 o=Opening(c-w/2,c+w/2,zz[0],zz[1],head,rise if head!='flat' else 0)
 F.window(n+' window',o,R=.24,cols=cols,rows=rows,frame='frame',glass='glass',sill=sill)
 if arch:F.arch_ring(n+' brick arch','brick',o,depth=.18,proj=.025)
 return o
def acov(ops):return [(o.u0-.22,o.u1+.22,o.z1,o.top+.22) for o in ops if o.rise>0]
def balcony(F,n,a,b,z,p=.58):
 F.box(n+' deck','iron',a,b,-p,-p+.11,z,z+.09); F.box(n+' rail','iron',a,b,-p,-p+.06,z+.76,z+.82)   # v3: a top rail, not a solid plate
 for k in range(9):
  u=a+(b-a)*k/8; F.box(n+' balusters','iron',u-.025,u+.025,-p,-p+.06,z+.08,z+.82)
def bell(a,b):
 c=(a+b)/2; h=(b-a)/2; out=[(a,0),(b,0),(b,EAVE)]
 out += [(c+h*.82*(1-2*k/18),EAVE+2.20*max(0,1-(1-2*k/18)**2)**.62) for k in range(19)]
 return out+[(a,EAVE)]

# Bunting Road: nine individual, windowed Dutch-bell gables with real openings.
X0,X1,Y=-32.3,14.9,1.4; F=Frame.along(B,(X0,Y),(X1,Y),inside='left'); bay=(X1-X0)/9
for i in range(9):
 a,b=i*bay,(i+1)*bay; c=(a+b)/2; ops=[win(F,'Front basement %02d'%(i+1),c,1.48,BAS,cols=3,rows=2,rise=.12)]
 if i==4:
  d=Opening(c-.78,c+.78,1.35,3.55,'flat'); ops.append(d); F.door('Central glazed entrance',d,R=.24,m='door',panels=False)
  F.window('Central entrance glazing',Opening(c-.67,c+.67,1.55,3.42,'flat'),R=.23,cols=2,rows=3,sill=None)
  ops += [win(F,'Front ground centre',c+q,1.25,GRD) for q in (-1.60,1.60)]
 else:ops += [win(F,'Front ground %02d'%(i+1),c+q,1.58,GRD) for q in (-1.32,1.32)]
 if i!=4:ops.append(win(F,'Front upper %02d'%(i+1),c,3.52,FST,cols=5,rows=5,rise=.52))
 ops.append(win(F,'Front attic %02d'%(i+1),c,.78,(10.78,11.50),cols=2,rows=2,head='flat',sill=None,arch=False))
 cov=acov(ops)+[(a-.22,a+.22,1.35,8.35),(b-.22,b+.22,1.35,8.35)]
 if i==4:cov.append((c-1.35,c+1.35,7.72,9.75))
 # v3: the bell outline has flat shoulders, so it is not convex and F.wall dropped parts of the gable face (hollow
 # gables in v2). Build the bay as a rectangle to the eaves plus the bell as its own convex piece above.
 top=[o for o in ops if o.z0>=EAVE]; low=[o for o in ops if o.z0<EAVE]
 F.wall('Front bell-gable wall %02d'%(i+1),'brick',a,b,0,EAVE,low,covers=cov,step=.38)
 curve=bell(a,b)[3:-1]
 F.wall('Front bell-gable top %02d'%(i+1),'brick',curve[-1][0],curve[0][0],EAVE,12.4,top,outline=curve,covers=acov(top),step=.38)
 for z in (1.47,4.78):F.box('Front stone sill course','stone',a+.12,b-.12,-.10,.025,z-.12,z)
 profile=bell(a,b)[3:-1]
 for p,q in zip(profile,profile[1:]):F.bar('Front bell-gable stone coping','stone',p,q,.14,-.18,.04)
 Fr=Frame.along(B,(X0+a,Y),(X0+a,10.45),inside='right'); gable_roof(B,Fr,'Front range slate roof',.05,9.05,0,b-a,EAVE,2.15,over=.18,end_over=0)
# Rusticated pilasters and roses are separate stone objects, wholly between the glazing.
for k in range(10):
 u=k*bay; F.box('Front rusticated stone pilaster','stone',u-.21,u+.21,-.18,.03,1.35,8.20)
 for z in [1.8+.66*j for j in range(10)]:F.box('Front pilaster block joint','dark',u-.22,u+.22,-.19,-.17,z,z+.025)
 F.box('Front pilaster cap','stone',u-.30,u+.30,-.22,.03,8.10,8.35); F.ring('Front rose patera','stone',u,6.83,.13,.27,-.24,-.17,n=16)
 for a in range(5):F.ring('Front rose petals','stone',u+.17*math.cos(a*2*math.pi/5),6.83+.17*math.sin(a*2*math.pi/5),.018,.052,-.25,-.17,n=8)
cc=4.5*bay; F.box('Centre stone panel surround','stone',cc-1.35,cc+1.35,-.24,.02,8.25,9.75); F.ring('Centre carved oval panel','stone',cc,9.05,.48,.73,-.28,-.20,n=24)
F.box('Centre frieze','stone',cc-1.35,cc+1.35,-.24,.02,7.72,8.12)
for x in [cc-1.03+.41*j for j in range(6)]:F.box('Centre square patera','stone',x-.11,x+.11,-.28,-.19,7.82,8.05)
balcony(F,'Centre Juliet balcony',cc-.85,cc+.85,4.02,.20); F.box('Front blue brick plinth','dark',0,X1-X0,-.035,.025,0,.42)
for k in range(12):
 u=.85+k*((X1-X0)-1.7)/11; F.box('Front mansard dormer','roof',u-.42,u+.42,5.8,6.6,11.25,12.10); F.prism('Front mansard dormer face','brick',[(u-.42,11.25),(u+.42,11.25),(u+.30,12.25),(u-.30,12.25)],5.76,5.82); F.window('Front mansard dormer window',Opening(u-.22,u+.22,11.42,11.94,'flat'),R=.23,cols=2,rows=2,sill=None)

def simple_range(n,x0,x1,y0,y1,z=EAVE,axis='x',skip=()):
 """Closed 4-sided factory range; rear/courtyard joints are courses-only."""
 sides=[Frame.along(B,(x0,y0),(x1,y0),inside='left'),Frame.along(B,(x1,y0),(x1,y1),inside='left'),Frame.along(B,(x1,y1),(x0,y1),inside='left'),Frame.along(B,(x0,y1),(x0,y0),inside='left')]
 lens=[x1-x0,y1-y0,x1-x0,y1-y0]
 for f,L,face in zip(sides,lens,('south','east','north','west')):
  if face in skip:continue   # v3: a face that another wall already gives (no coincident walls)
  ops=[]; cnt=max(1,int(L/3.9))
  for j in range(cnt):
   c=(j+.5)*L/cnt; w=min(1.25,L/cnt-.35); ops += [win(f,n+' '+face,c,w,(2.1,4.35)),win(f,n+' '+face,c,max(.9,w-.1),(5.25,7.85))]
  f.wall(n+' '+face+' wall','brick',0,L,0,z,ops,covers=acov(ops),step=0)
 if axis=='x':
  R=Frame.along(B,(x0,y0),(x1,y0),inside='left'); gable_roof(B,R,n+' roof',0,x1-x0,0,y1-y0,z,min(2.2,(y1-y0)*.24),over=.22,hip=(True,True))
 else:
  R=Frame.along(B,(x0,y0),(x0,y1),inside='right'); gable_roof(B,R,n+' roof',0,y1-y0,0,x1-x0,z,min(2.2,(x1-x0)*.24),over=.22,hip=(True,True))
 for j in range(max(1,int((x1-x0)/5))):
  x=x0+(j+.5)*(x1-x0)/max(1,int((x1-x0)/5)); World.box(n+' roof dormer','roof',x-.42,x+.42,(y0+y1)/2-.24,(y0+y1)/2+.24,z+1.1,z+1.85)

# Closed perimeter ranges follow the relation's outer outline and leave the two courts unroofed.
# The detailed front already supplies this range's south wall and roof; add only
# its exposed north-west return walls so there is no coincident second facade.
NW=Frame.along(B,(-15.3,10.5),(-32.3,10.5),inside='left'); NW.wall('Northwest front range back wall','brick',0,17.0,0,EAVE,step=0)
NW=Frame.along(B,(-32.3,10.5),(-32.3,1.4),inside='left'); ops=[]
for c in (2.6,6.4):ops += [win(NW,'Front range north-west end',c,1.25,GRD),win(NW,'Front range north-west end',c,1.25,FST)]
NW.wall('Northwest front range end wall','brick',0,9.1,0,EAVE,ops,covers=acov(ops),step=0)
# v3: the front range's south-east end was open (you saw the backs of the front windows), and each bay's roof was
# open at its back end above the eaves.
SE=Frame.along(B,(14.9,1.4),(14.9,10.45),inside='left'); ops=[]
for c in (2.6,6.4):ops += [win(SE,'Front range south-east end',c,1.25,GRD),win(SE,'Front range south-east end',c,1.25,FST)]
SE.wall('Front range south-east end wall','brick',0,9.05,0,EAVE,ops,covers=acov(ops),step=0)
for i in range(9):
 a,b=i*bay,(i+1)*bay; F.prism('Front range roof back gables','brick',[(a,EAVE),(b,EAVE),((a+b)/2,EAVE+2.15)],8.96,9.06)
simple_range('West connecting range',-15.3,-4.2,10.5,29.9,axis='y')   # v3: to 29.9, closing a hole behind the Webbs wing
simple_range('First court east range',7.4,14.9,10.4,25.0,axis='y')
simple_range('Court divider range',-4.2,8.6,20.1,29.9)
simple_range('Second court east range',8.6,18.0,25.0,57.6,axis='y')
simple_range('Second court west range',-15.5,-2.0,29.9,57.5,axis='y')
simple_range('Rear cross range',-2.0,8.6,48.8,57.6)   # v3: stops at the east range (v2 overlapped it: doubled walls)
simple_range('Webbs northwest wing',-32.5,-15.5,25.8,38.7,skip=('west',))   # v3: the gate end is its west wall

def courtwall(n,a,b,inside):
 C=Frame.along(B,a,b,inside=inside); L=math.hypot(b[0]-a[0],b[1]-a[1]); cnt=max(2,int(L/3.4)); ops=[]
 for j in range(cnt):
  c=(j+.5)*L/cnt; ops += [win(C,n,c,1.05,(2.1,4.20)),win(C,n,c,1.0,(5.2,7.72))]
 C.wall(n+' wall','brick',0,L,0,EAVE,ops,covers=acov(ops),step=0)
 for j in range(max(1,int(L/5))):
  u=(j+.5)*L/max(1,int(L/5)); C.box(n+' dormer','roof',u-.36,u+.36,-.14,.5,10.7,11.55)
# v3: the ranges already give the courts their walls; v2 built a second wall on each (doubled, overlapping windows).
# Only court 1's south side (the back of the front range) needs its own wall.
courtwall('Court 1 south',(-4.2,10.4),(7.4,10.4),'right')

# Webb's gate end: arched gate at ground level, three arched tower lights and balconies, plain blank plaque.
G=Frame.along(B,(-32.5,25.8),(-32.5,38.7),inside='right'); gate=Opening(4.20,8.70,.20,3.20,'seg',.80); ops=[gate]   # v3: segmental, so the arch stays below the tower windows
for c in (1.6,11.25):ops += [win(G,'Webbs flank',c,1.45,(1.7,4.20)),win(G,'Webbs flank',c,1.25,(5.15,7.75))]
for c in (5.05,6.45,7.85):ops.append(win(G,'Webbs tower',c,.92,(4.90,8.55),cols=2,rows=4,head='round',rise=.46))
G.wall('Webbs gate end wall','brick',0,12.9,0,11.25,ops,covers=acov(ops),step=.38); G.arch_ring('Webbs gate brick arch','brick',gate,depth=.34,proj=.03); G.door('Webbs wrought iron gate',gate,R=.25,m='iron',panels=False)
for c in (5.05,6.45,7.85):balcony(G,'Webbs tower balcony',c-.52,c+.52,4.90,.34)   # v3: at the sills, not across the glass
for u in (3.85,8.95):G.pier('Webbs tower stone pier','stone',u-.18,u+.18,0,11.45,proj=.22,joints=False)
G.box('Webbs plaque surround','stone',.42,3.05,-.18,.02,.22,1.42); G.box('Webbs blank plaque','stone',.68,2.79,-.23,-.17,.38,1.26)   # v3: lowered clear of the window sill
gp=[(3.85,11.15),(8.95,11.15),(8.58,12.25),(7.95,13.10),(6.45,13.72),(4.95,13.10),(4.22,12.25)]; G.prism('Webbs shaped tower gable','brick',gp,-.03,.25)
for a,b in zip(gp,gp[1:]):G.bar('Webbs tower stone coping','stone',a,b,.17,-.24,.03)
# v3: the yard wall closes the car park between the front range's back corner and the Webbs wing (SV 08); in v2 it
# stood free in the car park and ran into the gate end.
Yard=Frame.along(B,(-32.3,10.5),(-32.3,25.8),inside='right'); Yard.wall('High north-west yard wall','brick',0,15.3,0,3.1,step=0); Yard.box('Yard wall coping','stone',0,15.3,-.14,.03,3.08,3.22)
for x,y in ((-32.0,1.5),(14.7,1.7),(-15.5,38.5),(17.7,57.1)):World.box('Rainwater downpipe','gutter',x-.045,x+.045,y-.05,y+.05,.2,EAVE)

objects=B.finish(root,bevel={'stone','iron'}); W=P/'work-v3'; W.mkdir(exist_ok=True); tris=export_glb(objects,root,P/'express-boot-model-v3.glb'); print('EXPRESS_BOOT_V3_POLYGONS',tris)
cam=studio((-7,27,6),floor_size=1000,key=(-70,-60,75),fill=(75,-40,55),rim=(40,100,80))
shots=(
 ('steve-google-earth-31oct-01-top',(-8,-22,105),(-8,28,0),44,(414,285)),('steve-google-earth-31oct-02-front-bunting-road',(-8,-70,38),(-8,5,6),42,(842,547)),('steve-google-earth-31oct-03-north-end',(-65,20,48),(-8,28,6),42,(939,466)),('steve-google-earth-31oct-04-back-courtyards',(45,88,55),(-4,31,6),45,(896,593)),('steve-google-earth-31oct-05-south-end',(56,66,42),(-1,33,6),42,(984,590)),('steve-google-earth-31oct-06-back',(35,98,54),(-2,35,6),46,(1151,762)),('steve-street-view-31oct-07-crest-and-centre',(-8,-14,5.0),(-8,1.4,6.4),31,(1280,896)),('steve-street-view-31oct-08-end-and-back',(-39,8,7.5),(-23,12,6.2),33,(1237,1086)),('steve-street-view-31oct-09-webb-gate-end',(-54,32,6.8),(-32.5,32,6.1),30,(1280,796)),('render-three-quarter',(-62,-54,38),(-7,25,6),42,(1600,900)),
 ('side-nw',(-95,10,40),(-7,28,5),35,(1000,700)),('side-ne',(-60,110,45),(-7,28,5),35,(1000,700)),('side-se',(70,75,45),(-7,28,5),35,(1000,700)),('side-sw',(40,-60,40),(-7,28,5),35,(1000,700)),('side-n',(-7,130,40),(-7,28,5),35,(1000,700)),('side-top',(-7,28,140),(-7,28.01,0),35,(1000,700)),
 ('close-front-west',(-23,-15,5.8),(-23,1.4,6.0),38,(1200,900)),('close-front-centre',(-8,-15,5.8),(-8,1.4,6.0),38,(1200,900)),('close-front-east',(8,-15,5.8),(8,1.4,6.0),38,(1200,900)),('close-webbs-gate',(-53,32,5.8),(-32.5,32,5.8),34,(1200,900)),('close-north-end',(-46,7,6),(-27,7,6),34,(1200,900)),('close-south-end',(39,33,6),(17,33,6),34,(1200,900)),('close-back',(4,91,6),(4,57.5,6),38,(1200,900)),('close-court-one',(-12,15,5.5),(1,15,5.5),34,(1200,900)),('close-court-two',(-12,39,5.5),(3,39,5.5),34,(1200,900)),
)
for n,loc,tgt,lens,res in shots:shot(cam,loc,tgt,lens,W/(n+'.png'),res)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'express-boot-model-v3.blend')); print('EXPRESS_BOOT_V3_READY',len(objects),tris)
