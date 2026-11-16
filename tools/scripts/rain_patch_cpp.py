# Rain pass, one-off: the game side of the rain that touches the world.
#   DvorRain: the streak / splash materials become dynamic (lit by the lamps, numbers on console variables), drops gather on
#             the lens while the face is turned up into the rain under the open sky and dry under a roof;
#   DvorScreenFilter: the lens-rain screen material as one more blendable;
#   DvorLook: wet ground and puddles mirror the fog at a low angle (MPC vector FogMirror);
#   DvorAutoPilot: read-outs rain_lens / rain_sky / rain_drops.
import io

SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'


def patch(name, pairs):
    s = io.open(SRC + name, encoding='utf-8').read()
    if '\r\n' in s:
        s = s.replace('\r\n', '\n')
    for a, b in pairs:
        assert s.count(a) == 1, (name, a[:90], s.count(a))
        s = s.replace(a, b)
    io.open(SRC + name, 'w', encoding='utf-8', newline='\n').write(s)
    print('patched', name)


# ---------------------------------------------------------------------------------------------------------- DvorRain
patch('DvorRain.h', [
    ('class UInstancedStaticMeshComponent;\n', 'class UInstancedStaticMeshComponent;\nclass UMaterialInstanceDynamic;\nclass UDvorScreenFilter;\n'),
    ('/** Runtime rain around the active camera. Each drop is respawned only where an upward trace sees open sky,\n'
     ' *  and dies at the first surface below it -> no rain inside flats/stairwells/under canopies. */\n',
     '/** Runtime rain around the active camera. Each drop is respawned only where an upward trace sees open sky,\n'
     ' *  and dies at the first surface below it -> no rain inside flats/stairwells/under canopies.\n'
     ' *  Rain pass (2026-11-16): the streaks and splashes are lit by the lamps and the sky (console: dvor.rain.lit / glow /\n'
     ' *  opacity), and drops gather on the lens while the hero looks up into the rain under the open sky; they dry in a few\n'
     ' *  seconds under a roof (dvor.rain.lens, 0 = no drops on the lens). */\n'),
    ('	UFUNCTION(BlueprintCallable, Category = "Dvor") int32 GetActiveDropCount() const { return ActiveCount; }\n',
     '	UFUNCTION(BlueprintCallable, Category = "Dvor") int32 GetActiveDropCount() const { return ActiveCount; }\n'
     '	/** How wet the lens is, 0..1, and whether the camera stands under the open sky (automation). */\n'
     '	float LensWet = 0.f;\n'
     '	bool bSkyOpen = false;\n'),
    ('	FRandomStream Rng;\n',
     '	FRandomStream Rng;\n'
     '	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> DropMid;\n'
     '	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SplashMid;\n'
     '	TWeakObjectPtr<UDvorScreenFilter> Filter;\n'
     '	float SkyT = 0.f, MatSig = -1.f;\n'
     '	void TickLens(float Dt, const FVector& Cam, float CamPitch);\n'
     '	void PushMaterialNumbers();\n'),
])
patch('DvorRain.cpp', [
    ('#include "Engine/World.h"\n',
     '#include "Engine/World.h"\n'
     '#include "DvorScreenFilter.h"\n'
     '#include "GameFramework/Pawn.h"\n'
     '#include "HAL/IConsoleManager.h"\n'
     '#include "Materials/MaterialInstanceDynamic.h"\n'
     '\n'
     '// Rain pass: the streaks used to have one flat brightness everywhere; now the lamps and the sky light them (they flare\n'
     '// in a lamp\'s cone and go dark between the lamps), with a little glow of their own kept so they never vanish.\n'
     'static TAutoConsoleVariable<float> CVarRainLit(TEXT("dvor.rain.lit"), 0.75f, TEXT("Rain: how much of the light that falls on them the streaks and splashes give back (0 = the old flat rain)."));\n'
     'static TAutoConsoleVariable<float> CVarRainGlow(TEXT("dvor.rain.glow"), 0.10f, TEXT("Rain: the streaks\' own brightness, whatever the light (the old rain had 0.32)."));\n'
     'static TAutoConsoleVariable<float> CVarRainOpacity(TEXT("dvor.rain.opacity"), 0.22f, TEXT("Rain: how solid a streak is (the old rain had 0.2)."));\n'
     'static TAutoConsoleVariable<float> CVarRainLens(TEXT("dvor.rain.lens"), 1.0f, TEXT("Rain: drops on the lens while looking up into the rain, 0..1.5 (0 = none)."));\n'),
    ('	if (DropMaterial) Drops->SetMaterial(0, DropMaterial);\n',
     '	if (DropMaterial) Drops->SetMaterial(0, DropMaterial);\n'
     '	DropMid = Drops->GetMaterial(0) ? Drops->CreateDynamicMaterialInstance(0) : nullptr;\n'),
    ('	if (SplashMaterial) Splashes->SetMaterial(0, SplashMaterial); else if (DropMaterial) Splashes->SetMaterial(0, DropMaterial);\n',
     '	if (SplashMaterial) Splashes->SetMaterial(0, SplashMaterial); else if (DropMaterial) Splashes->SetMaterial(0, DropMaterial);\n'
     '	SplashMid = Splashes->GetMaterial(0) ? Splashes->CreateDynamicMaterialInstance(0) : nullptr;\n'
     '	PushMaterialNumbers();\n'),
    ('void ADvorRain::Tick(float DeltaSeconds)\n{\n	Super::Tick(DeltaSeconds);\n	if (Pos.Num() != NumDrops) return;\n	FVector C = GetActorLocation();\n'
     '	if (APlayerCameraManager* PCM = UGameplayStatics::GetPlayerCameraManager(this, 0)) C = PCM->GetCameraLocation();\n',
     'void ADvorRain::PushMaterialNumbers()\n'
     '{\n'
     '	const float Lit = CVarRainLit.GetValueOnGameThread(), Glow = CVarRainGlow.GetValueOnGameThread(), Op = CVarRainOpacity.GetValueOnGameThread();\n'
     '	const float Sig = Lit * 7.f + Glow * 13.f + Op * 29.f;\n'
     '	if (FMath::IsNearlyEqual(Sig, MatSig, 1e-5f)) return;\n'
     '	MatSig = Sig;\n'
     '	if (DropMid) { DropMid->SetScalarParameterValue(TEXT("Lit"), Lit); DropMid->SetScalarParameterValue(TEXT("Brightness"), Glow); DropMid->SetScalarParameterValue(TEXT("Opacity"), Op); }\n'
     '	if (SplashMid) { SplashMid->SetScalarParameterValue(TEXT("Lit"), Lit); SplashMid->SetScalarParameterValue(TEXT("Brightness"), Glow * 1.2f); }\n'
     '}\n'
     '\n'
     'void ADvorRain::TickLens(float Dt, const FVector& Cam, float CamPitch)\n'
     '{\n'
     '	// under the open sky? looked for along the way the rain falls, a few times a second\n'
     '	SkyT -= Dt;\n'
     '	if (SkyT <= 0.f)\n'
     '	{\n'
     '		SkyT = 0.15f;\n'
     '		FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorRainSky), false, this);\n'
     '		if (APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0)) Q.AddIgnoredActor(Pawn);\n'
     '		const FVector FallDir = FVector(Wind.X, Wind.Y, -FallSpeed).GetSafeNormal();\n'
     '		bSkyOpen = !IsHidden() && !GetWorld()->LineTraceTestByChannel(Cam, Cam - FallDir * 4000.f, ECC_Visibility, Q);\n'
     '	}\n'
     '	// a few drops find the lens even when the hero looks ahead; turned up into the rain it gets wet in two seconds,\n'
     '	// and under a roof it dries in four or five\n'
     '	const float Up = FMath::Clamp((CamPitch - 8.f) / 45.f, 0.f, 1.f);\n'
     '	const float Target = bSkyOpen ? 0.10f + 0.90f * Up : 0.f;\n'
     '	LensWet = FMath::FInterpConstantTo(LensWet, Target, Dt, Target > LensWet ? 0.55f : 0.22f);\n'
     '	if (!Filter.IsValid())\n'
     '		if (APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0)) Filter = Pawn->FindComponentByClass<UDvorScreenFilter>();\n'
     '	if (UDvorScreenFilter* F = Filter.Get()) F->SetLensRain(LensWet * FMath::Clamp(CVarRainLens.GetValueOnGameThread(), 0.f, 1.5f));\n'
     '}\n'
     '\n'
     'void ADvorRain::Tick(float DeltaSeconds)\n{\n	Super::Tick(DeltaSeconds);\n	if (Pos.Num() != NumDrops) return;\n	FVector C = GetActorLocation();\n'
     '	float CamPitch = 0.f;\n'
     '	if (APlayerCameraManager* PCM = UGameplayStatics::GetPlayerCameraManager(this, 0)) { C = PCM->GetCameraLocation(); CamPitch = FRotator::NormalizeAxis(PCM->GetCameraRotation().Pitch); }\n'
     '	PushMaterialNumbers();\n'
     '	TickLens(DeltaSeconds, C, CamPitch);\n'),
])

