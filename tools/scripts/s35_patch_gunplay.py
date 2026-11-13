# Stage 35 (gunplay pass): the AKM stops being a bare ray.
#  - spread cone: hip / aimed base + bloom per shot + movement + jumping, multiplied by the beer state;
#  - real recoil: every shot climbs and wanders the view, 60% comes back after the burst;
#  - aiming down the sights on the right mouse button (FOV 90 -> 66, the rifle moves to the eye, slower walk, tight spread);
#  - point damage with the hit location (blood and fur stains where the bullet lands), headshots x2.6;
#  - tracers (moving streak), muzzle flash, bullet marks and a flash on walls, impulse to physics props;
#  - 600 rpm, auto-reload on an empty magazine, key 4 selects the AKM next to the melee kit, dynamic crosshair.
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)

# ------------------------------------------------------------------ hands follow the rifle
p = SRC + 'DvorHands.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """	void SetWeaponPose(bool On,float Recoil,bool Reload) { bWeaponPose=On;WeaponRecoil=Recoil;bReloadPose=Reload; }""",
"""	void SetWeaponPose(bool On,float Recoil,bool Reload,const FVector& Offset=FVector::ZeroVector) { bWeaponPose=On;WeaponRecoil=Recoil;bReloadPose=Reload;WeaponOffset=Offset; }
	FVector WeaponOffset=FVector::ZeroVector;""")
open(p, 'w', encoding='utf-8').write(s)
p = SRC + 'DvorHands.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """                if(bWeaponPose){RP=FVector(24-WeaponRecoil*3,15,-26);LP=bReloadPose?FVector(35,-8,-35):FVector(56-WeaponRecoil*2,13,-23);}""",
"""                if(bWeaponPose){RP=FVector(24-WeaponRecoil*3,15,-26)+WeaponOffset;LP=bReloadPose?FVector(35,-8,-35):FVector(56-WeaponRecoil*2,13,-23)+WeaponOffset;}""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ character
p = SRC + 'DvorCharacter.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """ void StartKick();void FireWeapon();void TickPresentation(float Dt);bool PickupWeapon();AActor* FindWeaponPickup() const;""",
""" void StartKick();void FireWeapon();void TickPresentation(float Dt);bool PickupWeapon();AActor* FindWeaponPickup() const;
 // Stage 35 gunplay
 float GunBloom=0.f,GunRecoilLeft=0.f,AdsW=0.f,GunFlash=0.f,GunBob=0.f,HeadMarkerTime=0.f;
 FVector2D GunSway=FVector2D::ZeroVector,GunSwayV=FVector2D::ZeroVector,GunLook=FVector2D::ZeroVector;
 int32 Headshots=0,GunHits=0,GunKills=0,BulletMarks=0;
 bool bAds=false;
 float CurrentSpreadDeg() const;
 void SpawnTracer(const FVector& From,const FVector& To);
 void BulletImpact(const FHitResult& Hit,const FVector& Dir);
 void GiveRifle(int32 Rounds,int32 Reserve);
 UPROPERTY(Transient) TArray<TObjectPtr<class UStaticMeshComponent>> Tracers;
 struct FTracer { FVector From=FVector::ZeroVector,To=FVector::ZeroVector; float Age=-1.f,Life=.06f; };
 TArray<FTracer> TracerState;
 UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> MuzzleFlash;
 UPROPERTY(Transient) TObjectPtr<class UPointLightComponent> ImpactLight;
 float ImpactLightT=0.f;
 UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> TracerMid;""")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorCharacter.cpp'; s = open(p, encoding='utf-8').read()
# setup: tracer pool, muzzle flash, impact light
s = sub(s, """ GunSound=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Weapons/S_AKM.S_AKM"));""", """ GunSound=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Weapons/S_AKM.S_AKM"));
 {
  // Stage 35: tracers (a pool of hot streaks), a muzzle flash and one impact flash light
  UStaticMesh* Cyl=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
  UStaticMesh* Sph=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere"));
  if(auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper")))
  {
   TracerMid=UMaterialInstanceDynamic::Create(Base,this);
   TracerMid->SetVectorParameterValue(TEXT("Tint"),FLinearColor(1.f,.78f,.35f));
   TracerMid->SetVectorParameterValue(TEXT("EmissiveColor"),FLinearColor(1.f,.66f,.25f));
   TracerMid->SetScalarParameterValue(TEXT("EmissiveMask"),1.f);TracerMid->SetScalarParameterValue(TEXT("EmissiveStrength"),60.f);
  }
  auto Make=[&](UStaticMesh* M)->UStaticMeshComponent*{
   auto* C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(M);if(TracerMid)C->SetMaterial(0,TracerMid);
   C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCastShadow(false);C->SetGenerateOverlapEvents(false);
   C->SetUsingAbsoluteLocation(true);C->SetUsingAbsoluteRotation(true);C->SetUsingAbsoluteScale(true);
   C->SetupAttachment(Camera);C->RegisterComponent();C->SetVisibility(false);return C;};
  for(int32 I=0;I<8;++I)Tracers.Add(Make(Cyl));
  TracerState.SetNum(8);
  MuzzleFlash=Make(Sph);
  ImpactLight=NewObject<UPointLightComponent>(this);ImpactLight->SetupAttachment(Camera);ImpactLight->SetUsingAbsoluteLocation(true);
  ImpactLight->SetLightColor(FLinearColor(1.f,.7f,.35f));ImpactLight->SetAttenuationRadius(220);ImpactLight->SetIntensity(0);ImpactLight->SetCastShadows(false);ImpactLight->RegisterComponent();
 }""")
