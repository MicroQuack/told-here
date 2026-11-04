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
(P/'frames').mkdir(parents=True,exist_ok=True);s.render.filepath=str(P/'frames'/'frame_')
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
B=Builder();root=bpy.data.objects.new('MILLER LAST WORKS - ARTISTS IMPRESSION',None);bpy.context.collection.objects.link(root)
root['label']="Artist's impression: modelled from photos"
root['origin']='Approximate Arthur Street front midpoint: -0.8958253, 52.25238815'
root['scope']='Arthur Street frontage and tower; inferred depth, not a survey'

def win(sec,c,w,z0,z1,plane,axis='front',positive=False,arched=True):
 sign=1 if positive else -1;a,b=c-w/2,c+w/2
 d0,d1=sorted((plane+sign*.025,plane+sign*.095));q0,q1=sorted((plane+sign*.10,plane+sign*.18))
 rise=.15 if arched else 0;half=w/2;radius=(half*half+rise*rise)/(2*rise) if rise else 1
 def head(u):return z1-radius+math.sqrt(max(0,radius*radius-(u-c)**2)) if rise else z1
 pts=[(a+w*i/20,head(a+w*i/20)) for i in range(21)]
 B.prism(sec+' glass','glass',[(a,z0),(b,z0)]+list(reversed(pts)),d0,d1,axis)
 for i in range(4):
  u=a+w*i/3;B.fb(sec+' mullions','frame',u-.035,u+.035,q0,q1,z0,head(u),axis)
 for z in (z0,z0+(z1-z0)*.33,z0+(z1-z0)*.68):B.fb(sec+' transoms','frame',a,b,q0,q1,z-.035,z+.035,axis)
 for u,v in zip(pts,pts[1:]):B.bar(sec+' head frame','frame',u,v,.07,q0,q1,axis)
 for u in (a-.06,b+.06):B.fb(sec+' jamb','stone',u-.055,u+.055,q0,q1,z0,head(a),axis)
 B.fb(sec+' sill','light',a-.16,b+.16,q0,q1,z0-.12,z0+.03,axis)
 for u,v in zip(pts,pts[1:]):B.bar(sec+' brick arch','mortar',u,v,.18,q0,q1,axis)

def joints(sec,axis,plane,a,b,z0,z1):
 for row in range(int((z1-z0)/.18)+1):
  z=z0+row*.18
  B.fb(sec,'mortar',a,b,plane,plane+.004,z,z+.012,axis)
  u=a+(.20 if row%2 else .01)
  while u<b:
   B.fb(sec,'mortar',u,min(u+.012,b),plane,plane+.004,z,z+.18,axis);u+=.48

def roof(sec,x0,x1,y0,y1,eave,ridge):
 mid=(y0+y1)/2
 B.add(sec,'roof',[(x0,y0,eave),(x1,y0,eave),(x1,mid,ridge),(x0,mid,ridge),(x0,y1,eave),(x1,y1,eave)],[(0,1,2,3),(3,2,5,4)])
 B.prism(sec+' end left','brick',[(y0,eave),(y1,eave),(mid,ridge)],x0,x0+.12,'side')
 B.prism(sec+' end right','brick',[(y0,eave),(y1,eave),(mid,ridge)],x1-.12,x1,'side')

# Arthur Street range with raised basement and 14 principal windows per floor.
B.box('Arthur Street main range core','brick',-24,14,0,11,0,9.05)
B.box('Basement dark brick','mortar',-24,14,-.015,.02,0,1.45)
B.box('Basement string course','stone',-24.1,14.1,-.15,.02,1.42,1.56)
B.box('Eaves cornice','stone',-24.08,14.08,-.18,.03,8.95,9.12)
joints('Front brick joints','front',-.015,-24,14,1.56,8.94)
xs=[-22.8+i*2.66 for i in range(14)]
for i,x in enumerate(xs):
 for floor,(z0,z1) in enumerate(((1.8,4.6),(5.05,8.15))):
  if i==0 and floor==0:continue
  win('Arthur Street window %d floor %d'%(i+1,floor+1),x,1.65,z0,z1,0,arched=True)
 win('Basement iron window %d'%i,x,1.42,.17,1.25,0,arched=True)
for i in range(7):
 x=-20.1+i*5.32;B.box('Stepped brick buttress lower','brick',x-.16,x+.16,-.23,.02,1.5,4.65);B.box('Stepped brick buttress upper','brick',x-.11,x+.11,-.14,.02,4.65,8.95)
 B.box('Buttress stone step','stone',x-.21,x+.21,-.28,-.02,4.55,4.7)
roof('Main slate roof',-24,14,0,11,9.08,11.15)
for yy in (2.0,5.4,8.7):
 for zz0,zz1 in ((1.8,4.6),(5.05,8.15)):
  win('Bunting Road end three-light window',yy,1.8,zz0,zz1,-24,'side',False,True)
