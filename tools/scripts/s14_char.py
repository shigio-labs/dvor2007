import sys; sys.path.insert(0, r'D:\dvor2007_work\scripts')
from s14_edit import *
D = r'C:\Users\pauul\source\Dvor2007' + '\\'
h = D + 'DvorCharacter.h'
rep(h, 'class UDvorHandsComponent;\n', 'class UDvorHandsComponent;\nclass ADvorDrivableCar;\n')
rep(h, '\tADvorSeat* GetSeat() const { return Seat; }\n\tFVector GetSeatStandLoc() const { return SeatStandLoc; }\n',
r'''	ADvorSeat* GetSeat() const { return Seat; }
	FVector GetSeatStandLoc() const { return SeatStandLoc; }
	/** Seated camera point after wall avoidance (== Seat->GetEyeWorld() when nothing is behind the eye). */
	FVector GetSeatCamTarget() const { return SeatEyeRes; }
	/** Seated look relative to the seat facing (Pitch, Yaw). */
	FRotator GetSeatLook() const { return SeatLook; }
	/** Stage 14 car: E at the driver door of an ADvorDrivableCar drives it (chase camera), E again gets out. */
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool IsDriving() const { return CarSt == 2; }
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool IsInCar() const { return CarSt != 0; }
	ADvorDrivableCar* GetCar() const { return Car; }
	bool EnterCar(ADvorDrivableCar* C);
	bool ExitCar();
''')
rep(h, '/** Result of the last E press: door/switch_on/switch_off/sit/stand/occupied/too_far/busy/none. */',
       '/** Result of the last E press: door/switch_on/switch_off/sit/stand/blocked/occupied/too_far/busy/none/car_enter/car_exit/car_far/car_fast/car_blocked. */')
rep(h, '\tvoid JumpPressed(const FInputActionValue& V);\n', '\tvoid JumpPressed(const FInputActionValue& V);\n\tvoid JumpReleased(const FInputActionValue& V);\n')
rep(h, '\tvoid FinishStand();\n', r'''	void FinishStand();
	bool FindStandSpot(FVector& Out) const;
	FVector ResolveSeatEye(const FVector& Eye) const;
	FVector SeatExitLoc = FVector::ZeroVector;
	FVector SeatEyeRes = FVector::ZeroVector;
	/** Sphere radius for the seated camera wall check. */
	float SeatCamRadius = 11.f;
	// stage 14 car
	UPROPERTY(Transient) TObjectPtr<ADvorDrivableCar> Car;
	void TickCar(float Dt);
	int32 CarSt = 0;           // 0 none, 1 entering (camera blend), 2 driving, 3 leaving (camera blend)
	float CarT = 0.f;
	float LookIdleT = 0.f;
	bool bLieInit = false;
	FRotator LieCR0 = FRotator::ZeroRotator;
''')

c = D + 'DvorCharacter.cpp'
rep(c, '#include "DvorSeat.h"\n', '#include "DvorSeat.h"\n#include "DvorDrivableCar.h"\n')
rep(c, '\t\tEIC->BindAction(IA_Jump, ETriggerEvent::Started, this, &ADvorCharacter::JumpPressed);\n',
       '\t\tEIC->BindAction(IA_Jump, ETriggerEvent::Started, this, &ADvorCharacter::JumpPressed);\n\t\tEIC->BindAction(IA_Jump, ETriggerEvent::Completed, this, &ADvorCharacter::JumpReleased);\n')
rep(c, '\t\tCamera->bUsePawnControlRotation = false;\n\t\tGetCharacterMovement()->DisableMovement();\n\t\tCamera->SetWorldLocationAndRotation(LieLoc, LieRot);',
       '\t\tCamera->bUsePawnControlRotation = false;\n\t\tbUseControllerRotationYaw = false;\n\t\tGetCharacterMovement()->DisableMovement();\n\t\tCamera->SetWorldLocationAndRotation(LieLoc, LieRot);')
