#include "DvorDrivableCar.h"
#include "DvorCharacter.h"
#include "DvorPedestrian.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/PlayerController.h"
#include "Camera/CameraComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "CollisionQueryParams.h"
#include "UObject/ConstructorHelpers.h"
#include "Kismet/GameplayStatics.h"
#include "DvorKnockable.h"
#include "DvorBloodFX.h"
#include "Engine/OverlapResult.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

static UStaticMesh* DvorVazMesh(const TCHAR* Name)
{
	ConstructorHelpers::FObjectFinder<UStaticMesh> F(*FString::Printf(TEXT("/Game/Dvor2007/ThirdParty/car_vaz2104/%s.%s"), Name, Name));
	return F.Succeeded() ? F.Object : nullptr;
}

ADvorDrivableCar::ADvorDrivableCar()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	Tags.Add(TEXT("DvorDrivable"));

	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	RootComponent = Box;
	Box->SetCollisionProfileName(TEXT("Vehicle"));
	Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Box->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore); // ragdolls of knocked-down pedestrians do not stop the car
	Box->SetCanEverAffectNavigation(false);
	Box->SetGenerateOverlapEvents(false);
	Box->SetBoxExtent(BoxExt);

	Visual = CreateDefaultSubobject<USceneComponent>(TEXT("Visual"));
	Visual->SetupAttachment(Box);
	Tilt = CreateDefaultSubobject<USceneComponent>(TEXT("Tilt"));
	Tilt->SetupAttachment(Visual);

	auto MakeMesh = [this](const FName& N, USceneComponent* Parent)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(N);
		C->SetupAttachment(Parent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetGenerateOverlapEvents(false);
		return C;
	};
	for (int32 i = 0; i < 6; ++i) BodyParts.Add(MakeMesh(*FString::Printf(TEXT("Body%d"), i), Tilt));
	for (int32 i = 0; i < 4; ++i)
	{
		USceneComponent* S = CreateDefaultSubobject<USceneComponent>(*FString::Printf(TEXT("WheelSteer%d"), i));
		S->SetupAttachment(Visual);
		USceneComponent* P = CreateDefaultSubobject<USceneComponent>(*FString::Printf(TEXT("WheelSpin%d"), i));
		P->SetupAttachment(S);
		SteerPivots.Add(S);
		SpinPivots.Add(P);
		WheelParts.Add(MakeMesh(*FString::Printf(TEXT("Wheel%d"), i), P));
		CapParts.Add(MakeMesh(*FString::Printf(TEXT("Cap%d"), i), P));
	}

	SpringArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("SpringArm"));
	SpringArm->SetupAttachment(Box);
	SpringArm->SetUsingAbsoluteRotation(true);
	SpringArm->bUsePawnControlRotation = false;
	SpringArm->bDoCollisionTest = true;
	SpringArm->ProbeSize = 14.f;
	SpringArm->ProbeChannel = ECC_Camera;
	SpringArm->bEnableCameraLag = true;
	SpringArm->bEnableCameraRotationLag = false; // stage 15: mouse orbit is direct; only the car's own turning is smoothed (FollowYaw)
	SpringArm->CameraLagMaxDistance = 300.f;
	ChaseCam = CreateDefaultSubobject<UCameraComponent>(TEXT("ChaseCam"));
	ChaseCam->SetupAttachment(SpringArm, USpringArmComponent::SocketName);
	ChaseCam->bUsePawnControlRotation = false;

	auto MakeLight = [this](const TCHAR* N)
	{
		USpotLightComponent* L = CreateDefaultSubobject<USpotLightComponent>(N);
		L->SetupAttachment(Box);
		L->SetIntensityUnits(ELightUnits::Lumens);
		L->SetIntensity(1100.f);
		L->SetAttenuationRadius(2600.f);
		L->SetInnerConeAngle(16.f);
		L->SetOuterConeAngle(36.f);
		L->SetLightColor(FLinearColor(1.f, 0.86f, 0.66f));
		L->SetCastShadows(false);
		L->SetRelativeRotation(FRotator(-7.f, 0.f, 0.f));
		L->SetVisibility(false);
		return L;
	};
	LightL = MakeLight(TEXT("HeadlightL"));
	LightR = MakeLight(TEXT("HeadlightR"));

	// default look: VAZ-2104 pack (same parts as ADvorTrafficCar)
	for (const TCHAR* N : { TEXT("Plane"), TEXT("glass_1_001"), TEXT("light") }) if (UStaticMesh* M = DvorVazMesh(N)) BodyMeshes.Add(M);
	for (const TCHAR* N : { TEXT("Wheel_2"), TEXT("Wheel_2_001"), TEXT("Wheel_2_002"), TEXT("Wheel_2_003") }) WheelMeshes.Add(DvorVazMesh(N));
	for (const TCHAR* N : { TEXT("cap_wheel_001"), TEXT("cap_wheel"), TEXT("cap_wheel_003"), TEXT("cap_wheel_002") }) CapMeshes.Add(DvorVazMesh(N));
	WheelCenters = { FVector(47.95f, -66.2f, 19.3f), FVector(47.95f, 96.7f, 19.3f), FVector(-47.05f, 96.7f, 19.3f), FVector(-47.05f, -66.2f, 19.3f) };
}

void ADvorDrivableCar::OnConstruction(const FTransform& Xf)
{
	Super::OnConstruction(Xf);
	ApplyConfig();
}

