from pathlib import Path
p=Path('E:/dvor2007/Dvor2007/Source/Dvor2007')
h=p/'DvorCharacter.h';s=h.read_text(encoding='utf-8-sig');s=s.replace('int32 Combo=0;','''int32 Combo=0;
 int32 KickHits=0,ShotsFired=0,Ammo=30,ReserveAmmo=90;
 bool bHasWeapon=false,bWeaponEquipped=false,bCombatKick=false;
 float KickAnimT=0.f,ReloadT=0.f,ShotCool=0.f,Recoil=0.f;
 void StartKick();void FireWeapon();void TickPresentation(float Dt);bool PickupWeapon();
 UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> WeaponView;
 UPROPERTY(Transient) TObjectPtr<class UPointLightComponent> MuzzleLight;
 UPROPERTY(Transient) TObjectPtr<class UAnimSequence> BodyIdle;
 UPROPERTY(Transient) TObjectPtr<class UAnimSequence> BodyWalk;
 UPROPERTY(Transient) TObjectPtr<class UAnimSequence> BodyRun;
 UPROPERTY(Transient) TObjectPtr<class UAnimSequence> BodyKick;
 UPROPERTY(Transient) TObjectPtr<class USoundBase> GunSound;
''');h.write_text(s,encoding='utf-8')
c=p/'DvorCharacter.cpp';s=c.read_text(encoding='utf-8-sig');s=s.replace('#include "DvorCharacter.h"','#include "DvorCharacter.h"\n#include "DvorBlendAnim.h"\n#include "Components/SkeletalMeshComponent.h"\n#include "Components/StaticMeshComponent.h"\n#include "Components/PointLightComponent.h"\n#include "Engine/SkeletalMesh.h"\n#include "Animation/AnimSequence.h"\n#include "Sound/SoundBase.h"')
needle='GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;'
idx=s.index(needle,s.index('void ADvorCharacter::BeginPlay()'))+len(needle)
s=s[:idx]+'''
 if(auto* BodyAsset=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/SK_Player.SK_Player"))){
  GetMesh()->SetSkeletalMeshAsset(BodyAsset);GetMesh()->SetRelativeLocationAndRotation(FVector(0,0,-88),FRotator(0,-90,0));GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
  GetMesh()->SetAnimInstanceClass(UDvorBlendAnim::StaticClass());GetMesh()->HideBoneByName(TEXT("Head"),EPhysBodyOp::PBO_None);GetMesh()->HideBoneByName(TEXT("LeftShoulder"),EPhysBodyOp::PBO_None);GetMesh()->HideBoneByName(TEXT("RightShoulder"),EPhysBodyOp::PBO_None);
 }
 BodyIdle=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/A_Player_Idle.A_Player_Idle"));
 BodyWalk=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/A_Walk.A_Walk"));
 BodyRun=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/A_Run.A_Run"));
 BodyKick=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/A_Kick.A_Kick"));
 WeaponView=NewObject<UStaticMeshComponent>(this);WeaponView->SetupAttachment(Camera);WeaponView->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Dvor2007/Weapons/SM_AKM.SM_AKM")));WeaponView->SetCollisionEnabled(ECollisionEnabled::NoCollision);WeaponView->SetCastShadow(false);WeaponView->RegisterComponent();WeaponView->SetVisibility(false);
 MuzzleLight=NewObject<UPointLightComponent>(this);MuzzleLight->SetupAttachment(Camera);MuzzleLight->SetRelativeLocation(FVector(90,13,-13));MuzzleLight->SetLightColor(FLinearColor(1,.5,.12));MuzzleLight->SetAttenuationRadius(300);MuzzleLight->SetIntensity(0);MuzzleLight->SetCastShadows(false);MuzzleLight->RegisterComponent();
 GunSound=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Weapons/S_AKM.S_AKM"));
''' +s[idx:]
s=s.replace('TickCombat(DeltaSeconds);','TickCombat(DeltaSeconds);\n TickPresentation(DeltaSeconds);')
# Run pickup before normal use; leave door/seat logic intact otherwise.
idx=s.index('{',s.index('void ADvorCharacter::InteractPressed('))+1;s=s[:idx]+'\n if(!IsLying()&&!IsInCar()&&PickupWeapon())return;\n'+s[idx:]
s=s.replace('CombatStamina-=Cost;CombatHeavy=Heavy;', 'bCombatKick=false;CombatStamina-=Cost;CombatHeavy=Heavy;')
s=s.replace('if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))MeleeAttack(false);\n if(PC->WasInputKeyJustPressed(EKeys::R))MeleeAttack(true);','''if(PC->WasInputKeyJustPressed(EKeys::One)){bWeaponEquipped=false;ReloadT=0;}
 if(PC->WasInputKeyJustPressed(EKeys::Two)&&bHasWeapon){bWeaponEquipped=true;if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("weapon"));}
 if(PC->WasInputKeyJustPressed(EKeys::Q))StartKick();
 if(bWeaponEquipped){
  if(PC->IsInputKeyDown(EKeys::LeftMouseButton))FireWeapon();
  if(PC->WasInputKeyJustPressed(EKeys::R)&&ReloadT<=0&&Ammo<30&&ReserveAmmo>0)ReloadT=2.1f;
 }else{
  if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))MeleeAttack(false);
  if(PC->WasInputKeyJustPressed(EKeys::R))MeleeAttack(true);
 }''')