# ---------------------------------------------------------------------------------------------------- DvorScreenFilter
patch('DvorScreenFilter.h', [
    ('	float GetOverlay() const { return OverlayW; }\n',
     '	float GetOverlay() const { return OverlayW; }\n'
     '	/** Rain pass: drops on the lens, 0..1 = how many (each bends the picture like a small lens). Set by the rain actor. */\n'
     '	void SetLensRain(float Amount);\n'
     '	float GetLensRain() const { return LensW; }\n'),
    ('	float OverlayW = 0.f;\n',
     '	float OverlayW = 0.f;\n'
     '	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> LensMid;\n'
     '	float LensW = 0.f;\n'),
])
patch('DvorScreenFilter.cpp', [
    ('	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/PostProcess/M_PP_Kawaii.M_PP_Kawaii"))) OverlayMid = UMaterialInstanceDynamic::Create(M, this);\n',
     '	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/PostProcess/M_PP_Kawaii.M_PP_Kawaii"))) OverlayMid = UMaterialInstanceDynamic::Create(M, this);\n'
     '	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/PostProcess/M_PP_LensRain.M_PP_LensRain"))) LensMid = UMaterialInstanceDynamic::Create(M, this);\n'),
    ('	// the overlay first (lower blendable priority in the material too): the chosen look is applied over the pink world\n',
     '	// drops on the lens lie under everything else\n'
     '	if (LensMid && LensW > 0.01f) S.WeightedBlendables.Array.Add(FWeightedBlendable(1.f, LensMid));\n'
     '	// the overlay first (lower blendable priority in the material too): the chosen look is applied over the pink world\n'),
    ('void UDvorScreenFilter::SetOverlay(float Weight)\n',
     'void UDvorScreenFilter::SetLensRain(float Amount)\n'
     '{\n'
     '	Amount = FMath::Clamp(Amount, 0.f, 1.5f);\n'
     '	if (FMath::IsNearlyEqual(Amount, LensW, 0.002f) && !(Amount <= 0.f && LensW > 0.f)) return;\n'
     '	const bool bWas = LensW > 0.01f, bNow = Amount > 0.01f;\n'
     '	LensW = Amount;\n'
     '	if (LensMid) LensMid->SetScalarParameterValue(TEXT("Amount"), Amount);\n'
     '	if (bWas != bNow) ApplyBlendables();\n'
     '}\n'
     '\n'
     'void UDvorScreenFilter::SetOverlay(float Weight)\n'),
])

