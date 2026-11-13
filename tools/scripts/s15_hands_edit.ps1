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
Ed 'DvorHands.h' @(
'class UMaterialInstanceDynamic;
',
'class UMaterialInstanceDynamic;
class UTexture;
',
'	bool AnyPropVisible() const;
',
'	bool AnyPropVisible() const;
	/** Stage 15: the flicked cigarette butt flying / lying on the ground (not counted as a held prop). */
	bool IsButtActive() const { return bButt; }
	bool IsButtResting() const { return bButt && bButtRest; }
	bool IsMaleArms() const { return bMaleArms; }
',
'	void SpawnPuff(const FVector& WorldPos, const FVector& Vel, float Size0, float Size1, float Alpha, float Life);
',
'	void SpawnPuff(const FVector& WorldPos, const FVector& Vel, float Size0, float Size1, float Alpha, float Life, const FLinearColor& Tint = FLinearColor(0.62f, 0.62f, 0.64f));
	void CigFrame(FVector& Filter, FVector& Axis) const;
	void PackFrame(FVector& Top, FVector& Up, FVector& Centre, FVector& Nrm) const;
	void LaunchButt();
	void TickButt(float Dt);
',
'	struct FPuff { UStaticMeshComponent* C = nullptr; UMaterialInstanceDynamic* M = nullptr; FVector P, V; float Age = 0, Life = 0, S0 = 0, S1 = 0, A = 0; };
',
'	struct FPuff { UStaticMeshComponent* C = nullptr; UMaterialInstanceDynamic* M = nullptr; FVector P, V; float Age = 0, Life = 0, S0 = 0, S1 = 0, A = 0, Spin = 0, SpinV = 0; };
	UStaticMeshComponent *PackBox = nullptr, *PackTip1 = nullptr, *PackTip2 = nullptr;
	UStaticMeshComponent *ButtPaper = nullptr, *ButtFilter = nullptr, *ButtEmber = nullptr;
	UMaterialInstanceDynamic* ButtEmberMid = nullptr;
	UPROPERTY(Transient) TArray<TObjectPtr<UTexture>> SmokeTex;
	bool bSpriteSmoke = false, bMaleArms = false, bCigGone = false;
	float CigBurn = 0.f;
	bool bButt = false, bButtRest = false;
	FVector ButtP = FVector::ZeroVector, ButtV = FVector::ZeroVector, ButtAxis = FVector::ForwardVector, ButtSpinAx = FVector::RightVector;
	float ButtAge = 0.f, ButtLen = 8.4f, ButtPuffT = 0.f;
'
)
Ed 'DvorHands.cpp' @(
'#include "Engine/SkeletalMesh.h"
',
'#include "Engine/SkeletalMesh.h"
#include "Engine/Texture.h"
#include "Engine/World.h"
',
'	const float S_LighterOn = 1.0f, S_FlameOn = 2.0f, S_Lit = 2.9f, S_FlameOff = 3.8f, S_LighterOff = 4.4f, S_EarlyOk = 4.2f, S_End = 11.3f;
	const float S_Drag[2][2] = { { 2.9f, 4.2f }, { 7.3f, 8.6f } };
	const float S_Exhale[2][2] = { { 4.6f, 6.2f }, { 9.0f, 10.6f } };
',
'	// stage 15: a 2 s "pack" phase is prepended (pack in the left hand, a cigarette slides out, right fingers take it)
	// and the cigarette is flicked away at the end instead of vanishing.
	const float SP = 2.0f;
	const float S_PackOut = 0.75f, S_CigSlide0 = 0.85f, S_CigSlide1 = 1.35f, S_Take0 = 1.35f, S_Take1 = 1.65f, S_PackAway = 2.25f;
	const float S_LighterOn = 1.0f + SP, S_FlameOn = 2.0f + SP, S_Lit = 2.9f + SP, S_FlameOff = 3.8f + SP, S_LighterOff = 4.4f + SP, S_EarlyOk = 4.2f + SP;
	const float S_FlickWind = 12.7f, S_Release = 12.92f, S_End = 13.8f;
	const float S_Drag[2][2] = { { 2.9f + SP, 4.2f + SP }, { 7.3f + SP, 8.6f + SP } };
	const float S_Exhale[2][2] = { { 4.6f + SP, 6.2f + SP }, { 9.0f + SP, 10.6f + SP } };
	const float PackW = 5.6f, PackD = 2.2f, PackH = 8.6f;
	const FLinearColor ExhaleTint(0.70f, 0.70f, 0.71f), SideTint(0.56f, 0.60f, 0.68f);
',
'	Flame = MakePart(Sph, FlameMid);
',
'	Flame = MakePart(Sph, FlameMid);
	PackBox = MakePart(Cub, Pack);
	PackTip1 = MakePart(Cyl, FilterM);
	PackTip2 = MakePart(Cyl, FilterM);
	// the flicked butt lives in world space and is not one of the held props
	auto MakeLoose = [this](UStaticMesh* Mesh, UMaterialInterface* Mat) {
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner());
		C->SetStaticMesh(Mesh);
		if (Mat) C->SetMaterial(0, Mat);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->SetCastShadow(false);
		C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
		C->SetupAttachment(this);
		C->RegisterComponent();
		C->SetVisibility(false);
		return C;
	};
	ButtEmberMid = Mid(Paper);
	if (ButtEmberMid)
	{
		ButtEmberMid->SetVectorParameterValue(TEXT("Tint"), FLinearColor(0.08f, 0.03f, 0.02f));
		ButtEmberMid->SetVectorParameterValue(TEXT("EmissiveColor"), FLinearColor(1.f, 0.32f, 0.06f));
		ButtEmberMid->SetScalarParameterValue(TEXT("EmissiveMask"), 1.f);
	}
	ButtPaper = MakeLoose(Cyl, Paper);
	ButtFilter = MakeLoose(Cyl, FilterM);
	ButtEmber = MakeLoose(Sph, ButtEmberMid);
