$ErrorActionPreference='Stop'
$root='C:\Users\pauul\source\Dvor2007'
$enc=New-Object System.Text.UTF8Encoding($true)
function Ed($file,[array]$pairs){
  $p=Join-Path $root $file; $t=[IO.File]::ReadAllText($p,[Text.Encoding]::UTF8)
  for($i=0;$i -lt $pairs.Count;$i+=2){ $a=$pairs[$i] -replace "`r",""; $b=$pairs[$i+1] -replace "`r",""
    $n=([regex]::Matches($t,[regex]::Escape($a))).Count; if($n -ne 1){ throw "$file pair $($i/2): found $n" }
    $t=$t.Replace($a,$b) }
  [IO.File]::WriteAllText($p,$t,$enc); "ok $file"
}
# ---------------- car cpp
Ed 'DvorDrivableCar.cpp' @(
'	SpringArm->bEnableCameraRotationLag = true;
',
'	SpringArm->bEnableCameraRotationLag = false; // stage 15: mouse orbit is direct; only the car''s own turning is smoothed (FollowYaw)
',
'	SpringArm->TargetArmLength = ArmLength;
',
'	TargetArm = CurArm = FMath::Clamp(ArmLength, ArmLengthMin, ArmLengthMax);
	SpringArm->TargetArmLength = CurArm;
',
'	LookYaw = LookPitch = 0.f;
	bSettled = false;
',
'	LookYaw = LookPitch = 0.f;
	FollowYaw = Yaw; BackBlend = 0.f; bLookBack = false; CurArm = TargetArm; // zoom is kept between rides
	bSettled = false;
',
'ADvorDrivableCar::ClearDriver()
{
',
'ADvorDrivableCar::ClearDriver()
{
	bLookBack = false;
',
'	SpringArm->SetWorldRotation(FRotator(FMath::Clamp(CamPitch + LookPitch, -70.f, 30.f), Yaw + LookYaw, 0.f));
',
'	// stage 15 free orbit: the mouse offset (LookYaw/LookPitch, relative to the car) is applied directly; FollowYaw trails the
	// car heading so corners are smooth but the camera never returns behind the car by itself.
	FollowYaw = FRotator::NormalizeAxis(FollowYaw + FRotator::NormalizeAxis(Yaw - FollowYaw) * FMath::Clamp(Dt * CamRotLagSpeed, 0.f, 1.f));
	BackBlend = FMath::FInterpTo(BackBlend, bLookBack ? 1.f : 0.f, Dt, LookBackSpeed);
	CurArm = FMath::FInterpTo(CurArm, TargetArm, Dt, ZoomInterpSpeed);
	SpringArm->TargetArmLength = CurArm;
	const float OP = FMath::Clamp(CamPitch + LookPitch, OrbitPitchMin, OrbitPitchMax);
	const float CY = LookYaw + FRotator::NormalizeAxis(180.f - LookYaw) * BackBlend;
	const float CP = FMath::Lerp(OP, CamPitch, BackBlend);
	SpringArm->SetWorldRotation(FRotator(CP, FollowYaw + CY, 0.f));
')
$p=Join-Path $root 'DvorDrivableCar.cpp'; $t=[IO.File]::ReadAllText($p,[Text.Encoding]::UTF8)
$t=$t.TrimEnd("`n")+"`n`nfloat ADvorDrivableCar::GetCamRelYaw() const { return FRotator::NormalizeAxis(SpringArm->GetComponentRotation().Yaw - Yaw); }`nfloat ADvorDrivableCar::GetCamPitch() const { return SpringArm->GetComponentRotation().Pitch; }`n"
[IO.File]::WriteAllText($p,$t,$enc)
# ---------------- character header
Ed 'DvorCharacter.h' @(
'	UFUNCTION(BlueprintCallable, Category = "Dvor|Test") bool DvorTestMouse(float DX, float DY);
',
'	UFUNCTION(BlueprintCallable, Category = "Dvor|Test") bool DvorTestMouse(float DX, float DY);
	UFUNCTION(BlueprintCallable, Category = "Dvor|Test") bool DvorTestWheel(float Notches);
',
'	void BeerPressed(const FInputActionValue& V);
',
'	void BeerPressed(const FInputActionValue& V);
	void CarZoom(const FInputActionValue& V);
	void LookBackOn(const FInputActionValue& V);
	void LookBackOff(const FInputActionValue& V);
',
'	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Beer;
',
'	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Beer;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Zoom;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_LookBack;
')
# ---------------- character cpp
Ed 'DvorCharacter.cpp' @(
'	IA_Beer = NewObject<UInputAction>(this, TEXT("IA_DvorBeer")); IA_Beer->ValueType = EInputActionValueType::Boolean;
',
'	IA_Beer = NewObject<UInputAction>(this, TEXT("IA_DvorBeer")); IA_Beer->ValueType = EInputActionValueType::Boolean;
	IA_Zoom = NewObject<UInputAction>(this, TEXT("IA_DvorZoom")); IA_Zoom->ValueType = EInputActionValueType::Axis1D;
	IA_LookBack = NewObject<UInputAction>(this, TEXT("IA_DvorLookBack")); IA_LookBack->ValueType = EInputActionValueType::Boolean;
',
'	IMC->MapKey(IA_Beer, EKeys::B);
',
'	IMC->MapKey(IA_Beer, EKeys::B);
	IMC->MapKey(IA_Zoom, EKeys::MouseWheelAxis);           // car camera zoom
	IMC->MapKey(IA_LookBack, EKeys::MiddleMouseButton);    // car: hold to look back
',
'	EIC->BindAction(IA_Beer, ETriggerEvent::Started, this, &ADvorCharacter::BeerPressed);
',
'	EIC->BindAction(IA_Beer, ETriggerEvent::Started, this, &ADvorCharacter::BeerPressed);
		EIC->BindAction(IA_Zoom, ETriggerEvent::Triggered, this, &ADvorCharacter::CarZoom);
		EIC->BindAction(IA_LookBack, ETriggerEvent::Started, this, &ADvorCharacter::LookBackOn);
		EIC->BindAction(IA_LookBack, ETriggerEvent::Completed, this, &ADvorCharacter::LookBackOff);
',
'void ADvorCharacter::InteractPressed(const FInputActionValue&) { DvorInteract(); }
',
'void ADvorCharacter::InteractPressed(const FInputActionValue&) { DvorInteract(); }
void ADvorCharacter::CarZoom(const FInputActionValue& V) { const float N = V.Get<float>(); if (Car && CarSt != 3 && !FMath::IsNearlyZero(N)) Car->AddCameraZoom(N); }
void ADvorCharacter::LookBackOn(const FInputActionValue&) { if (Car && CarSt != 3) Car->SetLookBack(true); }
void ADvorCharacter::LookBackOff(const FInputActionValue&) { if (Car) Car->SetLookBack(false); }
',
'bool ADvorCharacter::DvorTestMouse(float DX, float DY)
',
'bool ADvorCharacter::DvorTestWheel(float Notches)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return false;
	return PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseWheelAxis, IE_Axis, Notches, 1));
}

bool ADvorCharacter::DvorTestMouse(float DX, float DY)
',
'		// chase camera orbit = control rotation relative to the car, recentres behind the car after ~1 s without mouse input
		const FRotator CR = Controller->GetControlRotation();
		float RY = FMath::Clamp(FRotator::NormalizeAxis(CR.Yaw - Car->GetYaw()), -160.f, 160.f);
		float RP = FMath::Clamp(FRotator::NormalizeAxis(CR.Pitch), -40.f, 25.f);
		if (LookIdleT > 1.2f && FMath::Abs(Car->GetForwardSpeed()) > 150.f)
		{
			RY = FMath::FInterpTo(RY, 0.f, Dt, 1.6f);
			RP = FMath::FInterpTo(RP, 0.f, Dt, 1.6f);
		}
',
'		// stage 15: free orbit. Control rotation relative to the car = camera offset, full 360 in yaw, pitch clamped so the
		// total arm pitch stays in [OrbitPitchMin, OrbitPitchMax]. No auto-recentre unless the car has bAutoRecentre
		// (then only after RecentreDelay s without mouse input and while driving forward fast).
		const FRotator CR = Controller->GetControlRotation();
		float RY = FRotator::NormalizeAxis(CR.Yaw - Car->GetYaw());
		float RP = FMath::Clamp(FRotator::NormalizeAxis(CR.Pitch), Car->OrbitPitchMin - Car->CamPitch, Car->OrbitPitchMax - Car->CamPitch);
		if (Car->bAutoRecentre && LookIdleT > Car->RecentreDelay && Car->GetForwardSpeed() > Car->RecentreMinSpeed)
		{
			RY = FMath::FInterpTo(RY, 0.f, Dt, Car->RecentreRate);
			RP = FMath::FInterpTo(RP, 0.f, Dt, Car->RecentreRate);
		}
',
'ShowHint(TEXT("W/S - газ/тормоз, A/D - руль, Space - ручник, мышь - камера, E - выйти"), 5.f);',
'ShowHint(TEXT("W/S - газ/тормоз, A/D - руль, Space - ручник, мышь - камера вокруг, колесо - ближе/дальше, средняя кнопка - назад, E - выйти"), 6.f);'
)
# ---------------- autopilot: wheel op + camera checks
Ed 'DvorAutoPilot.cpp' @(
'	if (X.Op == TEXT("mouse")) { P->DvorTestMouse(X.A, X.B); NextWp(); return; }
',
'	if (X.Op == TEXT("mouse")) { P->DvorTestMouse(X.A, X.B); NextWp(); return; }
	if (X.Op == TEXT("wheel")) { P->DvorTestWheel(X.A); NextWp(); return; }
',
'		else if (K == TEXT("cam_dist"))
',
'		else if (K == TEXT("car_cam"))
		{
			// chase camera yaw relative to the car nose within [A, B] (deg, normalised -180..180), optional pitch check C (= max |pitch - C| 8)
			ADvorDrivableCar* Cr = FindCar(Arg);
			const float RY = Cr ? Cr->GetCamRelYaw() : 0.f, CP = Cr ? Cr->GetCamPitch() : 0.f;
			D = FString::Printf(TEXT("rel_yaw=%.1f pitch=%.1f lookback=%d"), RY, CP, Cr && Cr->IsLookBack() ? 1 : 0);
			b = Cr && (X.X == TEXT("abs") ? (FMath::Abs(RY) >= X.A && FMath::Abs(RY) <= X.B) : (RY >= X.A && RY <= X.B));
		}
		else if (K == TEXT("car_pitch"))
		{
			ADvorDrivableCar* Cr = FindCar(Arg);
			const float CP = Cr ? Cr->GetCamPitch() : 0.f;
			D = FString::Printf(TEXT("pitch=%.1f want %.1f..%.1f"), CP, X.A, X.B); b = Cr && CP >= X.A && CP <= X.B;
		}
		else if (K == TEXT("car_arm"))
		{
			ADvorDrivableCar* Cr = FindCar(Arg);
			const float T = Cr ? Cr->GetArmTarget() : 0.f, C = Cr ? Cr->GetArmCurrent() : 0.f;
			D = FString::Printf(TEXT("arm_target=%.0f arm_now=%.0f want %.0f..%.0f"), T, C, X.A, X.B); b = Cr && T >= X.A && T <= X.B && FMath::Abs(C - T) < 40.f;
		}
		else if (K == TEXT("cam_dist"))
')