# look input feeds the rifle sway
s = sub(s, """ if(MeleeKit)MeleeKit->AddLook(In);
	if (bGettingUp || SeatSt == 3 || CarSt == 3) return;""", """ if(MeleeKit)MeleeKit->AddLook(In);
 GunLook+=In;
	if (bGettingUp || SeatSt == 3 || CarSt == 3) return;""")
# speed: slower while aiming
s = sub(s, """ * (MeleeKit?MeleeKit->SpeedMul():1.f);""", """ * (MeleeKit?MeleeKit->SpeedMul():1.f) * (bAds?.7f:1.f);""")
# the fire routine
i0 = s.index("void ADvorCharacter::FireWeapon()")
i1 = s.index("void ADvorCharacter::TickPresentation(float Dt)")
s = s[:i0] + """float ADvorCharacter::CurrentSpreadDeg() const
{
 // half-angle of the cone, degrees: stance + heat of the burst + movement + airborne, then the beer state
 const float Move=FMath::Clamp(GetVelocity().Size2D()/600.f,0.f,1.f);
 const bool Air=GetCharacterMovement()->IsFalling();
 const float S=(bAds?.10f:.55f)+GunBloom*(bAds?.20f:.48f)+Move*(bAds?.35f:.9f)+(Air?1.6f:0.f);
 return S*SpreadMul();
}

void ADvorCharacter::GiveRifle(int32 Rounds,int32 Reserve)
{
 bHasWeapon=true;bWeaponEquipped=true;Ammo=FMath::Clamp(Rounds,0,30);ReserveAmmo=FMath::Max(0,Reserve);ReloadT=0;
 if(MeleeKit)MeleeKit->Equip(EDvorKitWeapon::None);
 if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("weapon"));
}

void ADvorCharacter::FireWeapon()
{
 if(Prologue&&Prologue->Peaceful())return;
 if(!bHasWeapon||!bWeaponEquipped||ShotCool>0||ReloadT>0||CombatCool>0||IsInCar()||IsLying()||IsInSeat()||IsParkouring()||(Hands&&Hands->IsBusy()))return;
 if(Ammo<=0)
 {
  // dry: the bolt clicks and the magazine goes out by itself
  ShotCool=.3f;if(ReserveAmmo>0)ReloadT=2.1f;else ShowHint(TEXT("Патроны кончились."),1.5f);
  if(MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,MeleeHard,Camera->GetComponentLocation(),.25f,2.2f);
  return;
 }
 --Ammo;++ShotsFired;ShotCool=.105f;Recoil=1.f;GunFlash=1.f;
 const FVector S=Camera->GetComponentLocation(),Fwd=Camera->GetForwardVector();
 const FVector Dir=FMath::VRandCone(Fwd,FMath::DegreesToRadians(CurrentSpreadDeg()));
 const FVector Muzzle=WeaponView?WeaponView->GetComponentTransform().TransformPosition(FVector(52.f,0.f,5.f)):S+Fwd*90.f;
 FCollisionQueryParams Q(SCENE_QUERY_STAT(Weapon),true,this);FHitResult H;
 FVector End=S+Dir*15000.f;
 if(GetWorld()->LineTraceSingleByChannel(H,S,End,ECC_Visibility,Q))
 {
  End=H.ImpactPoint;
  if(auto* E=Cast<ADvorEnemy>(H.GetActor()))
  {
   // the capsule is 180 cm tall: the top 38 cm is the head
   const bool Head=H.ImpactPoint.Z>E->GetActorLocation().Z+52.f;
   const bool WasUp=!E->IsDown();
   UGameplayStatics::ApplyPointDamage(E,Head?90.f:34.f,Dir,H,Controller,this,nullptr);
   ++GunHits;HitMarkerTime=.15f;if(Head){++Headshots;HeadMarkerTime=.25f;}
   if(WasUp&&E->IsDown())++GunKills;
  }
  else BulletImpact(H,Dir);
 }
 SpawnTracer(Muzzle,End);
 if(auto* PC=Cast<APlayerController>(Controller))
 {
  // real recoil: the view climbs and wanders with the burst; 60% of the climb returns when the trigger rests
  const float Up=(bAds?.40f:.60f)*(1.f+.35f*FMath::Min(GunBloom,2.5f)),Side=FMath::FRandRange(-.30f,.30f)*(bAds?.6f:1.f);
  FRotator R=PC->GetControlRotation();const float P0=FRotator::NormalizeAxis(R.Pitch),P1=FMath::Clamp(P0+Up,-85.f,85.f);
  R.Pitch=P1;R.Yaw+=Side;PC->SetControlRotation(R);GunRecoilLeft+=(P1-P0)*.6f;
 }
 GunBloom=FMath::Min(3.f,GunBloom+.36f);
 if(GunSound)UGameplayStatics::PlaySoundAtLocation(this,GunSound,GetActorLocation(),.65f,FMath::FRandRange(.96f,1.04f));
 UE_LOG(LogTemp,Display,TEXT("DVOR_WEAPON shot ammo=%d target=%s spread=%.2f ads=%d"),Ammo,*GetNameSafe(H.GetActor()),CurrentSpreadDeg(),bAds?1:0);
}

void ADvorCharacter::SpawnTracer(const FVector& From,const FVector& To)
{
 for(int32 I=0;I<TracerState.Num();++I)if(TracerState[I].Age<0.f)
 {
  FTracer& T=TracerState[I];T.From=From;T.To=To;T.Age=0.f;T.Life=FMath::Clamp(FVector::Dist(From,To)/26000.f,.035f,.16f);return;
 }
}

void ADvorCharacter::BulletImpact(const FHitResult& H,const FVector& Dir)
{
 UPrimitiveComponent* C=H.GetComponent();
 if(auto* K=Cast<ADvorKnockable>(H.GetActor()))K->Push(Dir*140.f,FVector(0,40,0),GetWorld()->GetTimeSeconds(),.1f);
 else if(C&&C->IsSimulatingPhysics(H.BoneName))C->AddImpulseAtLocation(Dir*FMath::Min(2600.f,C->GetMass()*220.f),H.ImpactPoint,H.BoneName);
 // a dark chipped mark (the splat mask with soot colours), gone after a minute
 if(!(C&&C->Mobility==EComponentMobility::Movable))
 if(auto* M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/FX/Blood/MI_Blood_Splat1.MI_Blood_Splat1")))
 {
  const FVector N=H.ImpactNormal.IsNearlyZero()?-Dir:H.ImpactNormal;FRotator R=(-N).Rotation();R.Roll=FMath::FRandRange(-180.f,180.f);
  const float Sz=FMath::FRandRange(4.5f,7.5f);
  if(UDecalComponent* D=UGameplayStatics::SpawnDecalAtLocation(this,M,FVector(5.f,Sz,Sz),H.ImpactPoint,R,60.f))
  {
   D->SetFadeOut(50.f,10.f,false);D->SetFadeScreenSize(.0008f);
   if(auto* Mi=D->CreateDynamicMaterialInstance()){Mi->SetVectorParameterValue(TEXT("Fresh"),FLinearColor(.012f,.011f,.010f));Mi->SetVectorParameterValue(TEXT("Dark"),FLinearColor(.004f,.004f,.004f));Mi->SetScalarParameterValue(TEXT("OpacityMul"),.95f);}
   ++BulletMarks;
  }
 }
 if(ImpactLight){ImpactLight->SetWorldLocation(H.ImpactPoint+H.ImpactNormal*6.f);ImpactLightT=.06f;}
 if(MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,MeleeHard,H.ImpactPoint,.22f,FMath::FRandRange(1.7f,2.3f));
}

""" + s[i1:]
# presentation: bloom / recoil recovery / ADS / sway / tracers / flash
s = sub(s, """ bool Show=Active&&bWeaponEquipped&&StrikeTime<0&&(!Hands||!Hands->IsBusy());
 if(Hands)Hands->SetWeaponPose(Show,Recoil,ReloadT>0);
 if(WeaponView){WeaponView->SetVisibility(Show);float Lower=(ReloadT>0?FMath::Sin(PI*FMath::Clamp(ReloadT/2.1f,0.f,1.f)):0.f);WeaponView->SetRelativeLocationAndRotation(FVector(40-Recoil*4,13,-18-Lower*18),FRotator(Recoil*4-Lower*20,0,0));}
 if(MuzzleLight)MuzzleLight->SetIntensity(Show&&ShotCool>.095f?3500.f:0.f);""",
""" bool Show=Active&&bWeaponEquipped&&StrikeTime<0&&(!Hands||!Hands->IsBusy());
 // ---- stage 35 gunplay presentation ----
 APlayerController* GunPC=Cast<APlayerController>(Controller);
 HeadMarkerTime=FMath::Max(0.f,HeadMarkerTime-Dt);GunFlash=FMath::Max(0.f,GunFlash-Dt*16.f);
 GunBloom=FMath::Max(0.f,GunBloom-Dt*2.2f);
 if(GunRecoilLeft>0.f&&ShotCool<=0.f&&GunPC)
 {
  // the muzzle settles back after the burst
  const float D=FMath::Min(GunRecoilLeft,Dt*(4.f+9.f*GunRecoilLeft));
  FRotator R=GunPC->GetControlRotation();R.Pitch=FRotator::NormalizeAxis(R.Pitch)-D;GunPC->SetControlRotation(R);GunRecoilLeft-=D;
 }
 if(!Show)GunRecoilLeft=0.f;
 bAds=Show&&ReloadT<=0&&GunPC&&GunPC->IsInputKeyDown(EKeys::RightMouseButton);
 AdsW=FMath::FInterpTo(AdsW,bAds?1.f:0.f,Dt,bAds?13.f:10.f);
 if(!IsInCar())Camera->SetFieldOfView(FMath::Lerp(90.f,66.f,FMath::InterpEaseInOut(0.f,1.f,AdsW,2.f)));
 {
  // the rifle trails the look, bobs with the step, sits still at the eye when aimed
  const float H=FMath::Min(Dt,1.f/30.f);
  const FVector2D Target(FMath::Clamp(-GunLook.X*.7f,-5.f,5.f),FMath::Clamp(GunLook.Y*.7f,-4.f,4.f));GunLook=FVector2D::ZeroVector;
  const float K=150.f,Cc=2.f*FMath::Sqrt(K)*.62f;
  GunSwayV+=(K*(Target-GunSway)-Cc*GunSwayV)*H;GunSway+=GunSwayV*H;
  const float Speed=GetVelocity().Size2D();
  GunBob+=H*(Speed/100.f)*1.7f;
 }
 const FVector HipL(40,13,-18),AdsL(26,0,-10.4f);
 const float Lower=(ReloadT>0?FMath::Sin(PI*FMath::Clamp(ReloadT/2.1f,0.f,1.f)):0.f);
 const float SwayK=1.f-.75f*AdsW,BobK=FMath::Clamp(GetVelocity().Size2D()/430.f,0.f,1.2f)*(1.f-.8f*AdsW);
 const FVector GunL=FMath::Lerp(HipL,AdsL,AdsW)+FVector(-Recoil*(4.f-2.2f*AdsW),GunSway.X*.22f*SwayK+FMath::Sin(GunBob)*.55f*BobK,-Lower*18.f-GunSway.Y*.18f*SwayK-FMath::Abs(FMath::Cos(GunBob))*.5f*BobK);
 const FRotator GunR(Recoil*(4.f-2.5f*AdsW)-Lower*20.f+GunSway.Y*SwayK,GunSway.X*SwayK,GunSway.X*.5f*SwayK);
 if(Hands)Hands->SetWeaponPose(Show,Recoil,ReloadT>0,GunL-HipL-FVector(-Recoil*4.f,0,-Lower*18.f));
 if(WeaponView){WeaponView->SetVisibility(Show);WeaponView->SetRelativeLocationAndRotation(GunL,GunR);}
 const FVector MuzzleW=WeaponView?WeaponView->GetComponentTransform().TransformPosition(FVector(52.f,0.f,5.f)):Camera->GetComponentLocation();
 if(MuzzleLight){MuzzleLight->SetWorldLocation(MuzzleW);MuzzleLight->SetIntensity(Show?3800.f*GunFlash*GunFlash:0.f);}
 if(MuzzleFlash)
 {
  const bool F=Show&&GunFlash>.45f;MuzzleFlash->SetVisibility(F);
  if(F)MuzzleFlash->SetWorldTransform(FTransform(FQuat(Camera->GetForwardVector(),FMath::FRandRange(0.f,6.28f))*Camera->GetComponentQuat(),MuzzleW+Camera->GetForwardVector()*7.f,FVector(.22f,.07f,.07f)*FMath::FRandRange(.8f,1.25f)*(1.f-.35f*AdsW)));
 }
 if(ImpactLight){ImpactLightT=FMath::Max(0.f,ImpactLightT-Dt);ImpactLight->SetIntensity(ImpactLightT>0.f?900.f:0.f);}
 for(int32 I=0;I<TracerState.Num()&&I<Tracers.Num();++I)
 {
  FTracer& T=TracerState[I];UStaticMeshComponent* C=Tracers[I];
  if(T.Age<0.f){if(C->IsVisible())C->SetVisibility(false);continue;}
  T.Age+=Dt;
  const float Dist=FVector::Dist(T.From,T.To);
  if(T.Age>=T.Life||Dist<120.f){T.Age=-1.f;C->SetVisibility(false);continue;}
  // a hot streak running along the path (not a laser line)
  const float A=T.Age/T.Life,Len=FMath::Min(Dist*.5f,700.f);
  const FVector D=(T.To-T.From)/Dist;
  const float Head=FMath::Min(Dist,A*Dist+Len),Tail=FMath::Max(60.f,Head-Len);
  if(Head<=Tail){C->SetVisibility(false);continue;}
  C->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(D).ToQuat(),T.From+D*((Head+Tail)*.5f),FVector(.014f,.014f,(Head-Tail)/100.f)));
  C->SetVisibility(true);
 }""")
