#include "DvorPedestrian.h"
#include "PhysicsEngine/ConstraintInstance.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/Pawn.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/BodyInstance.h"
#include "DvorGore.h"
#include "DvorDismember.h"
#include "DvorBloodFX.h"

ADvorPedestrian::ADvorPedestrian()
{
	PrimaryActorTick.bCanEverTick = true;
	Tags.Add(TEXT("DvorPed"));
	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->InitCapsuleSize(34.f, 90.f);
	Capsule->SetCollisionProfileName(TEXT("Pawn"));
	Capsule->SetCanEverAffectNavigation(false);
	RootComponent = Capsule;
	Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Capsule);
	Body->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -90.f), FRotator(0.f, -90.f, 0.f));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> M(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> W(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd.MF_Unarmed_Walk_Fwd"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> I(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle"));
	if (M.Succeeded()) { BodyMesh = M.Object; Body->SetSkeletalMeshAsset(M.Object); }
	if (W.Succeeded()) WalkAnim = W.Object;
	if (I.Succeeded()) IdleAnim = I.Object;
}

void ADvorPedestrian::OnConstruction(const FTransform& Xf)
{
	Super::OnConstruction(Xf);
	if (BodyMesh && Body->GetSkeletalMeshAsset() != BodyMesh) Body->SetSkeletalMeshAsset(BodyMesh);
}

void ADvorPedestrian::TraceGround(const FVector& P)
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorPedGround), false, this);
	if (APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0)) Q.AddIgnoredActor(Pl);
	for (const TWeakObjectPtr<AActor>& A : Cars) if (A.IsValid()) Q.AddIgnoredActor(A.Get());
	for (const TWeakObjectPtr<AActor>& A : Peds) if (A.IsValid()) Q.AddIgnoredActor(A.Get());
	FHitResult H;
	if (GetWorld()->LineTraceSingleByChannel(H, P + FVector(0.f, 0.f, 40.f), P - FVector(0.f, 0.f, 400.f), ECC_WorldStatic, Q))
		GroundZ = H.ImpactPoint.Z + Capsule->GetUnscaledCapsuleHalfHeight();
}

void ADvorPedestrian::BeginPlay()
{
	Super::BeginPlay();
	if (FParse::Param(FCommandLine::Get(), TEXT("DvorNoTraffic")) && !ActorHasTag(TEXT("DvorEnemy"))) { SetActorHiddenInGame(true); SetActorEnableCollision(false); SetActorTickEnabled(false); return; }
	Rng.Initialize(Seed);
	if (BodyMesh && Body->GetSkeletalMeshAsset() != BodyMesh) Body->SetSkeletalMeshAsset(BodyMesh);
	TArray<AActor*> Found;
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("DvorCar"), Found);
	for (AActor* A : Found) Cars.Add(A);
	Found.Reset();
	UGameplayStatics::GetAllActorsWithTag(this, TEXT("DvorPed"), Found);
	for (AActor* A : Found) if (A != this) Peds.Add(A);
	for (int32 i = 0; i < Body->GetNumMaterials(); ++i)
	{
		if (UMaterialInstanceDynamic* D = Body->CreateDynamicMaterialInstance(i))
		{
			D->SetVectorParameterValue(TEXT("Paint Tint"), i == 0 ? Tint : Tint2);
			D->SetScalarParameterValue(TEXT("MetalPaintMetallic"), 0.f);
			D->SetScalarParameterValue(TEXT("MetalPaintRoughness"), 0.85f);
			D->SetScalarParameterValue(TEXT("EmissivePower"), 0.f);
			D->SetVectorParameterValue(TEXT("LogoTint"), Tint2);
		}
	}
	BodyRel0 = Body->GetRelativeTransform();
	FVector P = GetActorLocation();
	if (PatrolPoints.Num() > 0) P = FVector(PatrolPoints[0].X, PatrolPoints[0].Y, P.Z);
	GroundZ = P.Z;
	TraceGround(P);
	P.Z = GroundZ;
	if (PatrolPoints.Num() > 1) Yaw = FVector(PatrolPoints[1] - P).GetSafeNormal2D().Rotation().Yaw;
	SetActorLocationAndRotation(P, FRotator(0.f, Yaw, 0.f));
	HomeLoc = P;
	PauseT = Rng.FRandRange(0.f, 2.f);
	SetWalking(false);
}