void ADvorDrivableCar::ApplyConfig()
{
	const FQuat VQ = FRotator(0.f, VisualYaw, 0.f).Quaternion();
	const float Sc = FMath::Max(VisualScale, 0.01f);
	const FTransform M(VQ, FVector::ZeroVector, FVector(Sc)); // mesh space -> actor space (before centring)
	FBox BB(ForceInit);
	for (int32 i = 0; i < BodyParts.Num(); ++i)
	{
		UStaticMesh* Ms = BodyMeshes.IsValidIndex(i) ? BodyMeshes[i].Get() : nullptr;
		BodyParts[i]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		BodyParts[i]->SetStaticMesh(Ms);
		BodyParts[i]->SetVisibility(Ms != nullptr);
		if (Ms) BB += Ms->GetBoundingBox().TransformBy(M);
	}
	if (!BB.IsValid) BB = FBox(FVector(-200.f, -86.f, 0.f), FVector(200.f, 86.f, 140.f));

	float RMesh = WheelRadiusOverride;
	FVector Cn[4];
	WheelActor.SetNum(4);
	bFront.SetNum(4);
	for (int32 i = 0; i < 4; ++i)
	{
		UStaticMesh* WM = WheelMeshes.Num() > 0 ? WheelMeshes[FMath::Min(i, WheelMeshes.Num() - 1)].Get() : nullptr;
		UStaticMesh* CM = CapMeshes.Num() > 0 ? CapMeshes[FMath::Min(i, CapMeshes.Num() - 1)].Get() : nullptr;
		FVector C = WheelCenters.IsValidIndex(i) ? WheelCenters[i] : FVector::ZeroVector;
		if (bWheelsInBodySpace && WM) C = WM->GetBoundingBox().GetCenter();
		if (WM && RMesh <= 0.f) RMesh = WM->GetBoundingBox().GetExtent().Z;
		Cn[i] = C;
		const bool bRight = M.TransformPosition(C).Y > 0.f;
		const FVector PartOff = bWheelsInBodySpace ? -C : FVector::ZeroVector;
		const FRotator PartRot = (!bWheelsInBodySpace && bMirrorRightWheels && bRight) ? FRotator(0.f, 180.f, 0.f) : FRotator::ZeroRotator;
		SteerPivots[i]->SetRelativeLocation(C);
		WheelParts[i]->SetCollisionEnabled(ECollisionEnabled::NoCollision);CapParts[i]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		WheelParts[i]->SetStaticMesh(WM);
		CapParts[i]->SetStaticMesh(CM);
		WheelParts[i]->SetRelativeLocationAndRotation(PartOff, PartRot);
		CapParts[i]->SetRelativeLocationAndRotation(PartOff, PartRot);
		if (WM) BB += WM->GetBoundingBox().ShiftBy(bWheelsInBodySpace ? FVector::ZeroVector : C).TransformBy(M);
	}
	if (RMesh <= 0.f) RMesh = 20.7f;
	WheelR = RMesh * Sc;

	// ground level in actor space = lowest wheel bottom
	float G = TNumericLimits<float>::Max();
	for (int32 i = 0; i < 4; ++i) G = FMath::Min(G, M.TransformPosition(Cn[i]).Z - WheelR);
	if (G > 1e6f) G = BB.Min.Z;
	const float Bottom = G + GroundClearance;
	FVector Cm(0.5f * (BB.Min.X + BB.Max.X), 0.5f * (BB.Min.Y + BB.Max.Y), 0.5f * (Bottom + BB.Max.Z));
	if (CollisionExtent.IsNearlyZero())
		BoxExt = FVector(FMath::Max(40.f, 0.5f * (BB.Max.X - BB.Min.X) - 2.f), FMath::Max(30.f, 0.5f * (BB.Max.Y - BB.Min.Y) - 2.f), FMath::Max(20.f, 0.5f * (BB.Max.Z - Bottom)));
	else
	{
		BoxExt = CollisionExtent;
		Cm.Z = Bottom + BoxExt.Z;
	}
	RootHeight = Cm.Z - G;
	HalfLen = BoxExt.X;
	HalfWid = BoxExt.Y;
	Box->SetBoxExtent(BoxExt);
	Visual->SetRelativeLocationAndRotation(-Cm + VisualOffset, FRotator(0.f, VisualYaw, 0.f));
	Visual->SetRelativeScale3D(FVector(Sc));
	Tilt->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);

	float L = 0.f, R = 0.f; int32 NL = 0, NR = 0;
	for (int32 i = 0; i < 4; ++i)
	{
		WheelActor[i] = M.TransformPosition(Cn[i]) - Cm + VisualOffset;
		bFront[i] = WheelActor[i].X > 0.f;
		if (WheelActor[i].Y < 0.f) { L += WheelActor[i].Y; ++NL; } else { R += WheelActor[i].Y; ++NR; }
	}
	Track = (NL > 0 && NR > 0) ? FMath::Max(60.f, R / NR - L / NL) : 2.f * HalfWid * 0.8f;
	AxleLocal = VQ.Inverse().RotateVector(FVector::RightVector);

	SpringArm->SetRelativeLocation(FVector(0.f, 0.f, ArmPivotHeight));
	TargetArm = CurArm = FMath::Clamp(ArmLength, ArmLengthMin, ArmLengthMax);
	SpringArm->TargetArmLength = CurArm;
	SpringArm->CameraLagSpeed = CamLagSpeed;
	SpringArm->CameraRotationLagSpeed = CamRotLagSpeed;
	ChaseCam->SetFieldOfView(BaseFOV);
	const float LightZ = -RootHeight + 0.47f * (BB.Max.Z - G);
	LightL->SetRelativeLocation(FVector(HalfLen + 6.f, -0.62f * HalfWid, LightZ));
	LightR->SetRelativeLocation(FVector(HalfLen + 6.f, 0.62f * HalfWid, LightZ));
}

