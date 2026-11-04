import bpy, math, sys
from pathlib import Path
from mathutils import Vector
P=Path(__file__).resolve().parent
W,D=29.0,19.0  # photographed corner range only; dimensions estimated
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for m in list(bpy.data.materials):bpy.data.materials.remove(m)
s=bpy.context.scene;s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=32
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.fps=24;s.frame_start=1;s.frame_end=192;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
(P/'v5-work'/'frames').mkdir(parents=True,exist_ok=True);s.render.filepath=str(P/'v5-work'/'frames'/'frame_')
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Studio ambient');s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.72,.70,.65,1);s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.34

def mat(n,c,rough=.75,metal=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
M={'brick':mat('Brick - warm red',(.39,.145,.105)),
 'mortar':mat('Brick joints - muted warm clay',(.245,.093,.067)),
 'stone':mat('Pale limestone bands',(.73,.66,.55)),
 'light':mat('Painted pale stone and window trim',(.84,.80,.71)),
 'towerstone':mat('Office tower - warm sandstone',(.57,.49,.38)),
 'shadow':mat('Moulding shadow',(.38,.32,.25)),
 'frame':mat('Painted white window frames',(.83,.82,.76)),
 'metalframe':mat('Dark iron oriel frames',(.38,.36,.31),.6,.1),
 'glass':mat('Period neutral glass',(.22,.26,.25),.34,.08),
 'clerestory':mat('Top light glazing',(.29,.34,.32),.36,.08),
 'roof':mat('Dark slate roof',(.115,.135,.13)),
 'returnroof':mat('Return roof - light grey slate',(.38,.39,.37)),
 'door':mat('Dark timber door',(.17,.105,.065)),
 'sheet':mat('Roof sheets - pale grey',(.55,.56,.55)),'capping':mat('Gable capping - pale metal',(.70,.71,.70),.5),
 'tank':mat('Tank - green',(.20,.32,.27)),'letters':mat('Lettering - white',(.92,.92,.88)),'slatehang':mat('Slate hanging',(.24,.25,.25)),
 'white':mat('Painted brick - white',(.86,.86,.83),.85),'gutter':mat('Cast iron gutters',(.08,.08,.08),.5),'blind':mat('Blind panels - pale render',(.72,.69,.62)),'ridge':mat('Lead ridges',(.29,.30,.30),.6)}

class Builder:
 def __init__(self):self.parts={}
 def add(self,sec,m,verts,faces):
  v,f=self.parts.setdefault((sec,m),([],[]));n=len(v);v.extend(verts);f.extend(tuple(n+i for i in face) for face in faces)
 def box(self,sec,m,x0,x1,y0,y1,z0,z1):
  if min(x1-x0,y1-y0,z1-z0)<=0:return
  self.add(sec,m,[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
 def prism(self,sec,m,poly,d0,d1,axis='front'):
  def pos(u,d,z):return (u,d,z) if axis=='front' else (d,u,z)
  n=len(poly);v=[pos(u,d,z) for d in (d0,d1) for u,z in poly]
  self.add(sec,m,v,[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
 def fb(self,sec,m,u0,u1,d0,d1,z0,z1,axis='front'):
  if axis=='front':self.box(sec,m,u0,u1,d0,d1,z0,z1)
  else:self.box(sec,m,d0,d1,u0,u1,z0,z1)
 def bar(self,sec,m,a,b,w,d0,d1,axis='front'):
  dx=b[0]-a[0];dz=b[1]-a[1];l=math.hypot(dx,dz)
  if not l:return
  nx=-dz*w/(2*l);nz=dx*w/(2*l)
  self.prism(sec,m,[(a[0]+nx,a[1]+nz),(a[0]-nx,a[1]-nz),(b[0]-nx,b[1]-nz),(b[0]+nx,b[1]+nz)],d0,d1,axis)
 def ring(self,sec,m,c,z,ri,ro,d0,d1,start=0,end=2*math.pi,n=24,axis='front'):
  for j in range(n):
   a=start+(end-start)*j/n;b=start+(end-start)*(j+1)/n
   self.prism(sec,m,[(c+ri*math.cos(a),z+ri*math.sin(a)),(c+ro*math.cos(a),z+ro*math.sin(a)),(c+ro*math.cos(b),z+ro*math.sin(b)),(c+ri*math.cos(b),z+ri*math.sin(b))],d0,d1,axis)
 def finish(self,parent):
  objects=[]
  for (sec,m),(v,f) in self.parts.items():
   me=bpy.data.meshes.new(sec+' mesh');me.from_pydata(v,[],f);me.materials.append(M[m]);me.update()
   ob=bpy.data.objects.new(sec,me);bpy.context.collection.objects.link(ob);ob.parent=parent
   if m in {'brick','stone','light','door','towerstone'} and 'core' not in sec.lower():
    mod=ob.modifiers.new('Crisp eased edges','BEVEL');mod.width=.018;mod.segments=1;mod.limit_method='ANGLE'
   objects.append(ob)
  return objects
B=Builder();root=bpy.data.objects.new('CHURCHS WORKS - ARTISTS IMPRESSION V5',None);bpy.context.collection.objects.link(root)
root['label']="Artist's impression: modelled from a 2014 photo"
root['photo_credit']="Cj1340, 2014, CC BY-SA 3.0; https://commons.wikimedia.org/wiki/File:Church%27s_Works_in_St_James_Northampton.jpg"
root['licence_url']='https://creativecommons.org/licenses/by-sa/3.0/'
root['scope']='Corner frontage, tower and short Sharman Road return; dimensions and unseen elevations are inferred'
root['map_corner']='-0.9130455, 52.2377020; approximate OSM corner, see NOTES-v3.md'

def window(sec,c,width,z0,z1,plane,axis='front',face='negative',cols=2,rows=3):
 sign=-1 if face=='negative' else 1;a,b=c-width/2,c+width/2
 d0,d1=sorted((plane+sign*.035,plane+sign*.095));B.fb(sec+' - glass','glass',a,b,d0,d1,z0,z1,axis)
 d0,d1=sorted((plane+sign*.09,plane+sign*.17))
 for i in range(cols+1):
  u=a+width*i/cols;B.fb(sec+' - vertical window frame','frame',u-.037,u+.037,d0,d1,z0,z1,axis)
 for z in (z0,z0+(z1-z0)*.19,z0+(z1-z0)*.60,z1):
  B.fb(sec+' - horizontal window transom','frame',a,b,d0,d1,z-.036,z+.036,axis)
 q0,q1=sorted((plane+sign*.06,plane+sign*.23))
 for u in (a-.085,b+.085):B.fb(sec+' - square stone jamb','light',u-.07,u+.07,q0,q1,z0-.06,z1+.07,axis)
 B.fb(sec+' - stone sill','light',a-.17,b+.17,q0,q1,z0-.14,z0+.02,axis)
 B.fb(sec+' - square stone lintel','light',a-.17,b+.17,q0,q1,z1,z1+.14,axis)

def segmental_window(sec,c,width,z0,z1,plane):
 # True circular segment, shallow rise, with curved glass, frame and surround.
 half=width/2;rise=.16;radius=(half*half+rise*rise)/(2*rise);centre=z1-radius
 def head(u):return centre+math.sqrt(max(0,radius*radius-(u-c)*(u-c)))
 a,b=c-half,c+half;steps=24
 curve=[(a+width*i/steps,head(a+width*i/steps)) for i in range(steps+1)]
 B.prism(sec+' - segmental glass','glass',[(a,z0),(b,z0)]+list(reversed(curve)),plane+.035,plane+.095,'side')
 for i in range(4):
  u=a+width*i/3
  B.fb(sec+' - vertical window frame','frame',u-.037,u+.037,plane+.09,plane+.17,z0,head(u),'side')
 for z in (z0,z0+(z1-z0)*.19,z0+(z1-z0)*.60):
  B.fb(sec+' - horizontal window transom','frame',a,b,plane+.09,plane+.17,z-.036,z+.036,'side')
 for x,y in zip(curve,curve[1:]):
  B.bar(sec+' - curved upper frame','frame',x,y,.074,plane+.09,plane+.17,'side')
  B.bar(sec+' - curved white surround','light',x,y,.17,plane+.06,plane+.23,'side')
 for u in (a-.085,b+.085):
  B.fb(sec+' - stone jamb','light',u-.07,u+.07,plane+.06,plane+.23,z0-.06,head(a)+.04,'side')
 B.fb(sec+' - stone sill','light',a-.17,b+.17,plane+.06,plane+.23,z0-.14,z0+.02,'side')

def quad(sec,m,verts):B.add(sec,m,verts,[(0,1,2,3)])
def brick_lines_front(sec,x0,x1,y,z0,z1):
 # Fine, real geometry for horizontal and staggered vertical brick joints.
 pitch=.088;w=.022;rows=int((z1-z0)/pitch)
 for r in range(rows+1):
  z=z0+r*pitch;quad(sec,'mortar',[(x0,y,z),(x1,y,z),(x1,y,z+w),(x0,y,z+w)])
  if r==rows:continue
  x=x0+(.19 if r%2 else .01)
  while x<x1:
   quad(sec,'mortar',[(x,y,z),(min(x+w,x1),y,z),(min(x+w,x1),y,z+pitch),(x,y,z+pitch)]);x+=.38

def brick_lines_end(sec,x,u0,u1,z0,z1,upper_profile=False):
 pitch=.088;w=.022;rows=int((z1-z0)/pitch)
 for r in range(rows+1):
  z=z0+r*pitch;a,b=u0,u1
  if upper_profile and z>11.68:
   k=min(1,max(0,(z-11.68)/(13.7-11.68)));a=1.0+(5.0-1.0)*k;b=9.0-(9.0-5.0)*k
  if b<=a:continue
  quad(sec,'mortar',[(x,a,z),(x,b,z),(x,b,z+w),(x,a,z+w)])
  if r==rows:continue
  u=a+(.19 if r%2 else .01)
  while u<b:
   quad(sec,'mortar',[(x,u,z),(x,min(u+w,b),z),(x,min(u+w,b),z+pitch),(x,u,z+pitch)]);u+=.38

def planbar(sec,m,a,b,width,z0,z1):
 dx=b[0]-a[0];dy=b[1]-a[1];ll=math.hypot(dx,dy)
 if ll==0:return
 nx=-dy*width/(2*ll);ny=dx*width/(2*ll)
 poly=[(a[0]+nx,a[1]+ny),(a[0]-nx,a[1]-ny),(b[0]-nx,b[1]-ny),(b[0]+nx,b[1]+ny)]
 vs=[(x,y,z) for z in (z0,z1) for x,y in poly]
 B.add(sec,m,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])

# The corner is at x=0: St James Road extends to the LEFT (-X), with the
# Sharman Road gable end on the RIGHT (+X), as in Cj1340's photograph.
B.box('St James frontage - main brick core','brick',-22.5,0,0,10,0,8.52)
B.box('St James frontage - brick base course','stone',-22.5,0,-.14,.02,0,.42)
for z0,z1,depth in ((3.80,4.16,.22),(4.16,4.28,.30),(7.90,8.18,.22),(8.18,8.36,.30),(8.36,8.54,.23)):
 B.box('St James frontage - stone bands and cornice','light',-22.6,.08,-depth,.03,z0,z1)
brick_lines_front('St James frontage - physical brick joints',-22.5,0,-.014,.43,7.91)
# Five upper windows; below them four pairs of slender windows and an arch
# left of centre, matching the photographed rhythm more closely than v1.
for i,x in enumerate((-20.6,-16.5,-12.3,-8.05,-3.35)):
 window('St James upper window %d'%(i+1),x,1.75,4.56,7.66,0,cols=2)
for i,x in enumerate((-21.2,-19.55,-14.6,-12.95,-10.05,-8.40,-4.8,-3.15)):
 window('St James ground window %d'%(i+1),x,1.12,.68,3.57,0,cols=2)
# Projecting pilasters on the facade, including their small square stone bases.
for x in (-22.45,-18.5,-14.0,-9.5,-5.0,-.08):
 B.box('St James - narrow brick pilaster','brick',x-.08,x+.08,-.11,.02,4.28,7.87)
 B.box('St James - small stone pilaster foot','light',x-.16,x+.16,-.20,.03,4.28,4.58)
# Arched opening, carved from separate fanlight, frames and masonry.
door=-17.15;r=.88;spring=2.45
B.box('St James - timber entrance door','door',door-.71,door+.71,-.095,-.03,.43,spring)
for x in (door-.51,door,door+.51):B.box('St James entrance - vertical glazing','frame',x-.035,x+.035,-.18,-.095,.90,2.36)
for z in (1.0,1.62,2.28):B.box('St James entrance - glazing rail','frame',door-.55,door+.55,-.18,-.095,z-.035,z+.035)
B.prism('St James entrance - glazed arched fanlight','glass',[(door-r,spring),(door+r,spring)]+[(door+r*math.cos(math.pi*i/24),spring+r*math.sin(math.pi*i/24)) for i in range(1,25)],-.115,-.04)
for ri,ro in ((.90,1.03),(1.06,1.16),(1.19,1.29)):
 B.ring('St James entrance - concentric stone arch','light',door,spring,ri,ro,-.26,-.12,0,math.pi,28)
for sign in (-1,1):B.box('St James entrance - pale jamb','light',door+sign*.98-.08,door+sign*.98+.08,-.24,-.08,.42,spring)
B.box('St James entrance - threshold','stone',door-1.04,door+1.04,-.32,.04,.35,.47)
B.bar('St James entrance - fanlight centre','frame',(door,spring),(door,spring+r*.96),.055,-.23,-.14)
for a in (.32*math.pi,.68*math.pi):B.bar('St James entrance - radial fanlight bar','frame',(door,spring),(door+r*.95*math.cos(a),spring+r*.95*math.sin(a)),.045,-.23,-.14)

# Broad, clearly visible slate slope up to the roof-level top light.
B.add('St James - front slate roof slope','roof',[(-22.5,0,8.48),(0,0,8.48),(0,3.0,10.35),(-22.5,3.0,10.35)],[(0,1,2,3)])
B.add('St James - inferred rear slate slope','roof',[(-22.5,6.7,10.30),(0,6.7,10.30),(0,10,8.48),(-22.5,10,8.48)],[(0,1,2,3)])
B.box('Top light - glass wall','clerestory',-22.45,-.04,2.94,3.03,10.30,11.72)
for i in range(17):
 x=-22.45+i*(22.41/16);B.box('Top light - vertical mullions','frame',x-.04,x+.04,2.85,3.04,10.27,11.76)
for z in (10.30,11.03,11.72):B.box('Top light - horizontal rails','frame',-22.5,0,2.83,3.04,z-.04,z+.04)
B.box('Top light - flat roof cap','roof',-22.55,.05,2.85,6.8,11.70,11.86)
B.box('Top light - pale front cornice','light',-22.55,.05,2.78,3.07,11.69,11.83)

# Full-width two-window gable end, with shallow segmental heads.
# The 2014 photograph corrects the earlier square-head review.
for z0,z1,depth in ((0,.42,.14),(3.8,4.16,.22),(4.16,4.28,.30),(7.9,8.18,.22),(8.18,8.36,.30)):
 B.fb('Sharman end - stone horizontal bands','light',0,10,0,depth,z0,z1,'side')
brick_lines_end('Sharman end - physical brick joints',.014,0,10,.42,7.90)
for i,y in enumerate((2.65,7.10)):
 segmental_window('Sharman end ground window %d'%(i+1),y,2.05,.66,3.53,0)
 segmental_window('Sharman end upper window %d'%(i+1),y,2.05,4.56,7.66,0)
profile=[(0,8.36),(10,8.36),(10,11.66),(9.0,11.66),(5.0,13.70),(1.0,11.66),(0,11.66)]
B.prism('Sharman end - full width brick gable','brick',profile,0,.19,'side')
brick_lines_end('Gable - physical brick joints',.205,0,10,8.40,13.68,True)
B.fb('Gable - base stone cornice','light',-.16,10.16,.16,.35,8.26,8.48,'side')
for a,b in [((0,11.66),(1,11.66)),((1,11.66),(5,13.70)),((5,13.70),(9,11.66)),((9,11.66),(10,11.66))]:
 B.bar('Gable - wide stone coping','light',a,b,.20,.18,.40,'side')
 B.bar('Gable - fine coping shadow','stone',(a[0],a[1]-.11),(b[0],b[1]-.11),.07,.19,.35,'side')
for y,hand in ((.48,-1),(9.52,1)):
 # Slim gable border and a stepped cap over an open carved spiral.
 B.fb('Gable - narrow shoulder border','light',y-.14,y+.14,.18,.39,9.57,11.72,'side')
 B.fb('Gable - upper shoulder cap','stone',y-.35,y+.35,.16,.42,11.66,11.85,'side')
 B.fb('Gable - scroll stepped cap lower','light',y-.36,y+.36,.19,.40,9.42,9.54,'side')
 B.fb('Gable - scroll stepped cap upper','stone',y-.27,y+.27,.19,.40,9.54,9.64,'side')
 B.fb('Gable - scroll low plinth','light',y-.37,y+.37,.19,.40,8.48,8.62,'side')
 pts=[]
 for i in range(44):
  t=i/43;angle=hand*(math.pi*.55+math.pi*3.15*t);rad=.42*(1-t)+.055*t
  pts.append((y+rad*math.cos(angle),9.03+rad*math.sin(angle)))
 for a,b in zip(pts,pts[1:]):B.bar('Gable - carved spiral volute','light',a,b,.105,.20,.41,'side')
# Raised, deliberately blank circular cartouche with four short spokes.
yc=5.0;zc=10.23;radius=1.02
poly=[(yc+radius*math.cos(2*math.pi*i/64),zc+radius*math.sin(2*math.pi*i/64)) for i in range(64)]
B.prism('Gable - blank circular roundel','light',poly,.21,.38,'side')
for a,b in [((yc-1.30,zc),(yc-1.0,zc)),((yc+1.0,zc),(yc+1.30,zc)),((yc,zc-1.30),(yc,zc-1.0)),((yc,zc+1.0),(yc,zc+1.30))]:
 B.bar('Gable - roundel stone tabs','light',a,b,.17,.21,.40,'side')

# Office tower, on the far LEFT of the long frontage: brick flanking piers,
# warm sandstone, a curved two-storey oriel and a stepped arched crown.
tx=-24.48
B.box('Office tower - brick structural mass','brick',-26.5,-22.5,0,6.2,0,11.42)
brick_lines_front('Office tower - physical brick joints',-26.5,-22.5,-.014,.35,11.42)
B.box('Office tower - raised sandstone central face','towerstone',tx-1.18,tx+1.18,-.18,.02,3.35,12.27)
B.box('Office tower - dark entry door','door',tx-.70,tx+.70,-.20,-.04,.38,3.07)
for x in (tx-.82,tx+.82):B.box('Office tower - stone entry jamb','towerstone',x-.12,x+.12,-.27,-.08,.38,3.20)
B.box('Office tower - blank entrance frieze','towerstone',tx-1.36,tx+1.36,-.29,-.09,3.07,3.48)
B.box('Office tower - frieze cornice','stone',tx-1.47,tx+1.47,-.33,-.08,3.45,3.62)
for i in range(9):
 x=tx-1.30+i*2.60/8;B.box('Office tower - small frieze brackets','towerstone',x-.08,x+.08,-.37,-.15,3.46,3.64)
# Curved faceted glazing projects ahead of the stone central face.
n=6;radius=1.05;bow=.52
points=[]
for i in range(n+1):
 t=-1+2*i/n;points.append((tx+radius*t,-.22-bow*math.sqrt(max(0,1-t*t))))
for floor,(lo,hi) in enumerate(((3.75,6.27),(6.93,9.45))):
 for i in range(n):
  a,b=points[i],points[i+1];quad('Office oriel - curved glass','glass',[(a[0],a[1],lo),(b[0],b[1],lo),(b[0],b[1],hi),(a[0],a[1],hi)])
  planbar('Office oriel - vertical metal glazing','metalframe',a,b,.036,lo,lo+.03)
 for x,y in points:
  B.box('Office oriel - upright mullion','metalframe',x-.045,x+.045,y-.07,y+.02,lo,hi)
 for z in (lo,lo+.58,lo+1.20,lo+1.80,hi):
  for a,b in zip(points,points[1:]):planbar('Office oriel - horizontal rails','metalframe',a,b,.075,z-.038,z+.038)
for z0,z1 in ((3.63,3.78),(6.27,6.92),(9.45,10.05)):
 B.box('Office oriel - sandstone horizontal spandrel','towerstone',tx-1.19,tx+1.19,-.58,-.12,z0,z1)
for x in (-26.22,-22.78):
 B.box('Office tower - brick side pier','brick',x-.24,x+.24,-.15,.04,3.45,11.47)
 B.box('Office tower - stone pier cap','towerstone',x-.39,x+.39,-.27,.10,11.35,11.72)
 B.box('Office tower - upper stone post','towerstone',x-.34,x+.34,-.20,.08,11.68,12.65)
 B.box('Office tower - stepped crown cap','stone',x-.42,x+.42,-.27,.10,12.59,12.78)
brick_lines_front('Office tower - pier brick joints',-26.46,-25.98,-.164,3.46,11.34)
brick_lines_front('Office tower - pier brick joints',-23.02,-22.54,-.164,3.46,11.34)
# Broad stone crown and actual raised arch, not a flat white panel.
B.box('Office tower - crown central stone','towerstone',tx-1.13,tx+1.13,-.20,.02,10.05,12.43)
B.prism('Office tower - arched crown infill','towerstone',[(tx-1.13,12.38),(tx+1.13,12.38)]+[(tx+1.13*math.cos(math.pi*i/28),12.38+1.13*math.sin(math.pi*i/28)) for i in range(1,29)],-.22,-.05)
B.ring('Office tower - arched crown moulding','stone',tx,12.38,1.13,1.34,-.32,-.18,0,math.pi,28)
B.box('Office tower - recessed parapet course','stone',tx-1.20,tx+1.20,-.28,-.12,10.0,10.17)
for z in (10.75,11.45,12.13):B.box('Office tower - stone block joint','shadow',tx-1.12,tx+1.12,-.225,-.205,z,z+.012)

# Broaden the complete office tower away from the fixed corner/frontage joint;
# lift the crown above the top light while keeping doorway and glazing heights.
for (section,material),(verts,faces) in B.parts.items():
 if section.startswith(('Office tower','Office oriel')):
  B.parts[(section,material)]=([( -22.5+1.25*(x+22.5), y, z if z<=9.45 else 9.45+(z-9.45)*1.12) for x,y,z in verts],faces)


# ======================================================================================================================
# v5 (Claude, 31 Oct 2026, late evening): the rest of the works, from Steve's photos of 31 Oct (011-021, 038-064) and his
# Google Earth views (photo-walk/google-earth-31-oct/churchs-01..05), placed on the OSM outline of the works (way
# 538091032: 107.5 m along Sharman Road, 41 m along St James Road). Built with the shared kit (../lm_build.py): real
# window openings, brick joints as geometry. The office corner above is v3 unchanged (it matches Steve's 051-054).
sys.path.insert(0, str(P.parent))
import lm_build as K
KB = K.Builder()
SH = lambda y: (0.0298 * y, y)            # the Sharman Road frontage line (OSM), x as a function of y
def F_(a, b, inside='left'): return K.Frame.along(KB, a, b, inside=inside)
def blind_head(F, o, cov):
    # the pale blind lunette over each upper window (Steve's 039, 044)
    a = K.Opening(o.u0, o.u1, o.z1, o.z1, 'seg', .55)
    F.prism('Sawtooth blind lunettes', 'blind', a.outline(12), -.02, .05)
    F.arch_ring('Sawtooth window arches', 'brick', a, depth=.2, proj=.03)
    cov.append((o.u0 - .25, o.u1 + .25, o.z1, o.z1 + .8))
# ---- 1. the two-storey range of nine gabled bays along Sharman Road (y 10 to 72.5), 15 m deep
Y0, Y1, NB, SD, EV2, AP = 10.0, 72.5, 9, 15.0, 7.6, 10.7
bw = (Y1 - Y0) / NB
Fs = F_(SH(Y0), SH(Y1), 'left')
ops = []; cov = [(0, Y1 - Y0, 4.05, 4.25)]
for i in range(NB):
    b0 = i * bw
    for k in range(4):
        c = b0 + .95 + k * (bw - 1.9) / 3
        if i == 4 and k == 3:
            o = K.Opening(c - .9, c + .9, .15, 3.1); ops.append(o); Fs.door('Sawtooth roller door', o, R=.2, m='sheet'); continue
        o = K.Opening(c - .6, c + .6, .75, 3.2, 'seg', .28); ops.append(o)
        Fs.window('Sawtooth ground windows', o, R=.22, cols=3, rows=5, sill='stone', arch_rows=1)
        Fs.arch_ring('Sawtooth window arches', 'brick', o, depth=.22, proj=.03); cov.append((o.u0 - .25, o.u1 + .25, o.z1, o.top + .25))
        o = K.Opening(c - .6, c + .6, 4.6, 6.15); ops.append(o)
        Fs.window('Sawtooth upper windows', o, R=.22, cols=3, rows=3, sill='stone')
        blind_head(Fs, o, cov)
    gc = b0 + bw / 2
    Fs.box('Sawtooth gable louvres', 'shadow', gc - .35, gc + .35, -.02, .03, AP - 1.4, AP - .95)
Fs.box('Sawtooth string course', 'shadow', 0, Y1 - Y0, -.06, .02, 4.05, 4.25)
Fs.box('Sawtooth plinth', 'stone', 0, Y1 - Y0, -.08, .02, 0, .3)
outline = [(0, .3), (Y1 - Y0, .3), (Y1 - Y0, EV2)]
for i in range(NB, 0, -1):
    outline += [(i * bw - .02, EV2), ((i - .5) * bw, AP), ((i - 1) * bw + .02, EV2)]
# the gabled front is not convex: build it as a wall to the eaves plus one gable per bay
Fs.wall('Sawtooth Sharman wall', 'brick', 0, Y1 - Y0, .3, EV2, [o for o in ops if o.z1 <= EV2], covers=cov)
for i in range(NB):
    b0 = i * bw; tri = [(b0, EV2), (b0 + bw, EV2), (b0 + bw / 2, AP)]
    Fs.wall('Sawtooth gables', 'brick', b0, b0 + bw, EV2, AP, outline=tri, step=.38, covers=[(b0 + bw / 2 - .4, b0 + bw / 2 + .4, AP - 1.45, AP - .9)])
    for a, b in ((tri[0], tri[2]), (tri[2], tri[1])):
        Fs.bar('Sawtooth gable capping', 'capping', (a[0], a[1] + .08), (b[0], b[1] + .08), .2, -.15, .35)
    # each bay's roof runs back from Sharman Road; a glazed strip down one slope (Google Earth 01)
    Fr = K.Frame(KB, Fs.P(b0 + bw / 2, 0, 0)[:2], (Fs.i[0], Fs.i[1]), (-Fs.t[0], -Fs.t[1]))
    K.gable_roof(KB, Fr, 'Sawtooth roofs', -.2, SD, -bw / 2, bw / 2, EV2, AP - EV2, over=.0, end_over=0, m='sheet', ridge_m='capping')
    sl = (AP - EV2) / (bw / 2)
    KB.slab('Sawtooth roof glazing', 'glass', [Fr.P(1.2, .6, AP - .6 * sl + .05), Fr.P(SD - 1.2, .6, AP - .6 * sl + .05), Fr.P(SD - 1.2, 1.5, AP - 1.5 * sl + .05), Fr.P(1.2, 1.5, AP - 1.5 * sl + .05)], .03)
    if i: Fr.box('Sawtooth valley gutters', 'gutter', 0, SD, bw / 2 - .15, bw / 2 + .15, EV2 - .1, EV2 + .02)
    if i in (2, 6):
        for z in (.15,): Fs.box('Sawtooth rainwater pipes', 'gutter', b0 - .07, b0 + .07, -.2, -.08, z, EV2)
# back wall at x = -15 (behind it the lower rear ranges)
Fb = F_((-SD + .0298 * Y1, Y1), (-SD + .0298 * Y0, Y0), 'left')
Fb.wall('Sawtooth back wall', 'brick', 0, Y1 - Y0, 0, EV2, joints=False)   # hidden behind the rear ranges
for i in range(NB):
    b0 = i * bw; Fb.wall('Sawtooth back gables', 'brick', b0, b0 + bw, EV2, AP, outline=[(b0, EV2), (b0 + bw, EV2), (b0 + bw / 2, AP)], joints=False)

# ---- 2. the tall block at the far end, with the slate-hung lantern and the green tank lettered Church's (011-015, 038)
B0, B1, BD, BH = 72.5, 107.5, 15.5, 15.2
Fbl = F_(SH(B0), SH(B1), 'left'); L2 = B1 - B0
ops = []; cov = []
n = int(L2 / 1.55)
for k in range(n):
    c = (k + .5) * L2 / n
    for z0 in (.9, 4.6, 8.2, 11.7):
        o = K.Opening(c - .45, c + .45, z0, z0 + 2.1, 'seg', .12); ops.append(o)
        Fbl.window('Far block windows', o, R=.22, cols=2, rows=4, sill='stone')
        Fbl.arch_ring('Far block window arches', 'brick', o, depth=.2, proj=.02); cov.append((o.u0 - .25, o.u1 + .25, o.z1, o.top + .25))
Fbl.wall('Far block Sharman wall', 'brick', 0, L2, 0, BH, ops, covers=cov)
for a, b in (((SH(B1)[0], B1), (-BD, B1 + .5)), ((-BD, B1 + .5), (-BD, B0)), ((-BD, B0), (SH(B0)[0], B0))):
    Fw = F_(a, b, 'left'); L3 = Fw.length
    ops = []; cov = []
    nn = max(1, int(L3 / 2.6))
    for k in range(nn):
        c = (k + .5) * L3 / nn
        for z0 in (4.6, 8.2, 11.7):
            if Fw.length < 2: continue
            o = K.Opening(c - .5, c + .5, z0, z0 + 2.1); ops.append(o); Fw.window('Far block back windows', o, R=.22, cols=2, rows=4, sill='stone')
    Fw.wall('Far block walls', 'brick', 0, L3, 0, BH, ops, step=0)
Fbl.box('Far block white eaves', 'letters', -.6, L2 + .2, -.8, .1, BH, BH + .35)
KB.slab('Far block flat roof', 'roof', [(SH(B0)[0], B0, BH + .3), (SH(B1)[0], B1, BH + .3), (-BD, B1 + .5, BH + .3), (-BD, B0, BH + .3)], .2)
# lantern: slate-hung attic, then the green tank lettered Church's on its street faces
LX0, LX1, LY0, LY1 = -7.5, -.5, B0 + 1.0, B0 + 7.5
Fl = K.Frame(KB, (LX1, LY0), (0, 1), (-1, 0))
Fl.box('Lantern slate hanging', 'slatehang', 0, LY1 - LY0, 0, LX1 - LX0, BH + .3, BH + 3.6)
for u in (1.2, 3.25, 5.3): Fl.box('Lantern windows', 'glass', u - .45, u + .45, -.02, .02, BH + 1.0, BH + 3.0)
Fl.box('Lantern eaves', 'roof', -.4, LY1 - LY0 + .4, -.4, LX1 - LX0 + .4, BH + 3.6, BH + 3.85)
Fl.box('Lantern tank', 'tank', .3, LY1 - LY0 - .3, .3, LX1 - LX0 - .3, BH + 3.85, BH + 6.0)
Fl.box('Lantern tank cap', 'gutter', .2, LY1 - LY0 - .2, .2, LX1 - LX0 - .2, BH + 6.0, BH + 6.12)
# ---- 3. the square brick chimney between the range and the tall block (011, 012)
CX, CY, CW, CH = -9.5, 70.2, 2.3, 27.0
for a, b in (((CX, CY), (CX, CY + CW)), ((CX, CY + CW), (CX - CW, CY + CW)), ((CX - CW, CY + CW), (CX - CW, CY)), ((CX - CW, CY), (CX, CY))):
    Fc = F_(a, b, 'left'); Fc.box('Chimney stack', 'brick', 0, CW, 0, .3, 0, CH); Fc.joints('Chimney joints', 0, CW, AP - 1, CH - .6, covers=[(0, CW, CH - 1.2, CH - .9)])
    Fc.box('Chimney oversailing courses', 'brick', -.1, CW + .1, -.12, .3, CH - 1.2, CH - .9)
# ---- 4. behind: lower ranges with pitched roofs (Google Earth 01, 02), the factory shop, the wing behind the tall block
def range_block(name, x0, x1, y0, y1, eave, rise, ridge_along_x=True, windows=True, floors=1, roofm='roof', ridges=1, hidden=()):
    pts = [(x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    for k in range(4):
        a, b = pts[k], pts[(k + 1) % 4]; Fw = F_(a, b, 'left'); L = Fw.length
        ops = []
        if windows and L > 4:
            nn = int(L / 3.2)
            for j in range(nn):
                c = (j + .5) * L / nn
                for fl in range(floors):
                    z0 = .9 + fl * 3.2; o = K.Opening(c - .7, c + .7, z0, min(eave - .7, z0 + 2.4), 'seg', .15); ops.append(o)
                    Fw.window(name + ' windows', o, R=.22, cols=3, rows=3, sill='stone'); Fw.arch_ring(name + ' arches', 'brick', o, depth=.2)
        Fw.wall(name + ' walls', 'brick', 0, L, 0, eave, ops, covers=[(o.u0 - .25, o.u1 + .25, o.z1, o.top + .25) for o in ops], joints=k not in hidden, step=0)
    w = (y1 - y0) / ridges
    for r in range(ridges):   # one pitched roof per range, ridges along x, gables at both ends
        ya, yb = y0 + r * w, y0 + (r + 1) * w
        Fr = K.Frame(KB, (x1, (ya + yb) / 2), (-1, 0), (0, 1))
        K.gable_roof(KB, Fr, name + ' roof', 0, x1 - x0, -w / 2, w / 2, eave, rise, over=.3, end_over=.2, m=roofm)
        for xe in (x0, x1):
            Fg = F_((xe, ya), (xe, yb), 'right' if xe == x0 else 'left')
            Fg.wall(name + ' gables', 'brick', 0, w, eave, eave + rise, outline=[(0, eave), (w, eave), (w / 2, eave + rise)], joints=(xe == x0), step=0)
# the four three-storey ranges behind (Google Earth 02): one outer wall, four parallel roofs; the wall against the gabled
# range (east side, k = 0) is hidden, so it carries no joints
range_block('Rear ranges', -40.5, -15.2, 22.5, 50.9, 9.8, 2.6, floors=3, ridges=4, hidden=(0,))
range_block('Factory shop', -39.5, -28.8, 51.3, 72.7, 4.6, 2.2, roofm='sheet')
range_block('Rear wing behind the tall block', -35.0, -15.6, 72.8, 95.7, 8.0, 3.0)
range_block('Block behind the offices', -26.6, -15.2, 10.3, 22.4, 7.6, 2.4, hidden=(0, 3))
# ---- 5. the white-fronted corner building at the west end of the St James Road front (055-058)
WX0, WX1, WD, WE, WR = -42.0, -27.0, 14.5, 6.9, 10.6
Fwf = F_((WX0, 0), (WX1, 0), 'left'); L = WX1 - WX0
ops = []; cov = []
for k in range(5):
    c = (k + .5) * L / 5
    o = K.Opening(c - .75, c + .75, .9, 2.6); ops.append(o); Fwf.window('White building ground windows', o, R=.18, cols=3, rows=2, sill=None)
    o = K.Opening(c - .65, c + .65, 4.0, 5.9); ops.append(o); Fwf.window('White building first floor windows', o, R=.2, cols=2, rows=3, sill='stone')
    Fwf.arch_ring('White building window heads', 'brick', o, depth=.22); cov.append((o.u0 - .12, o.u1 + .12, o.z1, o.z1 + .22))
Fwf.wall('White building painted ground floor', 'white', 0, L, 0, 3.3, [o for o in ops if o.z1 < 3.3], joints=False)
Fwf.wall('White building brick upper floor', 'brick', 0, L, 3.3, WE, [o for o in ops if o.z0 > 3.3], covers=cov)
Fwf.box('White building band', 'letters', 0, L, -.1, .02, 3.2, 3.4)
K.gable_roof(KB, K.Frame(KB, (WX0, 0), (1, 0), (0, 1)), 'White building roof', 0, L, 0, WD, WE, WR - WE, over=.35, end_over=.25, m='roof')
for gx in (2.6, L - 4.2):   # gabled dormers with white bargeboards
    Fd = K.Frame(KB, (WX0 + gx, -.05), (1, 0), (0, 1))
    o = K.Opening(.45, 1.15, WE + .2, WE + 1.5); Fd.window('White building dormer windows', o, R=.15, cols=2, rows=2, sill=None)
    Fd.wall('White building dormers', 'brick', 0, 1.6, WE, WE + 2.4, [o], outline=[(0, WE), (1.6, WE), (1.6, WE + 1.6), (.8, WE + 2.4), (0, WE + 1.6)])
    for a, b in (((-.1, WE + 1.55), (.8, WE + 2.45)), ((.8, WE + 2.45), (1.7, WE + 1.55))): Fd.bar('White building bargeboards', 'letters', a, b, .15, -.1, .05)
    K.gable_roof(KB, K.Frame(KB, (WX0 + gx + .8, -.05), (0, 1), (1, 0)), 'White building dormer roofs', 0, 2.2, -.9, .9, WE + 1.6, .8, over=.1, end_over=0, m='roof')
for xe in (WX0, WX1):   # gable ends: white below, brick above
    Fe = F_((xe, WD), (xe, 0), 'left') if xe == WX0 else F_((xe, 0), (xe, WD), 'left')
    Fe.wall('White building ends painted', 'white', 0, WD, 0, 3.3, joints=False)
    Fe.wall('White building ends brick', 'brick', 0, WD, 3.3, WR, outline=[(0, 3.3), (WD, 3.3), (WD, WE), (WD / 2, WR), (0, WE)])
Fwb = F_((WX1, WD), (WX0, WD), 'left'); Fwb.wall('White building back', 'brick', 0, L, 0, WE, step=0)
for key, (v, f) in KB.parts.items():
    vv, ff = B.parts.setdefault(key, ([], [])); nv = len(vv); vv.extend(v); ff.extend(tuple(nv + i for i in face) for face in f)

objects=B.finish(root)
# Lettering: OFFICES over the tower door (Steve's 016-017), Church's on the lantern tank (011-015).
font=bpy.data.fonts.load(str(P.parent/'hawkins'/'assets'/'LiberationSans-Bold.ttf'))
def text3d(name,body,loc,rot,w,h,m):
 cu=bpy.data.curves.new(name,'FONT');cu.body=body;cu.align_x='CENTER';cu.align_y='CENTER';cu.font=font;cu.size=1;cu.extrude=.03
 ob=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(ob);ob.data.materials.append(M[m]);bpy.context.view_layer.update()
 ob.scale=(w/ob.dimensions.x,h/ob.dimensions.y,1);ob.location=loc;ob.rotation_euler=rot;bpy.context.view_layer.update()
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target='MESH');o=bpy.context.object;o.parent=root;objects.append(o)
tx2=-22.5+1.25*(tx+22.5)
text3d('OFFICES lettering','OFFICES',(tx2,-.33,3.27),(math.pi/2,0,0),1.7,.24,'shadow')
for sgn in (-1,1):text3d('Office door roundels','O',(tx2+sgn*1.25,-.33,3.27),(math.pi/2,0,0),.3,.32,'shadow')
LX1,LX0,LY0,LY1,BHt=-.5,-7.5,73.5,80.0,15.2
text3d('Church lettering on the tank, Sharman face',"Church's",(LX1-.27,(LY0+LY1)/2,BHt+4.92),(math.pi/2,0,math.pi/2),5.4,1.3,'letters')
text3d('Church lettering on the tank, south face',"Church's",((LX0+LX1)/2,LY0+.27,BHt+4.92),(math.pi/2,0,0),5.4,1.3,'letters')
# Material-grouped GLB keeps draw calls low while the .blend keeps all named components.
deps=bpy.context.evaluated_depsgraph_get();groups={}
for ob in objects:
 me=bpy.data.meshes.new_from_object(ob.evaluated_get(deps),depsgraph=deps);dup=bpy.data.objects.new('Export part',me);bpy.context.collection.objects.link(dup);dup.matrix_world=ob.matrix_world.copy()
 key=me.materials[0].name if me.materials and me.materials[0] else 'Unassigned';groups.setdefault(key,[]).append(dup)
merged=[]
for key,group in groups.items():
 bpy.ops.object.select_all(action='DESELECT')
 for ob in group:ob.select_set(True)
 bpy.context.view_layer.objects.active=group[0]
 if len(group)>1:bpy.ops.object.join()
 obj=bpy.context.object;obj.name='Model parts - '+key;obj.parent=root;merged.append(obj)
bpy.ops.object.select_all(action='DESELECT');root.select_set(True)
for ob in merged:ob.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(P/'churchs-model-v5.glb'),export_format='GLB',use_selection=True,export_animations=False,export_extras=True,export_apply=True)
for ob in merged:bpy.data.objects.remove(ob,do_unlink=True)

# Presentation studio is not part of the GLB.
def cube(n,loc,dim,material,bevel):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material)
 mod=o.modifiers.new('Soft edges','BEVEL');mod.width=bevel;mod.segments=3
cube('Studio presentation plinth',(-13.25,9.1,-.31),(29.5,21.5,.60),mat('Presentation base - warm ivory',(.56,.53,.46),.9),.15)
cube('Matte studio floor',(0,0,-.75),(5000,5000,.30),mat('Studio floor - light warm grey',(.66,.64,.60),.9),.05)
def area(name,loc,power,size,target):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
area('Soft key',(-42,-48,55),22000,36,(-10,7,6));area('Gentle fill',(40,-22,40),11000,32,(-10,7,6));area('Roof rim',(-8,50,55),18000,35,(-10,8,7))
bpy.ops.object.camera_add();cam=bpy.context.object;cam.name='Turntable camera';s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=47;cam.data.clip_end=10000
for f in range(1,193):
 t=(f-1)/191;a=math.radians(32+58*t);target=Vector((-12,8,6.2));cam.location=(-12+145*math.sin(a),8-145*math.cos(a),32)
 cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert(data_path='location',frame=f);cam.keyframe_insert(data_path='rotation_euler',frame=f)
s.frame_set(96);bpy.ops.wm.save_as_mainfile(filepath=str(P/'churchs-model-v5.blend'))
print('CHURCHS_V5_READY',len(objects),'editable part groups')
