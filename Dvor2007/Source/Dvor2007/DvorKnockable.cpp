#include "DvorKnockable.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "GameFramework/Pawn.h"
#include "DvorCharacter.h"
#include "DvorEnemy.h"
#include "DvorDrivableCar.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

ADvorKnockable::ADvorKnockable()
{
	PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.TickGroup=TG_PrePhysics;
	Body = CreateDefaultSubobject<UBoxComponent>(TEXT("Body"));
	RootComponent = Body;
	Body->SetMobility(EComponentMobility::Movable);
	Body->SetCollisionProfileName(TEXT("PhysicsActor"));
	Body->SetGenerateOverlapEvents(false);
	Body->SetCanEverAffectNavigation(false);
	Body->SetHiddenInGame(true);
	Body->BodyInstance.bUseCCD=true; Body->SetNotifyRigidBodyCollision(true);
	Body->BodyInstance.bStartAwake = false;
	Body->BodyInstance.bGenerateWakeEvents = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Body);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->SetGenerateOverlapEvents(false);
	Tags.Add(TEXT("DvorKnockable"));
}

AActor* ADvorKnockable::GetSourceActor() const
{
	const UStaticMeshComponent* Src = Source.Get();
	return Src ? Src->GetOwner() : nullptr;
}

void ADvorKnockable::SetupFrom(UStaticMeshComponent* Src, float MassKg)
{
	if (!Src || !Src->GetStaticMesh()) return;
	Source = Src;
	bBreakable=Src->GetOwner()&&Src->GetOwner()->ActorHasTag(TEXT("Breakable"));
	OrigLabel = Src->GetOwner() ? Src->GetOwner()->GetActorNameOrLabel() : Src->GetName();
	UStaticMesh* SM = Src->GetStaticMesh();
	const FTransform X = Src->GetComponentTransform();
	const FVector S = X.GetScale3D();
	const FBox LB = SM->GetBoundingBox();
	const FVector C = LB.GetCenter();
	const FVector Ext = (LB.GetExtent() * S.GetAbs()).ComponentMax(FVector(2.f));
	Body->SetBoxExtent(Ext, false);
	Mesh->SetStaticMesh(SM);
	for (int32 i = 0; i < Src->GetNumMaterials(); ++i) Mesh->SetMaterial(i, Src->GetMaterial(i));
	Mesh->SetRelativeLocationAndRotation(-(C * S), FRotator::ZeroRotator);
	Mesh->SetRelativeScale3D(S);
	Mesh->SetCastShadow(Src->CastShadow);
	Mesh->SetVisibility(false, false);

 const FString Kind=OrigLabel.ToLower();
 bBreakable=bBreakable||Kind.Contains(TEXT("bottle"))||Kind.Contains(TEXT("crate"))||Kind.Contains(TEXT("chair"))||Kind.Contains(TEXT("cup"))||Kind.Contains(TEXT("jar"))||Kind.Contains(TEXT("carton"));
 Integrity=Kind.Contains(TEXT("bottle"))||Kind.Contains(TEXT("cup"))||Kind.Contains(TEXT("jar"))?20.f:100.f;
 Mass = MassKg;
	Body->SetMassOverrideInKg(NAME_None, Mass, true);
	Body->SetLinearDamping(0.12f);
	Body->SetAngularDamping(0.5f);
}

FTransform ADvorKnockable::SpawnXf(const UStaticMeshComponent* Src)
{
	const FTransform X = Src->GetComponentTransform();
	const FVector C = Src->GetStaticMesh() ? Src->GetStaticMesh()->GetBoundingBox().GetCenter() : FVector::ZeroVector;
	return FTransform(X.GetRotation(), X.TransformPosition(C) + FVector(0.f, 0.f, 1.f));
}

bool ADvorKnockable::ValidatePlacement(FString* Why) const
{
	UWorld* W = GetWorld();
	if (!W || !Body) return false;
	const FVector Ext = Body->GetScaledBoxExtent();
	const FVector C = Body->GetComponentLocation();
	const FQuat Q = Body->GetComponentQuat();
	FCollisionQueryParams P(SCENE_QUERY_STAT(DvorKnockPlace), false, this);
	if (UStaticMeshComponent* Src = Source.Get()) P.AddIgnoredActor(Src->GetOwner());
	// 1) interpenetration: shrunken box, lifted 3 cm so the ground contact itself does not count
	const FVector Shrunk = (Ext * 0.85f - FVector(1.f)).ComponentMax(FVector(1.f));
	TArray<FOverlapResult> Ov;
	FCollisionObjectQueryParams OQ; OQ.AddObjectTypesToQuery(ECC_WorldStatic); OQ.AddObjectTypesToQuery(ECC_WorldDynamic); OQ.AddObjectTypesToQuery(ECC_PhysicsBody);
	if (W->OverlapMultiByObjectType(Ov, C + FVector(0.f, 0.f, 3.f), Q, OQ, FCollisionShape::MakeBox(Shrunk), P))
	{
		for (const FOverlapResult& O : Ov)
		{
			const UPrimitiveComponent* OC = O.GetComponent();
			if (!OC || OC->GetCollisionResponseToChannel(ECC_PhysicsBody) != ECR_Block) continue;   // triggers, volumes
			if (Cast<APawn>(O.GetActor())) continue;
			if (Why) *Why = FString::Printf(TEXT("inside %s"), *GetNameSafe(O.GetActor()));
			return false;
		}
	}
	// 2) resting on the ground: bottom of the box within 6 cm of a blocking surface
	const float Bottom = C.Z - FMath::Abs(Q.RotateVector(FVector(0.f, 0.f, Ext.Z)).Z) - FMath::Abs(Q.RotateVector(FVector(Ext.X, 0.f, 0.f)).Z) - FMath::Abs(Q.RotateVector(FVector(0.f, Ext.Y, 0.f)).Z);
	FHitResult H;
	if (!W->LineTraceSingleByChannel(H, FVector(C.X, C.Y, Bottom + 8.f), FVector(C.X, C.Y, Bottom - 30.f), ECC_WorldStatic, P) || Bottom - H.ImpactPoint.Z > 6.f)
	{
		if (Why) *Why = TEXT("not on the ground");
		return false;
	}
	return true;
}

