# Stage 35: "active shooter" feel pass (design borrowed from a modern arena-shooter prototype the author liked, re-implemented here).
#  movement: slide on Ctrl while sprinting (speed kept and boosted, steerable, tackles furries, jump cancels it),
#            the view widens on a sprint and in a slide, a slight roll into a strafe;
#  rifle:    no shot for 0.19 s after a sprint (the rifle is carried low while running), the first shot of a burst kicks harder,
#            an instant camera punch per shot on top of the climbing recoil, a small shake, damage falls off with range,
#            brass casings fly out and bounce, a kill marker.
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)

p = SRC + 'DvorCharacter.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """ // Stage 35 gunplay""", """ // Stage 35 movement feel: slide, sprint field of view, strafe roll
 bool bSliding=false,bSlideHint=false;
 float SlideT=0.f,SlideSpeed=0.f,SlideCool=0.f,SlideDrop=0.f,FovWide=0.f,StrafeRoll=0.f,SprintRunT=0.f,SinceSprintT=10.f,SprintCarryW=0.f;
 FVector SlideDir=FVector::ForwardVector;
 int32 Slides=0,SlideTackles=0;
 TArray<TWeakObjectPtr<class ADvorEnemy>> SlideHit;
 void TickMoveFeel(float Dt);
 void EndSlide();
 bool IsSliding() const { return bSliding; }
 // rifle feel
 float GunPunch=0.f,GunShake=0.f,KillMarkerTime=0.f;
 struct FCasing { FVector P=FVector::ZeroVector,V=FVector::ZeroVector,Spin=FVector::ZeroVector; FQuat Q=FQuat::Identity; float Age=-1.f,FloorZ=0.f; bool bBounced=false; };
 TArray<FCasing> CasingState;
 UPROPERTY(Transient) TArray<TObjectPtr<class UStaticMeshComponent>> Casings;
 int32 CasingsOut=0;
 // Stage 35 gunplay""")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorCharacter.cpp'; s = open(p, encoding='utf-8').read()
# casing pool
s = sub(s, """  for(int32 I=0;I<8;++I)Tracers.Add(Make(Cyl));
  TracerState.SetNum(8);""", """  for(int32 I=0;I<8;++I)Tracers.Add(Make(Cyl));
  TracerState.SetNum(8);
  {
   // brass
   UMaterialInstanceDynamic* Brass=nullptr;
   if(auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_Chrome.MI_Col_Chrome")))
   {Brass=UMaterialInstanceDynamic::Create(Base,this);Brass->SetVectorParameterValue(TEXT("Tint"),FLinearColor(.78f,.56f,.2f));}
   for(int32 I=0;I<12;++I){auto* C=Make(Cyl);if(Brass)C->SetMaterial(0,Brass);Casings.Add(C);}
   CasingState.SetNum(12);
  }""")
# tick hook
s = sub(s, """	TickCombat(DeltaSeconds);
 TickPresentation(DeltaSeconds);""", """	TickCombat(DeltaSeconds);
 TickMoveFeel(DeltaSeconds);
 TickPresentation(DeltaSeconds);""")
# rifle: sprint-out, falloff, first shot, punch, shake, casing, kill marker
s = sub(s, """ if(Ammo<=0)
 {
  // dry: the bolt clicks and the magazine goes out by itself""", """ // out of a sprint the rifle needs a moment to come up; pulling the trigger ends the sprint
 if(bSprinting&&GetVelocity().Size2D()>450.f){bSprinting=false;ApplySpeed();}
 if(SinceSprintT<.19f)return;
 if(Ammo<=0)
 {
  // dry: the bolt clicks and the magazine goes out by itself""")
