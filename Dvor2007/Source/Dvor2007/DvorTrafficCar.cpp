#include "DvorTrafficCar.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "UObject/ConstructorHelpers.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/Pawn.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

static UStaticMesh* DvorCarMesh(const TCHAR* Name)
{
	ConstructorHelpers::FObjectFinder<UStaticMesh> F(*FString::Printf(TEXT("/Game/Dvor2007/ThirdParty/car_vaz2104/%s.%s"), Name, Name));
	return F.Succeeded() ? F.Object : nullptr;
}

ADvorTrafficCar::ADvorTrafficCar()
{
	PrimaryActorTick.bCanEverTick = true;
	Tags.Add(TEXT("DvorCar"));
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetupAttachment(Root);
	Box->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Box->SetCanEverAffectNavigation(false);
	Visual = CreateDefaultSubobject<USceneComponent>(TEXT("Visual"));
	Visual->SetupAttachment(Root);
	Visual->SetRelativeRotation(FRotator(0.f, -90.f, 0.f)); // mesh +Y (headlights) -> actor +X

	auto MakePart = [this](const TCHAR* MeshName, USceneComponent* Parent, const FVector& Offset)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Part_%s"), MeshName));
		C->SetupAttachment(Parent);
		if (UStaticMesh* M = DvorCarMesh(MeshName)) C->SetStaticMesh(M);
		C->SetRelativeLocation(Offset);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetGenerateOverlapEvents(false);
		Parts.Add(C);
		return C;
	};
	MakePart(TEXT("Plane"), Visual, FVector::ZeroVector);
	MakePart(TEXT("glass_1_001"), Visual, FVector::ZeroVector);
	MakePart(TEXT("light"), Visual, FVector::ZeroVector);
	const TCHAR* WheelNames[4] = { TEXT("Wheel_2"), TEXT("Wheel_2_001"), TEXT("Wheel_2_002"), TEXT("Wheel_2_003") };
	const TCHAR* CapNames[4] = { TEXT("cap_wheel_001"), TEXT("cap_wheel"), TEXT("cap_wheel_003"), TEXT("cap_wheel_002") };
	const FVector Fallback[4] = { FVector(47.95f, -66.2f, 19.3f), FVector(47.95f, 96.7f, 19.3f), FVector(-47.05f, 96.7f, 19.3f), FVector(-47.05f, -66.2f, 19.3f) };
	for (int32 i = 0; i < 4; ++i)
	{
		FVector Cn = Fallback[i];
		if (UStaticMesh* WM = DvorCarMesh(WheelNames[i]))
		{
			const FBox B = WM->GetBoundingBox();
			Cn = B.GetCenter();
			if (i == 0) WheelR = B.GetExtent().Z;
		}
		USceneComponent* P = CreateDefaultSubobject<USceneComponent>(*FString::Printf(TEXT("WheelPivot%d"), i));
		P->SetupAttachment(Visual);
		P->SetRelativeLocation(Cn);
		WheelPivots.Add(P);
		MakePart(WheelNames[i], P, -Cn);
		MakePart(CapNames[i], P, -Cn);
	}
	if (UStaticMesh* Body = DvorCarMesh(TEXT("Plane")))
	{
		const FBox B = Body->GetBoundingBox();
		MeshMin = FVector(B.Min.X, B.Min.Y, -1.4f);
		MeshMax = B.Max;
	}
	auto MakeLight = [this](const TCHAR* N)
	{
		USpotLightComponent* L = CreateDefaultSubobject<USpotLightComponent>(N);
		L->SetupAttachment(Root);
		L->SetIntensityUnits(ELightUnits::Lumens);
		L->SetIntensity(900.f);
		L->SetAttenuationRadius(2200.f);
		L->SetInnerConeAngle(16.f);
		L->SetOuterConeAngle(34.f);
		L->SetLightColor(FLinearColor(1.f, 0.86f, 0.66f));
		L->SetCastShadows(false);
		L->SetRelativeRotation(FRotator(-7.f, 0.f, 0.f));
		return L;
	};
	LightL = MakeLight(TEXT("HeadlightL"));
	LightR = MakeLight(TEXT("HeadlightR"));
}