void ADvorPedestrian::SetWalking(bool bWalk)
{
	if (bAnimSet && bWalk == bWalkingAnim) return;
	UAnimSequence* A = bWalk ? WalkAnim.Get() : IdleAnim.Get();
	if (!A) return;
	Body->PlayAnimation(A, true);
	Body->SetPlayRate(bWalk ? WalkSpeed / FMath::Max(AnimWalkSpeed, 1.f) : 1.f);
	Body->SetPosition(Rng.FRandRange(0.f, A->GetPlayLength()), false);
	bWalkingAnim = bWalk;
	bAnimSet = true;
}

bool ADvorPedestrian::Blocked(const FVector& Fwd) const
{
	const FVector P = GetActorLocation();
	auto Ahead = [&](const FVector& W, float Dist, float MinDot)
	{
		const FVector D(W.X - P.X, W.Y - P.Y, 0.f);
		const float L = D.Size();
		return L < Dist && FMath::Abs(W.Z - P.Z) < 250.f && (L < 1.f || FVector::DotProduct(D / L, Fwd) > MinDot);
	};
	if (APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0))
		if (Ahead(Pl->GetActorLocation(), 170.f, 0.3f)) return true;
	for (const TWeakObjectPtr<AActor>& C : Cars)
		if (C.IsValid() && Ahead(C->GetActorLocation(), 520.f, 0.0f)) return true;
	for (const TWeakObjectPtr<AActor>& O : Peds)
		if (O.IsValid() && Ahead(O->GetActorLocation(), 110.f, 0.5f)) return true;
	return false;
}

void ADvorPedestrian::Advance(bool bArrived)
{
	const int32 N = PatrolPoints.Num();
	if (bLoop) Idx = (Idx + Dir + N) % N;
	else
	{
		if (Idx + Dir < 0 || Idx + Dir >= N) Dir = -Dir;
		Idx = FMath::Clamp(Idx + Dir, 0, N - 1);
	}
	const bool bEnd = !bLoop && (Idx == 0 || Idx == N - 1);
	if (bArrived && (bEnd ? Rng.FRand() < 0.85f : Rng.FRand() < 0.35f)) PauseT = Rng.FRandRange(PauseMin, PauseMax);
}