s = sub(s, """   // the capsule is 180 cm tall: the top 38 cm is the head
   const bool Head=H.ImpactPoint.Z>E->GetActorLocation().Z+52.f;
   const bool WasUp=!E->IsDown();
   UGameplayStatics::ApplyPointDamage(E,Head?90.f:34.f,Dir,H,Controller,this,nullptr);
   ++GunHits;HitMarkerTime=.15f;if(Head){++Headshots;HeadMarkerTime=.25f;}
   if(WasUp&&E->IsDown())++GunKills;""", """   // the capsule is 180 cm tall: the top 38 cm is the head
   const bool Head=H.ImpactPoint.Z>E->GetActorLocation().Z+52.f;
   const bool WasUp=!E->IsDown();
   // 34 up to 20 m, falling to 24 at 46 m; the head multiplies it
   const float Body=FMath::GetMappedRangeValueClamped(FVector2D(2000.f,4600.f),FVector2D(34.f,24.f),float(H.Distance));
   UGameplayStatics::ApplyPointDamage(E,Body*(Head?2.65f:1.f),Dir,H,Controller,this,nullptr);
   ++GunHits;HitMarkerTime=.15f;if(Head){++Headshots;HeadMarkerTime=.25f;}
   if(WasUp&&E->IsDown()){++GunKills;KillMarkerTime=.4f;if(MeleeHard)UGameplayStatics::PlaySound2D(this,MeleeHard,.3f,1.5f);}""")
s = sub(s, """  const float Up=(bAds?.40f:.60f)*(1.f+.35f*FMath::Min(GunBloom,2.5f)),Side=FMath::FRandRange(-.30f,.30f)*(bAds?.6f:1.f);""",
"""  const float First=GunBloom<.05f?1.3f:1.f;   // the first round of a burst kicks hardest
  const float Up=(bAds?.40f:.60f)*(1.f+.35f*FMath::Min(GunBloom,2.5f))*First,Side=FMath::FRandRange(-.30f,.30f)*(bAds?.6f:1.f);""")
s = sub(s, """ GunBloom=FMath::Min(3.f,GunBloom+.36f);
 if(GunSound)""", """ GunBloom=FMath::Min(3.f,GunBloom+.36f);
 GunPunch+=bAds?.42f:.6f;GunShake=FMath::Min(1.f,GunShake+.13f);
 // brass out of the port
 for(int32 I=0;I<CasingState.Num();++I)if(CasingState[I].Age<0.f)
 {
  FCasing& Cs=CasingState[I];const FTransform Cam=Camera->GetComponentTransform();
  Cs.P=WeaponView?WeaponView->GetComponentTransform().TransformPosition(FVector(14.f,5.f,7.f)):S;
  Cs.V=GetVelocity()+Cam.TransformVectorNoScale(FVector(FMath::FRandRange(-70.f,-10.f),FMath::FRandRange(150.f,230.f),FMath::FRandRange(120.f,200.f)));
  Cs.Spin=FMath::VRand()*FMath::FRandRange(600.f,1400.f);Cs.Q=Cam.GetRotation();Cs.Age=0.f;Cs.bBounced=false;
  Cs.FloorZ=GetActorLocation().Z-GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+1.f;++CasingsOut;break;
 }
 if(GunSound)""")
# hip spread retune
s = sub(s, """ const float S=(bAds?.10f:.55f)+GunBloom*(bAds?.20f:.48f)+Move*(bAds?.35f:.9f)+(Air?1.6f:0.f);
 return S*SpreadMul();""", """ const float S=(bAds?.08f:.9f)+GunBloom*(bAds?.18f:.6f)+Move*(bAds?.3f:1.f)+(Air?1.6f:0.f)-(bSliding&&!bAds?.25f:0.f);
 return FMath::Max(.05f,S)*SpreadMul();""")