# weapon selection: key 4 = rifle; kit keys put the rifle away
s = sub(s, """ if(MeleeKit&&MeleeKit->HasAny()&&!MeleeKit->IsArmed()&&StrikeTime<0){
  if(PC->WasInputKeyJustPressed(EKeys::One))MeleeKit->Equip(EDvorKitWeapon::ChairLeg);
  if(PC->WasInputKeyJustPressed(EKeys::Two))MeleeKit->Equip(EDvorKitWeapon::Knife);
 }""", """ // Stage 35: 4 = the rifle (the melee kit goes away); 1 / 2 with a kit put the rifle on the back
 if(bHasWeapon&&PC->WasInputKeyJustPressed(EKeys::Four)&&StrikeTime<0&&Active)
 {
  if(MeleeKit)MeleeKit->Equip(EDvorKitWeapon::None);
  bWeaponEquipped=true;if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("weapon"));
 }
 if(MeleeKit&&MeleeKit->HasAny()&&StrikeTime<0&&(PC->WasInputKeyJustPressed(EKeys::One)||PC->WasInputKeyJustPressed(EKeys::Two)||PC->WasInputKeyJustPressed(EKeys::Three)))
 {
  const bool Kit1=PC->WasInputKeyJustPressed(EKeys::One)&&MeleeKit->HasLeg(),Kit2=PC->WasInputKeyJustPressed(EKeys::Two)&&MeleeKit->HasKnife();
  if(Kit1||Kit2||PC->WasInputKeyJustPressed(EKeys::Three)){bWeaponEquipped=false;ReloadT=0;}
 }
 if(MeleeKit&&MeleeKit->HasAny()&&!MeleeKit->IsArmed()&&StrikeTime<0){
  if(PC->WasInputKeyJustPressed(EKeys::One))MeleeKit->Equip(EDvorKitWeapon::ChairLeg);
  if(PC->WasInputKeyJustPressed(EKeys::Two))MeleeKit->Equip(EDvorKitWeapon::Knife);
 }""")
