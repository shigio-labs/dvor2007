import unreal,json
EA=unreal.EditorAssetLibrary;AP=unreal.AnimPoseExtensions;WS=unreal.AnimPoseSpaces.WORLD
anim=EA.load_asset('/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01')
source=AP.get_anim_pose_at_time(anim,.25,unreal.AnimPoseEvaluationOptions())
target=AP.get_reference_pose(EA.load_asset('/Game/Dvor2007/ThirdParty/Hands/MH_Male/SKM_MH_Male').skeleton)
def ref(p,n):return AP.get_ref_bone_pose(p,n,WS)
def pos(p,n):return ref(p,n).translation
def frame(p,side):
 idx=pos(p,'index_01_'+side);mid=pos(p,'middle_01_'+side);hand=pos(p,'hand_'+side);pink=pos(p,'pinky_01_'+side)
 across=(idx-pink).normal();forward=(mid-hand).normal();n=forward.cross(across).normal()
 score=(pos(p,'index_03_'+side)-idx).dot(n)+(pos(p,'middle_03_'+side)-mid).dot(n)
 if score<0:n=-n
 return unreal.MathLibrary.make_rot_from_zx(n,across).quaternion()
rows=[]
for side in ['r','l']:
 hand='hand_'+side;fs=frame(source,side);ft=frame(target,side)
 hs=ref(source,hand).rotation;hp=AP.get_bone_pose(source,hand,WS).rotation
 fps=hp*hs.inversed()*fs
 desired={hand:ref(target,hand).rotation}
 for digit in ['index','middle','ring','pinky','thumb']:
  parent=hand
  for i in range(1,4):
   bone=digit+'_%02d_'%i+side
   rest=ref(source,bone).rotation;pose=AP.get_bone_pose(source,bone,WS).rotation
   delta=(fps.inversed()*pose)*(fs.inversed()*rest).inversed()
   world=ft*delta*ft.inversed()*ref(target,bone).rotation
   local=desired[parent].inversed()*world;desired[bone]=world;parent=bone
   rows.append((bone,local.x,local.y,local.z,local.w))
# The target has longer thumb phalanges than Manny. Lay the thumb across the
# folded fingers instead of preserving a spread, hovering source thumb.
rotations={r[0]:unreal.Quat(*r[1:]) for r in rows}
for side in ['r','l']:
 hand='hand_'+side;h=ref(target,hand);basis=frame(target,side)
 world_r={hand:h.rotation};world_p={hand:h.translation};offsets={}
 for digit in ['index','middle','ring','pinky','thumb']:
  parent=hand
  for i in range(1,4):
   bone=digit+'_%02d_'%i+side
   offset=ref(target,parent).rotation.inversed().rotate_vector(pos(target,bone)-pos(target,parent))
   offsets[bone]=offset
   world_p[bone]=world_p[parent]+world_r[parent].rotate_vector(offset)
   world_r[bone]=world_r[parent]*rotations[bone];parent=bone
 t1,t2,t3=['thumb_%02d_'%i+side for i in [1,2,3]]
 forward_sign=1 if basis.inversed().rotate_vector(pos(target,'index_01_'+side)-h.translation).y>0 else -1
 goal2=h.translation+basis.rotate_vector(unreal.Vector(6.0,forward_sign*5.7,1.4))
 goal3=h.translation+basis.rotate_vector(unreal.Vector(5.7,forward_sign*9.35,3.2))
 tip=h.translation+basis.rotate_vector(unreal.Vector(2.8,forward_sign*9.5,5.8))
 r1=unreal.MathLibrary.quat_find_between_vectors(world_r[t1].rotate_vector(offsets[t2]),goal2-world_p[t1])*world_r[t1]
 p2=world_p[t1]+r1.rotate_vector(offsets[t2])
 r2=unreal.MathLibrary.quat_find_between_vectors(world_r[t2].rotate_vector(offsets[t3]),goal3-p2)*world_r[t2]
 p3=p2+r2.rotate_vector(offsets[t3])
 r3=unreal.MathLibrary.quat_find_between_vectors(world_r[t3].rotate_vector(unreal.Vector(0,-1,0)),tip-p3)*world_r[t3]
 rotations[t1]=h.rotation.inversed()*r1;rotations[t2]=r1.inversed()*r2;rotations[t3]=r2.inversed()*r3
rows=[(r[0],rotations[r[0]].x,rotations[r[0]].y,rotations[r[0]].z,rotations[r[0]].w) for r in rows]
out='#pragma once\n// Closed hand pose from MM_Attack_01, transferred to MakeHuman; thumb conforms to its longer fingers.\nstruct FDvorFistBone{const TCHAR* Name;FQuat Rotation;};\nstatic const FDvorFistBone DvorFistBones[]={\n'
out+=''.join(' {TEXT("%s"),FQuat(%.9f,%.9f,%.9f,%.9f)},\n'%r for r in rows)+'};\n'
open(r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorFistPose.h','w',encoding='utf-8').write(out)
print('FIST_POSE',len(rows))