void ADvorTrafficCar::OnConstruction(const FTransform& Xf)
{
	Super::OnConstruction(Xf);
	const float Sc = VisualScale;
	Visual->SetRelativeScale3D(FVector(Sc));
	const float CenterY = 0.5f * (MeshMin.Y + MeshMax.Y) * Sc; // along actor X
	Box->SetRelativeLocation(FVector(CenterY, 0.f, 0.5f * (MeshMin.Z + MeshMax.Z) * Sc + 4.f));
	Box->SetBoxExtent(FVector(HalfLen(), HalfWid(), 0.5f * (MeshMax.Z - MeshMin.Z) * Sc - 4.f));
	const float FrontX = MeshMax.Y * Sc + 5.f;
	LightL->SetRelativeLocation(FVector(FrontX, -0.6f * HalfWid(), 46.f * Sc));
	LightR->SetRelativeLocation(FVector(FrontX, 0.6f * HalfWid(), 46.f * Sc));
	LightL->SetVisibility(bHeadlights);
	LightR->SetVisibility(bHeadlights);
}

void ADvorTrafficCar::BuildPath()
{
	CumLen.Reset();
	TotalLen = 0.f;
	const int32 N = PathPoints.Num();
	CumLen.Add(0.f);
	for (int32 i = 0; i < N; ++i)
	{
		TotalLen += FVector::Dist2D(PathPoints[i], PathPoints[(i + 1) % N]);
		CumLen.Add(TotalLen);
	}
}

FVector ADvorTrafficCar::PointAt(float Arc) const
{
	const int32 N = PathPoints.Num();
	if (N == 0 || TotalLen <= 1.f) return GetActorLocation();
	float A = FMath::Fmod(Arc, TotalLen);
	if (A < 0.f) A += TotalLen;
	for (int32 i = 0; i < N; ++i)
	{
		if (A <= CumLen[i + 1])
		{
			const float L = FMath::Max(CumLen[i + 1] - CumLen[i], 1.f);
			return FMath::Lerp(PathPoints[i], PathPoints[(i + 1) % N], (A - CumLen[i]) / L);
		}
	}
	return PathPoints[0];
}

float ADvorTrafficCar::NearestArc(const FVector& P) const
{
	const int32 N = PathPoints.Num();
	float BestD = TNumericLimits<float>::Max(), BestA = 0.f;
	for (int32 i = 0; i < N; ++i)
	{
		const FVector A = PathPoints[i], B = PathPoints[(i + 1) % N];
		const FVector AB(B.X - A.X, B.Y - A.Y, 0.f);
		const float L2 = FMath::Max(AB.SizeSquared(), 1.f);
		const float U = FMath::Clamp(((P.X - A.X) * AB.X + (P.Y - A.Y) * AB.Y) / L2, 0.f, 1.f);
		const FVector Q = A + AB * U;
		const float D = FVector::DistSquared2D(Q, P);
		if (D < BestD) { BestD = D; BestA = CumLen[i] + U * FMath::Sqrt(L2); }
	}
	return BestA;
}

void ADvorTrafficCar::TraceGround(const FVector& P)
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorCarGround), false, this);
	if (APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0)) Q.AddIgnoredActor(Pl);
	for (const TWeakObjectPtr<AActor>& A : Cars) if (A.IsValid()) Q.AddIgnoredActor(A.Get());
	for (const TWeakObjectPtr<AActor>& A : Peds) if (A.IsValid()) Q.AddIgnoredActor(A.Get());
	FHitResult H;
	if (GetWorld()->LineTraceSingleByChannel(H, P + FVector(0.f, 0.f, 120.f), P - FVector(0.f, 0.f, 400.f), ECC_WorldStatic, Q))
		GroundZ = H.ImpactPoint.Z;
}

