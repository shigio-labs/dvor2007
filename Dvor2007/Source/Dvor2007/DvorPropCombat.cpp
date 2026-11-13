#include "DvorCharacter.h"
#include "DvorKnockable.h"
#include "DvorEnemy.h"
#include "DvorHands.h"
#include "DvorPropMotion.h"
#include "DvorWorldSetup.h"
#include "DvorDrivableCar.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "PhysicsEngine/PhysicsHandleComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"

bool ADvorKnockable::CanCarry() const
{return !bBroken&&!Holder.IsValid()&&Mass<=25&&Body->GetScaledBoxExtent().GetMax()<=65;}
void ADvorKnockable::SetHeld(AActor* Who)
{
 Holder=Who;ThrowOwner=Who;FlightTime=0;Reveal();
 Body->SetCollisionResponseToChannel(ECC_Pawn,Who?ECR_Ignore:ECR_Block);
 Body->SetEnableGravity(!Who);Body->WakeAllRigidBodies();
}
void ADvorKnockable::Throw(AActor* Who,const FVector& Velocity)
{
 SetHeld(nullptr);ThrowOwner=Who;FlightTime=5;PreviousPosition=GetActorLocation();Body->IgnoreActorWhenMoving(Who,true);
 Body->SetPhysicsLinearVelocity(Velocity);PreviousVelocity=Velocity;
 Body->SetPhysicsAngularVelocityInDegrees(FVector(40,240,80));
 UE_LOG(LogTemp,Display,TEXT("DVOR_PROP throw %s speed=%.0f mass=%.1f"),*OrigLabel,Velocity.Size(),Mass);
}
void ADvorKnockable::Tick(float Dt)
{
 Super::Tick(Dt);FlightTime=FMath::Max(0.f,FlightTime-Dt);
 if(!bBroken){
 if(FlightTime>0&&!Holder.IsValid()&&!PreviousPosition.IsNearlyZero()){
  FCollisionQueryParams Q(SCENE_QUERY_STAT(PropCCD),false,this);if(ThrowOwner.IsValid())Q.AddIgnoredActor(ThrowOwner.Get());FHitResult H;
  if(GetWorld()->SweepSingleByChannel(H,PreviousPosition,GetActorLocation(),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(FMath::Min(Body->GetScaledBoxExtent().GetMin(),15.0)),Q))Impact(H,PreviousVelocity);
 }
 PreviousPosition=GetActorLocation();PreviousVelocity=Body->GetPhysicsLinearVelocity();
}
}
void ADvorKnockable::OnBodyHit(UPrimitiveComponent*,AActor* Other,UPrimitiveComponent*,FVector,const FHitResult& Hit)
{if(Other&&Other!=ThrowOwner.Get()&&!Holder.IsValid()&&FlightTime>0)Impact(Hit,PreviousVelocity);}
void ADvorKnockable::Impact(const FHitResult& Hit,const FVector& Velocity)
{
 const double Now=GetWorld()->GetTimeSeconds();if(bBroken||Now-LastPush<.18||Velocity.Size()<180)return;
 LastPush=Now;const float Energy=.5f*Mass*FMath::Square(Velocity.Size()*.01f);
 const float Damage=FMath::Clamp(FMath::Sqrt(Energy)*2.5f,6.f,110.f);
 AActor* Target=Hit.GetActor();AActor* DamageOwner=ThrowOwner.IsValid()?ThrowOwner.Get():this;
 if(auto* E=Cast<ADvorEnemy>(Target)){UGameplayStatics::ApplyPointDamage(E,Damage,Velocity.GetSafeNormal(),Hit,DamageOwner->GetInstigatorController(),DamageOwner,nullptr);++ImpactHits;}
 else if(auto* P=Cast<ADvorCharacter>(Target)){P->ReceiveMeleeDamage(Damage,DamageOwner);P->ReceiveCombatImpulse(Velocity.GetClampedToMaxSize(370),.25f);++ImpactHits;}
 else if(auto* C=Cast<ADvorDrivableCar>(Target)){C->ReceiveImpact(Damage,Hit.ImpactPoint,Velocity,DamageOwner);++ImpactHits;}
 else if(auto* HitComp=Hit.GetComponent())if(HitComp->IsSimulatingPhysics())HitComp->AddImpulseAtLocation(Velocity*Mass*.35f,Hit.ImpactPoint);
 Integrity-=Damage;
 UE_LOG(LogTemp,Display,TEXT("DVOR_PROP contact %s target=%s damage=%.1f energy=%.1f"),*OrigLabel,*GetNameSafe(Target),Damage,Energy);
 const FString Kind=OrigLabel.ToLower()+Mesh->GetStaticMesh()->GetName().ToLower();
 const bool Glass=Kind.Contains(TEXT("bottle"))||Kind.Contains(TEXT("cup"))||Kind.Contains(TEXT("jar"));
 if(bBreakable&&(Integrity<=0||Energy>(Glass?10.f:160.f)))BreakApart(Velocity);
}
bool ADvorCharacter::PickupProp()
{
 FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(GrabProp),false,this);
 FVector From=Camera->GetComponentLocation();
 GetWorld()->SweepSingleByChannel(H,From,From+Camera->GetForwardVector()*205,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(7),Q);
 auto* K=Cast<ADvorKnockable>(H.GetActor());
 if(!K)if(auto* S=Cast<UStaticMeshComponent>(H.GetComponent()))if(S->Bounds.BoxExtent.GetMax()<=65)if(auto* Setup=ADvorWorldSetup::Get(this))K=Setup->MobilizeProp(S);
 if(!K||!K->CanCarry()){ShowHint(TEXT("Можно поднять свободный предмет до 25 кг"),1.5f);return false;}
 HeldProp=K;K->SetHeld(this);CancelStrike();bWeaponEquipped=false;bCombatBlocking=false;
 if(Hands)Hands->Interrupt(TEXT("prop"));
 PropHandle->GrabComponentAtLocationWithRotation(K->Body,NAME_None,K->GetActorLocation(),K->GetActorRotation());
 ++PropsPicked;ShowHint(TEXT("ЛКМ — удар предметом, ПКМ — бросить, F — отпустить"),4);
 UE_LOG(LogTemp,Display,TEXT("DVOR_PROP pickup %s"),*K->GetOrigLabel());return true;
}
void ADvorCharacter::ReleaseProp(bool bThrow)
{
 if(!HeldProp)return;auto* K=HeldProp.Get();PropHandle->ReleaseComponent();HeldProp=nullptr;PropSwing=-1;
 K->SetHeld(nullptr);
 if(bThrow){K->Throw(this,Camera->GetForwardVector()*FMath::Clamp(1250.f-K->GetMass()*16.f,700.f,1200.f)+GetVelocity()+FVector(0,0,80));++PropsThrown;}
}
bool ADvorCharacter::TickProps(float Dt)
{
 auto* PC=Cast<APlayerController>(Controller);if(!PC)return false;
 if(IsLying()||IsInCar()||CombatHealth<=0){ReleaseProp();return false;}
 if(FinisherTime>=0){
  FinisherTime+=Dt;auto* E=FinisherTarget.Get();
  // Keep the victim in front of the actual strike, even after a side-on pounce.
  if(E&&!FinisherContact){const FVector Chest=E->GetActorLocation()+FVector(0,0,45);const FRotator Aim=(Chest-Camera->GetComponentLocation()).Rotation();PC->SetControlRotation(FMath::RInterpTo(PC->GetControlRotation(),Aim,Dt,14.f));}
  if(KnifeView){const auto R=DvorPropMotion::KnifeAngle(FinisherTime);KnifeView->SetRelativeLocationAndRotation(DvorPropMotion::KnifeHand(FinisherTime)+R.Vector()*8,R);}
  if(!FinisherContact&&FinisherTime>.39f){FinisherContact=true;
   if(E&&!E->IsDown()&&FVector::Dist2D(E->GetActorLocation(),GetActorLocation())<200){E->BreakHold();UGameplayStatics::ApplyDamage(E,180,Controller,this,nullptr);++Finishers;ImpactFeedback=2;}
  }
  if(FinisherTime>.95f||!E){FinisherTime=-1;if(KnifeView)KnifeView->SetVisibility(false);FinisherTarget.Reset();ApplySpeed();}
  return true;
 }
 if(Grabber.IsValid()&&PC->WasInputKeyJustPressed(EKeys::R)){
  FinisherTarget=Grabber;FinisherTime=0;FinisherContact=false;CancelStrike();
  if(!KnifeView){KnifeView=NewObject<UStaticMeshComponent>(this,TEXT("FinisherKnife"));AddInstanceComponent(KnifeView);KnifeView->SetupAttachment(Camera);KnifeView->RegisterComponent();
   auto* M=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/SovietKitchen/Meshes/Objects/Knife03.Knife03"));KnifeView->SetStaticMesh(M);KnifeView->SetCollisionEnabled(ECollisionEnabled::NoCollision);
   if(M)KnifeView->SetRelativeScale3D(FVector(28.f/FMath::Max(1.f,M->GetBounds().BoxExtent.GetMax()*2)));KnifeView->SetCastShadow(false);
  }KnifeView->SetHiddenInGame(false);KnifeView->SetBoundsScale(3.f);KnifeView->SetVisibility(true);if(Hands)Hands->PlayPunch(true);return true;
 }
 if(PC->WasInputKeyJustPressed(EKeys::F)&&!Grabber.IsValid()&&!IsInSeat()&&!IsParkouring()){
  if(HeldProp)ReleaseProp(false);else PickupProp();
 }
 if(!HeldProp)return false;
 if(HeldProp->IsBroken()||FVector::Dist(HeldProp->GetActorLocation(),Camera->GetComponentLocation())>250){ReleaseProp();return false;}
 if(PC->WasInputKeyJustPressed(EKeys::RightMouseButton)){ReleaseProp(true);return true;}
 if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton)&&PropSwing<0){PropSwing=0;PropContact=false;if(Hands)Hands->PlayPunch(true);}
 FVector Local(85,22,-24);FRotator R=Camera->GetComponentRotation();
 if(PropSwing>=0){
  float Prev=PropSwing;PropSwing+=Dt;
  float Arc=FMath::Sin(FMath::Clamp(PropSwing/.72f,0.f,1.f)*PI);
  Local.X+=Arc*45;Local.Y-=Arc*58;R.Yaw-=Arc*65;
  if(!PropContact&&Prev<.39f&&PropSwing>=.19f){
   FVector A=Camera->GetComponentLocation()+Camera->GetForwardVector()*40;
   FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(PropSwing),false,this);Q.AddIgnoredActor(HeldProp);
   if(GetWorld()->SweepSingleByChannel(H,A,A+Camera->GetForwardVector()*125,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(26),Q)){
    HeldProp->ThrowOwner=this;HeldProp->Impact(H,Camera->GetForwardVector()*850);PropContact=true;++PropStrikes;ImpactFeedback=1.2f;
   }
  }
  if(PropSwing>.72f)PropSwing=-1;
 }
 PropHandle->SetTargetLocationAndRotation(Camera->GetComponentTransform().TransformPosition(Local),R);
 CombatStamina=FMath::Min(100.f,CombatStamina+Dt*12);return true;
}
