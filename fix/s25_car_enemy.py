exec(open(r'E:\dvor2007\fix\s25_code.py',encoding='utf-8').read().split("edit('DvorKnockable.h'")[0])
edit('DvorDrivableCar.h','\tbool SetDriver(ADvorCharacter* C);','''
 void ReceiveImpact(float Damage,const FVector& At,const FVector& Impulse,AActor* Attacker=nullptr);
 void ToggleView();void InitDamage();void TickDamage(float Dt);void StainBody(const FVector& WorldPoint);
 bool IsFirstPerson() const {return bCockpit;}
 float Health=250.f,DoorHealth=85.f;
 bool bDoorTorn=false,bCockpit=false;
 int32 EnemyHits=0,BloodMarks=0;
 UPROPERTY(Transient) TObjectPtr<UCameraComponent> CabinCam;
 UPROPERTY(Transient) TObjectPtr<class USkeletalMeshComponent> DriverVisual;
 UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> DriverDoorPart;
 UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> EngineSmoke;
 UPROPERTY(Transient) TArray<TObjectPtr<class UDecalComponent>> BodyStains;
 float SmokeAge=0.f,DamageCooldown=0.f;
 bool SetDriver(ADvorCharacter* C);''')
edit('DvorDrivableCar.cpp','\tApplyConfig();\n\tYaw = GetActorRotation().Yaw;','\tApplyConfig();\n\tInitDamage();\n\tYaw = GetActorRotation().Yaw;')
edit('DvorDrivableCar.cpp','\tUpdateSlowMo();','\tUpdateSlowMo();\n\tTickDamage(Dt);')
edit('DvorDrivableCar.cpp','\tSimulate(Dt);','\tfloat Remaining=Dt;while(Remaining>SMALL_NUMBER){float Step=FMath::Min(Remaining,1.f/90.f);Simulate(Step);Remaining-=Step;}')
edit('DvorDrivableCar.cpp','const float T = Driver ? InThrottle : 0.f;','const float T = Driver && Health>0 ? InThrottle * FMath::Lerp(.35f,1.f,FMath::Clamp(Health/100.f,0.f,1.f)) : 0.f;')
edit('DvorDrivableCar.cpp','if (-Vn > 120.f) { ++WallHits;', 'if (-Vn > 350.f&&DamageCooldown<=0) {ReceiveImpact(FMath::Clamp((-Vn-300)*.025f,2.f,45.f),Hit.ImpactPoint,Hit.Normal*100);DamageCooldown=.6f;}\n\t\t\tif (-Vn > 120.f) { ++WallHits;')
edit('DvorDrivableCar.cpp','\tUWorld* W = GetWorld();\n\tif (bHitBlood', '\tStainBody(Hit.ImpactPoint);\n\tUWorld* W = GetWorld();\n\tif (bHitBlood')
edit('DvorEnemy.h',' void RallyPack();',' void RallyPack();\n void TickVehicle(float Dt,class ADvorDrivableCar* Car,class ADvorCharacter* Player);\n bool TryHeavyThrow(class ADvorCharacter* Player);\n TWeakObjectPtr<class ADvorKnockable> HeavyProp;\n float CarAttackT=-1.f;bool CarContact=false;')
edit('DvorEnemy.cpp','#include "DvorThrownBottle.h"','#include "DvorThrownBottle.h"\n#include "DvorDrivableCar.h"\n#include "DvorKnockable.h"\n#include "Components/BoxComponent.h"')
edit('DvorEnemy.cpp','if(P->CombatHealth<=0||P->IsInCar()||P->IsLying())','if(P->CombatHealth<=0||P->IsLying())')
edit('DvorEnemy.cpp',' if(StaggerT>0){CombatState=', ' if(P->IsInCar()&&P->GetCar()){BreakHold();TickVehicle(Dt,P->GetCar(),P);return;}\n CarAttackT=-1;\n if(StaggerT>0){CombatState=')
edit('DvorEnemy.cpp',' if(SpecialCool<=0&&CanSee&&SpecialAnim){',' if(IsBear()&&SpecialCool<=0&&CanSee&&Dist>700&&Dist<2200&&TryHeavyThrow(P))return;\n if(SpecialCool<=0&&CanSee&&SpecialAnim){')
edit('DvorEnemy.cpp','   if(!bActionHit&&FVector::Dist2D', '   if(!bActionHit&&FVector::Dist2D')
edit('DvorEnemy.cpp','StrikePlayer(17,135,300);bActionHit=HitsGiven>Before;','''bool Landed=StrikePlayer(10,135,0);bActionHit=HitsGiven>Before;
    if(Landed&&!P->Grabber.IsValid()){StartAction(EAction::Grab,AttackAnim,AttackStartTime,AttackEndTime,AttackContactTime,AttackPlayRate);P->BeginGrab(this);return;}''')
