import bpy,math,os,json
out='D:/dvor2007_work/auto/s29/generated'
bpy.ops.wm.read_factory_settings(use_empty=True)
mats={}
for n,col,r,metal in [('ShopRed',(.34,.018,.024),.48,.15),('ShopMetal',(.42,.43,.41),.32,.8),('ShopRubber',(.022,.026,.024),.82,0),('ShopBeige',(.50,.48,.39),.65,0),('ShopScreen',(.025,.10,.12),.4,0),('ShopScanner',(.045,.015,.018),.18,.2)]:
 m=bpy.data.materials.new('M_S26_'+n);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=metal;mats[n]=m
json.dump([dict(name=m.name,color=list(m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value)[:3],rough=m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value,metal=m.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value) for m in mats.values()],open(out+'/furniture_materials.json','w'),indent=2)
def box(n,p,s,mat,bevel=.01):
 bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=n;o.dimensions=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mats[mat])
 if bevel:mod=o.modifiers.new('Soft manufactured edges','BEVEL');mod.width=bevel;mod.segments=3;bpy.ops.object.modifier_apply(modifier=mod.name)
 mod=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');bpy.ops.object.modifier_apply(modifier=mod.name);return o
box('red_body',(0,0,.47),(2.95,.68,.78),'ShopRed',.025)
box('toe_kick',(0,0,.08),(2.75,.60,.16),'ShopRubber',.02)
box('stainless_top',(0,0,.88),(3.04,.80,.06),'ShopMetal',.035)
box('conveyor',(-.72,0,.916),(1.39,.61,.022),'ShopRubber',.012)
for y in [-.35,.35]:box('conveyor_rail',(-.72,y,.94),(1.52,.035,.07),'ShopMetal',.012)
box('scanner_bezel',(.18,0,.924),(.38,.40,.025),'ShopRubber',.008)
box('scanner_glass',(.18,0,.940),(.29,.31,.008),'ShopScanner',.003)
for x in [-1.40,-.06]:box('belt_end',(x,0,.922),(.025,.62,.016),'ShopMetal',.003)
for y in [-.33,.33]:box('bagging_rail',(1.00,y,.94),(.91,.035,.07),'ShopMetal',.012)
box('belt_divider',(-.91,0,.946),(.027,.53,.03),'ShopBeige',.005)
box('staff_worktop',(0,.535,.914),(1.28,.31,.025),'ShopMetal',.015)
box('cash_drawer',(.70,.54,.88),(.55,.41,.15),'ShopBeige',.018)
box('drawer_seam',(.70,.325,.89),(.46,.01,.04),'ShopRubber',.002)
box('register_keyboard',(.27,.55,1.00),(.42,.25,.05),'ShopBeige',.015)
for ix in range(10):
 for iy in range(4):box('key',(.085+ix*.04,.46+iy*.052,1.035),(.031,.039,.018),'ShopRed' if ix>7 else 'ShopRubber',.003)
box('monitor_base',(.75,.50,1.03),(.21,.14,.025),'ShopRubber')
box('monitor_neck',(.75,.50,1.16),(.05,.06,.25),'ShopBeige')
box('monitor',(.75,.50,1.29),(.36,.09,.28),'ShopBeige',.025)
box('monitor_screen',(.75,.551,1.29),(.30,.008,.22),'ShopScreen',.005)
box('receipt_printer',(-.65,.50,1.00),(.20,.22,.18),'ShopBeige',.02)
box('printer_slot',(-.65,.385,1.07),(.15,.008,.014),'ShopRubber',.002)
box('customer_pole',(.95,-.22,1.12),(.035,.035,.43),'ShopMetal')
box('customer_display',(.95,-.22,1.32),(.36,.07,.13),'ShopRubber',.008)
box('customer_screen',(.95,-.260,1.32),(.31,.009,.088),'ShopScreen',.003)
for x in [-1.34,-.60,.1,.85,1.35]:
 for z in [.25,.74]:box('screw',(x,-.346,z),(.009,.005,.009),'ShopMetal',.003)
bpy.ops.object.select_all(action='SELECT');bpy.context.view_layer.objects.active=bpy.context.selected_objects[0];bpy.ops.object.join();o=bpy.context.object;o.name='SM_S29_Checkout';bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
for v in o.data.vertices:v.co.y*=-1
import bmesh
bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
bpy.ops.export_scene.fbx(filepath=out+'/SM_S29_Checkout.fbx',use_selection=True,object_types={'MESH'},bake_anim=False,axis_forward='-Y',axis_up='Z',global_scale=1,apply_unit_scale=True)
print('Checkout exported',len(o.data.polygons),'polygons')
