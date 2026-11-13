import bpy,sys,os,json
sys.path.insert(0,'D:/tools/mpfb_pkg')
bpy.ops.wm.read_factory_settings(use_empty=True)
data='D:/tools/blender42_user/extensions/.user/user_default/mpfb/data'
out='D:/dvor2007_work/auto/s26/generated'
os.makedirs(out,exist_ok=True)
# Local MPFB installation contains the licensed MakeHuman base and clothing library.
bpy.utils.extension_path_user=lambda *a,**kw:'D:/tools/blender42_user/extensions/.user/user_default/mpfb'
import mpfb
mpfb.get_preference=lambda name: None
mpfb.register()
from mpfb.services.humanservice import HumanService as HS
macro={'gender':0.0,'age':0.68,'muscle':0.35,'weight':0.56,'proportions':0.5,'height':0.45,'cupsize':0.4,'firmness':0.4,'race':{'asian':0.,'african':0.,'caucasian':1.}}
body=HS.create_human(macro_detail_dict=macro)
body.name='Cashier_Body'
rig=HS.add_builtin_rig(body,'game_engine');rig.name='Cashier_Rig'
HS.set_character_skin(data+'/skins/middleage_caucasian_female/middleage_caucasian_female.mhmat',body,skin_type='GAMEENGINE')
for name,sub,typ in [('low-poly','eyes','Eyes'),('eyebrow006','eyebrows','Eyebrows'),('short03','hair','Hair'),('teeth_base','teeth','Teeth'),('female_casualsuit01','clothes','Clothes'),('shoes02','clothes','Clothes')]:
 p=data+'/'+sub+'/'+name+'/'+name+'.mhclo'
 o=HS.add_mhclo_asset(p,body,asset_type=typ,subdiv_levels=0,material_type='MAKESKIN')
 o.name='Cashier_'+name
print('BONES',[(b.name,tuple(b.head_local),tuple(b.tail_local)) for b in rig.data.bones])
print('MESHES',[(o.name,tuple(o.dimensions)) for o in bpy.context.scene.objects if o.type=='MESH'])
bpy.ops.wm.save_as_mainfile(filepath=out+'/cashier_base.blend')