void ADvorPedestrian::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bDown) { TickDown(Dt); return; }
	if (PatrolPoints.Num() < 2) { SetWalking(false); State = TEXT("idle"); return; }
	FVector Pos = GetActorLocation();
	GroundT -= Dt;
	if (GroundT <= 0.f) { GroundT = 0.25f; TraceGround(Pos); }
	if (PauseT > 0.f) { PauseT -= Dt; SetWalking(false); State = TEXT("pause"); return; }
	const FVector Target = PatrolPoints[Idx];
	const FVector D(Target.X - Pos.X, Target.Y - Pos.Y, 0.f);
	if (D.Size() < 40.f) { Advance(true); return; }
	const float Desired = D.Rotation().Yaw;
	Yaw = FMath::FixedTurn(Yaw, Desired, (bFlee ? 460.f : 220.f) * Dt);
	const FVector Fwd = FRotator(0.f, Yaw, 0.f).Vector();
	if (!bFlee && Blocked(Fwd))
	{
		WaitT += Dt; SetWalking(false); State = TEXT("wait");
		if (WaitT > 10.f) { WaitT = 0.f; Dir = -Dir; Advance(false); }
		SetActorRotation(FRotator(0.f, Yaw, 0.f));
		return;
	}
	WaitT = 0.f;
	const float Off = FMath::Abs(FMath::FindDeltaAngleDegrees(Yaw, Desired));
	const float V = Off < 60.f ? WalkSpeed : 0.f;
	const FVector Step = Fwd * V * Dt;
	if (V > 0.f)
	{
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorPedMove), false, this);
		FHitResult H;
		const FVector A = Pos + FVector(0.f, 0.f, 20.f);
		bool bHit = GetWorld()->SweepSingleByChannel(H, A, A + Step + Fwd * 5.f, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(30.f, 70.f), Q) && !H.bStartPenetrating;
		if (bHit && bFlee)
		{
			// running for his life he does not stop in front of somebody: a step to the freer side and on
			const FVector Side(-Fwd.Y, Fwd.X, 0.f);
			for (float Sg : { 1.f, -1.f })
			{
				const FVector Try = (Fwd * .35f + Side * Sg * .94f) * V * Dt;
				FHitResult H2;
				if (!GetWorld()->SweepSingleByChannel(H2, A, A + Try + Side * Sg * 5.f, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(30.f, 70.f), Q))
				{
					FVector SidePos = Pos + Try;
					SidePos.Z = FMath::FInterpTo(Pos.Z, GroundZ, Dt, 10.f);
					SetActorLocationAndRotation(SidePos, FRotator(0.f, Yaw, 0.f));
					Travelled += V * Dt; BlockT = 0.f;
					SetWalking(true); State = TEXT("dodge");
					return;
				}
			}
		}
		if (bHit)
		{
			BlockT += Dt; SetWalking(false); State = TEXT("bump");
			if (BlockT > 1.5f) { BlockT = 0.f; ++StuckCount; Dir = -Dir; Advance(false); }
			SetActorRotation(FRotator(0.f, Yaw, 0.f));
			return;
		}
	}
	BlockT = 0.f;
	FVector NewPos = Pos + Step;
	NewPos.Z = FMath::FInterpTo(Pos.Z, GroundZ, Dt, 10.f);
	SetActorLocationAndRotation(NewPos, FRotator(0.f, Yaw, 0.f));
	Travelled += V * Dt;
	SetWalking(V > 0.f);
	State = V > 0.f ? TEXT("walk") : TEXT("turn");
}

// ---------------------------------------------------------------- stage 14: hit by the drivable car
void ADvorPedestrian::Knockdown(FVector V) { KnockdownSpin(V, FVector::ZeroVector); }

void ADvorPedestrian::KnockdownSpin(FVector V, FVector SpinDeg)
{
	V = V.GetClampedToMaxSize(1100.f); // stage 16y: a few metres, not across the yard
	if (bDown)
	{
		WakeCorpse();
		if (bRagdoll) { Body->SetAllPhysicsLinearVelocity(V * 0.6f, true); if (!SpinDeg.IsNearlyZero()) Body->SetAllPhysicsAngularVelocityInDegrees(SpinDeg * 0.6f, true); }
		else TumbleVel += V * 0.6f;
		DownT = 0.f;
		return;
	}
	bDown = true; DownT = 0.f; LieA = 0.f; ++DownCount;
	DeathFloorZ = GetActorLocation().Z - Capsule->GetUnscaledCapsuleHalfHeight(); MaxFallSpeed = 0.f;
	State = TEXT("down");
	Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if(Body->GetAnimationMode()==EAnimationMode::AnimationSingleNode)Body->Stop();
	else Body->bPauseAnims=true;
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	bRagdoll = bAllowRagdoll && Body->GetPhysicsAsset() != nullptr && !FParse::Param(FCommandLine::Get(), TEXT("DvorNoRagdoll"));
	if (bRagdoll)
	{
		Body->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
		Body->SetCollisionProfileName(TEXT("Ragdoll"));
		Body->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Body->SetAllBodiesSimulatePhysics(true);
		Body->SetSimulatePhysics(true);
		Body->WakeAllRigidBodies();
		Body->SetAllPhysicsLinearVelocity(V, false);
		Body->SetAllPhysicsAngularVelocityInDegrees(SpinDeg.IsNearlyZero() ? FVector(Rng.FRandRange(-240.f, 240.f), Rng.FRandRange(-240.f, 240.f), Rng.FRandRange(-120.f, 120.f)) : SpinDeg, false);
	}
	else TumbleVel = V;
}

