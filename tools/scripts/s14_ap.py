import sys; sys.path.insert(0, r'D:\dvor2007_work\scripts')
from s14_edit import *
D = r'C:\Users\pauul\source\Dvor2007' + '\\'
c = D + 'DvorCharacter.cpp'
rep(c, '''	if (SeatSt == 2)
	{
		if (StandFromSeat()) LastInteract = TEXT("stand");
		else if (LastInteract != TEXT("blocked")) LastInteract = TEXT("busy");
		return;
	}''', '''	if (SeatSt == 2)
	{
		LastInteract = TEXT("busy");
		if (StandFromSeat()) LastInteract = TEXT("stand"); // StandFromSeat sets "blocked" when there is no free spot
		return;
	}''')
rep(c, '''	CarSt = 3; CarT = 0.f;
	Prompt.Empty();
	LastInteract = TEXT("car_exit");''', '''	CarSt = 3; CarT = 0.f;
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	Prompt.Empty();
	LastInteract = TEXT("car_exit");''')

h = D + 'DvorAutoPilot.h'
rep(h, 'class ADvorCharacter;\n', 'class ADvorCharacter;\nclass ADvorDrivableCar;\n')
rep(h, '\tfloat HSavedBeer = 0.f;\n', '''	float HSavedBeer = 0.f;
	// stage 14 car steps
	ADvorDrivableCar* FindCar(const FString& Label) const;
	TWeakObjectPtr<ADvorDrivableCar> TestCar;
	FVector CarMarkLoc = FVector::ZeroVector;
	float CarMarkYaw = 0.f;
	int32 CarMarkPedHits = 0, CarMarkWallHits = 0;
''')

a = D + 'DvorAutoPilot.cpp'
rep(a, '#include "DvorHands.h"\n', '#include "DvorHands.h"\n#include "DvorDrivableCar.h"\n')
rep(a, '''ADvorCharacter* ADvorAutoPilot::Pawn() const
{
	return Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
}
''', '''ADvorCharacter* ADvorAutoPilot::Pawn() const
{
	return Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
}

ADvorDrivableCar* ADvorAutoPilot::FindCar(const FString& Label) const
{
	if (ADvorCharacter* P = Pawn()) if (P->GetCar() && Label.IsEmpty()) return P->GetCar();
	if (TestCar.IsValid() && (Label.IsEmpty() || TestCar->GetActorNameOrLabel() == Label)) return TestCar.Get();
	for (TActorIterator<ADvorDrivableCar> It(GetWorld()); It; ++It)
		if (Label.IsEmpty() || It->GetActorNameOrLabel() == Label) return *It;
	return nullptr;
}
''')
# wait: driving / afoot
rep(a, '''		else if (X.S == TEXT("idle")) b = !H->IsBusy();
		if (b) { Log(FString::Printf(TEXT("wait %s done after %.2fs"), *X.S, StepT)); NextWp(); }''', '''		else if (X.S == TEXT("idle")) b = !H->IsBusy();
		else if (X.S == TEXT("driving")) b = P->IsDriving();
		else if (X.S == TEXT("afoot")) b = !P->IsInCar();
		else if (X.S == TEXT("car_stop")) { ADvorDrivableCar* Cr = FindCar(FString()); b = Cr && Cr->GetSpeedKmh() < 1.f; }
		if (b) { Log(FString::Printf(TEXT("wait %s done after %.2fs"), *X.S, StepT)); NextWp(); }''')