void ADvorDrivableCar::BeginPlay()
{
	Super::BeginPlay();
	ApplyConfig();
	InitDamage();
	Yaw = GetActorRotation().Yaw;
	TArray<AActor*> Found;
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("DvorPed"), Found);
	for (AActor* A : Found) GroundIgnore.Add(A);
	Found.Reset();
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("DvorCar"), Found);
	for (AActor* A : Found) GroundIgnore.Add(A);
	// settle on the ground under the actor (editor placement may be a bit high/low)
	FVector Loc = GetActorLocation();
	float Z;
	if (GroundUnder(Loc + FVector(0.f, 0.f, 150.f - RootHeight), Z)) Loc.Z = Z + RootHeight;
	SetActorLocationAndRotation(Loc, FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	// which spin sign rolls the wheel forward (top of the wheel moves towards the car front)
	if (SpinPivots.Num() > 0 && SpinPivots[0])
	{
		USceneComponent* Pv = SpinPivots[0];
		const float RM = WheelR / FMath::Max(VisualScale, 0.01f);
		const FVector Top0 = Pv->GetComponentTransform().TransformPosition(FVector(0.f, 0.f, RM));
		Pv->SetRelativeRotation(FQuat(AxleLocal, FMath::DegreesToRadians(10.f)));
		const FVector Top1 = Pv->GetComponentTransform().TransformPosition(FVector(0.f, 0.f, RM));
		Pv->SetRelativeRotation(FQuat::Identity);
		SpinSign = FVector::DotProduct(Top1 - Top0, GetActorForwardVector()) > 0.f ? 1.f : -1.f;
	}
	bSettled = false;
}

void ADvorDrivableCar::EndPlay(const EEndPlayReason::Type Reason)
{
	Driver = nullptr;
	if (SlowMoUntil > 0.0) { SlowMoUntil = 0.0; UGameplayStatics::SetGlobalTimeDilation(this, 1.f); }
	Super::EndPlay(Reason);
}

void ADvorDrivableCar::AddQueryIgnores(FCollisionQueryParams& Q) const
{
	Q.AddIgnoredActor(this);
	if (Driver) Q.AddIgnoredActor(Driver.Get());
	for (const TWeakObjectPtr<AActor>& A : GroundIgnore) if (A.IsValid()) Q.AddIgnoredActor(A.Get());
}

// stage 16: blocking WorldStatic-channel trace that skips physics props (ADvorKnockable / PhysicsBody): they are pushed, never driven on.
// (An object-type query is wrong here: it also hits overlap-only volumes such as rain/exposure zones.)
bool ADvorDrivableCar::GroundTrace(FHitResult& H, const FVector& A, const FVector& B, FCollisionQueryParams Q) const
{
	for (int32 i = 0; i < 4; ++i)
	{
		if (!GetWorld()->LineTraceSingleByChannel(H, A, B, ECC_WorldStatic, Q)) return false;
		UPrimitiveComponent* C = H.GetComponent();
		if (!C || (C->GetCollisionObjectType() != ECC_PhysicsBody && C->GetCollisionObjectType() != ECC_Pawn && !Cast<APawn>(H.GetActor()))) return true;
		Q.AddIgnoredComponent(C);
	}
	return false;
}

bool ADvorDrivableCar::GroundUnder(const FVector& W, float& OutZ) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorDriveGround), false);
	AddQueryIgnores(Q);
	FHitResult H;
	if (GroundTrace(H, W + FVector(0.f, 0.f, 45.f), W - FVector(0.f, 0.f, 220.f), Q))
	{
		OutZ = H.ImpactPoint.Z;
		return true;
	}
	return false;
}

float ADvorDrivableCar::ActorWheelBase() const
{
	if (WheelBase > 1.f) return WheelBase;
	float F = 0.f, Rr = 0.f; int32 NF = 0, NR = 0;
	for (int32 i = 0; i < WheelActor.Num(); ++i) { if (bFront[i]) { F += WheelActor[i].X; ++NF; } else { Rr += WheelActor[i].X; ++NR; } }
	return (NF > 0 && NR > 0) ? FMath::Max(100.f, F / NF - Rr / NR) : 245.f;
}

FVector ADvorDrivableCar::GetDriverSeatWorld() const
{
	const FVector L = DriverSeat.IsNearlyZero() ? FVector(-0.12f * HalfLen, -0.42f * HalfWid, -RootHeight + 95.f) : DriverSeat;
	return GetActorTransform().TransformPosition(L);
}

FVector ADvorDrivableCar::GetDriverDoorWorld() const
{
	const FVector L = DriverDoor.IsNearlyZero() ? FVector(-0.08f * HalfLen, -(HalfWid + 40.f), -RootHeight) : DriverDoor;
	return GetActorTransform().TransformPosition(L);
}

bool ADvorDrivableCar::IsNearDriverDoor(const FVector& P) const
{
	const FVector D = GetDriverDoorWorld();
	return FVector::Dist2D(P, D) < EnterReach && FMath::Abs(P.Z - D.Z) < 200.f;
}

FString ADvorDrivableCar::GetPrompt(const AActor* For) const
{
	if (Driver) return FString();
	if (For && IsNearDriverDoor(For->GetActorLocation())) return FString(TEXT("E - сесть за руль"));
	return FString(TEXT("Водительская дверь - слева"));
}

bool ADvorDrivableCar::SetDriver(ADvorCharacter* C)
{
	if (!C || Driver) return false;
	Driver = C;
	if (APlayerController* PC = Cast<APlayerController>(C->GetController())) AddTickPrerequisiteActor(PC); // input first, then the car consumes it
	InThrottle = InSteer = 0.f;
	bHandbrake = false;
	LookYaw = LookPitch = 0.f;
	FollowYaw = Yaw; BackBlend = 0.f; bLookBack = false; CurArm = TargetArm; // zoom is kept between rides
	bSettled = false;
	LightL->SetVisibility(bHeadlights);
	LightR->SetVisibility(bHeadlights);
	return true;
}