void ADvorPedestrian::TickDown(float Dt)
{
	DownT += Dt;
	if (MotorLen > 0.f)
	{
		// stage 40: the joints let go of the recorded death little by little
		MotorT += Dt;
		const float K = 1.f - MotorT / MotorLen;
		if (K <= 0.f) StopDeathMotors();
		else for (FConstraintInstance* CI : Body->Constraints) if (CI) CI->SetAngularDriveParams(MotorSpring * K * K, MotorDamp * K, 0.f);
	}
	if (bPersistentCorpse && bRagdoll)
	{
		// Stage 35: freeze the ragdoll once it has settled (or late, if it keeps sliding) - it stays exactly as it fell.
		if (bCorpseFrozen) return;
		// Limbs of a resting ragdoll keep jittering a little: settled = pelvis almost still and no limb really moving.
		float V2 = 0.f;
		for (const FBodyInstance* BI : Body->Bodies)
			if (BI && BI->IsValidBodyInstance()) V2 = FMath::Max(V2, float(BI->GetUnrealWorldVelocity().SizeSquared()));
		const float V = FMath::Sqrt(V2);
		MaxFallSpeed = FMath::Max(MaxFallSpeed, V);
		const FBodyInstance* Root = Body->GetBodyInstance();
		const float VRoot = Root && Root->IsValidBodyInstance() ? float(Root->GetUnrealWorldVelocity().Size()) : V;
		StillT = (VRoot < 15.f && V < 40.f) ? StillT + Dt : 0.f;
		if ((DownT > 1.f && StillT > .4f) || (DownT > 6.f && V < 120.f) || DownT > 15.f)
		{
			if (FParse::Param(FCommandLine::Get(), TEXT("DvorGoreLog"))) UE_LOG(LogTemp, Display, TEXT("DVOR_GORE settle %s root=%.1f max=%.1f still=%.2f"), *GetName(), VRoot, V, StillT);
			FreezeCorpse();
		}
		return;
	}
	if (!bRagdoll)
	{
		// kinematic fallback: fly with the hit, fall, slide, end up lying
		FVector P = GetActorLocation();
		GroundT -= Dt;
		if (GroundT <= 0.f) { GroundT = 0.1f; TraceGround(P); }
		TumbleVel.Z -= 980.f * Dt;
		P += TumbleVel * Dt;
		LieA = FMath::Min(1.f, LieA + Dt * 2.5f);
		const float FloorZ = FMath::Lerp(GroundZ, GroundZ - Capsule->GetUnscaledCapsuleHalfHeight() + 18.f, LieA);
		if (P.Z <= FloorZ)
		{
			P.Z = FloorZ;
			TumbleVel.Z = 0.f;
			const float Sp = TumbleVel.Size2D();
			const float K = Sp > 1.f ? FMath::Max(0.f, Sp - 900.f * Dt) / Sp : 0.f;
			TumbleVel.X *= K;
			TumbleVel.Y *= K;
		}
		SetActorLocationAndRotation(P, FRotator(-88.f * LieA, Yaw, 0.f));
		if (bPersistentCorpse && LieA >= 1.f && TumbleVel.SizeSquared() < 1.f && DownT > 2.f) FreezeCorpse();
	}
	if (bPersistentCorpse) return;
	if (DownT < RecoverSeconds) return;
	if (APawn* Pl = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		const FVector At = bRagdoll ? Body->GetComponentLocation() : GetActorLocation();
		if (FVector::Dist(Pl->GetActorLocation(), At) < 900.f && DownT < RecoverSeconds * 3.f) return;
	}
	Recover();
}