# Move / Look
rep(c, '''	if (IsLying() || SeatSt != 0 || !Controller) return;
	const FVector2D In = V.Get<FVector2D>();
''', '''	const FVector2D In = V.Get<FVector2D>();
	if (CarSt != 0)
	{
		// W/S = throttle/brake/reverse, A/D = steering (same mapping context, routed to the car)
		if (Car && (CarSt == 2 || (CarSt == 1 && CarT > 0.25f))) Car->SetDriveInput(In.Y, In.X);
		return;
	}
	if (IsLying() || SeatSt != 0 || !Controller) return;
''')
rep(c, '''	const FVector2D In = V.Get<FVector2D>();
	if (bGettingUp) return;
	if (SeatSt != 0)
	{
		const float YR = Seat ? Seat->YawRange : 100.f;
		SeatLook.Yaw = FMath::Clamp(SeatLook.Yaw + In.X * 0.8f, -YR, YR);
		SeatLook.Pitch = FMath::Clamp(SeatLook.Pitch + In.Y * 0.8f, -60.f, 50.f);
		return;
	}
	if (bLying)
	{
		LieLook.Yaw = FMath::Clamp(LieLook.Yaw + In.X * 0.6f, -55.f, 55.f);
		LieLook.Pitch = FMath::Clamp(LieLook.Pitch + In.Y * 0.6f, -35.f, 35.f);
		return;
	}
	AddControllerYawInput(In.X);
	AddControllerPitchInput(In.Y);
''', '''	const FVector2D In = V.Get<FVector2D>();
	if (bGettingUp || SeatSt == 3 || CarSt == 3) return;
	// Stage 14: one look path for walking, lying, seated and driving. The controller rotation gets the exact same sign and
	// sensitivity as walking (it used to be a separate "+In.Y" path, which inverted pitch on seats/bed);
	// the seat/bed/car code reads it back each tick and clamps it relative to its own facing.
	if (!In.IsNearlyZero()) LookIdleT = 0.f;
	AddControllerYawInput(In.X);
	AddControllerPitchInput(In.Y);
''')
rep(c, 'void ADvorCharacter::SprintOn(const FInputActionValue&) { if (SeatSt != 0) return;', 'void ADvorCharacter::SprintOn(const FInputActionValue&) { if (SeatSt != 0 || CarSt != 0) return;')
rep(c, 'void ADvorCharacter::JumpPressed(const FInputActionValue&) { if (SeatSt == 2)',
       'void ADvorCharacter::JumpReleased(const FInputActionValue&) { if (Car) Car->SetHandbrake(false); }\nvoid ADvorCharacter::JumpPressed(const FInputActionValue&) { if (CarSt != 0) { if (Car && CarSt != 3) Car->SetHandbrake(true); return; } if (SeatSt == 2)')
rep(c, '''void ADvorCharacter::SmokePressed(const FInputActionValue&) { LastHandsResult = Hands ? Hands->RequestSmoke() : FString(TEXT("none")); }
void ADvorCharacter::BeerPressed(const FInputActionValue&) { LastHandsResult = Hands ? Hands->RequestBeer() : FString(TEXT("none")); }
FString ADvorCharacter::GetStatusString() const { return Hands ? Hands->GetStatusLine() : FString(); }''',
'''void ADvorCharacter::SmokePressed(const FInputActionValue&)
{
	if (CarSt != 0) { LastHandsResult = TEXT("car"); ShowHint(TEXT("За рулём не до сигарет."), 1.5f); return; }
	LastHandsResult = Hands ? Hands->RequestSmoke() : FString(TEXT("none"));
}
void ADvorCharacter::BeerPressed(const FInputActionValue&)
{
	if (CarSt != 0) { LastHandsResult = TEXT("car"); ShowHint(TEXT("За рулём - ни капли."), 1.5f); return; }
	LastHandsResult = Hands ? Hands->RequestBeer() : FString(TEXT("none"));
}
FString ADvorCharacter::GetStatusString() const
{
	if (Car && CarSt == 2) return FString::Printf(TEXT("%.0f км/ч%s"), Car->GetSpeedKmh(), Car->IsHandbrake() ? TEXT("   ручник") : TEXT(""));
	return Hands ? Hands->GetStatusLine() : FString();
}''')
rep(c, '''	++InteractCount;
	if (SeatSt == 2) { LastInteract = StandFromSeat() ? TEXT("stand") : TEXT("busy"); return; }
	if (SeatSt != 0) { LastInteract = TEXT("busy"); return; }''', '''	++InteractCount;
	if (CarSt == 2) { if (ExitCar()) LastInteract = TEXT("car_exit"); return; }
	if (CarSt != 0) { LastInteract = TEXT("busy"); return; }
	if (SeatSt == 2)
	{
		if (StandFromSeat()) LastInteract = TEXT("stand");
		else if (LastInteract != TEXT("blocked")) LastInteract = TEXT("busy");
		return;
	}
	if (SeatSt != 0) { LastInteract = TEXT("busy"); return; }''')
