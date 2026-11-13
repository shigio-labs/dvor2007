import sys; sys.path.insert(0, r'D:\dvor2007_work\scripts')
from s14_edit import *
D = r'C:\Users\pauul\source\Dvor2007' + '\\'
h = D + 'DvorPedestrian.h'
rep(h, '\tbool IsWalkingAnim() const { return bWalkingAnim; }\n', r'''	bool IsWalkingAnim() const { return bWalkingAnim; }

	/** Hit by a car (stage 14): ragdoll on the physics asset (kinematic tumble if there is none), stops patrolling,
	 *  comes back at the first patrol point after RecoverSeconds (when the player is not right next to it). VelocityChange in cm/s. */
	UFUNCTION(BlueprintCallable, Category = "Dvor|Ped") void Knockdown(FVector VelocityChange);
	UFUNCTION(BlueprintCallable, Category = "Dvor|Ped") bool IsDown() const { return bDown; }
	int32 GetDownCount() const { return DownCount; }
	bool IsRagdoll() const { return bRagdoll; }
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") float RecoverSeconds = 14.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") bool bAllowRagdoll = true;
''')
rep(h, '\tvoid TraceGround(const FVector& P);\n};', r'''	void TraceGround(const FVector& P);

	bool bDown = false, bRagdoll = false;
	int32 DownCount = 0;
	float DownT = 0.f, LieA = 0.f;
	FVector TumbleVel = FVector::ZeroVector, HomeLoc = FVector::ZeroVector;
	FTransform BodyRel0 = FTransform::Identity;
	void TickDown(float Dt);
	void Recover();
};''')
c = D + 'DvorPedestrian.cpp'
rep(c, '#include "Misc/Parse.h"\n', '#include "Misc/Parse.h"\n#include "PhysicsEngine/PhysicsAsset.h"\n')
rep(c, '\tFVector P = GetActorLocation();\n\tif (PatrolPoints.Num() > 0)', '\tBodyRel0 = Body->GetRelativeTransform();\n\tFVector P = GetActorLocation();\n\tif (PatrolPoints.Num() > 0)')
rep(c, '\tSetActorLocationAndRotation(P, FRotator(0.f, Yaw, 0.f));\n\tPauseT = Rng.FRandRange(0.f, 2.f);', '\tSetActorLocationAndRotation(P, FRotator(0.f, Yaw, 0.f));\n\tHomeLoc = P;\n\tPauseT = Rng.FRandRange(0.f, 2.f);')
rep(c, '\tSuper::Tick(Dt);\n\tif (PatrolPoints.Num() < 2)', '\tSuper::Tick(Dt);\n\tif (bDown) { TickDown(Dt); return; }\n\tif (PatrolPoints.Num() < 2)')
append(c, r'''
// ---------------------------------------------------------------- stage 14: hit by the drivable car
void ADvorPedestrian::Knockdown(FVector V)
{
	V = V.GetClampedToMaxSize(2200.f);
	if (bDown)
	{
		if (bRagdoll) Body->SetAllPhysicsLinearVelocity(V * 0.6f, true);
		else TumbleVel += V * 0.6f;
		DownT = 0.f;
		return;
	}
	bDown = true; DownT = 0.f; LieA = 0.f; ++DownCount;
	State = TEXT("down");
	Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->Stop();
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
		Body->SetAllPhysicsAngularVelocityInDegrees(FVector(Rng.FRandRange(-240.f, 240.f), Rng.FRandRange(-240.f, 240.f), Rng.FRandRange(-120.f, 120.f)), false);
	}
	else TumbleVel = V;
}

void ADvorPedestrian::TickDown(float Dt)
{
	DownT += Dt;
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
	}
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
''')
print('ped ok')