edit('DvorEnemy.cpp','if(ActionT>=1.5f){','if(ActionT>=3.2f){')
edit('DvorEnemy.cpp','if(!P->IsGrabbedBy(this)){FinishAction(1);return;}','if(!P->IsGrabbedBy(this)){FinishAction(1);return;}\n  ActionLength=3.3f;SetActorRotation((P->GetActorLocation()-GetActorLocation()).GetSafeNormal2D().Rotation());')
edit('DvorEnemy.cpp','if(!bReleased&&ActionT>=ContactT){bReleased=true;if(Sight(P))ReleaseBottle(P);else HeldBottle->SetVisibility(false);}', '''if(!bReleased&&ActionT>=ContactT){bReleased=true;
   if(HeavyProp.IsValid()){auto* K=HeavyProp.Get();K->Body->SetSimulatePhysics(true);K->SetHeld(nullptr);
    FVector Target=P->GetCar()?P->GetCar()->GetActorLocation():P->GetActorLocation();float T=FMath::Clamp(FVector::Dist2D(K->GetActorLocation(),Target)/1100.f,.65f,1.8f);
    K->Throw(this,(Target-K->GetActorLocation())/T+FVector(0,0,490*T));HeavyProp.Reset();++Projectiles;
   }else if(Sight(P)||P->IsInCar())ReleaseBottle(P);else HeldBottle->SetVisibility(false);
  }
  if(HeavyProp.IsValid())HeavyProp->SetActorLocation(GetActorLocation()+GetActorForwardVector()*65+FVector(0,0,90+FMath::Sin(FMath::Clamp(ActionT/ContactT,0.f,1.f)*PI)*30));''')
edit('DvorEnemy.cpp','FVector Target=P->GetActorLocation()+FVector(0,0,15)+P->GetVelocity().GetClampedToMaxSize(400)*Flight*.45f;', 'FVector Target=P->GetCar()?P->GetCar()->GetActorLocation():P->GetActorLocation()+FVector(0,0,15)+P->GetVelocity().GetClampedToMaxSize(400)*Flight*.45f;')
edit('DvorEnemy.cpp','  BreakHold();Action=EAction::None;', '  BreakHold();if(HeavyProp.IsValid()){HeavyProp->Body->SetSimulatePhysics(true);HeavyProp->SetHeld(nullptr);HeavyProp.Reset();}Action=EAction::None;')
edit('DvorThrownBottle.cpp','#include "DvorCharacter.h"','#include "DvorCharacter.h"\n#include "DvorDrivableCar.h"')
edit('DvorThrownBottle.cpp',' }else if(auto* C=H.GetComponent())',' }else if(auto* Car=Cast<ADvorDrivableCar>(H.GetActor()))Car->ReceiveImpact(9,H.ImpactPoint,V,GetOwner());\n else if(auto* C=H.GetComponent())')
edit('DvorBloodFX.cpp','\t++BurstCount;','\tNumDrops=FMath::Clamp(NumDrops*2,20,96);\n\t++BurstCount;')
edit('DvorBloodFX.cpp','if (GroundSplats < 14','if (GroundSplats < 24')
edit('DvorBloodFX.cpp','SplatAt(this, H, 75.f, false)','SplatAt(this, H, 105.f, false)')
edit('DvorBloodFX.cpp','90.f);','300.f);')
edit('DvorBloodFX.cpp','Dc->SetFadeOut(75.f, 15.f, false);','Dc->SetFadeOut(270.f, 30.f, false);')
print('Car/enemy changes applied')