# presentation: FOV wide, punch, shake, sprint carry, casings, markers
s = sub(s, """ if(!IsInCar())Camera->SetFieldOfView(FMath::Lerp(90.f,66.f,FMath::InterpEaseInOut(0.f,1.f,AdsW,2.f))-(MeleeKit?MeleeKit->FovZoom:0.f));""",
""" if(!IsInCar())Camera->SetFieldOfView(FMath::Lerp(90.f+FovWide,66.f,FMath::InterpEaseInOut(0.f,1.f,AdsW,2.f))-(MeleeKit?MeleeKit->FovZoom:0.f));
 KillMarkerTime=FMath::Max(0.f,KillMarkerTime-Dt);
 GunPunch=FMath::FInterpTo(GunPunch,0.f,Dt,11.f);GunShake=FMath::Max(0.f,GunShake-Dt*1.7f);
 if(Active)
 {
  // the punch of each shot, a little shake squared, and the lean into a strafe
  const float Tm=GetWorld()->GetTimeSeconds()*37.f,E2=GunShake*GunShake;
  Camera->AddAdditiveOffset(FTransform(FRotator(GunPunch+(FMath::Sin(Tm*1.7f+2.f)+FMath::Sin(Tm*3.1f))*.7f*E2,(FMath::Sin(Tm*1.3f)+FMath::Sin(Tm*2.7f))*.7f*E2,StrafeRoll+FMath::Sin(Tm*2.1f+1.f)*1.1f*E2)),0.f);
 }
 SprintCarryW=FMath::FInterpTo(SprintCarryW,(Show&&bSprinting&&GetVelocity().Size2D()>450.f&&!bSliding)?1.f:0.f,Dt,10.f);
 for(int32 I=0;I<CasingState.Num()&&I<Casings.Num();++I)
 {
  FCasing& Cs=CasingState[I];UStaticMeshComponent* C=Casings[I];
  if(Cs.Age<0.f){if(C->IsVisible())C->SetVisibility(false);continue;}
  Cs.Age+=Dt;Cs.V.Z-=980.f*Dt;Cs.P+=Cs.V*Dt;
  Cs.Q=(FQuat(Cs.Spin.GetSafeNormal(),FMath::DegreesToRadians(Cs.Spin.Size()*Dt))*Cs.Q).GetNormalized();
  if(Cs.P.Z<Cs.FloorZ)
  {
   Cs.P.Z=Cs.FloorZ;
   if(!Cs.bBounced){Cs.bBounced=true;Cs.V=FVector(Cs.V.X*.45f,Cs.V.Y*.45f,-Cs.V.Z*.32f);Cs.Spin*=.5f;if(MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,MeleeHard,Cs.P,.07f,FMath::FRandRange(3.2f,4.f));}
   else{Cs.V=FVector::ZeroVector;Cs.Spin=FVector::ZeroVector;}
  }
  if(Cs.Age>3.f){Cs.Age=-1.f;C->SetVisibility(false);continue;}
  C->SetWorldTransform(FTransform(Cs.Q,Cs.P,FVector(.011f,.011f,.03f)));C->SetVisibility(true);
 }""")
s = sub(s, """ const FVector GunL=FMath::Lerp(HipL,AdsL,AdsW)+FVector(-Recoil*(4.f-2.2f*AdsW),GunSway.X*.22f*SwayK+FMath::Sin(GunBob)*.55f*BobK,-Lower*18.f-GunSway.Y*.18f*SwayK-FMath::Abs(FMath::Cos(GunBob))*.5f*BobK);
 const FRotator GunR(Recoil*(4.f-2.5f*AdsW)-Lower*20.f+GunSway.Y*SwayK,GunSway.X*SwayK,GunSway.X*.5f*SwayK);""",
""" // on a sprint the rifle is carried low and across the body
 const FVector GunL=FMath::Lerp(HipL,AdsL,AdsW)+FVector(-Recoil*(4.f-2.2f*AdsW),GunSway.X*.22f*SwayK+FMath::Sin(GunBob)*.55f*BobK,-Lower*18.f-GunSway.Y*.18f*SwayK-FMath::Abs(FMath::Cos(GunBob))*.5f*BobK)+FVector(-5.f,-4.f,-7.f)*SprintCarryW;
 const FRotator GunR(Recoil*(4.f-2.5f*AdsW)-Lower*20.f+GunSway.Y*SwayK-16.f*SprintCarryW,GunSway.X*SwayK-28.f*SprintCarryW,GunSway.X*.5f*SwayK+10.f*SprintCarryW);""")
