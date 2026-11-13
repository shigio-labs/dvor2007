import unreal as U, json, os, glob
OUT=os.environ['DVOR_OUT']; R={'warn':[],'tex':[]}
def WARN(s): R['warn'].append(s); U.log('DVOR_S13M WARN '+s)
EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary; AT=U.AssetToolsHelpers.get_asset_tools()
def imp(src,td):
    tasks=[]
    for f in sorted(glob.glob(os.path.join(src,'*.png'))):
        t=U.AssetImportTask();t.set_editor_property('filename',f);t.set_editor_property('destination_path',td);t.set_editor_property('automated',True);t.set_editor_property('replace_existing',True);t.set_editor_property('save',True);tasks.append(t)
    AT.import_asset_tasks(tasks)
    out={}
    for f in sorted(glob.glob(os.path.join(src,'*.png'))):
        n=os.path.splitext(os.path.basename(f))[0];p=td+'/'+n
        if EAL.does_asset_exist(p):
            tx=U.load_asset(p);tx.set_editor_property('srgb',True);tx.set_editor_property('compression_settings',U.TextureCompressionSettings.TC_DEFAULT);tx.set_editor_property('lod_group',U.TextureGroup.TEXTUREGROUP_WORLD)
            EAL.save_loaded_asset(tx);out[n]=tx;R['tex'].append([p,tx.blueprint_get_size_x(),tx.blueprint_get_size_y()])
        else: WARN('import failed '+p)
    return out
imp(r'D:\dvor2007_work\s13\graffiti','/Game/Dvor2007/Textures/S12')
TEX=imp(r'D:\dvor2007_work\s13\tex','/Game/Dvor2007/Textures/S13')
MD='/Game/Dvor2007/Materials/S13'
def newmat(name):
    p=MD+'/'+name
    if EAL.does_asset_exist(p):
        m=U.load_asset(p); MEL.delete_all_material_expressions(m); return m
    return AT.create_asset(name,MD,U.Material,U.MaterialFactoryNew())
def X(m,cls,x,y,**kw):
    e=MEL.create_material_expression(m,cls,x,y)
    for k,v in kw.items(): e.set_editor_property(k,v)
    return e
def custom(m,x,y,code,inputs,out):
    c=X(m,U.MaterialExpressionCustom,x,y)
    ins=[]
    for n in inputs:
        ci=U.CustomInput(); ci.set_editor_property('input_name',n); ins.append(ci)
    c.set_editor_property('inputs',ins); c.set_editor_property('code',code); c.set_editor_property('output_type',out); return c
def sp(m,name,v,x,y): return X(m,U.MaterialExpressionScalarParameter,x,y,parameter_name=name,default_value=v)
def vp(m,name,v,x,y): return X(m,U.MaterialExpressionVectorParameter,x,y,parameter_name=name,default_value=U.LinearColor(*v))
C=MEL.connect_material_expressions
# ---- window glow master
m=newmat('M_S13_WindowGlow')
m.set_editor_property('used_with_instanced_static_meshes',True)
col=vp(m,'Color',(1,0.55,0.22,1),-900,-300); col2=vp(m,'Color2',(1,0.55,0.22,1),-900,-100)
inten=sp(m,'Intensity',4.0,-900,100); fl=sp(m,'Flicker',0.0,-900,200); spd=sp(m,'Speed',1.0,-900,300)
tm=X(m,U.MaterialExpressionTime,-900,400); pir=X(m,U.MaterialExpressionPerInstanceRandom,-900,500); op=X(m,U.MaterialExpressionObjectPositionWS,-900,600)
code=('float s=Seed*91.7+dot(OP,float3(0.0137,0.0191,0.0071));float x=T*Spd+s;'
      'float a=0.5*sin(x*1.7)+0.3*sin(x*4.3+1.3)+0.2*sin(x*11.1+2.1);'
      'float cut=frac(sin(floor(x*0.8)*12.9898+s)*43758.5453);'
      'float f=saturate(0.62+0.38*a)*(cut>0.85?0.55:1.0);return lerp(1.0,f,Fl);')