',
'	for (int32 i = 0; i < 18; ++i)
	{
		FPuff P;
		P.C = NewObject<UStaticMeshComponent>(GetOwner());
		P.C->SetStaticMesh(Sph);
		P.M = Mid(Glass);
		if (P.M)
',
'	// stage 15: camera-facing smoke sprites (Kenney "Smoke Particles", CC0) instead of grey spheres; spheres stay as fallback
	UMaterialInterface* SmokeM = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/ThirdParty/Smoke/M_DvorSmokePuff.M_DvorSmokePuff"));
	UStaticMesh* PlaneM = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	for (const TCHAR* T : { TEXT("whitePuff00"), TEXT("whitePuff06"), TEXT("whitePuff12"), TEXT("whitePuff18") })
	{
		if (UTexture* Tx = LoadObject<UTexture>(nullptr, *FString::Printf(TEXT("/Game/Dvor2007/ThirdParty/Smoke/Textures/%s.%s"), T, T))) SmokeTex.Add(Tx);
	}
	bSpriteSmoke = SmokeM && PlaneM && SmokeTex.Num() > 0;
	UE_LOG(LogTemp, Display, TEXT("DVOR_HANDS smoke sprites=%d textures=%d"), bSpriteSmoke ? 1 : 0, SmokeTex.Num());
	for (int32 i = 0; i < 32; ++i)
	{
		FPuff P;
		P.C = NewObject<UStaticMeshComponent>(GetOwner());
		P.C->SetStaticMesh(bSpriteSmoke ? PlaneM : Sph);
		P.M = Mid(bSpriteSmoke ? SmokeM : Glass);
		if (P.M && bSpriteSmoke)
		{
			P.M->SetTextureParameterValue(TEXT("Tex"), SmokeTex[i % SmokeTex.Num()]);
			P.M->SetVectorParameterValue(TEXT("Tint"), ExhaleTint);
			P.M->SetScalarParameterValue(TEXT("Opacity"), 0.f);
			P.C->SetMaterial(0, P.M);
		}
		else if (P.M)
',
'	USkeletalMesh* SK = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	if (!SK) { UE_LOG(LogTemp, Warning, TEXT("DVOR_HANDS no SKM_Manny_Simple")); return; }
',
'	// stage 15: male MakeHuman arms (CC0, game_engine rig = UE mannequin bone names); Manny stays as the fallback
	USkeletalMesh* SK = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Dvor2007/ThirdParty/Hands/MH_Male/SKM_MH_Male.SKM_MH_Male"));
	bMaleArms = SK != nullptr;
	if (!SK) SK = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	if (!SK) { UE_LOG(LogTemp, Warning, TEXT("DVOR_HANDS no arms mesh")); return; }
	UE_LOG(LogTemp, Display, TEXT("DVOR_HANDS arms=%s"), *SK->GetName());
',
'	for (int32 m = 0; m < Arms->GetNumMaterials(); ++m)
	{
',
'	for (int32 m = 0; m < Arms->GetNumMaterials() && !bMaleArms; ++m)
	{
',
'	SmokeR = { {0.f, RLow}, {0.9f, RHold}, {1.6f, RMouth}, {4.2f, RMouth}, {5.0f, RHold}, {6.6f, RHold}, {7.3f, RMouth}, {8.6f, RMouth}, {9.4f, RHold}, {10.4f, RHold}, {S_End, RLow} };
	SmokeL = { {0.f, LowL}, {1.2f, LowL}, {2.0f, LNear}, {2.4f, LLight}, {3.7f, LLight}, {S_LighterOff, LowL} };
',
'	// pack phase: the left fist holds the pack upright in front of the chest (anchor = point 6 cm above the grip, i.e. just above the pack top)
	const FVector PUp = FVector(0.15f, 0.25f, 1.f).GetSafeNormal();
	const FPose LPack = MakePose(FVector(32, -2, -10), PUp, FVector(0.25f, 1, 0.1f), 0.45f, 0.5f, 0.30f);
	const FPose LPush = MakePose(FVector(32, -2, -9), PUp, FVector(0.25f, 1, 0.1f), 0.45f, 0.5f, 0.10f);   // thumb pushes the cigarette up
	const FVector FilterOut = LPack.Pos + PUp * 1.8f;
	const FPose RReach = MakePose(FilterOut + FVector(-2, 6, 4), FVector(0.15f, -0.35f, 1), FVector(-0.55f, -0.83f, 0.1f), 0.02f, 0.55f, 0.15f);
	const FPose RTake = MakePose(FilterOut, FVector(0.15f, -0.35f, 1), FVector(-0.55f, -0.83f, 0.1f), cIM, cRP, cT);
	const FPose RWind = MakePose(FVector(29, 14, -15), FVector(0.1f, -0.4f, 1), FVector(-0.4f, -0.9f, 0.1f), cIM, cRP, 0.75f);
	const FPose RFlick = MakePose(FVector(42, 19, -12), FVector(0.2f, -0.3f, 1), FVector(-0.3f, -0.95f, 0), 0.f, 0.45f, 0.15f);
	SmokeR = { {0.f, RLow}, {0.6f, RLow}, {1.15f, RReach}, {S_Take0, RTake}, {1.75f, RTake}, {0.9f + SP, RHold}, {1.6f + SP, RMouth}, {4.2f + SP, RMouth}, {5.0f + SP, RHold}, {6.6f + SP, RHold},
		{7.3f + SP, RMouth}, {8.6f + SP, RMouth}, {9.4f + SP, RHold}, {12.4f, RHold}, {S_FlickWind, RWind}, {S_Release + 0.08f, RFlick}, {S_End, RLow} };
	SmokeL = { {0.f, LowL}, {S_PackOut, LPack}, {1.0f, LPack}, {1.2f, LPush}, {1.6f, LPack}, {S_PackAway, LowL}, {1.2f + SP, LowL}, {2.0f + SP, LNear}, {2.4f + SP, LLight}, {3.7f + SP, LLight}, {S_LighterOff, LowL} };
',
'		Vis(CigPaper, bSmoke); Vis(CigFilter, bSmoke); Vis(Ember, bSmoke && bLit);
		if (bSmoke)
		{
			SetCyl(CigFilter, G + N * (CigFilterOut - 1.2f), N, 0.82f, 2.4f);
			SetCyl(CigPaper, G - N * ((CigTipOut - 0.2f) * 0.5f + 0.2f), N, 0.8f, CigTipOut - 0.2f);
			if (Ember) Ember->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromZ(N).ToQuat(), G - N * (CigTipOut - 0.15f), FVector(0.0084f, 0.0084f, 0.006f)));
			if (EmberMid) EmberMid->SetScalarParameterValue(TEXT("EmissiveStrength"), 1.5f + 16.f * EmberHeat);
			if (EmberLight)
			{
				EmberLight->SetVisibility(bLit);
				EmberLight->SetRelativeLocation(G - N * (CigTipOut + 1.0f));
				EmberLight->SetIntensity(bLit ? 1.5f + 7.f * EmberHeat : 0.f);
			}
		}
',
'		const bool bCig = bSmoke && !bCigGone && !(bAway && ActT < S_Take0);
		Vis(CigPaper, bCig); Vis(CigFilter, bCig); Vis(Ember, bCig && bLit);
		if (bCig)
		{
			FVector Fl, Ax; CigFrame(Fl, Ax);
			const float Lp = FMath::Max(0.6f, (CigTipOut - 0.2f) * (1.f - CigBurn));   // the paper burns down
			SetCyl(CigFilter, Fl - Ax * 1.2f, Ax, 0.82f, 2.4f);
			SetCyl(CigPaper, Fl - Ax * (2.4f + Lp * 0.5f), Ax, 0.8f, Lp);
			if (Ember) Ember->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromZ(Ax).ToQuat(), Fl - Ax * (2.4f + Lp - 0.05f), FVector(0.0084f, 0.0084f, 0.006f)));
			if (EmberMid) EmberMid->SetScalarParameterValue(TEXT("EmissiveStrength"), 1.5f + 16.f * EmberHeat);
			if (EmberLight)
			{
				EmberLight->SetVisibility(bLit);
				EmberLight->SetRelativeLocation(Fl - Ax * (2.4f + Lp + 1.0f));
				EmberLight->SetIntensity(bLit ? 1.5f + 7.f * EmberHeat : 0.f);
			}
		}
		else if (EmberLight && EmberLight->IsVisible()) EmberLight->SetVisibility(false);
		// pack (left hand, first 2.25 s)
		const bool bPk = bSmoke && ActT < S_PackAway;
		Vis(PackBox, bPk); Vis(PackTip1, bPk); Vis(PackTip2, bPk);
		if (bPk)
		{
			FVector Top, PU, Cen, PN; PackFrame(Top, PU, Cen, PN);
			const FQuat Q = FRotationMatrix::MakeFromZX(PU, PN).ToQuat();
			PackBox->SetRelativeTransform(FTransform(Q, Cen, FVector(PackD / 100.f, PackW / 100.f, PackH / 100.f)));
			const FVector Across = FVector::CrossProduct(PU, PN).GetSafeNormal();
			SetCyl(PackTip1, Top - PU * 0.35f + Across * 1.3f, PU, 0.8f, 1.0f);
			SetCyl(PackTip2, Top - PU * 0.35f - Across * 0.1f, PU, 0.8f, 1.0f);
		}
