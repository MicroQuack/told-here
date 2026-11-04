"""Barratt's Footshape Works: model v5 (Claude, 31 Oct 2026, evening). v4 with the back rebuilt to the Church's standard
using the shared kit (lm_build.py), from Steve's Google Earth views barratt-01-top and barratt-02-3d: the back wall now
has real window openings with reveals, brick piers between the nine bays (the photo shows them), brick heads, stone
band and brick joints; the carriage passage comes through to the back; the tall stair tower became the two-storey block
near the north end that the photo shows, with an iron fire stair down its north side from the top floor; brick joints
on the annex, the ends and the chimney. Front unchanged (Codex v3).

v4 (Claude, 31 Oct 2026). v3 (Codex) front, unchanged, plus the sides, back,
roof, painted north end and the FOOTSHAPE / BOOT WORKS parapet lettering. Run: blender -b -P build_barratt_v4.py
"""
import bpy, math, json, sys
from pathlib import Path
from mathutils import Vector

P=Path(__file__).resolve().parent
settings=json.loads((P/'geometry-parameters.json').read_text())
W=settings['frontage_m']; D=12.0; BAY=W/9; H=14.0
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for m in list(bpy.data.materials): bpy.data.materials.remove(m)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=16
scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.fps=24;scene.frame_start=1;scene.frame_end=192
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=94;scene.render.image_settings.color_mode='RGB'
(P/'v3-work-barratt'/'frames').mkdir(parents=True,exist_ok=True);scene.render.filepath=str(P/'v3-work-barratt'/'frames'/'frame_')
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Studio ambient');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.72,0.70,0.65,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.34

