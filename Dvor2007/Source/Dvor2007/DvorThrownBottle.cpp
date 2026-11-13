#include "DvorThrownBottle.h"
#include "DvorCharacter.h"
#include "DvorDrivableCar.h"
#include "DvorBloodFX.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"
#include "Sound/SoundBase.h"
#include "Materials/MaterialInterface.h"
int32 ADvorThrownBottle::Launched=0;
int32 ADvorThrownBottle::Shattered=0;
int32 ADvorThrownBottle::PlayerHits=0;
ADvorThrownBottle::ADvorThrownBottle()
{
 PrimaryActorTick.bCanEverTick=true;InitialLifeSpan=18;
 Bottle=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Bottle"));RootComponent=Bottle;
 Bottle->SetCollisionEnabled(ECollisionEnabled::NoCollision);Bottle->SetCanEverAffectNavigation(false);
 static ConstructorHelpers::FObjectFinder<UStaticMesh> B(TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/beer_bottle_empty_nolabel/SM_beer_bottle_empty_nolabel.SM_beer_bottle_empty_nolabel"));
 if(B.Succeeded())Bottle->SetStaticMesh(B.Object);
 Shards=CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Glass"));Shards->SetupAttachment(Bottle);
 Shards->SetCollisionEnabled(ECollisionEnabled::NoCollision);Shards->SetCastShadow(false);Shards->SetCanEverAffectNavigation(false);
 Shards->SetAbsolute(true,true,true);
}
void ADvorThrownBottle::FitBottle(UStaticMeshComponent* C)
{
 if(C&&C->GetStaticMesh()){
  const float H=C->GetStaticMesh()->GetBounds().BoxExtent.Z*2;
  C->SetRelativeScale3D(FVector(24.f/FMath::Max(H,1.f)));
 }
}
void ADvorThrownBottle::Launch(FVector Velocity)
{
 V=Velocity;FitBottle(Bottle);++Launched;
 Shards->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Dvor2007/FX/S24/SM_GlassShard.SM_GlassShard")));
 if(auto* M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/beer_bottle_empty_nolabel/beer_glass_brown.beer_glass_brown")))Shards->SetMaterial(0,M);
 UE_LOG(LogTemp,Display,TEXT("DVOR_BOTTLE launch owner=%s v=%s"),*GetNameSafe(GetOwner()),*V.ToString());
}
void ADvorThrownBottle::Break(const FHitResult& H)
{
 Broken=true;Age=0;Patch=H.ImpactPoint;Bottle->SetVisibility(false);++Shattered;
 FCollisionQueryParams Q(SCENE_QUERY_STAT(GlassGround),false,this);Q.AddIgnoredActor(GetOwner());
 if(auto* P=Cast<ADvorCharacter>(H.GetActor())){
  ++PlayerHits;const int32 Blocks=P->Blocks;P->ReceiveMeleeDamage(11,GetOwner());
  if(P->Blocks==Blocks)if(auto* FX=GetWorld()->SpawnActor<ADvorBloodFX>(H.ImpactPoint,FRotator::ZeroRotator))FX->Burst(V*.15f,nullptr,10,P);
  Q.AddIgnoredActor(P);
 }else if(auto* Car=Cast<ADvorDrivableCar>(H.GetActor()))Car->ReceiveImpact(9,H.ImpactPoint,V,GetOwner());
 else if(auto* C=H.GetComponent())if(C->IsSimulatingPhysics())C->AddImpulseAtLocation(V*2,H.ImpactPoint);
 FHitResult Floor;
 if(GetWorld()->LineTraceSingleByChannel(Floor,Patch+FVector(0,0,30),Patch-FVector(0,0,250),ECC_WorldStatic,Q)&&Floor.ImpactNormal.Z>.7f){Patch=Floor.ImpactPoint;Grounded=true;}
 for(int32 i=0;i<9;++i){
  FShard S;S.P=H.ImpactPoint+H.ImpactNormal*6;
  S.V=V*.12f+FVector(FMath::FRandRange(-160.f,160.f),FMath::FRandRange(-160.f,160.f),FMath::FRandRange(90.f,210.f));
  S.R=FRotator(FMath::FRand()*180,FMath::FRand()*360,FMath::FRand()*180);Pieces.Add(S);
  Shards->AddInstance(FTransform(S.R,S.P,FVector(FMath::FRandRange(.65f,1.3f))),true);
 }
 if(auto* S=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/S24/S_BottleBreak.S_BottleBreak")))UGameplayStatics::PlaySoundAtLocation(this,S,H.ImpactPoint,.55f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_BOTTLE break target=%s grounded=%d"),*GetNameSafe(H.GetActor()),Grounded);
}
void ADvorThrownBottle::Tick(float Dt)
{
 Super::Tick(Dt);Age+=Dt;FCollisionQueryParams Q(SCENE_QUERY_STAT(ThrownGlass),false,this);Q.AddIgnoredActor(GetOwner());
 if(!Broken){
  float Left=FMath::Min(Dt,.25f);
  while(Left>0){float S=FMath::Min(Left,1.f/120);Left-=S;
   FVector From=GetActorLocation(),To=From+V*S+FVector(0,0,-490*S*S);FHitResult H;
   if(GetWorld()->SweepSingleByChannel(H,From,To,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(4),Q)){Break(H);break;}
   SetActorLocation(To);V.Z-=980*S;
  }
  if(!Broken)AddActorLocalRotation(FRotator(Dt*600,Dt*70,0));return;
 }
 if(auto* P=UGameplayStatics::GetPlayerPawn(this,0))Q.AddIgnoredActor(P);
 for(int32 i=0;i<Pieces.Num();++i){auto& S=Pieces[i];if(S.Rest)continue;
  const float Step=FMath::Min(Dt,.04f);FVector Next=S.P+S.V*Step;FHitResult H;
  if(GetWorld()->LineTraceSingleByChannel(H,S.P,Next,ECC_Visibility,Q)){S.P=H.ImpactPoint+H.ImpactNormal*.4f;S.Rest=true;S.R.Pitch=0;S.R.Roll=0;}
  else {S.P=Next;S.V.Z-=980*Step;S.R.Pitch+=Dt*500;}
  Shards->UpdateInstanceTransform(i,FTransform(S.R,S.P,FVector(1)),true,false,true);
 }
 if(Age<3)Shards->MarkRenderStateDirty();
 HazardT-=Dt;
 if(Grounded&&Age>1&&Age<12&&HazardT<=0){
  HazardT=.8f;
  if(auto* P=Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(this,0)))
   if(!P->IsInCar()&&!P->IsLying()&&FVector::Dist2D(P->GetActorLocation(),Patch)<40&&FMath::Abs(P->GetActorLocation().Z-Patch.Z-88)<14)
    P->ReceiveMeleeDamage(1.5f,GetOwner());
 }
 if(Age>15)Destroy();
}