void ADvorDrivableCar::ClearDriver()
{
	bLookBack = false;
	if (Driver)
		if (APlayerController* PC = Cast<APlayerController>(Driver->GetController())) RemoveTickPrerequisiteActor(PC);
	Driver = nullptr;
	InThrottle = InSteer = 0.f;
	bHandbrake = false;
	LightL->SetVisibility(false);
	LightR->SetVisibility(false);
}

bool ADvorDrivableCar::FindExitSpot(const AActor* Who, float Radius, float HalfHeight, FVector& Out) const
{
	UWorld* W = GetWorld();
	if (!W) return false;
	const float Off = HalfWid + Radius + 14.f;
	const float DoorX = DriverDoor.IsNearlyZero() ? -0.08f * HalfLen : DriverDoor.X;
	const FVector2D Cand[] = {
		FVector2D(DoorX, -Off), FVector2D(-0.45f * HalfLen, -Off), FVector2D(0.4f * HalfLen, -Off),
		FVector2D(DoorX, Off), FVector2D(-0.45f * HalfLen, Off), FVector2D(0.4f * HalfLen, Off),
		FVector2D(-(HalfLen + Radius + 22.f), 0.f), FVector2D(HalfLen + Radius + 22.f, 0.f),
		FVector2D(DoorX, -(Off + 45.f)), FVector2D(DoorX, Off + 45.f) };
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorCarExit), false, this);
	if (Who) Q.AddIgnoredActor(Who);
	const FTransform X(FRotator(0.f, Yaw, 0.f), GetActorLocation());
	const FVector From = GetDriverSeatWorld();
	for (const FVector2D& C : Cand)
	{
		const FVector G = X.TransformPosition(FVector(C.X, C.Y, -RootHeight));
		FHitResult H;
		if (!W->LineTraceSingleByChannel(H, G + FVector(0.f, 0.f, 120.f), G - FVector(0.f, 0.f, 160.f), ECC_Visibility, Q)) continue;
		if (H.ImpactNormal.Z < 0.7f) continue;
		const FVector P(G.X, G.Y, H.ImpactPoint.Z + HalfHeight + 3.f);
		if (W->OverlapBlockingTestByChannel(P, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, HalfHeight), Q)) continue;
		FHitResult B;
		if (W->LineTraceSingleByChannel(B, From, P + FVector(0.f, 0.f, 30.f), ECC_Visibility, Q)) continue; // no exiting through a wall
		Out = P;
		return true;
	}
	return false;
}

