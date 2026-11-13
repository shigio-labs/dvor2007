# Stage 34c: a physical breakout fall.
#  teeter on two legs (0.3 s) -> gravity tips the chair over the floor edge (inverted pendulum, ~0.45 s) with the camera on an
#  arc around the pivot -> impact: bounce, shake, 0.3x slow motion for 0.32 s, the chair breaks into physics chunks that fly
#  apart and stay -> captors flinch back with paws up -> look at the leg, reach, grip, rise with a stumble. All later timings are
#  relative to the actual impact time.
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)

p = SRC + 'DvorPrologue.h'
s = open(p, encoding='utf-8').read()
s = sub(s, " FVector SpiralRoot=FVector::ZeroVector;bool bSpiralRootInit=false,bDofSet=false;",
        " FVector SpiralRoot=FVector::ZeroVector;bool bSpiralRootInit=false,bDofSet=false;\n"
        " /** Stage 34: physical fall state. */\n"
        " float FallTheta=0.f,FallOmega=0.f,FallTheta0=0.f,HitTime=-1.f;double SlowMoUntil=0.0;bool bSlowMo=false;\n"
        " FVector FallPivot=FVector::ZeroVector;\n"
        " TArray<TWeakObjectPtr<AStaticMeshActor>> ChairChunks;\n"
        " void BreakChair(const FTransform& ChairXf,const FVector& EyeAtHit);\n"
        " void EndSlowMo();")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorPrologue.cpp'
s = open(p, encoding='utf-8').read()
s = sub(s, """ FallChairFrom=ChairBody.IsValid()?ChairBody->GetActorTransform():FTransform(FRotator(0,90,0),ChairSpot,FVector(.01f));
 FallFloorEye=ChairSpot+FVector(FallSide*30.f,-18.f,30.f);""",
""" FallChairFrom=ChairBody.IsValid()?ChairBody->GetActorTransform():FTransform(FRotator(0,90,0),ChairSpot,FVector(.01f));
 FallFloorEye=ChairSpot+FVector(FallSide*30.f,-18.f,30.f);
 // Stage 34: the fall starts from the rocking tilt and its speed, around the floor edge on the falling side.
 FallTheta0=FallTheta=FMath::Clamp(FMath::Abs(RockAngle),8.f,20.f);FallOmega=FMath::Clamp(FMath::Abs(RockVel)*.35f,10.f,40.f);HitTime=-1.f;
 FallPivot=FVector(ChairSpot.X+FallSide*21.f,ChairSpot.Y,ChairSpot.Z);
 for(auto& C:ChairChunks)if(C.IsValid())C->Destroy();ChairChunks.Reset();
 if(P->MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,P->MeleeHard,ChairSpot,.3f,.42f);   // the joints creak on two legs""")