# Distinct entrance gable at the Bunting Road end, blank plaque.
B.box('Projecting entrance bay','brick',-24,-21.2,-.22,1.1,1.45,9.2)
B.prism('Entrance shaped gable','brick',[(-24,9.15),(-21.2,9.15),(-21.35,10),(-21.65,10.25),(-21.8,10.8),(-23.4,10.8),(-23.55,10.25),(-23.85,10)],-.27,.04)
B.box('Entrance blank stone plaque','light',-23.64,-21.56,-.34,-.20,9.25,9.72)
B.box('Entrance door','door',-23.42,-21.92,-.32,-.18,1.45,4.10)
B.box('Entrance bracketed hood','stone',-23.62,-21.72,-.48,-.17,4.08,4.28)
win('Entrance upper window',-22.67,1.42,5.05,8.1,-.23,arched=True)
# Five-storey sprinkler water tower and unlettered medallion.
B.box('Sprinkler tower core','brick',14,19.6,0,9,0,16.5)
for z in (4.55,7.45,10.3,13.15,16.35):B.box('Tower stone string courses','stone',13.95,19.65,-.18,.03,z,z+.15)
B.box('Tower entrance double doors','door',15.35,18.25,-.12,-.01,.35,3.42)
for x in (15.25,18.35):B.box('Tower entrance stone jamb','light',x-.11,x+.11,-.25,-.04,.35,3.70)
B.box('Tower entrance moulded head','light',15.1,18.5,-.25,-.04,3.66,3.86)
for floor,(z0,z1) in enumerate(((4.85,6.9),(7.75,9.8),(10.6,12.65),(13.45,15.45))):
 for j,x in enumerate((16.1,17.55)):win('Tower window %d %d'%(floor,j),x,1.05,z0,z1,0,arched=floor==3)
B.ring('Tower circular blank plaque border','stone',16.8,16.0,.30,.46,-.25,-.08,0,2*math.pi,24)
B.box('Tower parapet','brick',13.95,19.65,-.08,9.05,16.5,17.12)
B.box('Tower roof cap','roof',13.9,19.7,-.12,9.1,17.12,17.25)
# 1923 workshop range beyond tower, two-storey and low part.
B.box('1923 two storey workshop','brick',19.6,27,0,10,0,7.3)
B.box('1923 single storey workshop','brick',27,32,0,10,0,4.5)
B.box('Workshop parapet coping','stone',19.55,27.05,-.18,.02,7.2,7.35)
B.box('Lower workshop parapet','stone',27,32.05,-.18,.02,4.45,4.60)
for x in (22,25):
 win('1923 large workshop ground',x,1.8,.6,3.55,0,arched=False)
 win('1923 large workshop upper',x,1.8,4.0,6.8,0,arched=False)
win('1923 low workshop large window',29.5,3,.6,3.7,0,arched=False)
B.box('1923 workshop flat roof','roof',19.6,27,.05,10,7.3,7.36)
B.box('1923 low workshop flat roof','roof',27,32,.05,10,4.5,4.56)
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
bpy.ops.export_scene.gltf(filepath=str(P/'miller-last-works-model-v1.glb'),export_format='GLB',use_selection=True,export_animations=False,export_extras=True,export_apply=True)
for ob in merged:bpy.data.objects.remove(ob,do_unlink=True)
def cube(n,loc,dim,material,bevel):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);mod=o.modifiers.new('Soft edges','BEVEL');mod.width=bevel;mod.segments=3
cube('Studio presentation plinth',(4,5,-.30),(59,15,.6),mat('Presentation base - warm ivory',(.56,.53,.46),.9),.15)
cube('Matte studio floor',(0,0,-.75),(5000,5000,.3),mat('Studio floor - light warm grey',(.66,.64,.60),.9),.05)
def area(name,loc,power,size,target):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
area('Soft key',(-42,-48,55),22000,36,(0,9,5));area('Gentle fill',(40,-22,40),11000,32,(0,9,5));area('Roof rim',(-8,50,55),18000,35,(0,9,5))
bpy.ops.object.camera_add();cam=bpy.context.object;cam.name='Turntable camera';s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=70;cam.data.clip_end=10000
for f in range(1,193):
 t=(f-1)/191;a=math.radians(-30+60*t);target=Vector((4,5,7));cam.location=(4+145*math.sin(a),5-145*math.cos(a),35);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert(data_path='location',frame=f);cam.keyframe_insert(data_path='rotation_euler',frame=f)
s.frame_set(96);bpy.ops.wm.save_as_mainfile(filepath=str(P/'miller-last-works-model-v1.blend'))
print('MILLER_READY',len(objects))