void ADvorDrivableCar::TestPlace(FVector Loc, float NewYaw)
{
	float Z;
	if (GroundUnder(FVector(Loc.X, Loc.Y, Loc.Z + 100.f), Z)) Loc.Z = Z;
	Yaw = NewYaw;
	Vel = FVector::ZeroVector; VelZ = 0.f; YawRate = 0.f; SteerDeg = 0.f;
	TiltPitch = TiltRoll = TiltPitchV = TiltRollV = 0.f;
	SetActorLocationAndRotation(Loc + FVector(0.f, 0.f, RootHeight), FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	bSettled = false;
}

void ADvorDrivableCar::Tick(float Dt)
{
	Super::Tick(Dt);
	UpdateSlowMo();
	TickDamage(Dt);
	Dt = FMath::Clamp(Dt, 0.0005f, 0.05f);
	const bool bQuiet = Vel.SizeSquared() < 1.f && FMath::Abs(TiltPitch) + FMath::Abs(TiltRoll) < 0.02f && FMath::Abs(TiltPitchV) + FMath::Abs(TiltRollV) < 0.05f && VelZ == 0.f;
	if (!Driver && bSettled && bQuiet) { InThrottle = InSteer = 0.f; return; }
	float Remaining=Dt;while(Remaining>SMALL_NUMBER){float Step=FMath::Min(Remaining,1.f/90.f);Simulate(Step);Remaining-=Step;}
	InThrottle = InSteer = 0.f; // per-frame input consumed
	if (!Driver) bSettled = bQuiet;
}

void ADvorDrivableCar::Simulate(float Dt)
{
	const FVector Fwd = FRotator(0.f, Yaw, 0.f).Vector();
	const FVector Right = FRotator(0.f, Yaw + 90.f, 0.f).Vector();
	const float vF = FVector::DotProduct(Vel, Fwd);
	float vR = FVector::DotProduct(Vel, Right);
	const float T = Driver && Health>0 ? InThrottle * FMath::Lerp(.35f,1.f,FMath::Clamp(Health/100.f,0.f,1.f)) : 0.f;
	const float St = Driver ? InSteer : 0.f;
	const bool bHB = Driver && bHandbrake;

	// steering: smoothed, less lock at speed
	const float SpeedK = FMath::Clamp(FMath::Abs(vF) / FMath::Max(MaxSpeed, 1.f), 0.f, 1.f);
	const float SteerTarget = St * MaxSteerAngle * FMath::Lerp(1.f, HighSpeedSteer, SpeedK);
	SteerDeg = FMath::FInterpTo(SteerDeg, SteerTarget, Dt, FMath::Abs(St) > 0.01f ? SteerRate : SteerReturnRate);

	// longitudinal: engine / brake / reverse, then rolling + air resistance
	float Acc = 0.f;
	bool bBraking = false;
	if (T > 0.05f)
	{
		if (vF < -30.f) { Acc = BrakeDecel * T; bBraking = true; }
		else Acc = EngineAccel * T * FMath::Clamp(1.f - vF / FMath::Max(MaxSpeed, 1.f), 0.f, 1.f);
	}
	else if (T < -0.05f)
	{
		if (vF > 30.f) { Acc = BrakeDecel * T; bBraking = true; }
		else Acc = ReverseAccel * T * FMath::Clamp(1.f + vF / FMath::Max(MaxReverseSpeed, 1.f), 0.f, 1.f);
	}
	float NewVF = vF + Acc * Dt;
	if (bBraking && FMath::Sign(NewVF) != FMath::Sign(vF)) NewVF = 0.f;
	float Res = AirDrag * vF * vF + (FMath::Abs(T) > 0.05f ? 0.3f * CoastDecel : CoastDecel);
	if (bHB) Res += HandbrakeDecel;
	if (!Driver) Res += BrakeDecel; // parked: handbrake + gear
	const float Drop = Res * Dt;
	NewVF = NewVF > 0.f ? FMath::Max(0.f, NewVF - Drop) : FMath::Min(0.f, NewVF + Drop);

	// lateral grip (handbrake = rear lets go -> drift)
	vR *= FMath::Exp(-(bHB ? HandbrakeGrip : Grip) * Dt);
	if (!Driver && FMath::Abs(vR) < 5.f) vR = 0.f;

	// yaw from a bicycle model
	float TargetRate = NewVF / ActorWheelBase() * FMath::Tan(FMath::DegreesToRadians(SteerDeg));
	if (bHB && FMath::Abs(NewVF) > 250.f) TargetRate *= DriftYawBoost;
	YawRate = FMath::FInterpTo(YawRate, TargetRate, Dt, bHB ? 2.5f : 8.f);
	if (FMath::Abs(NewVF) < 2.f && FMath::Abs(vR) < 2.f) YawRate = 0.f;
	const float DYaw = FMath::RadiansToDegrees(YawRate * Dt);
	FVector NewVel = Fwd * NewVF + Right * vR;
	NewVel = NewVel.RotateAngleAxis(DYaw * (bHB ? HandbrakeAlign : VelocityAlign), FVector::UpVector);
	NewVel.Z = 0.f;
	const float LongAcc = (NewVF - vF) / Dt;
	const float LatAcc = NewVF * YawRate;
	Vel = NewVel;

	const FVector Loc = GetActorLocation();
	FVector Target = Loc + Vel * Dt;
	FollowGround(Dt, Target);
	MoveSwept(Target - Loc, FRotator(TerrainPitch, Yaw + DYaw, TerrainRoll));
	PushProps(Dt);
	RunOverPeds(Dt);
	WheelAngle += FMath::RadiansToDegrees(FVector::DotProduct(Vel, GetActorForwardVector()) * Dt / FMath::Max(WheelR, 1.f));
	UpdateVisuals(Dt, LongAcc, LatAcc);
}

void ADvorDrivableCar::FollowGround(float Dt, FVector& Loc)
{
	const FTransform X(FRotator(0.f, Yaw, 0.f), Loc);
	float Z[4];
	for (int32 i = 0; i < 4; ++i)
	{
		const FVector Wa = WheelActor.IsValidIndex(i) ? WheelActor[i] : FVector::ZeroVector;
		const FVector W = X.TransformPosition(FVector(Wa.X, Wa.Y, -RootHeight));
		if (!GroundUnder(W, Z[i])) Z[i] = Loc.Z - RootHeight;
	}
	float F = 0.f, Rr = 0.f, L = 0.f, R = 0.f, A = 0.f; int32 NF = 0, NR = 0, NL = 0, NRt = 0;
	for (int32 i = 0; i < 4; ++i)
	{
		A += Z[i];
		const bool bF = bFront.IsValidIndex(i) && bFront[i];
		if (bF) { F += Z[i]; ++NF; } else { Rr += Z[i]; ++NR; }
		if (WheelActor.IsValidIndex(i) && WheelActor[i].Y < 0.f) { L += Z[i]; ++NL; } else { R += Z[i]; ++NRt; }
	}
	A /= 4.f;
	const float TP = (NF > 0 && NR > 0) ? FMath::RadiansToDegrees(FMath::Atan2(F / NF - Rr / NR, ActorWheelBase())) : 0.f;
	const float TR = (NL > 0 && NRt > 0) ? FMath::RadiansToDegrees(FMath::Atan2(R / NRt - L / NL, Track)) : 0.f;
	TerrainPitch = FMath::FInterpTo(TerrainPitch, FMath::Clamp(TP, -20.f, 20.f), Dt, 10.f);
	TerrainRoll = FMath::FInterpTo(TerrainRoll, FMath::Clamp(TR, -20.f, 20.f), Dt, 10.f);
	const float TargetZ = A + RootHeight;
	if (TargetZ >= Loc.Z - 2.f) { Loc.Z = FMath::FInterpTo(Loc.Z, TargetZ, Dt, 18.f); VelZ = 0.f; }
	else
	{
		VelZ -= 980.f * Dt;
		Loc.Z = FMath::Max(TargetZ, Loc.Z + VelZ * Dt);
		if (Loc.Z <= TargetZ + 0.01f) { TiltPitchV += VelZ * 0.01f; VelZ = 0.f; } // landing bump
	}
}

void ADvorDrivableCar::MoveSwept(const FVector& DeltaIn, const FRotator& NewRot)
{
	UWorld* W = GetWorld();
	FQuat NewQ = NewRot.Quaternion();
	const FQuat OldQ = GetActorQuat();
	if (!NewQ.Equals(OldQ, 1e-6f))
	{
		// rotation is not swept by MoveComponent: refuse a yaw change that would push the box into a wall
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorCarRot), false);
		AddQueryIgnores(Q);
		FCollisionResponseParams R;
		Box->InitSweepCollisionParams(Q, R);
		const FCollisionShape Sh = Box->GetCollisionShape(-2.f);
		const ECollisionChannel Ch = Box->GetCollisionObjectType();
		const FVector L = GetActorLocation();
		if (W->OverlapBlockingTestByChannel(L, NewQ, Ch, Sh, Q, R) && !W->OverlapBlockingTestByChannel(L, OldQ, Ch, Sh, Q, R))
		{
			NewQ = FRotator(NewRot.Pitch, Yaw, NewRot.Roll).Quaternion();
			YawRate *= -0.3f;
		}
		else Yaw = FRotator::NormalizeAxis(NewRot.Yaw);
	}
	FVector Delta = DeltaIn;
	FHitResult Hit;
	SetActorLocationAndRotation(GetActorLocation() + Delta, NewQ, true, &Hit);
	for (int32 It = 0; It < 3 && Hit.bBlockingHit; ++It)
	{
		AActor* A = Hit.GetActor();
		if (Hit.bStartPenetrating)
		{
			SetActorLocation(GetActorLocation() + Hit.Normal * (Hit.PenetrationDepth + 0.5f), false, nullptr, ETeleportType::None);
			SetActorLocation(GetActorLocation() + Delta, true, &Hit);
			continue;
		}
		const FVector Remain = Delta * (1.f - Hit.Time);
		const float Sp = Vel.Size2D();
		if (ADvorPedestrian* P = Cast<ADvorPedestrian>(A))
		{
			if (Sp >= PedHitMinSpeed && !P->IsDown())
			{
				const FVector Away = FVector(-Hit.Normal.X, -Hit.Normal.Y, 0.f).GetSafeNormal();
				const FVector Dir = (Vel.GetSafeNormal2D() * 0.75f + Away * 0.25f).GetSafeNormal();
                const FVector Side=FVector::CrossProduct(FVector::UpVector,Dir);
                const float Head=FMath::Abs(FVector::DotProduct(Vel.GetSafeNormal2D(),Away));
                const FVector D2=(Dir+Side*(1.f-Head)*.25f).GetSafeNormal();
                const FVector Imp=(D2*FMath::Min(Sp*.65f,1000.f)+FVector(0,0,FMath::Min(50.f+Sp*.09f,220.f)))*PedImpulseScale;
                const FVector Spin=Side*FMath::Clamp(Sp*.14f,70.f,180.f);
                P->KnockdownSpin(Imp,Spin);OnPedHit(P,Imp,Hit,Sp);
				++PedHits;
				LastHit = P->GetActorNameOrLabel();
				Vel *= FMath::Clamp(1.f - 70.f / FMath::Max(Sp, 70.f), 0.75f, 0.95f);
				TiltPitchV -= 6.f;
				Delta = Remain;
				SetActorLocation(GetActorLocation() + Remain, true, &Hit); // its capsule no longer collides
				continue;
			}
		}
		// stage 16: curbs / low steps: climb instead of stopping dead (the Matiz used to stick at the lawn edge)
		if (FMath::Abs(Hit.Normal.Z) < 0.5f && !Cast<ADvorPedestrian>(A))
		{
			FHitResult StepHit;
			if (TryStepUp(Remain, Hit, StepHit))
			{
				Delta = Remain;
				Hit = StepHit;
				continue;
			}
		}
		const FVector N = FVector(Hit.Normal.X, Hit.Normal.Y, 0.f).GetSafeNormal();
		if (N.IsNearlyZero()) break;
		const float Vn = FVector::DotProduct(Vel, N);
		if (Vn < 0.f)
		{
			Vel -= (1.f + WallRestitution) * Vn * N;
			Vel *= 0.92f;
			YawRate *= 0.5f;
			TiltPitchV += Vn * FVector::DotProduct(GetActorForwardVector(), N) * -0.02f;
			TiltRollV += Vn * FVector::DotProduct(GetActorRightVector(), N) * 0.02f;
			if (-Vn > 350.f&&DamageCooldown<=0) {ReceiveImpact(FMath::Clamp((-Vn-300)*.025f,2.f,45.f),Hit.ImpactPoint,Hit.Normal*100);DamageCooldown=.6f;}
			if (-Vn > 120.f) { ++WallHits; LastHit = A ? A->GetActorNameOrLabel() : FString(TEXT("world")); }
		}
		const FVector Slide = FVector::VectorPlaneProject(Remain, N);
		if (Slide.SizeSquared() < 0.01f) break;
		Delta = Slide;
		SetActorLocation(GetActorLocation() + Slide, true, &Hit);
	}
}

