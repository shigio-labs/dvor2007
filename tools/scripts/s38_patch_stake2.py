# Stage 38, source patch (run once): the stake scene after the first look at it.
#  - the furry and its notice stand under the lamp, straight ahead of the hero's door;
#  - struck, it goes down on its knees against the wall (it used to fold through the wall and took the camera with it);
#  - the blow is framed so that the head and the leg going into it are in the picture;
#  - the leg in the head is measured by its point, not by the pivot of the model.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorStake.h', [
    (' FTransform PivotInProp=FTransform::Identity;\n',
     ' FTransform PivotInProp=FTransform::Identity;\n FVector TipInProp=FVector::ZeroVector;\n'),
])
sub('DvorStake.cpp', [
    (' const FVector StVictimAt(505.f,-5548.f,StLowZ);\n', ' const FVector StVictimAt(545.f,-5548.f,StLowZ);\n'),
    (' const FVector GripHeld(39.f,18.f,-17.f),GripAway(24.f,34.f,24.f),GripUp(27.f,7.f,21.f),GripHit(34.f,3.f,-6.f);\n'
     ' const FRotator RotHeld(55.f,4.f,-14.f),RotAway(74.f,20.f,-20.f),RotUp(-52.f,-4.f,0.f),RotHit(-80.f,0.f,0.f);\n',
     ' const FVector GripHeld(39.f,18.f,-17.f),GripAway(24.f,34.f,24.f),GripUp(31.f,6.f,31.f),GripHit(40.f,3.f,4.f);\n'
     ' const FRotator RotHeld(55.f,4.f,-14.f),RotAway(74.f,20.f,-20.f),RotUp(-38.f,-4.f,0.f),RotHit(-62.f,0.f,0.f);\n'
     ' constexpr float HitPitch=-50.f;                    // the view at the blow: the head and the leg going into it are in the frame\n'),
    # the gap of the leg left in the head: by its point
    (' return float(FVector::Dist(LegProp->GetComponentLocation(),E->BoneWorld(TEXT("Head"),70.f)));\n',
     ' return float(FVector::Dist(LegProp->GetComponentTransform().TransformPosition(TipInProp),E->BoneWorld(TEXT("Head"),70.f)));\n'),
    ('  PivotInProp=PivotWorld.GetRelativeTransform(HeldXf);\n',
     '  PivotInProp=PivotWorld.GetRelativeTransform(HeldXf);\n'
     '  TipInProp=HeldXf.InverseTransformPosition(Tip);\n'),
    # the folded furry: on its knees at the wall
    (' // hit: the knees go, it folds forward into the wall and slides down it; a pull at the leg lifts the head a little\n'
     ' const float Deg=60.f*Fold-14.f*TugNow;\n'
     ' A->BendForward=FVector(0.f,1.f,0.f);A->BendDegrees=Deg;A->BendAlpha=1.f;\n'
     ' A->LookAlpha=FMath::Max(0.f,A->LookAlpha-Dt*4.f);\n'
     ' const float Slide=StSm(Fold);\n'
     ' const FVector L=Sheet+FVector(-13.f,5.f,-10.f-62.f*Slide),R=Sheet+FVector(15.f,5.f,-4.f-70.f*Slide);\n'
     ' A->SetHandGoal(0,X.InverseTransformPosition(L),1.f-.6f*Slide);A->SetHandGoal(1,X.InverseTransformPosition(R),1.f-.6f*Slide);\n'
     ' E->SetActorLocation(VictimAt+FVector(0.f,-7.f*Fold,93.f-56.f*Fold+6.f*TugNow),false,nullptr,ETeleportType::TeleportPhysics);\n',
     ' // hit: the knees go - it comes down on them against the wall, the forehead on its notice, the paws sliding down the\n'
     ' // paint; a pull at the leg lifts the head a little. (The wall is half a metre in front of it: it cannot fold further.)\n'
     ' const float Deg=20.f*Fold-9.f*TugNow;\n'
     ' A->BendForward=FVector(0.f,1.f,0.f);A->BendDegrees=Deg;A->BendAlpha=1.f;\n'
     ' A->LookAlpha=FMath::Max(0.f,A->LookAlpha-Dt*4.f);\n'
     ' {\n'
     '  // thighs a little forward, shins back flat on the floor\n'
     '  const FVector Ax(1,0,0);\n'
     '  TArray<UDvorBlendAnim::FBoneTurn> T;\n'
     '  T.Add({TEXT("LeftUpLeg"),Ax,22.f*Fold});T.Add({TEXT("RightUpLeg"),Ax,22.f*Fold});\n'
     '  T.Add({TEXT("LeftLeg"),Ax,-112.f*Fold});T.Add({TEXT("RightLeg"),Ax,-112.f*Fold});\n'
     '  A->SetTurns(T);\n'
     ' }\n'
     ' const float Slide=StSm(Fold);\n'
     ' const FVector L=Sheet+FVector(-13.f,5.f,-10.f-66.f*Slide),R=Sheet+FVector(15.f,5.f,-4.f-74.f*Slide);\n'
     ' A->SetHandGoal(0,X.InverseTransformPosition(L),1.f-.5f*Slide);A->SetHandGoal(1,X.InverseTransformPosition(R),1.f-.5f*Slide);\n'
     ' E->SetActorLocation(VictimAt+FVector(0.f,-3.f*Fold,93.f-52.f*Fold+5.f*TugNow),false,nullptr,ETeleportType::TeleportPhysics);\n'),
    # the view at the blow
    ('   const FQuat HitRot=FRotator(-58.f,(Head-ApexEye).Rotation().Yaw,0.f).Quaternion();\n'
     '   ImpactEye=Head-HitRot.RotateVector(GripHit+RotHit.Quaternion().RotateVector(FVector(LegTip,0.f,0.f)));\n',
     '   const FQuat HitRot=FRotator(HitPitch,(Head-ApexEye).Rotation().Yaw,0.f).Quaternion();\n'
     '   ImpactEye=Head-HitRot.RotateVector(GripHit+RotHit.Quaternion().RotateVector(FVector(LegTip,0.f,0.f)));\n'),
    ('  const FQuat HitRot=FRotator(-58.f,(Head-ApexEye).Rotation().Yaw,0.f).Quaternion();\n'
     '  RotNow=FQuat::Slerp(RotFrom,HitRot,StSm(U*1.15f))',
     '  const FQuat HitRot=FRotator(HitPitch,(Head-ApexEye).Rotation().Yaw,0.f).Quaternion();\n'
     '  RotNow=FQuat::Slerp(RotFrom,HitRot,StSm(U*1.15f))'),
    # riding it down: behind and above the head, never in the wall
    ('  EyeNow=HeadNow+(ImpactEye-HeadAtHit)+FVector(0.f,9.f*Fold+3.f*TugNow,-5.f*Fold+3.5f*TugNow);\n'
     '  RotNow=RotFrom*FQuat(FVector(0,1,0),FMath::DegreesToRadians(7.f*Fold-2.5f*TugNow));\n',
     '  EyeNow=HeadNow+(ImpactEye-HeadAtHit)+FVector(0.f,12.f*Fold+3.f*TugNow,-3.f*Fold+3.5f*TugNow);\n'
     '  EyeNow.Y=FMath::Max(EyeNow.Y,double(StWallY+52.f));EyeNow.Z=FMath::Max(EyeNow.Z,double(StLowZ+96.f));\n'
     '  RotNow=RotFrom*FQuat(FVector(0,1,0),FMath::DegreesToRadians(8.f*Fold-2.5f*TugNow));\n'),
    # the look in the doorway: the furry above the key prompt
    ('  const FRotator Aim=(Head-EyeNow).Rotation();\n  if(PC)\n',
     '  FRotator Aim=(Head-EyeNow).Rotation();Aim.Pitch-=6.f;      // the furry stands above the key prompt\n  if(PC)\n'),
    (' if(auto* PC=Cast<APlayerController>(C->GetController()))PC->SetControlRotation((VictimHead()-PeekEye).Rotation());\n',
     ' if(auto* PC=Cast<APlayerController>(C->GetController())){FRotator First=(VictimHead()-PeekEye).Rotation();First.Pitch-=6.f;PC->SetControlRotation(First);}\n'),
])