void ADvorKnockable::Activate()
{
	HomeLoc = GetActorLocation();
	if (UStaticMeshComponent* Src = Source.Get())
	{
		Src->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	Body->OnComponentWake.AddDynamic(this, &ADvorKnockable::OnBodyWake);
 Body->OnComponentHit.AddDynamic(this,&ADvorKnockable::OnBodyHit);
	Body->SetSimulatePhysics(true);
	Body->PutRigidBodyToSleep();
}

void ADvorKnockable::OnBodyWake(UPrimitiveComponent* Comp, FName Bone) { Reveal(); }

void ADvorKnockable::Reveal()
{
	if (bRevealed) return;
	bRevealed = true;
	Mesh->SetVisibility(true, false);
	if (UStaticMeshComponent* Src = Source.Get())
	{
		Src->SetVisibility(false, false);
		Src->SetHiddenInGame(true);
	}
}

bool ADvorKnockable::Push(const FVector& DeltaV, const FVector& AngDeltaDeg, double Now, float Cooldown)
{
	if (Now - LastPush < Cooldown || !Body->IsSimulatingPhysics()) return false;
	LastPush = Now;
	++Hits;
	Reveal();
	// Launch impulses do not break props: fracture is evaluated at actual contact.
 FlightTime=FMath::Max(FlightTime,2.f);
	Body->WakeAllRigidBodies();
	Body->AddImpulse(DeltaV, NAME_None, true);
	Body->AddAngularImpulseInDegrees(AngDeltaDeg, NAME_None, true);
	return true;
}

float ADvorKnockable::GetDisplacement() const { return FVector::Dist(GetActorLocation(), HomeLoc); }
// (safety net: ADvorWorldSetup ticks at 4 Hz and reveals any stand-in that moved without a wake event)

void ADvorKnockable::BreakApart(const FVector& Velocity)
{
 bBroken=true;Mesh->SetVisibility(false);Body->SetSimulatePhysics(false);Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 UStaticMesh* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
 const FString Kind=OrigLabel.ToLower()+Mesh->GetStaticMesh()->GetName().ToLower();
 const bool Glass=Kind.Contains(TEXT("bottle"))||Kind.Contains(TEXT("cup"))||Kind.Contains(TEXT("jar"));
 UStaticMesh* Fragment=Glass?LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Dvor2007/FX/S24/SM_GlassShard.SM_GlassShard")):Cube;
 const int32 Count=Glass?11:7;
 if(auto* Sound=LoadObject<USoundBase>(nullptr,Glass?TEXT("/Game/Dvor2007/Audio/S24/S_BottleBreak.S_BottleBreak"):TEXT("/Game/Dvor2007/Audio/S_MeleeHard.S_MeleeHard")))UGameplayStatics::PlaySoundAtLocation(this,Sound,GetActorLocation(),.7f);
 const FVector Ext=Body->GetScaledBoxExtent();
 for(int32 I=0;I<Count;++I){
   FVector Off(FMath::FRandRange(-Ext.X*.8f,Ext.X*.8f),FMath::FRandRange(-Ext.Y*.7f,Ext.Y*.7f),FMath::FRandRange(-Ext.Z*.5f,Ext.Z*.5f));
   AStaticMeshActor* Piece=GetWorld()->SpawnActor<AStaticMeshActor>(GetActorLocation()+GetActorQuat().RotateVector(Off),GetActorRotation());
   if(!Piece)continue;auto* C=Piece->GetStaticMeshComponent();C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Fragment?Fragment:Cube);
   C->SetMaterial(0,Mesh->GetMaterial(0));C->SetWorldScale3D(Glass?FVector(FMath::FRandRange(.65f,1.5f)):FVector(FMath::Clamp(Ext.X*.006f,.18f,.7f),.055f,.065f));
   C->SetCollisionProfileName(TEXT("PhysicsActor"));C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);C->SetMassOverrideInKg(NAME_None,FMath::Clamp(Mass/Count,.04f,15.f));C->SetSimulatePhysics(true);
   C->AddImpulse(Velocity*FMath::FRandRange(.45f,.85f)+FVector(0,0,FMath::FRandRange(80.f,190.f)),NAME_None,true);
   C->AddAngularImpulseInDegrees(FVector(FMath::FRandRange(-150.f,150.f),FMath::FRandRange(-150.f,150.f),70),NAME_None,true);Piece->SetLifeSpan(45);
 }
 UE_LOG(LogTemp,Display,TEXT("DVOR_BREAK %s speed=%.0f"),*OrigLabel,Velocity.Size2D());SetLifeSpan(46);
}