void ADvorDrivableCar::UpdateVisuals(float Dt, float LongAcc, float LatAcc)
{
	const FQuat Spin(AxleLocal, SpinSign * FMath::DegreesToRadians(FMath::Fmod(WheelAngle, 360.f)));
	for (int32 i = 0; i < SteerPivots.Num(); ++i)
	{
		SteerPivots[i]->SetRelativeRotation(FRotator(0.f, (bFront.IsValidIndex(i) && bFront[i]) ? SteerDeg : 0.f, 0.f));
		SpinPivots[i]->SetRelativeRotation(Spin);
	}
	// fake suspension: spring towards accel-driven pitch/roll targets
	const float TP = FMath::Clamp(LongAcc * PitchPerAccel, -MaxTilt, MaxTilt);
	const float TR = FMath::Clamp(LatAcc * RollPerLatAccel, -MaxTilt, MaxTilt);
	TiltPitchV += ((TP - TiltPitch) * SpringStiffness - TiltPitchV * SpringDamping) * Dt;
	TiltRollV += ((TR - TiltRoll) * SpringStiffness - TiltRollV * SpringDamping) * Dt;
	TiltPitch = FMath::Clamp(TiltPitch + TiltPitchV * Dt, -MaxTilt * 1.6f, MaxTilt * 1.6f);
	TiltRoll = FMath::Clamp(TiltRoll + TiltRollV * Dt, -MaxTilt * 1.6f, MaxTilt * 1.6f);
	const FQuat VQ = Visual->GetRelativeRotation().Quaternion();
	Tilt->SetRelativeRotation(VQ.Inverse() * FRotator(TiltPitch, 0.f, TiltRoll).Quaternion() * VQ);
	// chase camera
	// stage 15 free orbit: the mouse offset (LookYaw/LookPitch, relative to the car) is applied directly; FollowYaw trails the
	// car heading so corners are smooth but the camera never returns behind the car by itself.
	FollowYaw = FRotator::NormalizeAxis(FollowYaw + FRotator::NormalizeAxis(Yaw - FollowYaw) * FMath::Clamp(Dt * CamRotLagSpeed, 0.f, 1.f));
	BackBlend = FMath::FInterpTo(BackBlend, bLookBack ? 1.f : 0.f, Dt, LookBackSpeed);
	CurArm = FMath::FInterpTo(CurArm, TargetArm, Dt, ZoomInterpSpeed);
	SpringArm->TargetArmLength = CurArm;
	const float OrbP = FMath::Clamp(CamPitch + LookPitch, OrbitPitchMin, OrbitPitchMax);
	const float OrbY = LookYaw + FRotator::NormalizeAxis(180.f - LookYaw) * BackBlend;
	const float OrbPB = FMath::Lerp(OrbP, CamPitch, BackBlend);
	SpringArm->SetWorldRotation(FRotator(OrbPB, FollowYaw + OrbY, 0.f));
	ChaseCam->SetFieldOfView(FMath::Lerp(BaseFOV, MaxSpeedFOV, FMath::Clamp(Vel.Size2D() / FMath::Max(MaxSpeed, 1.f), 0.f, 1.f)));
}

