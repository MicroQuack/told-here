import bpy, math
from pathlib import Path
from mathutils import Vector
P=Path(__file__).resolve().parent
W,D=29.0,19.0  # photographed corner range only; dimensions estimated
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for m in list(bpy.data.materials):bpy.data.materials.remove(m)
s=bpy.context.scene;s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=32
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.fps=24;s.frame_start=1;s.frame_end=192;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
(P/'work-v2'/'frames').mkdir(parents=True,exist_ok=True);s.render.filepath=str(P/'work-v2'/'frames'/'frame_')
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
 'door':mat('Dark timber door',(.17,.105,.065))}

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
B=Builder();root=bpy.data.objects.new('VULCAN WORKS - ARTISTS IMPRESSION',None);bpy.context.collection.objects.link(root)
root['label']="Artist's impression: modelled from photos";root['origin']='Estimated Guildhall Road front midpoint: -0.89437065, 52.2357842; X north, Y west'
B.box('Historic frontage brick core','brick',-12,12,0,9,0,8.35)
B.box('Street plinth','stone',-12.05,12.05,-.14,.02,0,.38)
# Nine individually modelled round-headed upper iron windows.
for i in range(9):
 x=-10.55+i*2.63;r=.70;spring=6.72;z0=4.36
 poly=[(x-r,z0),(x+r,z0),(x+r,spring)]+[(x+r*math.cos(math.pi*j/28),spring+r*math.sin(math.pi*j/28)) for j in range(1,29)]
 B.prism('Upper window %d curved glazing'%i,'glass',poly,-.09,-.03)
 B.ring('Upper window %d white arched hood'%i,'light',x,spring,r+.035,r+.19,-.23,-.08,0,math.pi,28)
 for u in (x-r,x,x+r):
  h=spring+(r if u==x else 0);B.box('Upper iron mullions','frame',u-.035,u+.035,-.18,-.08,z0,h)
 for z in (4.38,5.2,6.08,6.72):B.box('Upper iron transoms','frame',x-r,x+r,-.18,-.08,z-.035,z+.035)
 for u in (x-r-.09,x+r+.09):B.box('Upper arch jambs','light',u-.06,u+.06,-.20,-.05,z0,spring)
 B.box('Upper sill','light',x-r-.15,x+r+.15,-.22,-.03,z0-.15,z0+.02)
# Tall, fluted pilasters and detailed bracketed cornice.
for i in range(10):
 x=-11.9+i*2.63
 B.box('Giant brick pilasters','brick',x-.12,x+.12,-.19,.02,3.78 if i==6 else .3,6.72 if i in (4,5,6) else 8.24)
 if i!=6:B.box('Pilaster pale foot','stone',x-.18,x+.18,-.22,-.02,.36,.62)
 B.box('Pilaster cap','stone',x-.20,x+.20,-.27,-.03,6.60 if i in (4,5,6) else 7.88,6.78 if i in (4,5,6) else 8.12)
for z0,z1,d in ((7.88,8.04,.25),(8.06,8.20,.34),(8.22,8.40,.42)):
 B.box('Brick cornice courses','brick',-12.1,12.1,-d,.04,z0,z1)
for i in range(34):
 x=-11.85+i*.72;B.box('Cornice brackets','stone',x-.08,x+.08,-.33,-.08,7.82,8.18)
B.box('Brick parapet','brick',-12.08,12.08,-.07,.17,8.4,9.16)
B.box('Parapet coping','stone',-12.12,12.12,-.12,.22,9.12,9.24)
# Ground: two carriageways, central office, three left and one right windows.
for i,x in enumerate((-10.55,3.7)):
 B.box('Historic carriage door %d'%i,'door',x-.85,x+.85,-.10,-.01,.35,3.65)
 B.box('Carriage stone lintel','stone',x-1,x+1,-.22,-.05,3.58,3.78)