# without a kit, key 2 still equips the rifle (old behaviour); with a kit only 4 does
s = sub(s, """ if(PC->WasInputKeyJustPressed(EKeys::Two)&&bHasWeapon&&StrikeTime<0){bWeaponEquipped=true;if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("weapon"));}""",
""" if(PC->WasInputKeyJustPressed(EKeys::Two)&&bHasWeapon&&StrikeTime<0&&!(MeleeKit&&MeleeKit->HasAny())){bWeaponEquipped=true;if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("weapon"));}""")
for inc in ('#include "Components/DecalComponent.h"', '#include "Components/PointLightComponent.h"', '#include "Materials/MaterialInstanceDynamic.h"', '#include "DvorKnockable.h"'):
    if inc not in s:
        i = s.index('#include "DvorCharacter.h"\n') + len('#include "DvorCharacter.h"\n')
        s = s[:i] + inc + '\n' + s[i:]
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ HUD: dynamic crosshair, head marker, rifle hint
p = SRC + 'DvorHUD.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """		DrawRect(FLinearColor(1, 1, 1, 0.55f), cx - 2, cy - 2, 4, 4);""", """		if(P->bWeaponEquipped&&P->bHasWeapon&&!(P->MeleeKit&&P->MeleeKit->IsArmed()))
		{
			// Stage 35: four ticks that open with the spread; they fade out when the rifle is at the eye
			const float A=.75f*(1.f-P->AdsW);
			if(A>.02f)
			{
				const float Gap=5.f+P->CurrentSpreadDeg()*(Canvas->ClipX/90.f)*.9f,Len=7.f;
				const FLinearColor C(1,1,1,A);
				DrawRect(C,cx-Gap-Len,cy-1,Len,2);DrawRect(C,cx+Gap,cy-1,Len,2);DrawRect(C,cx-1,cy-Gap-Len,2,Len);DrawRect(C,cx-1,cy+Gap,2,Len);
			}
			DrawRect(FLinearColor(1,1,1,.35f+.4f*P->AdsW),cx-1,cy-1,2,2);
		}
		else DrawRect(FLinearColor(1, 1, 1, 0.55f), cx - 2, cy - 2, 4, 4);
		if(P->HeadMarkerTime>0){const FLinearColor C(1.f,.25f,.2f,P->HeadMarkerTime/.25f);for(int I=-1;I<=1;I+=2)for(int J=-1;J<=1;J+=2)DrawLine(cx+I*7,cy+J*7,cx+I*15,cy+J*15,C,2.2f);}""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ kit hint mentions the rifle