a = s.index("void UDvorPrologue::TickBreakout(float Dt)")
b = s.index("bool UDvorPrologue::TryInteract()")
s = s[:a] + r'''void UDvorPrologue::EndSlowMo()
{
 if(!bSlowMo)return;bSlowMo=false;UGameplayStatics::SetGlobalTimeDilation(this,1.f);
}
void UDvorPrologue::BreakChair(const FTransform& ChairXf,const FVector& EyeAtHit)
{
 static const TCHAR* Names[]={TEXT("Back"),TEXT("Seat"),TEXT("LegBL"),TEXT("LegBR"),TEXT("LegFR"),TEXT("Rail")};
 FRandomStream Rs(int32(CaptiveTries*7+13));
 for(const TCHAR* N:Names)
 {
  const FString Path=FString::Printf(TEXT("/Game/Dvor2007/Prologue34/ChairChunks/SM_ChairChunk_%s.SM_ChairChunk_%s"),N,N);
  AStaticMeshActor* C=SpawnProp(*Path,ChairXf,true,TEXT("DvorChairChunk"));if(!C)continue;
  auto* M=C->GetStaticMeshComponent();
  // Pieces never fly into the face: away from the hero's head, along the floor, a little up, tumbling.
  const FVector Ctr=M->Bounds.Origin;
  FVector Away=(Ctr-EyeAtHit);Away.Z=0.f;Away=Away.GetSafeNormal();if(Away.IsNearlyZero())Away=FVector(FallSide,0,0);
  const bool Seat=FString(N)==TEXT("Seat");
  const float Speed=Seat?60.f:Rs.FRandRange(150.f,260.f);
  M->SetPhysicsLinearVelocity((Away+FVector(0,0,Seat?.15f:Rs.FRandRange(.25f,.6f))).GetSafeNormal()*Speed);
  M->SetPhysicsAngularVelocityInDegrees(FVector(Rs.FRandRange(-1.f,1.f),Rs.FRandRange(-1.f,1.f),Rs.FRandRange(-1.f,1.f))*Rs.FRandRange(180.f,420.f));
  M->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);   // debris never blocks the hero getting up
  ChairChunks.Add(C);
 }
 UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE chair_break chunks=%d"),ChairChunks.Num());
}
void UDvorPrologue::TickBreakout(float Dt)
{
 auto* P=Player.Get();if(!P||!P->Camera)return;const float Prev=SceneTime;SceneTime+=Dt;const float T=SceneTime;
 if(bSlowMo&&FPlatformTime::Seconds()>=SlowMoUntil)EndSlowMo();
 const FQuat Upright=FRotator(0,90,0).Quaternion();
 auto ChairQ=[&](float Theta){return FQuat(FVector::RightVector,FMath::DegreesToRadians(FallSide*Theta))*Upright;};
 // --- the fall: a short teeter on two legs, then gravity tips it over the floor edge (inverted pendulum) ---
 constexpr float Teeter=.3f;
 if(HitTime<0.f)
 {
  if(T<Teeter)FallOmega=FMath::Max(5.f,FallOmega-Dt*90.f);                                  // balancing on two legs
  else FallOmega+=Dt*705.f*FMath::Sin(FMath::DegreesToRadians(FMath::Max(FallTheta,4.f)));     // g/L ~ 12.3 1/s^2
  FallTheta=FMath::Min(88.f,FallTheta+FallOmega*Dt);
 }
 const float Rot=FallTheta-FallTheta0;
 const FQuat ArcQ(FVector::RightVector,FMath::DegreesToRadians(FallSide*Rot));
 // Chair: rotates about the pivot edge, the bottom stays on the floor.
 if(HitTime<0.f)for(auto* C:{ChairBody.Get(),ChairLeg.Get()})if(C)
 {
  const FQuat Q=ChairQ(FallTheta);
  FTransform X=OnFloor(ChairBody.IsValid()?ChairBody->GetStaticMeshComponent()->GetStaticMesh():C->GetStaticMeshComponent()->GetStaticMesh(),
                       FallPivot+ArcQ.RotateVector(FallChairFrom.GetLocation()-FallPivot),Q,ChairSpot.Z);
  C->SetActorTransform(X);
 }
 // Camera: the head travels on the same arc and rolls with the chair.
 FVector Eye=FallPivot+ArcQ.RotateVector(FallEyeFrom-FallPivot);
 FQuat Look=ArcQ*FallViewFrom;
 Eye.Z=FMath::Max(Eye.Z,ChairSpot.Z+20.f);
 if(HitTime<0.f&&FallTheta>=88.f)
 {
  HitTime=T;Flash=.25f;FallFloorEye=Eye;
  if(P->MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,P->MeleeHard,Eye,.9f,.62f);
  if(P->MeleeFlesh)UGameplayStatics::PlaySoundAtLocation(this,P->MeleeFlesh,Eye,.35f,.6f);
  const FTransform ChairXf=ChairBody.IsValid()?ChairBody->GetActorTransform():FTransform(ChairQ(88.f),ChairSpot,FVector(.01f));
  for(auto* C:{ChairBody.Get(),ChairLeg.Get()})if(C)C->SetActorHiddenInGame(true);
  BreakChair(ChairXf,Eye);
  if(ChairChunks.Num()==0)
  {   // fallback when the chunk meshes are missing: the old single broken chair
   const FVector ChairEnd=ChairSpot+FVector(FallSide*44.f,32.f,0);
   ChairBroken=SpawnProp(TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/chair_broken_no_leg/SM_chair_broken_no_leg.SM_chair_broken_no_leg"),FTransform(ChairQ(88.f),ChairEnd,FVector(.01f)),false,TEXT("DvorBrokenChair"));
   if(ChairBroken.IsValid())ChairBroken->SetActorTransform(OnFloor(ChairBroken->GetStaticMeshComponent()->GetStaticMesh(),ChairEnd,ChairQ(88.f),ChairSpot.Z));
  }
  // The detached leg lands in arm's reach. It uses exactly the held model's pivot and orientation.
  const FQuat MeshQ=FloorGripQ*FRotator(-90,0,0).Quaternion();
  LegPickup=SpawnProp(TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/weapon_chair_leg/SM_weapon_chair_leg.SM_weapon_chair_leg"),
   FTransform(MeshQ,FloorGrip-FloorGripQ.RotateVector(FVector(9,0,0)),FVector(.01f)),false,TEXT("DvorChairLegPickup"));
  if(LegPickup.IsValid())
  {
   UStaticMesh* M=LegPickup->GetStaticMeshComponent()->GetStaticMesh();
   const float Bottom=M->GetBoundingBox().TransformBy(LegPickup->GetActorTransform()).Min.Z;
   const FVector Adjust(0,0,ChairSpot.Z+.5f-Bottom);FloorGrip+=Adjust;
   LegPickup->AddActorWorldOffset(Adjust,false,nullptr,ETeleportType::TeleportPhysics);
  }
  UGameplayStatics::SetGlobalTimeDilation(this,.3f);bSlowMo=true;SlowMoUntil=FPlatformTime::Seconds()+.32;
  UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE floor_contact t=%.3f leg=%d chunks=%d"),T,LegPickup.IsValid(),ChairChunks.Num());
 }
 TickPuppets(Dt);
 // QA on the biggest piece (the seat) or the fallback chair.
 {
  AStaticMeshActor* Q=ChairBroken.Get();
  for(auto& C:ChairChunks)if(C.IsValid()&&C->ActorHasTag(TEXT("DvorChairChunk"))&&C->GetStaticMeshComponent()->GetStaticMesh()&&C->GetStaticMeshComponent()->GetStaticMesh()->GetName().EndsWith(TEXT("Seat")))Q=C.Get();
  if(Q){const FBox B=Q->GetComponentsBoundingBox();ChairFloorError=FMath::Max(ChairFloorError,FMath::Max(0.f,float(ChairSpot.Z-B.Min.Z)));ChairTravel=FMath::Max(ChairTravel,float(FVector::Dist2D(B.GetCenter(),ChairSpot)));}
 }
 // Later beats are timed from the real impact.
 const float H=HitTime>=0.f?HitTime:1e6f;
 const float ReachStart=H+.43f,GripT=H+1.18f,RiseS=H+1.88f,RiseE=H+3.43f,CtrlT=H+3.78f;
 FRotator FloorLook=(FloorGrip-FallFloorEye).Rotation();FloorLook.Roll=FallSide*8.f;
 if(HitTime>=0.f)
 {
  const float S=T-H;
  Eye=FallFloorEye;
  // Bounce, shake and a ringing blink; then the gaze settles on the leg.
  const float Shake=FMath::Exp(-S*7.f);
  Eye+=FVector(FMath::Sin(S*61.f),FMath::Sin(S*47.f+1.f),FMath::Sin(S*53.f+2.f))*2.2f*Shake;
  const FQuat ImpactQ=Look*FQuat(FVector::ForwardVector,FMath::DegreesToRadians(FallSide*6.f*Shake*FMath::Sin(S*30.f)));
  Look=FQuat::Slerp(ImpactQ,FloorLook.Quaternion(),Ease(S/.55f));
  if(T>RiseS)
  {
   const float A=Ease((T-RiseS)/(RiseE-RiseS));
   Eye=FMath::Lerp(FallFloorEye,StandingEye,A);
   FRotator Stand(-6,ChairFacing,0);Stand.Roll=-FallSide*5.f*Bump(T,RiseS+.9f,RiseE+.25f);   // a stumble while getting up
   Look=FQuat::Slerp(FloorLook.Quaternion(),Stand.Quaternion(),A);
  }
 }
 LowestFallEye=FMath::Min(LowestFallEye,float(Eye.Z-ChairSpot.Z));
 P->Camera->ClearAdditiveOffset();P->Camera->SetWorldLocationAndRotation(Eye,Look);
 Black=HitTime>=0.f?.22f*Bump(T,H,H+.25f):0.f;
 const FTransform Cam(Look,Eye);
 FVector GripCam=Cam.InverseTransformPosition(FloorGrip);
 FQuat GripQ=Cam.InverseTransformRotation(FloorGripQ);
 const FVector FloorWrist(-1,7,0),HeldWrist(-1,2.6f,-1.6f);
 FVector RH=GripCam+GripQ.RotateVector(FloorWrist);
 const float Reach=Ease((T-ReachStart)/(GripT-ReachStart));
 RH=FMath::Lerp(FVector(23,17,-26),RH,Reach);
 const float Lift=Ease((T-GripT)/.65f);
 const float Rise=Ease((T-RiseS)/(RiseE-RiseS));
 if(T>=GripT)
 {
  if(!bLegGripped)
  {
   bLegGripped=true;++AutoLegPickups;
   if(P->Hands)PickupHandError=P->Hands->StoryHandTargetError;
   if(P->MeleeKit){P->MeleeKit->Give(EDvorKitWeapon::Knife,false);P->MeleeKit->Give(EDvorKitWeapon::ChairLeg,true);}
   if(LegPickup.IsValid())LegPickup->Destroy();LegPickup.Reset();
   UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE auto_grip t=%.3f hand_error=%.2f wrist=%s target=%s"),T,PickupHandError,
    P->Hands?*P->Hands->GetBoneWorld(TEXT("hand_r")).ToCompactString():TEXT("none"),*Cam.TransformPosition(RH).ToCompactString());
  }
  const FVector RaisedGrip=FloorGrip+FVector(0,0,22)-FRotator(0,ChairFacing,0).RotateVector(FVector(10,0,0));
  GripCam=Cam.InverseTransformPosition(FMath::Lerp(FloorGrip,RaisedGrip,Lift));
  GripCam=FMath::Lerp(GripCam,FVector(39,18,-17),Rise);
  GripQ=Cam.InverseTransformRotation(FQuat::Slerp(FloorGripQ,FRotator(65,ChairFacing+10,-14).Quaternion(),Lift));
  GripQ=FQuat::Slerp(GripQ,FRotator(55,4,-14).Quaternion(),Rise);
  if(P->MeleeKit)P->MeleeKit->SetCinematicGrip(GripCam,GripQ.Rotator());
  RH=GripCam+GripQ.RotateVector(FMath::Lerp(FloorWrist,HeldWrist,Lift));
 }
 const FVector Brace=Cam.InverseTransformPosition(FallFloorEye+FRotator(0,ChairFacing,0).RotateVector(FVector(24,-24,0))+FVector(0,0,-23));
 const FVector LH=FMath::Lerp(Brace,FVector(31,-19,-17),Rise);
 const FQuat PalmDown=FRotator(-18,0,75).Quaternion(),Guard=FRotator(80,0,0).Quaternion();
 const float GripCurl=FMath::Lerp(.15f,.65f,Ease((T-(GripT-.25f))/.25f));
 if(P->Hands)P->Hands->SetStoryPose(RH,GripQ,LH,FQuat::Slerp(PalmDown,Guard,Rise),FMath::Lerp(GripCurl,1.18f,Lift),FMath::Lerp(.12f,1.25f,Rise),
  HitTime>=0.f?Ease((T-H-.11f)/.3f):0.f,HitTime>=0.f?Ease((T-H-.13f)/.55f)*(1.f-Rise):0.f);
 if(T>=CtrlT)
 {
  EndSlowMo();
  bControlBack=true;Black=Flash=0;
  if(auto* C=PC())C->SetControlRotation(FRotator(-6,ChairFacing,0));
  P->Camera->SetRelativeLocationAndRotation(FVector(0,0,P->EyeHeight),FRotator::ZeroRotator);P->Camera->bUsePawnControlRotation=true;
  if(P->Hands)P->Hands->ClearStoryPose();
  for(auto* A:{Syringe.Get(),Vial.Get()})if(A)A->Destroy();Syringe.Reset();Vial.Reset();
  P->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
  SetStage(EDvorPrologue::Fight,TEXT("Отбиться"));SpawnFighters();bFightAlerted=true;SceneTime=0;
  Say(TEXT("Лис"),TEXT("Держите его!"),1.8f);
  P->ShowHint(TEXT("ЛКМ — удар  ·  ПКМ — с размаху  ·  Q — пинок  ·  2 — нож"),7.f);
  UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE handoff armed=%d pickups=%d drift=%.2f floor_error=%.2f chair_travel=%.1f eye_min=%.1f"),P->MeleeKit&&P->MeleeKit->HasLeg(),AutoLegPickups,CaptorDrift,ChairFloorError,ChairTravel,LowestFallEye);
 }
}
''' + s[b:]