for x in (-7.9,-5.25,-2.6,6.35):
 B.box('Ground glazed opening','glass',x-.79,x+.79,-.10,-.02,.75,3.20)
 for u in (-.79,0,.79):B.box('Ground window pilaster mullion','frame',x+u-.06,x+u+.06,-.22,-.08,.75,3.20)
 for z in (.75,1.55,2.35,3.2):B.box('Ground window transom','frame',x-.79,x+.79,-.22,-.08,z-.05,z+.05)
 B.box('Ground window sill','light',x-.94,x+.94,-.22,-.03,.62,.77)
 B.box('Ground window head','light',x-.94,x+.94,-.22,-.03,3.2,3.38)
B.box('Central office entrance','door',-.65,.65,-.1,-.01,.35,3.15)
B.box('Office entrance bracketed hood','stone',-.91,.91,-.36,-.03,3.15,3.32)
for x in (-.72,.72):B.box('Office hood bracket','stone',x-.10,x+.10,-.30,-.08,2.95,3.20)
B.box('Far right secondary entrance','door',10.1,11.1,-.1,-.01,.35,3.18)
B.box('Inferred roof behind parapet','roof',-12,12,.2,9,8.34,8.40)
# Rear sheds: industrial form is documented, detailed layout inferred.
B.box('Historic rear shed mass','brick',-11.8,11.8,9,25,0,5.0)
for i in range(4):
 x=-11.8+i*5.9
 B.add('Rear north light roof planes','roof',[(x,9,5),(x+5.9,9,5),(x+5.9,25,5),(x,25,5),(x+4.6,9,7),(x+4.6,25,7)],[(0,4,5,3),(4,1,2,5)])
 B.add('Rear north light glazing','clerestory',[(x+4.6,9,7),(x+5.9,9,5),(x+5.9,25,5),(x+4.6,25,7)],[(0,1,2,3)])
for row in range(75):
 z=.4+row*.10;B.box('Front horizontal brick courses','mortar',-12,12,-.014,-.01,z,z+.009)
objects=B.finish(root);deps=bpy.context.evaluated_depsgraph_get();groups={}
for ob in objects:
 me=bpy.data.meshes.new_from_object(ob.evaluated_get(deps),depsgraph=deps);dup=bpy.data.objects.new('Export part',me);bpy.context.collection.objects.link(dup);dup.matrix_world=ob.matrix_world.copy();groups.setdefault(me.materials[0].name,[]).append(dup)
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
bpy.ops.export_scene.gltf(filepath=str(P/'vulcan-works-model-v2.glb'),export_format='GLB',use_selection=True,export_animations=False,export_extras=True,export_apply=True)
for ob in merged:bpy.data.objects.remove(ob,do_unlink=True)
def cube(n,loc,dim,material,bevel):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);mod=o.modifiers.new('Soft edges','BEVEL');mod.width=bevel;mod.segments=3
cube('Studio presentation plinth',(0,12,-.30),(27,28,.6),mat('Presentation base - warm ivory',(.56,.53,.46),.9),.15)
cube('Matte studio floor',(0,0,-.75),(5000,5000,.3),mat('Studio floor - light warm grey',(.66,.64,.60),.9),.05)
def area(name,loc,power,size,target):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
area('Soft key',(-42,-48,55),22000,36,(0,9,5));area('Gentle fill',(40,-22,40),11000,32,(0,9,5));area('Roof rim',(-8,50,55),18000,35,(0,9,5))
bpy.ops.object.camera_add();cam=bpy.context.object;cam.name='Turntable camera';s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=43;cam.data.clip_end=10000
for f in range(1,193):
 t=(f-1)/191;a=math.radians(-30+60*t);target=Vector((0,10,4.8));cam.location=(145*math.sin(a),10-145*math.cos(a),30);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert(data_path='location',frame=f);cam.keyframe_insert(data_path='rotation_euler',frame=f)
s.frame_set(96);bpy.ops.wm.save_as_mainfile(filepath=str(P/'vulcan-works-model-v2.blend'))
print('VULCAN_READY',len(objects))