p = SRC + 'DvorMeleeKit.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """ S+=TEXT("  ·  ПКМ — толчок, держать — блок  ·  Q — пинок  ·  F — добить  ·  1/2 — ножка/нож");""",
""" S+=TEXT("  ·  ПКМ — толчок, держать — блок  ·  Q — пинок  ·  F — добить  ·  1/2 — ножка/нож");
 if(const ADvorCharacter* C=Owner())if(C->bHasWeapon)S+=TEXT("  ·  4 — АКМ");""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ debug command + test checks
p = SRC + 'DvorDebug.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """#include "Misc/Paths.h"
""", """#include "Misc/Paths.h"
#include "DvorCharacter.h"
#include "Kismet/GameplayStatics.h"
""")
s += """
static FAutoConsoleCommandWithWorldAndArgs GGiveRifle(TEXT("dvor.give.akm"), TEXT("dvor.give.akm [rounds] [reserve]: give and equip the AKM (test)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* C = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!C) return;
		C->GiveRifle(Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 30, Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 90);
		UE_LOG(LogTemp, Display, TEXT("DVOR_WEAPON give akm ammo=%d reserve=%d"), C->Ammo, C->ReserveAmmo);
	}));
"""
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorAutoPilot.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """		else if(K.StartsWith(TEXT("vice_"))){""", """		else if(K.StartsWith(TEXT("gun_"))){
   // stage 35 gunplay
   float N=-1.f;
   if(K==TEXT("gun_shots"))N=P->ShotsFired;else if(K==TEXT("gun_hits"))N=P->GunHits;else if(K==TEXT("gun_headshots"))N=P->Headshots;
   else if(K==TEXT("gun_kills"))N=P->GunKills;else if(K==TEXT("gun_spread"))N=P->CurrentSpreadDeg();else if(K==TEXT("gun_ads"))N=P->AdsW;
   else if(K==TEXT("gun_bloom"))N=P->GunBloom;else if(K==TEXT("gun_ammo"))N=P->Ammo;else if(K==TEXT("gun_reserve"))N=P->ReserveAmmo;
   else if(K==TEXT("gun_marks"))N=P->BulletMarks;else if(K==TEXT("gun_equipped"))N=P->bWeaponEquipped?1:0;else if(K==TEXT("gun_reload"))N=P->ReloadT;
   else if(K==TEXT("gun_fov"))N=P->Camera?P->Camera->FieldOfView:-1;
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f"),*K,N,X.A,X.B);
  }
		else if(K.StartsWith(TEXT("vice_"))){""")
open(p, 'w', encoding='utf-8').write(s)
print('gunplay ok')