',
'void UDvorHandsComponent::SpawnPuff(const FVector& WorldPos, const FVector& Vel, float Size0, float Size1, float Alpha, float Life)
{
',
'void UDvorHandsComponent::SpawnPuff(const FVector& WorldPos, const FVector& Vel, float Size0, float Size1, float Alpha, float Life, const FLinearColor& Tint)
{
',
'	Best->P = WorldPos; Best->V = Vel; Best->Age = 0.f; Best->Life = Life; Best->S0 = Size0; Best->S1 = Size1; Best->A = Alpha;
',
'	Best->P = WorldPos; Best->V = Vel; Best->Age = 0.f; Best->Life = Life; Best->S0 = Size0; Best->S1 = Size1; Best->A = Alpha;
	Best->Spin = FMath::FRandRange(0.f, 6.28f); Best->SpinV = FMath::FRandRange(-0.7f, 0.7f);
	if (Best->M && bSpriteSmoke) Best->M->SetVectorParameterValue(TEXT("Tint"), Tint);
',
'		P.V *= FMath::Max(0.f, 1.f - 1.4f * Dt);
		P.V.Z += 6.f * Dt;
		P.P += P.V * Dt;
		const float S = FMath::Lerp(P.S0, P.S1, FMath::Sqrt(K)) / 100.f;
		P.C->SetWorldLocationAndRotation(P.P, FRotator::ZeroRotator);
',
'		P.V *= FMath::Max(0.f, 1.f - 1.4f * Dt);
		P.V.Z += 6.f * Dt;
		P.V += FVector(FMath::Sin(Clock * 1.7f + P.Spin * 3.f), FMath::Cos(Clock * 1.3f + P.S0), 0.f) * (5.f * Dt);   // slow curl / drift
		P.P += P.V * Dt;
		const float S = FMath::Lerp(P.S0, P.S1, FMath::Sqrt(K)) / 100.f;
		if (bSpriteSmoke)
		{
			P.Spin += P.SpinV * Dt;
			const FVector Dir = (GetComponentLocation() - P.P).GetSafeNormal();
			P.C->SetWorldLocationAndRotation(P.P, FQuat(Dir, P.Spin) * FRotationMatrix::MakeFromZ(Dir).ToQuat());
		}
		else P.C->SetWorldLocationAndRotation(P.P, FRotator::ZeroRotator);
',
'		if (!bAway && ActT >= S_EarlyOk) { SmokesCompleted++; StartAway(0.7f); Metric.Add(TEXT("finished_early_at"), ActT); return TEXT("finish_early"); }
',
'		if (!bAway && ActT >= S_EarlyOk)
		{
			SmokesCompleted++;
			if (bLit && !bCigGone) { LaunchButt(); bCigGone = true; }   // flick the cigarette away
			StartAway(0.7f); Metric.Add(TEXT("finished_early_at"), ActT); return TEXT("finish_early");
		}
',
'	Act = 1; ActT = 0.f; ActLen = S_End; bAway = false; bLit = false; bFlame = false; EmberHeat = 0.f; PuffClock = 0.f;
',
'	Act = 1; ActT = 0.f; ActLen = S_End; bAway = false; bLit = false; bFlame = false; EmberHeat = 0.f; PuffClock = 0.f; CigBurn = 0.f; bCigGone = false;
',
'	Act = 0; bAway = false; bLit = false; bFlame = false; EmberHeat = 0.f;
',
'	Act = 0; bAway = false; bLit = false; bFlame = false; EmberHeat = 0.f; bCigGone = false;
',
'		if (Cross(S_FlameOff)) bFlame = false;
		const bool bDrag = bLit && (In(Now, S_Drag[0]) || In(Now, S_Drag[1]));
',
'		if (Cross(S_FlameOff)) bFlame = false;
		if (Cross(S_Release) && !bCigGone) { if (bLit) LaunchButt(); bCigGone = true; }
		const bool bDrag = bLit && !bCigGone && (In(Now, S_Drag[0]) || In(Now, S_Drag[1]));
		if (bLit && !bCigGone) CigBurn = FMath::Min(0.62f, CigBurn + (Now - Prev) * (bDrag ? 0.075f : 0.012f));
',
'				SpawnPuff(W.TransformPosition(MouthPuff), V, 3.f, 28.f, 0.22f, 2.6f);
',
'				SpawnPuff(W.TransformPosition(MouthPuff), V, 3.f, bSpriteSmoke ? 36.f : 28.f, bSpriteSmoke ? 0.34f : 0.22f, 2.8f, ExhaleTint);
',
'		else if (bLit && !bDrag && PuffClock > 0.45f)
		{
			PuffClock = 0.f;
			SpawnPuff(W.TransformPosition(AnchorPoint(true, A_Filter, CamPose) - CamPose[BHand[0]].GetRotation().RotateVector(PalmLocal[0]).GetSafeNormal() * (CigFilterOut + CigTipOut)),
				FVector(FMath::FRandRange(-3.f, 3.f), FMath::FRandRange(-3.f, 3.f), 14.f), 1.2f, 9.f, 0.10f, 2.2f);
		}
',
'		else if (bLit && !bDrag && !bCigGone && PuffClock > 0.4f)
		{
			PuffClock = 0.f;
			FVector Fl, Ax; CigFrame(Fl, Ax);
			const float Lp = FMath::Max(0.6f, (CigTipOut - 0.2f) * (1.f - CigBurn));
			SpawnPuff(W.TransformPosition(Fl - Ax * (2.4f + Lp)), FVector(FMath::FRandRange(-3.f, 3.f), FMath::FRandRange(-3.f, 3.f), 16.f), 1.2f, bSpriteSmoke ? 11.f : 9.f, bSpriteSmoke ? 0.18f : 0.10f, 2.4f, SideTint);
		}
',
'	TickPuffs(DeltaTime);
	if (Act == 0 || !bRig) return;
',
'	TickPuffs(DeltaTime);
	TickButt(DeltaTime);
	if (Act == 0 || !bRig) return;
',
'		if (ActT > 2.5f && ActT < 3.7f) {',
'		if (ActT > 2.5f + SP && ActT < 3.7f + SP) {',
'		if (T < 0.9f) return TEXT("take");
		if (T < 1.6f) return TEXT("raise");
		if (T < 4.2f) return TEXT("light_drag");
		if (T < 5.0f) return TEXT("lower");
		if (T < 6.6f) return TEXT("hold");
		if (T < 7.3f) return TEXT("raise");
		if (T < 8.6f) return TEXT("drag");
		if (T < 9.4f) return TEXT("lower");
		if (T < 10.4f) return TEXT("hold");
		return TEXT("putaway");
',
'		if (T < S_PackOut) return TEXT("pack");
		if (T < S_Take1) return TEXT("pull");
		if (T < 0.9f + SP) return TEXT("take");
		if (T < 1.6f + SP) return TEXT("raise");
		if (T < 4.2f + SP) return TEXT("light_drag");
		if (T < 5.0f + SP) return TEXT("lower");
		if (T < 6.6f + SP) return TEXT("hold");
		if (T < 7.3f + SP) return TEXT("raise");
		if (T < 8.6f + SP) return TEXT("drag");
		if (T < 9.4f + SP) return TEXT("lower");
		if (T < S_FlickWind) return TEXT("hold");
		if (T < S_Release + 0.08f) return TEXT("flick");
		return TEXT("putaway");
',
'void UDvorHandsComponent::CalibrateBottle()
',
'void UDvorHandsComponent::PackFrame(FVector& Top, FVector& Up, FVector& Centre, FVector& Nrm) const
{
	const int32 s = 1;
	const TArray<FTransform>& Cam = CamPose;
	auto P = [&](int32 I) { return Cam[I].GetLocation(); };
	const FQuat HR = Cam[BHand[s]].GetRotation();
	Nrm = HR.RotateVector(PalmLocal[s]).GetSafeNormal();
	Up = HR.RotateVector(ThumbSideLocal[s]).GetSafeNormal();
	const FVector F0 = ((P(BIdx1[s]) + P(BPinky1[s])) * 0.5f + (P(BIdx2[s]) + P(BPinky2[s])) * 0.5f) * 0.5f;
	Centre = F0 + Nrm * (PackD * 0.5f + 0.4f);
	Top = Centre + Up * (PackH * 0.5f);
}

void UDvorHandsComponent::CigFrame(FVector& Filter, FVector& Axis) const
{
	// hand frame: grip between index and middle finger, filter towards the palm side
	const TArray<FTransform>& Cam = CamPose;
	auto P = [&](int32 I) { return Cam[I].GetLocation(); };
	const FVector N = Cam[BHand[0]].GetRotation().RotateVector(PalmLocal[0]).GetSafeNormal();
	const FVector G = FMath::Lerp((P(BIdx2[0]) + P(BMid2[0])) * 0.5f, (P(BIdx3[0]) + P(BMid3[0])) * 0.5f, 0.3f);
	Filter = G + N * CigFilterOut; Axis = N;
	if (Act != 1 || ActT >= S_Take1) return;
	// before/while taking: the cigarette sits in the pack and slides out of its top, then blends into the fingers
	FVector Top, PU, Cen, PN; PackFrame(Top, PU, Cen, PN);
	const float Slide = Smooth((ActT - S_CigSlide0) / (S_CigSlide1 - S_CigSlide0));
	const FVector FP = Top + PU * (-1.0f + 4.5f * Slide);
	const float W = Smooth((ActT - S_Take0) / (S_Take1 - S_Take0));
	Filter = FMath::Lerp(FP, Filter, W);
	Axis = FMath::Lerp(PU, N, W).GetSafeNormal();
}

void UDvorHandsComponent::LaunchButt()
{
	if (!bRig || !ButtPaper || !ButtFilter) return;
	const FTransform W = CamToWorld();
	FVector Fl, Ax; CigFrame(Fl, Ax);
	ButtLen = 2.4f + FMath::Max(0.6f, (CigTipOut - 0.2f) * (1.f - CigBurn));
	ButtAxis = W.TransformVectorNoScale(Ax).GetSafeNormal();
	ButtP = W.TransformPosition(Fl) - ButtAxis * (ButtLen * 0.5f);
	ButtV = W.TransformVectorNoScale(FVector(470.f, 120.f, 190.f));
	if (const AActor* O = GetOwner()) ButtV += O->GetVelocity();
	ButtSpinAx = FVector::CrossProduct(ButtAxis, FVector::UpVector).GetSafeNormal();
	if (ButtSpinAx.IsNearlyZero()) ButtSpinAx = FVector::RightVector;
	bButt = true; bButtRest = false; ButtAge = 0.f; ButtPuffT = 0.f;
	Metric.Add(TEXT("butt_launched_at"), ActT);
	UE_LOG(LogTemp, Display, TEXT("DVOR_HANDS butt launched len=%.1f burn=%.2f"), ButtLen, CigBurn);
}

void UDvorHandsComponent::TickButt(float Dt)
{
	if (!bButt) return;
	ButtAge += Dt;
	if (!bButtRest)
	{
		const FVector P0 = ButtP;
		ButtV.Z -= 980.f * Dt;
		ButtV *= FMath::Max(0.f, 1.f - 0.25f * Dt);
		FVector P1 = P0 + ButtV * Dt;
		FHitResult Hit;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorButt), false, GetOwner());
		if (UWorld* World = GetWorld(); World && World->LineTraceSingleByChannel(Hit, P0, P1, ECC_Visibility, Q))
		{
			P1 = Hit.ImpactPoint + Hit.ImpactNormal * 0.45f;
			ButtV = FMath::GetReflectionVector(ButtV, Hit.ImpactNormal) * 0.28f;
			if (ButtV.Size() < 70.f || (Hit.ImpactNormal.Z > 0.7f && ButtV.Size() < 130.f))
			{
				bButtRest = true; ButtV = FVector::ZeroVector;
				ButtAxis = FVector::VectorPlaneProject(ButtAxis, Hit.ImpactNormal).GetSafeNormal();
				if (ButtAxis.IsNearlyZero()) ButtAxis = FVector::ForwardVector;
				Metric.Add(TEXT("butt_landed_after"), ButtAge);
			}
		}
		else ButtAxis = FQuat(ButtSpinAx, 14.f * Dt).RotateVector(ButtAxis).GetSafeNormal();
		ButtP = P1;
		if (ButtAge > 5.f) bButtRest = true;
	}
	const float Glow = FMath::Clamp(1.f - ButtAge / 9.f, 0.f, 1.f);
	const FVector Fl = ButtP + ButtAxis * (ButtLen * 0.5f);
	const FQuat Q = FRotationMatrix::MakeFromZ(ButtAxis).ToQuat();
	ButtFilter->SetWorldTransform(FTransform(Q, Fl - ButtAxis * 1.2f, FVector(0.0082f, 0.0082f, 0.024f)));
	ButtPaper->SetWorldTransform(FTransform(Q, Fl - ButtAxis * (2.4f + (ButtLen - 2.4f) * 0.5f), FVector(0.008f, 0.008f, (ButtLen - 2.4f) / 100.f)));
	const FVector EmberP = Fl - ButtAxis * (ButtLen - 0.05f);
	ButtEmber->SetWorldTransform(FTransform(Q, EmberP, FVector(0.0084f, 0.0084f, 0.006f)));
	if (!ButtPaper->IsVisible()) { ButtPaper->SetVisibility(true); ButtFilter->SetVisibility(true); }
	if (ButtEmber->IsVisible() != (Glow > 0.02f)) ButtEmber->SetVisibility(Glow > 0.02f);
	if (ButtEmberMid) ButtEmberMid->SetScalarParameterValue(TEXT("EmissiveStrength"), 0.5f + 14.f * Glow * (0.8f + 0.2f * FMath::Sin(Clock * 9.f)));
	ButtPuffT += Dt;
	if (Glow > 0.15f && ButtPuffT > 0.35f)
	{
		ButtPuffT = 0.f;
		SpawnPuff(EmberP, FVector(FMath::FRandRange(-3.f, 3.f), FMath::FRandRange(-3.f, 3.f), 15.f), 1.0f, bSpriteSmoke ? 9.f : 7.f, (bSpriteSmoke ? 0.16f : 0.08f) * Glow, 2.2f, SideTint);
	}
	if (ButtAge > 25.f)
	{
		bButt = false;
		ButtPaper->SetVisibility(false); ButtFilter->SetVisibility(false); ButtEmber->SetVisibility(false);
	}
}