void ADvorTrafficCar::BeginPlay()
{
	Super::BeginPlay();
	if (FParse::Param(FCommandLine::Get(), TEXT("DvorNoTraffic"))) { SetActorHiddenInGame(true); SetActorEnableCollision(false); SetActorTickEnabled(false); return; }
	if (FParse::Param(FCommandLine::Get(), TEXT("DvorNoCarLights"))) { LightL->SetVisibility(false); LightR->SetVisibility(false); }
	BuildPath();
	if (PathPoints.Num() >= 2)
	{
		S = StartS;
		FVector P = PointAt(S);
		const FVector Aim = PointAt(S + LookAhead);
		Yaw = FVector(Aim.X - P.X, Aim.Y - P.Y, 0.f).Rotation().Yaw;
		GroundZ = P.Z;
		TraceGround(P);
		P.Z = GroundZ;
		SetActorLocationAndRotation(P, FRotator(0.f, Yaw, 0.f));
	}
	// Determine which rotation sign rolls the wheel forward (top of the wheel moves towards the car front).
	if (WheelPivots.Num() > 0 && WheelPivots[0])
	{
		USceneComponent* Pv = WheelPivots[0];
		const FVector Top0 = Pv->GetComponentTransform().TransformPosition(FVector(0.f, 0.f, WheelR));
		Pv->SetRelativeRotation(FQuat(FVector::XAxisVector, FMath::DegreesToRadians(10.f)));
		const FVector Top1 = Pv->GetComponentTransform().TransformPosition(FVector(0.f, 0.f, WheelR));
		Pv->SetRelativeRotation(FQuat::Identity);
		SpinSign = FVector::DotProduct(Top1 - Top0, GetActorForwardVector()) > 0.f ? 1.f : -1.f;
	}
}

float ADvorTrafficCar::DistanceToBox(const FVector& P) const
{
	const FVector L = GetActorTransform().InverseTransformPosition(P) - Box->GetRelativeLocation();
	const FVector E = Box->GetUnscaledBoxExtent();
	const float DX = FMath::Max(FMath::Abs(L.X) - E.X, 0.f);
	const float DY = FMath::Max(FMath::Abs(L.Y) - E.Y, 0.f);
	return FMath::Sqrt(DX * DX + DY * DY);
}

bool ADvorTrafficCar::PathBlocked(FString& Why) const
{
	const FTransform X = GetActorTransform();
	const float Hl = HalfLen(), Hw = HalfWid();
	const float Far = Hl + 260.f + Speed * 0.8f;
	auto InZone = [&](const FVector& W, float Pad)
	{
		const FVector L = X.InverseTransformPosition(W);
		return L.X > Hl - 40.f && L.X < Far && FMath::Abs(L.Y) < Hw + 70.f + Pad && FMath::Abs(L.Z) < 300.f;
	};
	if (APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0))
		if (InZone(Pl->GetActorLocation(), 40.f)) { Why = TEXT("player"); return true; }
	for (const TWeakObjectPtr<AActor>& A : Peds)
		if (A.IsValid() && InZone(A->GetActorLocation(), 40.f)) { Why = TEXT("pedestrian"); return true; }
	if (IgnoreCarsT <= 0.f)
		for (const TWeakObjectPtr<AActor>& A : Cars)
		{
			if (!A.IsValid() || A.Get() == this) continue;
			const FVector C = A->GetActorLocation(), F = A->GetActorForwardVector() * Hl;
			if (InZone(C, 0.f) || InZone(C + F, 0.f) || InZone(C - F, 0.f)) { Why = TEXT("car"); BlockingCar = Cast<ADvorTrafficCar>(A.Get()); return true; }
		}
	return false;
}