s=s.replace('bCombatBlocking=!IsInCar()', 'bCombatBlocking=!bWeaponEquipped&&!IsInCar()')
s=s.replace('Camera->GetComponentLocation()-FVector(0,0,15),End=Start+Camera->GetForwardVector()*165','Camera->GetComponentLocation()-FVector(0,0,bCombatKick?45:15),End=Start+Camera->GetForwardVector()*(bCombatKick?195:165)')
s=s.replace('CombatHeavy?36.f:(Combo%3==0?27.f:20.f)','bCombatKick?32.f:(CombatHeavy?36.f:(Combo%3==0?27.f:20.f))')
s=s.replace('++MeleeHits;}','++MeleeHits;if(bCombatKick)++KickHits;}')
s=s.replace('   }\n }}\n}', '''     if(bCombatKick){if(auto* K=Cast<ADvorKnockable>(H.GetActor()))K->Push(Camera->GetForwardVector()*420+FVector(0,0,85),FVector(0,90,0),GetWorld()->GetTimeSeconds(),.3f);}
   }
 }}
}''')
s+='''
void ADvorCharacter::StartKick()
{
 if(CombatHealth<=0||CombatCool>0||CombatStamina<20||IsInCar()||IsLying()||IsParkouring()||GetCharacterMovement()->IsFalling())return;
 CombatStamina-=20;bCombatKick=true;CombatHeavy=false;CombatCool=.95f;CombatImpactT=.34f;KickAnimT=.9f;bCombatBlocking=false;
 if(Hands){Hands->Interrupt(TEXT("kick"));Hands->SetGuard(false);}
 if(auto* A=Cast<UDvorBlendAnim>(GetMesh()->GetAnimInstance()))A->PlayClip(BodyKick,false,BodyKick?BodyKick->GetPlayLength()/.9f:1.f,.08f,true);
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT kick"));
}
bool ADvorCharacter::PickupWeapon()
{
 for(TActorIterator<AActor> It(GetWorld());It;++It){
  if(!It->ActorHasTag(TEXT("DvorWeaponPickup"))||It->IsHidden())continue;
  const FVector D=It->GetActorLocation()-Camera->GetComponentLocation();
  if(D.Size()<200&&FVector::DotProduct(D.GetSafeNormal(),Camera->GetForwardVector())>.65f){It->Destroy();bHasWeapon=true;bWeaponEquipped=true;ShowHint(TEXT("АКМ: ЛКМ — огонь, R — перезарядка, 1 — кулаки, 2 — оружие"),6);return true;}
 }return false;
}
void ADvorCharacter::FireWeapon()
{
 if(!bHasWeapon||!bWeaponEquipped||ShotCool>0||ReloadT>0||CombatCool>0||Ammo<=0||IsInCar()||IsLying())return;
 --Ammo;++ShotsFired;ShotCool=.13f;Recoil=1.f;
 FCollisionQueryParams Q(SCENE_QUERY_STAT(Weapon),true,this);FHitResult H;FVector S=Camera->GetComponentLocation();
 if(GetWorld()->LineTraceSingleByChannel(H,S,S+Camera->GetForwardVector()*15000,ECC_Visibility,Q)){
  if(auto* E=Cast<ADvorEnemy>(H.GetActor()))UGameplayStatics::ApplyDamage(E,30,Controller,this,nullptr);
  else if(auto* K=Cast<ADvorKnockable>(H.GetActor()))K->Push(Camera->GetForwardVector()*100,FVector(0,40,0),GetWorld()->GetTimeSeconds(),.1f);
 }
 if(GunSound)UGameplayStatics::PlaySoundAtLocation(this,GunSound,GetActorLocation(),.65f,FMath::FRandRange(.96f,1.04f));
 UE_LOG(LogTemp,Display,TEXT("DVOR_WEAPON shot ammo=%d target=%s"),Ammo,*GetNameSafe(H.GetActor()));
}
void ADvorCharacter::TickPresentation(float Dt)
{
 ShotCool=FMath::Max(0.f,ShotCool-Dt);Recoil=FMath::FInterpTo(Recoil,0,Dt,15);
 if(ReloadT>0){ReloadT-=Dt;if(ReloadT<=0){int32 N=FMath::Min(30-Ammo,ReserveAmmo);Ammo+=N;ReserveAmmo-=N;}}
 const bool Active=!IsLying()&&!IsInCar()&&CombatHealth>0;
 GetMesh()->SetVisibility(Active);
 if(KickAnimT>0)KickAnimT-=Dt;
 else if(auto* A=Cast<UDvorBlendAnim>(GetMesh()->GetAnimInstance())){float Speed=GetVelocity().Size2D();A->PlayClip(Speed>360?BodyRun:(Speed>10?BodyWalk:BodyIdle),true,Speed>10?FMath::Clamp(Speed/(Speed>360?440.f:170.f),.65f,1.5f):1.f,.2f);}
 bool Show=Active&&bWeaponEquipped&&(!Hands||!Hands->IsBusy());
 if(Hands)Hands->SetWeaponPose(Show&&KickAnimT<=0,Recoil,ReloadT>0);
 if(WeaponView){WeaponView->SetVisibility(Show);float Lower=(ReloadT>0?FMath::Sin(PI*FMath::Clamp(ReloadT/2.1f,0.f,1.f)):0.f);WeaponView->SetRelativeLocationAndRotation(FVector(48-Recoil*4,13,-18-Lower*18),FRotator(Recoil*4-Lower*20,0,0));}
 if(MuzzleLight)MuzzleLight->SetIntensity(Show&&ShotCool>.095f?3500.f:0.f);
}
'''
c.write_text(s,encoding='utf-8')
PY=None