s += r"""
// ---------------------------------------------------------------- stage 35: movement feel
void ADvorCharacter::EndSlide()
{
 if(!bSliding)return;
 bSliding=false;SlideCool=.4f;
 GetCharacterMovement()->MaxAcceleration=4200.f;GetCharacterMovement()->BrakingDecelerationWalking=3800.f;GetCharacterMovement()->GroundFriction=9.f;
 ApplySpeed();
}

void ADvorCharacter::TickMoveFeel(float Dt)
{
 APlayerController* PC=Cast<APlayerController>(Controller);
 auto* Mv=GetCharacterMovement();
 const float Speed=GetVelocity().Size2D();
 const bool Ground=Mv->IsMovingOnGround();
 const bool Free=PC&&CombatHealth>0&&!IsLying()&&!IsInCar()&&!IsInSeat()&&!IsParkouring()&&!(Prologue&&(Prologue->Peaceful()||Prologue->MoveLocked()))&&!(MeleeKit&&MeleeKit->IsFinishing());
 const bool Running=bSprinting&&Speed>450.f&&Ground;
 SinceSprintT=Running?0.f:SinceSprintT+Dt;
 SprintRunT=Running?SprintRunT+Dt:0.f;
 SlideCool=FMath::Max(0.f,SlideCool-Dt);
 if(!bSlideHint&&SprintRunT>1.2f&&Free){bSlideHint=true;ShowHint(TEXT("Ctrl на бегу — подкат: сбивает пушистых с ног"),3.5f);}
 // ---- slide ----
 if(!bSliding&&Free&&Running&&Speed>480.f&&SlideCool<=0.f&&PC->WasInputKeyJustPressed(EKeys::LeftControl)&&CombatStamina>=8.f)
 {
  bSliding=true;SlideT=0.f;++Slides;SlideHit.Reset();
  SlideDir=GetVelocity().GetSafeNormal2D();SlideSpeed=FMath::Clamp(Speed*1.3f,860.f,1100.f);
  CombatStamina=FMath::Max(0.f,CombatStamina-10.f);StaminaDelay=.5f;
  Mv->MaxAcceleration=0.f;Mv->BrakingDecelerationWalking=0.f;Mv->GroundFriction=0.f;Mv->MaxWalkSpeed=1200.f;
  if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("slide"));
  if(MeleeSwing)UGameplayStatics::PlaySoundAtLocation(this,MeleeSwing,GetActorLocation(),.5f,.55f);
  ImpactFeedback=FMath::Max(ImpactFeedback,.5f);
  UE_LOG(LogTemp,Display,TEXT("DVOR_MOVE slide start speed=%.0f -> %.0f"),Speed,SlideSpeed);
 }
 if(bSliding)
 {
  SlideT+=Dt;
  SlideSpeed=FMath::Max(0.f,SlideSpeed*FMath::Exp(-.75f*Dt)-(120.f+320.f*SlideT)*Dt);
  // steer a little toward where the hero looks
  if(PC){const FVector Want=FRotator(0,PC->GetControlRotation().Yaw,0).Vector();const float A=FMath::FindDeltaAngleDegrees(SlideDir.Rotation().Yaw,Want.Rotation().Yaw);
   SlideDir=FRotator(0,SlideDir.Rotation().Yaw+FMath::Clamp(A,-80.f*Dt,80.f*Dt),0).Vector();}
  const float Vz=Mv->Velocity.Z;Mv->Velocity=SlideDir*SlideSpeed;Mv->Velocity.Z=Vz;
  // tackle: everybody in the way goes flying (the kick rules decide: wall, railing, floor)
  for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
  {
   ADvorEnemy* E=*It;if(!E||E->IsDown()||E->IsHidden()||SlideHit.Contains(E))continue;
   const FVector To=E->GetActorLocation()-GetActorLocation();
   if(To.Size2D()>105.f||FMath::Abs(To.Z)>110.f||FVector::DotProduct(To.GetSafeNormal2D(),SlideDir)<.25f||SlideSpeed<420.f)continue;
   SlideHit.Add(E);++SlideTackles;
   FHitResult H;H.ImpactPoint=H.Location=E->GetActorLocation()-FVector(0,0,45);H.ImpactNormal=-SlideDir;
   UGameplayStatics::ApplyPointDamage(E,18.f,SlideDir,H,Controller,this,nullptr);
   if(!E->IsDown())E->Kicked(SlideDir);
   SlideSpeed*=.82f;ImpactFeedback=1.2f;HitMarkerTime=.15f;
   if(MeleeFlesh)UGameplayStatics::PlaySoundAtLocation(this,MeleeFlesh,E->GetActorLocation(),.8f,.85f);
  }
  const bool Again=SlideT>.28f&&PC&&PC->WasInputKeyJustPressed(EKeys::LeftControl);
  const bool Jumped=PC&&PC->WasInputKeyJustPressed(EKeys::SpaceBar);
  if(SlideSpeed<360.f||SlideT>1.25f||Again||Jumped||!Free||(!Ground&&SlideT>.2f&&Mv->Velocity.Z<-400.f))
  {
   UE_LOG(LogTemp,Display,TEXT("DVOR_MOVE slide end t=%.2f speed=%.0f tackles=%d"),SlideT,SlideSpeed,SlideHit.Num());
   EndSlide();
  }
 }
 // ---- camera: drop in a slide, wide view on the run, roll into a strafe ----
 const float DropWant=bSliding?46.f:0.f;
 if(SlideDrop>.05f||DropWant>0.f)
 {
  SlideDrop=FMath::FInterpTo(SlideDrop,DropWant,Dt,bSliding?16.f:11.f);
  if(!IsParkouring()&&!IsLying()&&!IsInSeat()&&!IsInCar())
   Camera->SetRelativeLocationAndRotation(FVector(0.f,0.f,EyeHeight-SlideDrop),FRotator(0.f,0.f,bSliding?-3.5f*FMath::Min(1.f,SlideDrop/46.f):0.f));
  if(SlideDrop<=.05f&&!bSliding)SlideDrop=0.f;
 }
 FovWide=FMath::FInterpTo(FovWide,bSliding?8.f:(Running?4.5f:0.f),Dt,7.f);
 float Strafe=0.f;
 if(PC&&Free&&!bSliding)Strafe=(PC->IsInputKeyDown(EKeys::D)?1.f:0.f)-(PC->IsInputKeyDown(EKeys::A)?1.f:0.f);
 StrafeRoll=FMath::FInterpTo(StrafeRoll,Strafe*1.3f*FMath::Clamp(Speed/400.f,0.f,1.f),Dt,9.f);
}
"""
open(p, 'w', encoding='utf-8').write(s)

