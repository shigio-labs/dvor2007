#include "DvorDrivableCar.h"
#include "DvorCharacter.h"
#include "DvorEnemy.h"
#include "DvorKnockable.h"
#include "DvorBloodFX.h"
#include "DvorDriverPose.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/DecalComponent.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/AnimSequence.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

void ADvorDrivableCar::InitDamage()
{
 CabinCam=NewObject<UCameraComponent>(this,TEXT("CabinCamera"));AddInstanceComponent(CabinCam);CabinCam->SetupAttachment(Box);CabinCam->RegisterComponent();CabinCam->SetFieldOfView(84);CabinCam->SetActive(false);
 DriverVisual=NewObject<UPoseableMeshComponent>(this,TEXT("SeatedDriver"));AddInstanceComponent(DriverVisual);DriverVisual->SetupAttachment(Box);DriverVisual->RegisterComponent();
 DriverVisual->SetSkinnedAssetAndUpdate(LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/SK_Player.SK_Player")));
 DriverVisual->SetCollisionEnabled(ECollisionEnabled::NoCollision);DriverVisual->SetCanEverAffectNavigation(false);DriverVisual->SetRelativeRotation(FRotator(0,-90,0));
 ApplyDvorDriverPose(DriverVisual);DriverVisual->SetVisibility(false);
 if(auto* M=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Dvor2007/Geometry/S25/MatizShell.MatizShell"))){
  BodyParts[0]->SetStaticMesh(M);BodyParts[0]->EmptyOverrideMaterials();
  DriverDoorPart=NewObject<UStaticMeshComponent>(this,TEXT("DetachableDoor"));AddInstanceComponent(DriverDoorPart);DriverDoorPart->SetupAttachment(Tilt);DriverDoorPart->RegisterComponent();
  DriverDoorPart->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Dvor2007/Geometry/S25/MatizDoor.MatizDoor")));DriverDoorPart->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 }
 for(int i=0;i<20;++i){auto* C=NewObject<UStaticMeshComponent>(this);AddInstanceComponent(C);C->SetupAttachment(Box);C->RegisterComponent();
  C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")));C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCastShadow(false);C->SetCanEverAffectNavigation(false);C->SetVisibility(false);
  C->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/ThirdParty/Smoke/M_DvorSmokePuff.M_DvorSmokePuff")));
  if(auto* M=C->CreateDynamicMaterialInstance(0))M->SetVectorParameterValue(TEXT("Tint"),FLinearColor(.10f,.105f,.11f));EngineSmoke.Add(C);
 }
}
void ADvorDrivableCar::ToggleView()
{bCockpit=!bCockpit;CabinCam->SetActive(bCockpit);ChaseCam->SetActive(!bCockpit);UE_LOG(LogTemp,Display,TEXT("DVOR_CAR view cockpit=%d"),bCockpit);}
void ADvorDrivableCar::TickDamage(float Dt)
{
 SmokeAge+=Dt;DamageCooldown=FMath::Max(0.f,DamageCooldown-Dt);
 const FVector Seat=DriverSeat.IsNearlyZero()?FVector(-.12f*HalfLen,-.42f*HalfWid,-RootHeight+113):DriverSeat;
 if(CabinCam){CabinCam->SetRelativeLocationAndRotation(Seat,FRotator(FMath::Clamp(LookPitch,-50.f,35.f),FMath::Clamp(LookYaw,-110.f,110.f),TiltRoll*.25f));}
 if(DriverVisual){DriverVisual->SetVisibility(Driver&&!bCockpit);DriverVisual->SetRelativeLocation(Seat-FVector(0,0,119));}
 for(int i=0;i<EngineSmoke.Num();++i){auto* C=EngineSmoke[i].Get();C->SetVisibility(Health<120);if(Health>=120)continue;
  float T=FMath::Fmod(SmokeAge*.32f+i*.05f,1.f);FVector Pos=GetActorTransform().TransformPosition(FVector(HalfLen*.68f+T*60,FMath::Sin(i*2.4f+T*3)*16,-RootHeight+105+T*170));
  FVector Eye=UGameplayStatics::GetPlayerCameraManager(this,0)->GetCameraLocation();FRotator R=(Eye-Pos).Rotation();R.Pitch-=90;
  C->SetWorldLocationAndRotation(Pos,R);C->SetWorldScale3D(FVector(.18f+T*.95f));
  if(auto* M=Cast<UMaterialInstanceDynamic>(C->GetMaterial(0)))M->SetScalarParameterValue(TEXT("Opacity"),FMath::Sin(T*PI)*FMath::Clamp((130-Health)/170.f,.06f,.6f));
 }
}
void ADvorDrivableCar::ReceiveImpact(float Damage,const FVector& At,const FVector& Impulse,AActor* Attacker)
{
 if(Damage<=0)return;Health=FMath::Max(0.f,Health-Damage);bSettled=false;
 Vel+=Impulse.GetClampedToMaxSize(140)*.15f;TiltRollV+=FMath::Clamp(GetActorTransform().InverseTransformPosition(At).Y*.03f,-5.f,5.f);
 const bool EnemyAttack=Cast<ADvorEnemy>(Attacker)!=nullptr;
 const bool AtDoor=FVector::Dist2D(At,GetDriverDoorWorld())<140.f;
 if(EnemyAttack)++EnemyHits;
 if(Attacker&&AtDoor)DoorHealth=FMath::Max(0.f,DoorHealth-Damage);
 if(!bDoorTorn&&DoorHealth<=0&&DriverDoorPart&&DriverDoorPart->GetStaticMesh()){
  auto* A=GetWorld()->SpawnActor<AStaticMeshActor>(DriverDoorPart->GetComponentLocation(),DriverDoorPart->GetComponentRotation());
  if(A){auto* C=A->GetStaticMeshComponent();C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(DriverDoorPart->GetStaticMesh());C->SetWorldScale3D(DriverDoorPart->GetComponentScale());
   C->SetCollisionProfileName(TEXT("PhysicsActor"));C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);C->SetMassOverrideInKg(NAME_None,18);C->SetSimulatePhysics(true);C->AddImpulse(-GetActorRightVector()*280+FVector(0,0,130),NAME_None,true);C->AddAngularImpulseInDegrees(FVector(30,100,60),NAME_None,true);A->SetLifeSpan(180);
  }DriverDoorPart->SetVisibility(false);bDoorTorn=true;
 }
 if(bDoorTorn&&Driver&&EnemyAttack&&AtDoor)Driver->ReceiveMeleeDamage(Damage*.35f,Attacker);
 UE_LOG(LogTemp,Display,TEXT("DVOR_CAR damage=%.1f health=%.1f door=%.1f torn=%d enemy=%s"),Damage,Health,DoorHealth,bDoorTorn,*GetNameSafe(Attacker));
}
void ADvorDrivableCar::StainBody(const FVector& Point)
{
 if(BodyParts.IsEmpty()||!BodyParts[0])return;
 BodyParts[0]->SetReceivesDecals(true);
 // Project onto the actual moving shell. Never trace its disabled collision.
 const float HoodZ=-RootHeight+BodyParts[0]->Bounds.BoxExtent.Z*1.08f;
 for(int I=0;I<6;++I){const bool Front=I<2;
  FVector Local(Front?HalfLen-6:HalfLen*FMath::FRandRange(.40f,.76f),FMath::FRandRange(-HalfWid*.78f,HalfWid*.78f),Front?-8.f:HoodZ);
  FVector Normal=Front?GetActorForwardVector():GetActorUpVector();FHitResult H;H.Component=BodyParts[0];H.ImpactPoint=GetActorTransform().TransformPosition(Local);H.ImpactNormal=Normal;
  if(auto* D=ADvorBloodFX::SplatAt(this,H,FMath::FRandRange(45.f,85.f))){D->DecalSize.X=30.f;D->MarkRenderStateDirty();D->SetLifeSpan(0);D->SetFadeOut(0,0,false);BodyStains.Add(D);++BloodMarks;}
  else UE_LOG(LogTemp,Warning,TEXT("DVOR_CAR stain failed on %s world=%s"),*GetNameSafe(BodyParts[0]),*GetNameSafe(GetWorld()));
 }
 UE_LOG(LogTemp,Display,TEXT("DVOR_CAR stains=%d body=%s"),BloodMarks,*GetNameSafe(BodyParts[0]));
 while(BodyStains.Num()>96){if(BodyStains[0])BodyStains[0]->DestroyComponent();BodyStains.RemoveAt(0);}
}
bool ADvorEnemy::TryHeavyThrow(ADvorCharacter* P)
{
 ADvorKnockable* Best=nullptr;float BestD=240;
 for(TActorIterator<ADvorKnockable> It(GetWorld());It;++It){float D=FVector::Dist(GetActorLocation(),It->GetActorLocation());
  if(!It->IsBroken()&&!It->IsHeld()&&It->GetMass()>=12&&It->GetMass()<=140&&D<BestD&&Sight(*It)){Best=*It;BestD=D;}
 }
 if(!Best)return false;HeavyProp=Best;Best->SetHeld(this);Best->Body->SetSimulatePhysics(false);
 StartAction(EAction::Throw,SpecialAnim,SpecialStart,SpecialEnd,SpecialContact,SpecialRate);HeldBottle->SetVisibility(false);SpecialCool=8;
 UE_LOG(LogTemp,Display,TEXT("DVOR_BEAR lift %s mass=%.1f"),*Best->GetOrigLabel(),Best->GetMass());return true;
}
void ADvorEnemy::TickVehicle(float Dt,ADvorDrivableCar* C,ADvorCharacter* P)
{
 if(Action!=EAction::None&&Action!=EAction::Throw&&Action!=EAction::Scream){Action=EAction::None;AttackT=-1;MoveVelocity=FVector::ZeroVector;}
 FVector To=C->GetActorLocation()-GetActorLocation();float Dist=To.Size2D();
 if(!Alert&&Dist>AggroRange){Play(IdleAnim,true);return;}AlertAt(C->GetActorLocation());
 if(StaggerT>0){MoveGround(RecoilVelocity,Dt);RecoilVelocity*=FMath::Exp(-8*Dt);return;}
 if(Action==EAction::Throw||Action==EAction::Scream){TickAction(Dt,P);return;}
 if(SpecialCool<=0&&Sight(C)){
  if(IsBear()&&Dist>650&&TryHeavyThrow(P))return;
  if(IsCat()&&Dist>400&&Dist<1800){StartAction(EAction::Throw,SpecialAnim,SpecialStart,SpecialEnd,SpecialContact,SpecialRate);SpecialCool=3.3f;return;}
  if(EnemyRole==5){StartAction(EAction::Scream,SpecialAnim,SpecialStart,SpecialEnd,SpecialContact,SpecialRate);SpecialCool=10;return;}
 }
 const FVector Right=C->GetActorRightVector();const float Side=FVector::DotProduct(GetActorLocation()-C->GetActorLocation(),Right)<0?-1.f:1.f;
 const FVector Door=C->GetDriverDoorWorld();const float Offset=FMath::Abs(FVector::DotProduct(Door-C->GetActorLocation(),Right));
 FVector Goal=Door+Right*(Offset+Side*(Offset+35.f))+C->GetActorForwardVector()*((Seed%3-1)*65.f);
 if(CarAttackT>=0){
  CarAttackT+=Dt;CombatState=TEXT("attack_vehicle");
  if(!CarContact&&CarAttackT>=.48f){CarContact=true;if(FVector::Dist2D(GetActorLocation(),Goal)<185&&Sight(C)){C->ReceiveImpact(IsBear()?32.f:13.f,Goal,To.GetSafeNormal2D()*100,this);++HitsGiven;}}
  if(CarAttackT>=1.25f){CarAttackT=-1;CoolT=IsBear()?1.2f:.8f;}return;
 }
 if(FVector::Dist2D(GetActorLocation(),Goal)<145&&CoolT<=0&&Sight(C)){
  CarAttackT=0;CarContact=false;SetActorRotation(To.GetSafeNormal2D().Rotation());Play(AttackAnim,false,AttackPlayRate,AttackStartTime,.1f,true);return;
 }
 CombatState=TEXT("pursue_vehicle");FVector TravelDir=NavigationDirection(Goal,Dt);
 if(FVector::Dist2D(GetActorLocation(),Goal)<105)TravelDir=FVector::ZeroVector;
 MoveVelocity=FMath::VInterpConstantTo(MoveVelocity,TravelDir*WalkSpeed,Dt,900);MoveGround(MoveVelocity,Dt);
 if(!TravelDir.IsNearlyZero())SetActorRotation(FRotator(0,FMath::FixedTurn(GetActorRotation().Yaw,TravelDir.Rotation().Yaw,Dt*220),0));AnimateMovement(Dt,To.GetSafeNormal2D());
}