float ADvorDrivableCar::GetCamRelYaw() const { return FRotator::NormalizeAxis(SpringArm->GetComponentRotation().Yaw - Yaw); }
float ADvorDrivableCar::GetCamPitch() const { return SpringArm->GetComponentRotation().Pitch; }

// ---------------------------------------------------------------- stage 16: curbs, props, comic hits
bool ADvorDrivableCar::TryStepUp(const FVector& Remain, const FHitResult& Block, FHitResult& OutHit)
{
	UWorld* W = GetWorld();
	if (MaxStepUp <= 0.f || Remain.SizeSquared2D() < 0.01f) return false;
	const FVector Loc0 = GetActorLocation();
	const float GroundZ = Loc0.Z - RootHeight;
	const FVector Fw = Remain.GetSafeNormal2D();
	// top of the obstacle just behind the contact point
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorCarStep), false);
	AddQueryIgnores(Q);
	const FVector Probe = FVector(Block.ImpactPoint.X, Block.ImpactPoint.Y, GroundZ) + Fw * 6.f;
	FHitResult T;
	if (!GroundTrace(T, Probe + FVector(0.f, 0.f, MaxStepUp + 25.f), Probe - FVector(0.f, 0.f, 10.f), Q)) return false;
	if (T.bStartPenetrating || T.ImpactNormal.Z < 0.7f) return false;
	const float StepH = T.ImpactPoint.Z - GroundZ;
	if (StepH <= 0.5f || StepH > MaxStepUp) return false;
	const float BoxBottom = Box->Bounds.Origin.Z - Box->Bounds.BoxExtent.Z;
	const float Lift = FMath::Clamp(T.ImpactPoint.Z + 1.5f - BoxBottom, 0.5f, MaxStepUp + 2.f);
	FHitResult Up;
	SetActorLocation(Loc0 + FVector(0.f, 0.f, Lift), true, &Up);
	if (Up.bBlockingHit && Up.Time < 0.95f) { SetActorLocation(Loc0, false, nullptr, ETeleportType::TeleportPhysics); return false; }
	const FVector Lifted = GetActorLocation();
	FHitResult Fwd;
	SetActorLocation(Lifted + Remain, true, &Fwd);
	const float Moved = FVector::Dist2D(GetActorLocation(), Lifted);
	if (Moved < FMath::Max(0.25f * Remain.Size2D(), 0.2f) || (Fwd.bBlockingHit && Fwd.bStartPenetrating))
	{
		SetActorLocation(Loc0, false, nullptr, ETeleportType::TeleportPhysics);
		return false;
	}
	VelZ = 0.f;
	TiltPitchV -= FMath::Clamp(StepH * 0.25f, 0.f, 6.f) * FMath::Sign(FVector::DotProduct(Fw, GetActorForwardVector())); // bump
	Vel *= FMath::Clamp(1.f - StepH / 400.f, 0.9f, 1.f);
	++StepUps;
	OutHit = Fwd;
	return true;
}