# speed: the slide owns MaxWalkSpeed while it lasts
p = SRC + 'DvorCharacter.cpp'; s = open(p, encoding='utf-8').read()
i = s.index("	GetCharacterMovement()->MaxWalkSpeed = (bSprinting ? SprintSpeed : WalkSpeed) * Mul")
s = s[:i] + "	if (bSliding) return;   // stage 35: the slide drives the speed itself\n" + s[i:]
open(p, 'w', encoding='utf-8').write(s)

# HUD: kill marker
p = SRC + 'DvorHUD.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """		if(P->HeadMarkerTime>0){""", """		if(P->KillMarkerTime>0){const float A=FMath::Min(1.f,P->KillMarkerTime/.25f),G=10.f+8.f*(1.f-A);const FLinearColor C(1.f,.18f,.12f,A);for(int I=-1;I<=1;I+=2)for(int J=-1;J<=1;J+=2)DrawLine(cx+I*G,cy+J*G,cx+I*(G+12),cy+J*(G+12),C,3.f);}
		if(P->HeadMarkerTime>0){""")
open(p, 'w', encoding='utf-8').write(s)

# test counters
p = SRC + 'DvorAutoPilot.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """   else if(K==TEXT("gun_fov"))N=P->Camera?P->Camera->FieldOfView:-1;""", """   else if(K==TEXT("gun_fov"))N=P->Camera?P->Camera->FieldOfView:-1;
   else if(K==TEXT("gun_casings"))N=P->CasingsOut;else if(K==TEXT("gun_punch"))N=P->GunPunch;
   else if(K==TEXT("gun_slides"))N=P->Slides;else if(K==TEXT("gun_tackles"))N=P->SlideTackles;else if(K==TEXT("gun_sliding"))N=P->IsSliding()?1:0;
   else if(K==TEXT("gun_speed"))N=P->GetVelocity().Size2D();else if(K==TEXT("gun_fovwide"))N=P->FovWide;""")
open(p, 'w', encoding='utf-8').write(s)
print('mw feel ok')
