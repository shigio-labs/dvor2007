#include "DvorRain.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"
#include "Kismet/GameplayStatics.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"

ADvorRain::ADvorRain()
{
	PrimaryActorTick.bCanEverTick = true;
	Drops = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Drops"));
	SetRootComponent(Drops);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cyl(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Cyl.Succeeded()) Drops->SetStaticMesh(Cyl.Object);
	Drops->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Drops->SetCastShadow(false);
	Drops->SetMobility(EComponentMobility::Movable);
	Drops->bAffectDistanceFieldLighting = false;
	Drops->SetVisibleInRayTracing(false);
	Splashes = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Splashes"));
	Splashes->SetupAttachment(Drops);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sph(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sph.Succeeded()) Splashes->SetStaticMesh(Sph.Object);
	Splashes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Splashes->SetCastShadow(false);
	Splashes->SetMobility(EComponentMobility::Movable);
	Splashes->bAffectDistanceFieldLighting = false;
	Splashes->SetVisibleInRayTracing(false);
	Splashes->SetUsingAbsoluteLocation(true); Splashes->SetUsingAbsoluteRotation(true); Splashes->SetUsingAbsoluteScale(true);
	Rng.Initialize(2007);
}

void ADvorRain::BeginPlay()
{
	Super::BeginPlay();
	if (DropMaterial) Drops->SetMaterial(0, DropMaterial);
	Drops->ClearInstances();
	Pos.SetNum(NumDrops); KillZ.SetNum(NumDrops); Live.SetNum(NumDrops); Xf.SetNum(NumDrops); HitSurface.SetNum(NumDrops);
	if (SplashMaterial) Splashes->SetMaterial(0, SplashMaterial); else if (DropMaterial) Splashes->SetMaterial(0, DropMaterial);
	Splashes->ClearInstances();
	SplashPos.Init(FVector::ZeroVector, NumSplashes); SplashAge.Init(1000.f, NumSplashes); SplashXf.SetNum(NumSplashes);
	{ TArray<FTransform> S0; S0.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), NumSplashes); Splashes->AddInstances(S0, false, true); }
	TArray<FTransform> Init; Init.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), NumDrops);
	Drops->AddInstances(Init, false, true);
	FVector C = GetActorLocation();
	if (APlayerCameraManager* PCM = UGameplayStatics::GetPlayerCameraManager(this, 0)) C = PCM->GetCameraLocation();
	for (int32 i = 0; i < NumDrops; ++i) Respawn(i, C, true);
}

void ADvorRain::Respawn(int32 i, const FVector& Center, bool bAnyHeight)
{
	++Respawns;
	const float Ang = Rng.FRandRange(0.f, 2.f * PI);
	const float R = Radius * FMath::Sqrt(Rng.FRand());
	const float Z = Center.Z + (bAnyHeight ? Rng.FRandRange(-Height * 0.4f, Height) : Rng.FRandRange(Height * 0.6f, Height));
	const FVector P(Center.X + FMath::Cos(Ang) * R, Center.Y + FMath::Sin(Ang) * R, Z);
	Pos[i] = P;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorRain), false, this);
	if (APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0)) Q.AddIgnoredActor(Pawn);
	FHitResult Up;
	// Cover/kill tests follow the actual (wind-slanted) fall direction; cover is traced from the sky down to the drop so a start inside geometry cannot miss the roof.
	const FVector FallDir = FVector(Wind.X, Wind.Y, -FallSpeed).GetSafeNormal();
	const bool bCovered = GetWorld()->LineTraceSingleByChannel(Up, P - FallDir * 6000.f, P, ECC_Visibility, Q);
	FHitResult Down;
	const bool bHit = GetWorld()->LineTraceSingleByChannel(Down, P, P + FallDir * 9000.f, ECC_Visibility, Q);
	KillZ[i] = bHit ? Down.ImpactPoint.Z : P.Z - 8000.f;
	HitSurface[i] = bHit ? 1 : 0;
	Live[i] = bCovered ? 0 : 1;
}

void ADvorRain::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Pos.Num() != NumDrops) return;
	FVector C = GetActorLocation();
	if (APlayerCameraManager* PCM = UGameplayStatics::GetPlayerCameraManager(this, 0)) C = PCM->GetCameraLocation();
	const FVector Vel = FVector(Wind.X, Wind.Y, -FallSpeed);
	const FQuat Rot = FRotationMatrix::MakeFromZ(-Vel.GetSafeNormal()).ToQuat();
	const float R2 = Radius * Radius;
	ActiveCount = 0;
	for (int32 i = 0; i < NumDrops; ++i)
	{
		Pos[i] += Vel * DeltaSeconds;
		const FVector D = Pos[i] - C;
		if (Pos[i].Z < KillZ[i] || (D.X * D.X + D.Y * D.Y) > R2 || D.Z > Height * 1.2f)
		{
			// stage8: splash where a visible drop reached a real surface close to the camera
			if (Pos[i].Z < KillZ[i] && Live[i] && HitSurface[i] && NumSplashes > 0 && (D.X * D.X + D.Y * D.Y) < SplashRadius * SplashRadius)
			{
				SplashPos[SplashNext] = FVector(Pos[i].X, Pos[i].Y, KillZ[i] + 0.4f); SplashAge[SplashNext] = 0.f;
				SplashNext = (SplashNext + 1) % NumSplashes; ++SplashSpawned;
			}
			Respawn(i, C, false);
		}
		if (Live[i]) { ++ActiveCount; Xf[i] = FTransform(Rot, Pos[i], DropScale); }
		else { Xf[i] = FTransform(FQuat::Identity, Pos[i], FVector::ZeroVector); }
	}
	Drops->BatchUpdateInstancesTransforms(0, Xf, true, true, true);
	if (SplashXf.Num() == NumSplashes && NumSplashes > 0)
	{
		for (int32 k = 0; k < NumSplashes; ++k)
		{
			SplashAge[k] += DeltaSeconds;
			const float A = SplashAge[k] / FMath::Max(0.01f, SplashLife);
			if (A < 1.f) { const float R = FMath::Lerp(0.012f, 0.055f, A); SplashXf[k] = FTransform(FQuat::Identity, SplashPos[k], FVector(R, R, 0.0035f * (1.f - A))); }
			else SplashXf[k] = FTransform(FQuat::Identity, SplashPos[k], FVector::ZeroVector);
		}
		Splashes->BatchUpdateInstancesTransforms(0, SplashXf, true, true, true);
	}
}
