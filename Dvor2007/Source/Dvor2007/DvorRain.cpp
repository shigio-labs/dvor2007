#include "DvorRain.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"
#include "Kismet/GameplayStatics.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "DvorScreenFilter.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"

// Rain pass: the streaks used to have one flat brightness everywhere; now the lamps and the sky light them (they flare
// in a lamp's cone and go dark between the lamps), with a little glow of their own kept so they never vanish.
static TAutoConsoleVariable<float> CVarRainLit(TEXT("dvor.rain.lit"), 0.55f, TEXT("Rain: how much of the light that falls on them the streaks and splashes give back (0 = the old flat rain)."));
static TAutoConsoleVariable<float> CVarRainGlow(TEXT("dvor.rain.glow"), 0.05f, TEXT("Rain: the streaks' own brightness, whatever the light (the old rain had 0.32)."));
static TAutoConsoleVariable<float> CVarRainOpacity(TEXT("dvor.rain.opacity"), 0.18f, TEXT("Rain: how solid a streak is (the old rain had 0.2)."));
// A streak 3.5 mm wide is thinner than a pixel a few steps away and the picture loses it; wider, longer, and more of them
// near the eye (the fog hides the far ones anyway).
static TAutoConsoleVariable<float> CVarRainWidth(TEXT("dvor.rain.width"), 0.45f, TEXT("Rain: width of a streak, cm (0 = as placed in the level, 0.35)."));
static TAutoConsoleVariable<float> CVarRainLength(TEXT("dvor.rain.length"), 65.f, TEXT("Rain: length of a streak, cm (0 = as placed in the level, 34)."));
static TAutoConsoleVariable<float> CVarRainRadius(TEXT("dvor.rain.radius"), 1500.f, TEXT("Rain: the drops fall within this distance of the eye, cm (0 = as placed in the level, 2200)."));
static TAutoConsoleVariable<float> CVarRainHeight(TEXT("dvor.rain.height"), 1100.f, TEXT("Rain: and from this height above it, cm (0 = as placed in the level, 1400)."));
static TAutoConsoleVariable<float> CVarRainLens(TEXT("dvor.rain.lens"), 1.0f, TEXT("Rain: drops on the lens while looking up into the rain, 0..1.5 (0 = none)."));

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
	DropMid = Drops->GetMaterial(0) ? Drops->CreateDynamicMaterialInstance(0) : nullptr;
	Drops->ClearInstances();
	Pos.SetNum(NumDrops); KillZ.SetNum(NumDrops); Live.SetNum(NumDrops); Xf.SetNum(NumDrops); HitSurface.SetNum(NumDrops);
	if (SplashMaterial) Splashes->SetMaterial(0, SplashMaterial); else if (DropMaterial) Splashes->SetMaterial(0, DropMaterial);
	SplashMid = Splashes->GetMaterial(0) ? Splashes->CreateDynamicMaterialInstance(0) : nullptr;
	PushMaterialNumbers();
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

void ADvorRain::PushMaterialNumbers()
{
	const float Lit = CVarRainLit.GetValueOnGameThread(), Glow = CVarRainGlow.GetValueOnGameThread(), Op = CVarRainOpacity.GetValueOnGameThread();
	const float Sig = Lit * 7.f + Glow * 13.f + Op * 29.f;
	if (FMath::IsNearlyEqual(Sig, MatSig, 1e-5f)) return;
	MatSig = Sig;
	if (DropMid) { DropMid->SetScalarParameterValue(TEXT("Lit"), Lit); DropMid->SetScalarParameterValue(TEXT("Brightness"), Glow); DropMid->SetScalarParameterValue(TEXT("Opacity"), Op); }
	if (SplashMid) { SplashMid->SetScalarParameterValue(TEXT("Lit"), Lit); SplashMid->SetScalarParameterValue(TEXT("Brightness"), Glow * 1.2f); }
}

void ADvorRain::TickLens(float Dt, const FVector& Cam, float CamPitch)
{
	// under the open sky? looked for along the way the rain falls, a few times a second
	SkyT -= Dt;
	if (SkyT <= 0.f)
	{
		SkyT = 0.15f;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorRainSky), false, this);
		if (APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0)) Q.AddIgnoredActor(Pawn);
		const FVector FallDir = FVector(Wind.X, Wind.Y, -FallSpeed).GetSafeNormal();
		bSkyOpen = !IsHidden() && !GetWorld()->LineTraceTestByChannel(Cam, Cam - FallDir * 4000.f, ECC_Visibility, Q);
	}
	// a few drops find the lens even when the hero looks ahead; turned up into the rain it gets wet in two seconds,
	// and under a roof it dries in four or five
	// no drops while the hero looks at his feet: the lens faces the ground then
	const float Up = FMath::Clamp((CamPitch + 6.f) / 50.f, 0.f, 1.f);
	const float Target = bSkyOpen ? Up : 0.f;
	LensWet = FMath::FInterpConstantTo(LensWet, Target, Dt, Target > LensWet ? 0.55f : 0.22f);
	if (!Filter.IsValid())
		if (APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0)) Filter = Pawn->FindComponentByClass<UDvorScreenFilter>();
	if (UDvorScreenFilter* F = Filter.Get()) F->SetLensRain(LensWet * FMath::Clamp(CVarRainLens.GetValueOnGameThread(), 0.f, 1.5f));
}

void ADvorRain::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Pos.Num() != NumDrops) return;
	// the numbers of the level, unless the console says otherwise
	if (BuiltRadius < 0.f) { BuiltRadius = Radius; BuiltHeight = Height; BuiltScale = DropScale; }
	const float Wd = CVarRainWidth.GetValueOnGameThread(), Ln = CVarRainLength.GetValueOnGameThread(), Rd = CVarRainRadius.GetValueOnGameThread(), Hg = CVarRainHeight.GetValueOnGameThread();
	Radius = Rd > 0.f ? Rd : BuiltRadius; Height = Hg > 0.f ? Hg : BuiltHeight;
	DropScale = FVector(Wd > 0.f ? Wd * 0.01f : BuiltScale.X, Wd > 0.f ? Wd * 0.01f : BuiltScale.Y, Ln > 0.f ? Ln * 0.01f : BuiltScale.Z);
	FVector C = GetActorLocation();
	float CamPitch = 0.f;
	if (APlayerCameraManager* PCM = UGameplayStatics::GetPlayerCameraManager(this, 0)) { C = PCM->GetCameraLocation(); CamPitch = FRotator::NormalizeAxis(PCM->GetCameraRotation().Pitch); }
	PushMaterialNumbers();
	TickLens(DeltaSeconds, C, CamPitch);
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