# captors flinch back at the crash (paws up, half a step back) - inside TickPuppets
s = sub(s, """  const FVector F=A->GetActorRightVector(),R=FVector::CrossProduct(FVector::UpVector,F);
  // Slow breathing and a little weight shift: never a twitch.""",
"""  const FVector F=A->GetActorRightVector(),R=FVector::CrossProduct(FVector::UpVector,F);
  // Stage 34: the crash startles everyone: half a step back, paws up for a moment.
  const float Startle=(Stage==EDvorPrologue::Breakout&&HitTime>=0.f)?Ease((T-HitTime)/.35f):0.f;
  const float PawsUp=(Stage==EDvorPrologue::Breakout&&HitTime>=0.f)?Bump(T,HitTime,HitTime+1.3f):0.f;
  if(Startle>0.f&&!Raccoon){A->SetActorLocation(Pp.Stand-F*14.f*Startle);Base=A->GetActorLocation();}
  // Slow breathing and a little weight shift: never a twitch.""")
s = sub(s, """  if(!Pp.bSm){Pp.SmL=LH;Pp.SmR=RH;Pp.SmLook=Look;Pp.bSm=true;}""",
"""  if(PawsUp>0.f){LH+=FVector(0,0,22.f*PawsUp)+F*8.f*PawsUp;RH+=FVector(0,0,22.f*PawsUp)+F*8.f*PawsUp;Look=FallFloorEye;}
  if(!Pp.bSm){Pp.SmL=LH;Pp.SmR=RH;Pp.SmLook=Look;Pp.bSm=true;}""")
# never leave the game in slow motion
s = sub(s, """ RockBufDir=RockBufT=0.f;RockCueDir=RockCueGlow=RockPushFlash=RockPushQuality=0.f;ClearCaptiveFocus();""",
""" RockBufDir=RockBufT=0.f;RockCueDir=RockCueGlow=RockPushFlash=RockPushQuality=0.f;ClearCaptiveFocus();EndSlowMo();HitTime=-1.f;
 for(auto& C:ChairChunks)if(C.IsValid())C->Destroy();ChairChunks.Reset();""")
open(p, 'w', encoding='utf-8').write(s)
print('patched')
