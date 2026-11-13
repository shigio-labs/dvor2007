"""Reuse the user's wallpaper/ceiling textures at the real-world scale in their README.
Duplicate materials, never change the source textures or original material graph.
"""
import unreal,json
MEL=unreal.MaterialEditingLibrary
cache19={};changed19=[]
def projected19(src,axis):
    key=(src.get_path_name(),axis)
    if key in cache19:return cache19[key]
    dest='/Game/Dvor2007/Materials/S19/'+src.get_name()+'_'+axis
    mat=EAL.load_asset(dest) if EAL.does_asset_exist(dest) else EAL.duplicate_asset(src.get_path_name(),dest)
    # Idempotent: only add the projection graph to a fresh copy.
    exs=MEL.get_material_expressions(mat)
    if not any(isinstance(e,unreal.MaterialExpressionWorldPosition) for e in exs):
        wp=MEL.create_material_expression(mat,unreal.MaterialExpressionWorldPosition,-1000,0)
        mask=MEL.create_material_expression(mat,unreal.MaterialExpressionComponentMask,-800,0)
        for p,v in [('r',axis in ('XZ','XY')),('g',axis in ('YZ','XY')),('b',axis in ('YZ','XZ')),('a',False)]:mask.set_editor_property(p,v)
        assert MEL.connect_material_expressions(wp,'',mask,'')
        mul=MEL.create_material_expression(mat,unreal.MaterialExpressionMultiply,-600,0)
        uvscale=MEL.create_material_expression(mat,unreal.MaterialExpressionConstant2Vector,-800,180)
        uvscale.set_editor_property('r',0.01);uvscale.set_editor_property('g',0.01 if axis=='XY' else -0.01)
        MEL.connect_material_expressions(mask,'',mul,'A');MEL.connect_material_expressions(uvscale,'',mul,'B')
        for e in exs:
            if isinstance(e,unreal.MaterialExpressionTextureSample):MEL.connect_material_expressions(mul,'',e,'UVs')
        MEL.recompile_material(mat)
    cache19[key]=mat;return mat
for a in all_actors('L_Flat'):
    c=smc(a)
    if not c or a.hidden or not c.is_visible():continue
    for i in range(c.get_num_materials()):
        mat=c.get_material(i)
        if not mat or mat.get_name() not in ['M_S16K_WpBeige','M_S16K_WpGreen','M_S16K_WpBlue','M_S16K_CeilTiles','M_S16K_CeilWhite']:continue
        o,e=bnds(a)
        axis='YZ' if e.x<min(e.y,e.z) else ('XZ' if e.y<e.z else 'XY')
        c.set_material(i,projected19(mat,axis));changed19.append((label(a),axis))
# Give the wooden stair handrails their existing textured wood finish.
wood=unreal.load_asset('/Game/Dvor2007/Materials/Instances/MI_S16K_DeskWoodTex')
count=0
for a in all_actors('L_Courtyard'):
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        for i in range(c.get_num_materials()):
            mat=c.get_material(i)
            if mat and mat.get_name()=='M_StairHandrailWood':c.set_material(i,wood);count+=1
print('projected surfaces',changed19,'wood rails',count)
print('saved',unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True))
with open(S18_OUT+'/material_log.json','w',encoding='utf-8') as f:json.dump({'surfaces':changed19,'wood_rail_components':count,'materials':[m.get_path_name() for m in cache19.values()]},f,ensure_ascii=False,indent=2)