void ADvorTrafficCar::Tick(float Dt)
{
	Super::Tick(Dt);
	if (PathPoints.Num() < 2 || TotalLen <= 1.f) return;
	if (!bGathered)
	{
		bGathered = true;
		TArray<AActor*> Found;
		UGameplayStatics::GetAllActorsWithTag(this, TEXT("DvorPed"), Found);
		for (AActor* A : Found) Peds.Add(A);
		Found.Reset();
		UGameplayStatics::GetAllActorsWithTag(this, TEXT("DvorCar"), Found);
		for (AActor* A : Found) Cars.Add(A);
	}
	T += Dt;
	IgnoreCarsT = FMath::Max(IgnoreCarsT - Dt, 0.f);
	FString Why;
	const bool bBlocked = PathBlocked(Why);
	BlockReason = bBlocked ? Why : FString();
	// Deadlock breaker only for a mutual car-car wait; a car queued behind a car that waits for the player/pedestrian keeps waiting.
	if (bBlocked && Why == TEXT("car"))
	{
		CarBlockT += Dt;
		if (CarBlockT > 8.f && BlockingCar.IsValid() && BlockingCar->GetBlockReason() == TEXT("car")) { IgnoreCarsT = 2.f; CarBlockT = 0.f; }
	}
	else CarBlockT = 0.f;

	FVector Pos = GetActorLocation();
	const float Near = NearestArc(Pos);
	float Delta = FMath::Fmod(Near - FMath::Fmod(S, TotalLen) + 1.5f * TotalLen, TotalLen) - 0.5f * TotalLen;
	S += FMath::Clamp(Delta, -50.f, 800.f);
	const FVector Aim = PointAt(S + LookAhead);
	const float Desired = FVector(Aim.X - Pos.X, Aim.Y - Pos.Y, 0.f).Rotation().Yaw;
	const float DYaw = FMath::FindDeltaAngleDegrees(Yaw, Desired);
	float Target = (T < StartDelay || bBlocked) ? 0.f : MaxSpeed;
	if (FMath::Abs(DYaw) > 20.f) Target = FMath::Min(Target, MaxSpeed * 0.55f);
	Speed = FMath::FInterpConstantTo(Speed, Target, Dt, Target > Speed ? Accel : Decel);
	StoppedT = Speed < 5.f ? StoppedT + Dt : 0.f;
	const float MaxStep = MaxYawRate * Dt * FMath::Clamp(Speed / 120.f, 0.f, 1.f);
	Yaw += FMath::Clamp(DYaw, -MaxStep, MaxStep);
	Pos += FRotator(0.f, Yaw, 0.f).Vector() * Speed * Dt;
	GroundT -= Dt;
	if (GroundT <= 0.f) { GroundT = 0.2f; TraceGround(Pos); }
	Pos.Z = FMath::FInterpTo(Pos.Z, GroundZ, Dt, 6.f);
	SetActorLocationAndRotation(Pos, FRotator(0.f, Yaw, 0.f));
	Travelled += Speed * Dt;
	WheelAngle += FMath::RadiansToDegrees(Speed * Dt / FMath::Max(WheelR * VisualScale, 1.f));
	const FQuat Q(FVector::XAxisVector, SpinSign * FMath::DegreesToRadians(FMath::Fmod(WheelAngle, 360.f)));
	for (USceneComponent* P : WheelPivots) if (P) P->SetRelativeRotation(Q);
}

void ADvorTrafficCar::GetFootprint(TArray<FVector>& Out) const
{
	const FTransform X = GetActorTransform();
	const FVector C = Box->GetRelativeLocation();
	const FVector E = Box->GetUnscaledBoxExtent();
	for (const FVector& L : { FVector(E.X, E.Y, 0.f), FVector(E.X, -E.Y, 0.f), FVector(-E.X, E.Y, 0.f), FVector(-E.X, -E.Y, 0.f), FVector(E.X, 0.f, 0.f), FVector(-E.X, 0.f, 0.f) })
		Out.Add(X.TransformPosition(C + L));
}