def material(name,c,roughness=.75,metal=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=roughness;p.inputs['Metallic'].default_value=metal;return m
M={
 'brick':material('Brick - warm red',(.37,.135,.103)),
 'brick_dark':material('Brick - shadow red',(.25,.078,.061)),
 'mortar':material('Brick joints - muted dark clay',(.255,.105,.082)),
 'stone':material('Terracotta and stone - pale warm',(.73,.63,.49)),
 'stone_light':material('Stone - raised moulding',(.85,.75,.61)),
 'stone_dark':material('Stone - carved shadow',(.50,.40,.30)),
 'frame':material('Window frames - aged dark metal',(.17,.17,.15),.55,.12),
 'glass':material('Period-neutral grey glass',(.22,.255,.235),.34,.12),
 'door':material('Door - stained dark wood',(.19,.115,.07)),
 'door_deep':material('Door recess',(.075,.054,.042)),
 'brass':material('Door furniture - subdued brass',(.51,.35,.14),.36,.38),
 'roof':material('Inferred roof - slate',(.19,.205,.195)),
 'roof_line':material('Roof seams',(.13,.14,.13)),
 'clock':material('Clock face - ivory',(.88,.83,.70)),
 'paint':material('Painted end wall - white',(.80,.80,.77),.85),
 'sign':material('Painted lettering - black',(.03,.03,.03),.85),
 'render':material('Rear block - white render',(.70,.70,.66),.85),
 'flat':material('Flat roofs - dark felt',(.10,.105,.10),.9),
 'iron':material('Fire escape - painted iron',(.07,.075,.075),.5,.2),
 'ink':material('Clock hands and fine detail',(.10,.095,.08)),
}

# Materials are grouped by bay and part so that every component remains a separate
# disconnected piece inside a named, editable mesh. No photographic texture is loaded.
class MeshBuilder:
 def __init__(self):self.parts={}
 def add(self,section,mat,verts,faces):
  v,f=self.parts.setdefault((section,mat),([],[]));n=len(v);v.extend(verts);f.extend(tuple(n+i for i in face) for face in faces)
 def prism(self,section,mat,poly,yf,yb):
  n=len(poly);verts=[(x,yf,z) for x,z in poly]+[(x,yb,z) for x,z in poly]
  faces=[tuple(range(n)),tuple(reversed(range(n,n*2)))]
  faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
  self.add(section,mat,verts,faces)
 def box(self,section,mat,x0,x1,y0,y1,z0,z1):
  if x1<=x0 or y1<=y0 or z1<=z0:return
  v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
  self.add(section,mat,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
 def bar(self,section,mat,a,b,width,yf,yb):
  dx=b[0]-a[0];dz=b[1]-a[1];length=math.hypot(dx,dz)
  if length<1e-5:return
  nx=-dz/length*width/2;nz=dx/length*width/2
  self.prism(section,mat,[(a[0]+nx,a[1]+nz),(a[0]-nx,a[1]-nz),(b[0]-nx,b[1]-nz),(b[0]+nx,b[1]+nz)],yf,yb)
 def disc(self,section,mat,cx,cz,r,yf,yb,n=32):
  self.prism(section,mat,[(cx+r*math.cos(2*math.pi*i/n),cz+r*math.sin(2*math.pi*i/n)) for i in range(n)],yf,yb)
 def ring(self,section,mat,cx,cz,inner,outer,yf,yb,n=32,start=0,end=2*math.pi,gap=0):
  for i in range(n):
   a=start+(end-start)*i/n+gap/2;b=start+(end-start)*(i+1)/n-gap/2
   if b<=a:continue
   poly=[(cx+inner*math.cos(a),cz+inner*math.sin(a)),(cx+outer*math.cos(a),cz+outer*math.sin(a)),(cx+outer*math.cos(b),cz+outer*math.sin(b)),(cx+inner*math.cos(b),cz+inner*math.sin(b))]
   self.prism(section,mat,poly,yf,yb)
 def prism_x(self,section,mat,poly,x0,x1):
  # A shape drawn in a side's plane (y,z), as long as x0 to x1.
  n=len(poly);verts=[(x0,y,z) for y,z in poly]+[(x1,y,z) for y,z in poly]
  faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
  self.add(section,mat,verts,faces)
 def cyl_z(self,section,mat,cx,cy,z0,z1,r,n=16):
  verts=[(cx+r*math.cos(2*math.pi*i/n),cy+r*math.sin(2*math.pi*i/n),z) for z in [z0,z1] for i in range(n)]
  faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
  self.add(section,mat,verts,faces)
 def finish(self,parent):
  built=[]
  for (section,material_key),(verts,faces) in self.parts.items():
   me=bpy.data.meshes.new(section+' mesh');me.from_pydata(verts,[],faces);me.materials.append(M[material_key]);me.update()
   ob=bpy.data.objects.new(section,me);bpy.context.collection.objects.link(ob);ob.parent=parent
   # Very small real bevels only on substantial stone and brick parts, not on glass or the fine bars.
   if material_key in {'stone','stone_light','brick','brick_dark','door'} and ('Core' not in section):
    mod=ob.modifiers.new('Crisp eased edges','BEVEL');mod.width=.018;mod.segments=1;mod.limit_method='ANGLE'
   built.append(ob)
  return built
B=MeshBuilder()
root=bpy.data.objects.new('BARRATT 1913 - ARTISTS IMPRESSION V5',None);bpy.context.collection.objects.link(root)
root['label']="Artist's impression: modelled from a 2024 photo and a 1922 drawing"
root['references']='Bearas, Wikimedia Commons, CC BY 4.0; Thomas Wright, The Romance of the Shoe, 1922, plate 46; Historic England 1249269'
root['material_note']='Modelled from primitives; no photo textures; height and depth estimated'
root['frontage_m']=round(W,3);root['height_estimate_m']=H;root['depth_estimate_m']=D

# Rear of front range only; the original larger factory workshops are deliberately omitted.
# Split the inferred rear mass around the far-right carriage passage.
cx=W/2-BAY/2; r=1.53; spring=2.64
B.box('Core - left of carriage passage','brick',-W/2,cx-r,.72,D-.3,0,9.95)
B.box('Core - right of carriage passage','brick',cx+r,W/2,.72,D-.3,0,9.95)
for k in range(24):
 xa=-r+2*r*k/24; xb=-r+2*r*(k+1)/24
 za=spring+math.sqrt(max(0,r*r-xa*xa)); zb=spring+math.sqrt(max(0,r*r-xb*xb))
 B.prism('Core - passage vault spandrels','brick',[(cx+xa,za),(cx+xb,zb),(cx+xb,9.95),(cx+xa,9.95)],.72,D-.3)

B.box('Front - stone plinth','stone',-W/2-.10,cx-r,-.24,.88,0,.47)
B.box('Front - right stone plinth','stone',cx+r,W/2+.10,-.24,.88,0,.47)
B.box('Front - plinth coping','stone_light',-W/2-.12,cx-r,-.33,.88,.43,.57)
B.box('Front - right plinth coping','stone_light',cx+r,W/2+.12,-.33,.88,.43,.57)

# Front wall structural piers in red brick with separate, alternating pale stone bands.
for i in range(10):
 x=-W/2+BAY*i;sec=f'Pilaster {i+1:02d} - brick'
 B.box(sec,'brick',x-.29,x+.29,-.17,.75,.50,10.32)
 for j,(lo,hi) in enumerate([(1.12,1.46),(2.10,2.43),(3.13,3.46),(4.14,4.50),(5.25,5.57),(6.30,6.62),(7.40,7.72),(8.44,8.76),(9.48,9.80)]):
  B.box(f'Pilaster {i+1:02d} - stone bands','stone',x-.31,x+.31,-.24,.76,lo,hi)
 B.box(f'Pilaster {i+1:02d} - base','stone_light',x-.36,x+.36,-.33,.80,.50,.77)
 B.box(f'Pilaster {i+1:02d} - capital','stone_light',x-.36,x+.36,-.31,.80,9.95,10.32)
 # Thin individual joints are shallow geometry, not a brick photograph.
 bands=[(1.12,1.46),(2.10,2.43),(3.13,3.46),(4.14,4.50),(5.25,5.57),(6.30,6.62),(7.40,7.72),(8.44,8.76),(9.48,9.80)]
 for k in range(1,122):
  z=.58+k*.078
  if z>9.94 or any(lo-.01<=z<=hi+.01 for lo,hi in bands):continue
  B.box(f'Pilaster {i+1:02d} - brick joints','mortar',x-.282,x+.282,-.178,-.168,z,z+.008)
  if k%2==0:
   joint=x+(.12 if (k//2)%2 else -.12)
   B.box(f'Pilaster {i+1:02d} - brick joints','mortar',joint-.004,joint+.004,-.178,-.168,z-.07,z)

# Physical arch cut-outs are built out of side pieces, curved spandrels and stone voussoirs.
def ground_arch(index,cx,cart=False):
 sec=f'Bay {index+1:02d}';r=1.53;outer=1.79;spring=2.64;bottom=.58;top=4.66;half=BAY/2-.30
 B.box(sec+' - lower left brickwork','brick',cx-half,cx-outer,-.02,.72,bottom,top)
 B.box(sec+' - lower right brickwork','brick',cx+outer,cx+half,-.02,.72,bottom,top)
 # Above the crown: individually faceted spandrel strips, with no flat wall filling the opening.
 for k in range(24):
  xa=-outer+2*outer*k/24;xb=-outer+2*outer*(k+1)/24
  za=spring+math.sqrt(max(0,outer*outer-xa*xa));zb=spring+math.sqrt(max(0,outer*outer-xb*xb))
  B.prism(sec+' - arch spandrels','stone',[(cx+xa,za),(cx+xb,zb),(cx+xb,top),(cx+xa,top)],-.10,.72)
 if index != 8: B.box(sec+' - arch sill','stone_light',cx-r-.11,cx+r+.11,-.18,.30,.50,.68)
 # Dark glazing is inset behind the masonry plane.
 archpoly=[(cx-r,bottom),(cx+r,bottom),(cx+r,spring)]
 archpoly += [(cx+r*math.cos(math.pi*k/24),spring+r*math.sin(math.pi*k/24)) for k in range(1,25)]
 if index != 8: B.prism(sec+' - recessed arch glazing','glass',archpoly,.20,.28)
 # Stone voussoirs and jambs stand proud of the wall.
 B.ring(sec+' - arch voussoirs','stone_light',cx,spring,r,outer,-.27,.05,n=22,start=0,end=math.pi,gap=.004)
 B.box(sec+' - left stone arch jamb','stone',cx-outer,cx-r,-.24,.03,bottom,spring)
 B.box(sec+' - right stone arch jamb','stone',cx+r,cx+outer,-.24,.03,bottom,spring)
 B.box(sec+' - arch keystone','stone_light',cx-.17,cx+.17,-.32,.04,spring+r-.03,spring+outer+.12)
 # Outer metal arch frame and three-lights; source end bay has cart doors and fanlight.
 if index != 8: B.ring(sec+' - glazing frame','frame',cx,spring,r-.08,r,-.045,.20,n=24,start=0,end=math.pi)
 if index == 8:
  pass # Open carriage passage.
 elif cart:
  B.box(sec+' - cart doors','door',cx-r+.05,cx+r-.05,.035,.19,bottom,spring-.05)
  B.box(sec+' - centre stile','frame',cx-.045,cx+.045,-.04,.08,bottom,spring)
  for xx in [cx-r*.56,cx+r*.56]:
   for zz in [1.04,1.82,2.36]:
    B.box(sec+' - cart door panel relief','door_deep',xx-.46,xx+.46,-.02,.055,zz-.24,zz+.24)
  for k in range(1,10):
   a=math.pi*k/10;B.bar(sec+' - fanlight radial bars','frame',(cx,spring),(cx+(r-.05)*math.cos(a),spring+(r-.05)*math.sin(a)),.055,-.05,.15)
 else:
  for offset in [-r/3,r/3]:
   ztop=spring+math.sqrt(r*r-offset*offset)-.06
   B.box(sec+' - arched mullions','frame',cx+offset-.035,cx+offset+.035,-.055,.15,bottom,ztop)
  for z in [1.55,2.55]:B.box(sec+' - arched transoms','frame',cx-r+.03,cx+r-.03,-.06,.14,z-.035,z+.035)
 if index != 8: B.box(sec+' - arch transom','frame',cx-r,cx+r,-.07,.14,spring-.045,spring+.045)
 # Small carved spandrel panel outlines.
 for sign in [-1,1]:
  x=cx+sign*.83
  B.box(sec+' - arch apron','stone_light',x-.55,x+.55,-.17,.02,4.48,4.61)
  B.box(sec+' - arch apron relief','stone_dark',x-.34,x+.34,-.192,-.17,4.54,4.57)

# Rectangular upper-story openings have glass set behind freestanding jambs, frames and transoms.
def upper_window(sec,cx,z0,z1,width,tall=False):
 half=width/2
 B.box(sec+' - recessed upper glass','glass',cx-half,cx+half,.22,.30,z0,z1)
 B.box(sec+' - sill','stone_light',cx-half-.11,cx+half+.11,-.24,.24,z0-.12,z0+.035)
 B.box(sec+' - lintel','stone_light',cx-half-.10,cx+half+.10,-.17,.24,z1-.02,z1+.12)
 for x in [cx-half,cx+half,cx]:B.box(sec+' - upper vertical frames','frame',x-.035,x+.035,-.10,.22,z0,z1)
 for z in [z0+.10,z0+(z1-z0)*.65,z1-.06]:B.box(sec+' - upper transoms','frame',cx-half,cx+half,-.11,.22,z-.035,z+.035)
 if tall:
  B.box(sec+' - upper transoms','frame',cx-half,cx+half,-.11,.22,z0+(z1-z0)*.33-.035,z0+(z1-z0)*.33+.035)

def carved_apron(sec,cx,width):
 # Raised pale frame and a central key block echo the listed carved aprons.
 y0=-.17; y1=.02; zl=7.52;zh=8.06;w=width
 B.box(sec+' - carved apron base','stone',cx-w/2,cx+w/2,y0,y1,zl,zh)
 B.box(sec+' - apron top moulding','stone_light',cx-w/2,cx+w/2,-.22,y0,zh-.05,zh+.02)
 for x in [cx-w/2+.08,cx+w/2-.08]:B.box(sec+' - apron border','stone_light',x-.045,x+.045,-.22,y0,zl+.08,zh-.08)
 B.box(sec+' - apron centre key','stone_light',cx-.10,cx+.10,-.25,y0,zl-.10,zl+.27)
 B.box(sec+' - apron engraved line','stone_dark',cx-w*.30,cx+w*.30,-.23,-.22,zl+.15,zl+.18)

for i in range(9):
 cx=-W/2+(i+.5)*BAY;sec=f'Bay {i+1:02d}'
 if i!=4:ground_arch(i,cx,cart=(i==0))
 else:
  # The real porch is separately built below; this rear wall is the doorway recess.
  B.box(sec+' - porch left backing','brick',cx-BAY/2+.30,cx-1.25,-.02,.72,.57,4.66)
  B.box(sec+' - porch right backing','brick',cx+1.25,cx+BAY/2-.30,-.02,.72,.57,4.66)
  B.box(sec+' - porch recess','door_deep',cx-1.25,cx+1.25,.30,.72,.57,4.66)
 # Two windows in each upper bay, separated by a full-height intermediate brick pier.
 B.box(sec+' - wall beneath first windows','brick',cx-BAY/2+.28,cx+BAY/2-.28,-.02,.72,4.62,4.82)
 B.box(sec+' - middle storey spandrel','brick',cx-BAY/2+.28,cx+BAY/2-.28,-.02,.72,7.28,8.18)
 normal_top=9.58;is_tall=i in (3,5);z2top=10.78 if is_tall else normal_top
 if not is_tall:B.box(sec+' - upper spandrel','brick',cx-BAY/2+.28,cx+BAY/2-.28,-.02,.72,z2top,10.30)
 B.box(sec+' - intermediate pier','brick',cx-.16,cx+.16,-.16,.72,4.82,z2top)
 for z in [5.30,6.33,7.40,8.46,9.50]:
  if z+.27<z2top:B.box(sec+' - intermediate pier bands','stone',cx-.18,cx+.18,-.22,.73,z,z+.27)
 for sign in [-1,1]:
  wx=cx+sign*.96;upper_window(sec+' - first floor',wx,4.83,7.26,1.52)
  carved_apron(sec,wx,1.52)
  upper_window(sec+' - second floor',wx,8.17,z2top,1.52,tall=is_tall)

# Central entry: framed double door, panel reliefs, steps, projecting columns and broken pediment.
sec='Porch'
B.box(sec+' - rear door reveal','stone_dark',-1.13,1.13,-.11,.32,.57,3.60)
B.box(sec+' - double door','door',-.91,.91,-.15,-.10,.60,3.30)
B.box(sec+' - centre door stile','door_deep',-.04,.04,-.20,-.14,.60,3.30)
for x in [-.48,.48]:
 for z in [1.03,1.75,2.48,3.02]:
  B.box(sec+' - door panels','door_deep',x-.32,x+.32,-.20,-.15,z-.25,z+.25)
  B.box(sec+' - raised door panel centres','door',x-.26,x+.26,-.225,-.20,z-.19,z+.19)
B.cyl_z(sec+' - brass door knob left','brass',-.10,-.28,1.55,1.65,.055,12)
B.cyl_z(sec+' - brass door knob right','brass',.10,-.28,1.55,1.65,.055,12)
for k in range(3):
 B.box(sec+' - entrance steps','stone',-1.72+k*.12,1.72-k*.12,-1.80+k*.34,-.05,.08+k*.15,.23+k*.15)
for sign in [-1,1]:
 x=sign*1.23;y=-.73
 B.box(sec+' - column plinth','stone_light',x-.30,x+.30,y-.27,y+.27,.50,.72)
 B.cyl_z(sec+' - column lower moulding','stone',x,y,.72,.88,.26,16)
 B.cyl_z(sec+' - ionic column shaft','stone_light',x,y,.88,3.14,.19,16)
 B.cyl_z(sec+' - column collar','stone',x,y,3.14,3.28,.24,16)
 B.box(sec+' - ionic capitals','stone_light',x-.33,x+.33,y-.27,y+.27,3.25,3.49)
 for dx in [-.23,.23]:B.ring(sec+' - ionic volutes','stone_dark',x+dx,3.38,.045,.11,-1.04,-.98,n=12)
 B.box(sec+' - frieze end block','stone',x-.35,x+.35,-1.02,-.20,3.50,3.82)
B.box(sec+' - entablature','stone_light',-1.63,1.63,-1.03,-.15,3.76,3.95)
B.box(sec+' - carved frieze','stone',-1.40,1.40,-1.06,-.20,3.95,4.12)
for x in [-1.02,-.68,-.34,0,.34,.68,1.02]:
 B.prism(sec+' - carved frieze details','stone_dark',[(x-.09,4.00),(x,4.09),(x+.09,4.00),(x,3.92)],-1.09,-1.06)
# Two curved halves leave a small intentional break at the crown.
B.ring(sec+' - broken segmental pediment left','stone_light',0,4.01,1.38,1.58,-1.01,-.46,n=12,start=.10,end=math.pi/2-.08,gap=.004)
B.ring(sec+' - broken segmental pediment right','stone_light',0,4.01,1.38,1.58,-1.01,-.46,n=12,start=math.pi/2+.08,end=math.pi-.10,gap=.004)
B.box(sec+' - pediment central key','stone_light',-.14,.14,-1.08,-.40,5.37,5.64)

# Cornices, dentils and the two open lettering runs.
B.box('Front - principal horizontal stone band','stone',-W/2,W/2,-.18,.74,7.29,7.48)
# The cornice passes around the two taller gable bays instead of crossing their windows.
for i in range(9):
 if i in (3,5):continue
 left=-W/2+i*BAY;right=left+BAY
 B.box('Front - cornice lower','stone',left,right,-.23,.75,10.20,10.39)
 B.box('Front - cornice upper','stone_light',left,right,-.32,.75,10.39,10.55)
 for j in range(7):
  x=left+.30+j*(BAY-.60)/6
  B.box('Front - individual cornice dentils','stone_light',x-.095,x+.095,-.33,-.10,10.09,10.20)

# Four shaped gables with real circular openings / panels and relief details.
def gable_shape(cx,tall=False):
 base=10.80 if tall else 10.30
 pts=[(cx-1.93,base),(cx+1.93,base),(cx+1.93,11.23),(cx+1.77,11.23),(cx+1.77,11.57),(cx+1.52,11.57)]
 # Arc from right shoulder to left shoulder; highest point is 13.9 m.
 for k in range(17):
  a=math.pi*k/16;pts.append((cx+1.52*math.cos(a),11.57+2.28*math.sin(a)))
 pts += [(cx-1.77,11.57),(cx-1.77,11.23),(cx-1.93,11.23)]
 return pts

def wreath(sec,cx,cz,r):
 B.ring(sec+' - wreath ring','stone_light',cx,cz,r-.11,r+.12,-.32,-.12,n=32)
 for i in range(24):
  a=2*math.pi*i/24;xx=cx+r*math.cos(a);zz=cz+r*math.sin(a);u=(math.cos(a),math.sin(a));v=(-u[1],u[0]);q=.14;t=.095
  poly=[(xx+u[0]*q,zz+u[1]*q),(xx+v[0]*t,zz+v[1]*t),(xx-u[0]*q,zz-u[1]*q),(xx-v[0]*t,zz-v[1]*t)]
  B.prism(sec+' - wreath leaves','stone',poly,-.38,-.30)

def gable(i,cx,circular):
 sec=f'Gable {i+1:02d}'
 B.prism(sec+' - shaped brick core','brick',gable_shape(cx,tall=(i in (3,5))),-.02,.80)
 B.prism(sec+' - terracotta face','stone',gable_shape(cx,tall=(i in (3,5))),-.14,-.02)
 # Edge pilasters and shoulder ledges provide actual 3D depth.
 for sign in [-1,1]:
  x=cx+sign*1.70;B.box(sec+' - side mouldings','stone_light',x-.10,x+.10,-.25,-.12,10.45,11.65)
  B.box(sec+' - shoulder ledges','stone_light',x-.30,x+.30,-.30,-.12,11.52,11.68)
  for z in [10.65,10.94,11.22]:B.box(sec+' - pendant relief','stone_dark',x-.07,x+.07,-.29,-.24,z,z+.11)
 # Curved cap, made of a chain of individual blocks.
 for k in range(24):
  a=math.pi*k/24;b=math.pi*(k+1)/24
  p1=(cx+1.52*math.cos(a),11.57+2.28*math.sin(a));p2=(cx+1.52*math.cos(b),11.57+2.28*math.sin(b))
  B.bar(sec+' - curved crown','stone_light',p1,p2,.18,-.30,-.12)
  if k%2==0:
   mid=(a+b)/2;x=cx+1.43*math.cos(mid);z=11.57+2.12*math.sin(mid)
   B.prism(sec+' - crown dentils','stone_dark',[(x-.07,z-.06),(x+.07,z-.06),(x+.07,z+.06),(x-.07,z+.06)],-.32,-.28)
 cz=12.30
 if circular:
  B.disc(sec+' - circular glazed window','glass',cx,cz,.72,-.19,-.13,32)
  B.ring(sec+' - circular window frame','frame',cx,cz,.68,.76,-.30,-.18,n=32)
  for xx in [-.22,.22]:
   z=math.sqrt(.68*.68-xx*xx);B.box(sec+' - round window vertical bars','frame',cx+xx-.035,cx+xx+.035,-.32,-.19,cz-z,cz+z)
  for zz in [-.22,.22]:
   x=math.sqrt(.68*.68-zz*zz);B.box(sec+' - round window horizontal bars','frame',cx-x,cx+x,-.32,-.19,cz+zz-.035,cz+zz+.035)
 else:B.disc(sec+' - inscription panel','stone',cx,cz,.77,-.23,-.14,32)
 wreath(sec,cx,cz,.87)
 # Hanging drops under the wreath, matching the listed decorative treatment.
 for sign in [-1,1]:
  x=cx+sign*.77
  for z in [11.15,11.32,11.49]:B.prism(sec+' - side drops','stone_light',[(x,z+.10),(x+.08,z),(x,z-.10),(x-.08,z)],-.30,-.16)

for i in [0,3,5,8]:gable(i,-W/2+(i+.5)*BAY,circular=(i in (0,8)))

# Clock with raised case, circular dial, twelve marks and hands.
B.prism('Clock - raised stone housing','stone',[( -1.05,10.35),(1.05,10.35),(1.05,10.86),(.90,11.14),(.65,11.35),(.30,11.50),(0,11.54),(-.30,11.50),(-.65,11.35),(-.90,11.14),(-1.05,10.86)],-.18,.75)
B.disc('Clock - ivory dial','clock',0,10.77,.58,-.27,-.19,32)
B.ring('Clock - stone rim','stone_light',0,10.77,.59,.75,-.35,-.18,n=32)
B.ring('Clock - inner ring','ink',0,10.77,.54,.57,-.37,-.27,n=32)
for i in range(12):
 a=2*math.pi*i/12;B.bar('Clock - hour marks','ink',(.43*math.sin(a),10.77+.43*math.cos(a)),(.51*math.sin(a),10.77+.51*math.cos(a)),.04,-.39,-.33)
B.bar('Clock - long hand','ink',(0,10.77),(-.33,11.04),.045,-.42,-.38)
B.bar('Clock - short hand','ink',(0,10.77),(.22,11.00),.055,-.43,-.39)
B.disc('Clock - centre','ink',0,10.77,.065,-.45,-.40,16)

# ---------------------------------------------------------------- v4 (Claude, 31 Oct 2026): the sides, back and roof
# Steve asked for the side and back to match the front. Sources: Steve's photos of 31 Oct (the painted north end
# wall, the FOOTSHAPE and BOOT WORKS parapet panels) and his Google Earth views (barratt-01-top, barratt-02-3d: the
# three-storey back wall, the rear blocks, the stair tower). Depth, rear blocks and roof height are estimated.
EAVE=9.95; RIDGE=13.4; RIDGE_Y=(.72+D)/2

# A pitched slate roof over the full depth (the white end gable peaks at about the height of the round-window gables).
for a,b in (((.72,EAVE-.05),(RIDGE_Y,RIDGE)),((RIDGE_Y,RIDGE),(D+.3,EAVE-.12))):
 dy=b[0]-a[0];dz=b[1]-a[1];l=math.hypot(dy,dz);ny=-dz/l*.14;nz=dy/l*.14
 B.prism_x('Roof - pitched slate','roof',[a,b,(b[0]+ny,b[1]+nz),(a[0]+ny,a[1]+nz)],-W/2-.25,W/2+.25)
 for t in (.2,.4,.6,.8):  # slate courses, so the long slopes don't read as one flat sheet
  y=a[0]+dy*t;z=a[1]+dz*t
  B.prism_x('Roof - slate courses','roof_line',[(y,z+.13),(y+.1*dy/l,z+.13+.1*dz/l),(y+.1*dy/l+ny*.3,z+.13+.1*dz/l+nz*.3),(y+ny*.3,z+.13+nz*.3)],-W/2-.25,W/2+.25)
B.box('Roof - ridge tiles','roof_line',-W/2-.25,W/2+.25,RIDGE_Y-.16,RIDGE_Y+.16,RIDGE+.02,RIDGE+.2)
B.box('Back wall - gutter','iron',-W/2-.2,W/2+.2,D+.15,D+.35,EAVE-.3,EAVE-.12)

# End walls: the north one painted white above the ground storey; the south one plain brick.
GABLE=[(.72,EAVE),(RIDGE_Y,RIDGE+.08),(D,EAVE)]
B.box('North end - painted wall','paint',-W/2-.06,-W/2+.3,.72,D,4.55,EAVE)
B.prism_x('North end - painted gable','paint',GABLE,-W/2-.06,-W/2+.3)
B.box('North end - brick ground storey','brick',-W/2-.05,-W/2+.3,.72,D,0,4.55)
B.box('North end - low wall at its foot','brick',-W/2-1.3,-W/2-.05,1.4,D-.4,0,2.0)
B.box('North end - low wall coping','stone',-W/2-1.42,-W/2-.05,1.3,D-.3,2.0,2.16)
B.prism_x('South end - brick gable','brick',GABLE,W/2-.3,W/2+.03)
B.box('South end - stone bands','stone',W/2,W/2+.06,.72,D,7.29,7.48)

# The back wall (v5): real openings, piers between the bays, brick heads, stone band, brick joints (kit).
sys.path.insert(0, str(P))
import lm_build as K
KB=K.Builder()
# Rear blocks placed from the top view barratt-01-top (north end to south end = 40.8 m): white block 20.7-31.4 m from
# the north end, about 12 m deep; annex 14-20.7 m; the two-storey block 8-14 m with the fire stair north of it.
SOUTH_BLOCK=(0.3,11.0); ANNEX=(-6.4,0.3); STAIR=(-12.4,-6.4); STAIR_H=7.4; SB_D=12.0
def hidden(x,z0):  # behind a rear block?
 return (SOUTH_BLOCK[0]-.8<x<SOUTH_BLOCK[1] and z0<7.2) or (ANNEX[0]-.8<x<ANNEX[1]+.8 and z0<4.2) or (STAIR[0]-.8<x<STAIR[1]+.8 and z0<STAIR_H)
Fbk=K.Frame.along(KB,(W/2,D),(-W/2,D),inside='left')   # u = W/2 - x
U=lambda x:W/2-x
ops=[];cov=[(0,W,4.55,4.75)]
pass_o=K.Opening(U(cx)-r,U(cx)+r,0,spring,'round');ops.append(pass_o)
Fbk.arch_ring('Back wall - passage arch','brick_dark',pass_o,depth=.3,proj=.04)
cov.append((pass_o.u0-.35,pass_o.u1+.35,0,pass_o.top+.35))
for i in range(9):
 bx=-W/2+(i+.5)*BAY
 for sign in (-1,1):
  wx=bx+sign*.96
  if abs(wx-cx)<r+.9:continue
  for z0,z1 in ((1.0,3.3),(5.0,7.05),(8.0,9.55)):
   if hidden(wx,z0):continue
   o=K.Opening(U(wx)-.65,U(wx)+.65,z0,z1);ops.append(o)
   Fbk.window('Back wall windows',o,R=.22,cols=2,rows=3,frame='frame',sill='stone_light')
   Fbk.arch_ring('Back wall brick heads','brick_dark',o,depth=.24)
   cov.append((o.u0-.12,o.u1+.12,z1,z1+.24))
for i in range(10):
 u=i*BAY;a_,b_=max(0,u-.29),min(W,u+.29)
 Fbk.pier('Back wall piers','brick',a_,b_,0,EAVE-.35,proj=.18,covers=[(a_,b_,4.55,4.75)])
 cov.append((a_,b_,0,EAVE))
for (x0_,x1_),zt in ((SOUTH_BLOCK,7.2),(ANNEX,4.2),(STAIR,STAIR_H)):cov.append((U(x1_),U(x0_),0,zt))
Fbk.box('Back wall - stone band','stone',0,W,-.08,.02,4.55,4.75)
Fbk.wall('Back wall face','brick',0,W,0,EAVE-.05,ops,covers=cov)
# Brick joints on the ends: the north end's brick ground storey, the south end and its gable.
Fn=K.Frame.along(KB,(-W/2-.05,D),(-W/2-.05,.72),inside='left');Fn.joints('North end brick joints',0,D-.72,0,4.55)
Fs=K.Frame.along(KB,(W/2,.72),(W/2,D),inside='left');Fs.joints('South end brick joints',0,D-.72,0,EAVE,covers=[(0,D-.72,7.29,7.48)])
Fs2=K.Frame.along(KB,(W/2+.03,.72),(W/2+.03,D),inside='left')
Fs2.joints('South gable brick joints',0,D-.72,EAVE,RIDGE+.08,conv=[(0,EAVE),(D-.72,EAVE),(RIDGE_Y-.72,RIDGE+.08)])

# South rear block: two storeys, white render, flat roof.
x0,x1=SOUTH_BLOCK
B.box('South rear block - rendered walls','render',x0,x1,D,D+SB_D,0,7.2)
B.box('South rear block - flat roof','flat',x0-.1,x1+.1,D-.1,D+SB_D+.1,7.2,7.4)
B.box('South rear block - parapet coping','stone',x0-.15,x1+.15,D+SB_D-.05,D+SB_D+.15,7.2,7.5)
for z0,z1 in ((1.0,2.8),(4.3,6.2)):
 for x in (x0+1.6,x0+4.5,x0+7.4):
  B.box('South rear block - windows','glass',x-.7,x+.7,D+SB_D,D+SB_D+.05,z0,z1)
  B.box('South rear block - window frames','frame',x-.04,x+.04,D+SB_D+.05,D+SB_D+.1,z0,z1)
  B.box('South rear block - sills','stone_light',x-.8,x+.8,D+SB_D,D+SB_D+.18,z0-.1,z0)
# Single-storey annex along the middle of the back, flat roof, a row of windows.
x0,x1=ANNEX
B.box('Rear annex - brick walls','brick',x0,x1,D,D+6.5,0,4.2)
B.box('Rear annex - flat roof','flat',x0-.1,x1+.1,D-.1,D+6.6,4.2,4.35)
B.box('Rear annex - coping','stone',x0-.12,x1+.12,D+6.45,D+6.65,4.2,4.45)
n=int((x1-x0)/2.6)
for k in range(n):
 x=x0+(k+.5)*(x1-x0)/n
 B.box('Rear annex - windows','glass',x-.85,x+.85,D+6.5,D+6.55,1.1,3.2)
 for xx in (x-.85,x,x+.85):B.box('Rear annex - window frames','frame',xx-.035,xx+.035,D+6.55,D+6.6,1.1,3.2)
 B.box('Rear annex - window heads','brick_dark',x-.95,x+.95,D+6.5,D+6.62,3.2,3.42)
# v5: the block near the north end is two storeys (Google Earth barratt-02-3d), brick with a flat roof and parapet; an
# iron fire stair runs down its north side from a door on the main building's top floor.
x0,x1=STAIR; SD=7.0
for a_,b_,ins in (((x0,D),(x0,D+SD),'right'),((x0,D+SD),(x1,D+SD),'right'),((x1,D+SD),(x1,D),'right')):
 F=K.Frame.along(KB,a_,b_,inside=ins);L_=F.length
 ops=[K.Opening(c-.6,c+.6,z0,z0+1.9) for c in ([L_/2] if L_<7 else [L_*.25,L_*.75]) for z0 in (1.0,4.6)]
 for o in ops:F.window('North rear block windows',o,R=.2,cols=2,rows=3,frame='frame',sill='stone_light');F.arch_ring('North rear block heads','brick_dark',o,depth=.22)
 F.wall('North rear block walls','brick',0,L_,0,STAIR_H,ops,covers=[(o.u0-.12,o.u1+.12,o.z1,o.z1+.22) for o in ops])
B.box('North rear block - flat roof','flat',x0,x1,D,D+SD,STAIR_H-.15,STAIR_H)
B.box('North rear block - parapet coping','stone',x0-.05,x1+.05,D+SD-.25,D+SD+.05,STAIR_H,STAIR_H+.35)
for xx in (x0-.05,x1-.25):B.box('North rear block - parapet coping','stone',xx,xx+.3,D,D+SD,STAIR_H,STAIR_H+.35)
o=K.Opening(U(x0+1.2)-.55,U(x0+1.2)+.55,8.0,10.1) if False else None
B.box('Fire stair - top door','door',x0+.6,x0+1.7,D-.02,D+.02,8.0,9.9) if False else None
FS=x0-1.4  # the stair runs along the block's north side, from the top-floor landing down to the ground
B.box('Fire stair - top landing','iron',FS-.6,FS+.8,D,D+1.4,7.92,8.0)
B.box('Fire stair - landing rail','iron',FS-.6,FS-.55,D,D+1.4,8.0,9.0)
for t in range(13):
 y=D+1.4+t*(SD+.4)/13;z=7.92-t*7.92/13
 B.box('Fire stair - treads','iron',FS-.55,FS+.55,y,y+.32,z-.05,z)
for xs in (FS-.58,FS+.58):
 B.bar('Fire stair - strings','iron',(D+1.4,8.0),(D+SD+1.8,0),.2,xs-.03,xs+.03) if False else None
 for t in range(26):
  y0=D+1.4+t*(SD+.4)/26;y1=D+1.4+(t+1)*(SD+.4)/26;za=7.95-t*7.95/26;zb=7.95-(t+1)*7.95/26
  B.box('Fire stair - strings and rails','iron',xs-.03,xs+.03,y0,y1,min(za,zb)-.12,max(za,zb))
  B.box('Fire stair - strings and rails','iron',xs-.02,xs+.02,y0,y1,max(za,zb)+.85,max(za,zb)+.9)
# Annex walls: brick joints.
x0,x1=ANNEX
for a_,b_ in (((x0,D),(x0,D+6.5)),((x0,D+6.5),(x1,D+6.5)),((x1,D+6.5),(x1,D))):
 F=K.Frame.along(KB,a_,b_,inside='right');L_=F.length
 cv=[]
 if abs(a_[1]-b_[1])<1e-6:
  n=int((x1-x0)/2.6);cv=[(L_-((k+.5)*(x1-x0)/n+.95),L_-((k+.5)*(x1-x0)/n-.95),1.0,3.45) for k in range(n)]
  cv=[(x-x0-.95+0,x-x0+.95,1.0,3.45) for x in [x0+(k+.5)*(x1-x0)/n for k in range(n)]]
 F.joints('Rear annex brick joints',0,L_,0,4.2,covers=cv,d=-.006)
# The tall chimney behind the south end (behind the right-hand gable in the front photos).
B.box('Chimney - stack','brick',W/2-2.6,W/2-1.3,D-3.4,D-2.1,EAVE,16.2)
for z in (12.0,14.0,15.6):B.box('Chimney - stone bands','stone',W/2-2.66,W/2-1.24,D-3.46,D-2.04,z,z+.22)
B.box('Chimney - cap','stone_light',W/2-2.75,W/2-1.15,D-3.55,D-1.95,16.2,16.45)

# The lettered parapet panels on the front: FOOTSHAPE between the first two gables, BOOT WORKS between the last two.
PANEL_W=2*BAY-.7
PANEL_L=-W/2+2*BAY; PANEL_R=-W/2+7*BAY
for c in (PANEL_L,PANEL_R):
 B.box('Parapet - lettered panel','stone',c-PANEL_W/2,c+PANEL_W/2,-.24,.6,10.55,11.66)
 B.box('Parapet - panel coping','stone_light',c-PANEL_W/2-.1,c+PANEL_W/2+.1,-.32,.65,11.66,11.82)
 for x in (c-PANEL_W/2,c+PANEL_W/2):B.box('Parapet - panel end blocks','stone_light',x-.16,x+.16,-.3,.62,10.55,11.82)

for a_,b_ in (((W/2-2.6,D-3.4),(W/2-1.3,D-3.4)),((W/2-1.3,D-3.4),(W/2-1.3,D-2.1)),((W/2-1.3,D-2.1),(W/2-2.6,D-2.1)),((W/2-2.6,D-2.1),(W/2-2.6,D-3.4))):
 F=K.Frame.along(KB,a_,b_,inside='left');F.joints('Chimney brick joints',0,1.3,EAVE+.4,16.2,covers=[(0,1.3,z,z+.22) for z in (12.0,14.0,15.6)])
for key,(v,f) in KB.parts.items():
 vv,ff=B.parts.setdefault(key,([],[]));n=len(vv);vv.extend(v);ff.extend(tuple(n+i for i in face) for face in f)
objects=B.finish(root)
# Real extruded lettering. Text is converted to mesh for portable GLB; the geometry is still editable.
font=bpy.data.fonts.load(str(P/'v2-work'/'fonts'/'LiberationSerif-Bold.ttf'))
def text3d(name,text,cx,z,width,height,material_key='stone_light'):
 curve=bpy.data.curves.new(name,'FONT');curve.body=text;curve.align_x='CENTER';curve.align_y='CENTER';curve.font=font;curve.size=1;curve.extrude=.055;curve.bevel_depth=.008;curve.bevel_resolution=1
 ob=bpy.data.objects.new(name,curve);bpy.context.collection.objects.link(ob);ob.location=(cx,-.30,z);ob.rotation_euler=(math.pi/2,0,0);ob.data.materials.append(M[material_key]);bpy.context.view_layer.update()
 if ob.dimensions.x>0 and ob.dimensions.z>0:
  ob.scale.x=width/ob.dimensions.x;ob.scale.y=height/ob.dimensions.y
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target='MESH');ob=bpy.context.object;ob.parent=root;objects.append(ob);return ob
# Company lettering omitted from this model.

text3d('Left gable inscription - ESTD','ESTD',-BAY,12.53,1.06,.32,'stone_dark')
text3d('Left gable inscription - 1903','1903',-BAY,12.12,.92,.34,'stone_dark')
text3d('Right gable inscription - BUILT','BUILT',BAY,12.53,1.07,.32,'stone_dark')
text3d('Right gable inscription - 1913','1913',BAY,12.12,.92,.34,'stone_dark')
# FOOTSHAPE and BOOT WORKS stand in raised letters on the parapet panels (Steve's photos, 31 Oct).
text3d('Parapet lettering - FOOTSHAPE','FOOTSHAPE',PANEL_L,11.1,PANEL_W-.9,.62,'stone_light')
text3d('Parapet lettering - BOOT WORKS','BOOT WORKS',PANEL_R,11.1,PANEL_W-.6,.62,'stone_light')
# The painted sign on the north end wall: BARRATTS / FOOTSHAPE / BOOT / WORKS (Steve's photo, 31 Oct).
sans=bpy.data.fonts.load(str(P/'v2-work'/'fonts'/'LiberationSans-Bold.ttf'))
def end_text(name,text,yc,z,width,height):
 curve=bpy.data.curves.new(name,'FONT');curve.body=text;curve.align_x='CENTER';curve.align_y='CENTER';curve.font=sans;curve.size=1;curve.extrude=.006
 ob=bpy.data.objects.new(name,curve);bpy.context.collection.objects.link(ob);ob.data.materials.append(M['sign']);bpy.context.view_layer.update()
 if ob.dimensions.x>0 and ob.dimensions.y>0:ob.scale.x=width/ob.dimensions.x;ob.scale.y=height/ob.dimensions.y
 ob.location=(-W/2-.075,yc,z);ob.rotation_euler=(math.pi/2,0,-math.pi/2);bpy.context.view_layer.update()
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target='MESH');ob=bpy.context.object;ob.parent=root;objects.append(ob)
yc=(.72+D)/2
end_text('Painted sign - BARRATTS','BARRATTS',yc,10.05,7.4,1.45)
end_text('Painted sign - FOOTSHAPE','FOOTSHAPE',yc,8.7,6.4,.95)
end_text('Painted sign - BOOT','BOOT',yc,7.5,3.0,.95)
end_text('Painted sign - WORKS','WORKS',yc,6.3,3.9,.95)

# Export evaluated duplicate geometry grouped by material for fewer web draw calls.
# The Blender file retains all named, disconnected part groups for editing.
deps=bpy.context.evaluated_depsgraph_get();export_groups={};temp=[]
for ob in objects:
 evaluated=ob.evaluated_get(deps);me=bpy.data.meshes.new_from_object(evaluated,depsgraph=deps)
 dup=bpy.data.objects.new('Export part',me);bpy.context.collection.objects.link(dup);dup.matrix_world=ob.matrix_world.copy()
 key=me.materials[0].name if me.materials and me.materials[0] else 'Unassigned';export_groups.setdefault(key,[]).append(dup);temp.append(dup)
merged=[]
for key,group in export_groups.items():
 bpy.ops.object.select_all(action='DESELECT')
 for ob in group:ob.select_set(True)
 bpy.context.view_layer.objects.active=group[0]
 if len(group)>1:bpy.ops.object.join()
 merged_obj=bpy.context.object;merged_obj.name='Model parts - '+key;merged_obj.parent=root;merged.append(merged_obj)
bpy.ops.object.select_all(action='DESELECT');root.select_set(True)
for ob in merged:ob.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(P/'barratt-model-v5.glb'),export_format='GLB',use_selection=True,export_animations=False,export_extras=True,export_apply=True)
for ob in merged:bpy.data.objects.remove(ob,do_unlink=True)

# Review stills: the front corner with the painted end, the rear, and the front (no turntable).
bpy.ops.mesh.primitive_plane_add(size=600,location=(0,0,-.01));fl=bpy.context.object
fl.data.materials.append(material('Studio floor - light warm grey',(.66,.64,.60),.9))
def area(name,loc,power,size,target):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
area('Soft key',(-28,-38,40),15000,32,(0,1,7))
area('Gentle fill',(28,-20,26),6000,28,(0,1,7))
area('Roof rim',(-5,26,35),12000,30,(0,4,8))
area('Back light',(10,60,30),12000,30,(0,8,6))
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.clip_end=2000
scene.render.image_settings.file_format='PNG'
for name,loc,target,lens in (('painted-end',(-52,-30,16),(-6,5,7),40),('rear',(28,62,26),(0,8,5),38),('front',(0,-62,12),(0,4,7.5),40)):
 cam.location=loc;cam.data.lens=lens;cam.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
 scene.render.filepath=str(P/('barratt-model-v5-%s.png'%name));bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'barratt-model-v5.blend'))
print('BARRATT_V5_READY',len(objects),'part groups','width',W,'depth',D)