void UDvorHandsComponent::CalibrateBottle()
'
)
Ed 'DvorAutoPilot.cpp' @(
'	W(TEXT("until"), TEXT(""), 1.0f); W(TEXT("tap"), TEXT("C"), 0, TEXT("ignored"));  // too early to finish
	W(TEXT("until"), TEXT(""), 2.7f); W(TEXT("check"), TEXT("flame_on")); W(TEXT("shot"), TEXT("hands_smoke_light"));
	W(TEXT("until"), TEXT(""), 3.6f); W(TEXT("check"), TEXT("lit")); W(TEXT("check"), TEXT("cig_onscreen")); W(TEXT("shot"), TEXT("hands_smoke_drag1"));
	W(TEXT("until"), TEXT(""), 5.8f); W(TEXT("check"), TEXT("flame_off")); W(TEXT("check"), TEXT("fingers_onscreen")); W(TEXT("check"), TEXT("wrist_info")); W(TEXT("shot"), TEXT("hands_smoke_hold"));
	W(TEXT("until"), TEXT(""), 7.9f); W(TEXT("shot"), TEXT("hands_smoke_drag2"));
	W(TEXT("until"), TEXT(""), 9.6f); W(TEXT("shot"), TEXT("hands_smoke_exhale"));
	W(TEXT("wait_idle"), TEXT("full"), 16.f);
	W(TEXT("check"), TEXT("arms_hidden")); W(TEXT("check"), TEXT("props_hidden")); W(TEXT("metrics"), TEXT("smoke_full"));
	W(TEXT("check"), TEXT("smokes"), 1);
',
'	// stage 15: +2 s pack phase at the start (pack, pull, take) and a flick at the end
	W(TEXT("until"), TEXT(""), 1.0f); W(TEXT("tap"), TEXT("C"), 0, TEXT("ignored"));  // too early to finish
	W(TEXT("check"), TEXT("pack_visible")); W(TEXT("shot"), TEXT("hands_smoke_pack"));
	W(TEXT("until"), TEXT(""), 1.5f); W(TEXT("shot"), TEXT("hands_smoke_pull"));
	W(TEXT("until"), TEXT(""), 4.7f); W(TEXT("check"), TEXT("flame_on")); W(TEXT("shot"), TEXT("hands_smoke_light"));
	W(TEXT("until"), TEXT(""), 5.6f); W(TEXT("check"), TEXT("lit")); W(TEXT("check"), TEXT("cig_onscreen")); W(TEXT("shot"), TEXT("hands_smoke_drag1"));
	W(TEXT("until"), TEXT(""), 7.8f); W(TEXT("check"), TEXT("flame_off")); W(TEXT("check"), TEXT("fingers_onscreen")); W(TEXT("check"), TEXT("wrist_info")); W(TEXT("shot"), TEXT("hands_smoke_hold"));
	W(TEXT("until"), TEXT(""), 9.9f); W(TEXT("shot"), TEXT("hands_smoke_drag2"));
	W(TEXT("until"), TEXT(""), 11.6f); W(TEXT("shot"), TEXT("hands_smoke_exhale"));
	W(TEXT("until"), TEXT(""), 13.0f); W(TEXT("check"), TEXT("butt")); W(TEXT("shot"), TEXT("hands_smoke_flick"));
	W(TEXT("wait_idle"), TEXT("full"), 16.f);
	W(TEXT("check"), TEXT("arms_hidden")); W(TEXT("check"), TEXT("props_hidden")); W(TEXT("metrics"), TEXT("smoke_full"));
	W(TEXT("check"), TEXT("smokes"), 1);
	W(TEXT("sleep"), TEXT(""), 1.5f); W(TEXT("check"), TEXT("butt_rest"));
',
'	W(TEXT("until"), TEXT(""), 5.0f); W(TEXT("tap"), TEXT("C"), 0, TEXT("finish_early"));
',
'	W(TEXT("until"), TEXT(""), 7.0f); W(TEXT("tap"), TEXT("C"), 0, TEXT("finish_early"));
',
'	W(TEXT("until"), TEXT(""), 2.3f); W(TEXT("press"), TEXT("LeftShift"));
',
'	W(TEXT("until"), TEXT(""), 4.3f); W(TEXT("press"), TEXT("LeftShift"));
',
'	if (Name == TEXT("cig_onscreen")) return OnScreen(H->CigTipWorld());
',
'	if (Name == TEXT("cig_onscreen")) return OnScreen(H->CigTipWorld());
	if (Name == TEXT("pack_visible")) { D = FString::Printf(TEXT("props=%d phase=%s male=%d"), H->AnyPropVisible() ? 1 : 0, *H->GetPhaseName(), H->IsMaleArms() ? 1 : 0); return H->AnyPropVisible() && H->GetPhaseName() == TEXT("pull"); }
	if (Name == TEXT("butt")) { D = FString::Printf(TEXT("active=%d"), H->IsButtActive() ? 1 : 0); return H->IsButtActive(); }
	if (Name == TEXT("butt_rest")) { D = FString::Printf(TEXT("active=%d rest=%d"), H->IsButtActive() ? 1 : 0, H->IsButtResting() ? 1 : 0); return H->IsButtResting(); }
'
)