rep(c, '\tif (ADvorSeat* S = Cast<ADvorSeat>(Focused)) { SitOn(S); return; }\n\tLastInteract = TEXT("none");',
       '\tif (ADvorSeat* S = Cast<ADvorSeat>(Focused)) { SitOn(S); return; }\n\tif (ADvorDrivableCar* C = Cast<ADvorDrivableCar>(Focused)) { EnterCar(C); return; }\n\tLastInteract = TEXT("none");')
rep(c, '''	bGettingUp = false;
	if (Controller) Controller->SetControlRotation(StandRot);''', '''	bGettingUp = false;
	bUseControllerRotationYaw = true;
	if (Controller) Controller->SetControlRotation(StandRot);''')
rep(c, '\tif (IsLying() || SeatSt != 0) return;\n\tFHitResult Hit;', '\tif (IsLying() || SeatSt != 0 || CarSt != 0) return;\n\tFHitResult Hit;')
rep(c, '\t\tif (Cast<ADvorDoor>(A) || Cast<ADvorSwitch>(A) || Cast<ADvorSeat>(A)) Focused = A;',
       '\t\tif (Cast<ADvorDoor>(A) || Cast<ADvorSwitch>(A) || Cast<ADvorSeat>(A) || Cast<ADvorDrivableCar>(A)) Focused = A;')
rep(c, '''	if (bLying)
	{
		const float Breath''', '''	if (bLying)
	{
		if (Controller)
		{
			// look while lying = control rotation relative to its value when we woke up, clamped
			if (!bLieInit) { LieCR0 = Controller->GetControlRotation(); bLieInit = true; }
			const FRotator CR = Controller->GetControlRotation();
			const float P = FMath::Clamp(FRotator::NormalizeAxis(CR.Pitch - LieCR0.Pitch), -35.f, 35.f);
			const float Y = FMath::Clamp(FRotator::NormalizeAxis(CR.Yaw - LieCR0.Yaw), -55.f, 55.f);
			LieLook = FRotator(P, Y, 0.f);
			Controller->SetControlRotation(FRotator(LieCR0.Pitch + P, LieCR0.Yaw + Y, 0.f));
		}
		const float Breath''')
rep(c, '\tif (SeatSt != 0) { TickSeat(DeltaSeconds); return; }\n', '\tif (CarSt != 0) { TickCar(DeltaSeconds); return; }\n\tif (SeatSt != 0) { TickSeat(DeltaSeconds); return; }\n')
rep(c, '\telse if (ADvorSeat* S = Cast<ADvorSeat>(Focused)) Prompt = S->GetPrompt(this);\n}',
       '\telse if (ADvorSeat* S = Cast<ADvorSeat>(Focused)) Prompt = S->GetPrompt(this);\n\telse if (ADvorDrivableCar* C = Cast<ADvorDrivableCar>(Focused)) Prompt = C->GetPrompt(this);\n}')