// stage 16y: knocked-down pedestrians are not obstacles (the box ignores ragdolls); when an axle crosses one,
// the body gets a wheel bump and the ragdoll is pressed down / dragged a little instead of being launched.
void ADvorDrivableCar::RunOverPeds(float Dt)
{
	const float Sp = Vel.Size2D();
	if (Sp < 30.f) return;
	const FTransform X = GetActorTransform();
	const float HalfWB = FMath::Max(ActorWheelBase() * 0.5f, 60.f);
	for (TActorIterator<ADvorPedestrian> It(GetWorld()); It; ++It)
	{
		ADvorPedestrian* P = *It;
		if (!P->IsDown()) { RunOverX.Remove(P); continue; }
		USceneComponent* BC = P->GetBodyComp();
		if (!BC) continue;
		const FVector L = X.InverseTransformPosition(BC->GetComponentLocation());
		if (FMath::Abs(L.Y) > BoxExt.Y + 10.f || FMath::Abs(L.X) > BoxExt.X + 60.f || L.Z > BoxExt.Z + 40.f) { RunOverX.Remove(P); continue; }
		float* Prev = RunOverX.Find(P);
		if (!Prev) { RunOverX.Add(P, L.X); continue; }
		for (const float Ax : { HalfWB, -HalfWB })
		{
			if ((*Prev - Ax) * (L.X - Ax) < 0.f)   // an axle passed over the ragdoll
			{
				const float K = FMath::Clamp(Sp / 600.f, 0.4f, 1.6f);
				TiltPitchV += (Ax > 0.f ? -1.f : 1.f) * 5.f * K;          // front wheels up, then rear
				TiltRollV += (L.Y > 0.f ? -1.f : 1.f) * 3.f * K;
				P->WakeCorpse();   // stage 35: a frozen corpse comes back to physics under the wheel
				if (UPrimitiveComponent* PC = Cast<UPrimitiveComponent>(BC))
					if (PC->IsSimulatingPhysics()) PC->AddImpulse(FVector(0.f, 0.f, -180.f) + Vel * 0.12f, NAME_None, true);
				Vel *= 0.97f;
				++RunOvers;
			}
		}
		*Prev = L.X;
	}
}

void ADvorDrivableCar::PushProps(float Dt)
{
	const float Sp = Vel.Size2D();
	if (Sp < 30.f) return;
	UWorld* W = GetWorld();
	TArray<FOverlapResult> Ov;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorCarProps), false, this);
	FCollisionObjectQueryParams OQ(ECC_PhysicsBody);
	if (!W->OverlapMultiByObjectType(Ov, Box->GetComponentLocation(), Box->GetComponentQuat(), OQ, Box->GetCollisionShape(10.f), Q)) return;
	const double Now = W->GetTimeSeconds();
	const FVector Dir = Vel.GetSafeNormal2D();
	for (const FOverlapResult& O : Ov)
	{
		ADvorKnockable* K = Cast<ADvorKnockable>(O.GetActor());
		if (!K) continue;
		const FVector Rel = (K->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		if (FVector::DotProduct(Rel, Dir) < -0.2f) continue; // behind the car
		const float M = K->GetMass();
		const float Ratio = 800.f / (800.f + M);          // light things fly, heavy ones are shoved
		const FVector Away = (Dir * 0.75f + Rel * 0.45f).GetSafeNormal();
		const FVector DV = (Away * Sp * (1.1f + 0.35f * Ratio) + FVector(0.f, 0.f, 90.f + Sp * 0.22f * Ratio)) * PropPushScale;
		const FVector Ang = FVector::CrossProduct(FVector::UpVector, Away) * (Sp * 0.5f * Ratio) + FVector(0.f, 0.f, FMath::FRandRange(-200.f, 200.f));
		if (K->Push(DV, Ang, Now, 0.4f))
		{
			++KnockHits;
			LastHit = K->GetOrigLabel();
			Vel *= FMath::Clamp(1.f - M / 1500.f, 0.82f, 0.995f);
			TiltPitchV -= FMath::Clamp(M / 40.f, 0.3f, 4.f);
		}
	}
}

void ADvorDrivableCar::OnPedHit(ADvorPedestrian* P, const FVector& Imp, const FHitResult& Hit, float Sp)
{
	StainBody(Hit.ImpactPoint);
	UWorld* W = GetWorld();
	if (bHitBlood && !FParse::Param(FCommandLine::Get(), TEXT("DvorNoBlood")))
	{
		FActorSpawnParameters SP; SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		const FVector At = P->GetActorLocation() + FVector(0.f, 0.f, 20.f);
		if (ADvorBloodFX* B = W->SpawnActor<ADvorBloodFX>(ADvorBloodFX::StaticClass(), FTransform(At), SP))
			B->Burst(Imp * 0.6f, P->GetBodyComp(), Sp > 700.f ? 44 : 30);
		// a smear on the car front: trace from the impact back into our own body
		const FVector Out = FVector(Hit.ImpactPoint.X, Hit.ImpactPoint.Y, GetActorLocation().Z + 10.f);
		const FVector In = Out - Vel.GetSafeNormal2D() * 80.f;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorCarBlood), true);
		Q.AddIgnoredActor(P);
		for (UStaticMeshComponent* BP : BodyParts)
		{
			if (!BP) continue;
			FHitResult H;
			if (BP->LineTraceComponent(H, Out + Vel.GetSafeNormal2D() * 40.f, In, Q))
			{
				BP->SetReceivesDecals(true);
				ADvorBloodFX::SplatAt(this, H, 55.f);
				break;
			}
		}
	}
	if (bHitSlowMo && Sp > 450.f && !FParse::Param(FCommandLine::Get(), TEXT("DvorNoSlowMo")) && SlowMoUntil <= 0.0)
	{
		UGameplayStatics::SetGlobalTimeDilation(this, 0.3f);
		SlowMoUntil = FPlatformTime::Seconds() + 0.3;
		++SlowMoCount;
	}
}

void ADvorDrivableCar::UpdateSlowMo()
{
	if (SlowMoUntil > 0.0 && FPlatformTime::Seconds() >= SlowMoUntil)
	{
		SlowMoUntil = 0.0;
		UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
	}
}