# ------------------------------------------------------------------------------------------------------------ DvorLook
patch('DvorLook.cpp', [
    ('#include "HAL/IConsoleManager.h"\n', '#include "HAL/IConsoleManager.h"\n#include "Kismet/KismetMaterialLibrary.h"\n#include "Materials/MaterialParameterCollection.h"\n'),
    ('// the picture\n',
     '// the wet ground\n'
     'static TAutoConsoleVariable<float> CVarLookMirror(TEXT("dvor.look.mirror"), 1.0f, TEXT("Look 1: how strongly puddles and wet ground mirror the fog at a low angle (Lumen reflections do not see the fog, so without this a puddle is a black hole in a grey evening). 0 = off."));\n'
     '\n'
     '// the picture\n'),
    ('		TWeakObjectPtr<APostProcessVolume> PP;\n', '		TWeakObjectPtr<APostProcessVolume> PP;\n		TWeakObjectPtr<UMaterialParameterCollection> Weather;\n'),
    ('		GLook.bFound = GLook.Fog.IsValid();\n',
     '		// the weather collection the surface materials read; the look writes one value into it: the fog a wet surface mirrors\n'
     '		GLook.Weather = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Dvor2007/Materials/Master/MPC_Dvor_Weather.MPC_Dvor_Weather"));\n'
     '		GLook.bFound = GLook.Fog.IsValid();\n'),
    ('		FDvorLook::Applied = Mode;\n',
     '		if (UMaterialParameterCollection* M = GLook.Weather.Get())\n'
     '			if (UWorld* W = GLook.World.Get())\n'
     '			{\n'
     '				// about what deep fog looks like to the eye: its own colour plus the light of the sky and the lamps in it\n'
     '				const FLinearColor Fog = FLinearColor(CVarLookFogR.GetValueOnGameThread(), CVarLookFogG.GetValueOnGameThread(), CVarLookFogB.GetValueOnGameThread())\n'
     '					* (CVarLookFogLum.GetValueOnGameThread() * 2.5f * FMath::Max(0.f, CVarLookMirror.GetValueOnGameThread()));\n'
     '				UKismetMaterialLibrary::SetVectorParameterValue(W, M, TEXT("FogMirror"), On ? Fog : FLinearColor::Black);\n'
     '			}\n'
     '		FDvorLook::Applied = Mode;\n'),
    ('		+ CVarLookAlbedo.GetValueOnGameThread() * 71.f + CVarLookEv.GetValueOnGameThread() * 73.f;',
     '		+ CVarLookAlbedo.GetValueOnGameThread() * 71.f + CVarLookEv.GetValueOnGameThread() * 73.f + CVarLookMirror.GetValueOnGameThread() * 79.f;'),
])

# ------------------------------------------------------------------------------------------------------- DvorAutoPilot
s = io.open(SRC + 'DvorAutoPilot.cpp', encoding='utf-8').read()
a = '   else if(K==TEXT("gun_look_start"))N=FDvorLook::FogStartNow();else if(K==TEXT("gun_look_indoor"))N=FDvorLook::Indoor*100.f;'
assert s.count(a) == 1
s = s.replace(a, a + '\n   else if(K.StartsWith(TEXT("gun_rain_"))){for(TActorIterator<ADvorRain> It(GetWorld());It;++It){   // rain pass\n'
                     '     if(K==TEXT("gun_rain_lens"))N=It->LensWet*100.f;else if(K==TEXT("gun_rain_sky"))N=It->bSkyOpen?1:0;else if(K==TEXT("gun_rain_drops"))N=It->GetActiveDropCount();break;}}')
io.open(SRC + 'DvorAutoPilot.cpp', 'w', encoding='utf-8', newline='\n').write(s)
print('patched DvorAutoPilot.cpp')
