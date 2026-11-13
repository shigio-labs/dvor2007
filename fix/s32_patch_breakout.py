from pathlib import Path
p=Path(r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorPrologue.cpp')
s=p.read_text(encoding='utf-8-sig')
start=s.index('void UDvorPrologue::StartBreakout()')
end=s.index('FVector UDvorPrologue::FreeFloorNear',start)
s=s[:start]+r'''void UDvorPrologue::StartBreakout()
{
 auto* P=Player.Get();if(!P||bTipped)return;
 bTipped=true;FallSide=RockAngle>=0?1.f:-1.f;SceneTime=0;bControlBack=false;bFightSpawned=false;bFightAlerted=false;bLegGripped=false;
 StoryPrompt.Empty();DangerMeter=RockMeter=0;Pending.Empty();LineLeft=0;
 P->CancelStrike();P->GetCharacterMovement()->StopMovementImmediately();P->GetCharacterMovement()->DisableMovement();
 // Capture the rendered view, including the last rocking offset: no snap when the cutscene takes over.
 FMinimalViewInfo View;P->Camera->GetCameraView(0.f,View);
 FallEyeFrom=View.Location;FallViewFrom=View.Rotation.Quaternion();
 P->Camera->bUsePawnControlRotation=false;P->Camera->ClearAdditiveOffset();
 P->Camera->SetWorldLocationAndRotation(FallEyeFrom,FallViewFrom);
 FallChairFrom=ChairBody.IsValid()?ChairBody->GetActorTransform():FTransform(FRotator(0,90,0),ChairSpot,FVector(.01f));
 FallFloorEye=ChairSpot+FVector(FallSide*30.f,-18.f,30.f);
 StandingEye=P->GetActorLocation()+FVector(0,0,P->EyeHeight);
 FloorGrip=ChairSpot+FVector(FallSide*38.f,-64.f,5.f);
 FloorGripQ=FRotator(0,ChairFacing+FallSide*25.f,FallSide*8.f).Quaternion();
 SetStage(EDvorPrologue::Breakout,TEXT(""));
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY breakout side=%.0f tries=%d"),FallSide,CaptiveTries);
}
void UDvorPrologue::TickBreakout(float Dt)
{
 auto* P=Player.Get();if(!P||!P->Camera)return;const float Prev=SceneTime;SceneTime+=Dt;const float T=SceneTime;
 const FQuat Fallen=FQuat(FVector::RightVector,FMath::DegreesToRadians(FallSide*88.f))*FRotator(0,90,0).Quaternion();
 const FVector ChairEnd=ChairSpot+FVector(FallSide*44.f,32.f,0);
 if(T<FallHit)
 {
  const float A=Ease(T/FallHit);
  const FQuat Q=FQuat::Slerp(FallChairFrom.GetRotation(),Fallen,A);
  for(auto* C:{ChairBody.Get(),ChairLeg.Get()})if(C)
  {
   FTransform X=OnFloor(C->GetStaticMeshComponent()->GetStaticMesh(),ChairEnd,Q,ChairSpot.Z);
   // Both intact pieces share an origin, so only the body determines the floor contact.
   if(ChairBody.IsValid())X=OnFloor(ChairBody->GetStaticMeshComponent()->GetStaticMesh(),ChairEnd,Q,ChairSpot.Z);
   X.SetLocation(FMath::Lerp(FallChairFrom.GetLocation(),X.GetLocation(),A));C->SetActorTransform(X);
  }
 }
 if(T>=FallHit&&Prev<FallHit)
 {
  Flash=.22f;
  if(P->MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,P->MeleeHard,ChairEnd,.8f,.7f);
  if(P->MeleeFlesh)UGameplayStatics::PlaySoundAtLocation(this,P->MeleeFlesh,ChairSpot,.3f,.65f);
  for(auto* C:{ChairBody.Get(),ChairLeg.Get()})if(C)C->SetActorHiddenInGame(true);
  ChairBroken=SpawnProp(TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/chair_broken_no_leg/SM_chair_broken_no_leg.SM_chair_broken_no_leg"),
   FTransform(Fallen,ChairEnd,FVector(.01f)),false,TEXT("DvorBrokenChair"));
  if(ChairBroken.IsValid())ChairBroken->SetActorTransform(OnFloor(ChairBroken->GetStaticMeshComponent()->GetStaticMesh(),ChairEnd,Fallen,ChairSpot.Z));
  // The detached leg lands in arm's reach. It uses exactly the held model's pivot and orientation.
  const FQuat MeshQ=FloorGripQ*FRotator(-90,0,0).Quaternion();
  LegPickup=SpawnProp(TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/weapon_chair_leg/SM_weapon_chair_leg.SM_weapon_chair_leg"),
   FTransform(MeshQ,FloorGrip-FloorGripQ.RotateVector(FVector(9,0,0)),FVector(.01f)),false,TEXT("DvorChairLegPickup"));
  if(LegPickup.IsValid())
  {
   auto* M=LegPickup->GetStaticMeshComponent()->GetStaticMesh();
   const float Bottom=M->GetBoundingBox().TransformBy(LegPickup->GetActorTransform()).Min.Z;
   const FVector Adjust(0,0,ChairSpot.Z+.5f-Bottom);FloorGrip+=Adjust;
   LegPickup->AddActorWorldOffset(Adjust,false,nullptr,ETeleportType::TeleportPhysics);
  }
  UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE floor_contact t=%.3f leg=%d chair=%d"),T,LegPickup.IsValid(),ChairBroken.IsValid());
 }
 TickPuppets(Dt);
 if(ChairBroken.IsValid())
 {
  const FBox B=ChairBroken->GetStaticMeshComponent()->GetStaticMesh()->GetBoundingBox().TransformBy(ChairBroken->GetActorTransform());
  ChairFloorError=FMath::Max(ChairFloorError,FMath::Abs(float(B.Min.Z-ChairSpot.Z)));
  ChairTravel=FMath::Max(ChairTravel,float(FVector::Dist2D(B.GetCenter(),ChairSpot)));
 }
 // Fall -> settle at floor level -> look at the leg -> rise. No teleport, rigid-body impulse or hidden get-up.
 FRotator FloorLook=(FloorGrip-FallFloorEye).Rotation();FloorLook.Roll=FallSide*8.f;
 FRotator ImpactLook=FloorLook;ImpactLook.Roll=FallSide*62.f;ImpactLook.Pitch=-10.f;
 FVector Eye=FallFloorEye;FQuat Look=FloorLook.Quaternion();
 if(T<FallHit){const float A=Ease(T/FallHit);Eye=FMath::Lerp(FallEyeFrom,FallFloorEye,A);Look=FQuat::Slerp(FallViewFrom,ImpactLook.Quaternion(),A);}
 else if(T<1.25f){const float A=Ease((T-FallHit)/(1.25f-FallHit));Look=FQuat::Slerp(ImpactLook.Quaternion(),FloorLook.Quaternion(),A);Eye.Z+=FMath::Sin((T-FallHit)*24.f)*2.f*(1.f-A);}
 else if(T>RiseStart)
 {
  const float A=Ease((T-RiseStart)/(RiseEnd-RiseStart));
  Eye=FMath::Lerp(FallFloorEye,StandingEye,A);
  Look=FQuat::Slerp(FloorLook.Quaternion(),FRotator(-6,ChairFacing,0).Quaternion(),A);
 }
 LowestFallEye=FMath::Min(LowestFallEye,float(Eye.Z-ChairSpot.Z));
 P->Camera->ClearAdditiveOffset();P->Camera->SetWorldLocationAndRotation(Eye,Look);
 // A short impact blink leaves the fall and pickup visible.
 Black=.18f*Bump(T,FallHit,FallHit+.22f);
 const FTransform Cam(Look,Eye);
 FVector GripCam=Cam.InverseTransformPosition(FloorGrip);
 FQuat GripQ=Cam.InverseTransformRotation(FloorGripQ);
 FVector RH=GripCam+GripQ.RotateVector(FVector(-1,2.6f,-1.6f));
 const float Reach=Ease((T-1.15f)/(GripTime-1.15f));
 RH=FMath::Lerp(FVector(23,17,-26),RH,Reach);
 const float Lift=Ease((T-GripTime)/.65f);
 if(T>=GripTime)
 {
  if(!bLegGripped)
  {
   bLegGripped=true;++AutoLegPickups;
   if(P->Hands)PickupHandError=FVector::Dist(P->Hands->GetBoneWorld(TEXT("hand_r")),Cam.TransformPosition(RH));
   if(P->MeleeKit){P->MeleeKit->Give(EDvorKitWeapon::Knife,false);P->MeleeKit->Give(EDvorKitWeapon::ChairLeg,true);}
   if(LegPickup.IsValid())LegPickup->Destroy();LegPickup.Reset();
   UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE auto_grip t=%.3f hand_error=%.2f"),T,PickupHandError);
  }
  GripCam=FMath::Lerp(GripCam,FVector(39,18,-17),Lift);
  GripQ=FQuat::Slerp(GripQ,FRotator(55,4,-14).Quaternion(),Lift);
  if(P->MeleeKit)P->MeleeKit->SetCinematicGrip(GripCam,GripQ.Rotator());
  RH=GripCam+GripQ.RotateVector(FVector(-1,2.6f,-1.6f));
 }
 const float Rise=Ease((T-RiseStart)/(RiseEnd-RiseStart));
 const FVector LH=FMath::Lerp(FVector(26,-20,-27),FVector(31,-19,-17),Rise);
 // Palm on the floor, fingers close around the shaft, then the free hand comes up into a guard.
 const FQuat PalmDown=FRotator(-18,0,-75).Quaternion(),Guard=FRotator(80,0,0).Quaternion();
 if(P->Hands)P->Hands->SetStoryPose(RH,GripQ,LH,FQuat::Slerp(PalmDown,Guard,Rise),FMath::Lerp(.15f,1.18f,Ease((T-1.65f)/.25f)),FMath::Lerp(.12f,1.25f,Rise),Ease((T-.83f)/.3f));
 if(T>=ControlTime)
 {
  // AI is enabled only when the player is standing and already armed. The cutscene never fights on their behalf.
  bControlBack=true;Black=Flash=0;
  if(auto* C=PC())C->SetControlRotation(FRotator(-6,ChairFacing,0));
  P->Camera->SetRelativeLocationAndRotation(FVector(0,0,P->EyeHeight),FRotator::ZeroRotator);P->Camera->bUsePawnControlRotation=true;
  if(P->Hands)P->Hands->ClearStoryPose();
  for(auto* A:{Syringe.Get(),Vial.Get()})if(A)A->Destroy();Syringe.Reset();Vial.Reset();
  P->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
  SetStage(EDvorPrologue::Fight,TEXT("Отбиться"));SpawnFighters();bFightAlerted=true;SceneTime=0;
  Say(TEXT("Енот"),TEXT("Держите его!"),1.8f);
  P->ShowHint(TEXT("ЛКМ — удар  ·  ПКМ — с размаху  ·  Q — пинок  ·  2 — нож"),7.f);
  UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE handoff armed=%d pickups=%d drift=%.2f floor_error=%.2f chair_travel=%.1f eye_min=%.1f"),P->MeleeKit&&P->MeleeKit->HasLeg(),AutoLegPickups,CaptorDrift,ChairFloorError,ChairTravel,LowestFallEye);
 }
}
bool UDvorPrologue::TryInteract()
{
 // Captivity uses A/D, and the cinematic pickup is automatic. E cannot skip it or start AI early.
 return false;
}
''' +s[end:]
# Breakout now drives the real camera component, so the hands and the rendered view have the same transform.
start=s.index(' if(Stage==EDvorPrologue::Breakout&&!bControlBack)',s.index('bool UDvorPrologue::GetCameraOffset'))
end=s.index('\n return false;',start)
s=s[:start]+s[end:]
s=s.replace('const FVector Want=ChairSpot+(A->GetActorLocation()-ChairSpot).GetClampedToMaxSize2D(190.f);','const FVector Want=Pp.Stand;')
p.write_text(s,encoding='utf-8')
print('Replaced breakout, automatic pickup and camera handoff.')