# new ops before 'switches'
rep(a, '''	if (X.Op == TEXT("switches"))
	{
		TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
		for (TActorIterator<ADvorSwitch> It(W); It; ++It)''', '''	if (X.Op == TEXT("car_place"))
	{
		// test-only: car_place;<label|empty>;x;y;yaw  (ground found by a trace)
		ADvorDrivableCar* Cr = FindCar(X.S);
		if (!Cr) { HRecord(Id + TEXT("car_place"), false, TEXT("no ADvorDrivableCar in the level")); NextWp(); return; }
		TestCar = Cr;
		Cr->TestPlace(FVector(X.A, X.B, Cr->GetActorLocation().Z), X.C);
		Log(FString::Printf(TEXT("car_place %s -> %s yaw=%.1f"), *Cr->GetActorNameOrLabel(), *Cr->GetActorLocation().ToString(), Cr->GetYaw()));
		NextWp(); return;
	}
	if (X.Op == TEXT("car_near"))
	{
		// test-only: put the player at the driver door, looking at the car (then "tap;E;;;;car_enter" uses the real E path)
		ADvorDrivableCar* Cr = FindCar(X.S);
		if (!Cr) { HRecord(Id + TEXT("car_near"), false, TEXT("no ADvorDrivableCar in the level")); NextWp(); return; }
		TestCar = Cr;
		FVector D = Cr->GetDriverDoorWorld() + Cr->GetActorRightVector() * X.A;
		D.Z += P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.f;
		const FRotator R = FVector(Cr->GetActorLocation() - D).GetSafeNormal2D().Rotation();
		const bool bOk = P->TeleportTo(D, FRotator(0.f, R.Yaw, 0.f));
		P->GetCharacterMovement()->StopMovementImmediately();
		PC->SetControlRotation(FRotator(-12.f, R.Yaw, 0.f));
		Log(FString::Printf(TEXT("car_near %s ok=%d at %s"), *Cr->GetActorNameOrLabel(), bOk ? 1 : 0, *P->GetActorLocation().ToString()));
		if (!bOk) HRecord(Id + TEXT("car_near"), false, TEXT("teleport rejected"));
		NextWp(); return;
	}
	if (X.Op == TEXT("car_mark"))
	{
		ADvorDrivableCar* Cr = FindCar(X.S);
		if (Cr) { CarMarkLoc = Cr->GetActorLocation(); CarMarkYaw = Cr->GetYaw(); CarMarkPedHits = Cr->GetPedHits(); CarMarkWallHits = Cr->GetWallHits(); }
		NextWp(); return;
	}
	if (X.Op == TEXT("ped_spawn"))
	{
		// test-only: idle pedestrian X.A cm in front of the car (X.B = sideways offset)
		ADvorDrivableCar* Cr = FindCar(X.S);
		if (!Cr) { HRecord(Id + TEXT("ped_spawn"), false, TEXT("no car")); NextWp(); return; }
		const FVector At = Cr->GetActorLocation() + Cr->GetActorForwardVector() * X.A + Cr->GetActorRightVector() * X.B + FVector(0.f, 0.f, 60.f);
		FActorSpawnParameters Sp; Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ADvorPedestrian* Pd = W->SpawnActor<ADvorPedestrian>(ADvorPedestrian::StaticClass(), At, FRotator(0.f, Cr->GetYaw() + 90.f, 0.f), Sp);
		Log(FString::Printf(TEXT("ped_spawn %s at %s"), Pd ? *Pd->GetName() : TEXT("FAILED"), *At.ToString()));
		if (!Pd) HRecord(Id + TEXT("ped_spawn"), false, TEXT("spawn failed"));
		NextWp(); return;
	}
	if (X.Op == TEXT("car_log"))
	{
		ADvorDrivableCar* Cr = FindCar(FString());
		const FVector CamL = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
		if (Cr) Log(FString::Printf(TEXT("car %s loc=%s yaw=%.1f v=%.1fkmh fwd=%.0f slip=%.0f steer=%.1f pitch=%.2f roll=%.2f wheel_turns=%.2f ped_hits=%d wall_hits=%d last=%s cam=%s driving=%d"),
			*X.S, *Cr->GetActorLocation().ToString(), Cr->GetYaw(), Cr->GetSpeedKmh(), Cr->GetForwardSpeed(), Cr->GetSlipSpeed(), Cr->GetSteerDeg(), Cr->GetBodyPitch(), Cr->GetBodyRoll(),
			Cr->GetWheelTurns(), Cr->GetPedHits(), Cr->GetWallHits(), *Cr->GetLastHit(), *CamL.ToString(), P->IsDriving() ? 1 : 0));
		else Log(TEXT("car_log: no car"));
		NextWp(); return;
	}
	if (X.Op == TEXT("switches"))
	{
		TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
		for (TActorIterator<ADvorSwitch> It(W); It; ++It)''')