# ---- seat block rewrite (SitOn .. FinishStand)
t = load(c)
a = t.index('void ADvorCharacter::SitOn(ADvorSeat* S)')
b = t.index('void ADvorCharacter::EndPlay(')
seat = r'''void ADvorCharacter::SitOn(ADvorSeat* S)
{
	if (!S) { LastInteract = TEXT("none"); return; }
	const FVector D = S->GetSitWorld() - GetActorLocation();
	if (FVector(D.X, D.Y, 0.f).Size() > S->MaxReach) { LastInteract = TEXT("too_far"); ShowHint(TEXT("Подойди ближе."), 1.5f); return; }
	if (GetCharacterMovement()->IsFalling()) { LastInteract = TEXT("busy"); return; }
	if (!S->Claim(this)) { LastInteract = TEXT("occupied"); ShowHint(TEXT("Здесь занято."), 1.5f); return; }
	Seat = S;
	SeatSt = 1; SeatT = 0.f;
	SeatStandLoc = GetActorLocation();
	SeatExitLoc = SeatStandLoc;
	SeatFromLoc = Camera->GetComponentLocation();
	SeatFromRot = Camera->GetComponentQuat();
	// Stage 14: always sit facing the seat direction (looking straight ahead, a bit towards the table),
	// not along whatever direction the player happened to look while walking up.
	const float Facing = S->GetSitFacingYaw();
	SeatLook = FRotator(FMath::Clamp(S->StartPitch, S->PitchMin, S->PitchMax), 0.f, 0.f);
	if (Controller) Controller->SetControlRotation(FRotator(SeatLook.Pitch, Facing, 0.f));
	SeatEyeRes = ResolveSeatEye(S->GetEyeWorld());
	bSprinting = false;
	bUseControllerRotationYaw = false;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	Camera->bUsePawnControlRotation = false;
	Prompt.Empty();
	Focused = nullptr;
	LastInteract = TEXT("sit");
}

FVector ADvorCharacter::ResolveSeatEye(const FVector& Eye) const
{
	// Camera wall avoidance: sphere sweep from a pivot over the knees (in front of the backrest/wall) to the eye;
	// if something (wall, stove, cupboard) is behind the eye, the camera stops in front of it.
	if (!Seat || !GetWorld()) return Eye;
	const FVector F = FRotator(0.f, Seat->GetSitFacingYaw(), 0.f).Vector();
	const FVector Sit = Seat->GetSitWorld();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorSeatCam), false, this);
	Q.AddIgnoredActor(Seat);
	const FCollisionShape Sh = FCollisionShape::MakeSphere(SeatCamRadius);
	const FVector Pivots[2] = { Sit + FVector(0.f, 0.f, 45.f) + F * 16.f, Sit + FVector(0.f, 0.f, Seat->EyeHeight) + F * 26.f };
	for (const FVector& P : Pivots)
	{
		FHitResult H;
		if (!GetWorld()->SweepSingleByChannel(H, P, Eye, FQuat::Identity, ECC_Camera, Sh, Q)) return Eye;
		if (!H.bStartPenetrating) return H.Location + (P - Eye).GetSafeNormal() * 1.f;
	}
	return Eye;
}

bool ADvorCharacter::FindStandSpot(FVector& Out) const
{
	UWorld* W = GetWorld();
	const UCapsuleComponent* Cap = GetCapsuleComponent();
	if (!W || !Cap) return false;
	const float R = Cap->GetScaledCapsuleRadius(), HH = Cap->GetScaledCapsuleHalfHeight();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorStand), false, this);
	if (Seat) Q.AddIgnoredActor(Seat);
	const FCollisionShape Capsule = FCollisionShape::MakeCapsule(R - 1.f, HH - 2.f);
	auto Free = [&](const FVector& P) { return !W->OverlapBlockingTestByChannel(P, FQuat::Identity, ECC_Pawn, Capsule, Q); };
	// 1) where we stood before sitting down (normal case: nothing changed)
	if (Free(SeatStandLoc)) { Out = SeatStandLoc; return true; }
	if (!Seat) return false;
	// 2) seat-specific spots, then a ring around the seat (behind/sides first: in front is usually the table)
	const float Facing = Seat->GetSitFacingYaw();
	const FVector F = FRotator(0.f, Facing, 0.f).Vector();
	const FVector Rt = FRotator(0.f, Facing + 90.f, 0.f).Vector();
	const FVector Sit = Seat->GetSitWorld();
	TArray<FVector2D> Rel;
	for (const FVector& S : Seat->StandSpots) Rel.Add(FVector2D(S.X, S.Y));
	const float d = R + 34.f;
	for (const FVector2D& S : { FVector2D(-d, 0.f), FVector2D(0.f, -d), FVector2D(0.f, d), FVector2D(-d, -d), FVector2D(-d, d),
		FVector2D(d, 0.f), FVector2D(d, -d), FVector2D(d, d), FVector2D(-1.6f * d, 0.f), FVector2D(0.f, -1.6f * d), FVector2D(0.f, 1.6f * d) })
		Rel.Add(S);
	for (const FVector2D& S : Rel)
	{
		const FVector G = Sit + F * S.X + Rt * S.Y;
		FVector P(G.X, G.Y, SeatStandLoc.Z);
		FHitResult H;
		if (W->LineTraceSingleByChannel(H, FVector(G.X, G.Y, SeatStandLoc.Z + 40.f), FVector(G.X, G.Y, SeatStandLoc.Z - HH - 80.f), ECC_Visibility, Q) && H.ImpactNormal.Z > 0.7f)
			P.Z = H.ImpactPoint.Z + HH + 2.f;
		if (!Free(P)) continue;
		FHitResult B; // reachable from the seat (no wall between)
		if (W->SweepSingleByChannel(B, Sit + FVector(0.f, 0.f, 50.f), FVector(P.X, P.Y, Sit.Z + 50.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(12.f), Q)) continue;
		Out = P;
		return true;
	}
	return false;
}

bool ADvorCharacter::StandFromSeat()
{
	if (SeatSt != 2 || SeatT < 0.35f) return false;
	FVector Spot;
	if (!FindStandSpot(Spot)) { LastInteract = TEXT("blocked"); ShowHint(TEXT("Не встать - мешает."), 1.5f); return false; }
	SeatExitLoc = Spot;
	SeatSt = 3; SeatT = 0.f;
	SeatFromLoc = Camera->GetComponentLocation();
	SeatFromRot = Camera->GetComponentQuat();
	return true;
}

void ADvorCharacter::TickSeat(float Dt)
{
	SeatT += Dt;
	const float Facing = Seat ? Seat->GetSitFacingYaw() : GetActorRotation().Yaw;
	if (Controller && SeatSt != 3)
	{
		// look = control rotation relative to the seat facing, clamped (written back so it never drifts past the limit)
		const FRotator CR = Controller->GetControlRotation();
		const float YR = Seat ? Seat->YawRange : 100.f;
		const float PMin = Seat ? Seat->PitchMin : -60.f, PMax = Seat ? Seat->PitchMax : 50.f;
		const float RY = FRotator::NormalizeAxis(CR.Yaw - Facing), RP = FRotator::NormalizeAxis(CR.Pitch);
		const float CY = FMath::Clamp(RY, -YR, YR), CP = FMath::Clamp(RP, PMin, PMax);
		if (!FMath::IsNearlyEqual(CY, RY, 0.01f) || !FMath::IsNearlyEqual(CP, RP, 0.01f)) Controller->SetControlRotation(FRotator(CP, Facing + CY, 0.f));
		SeatLook = FRotator(CP, CY, 0.f);
	}
	const FQuat Look = FRotator(SeatLook.Pitch, Facing + SeatLook.Yaw, 0.f).Quaternion();
	if (Seat) SeatEyeRes = ResolveSeatEye(Seat->GetEyeWorld());
	else SeatEyeRes = GetActorLocation() + FVector(0.f, 0.f, EyeHeight);
	const FVector Eye = SeatEyeRes;
	if (SeatSt == 1)
	{
		const float A = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp(SeatT / SitSeconds, 0.f, 1.f), 2.f);
		Camera->SetWorldLocationAndRotation(FMath::Lerp(SeatFromLoc, Eye, A), FQuat::Slerp(SeatFromRot, Look, A));
		if (SeatT >= SitSeconds) { SeatSt = 2; SeatT = 0.f; }
		Prompt.Empty();
		return;
	}
	if (SeatSt == 2)
	{
		const float Breath = FMath::Sin(SinceStart * 1.1f) * 0.35f;
		Camera->SetWorldLocationAndRotation(Eye + FVector(0.f, 0.f, Breath), Look);
		Prompt = TEXT("E - встать");
		ApplySpeed();
		return;
	}
	if (SeatSt == 3)
	{
		const FVector To = SeatExitLoc + FVector(0.f, 0.f, EyeHeight);
		const FRotator EndRot(SeatLook.Pitch, Facing + SeatLook.Yaw, 0.f);
		const float A = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp(SeatT / StandSeconds, 0.f, 1.f), 2.f);
		Camera->SetWorldLocationAndRotation(FMath::Lerp(SeatFromLoc, To, A), FQuat::Slerp(SeatFromRot, EndRot.Quaternion(), A));
		Prompt.Empty();
		if (SeatT >= StandSeconds) FinishStand();
	}
}

void ADvorCharacter::FinishStand()
{
	const float Facing = Seat ? Seat->GetSitFacingYaw() : GetActorRotation().Yaw;
	if (Seat) Seat->Release(this);
	Seat = nullptr;
	SeatSt = 0; SeatT = 0.f;
	if (FVector::Dist(SeatExitLoc, GetActorLocation()) > 2.f)
		SetActorLocation(SeatExitLoc, false, nullptr, ETeleportType::TeleportPhysics);
	bUseControllerRotationYaw = true;
	if (Controller) Controller->SetControlRotation(FRotator(SeatLook.Pitch, Facing + SeatLook.Yaw, 0.f));
	Camera->SetRelativeLocationAndRotation(FVector(0.f, 0.f, EyeHeight), FRotator::ZeroRotator);
	Camera->bUsePawnControlRotation = true;
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
}

// ---------------------------------------------------------------- stage 14: drivable car
bool ADvorCharacter::EnterCar(ADvorDrivableCar* C)
{
	if (!C) { LastInteract = TEXT("none"); return false; }
	if (C->HasDriver()) { LastInteract = TEXT("occupied"); return false; }
	if (!C->IsNearDriverDoor(GetActorLocation())) { LastInteract = TEXT("car_far"); ShowHint(TEXT("Подойди к водительской двери."), 1.5f); return false; }
	if (GetCharacterMovement()->IsFalling()) { LastInteract = TEXT("busy"); return false; }
	if (!C->SetDriver(this)) { LastInteract = TEXT("occupied"); return false; }
	if (Hands) Hands->Interrupt(TEXT("car"));
	Car = C;
	CarSt = 1; CarT = 0.f; LookIdleT = 0.f;
	bSprinting = false;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	// freeze the first-person view where it is: the camera manager blends from it to the chase camera
	Camera->bUsePawnControlRotation = false;
	bUseControllerRotationYaw = false;
	SetActorEnableCollision(false);
	SetActorHiddenInGame(true);
	if (APlayerController* PC = Cast<APlayerController>(Controller))
	{
		PC->SetControlRotation(FRotator(0.f, C->GetYaw(), 0.f));
		PC->SetViewTargetWithBlend(C, C->BlendIn, VTBlend_EaseInOut, 2.f, false);
	}
	Focused = nullptr;
	Prompt.Empty();
	LastInteract = TEXT("car_enter");
	ShowHint(TEXT("W/S - газ/тормоз, A/D - руль, Space - ручник, мышь - камера, E - выйти"), 5.f);
	return true;
}

bool ADvorCharacter::ExitCar()
{
	if (!Car || CarSt != 2) return false;
	if (FMath::Abs(Car->GetForwardSpeed()) > Car->ExitMaxSpeed) { LastInteract = TEXT("car_fast"); ShowHint(TEXT("Сначала притормози."), 1.5f); return false; }
	const UCapsuleComponent* Cap = GetCapsuleComponent();
	FVector Spot;
	if (!Car->FindExitSpot(this, Cap->GetScaledCapsuleRadius(), Cap->GetScaledCapsuleHalfHeight(), Spot))
	{
		LastInteract = TEXT("car_blocked"); ShowHint(TEXT("Дверь не открыть - тесно."), 1.5f); return false;
	}
	const float CarYaw = Car->GetYaw();
	SetActorLocationAndRotation(Spot, FRotator(0.f, CarYaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	SetActorEnableCollision(true);
	SetActorHiddenInGame(false);
	Camera->SetRelativeLocationAndRotation(FVector(0.f, 0.f, EyeHeight), FRotator::ZeroRotator);
	Camera->bUsePawnControlRotation = true;
	bUseControllerRotationYaw = true;
	Car->ClearDriver();
	if (APlayerController* PC = Cast<APlayerController>(Controller))
	{
		PC->SetControlRotation(FRotator(-5.f, CarYaw, 0.f));
		PC->SetViewTargetWithBlend(this, Car->BlendOut, VTBlend_EaseInOut, 2.f, false);
	}
	CarSt = 3; CarT = 0.f;
	Prompt.Empty();
	LastInteract = TEXT("car_exit");
	return true;
}

void ADvorCharacter::TickCar(float Dt)
{
	CarT += Dt;
	LookIdleT += Dt;
	if (!Car)
	{
		// car destroyed under us: back to walking
		CarSt = 0;
		SetActorEnableCollision(true); SetActorHiddenInGame(false);
		Camera->SetRelativeLocationAndRotation(FVector(0.f, 0.f, EyeHeight), FRotator::ZeroRotator);
		Camera->bUsePawnControlRotation = true; bUseControllerRotationYaw = true;
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		if (APlayerController* PC = Cast<APlayerController>(Controller)) PC->SetViewTarget(this);
		return;
	}
	if (CarSt == 3)
	{
		Prompt.Empty();
		if (CarT >= Car->BlendOut) { CarSt = 0; Car = nullptr; ApplySpeed(); }
		return;
	}
	if (CarSt == 1 && CarT >= Car->BlendIn) CarSt = 2;
	if (CarSt == 2) SetActorLocationAndRotation(Car->GetDriverSeatWorld(), FRotator(0.f, Car->GetYaw(), 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	if (Controller)
	{
		// chase camera orbit = control rotation relative to the car, recentres behind the car after ~1 s without mouse input
		const FRotator CR = Controller->GetControlRotation();
		float RY = FMath::Clamp(FRotator::NormalizeAxis(CR.Yaw - Car->GetYaw()), -160.f, 160.f);
		float RP = FMath::Clamp(FRotator::NormalizeAxis(CR.Pitch), -40.f, 25.f);
		if (LookIdleT > 1.2f && FMath::Abs(Car->GetForwardSpeed()) > 150.f)
		{
			RY = FMath::FInterpTo(RY, 0.f, Dt, 1.6f);
			RP = FMath::FInterpTo(RP, 0.f, Dt, 1.6f);
		}
		Controller->SetControlRotation(FRotator(RP, Car->GetYaw() + RY, 0.f));
		Car->SetCameraLook(RY, RP);
	}
	Prompt = (CarSt == 2 && FMath::Abs(Car->GetForwardSpeed()) <= Car->ExitMaxSpeed) ? FString(TEXT("E - выйти")) : FString();
}

'''
t = t[:a] + seat + t[b:]
t = t.replace('''	if (Seat) Seat->Release(this);
	Seat = nullptr;
	Super::EndPlay(Reason);''', '''	if (Seat) Seat->Release(this);
	Seat = nullptr;
	if (Car) Car->ClearDriver();
	Car = nullptr;
	Super::EndPlay(Reason);''')
save(c, t)

hud = D + 'DvorHUD.cpp'
rep(hud, '\tif (!P->IsLying())\n', '\tif (!P->IsLying() && !P->IsInCar())\n')
print('char ok')