void ADvorPedestrian::Recover()
{
	StopDeathMotors();
	Body->bPauseAnims=false;
	if (bRagdoll)
	{
		Body->SetSimulatePhysics(false);
		Body->SetAllBodiesSimulatePhysics(false);
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->AttachToComponent(Capsule, FAttachmentTransformRules::KeepRelativeTransform);
	}
	Body->SetRelativeTransform(BodyRel0);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	FVector P = HomeLoc;
	GroundZ = P.Z;
	TraceGround(P);
	P.Z = GroundZ;
	Idx = PatrolPoints.Num() > 1 ? 1 : 0; Dir = 1;
	if (PatrolPoints.Num() > 1) Yaw = FVector(PatrolPoints[1] - P).GetSafeNormal2D().Rotation().Yaw;
	SetActorLocationAndRotation(P, FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	bDown = false; bRagdoll = false; DownT = 0.f; LieA = 0.f; TumbleVel = FVector::ZeroVector;
	bAnimSet = false; PauseT = Rng.FRandRange(1.f, 3.f);
	SetWalking(false);
	State = TEXT("recovered");
}

USceneComponent* ADvorPedestrian::GetBodyComp() const { return Body; }

bool ADvorPedestrian::CorpseHit(const FHitResult& H, const FVector& HitDir, float Damage, int32 Kind)
{
	if (!bDown || !bPersistentCorpse || !Body) return false;
	UWorld* W = GetWorld();
	const FVector D = HitDir.GetSafeNormal();
	WakeCorpse();
	const FName Bone = !H.BoneName.IsNone() ? H.BoneName : Body->FindClosestBone(H.ImpactPoint);
	if (bRagdoll)
	{
		// the nearest body that still exists takes the push (a severed limb has none)
		FName Push = Bone;
		FBodyInstance* BI = Body->GetBodyInstance(Push);
		for (int32 Up = 0; Up < 4 && !(BI && BI->IsValidBodyInstance()); ++Up) { Push = Body->GetParentBone(Push); BI = Push.IsNone() ? nullptr : Body->GetBodyInstance(Push); }
		if (BI && BI->IsValidBodyInstance())
		{
			const float Dv = Kind == 1 ? 190.f : (Kind == 3 ? 340.f : (Kind == 2 ? 80.f : 200.f));
			Body->AddImpulseAtLocation(D * BI->GetBodyMass() * Dv, H.ImpactPoint, Push);
		}
	}
	++CorpseHits;
	FDvorGore::AddBlood(Body, H.ImpactPoint, Kind == 1 ? 6.f : 9.f, .04f);
	if (ADvorBloodFX* FX = W->SpawnActor<ADvorBloodFX>(H.ImpactPoint, FRotator::ZeroRotator)) FX->Burst(D * (Kind == 1 ? 300.f : 210.f) + FVector(0, 0, 60), nullptr, Kind == 3 ? 10 : 7, this);
	const int32 Seg = FDvorDismember::SegmentAt(Body, H.ImpactPoint, Bone);
	bool bCut = false;
	if (Seg >= 0 && !FDvorDismember::IsSevered(this, Seg) && FDvorDismember::CanSever(this))
	{
		PartDamage[Seg] += Damage * (Kind == 2 ? .6f : 1.f);
		if (PartDamage[Seg] >= (Seg == EDvorSeg::Head ? 50.f : 60.f))
			bCut = FDvorDismember::Sever(this, Seg, D, Kind == 1 ? 430.f : 320.f, Seg == EDvorSeg::Head && Kind != 2) > 0 || FDvorDismember::IsSevered(this, Seg);
	}
	else if (FMath::FRand() < (Kind == 2 ? .15f : .35f))
		FDvorDismember::Chunks(this, H.ImpactPoint, D * 200.f + FVector(0, 0, 130), Kind == 3 ? 2 : 1, 4.5f);   // meat off the carcass
	UE_LOG(LogTemp, Display, TEXT("DVOR_GORE corpsehit %s bone=%s seg=%s kind=%d dmg=%.0f cut=%d hits=%d"), *GetName(), *Bone.ToString(), FDvorDismember::SegName(Seg), Kind, Damage, bCut ? 1 : 0, CorpseHits);
	return true;
}

void ADvorPedestrian::FreezeCorpse()
{
	if (bCorpseFrozen || !bDown) return;
	StopDeathMotors();
	bCorpseFrozen = true; StillT = 0.f;
	// Keep exactly the pose the body fell into: no animation, no bone refresh; the bodies turn kinematic where they lie
	// (still blocking other ragdolls and thrown props, so bodies pile up instead of sinking into each other).
	Body->bNoSkeletonUpdate = true;
	if (bRagdoll) { Body->SetSimulatePhysics(false); Body->SetAllBodiesSimulatePhysics(false); }
	Body->SetComponentTickEnabled(false);
	// A skinned mesh in the hardware ray-tracing scene keeps its own dynamic BLAS (memory + rebuilds): a corpse that never
	// moves again only needs raster + shadows.
	Body->SetVisibleInRayTracing(false);
	SetActorTickEnabled(false);
	FDvorGore::RegisterCorpse(this);
	UE_LOG(LogTemp, Display, TEXT("DVOR_GORE freeze %s t=%.2f at %s ragdoll=%d"), *GetName(), DownT, *Body->GetComponentLocation().ToCompactString(), bRagdoll ? 1 : 0);
}

void ADvorPedestrian::WakeCorpse()
{
	if (!bCorpseFrozen) return;
	bCorpseFrozen = false; StillT = 0.f; DownT = 0.f;
	Body->bNoSkeletonUpdate = false;
	Body->SetComponentTickEnabled(true);
	Body->SetVisibleInRayTracing(true);
	SetActorTickEnabled(true);
	if (bRagdoll) { Body->SetAllBodiesSimulatePhysics(true); Body->SetSimulatePhysics(true); Body->WakeAllRigidBodies(); }
	UE_LOG(LogTemp, Display, TEXT("DVOR_GORE wake %s"), *GetName());
}


// ---------------------------------------------------------------- stage 40: a recorded death drives the joints for a moment
void ADvorPedestrian::StartDeathMotors(float Seconds, float Spring, float Damping)
{
	if (!bDown || !bRagdoll || bCorpseFrozen || Seconds <= 0.f || Spring <= 0.f) return;
	MotorT = 0.f; MotorLen = Seconds; MotorSpring = Spring; MotorDamp = Damping;
	Body->bPauseAnims = false;                    // the death clip plays on under the physics: its joint angles are the targets
	Body->bUpdateJointsFromAnimation = true;
	for (FConstraintInstance* CI : Body->Constraints) if (CI)
	{
		CI->SetAngularDriveMode(EAngularDriveMode::TwistAndSwing);
		CI->SetOrientationDriveTwistAndSwing(true, true);
		CI->SetAngularDriveParams(Spring, Damping, 0.f);
	}
}

void ADvorPedestrian::StopDeathMotors()
{
	if (MotorLen <= 0.f) return;
	MotorLen = 0.f;
	// every joint goes back to what the physics asset says (drives off or whatever damping the asset keeps for a limp body)
	Body->SetConstraintProfileForAll(NAME_None, true);
	Body->bUpdateJointsFromAnimation = false;
	Body->bPauseAnims = true;
}

float ADvorPedestrian::CorpseHipHeight() const
{
	return Body && Body->GetBoneIndex(TEXT("Hips")) != INDEX_NONE ? float(Body->GetSocketLocation(TEXT("Hips")).Z) - DeathFloorZ : 0.f;
}