# cam_seat uses resolved eye
rep(a, '''			else { const float Dd = FVector::Dist(Cam, S->GetEyeWorld()); D = FString::Printf(TEXT("cam=%s eye=%s d=%.1f standing_eye_z=%.0f"), *Cam.ToString(), *S->GetEyeWorld().ToString(), Dd, L.Z + P->EyeHeight); b = Dd < 3.f && Cam.Z < L.Z + P->EyeHeight - 15.f; }''',
'''			else
			{
				const FVector Tgt = P->GetSeatCamTarget();
				const float Dd = FVector::Dist(Cam, Tgt);
				D = FString::Printf(TEXT("cam=%s target=%s eye=%s d=%.1f pulled=%.1f standing_eye_z=%.0f"), *Cam.ToString(), *Tgt.ToString(), *S->GetEyeWorld().ToString(), Dd, FVector::Dist(Tgt, S->GetEyeWorld()), L.Z + P->EyeHeight);
				b = Dd < 3.f && Cam.Z < L.Z + P->EyeHeight - 15.f;
			}''')
# extra expect keys before 'lying'
rep(a, '''		else if (K == TEXT("lying")) { D = FString::Printf(TEXT("lying=%d"), P->IsLying() ? 1 : 0); b = P->IsLying() == bWant; }''',
'''		else if (K == TEXT("lying")) { D = FString::Printf(TEXT("lying=%d"), P->IsLying() ? 1 : 0); b = P->IsLying() == bWant; }
		else if (K == TEXT("seat_look"))
		{
			// seat_look;;min;max;;pitch|yaw : relative seated look within [A,B]
			const FRotator SL = P->GetSeatLook();
			const float V = X.X == TEXT("yaw") ? SL.Yaw : SL.Pitch;
			D = FString::Printf(TEXT("pitch=%.2f yaw=%.2f"), SL.Pitch, SL.Yaw); b = V >= X.A && V <= X.B;
		}
		else if (K == TEXT("seat_facing"))
		{
			// camera forward yaw vs seat facing within A degrees
			ADvorSeat* S = P->GetSeat();
			const float CY = P->Camera->GetComponentRotation().Yaw;
			const float Dy = S ? FMath::Abs(FMath::FindDeltaAngleDegrees(CY, S->GetSitFacingYaw())) : 999.f;
			D = FString::Printf(TEXT("cam_yaw=%.1f facing=%.1f d=%.1f"), CY, S ? S->GetSitFacingYaw() : 0.f, Dy); b = Dy <= (X.A > 0.f ? X.A : 3.f);
		}
		else if (K == TEXT("driving")) { D = FString::Printf(TEXT("driving=%d in_car=%d hidden=%d"), P->IsDriving() ? 1 : 0, P->IsInCar() ? 1 : 0, P->IsHidden() ? 1 : 0); b = bWant ? (P->IsDriving() && P->IsHidden()) : (!P->IsInCar() && !P->IsHidden()); }
		else if (K == TEXT("view_car")) { AActor* VT = PC->GetViewTarget(); D = VT ? VT->GetName() : TEXT("none"); b = (Cast<ADvorDrivableCar>(VT) != nullptr) == bWant; }
		else if (K == TEXT("car_moved")) { ADvorDrivableCar* Cr = FindCar(Arg); const float Dd = Cr ? FVector::Dist2D(Cr->GetActorLocation(), CarMarkLoc) : -1.f; D = FString::Printf(TEXT("moved=%.0f want>=%.0f"), Dd, X.A); b = Dd >= X.A; }
		else if (K == TEXT("car_still")) { ADvorDrivableCar* Cr = FindCar(Arg); const float Dd = Cr ? FVector::Dist2D(Cr->GetActorLocation(), CarMarkLoc) : 1e9f; D = FString::Printf(TEXT("moved=%.1f want<=%.1f"), Dd, X.A); b = Dd <= X.A; }
		else if (K == TEXT("car_turned")) { ADvorDrivableCar* Cr = FindCar(Arg); const float Dy = Cr ? FMath::FindDeltaAngleDegrees(CarMarkYaw, Cr->GetYaw()) : 0.f; D = FString::Printf(TEXT("dyaw=%.1f want %s%.0f"), Dy, X.X == TEXT("left") ? TEXT("<=-") : TEXT(">="), X.A); b = X.X == TEXT("left") ? Dy <= -X.A : (X.X == TEXT("right") ? Dy >= X.A : FMath::Abs(Dy) >= X.A); }
		else if (K == TEXT("car_speed")) { ADvorDrivableCar* Cr = FindCar(Arg); const float V = Cr ? Cr->GetSpeedKmh() : -1.f; D = FString::Printf(TEXT("kmh=%.1f fwd=%.0f"), V, Cr ? Cr->GetForwardSpeed() : 0.f); b = X.X == TEXT("max") ? (V >= 0.f && V <= X.A) : (X.X == TEXT("reverse") ? (Cr && Cr->GetForwardSpeed() < -X.A) : V >= X.A); }
		else if (K == TEXT("car_slip")) { ADvorDrivableCar* Cr = FindCar(Arg); const float V = Cr ? Cr->GetSlipSpeed() : 0.f; D = FString::Printf(TEXT("slip=%.0f"), V); b = V >= X.A; }
		else if (K == TEXT("car_wheels")) { ADvorDrivableCar* Cr = FindCar(Arg); const float V = Cr ? Cr->GetWheelTurns() : 0.f; D = FString::Printf(TEXT("turns=%.2f steer=%.1f"), V, Cr ? Cr->GetSteerDeg() : 0.f); b = FMath::Abs(V) >= X.A; }
		else if (K == TEXT("car_tilt")) { ADvorDrivableCar* Cr = FindCar(Arg); D = Cr ? FString::Printf(TEXT("pitch=%.2f roll=%.2f"), Cr->GetBodyPitch(), Cr->GetBodyRoll()) : TEXT("no car"); b = Cr && FMath::Max(FMath::Abs(Cr->GetBodyPitch()), FMath::Abs(Cr->GetBodyRoll())) >= X.A; }
		else if (K == TEXT("car_wall_hits")) { ADvorDrivableCar* Cr = FindCar(Arg); const int32 N = Cr ? Cr->GetWallHits() - CarMarkWallHits : 0; D = FString::Printf(TEXT("wall_hits=%d last=%s"), N, Cr ? *Cr->GetLastHit() : TEXT("")); b = N >= int32(X.A); }
		else if (K == TEXT("ped_down"))
		{
			int32 N = 0; FString Who;
			for (TActorIterator<ADvorPedestrian> It(W); It; ++It) if (It->IsDown()) { ++N; Who += It->GetName() + (It->IsRagdoll() ? TEXT("(ragdoll) ") : TEXT("(tumble) ")); }
			ADvorDrivableCar* Cr = FindCar(Arg);
			D = FString::Printf(TEXT("down=%d car_ped_hits=%d %s"), N, Cr ? Cr->GetPedHits() - CarMarkPedHits : -1, *Who); b = N >= int32(X.A);
		}
		else if (K == TEXT("cam_dist"))
		{
			// player camera distance from the pawn: > A in third person, < A in first person (X = "far"/"near")
			const FVector CamL = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : Cam;
			ADvorDrivableCar* Cr = FindCar(Arg);
			const FVector Ref = (Cr && P->IsInCar()) ? Cr->GetActorLocation() : Cam;
			const float Dd = FVector::Dist(CamL, Ref);
			D = FString::Printf(TEXT("cam=%s ref=%s d=%.0f"), *CamL.ToString(), *Ref.ToString(), Dd); b = X.X == TEXT("near") ? Dd <= X.A : Dd >= X.A;
		}''')
rep(a, '''	if (X.Op == TEXT("end"))
	{
		P->DvorTestKey(TEXT("W"), false);
		Report->SetArrayField(TEXT("checks"), HChecks);''', '''	if (X.Op == TEXT("end"))
	{
		for (const TCHAR* K : { TEXT("W"), TEXT("S"), TEXT("A"), TEXT("D"), TEXT("SpaceBar") }) P->DvorTestKey(K, false);
		Report->SetArrayField(TEXT("checks"), HChecks);''')
print('ap ok')