cu=custom(m,-600,300,code,['T','Seed','OP','Spd','Fl'],U.CustomMaterialOutputType.CMOT_FLOAT1)
C(tm,'',cu,'T');C(pir,'',cu,'Seed');C(op,'',cu,'OP');C(spd,'',cu,'Spd');C(fl,'',cu,'Fl')
lp=X(m,U.MaterialExpressionLinearInterpolate,-400,-200); C(col2,'',lp,'A');C(col,'',lp,'B');C(cu,'',lp,'Alpha')
m1=X(m,U.MaterialExpressionMultiply,-200,-100); C(lp,'',m1,'A');C(inten,'',m1,'B')
m2=X(m,U.MaterialExpressionMultiply,0,0); C(m1,'',m2,'A');C(cu,'',m2,'B')
bc=X(m,U.MaterialExpressionMultiply,0,-300); C(lp,'',bc,'A'); k=X(m,U.MaterialExpressionConstant,-200,-400,r=0.05); C(k,'',bc,'B')
MEL.connect_material_property(m2,'',U.MaterialProperty.MP_EMISSIVE_COLOR); MEL.connect_material_property(bc,'',U.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(X(m,U.MaterialExpressionConstant,0,200,r=0.9),'',U.MaterialProperty.MP_ROUGHNESS)
MEL.recompile_material(m); EAL.save_loaded_asset(m); GLOW=m
# ---- silhouette master
s=newmat('M_S13_Silhouette')
s.set_editor_property('blend_mode',U.BlendMode.BLEND_MASKED); s.set_editor_property('two_sided',True); s.set_editor_property('opacity_mask_clip_value',0.4)
wp=X(s,U.MaterialExpressionWorldPosition,-1100,0)
tp=X(s,U.MaterialExpressionTransformPosition,-900,0,transform_source_type=U.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD,transform_type=U.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
C(wp,'',tp,'')
uv=custom(s,-700,0,'return float2(P.x*0.01+0.5, 0.5-P.y*0.01);',['P'],U.CustomMaterialOutputType.CMOT_FLOAT2); C(tp,'',uv,'P')
tx=X(s,U.MaterialExpressionTextureSampleParameter2D,-450,0,parameter_name='Tex',texture=TEX['T_S13_Sil_Man'],sampler_type=U.MaterialSamplerType.SAMPLERTYPE_COLOR); C(uv,'',tx,'UVs')
opp=sp(s,'Opacity',1.0,-450,300); mo=X(s,U.MaterialExpressionMultiply,-200,300); C(tx,'A',mo,'A'); C(opp,'',mo,'B')
ti=vp(s,'Tint',(0.01,0.01,0.012,1),-450,450)
MEL.connect_material_property(ti,'',U.MaterialProperty.MP_BASE_COLOR); MEL.connect_material_property(mo,'',U.MaterialProperty.MP_OPACITY_MASK)
MEL.connect_material_property(X(s,U.MaterialExpressionConstant,-200,600,r=1.0),'',U.MaterialProperty.MP_ROUGHNESS)
tm2=X(s,U.MaterialExpressionTime,-900,700); op2=X(s,U.MaterialExpressionObjectPositionWS,-900,800); amp=sp(s,'Amp',8.0,-900,900); sp2=sp(s,'Speed',0.35,-900,1000)
wc=custom(s,-600,800,'float s=dot(OP,float3(0.013,0.017,0.011));float x=sin(T*Spd+s)*0.6+sin(T*Spd*0.37+s*1.7)*0.4;return float3(x*Amp,0,0);',['T','OP','Amp','Spd'],U.CustomMaterialOutputType.CMOT_FLOAT3)
C(tm2,'',wc,'T');C(op2,'',wc,'OP');C(amp,'',wc,'Amp');C(sp2,'',wc,'Spd')
tv=X(s,U.MaterialExpressionTransform,-350,800,transform_source_type=U.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,transform_type=U.MaterialVectorCoordTransform.TRANSFORM_WORLD); C(wc,'',tv,'')
MEL.connect_material_property(tv,'',U.MaterialProperty.MP_WORLD_POSITION_OFFSET)
MEL.recompile_material(s); EAL.save_loaded_asset(s); SIL=s
def mic(name,parent,sc={},vc={},tc={}):
    p=MD+'/'+name
    mi=U.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(name,MD,U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi,parent)
    for k,v in sc.items(): MEL.set_material_instance_scalar_parameter_value(mi,k,v)
    for k,v in vc.items(): MEL.set_material_instance_vector_parameter_value(mi,k,U.LinearColor(v[0],v[1],v[2],1))
    for k,v in tc.items(): MEL.set_material_instance_texture_parameter_value(mi,k,v)
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi); return mi.get_path_name()
G={'warm':((1.0,0.55,0.22),None,5.0,0,1),'warmc':((0.95,0.32,0.10),None,3.5,0,1),'tulle':((0.95,0.85,0.65),None,3.5,0,1),
   'tv':((0.45,0.6,1.0),(0.9,0.9,1.0),3.0,1.0,1.3),'fluor':((0.75,0.95,0.85),None,4.0,0,1),'dim':((0.9,0.5,0.25),None,1.2,0,1),
   'red':((0.9,0.12,0.05),None,2.0,0.4,0.2),'ember':((1.0,0.3,0.06),None,40.0,1.0,0.5),'tvscreen':((0.5,0.65,1.0),(0.95,0.95,1.0),2.5,1.0,1.3)}
R['glow']={}
for k,(c1,c2,i,f,spd_) in G.items():
    R['glow'][k]=mic('MI_S13_Win_'+k,GLOW,{'Intensity':i,'Flicker':f,'Speed':spd_},{'Color':c1,'Color2':c2 or c1})
R['sil']={}
for n,t in TEX.items():
    if n.startswith('T_S13_Sil_'):
        R['sil'][n]=mic('MI_S13_'+n[6:],SIL,{'Amp':0.0 if 'Eared' in n else (2.0 if 'Smoker' in n else 8.0)},{},{'Tex':t})
from dvor import materials as M
def surf(name,texname,rough,til):
    mi=M.mi(name,'surface',scalars={'RoughMin':rough[0],'RoughMax':rough[1],'WetResponse':0.0},vectors={'Tiling':(til[0],til[1],0,0)},textures={'BaseTex':TEX[texname]})
    return mi.get_path_name()
R['lino']=surf('S13_Linoleum','T_S13_Linoleum',(0.3,0.5),(412/85.0,452/85.0))
R['lino_k']=surf('S13_LinoleumK','T_S13_Linoleum',(0.3,0.5),(3.0,3.0))
R['carpet']=surf('S13_CarpetWall','T_S13_CarpetWall',(0.95,1.0),(1,1))
R['lacquer']=M.color_mi('S13_Lacquer',(0.13,0.055,0.025),0.16,wet=0).get_path_name()
R['lacquer_dark']=M.color_mi('S13_LacquerDark',(0.07,0.03,0.015),0.2,wet=0).get_path_name()
R['brass']=M.color_mi('S13_Brass',(0.75,0.55,0.25),0.3,metal=1.0,wet=0).get_path_name()
R['mirror']=M.color_mi('S13_Mirror',(0.9,0.9,0.9),0.05,metal=1.0,wet=0).get_path_name()
R['phone_red']=M.color_mi('S13_PhoneRed',(0.45,0.035,0.03),0.32,wet=0).get_path_name()
R['phone_black']=M.color_mi('S13_PhoneBlack',(0.02,0.02,0.02),0.4,wet=0).get_path_name()
R['wood_shelf']=M.color_mi('S13_ShelfWood',(0.25,0.14,0.07),0.6,wet=0).get_path_name()
R['paper']=M.color_mi('S13_Notebook',(0.12,0.2,0.35),0.7,wet=0).get_path_name()
try:
    R['crystal']=M.mi('S13_Crystal','glass').get_path_name()
except Exception as e: WARN('crystal %s'%e)
json.dump(R,open(os.path.join(OUT,'s13_mats.json'),'w'),indent=1)
U.SystemLibrary.quit_editor()
