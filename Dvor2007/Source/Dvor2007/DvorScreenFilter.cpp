#include "DvorScreenFilter.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	const TCHAR* GFilterMaterials[] = { nullptr,
		TEXT("/Game/Dvor2007/PostProcess/M_PP_Kino2007.M_PP_Kino2007"),
		TEXT("/Game/Dvor2007/PostProcess/M_PP_Phone2007.M_PP_Phone2007"),
		TEXT("/Game/Dvor2007/PostProcess/M_PP_PS1.M_PP_PS1"),
		TEXT("/Game/Dvor2007/PostProcess/M_PP_VHS.M_PP_VHS"),
		TEXT("/Game/Dvor2007/PostProcess/M_PP_Noir.M_PP_Noir") };
	const TCHAR* GFilterNames[] = { TEXT("Без фильтра"), TEXT("Кино"), TEXT("Камера телефона"), TEXT("PS1"), TEXT("VHS-кассета"), TEXT("Комикс-нуар") };
	const TCHAR* GIniSection = TEXT("/Script/Dvor2007.DvorScreenFilter");
	constexpr float GPS1Rows = 240.f;   // PlayStation-like 240 lines

	UDvorScreenFilter* FindFilter(UWorld* World)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		APawn* P = PC ? PC->GetPawn() : nullptr;
		return P ? P->FindComponentByClass<UDvorScreenFilter>() : nullptr;
	}
	FAutoConsoleCommandWithWorldAndArgs GDvorFilterCmd(
		TEXT("dvor.filter"),
		TEXT("Screen look: 0 none, 1 film, 2 camera phone, 3 PS1, 4 VHS, 5 noir comic (no argument: next)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (UDvorScreenFilter* F = FindFilter(World))
			{
				if (Args.Num() > 0) F->SetMode(FCString::Atoi(*Args[0]), true); else F->Cycle(1);
			}
		}));
}

UDvorScreenFilter::UDvorScreenFilter()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UDvorScreenFilter::BeginPlay()
{
	Super::BeginPlay();
	UWorld* W = GetWorld();
	if (!W) return;
	FActorSpawnParameters SP;
	SP.ObjectFlags |= RF_Transient;
	Volume = W->SpawnActor<APostProcessVolume>(SP);
	if (Volume)
	{
		Volume->bUnbound = true;
		Volume->Priority = 10000.f;   // above every level volume
		Volume->BlendWeight = 1.f;
	}
	Mids.SetNum(Count);
	for (int32 i = 1; i < Count; ++i)
	{
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, GFilterMaterials[i])) Mids[i] = UMaterialInstanceDynamic::Create(M, this);
		else UE_LOG(LogTemp, Warning, TEXT("DVOR_FILTER missing %s"), GFilterMaterials[i]);
	}
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/PostProcess/M_PP_Kawaii.M_PP_Kawaii"))) OverlayMid = UMaterialInstanceDynamic::Create(M, this);
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/PostProcess/M_PP_LensRain.M_PP_LensRain"))) LensMid = UMaterialInstanceDynamic::Create(M, this);
	int32 Start = 0;
	GConfig->GetInt(GIniSection, TEXT("Mode"), Start, GGameUserSettingsIni);
	FParse::Value(FCommandLine::Get(), TEXT("DvorFilter="), Start);   // tests and quick looks
	SetMode(FMath::Clamp(Start, 0, int32(Count) - 1), false);
}

void UDvorScreenFilter::EndPlay(const EEndPlayReason::Type Reason)
{
	RestoreCVars();
	Super::EndPlay(Reason);
}

FString UDvorScreenFilter::GetModeName() const
{
	return GFilterNames[FMath::Clamp(Mode, 0, int32(Count) - 1)];
}

float UDvorScreenFilter::GetLabelAge() const { return float(FPlatformTime::Seconds() - LabelStart); }
float UDvorScreenFilter::GetModeAge() const { return float(FPlatformTime::Seconds() - ModeStart); }

void UDvorScreenFilter::SetMode(int32 NewMode, bool bShowLabel)
{
	const int32 N = int32(Count);
	Mode = ((NewMode % N) + N) % N;
	const double Now = FPlatformTime::Seconds();
	ModeStart = Now;
	if (bShowLabel) LabelStart = Now;
	Apply();
	GConfig->SetInt(GIniSection, TEXT("Mode"), Mode, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
	UE_LOG(LogTemp, Display, TEXT("DVOR_FILTER mode=%d %s"), Mode, *GetModeName());
}

void UDvorScreenFilter::Apply()
{
	ApplyBlendables();
	if (Mode == PS1)
	{
		// Real low resolution (it also makes the frame much cheaper), nearest upscale, no temporal smoothing, softer textures.
		float H = 900.f;
		if (GEngine && GEngine->GameViewport)
		{
			FVector2D VS;
			GEngine->GameViewport->GetViewportSize(VS);
			if (VS.Y > 0.f) H = VS.Y;
		}
		SetCVar(TEXT("r.ScreenPercentage"), FString::SanitizeFloat(FMath::Clamp(100.f * GPS1Rows / H, 25.f, 100.f)));
		SetCVar(TEXT("r.AntiAliasingMethod"), TEXT("0"));
		SetCVar(TEXT("r.Upscale.Quality"), TEXT("0"));
		SetCVar(TEXT("r.MipMapLODBias"), TEXT("1"));
		if (Mids.IsValidIndex(PS1) && Mids[PS1]) Mids[PS1]->SetScalarParameterValue(TEXT("Rows"), GPS1Rows);
	}
	else
	{
		RestoreCVars();
	}
}

void UDvorScreenFilter::SetCVar(const TCHAR* Name, const FString& Value)
{
	if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Name))
	{
		if (!SavedCVars.Contains(Name)) SavedCVars.Add(Name, V->GetString());
		V->Set(*Value, ECVF_SetByCode);
	}
}

void UDvorScreenFilter::RestoreCVars()
{
	for (const TPair<FString, FString>& KV : SavedCVars)
	{
		if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(*KV.Key)) V->Set(*KV.Value, ECVF_SetByCode);
	}
	SavedCVars.Reset();
}

void UDvorScreenFilter::ApplyBlendables()
{
	if (!Volume) return;
	FPostProcessSettings& S = Volume->Settings;
	S.WeightedBlendables.Array.Reset();
	// drops on the lens lie under everything else
	if (LensMid && LensW > 0.01f) S.WeightedBlendables.Array.Add(FWeightedBlendable(1.f, LensMid));
	// the overlay first (lower blendable priority in the material too): the chosen look is applied over the pink world
	if (OverlayMid && OverlayW > 0.003f) S.WeightedBlendables.Array.Add(FWeightedBlendable(OverlayW, OverlayMid));
	if (Mids.IsValidIndex(Mode) && Mids[Mode]) S.WeightedBlendables.Array.Add(FWeightedBlendable(1.f, Mids[Mode]));
}

void UDvorScreenFilter::SetLensRain(float Amount)
{
	Amount = FMath::Clamp(Amount, 0.f, 1.5f);
	if (FMath::IsNearlyEqual(Amount, LensW, 0.002f) && !(Amount <= 0.f && LensW > 0.f)) return;
	const bool bWas = LensW > 0.01f, bNow = Amount > 0.01f;
	LensW = Amount;
	if (LensMid) LensMid->SetScalarParameterValue(TEXT("Amount"), Amount);
	if (bWas != bNow) ApplyBlendables();
}

void UDvorScreenFilter::SetOverlay(float Weight)
{
	Weight = FMath::Clamp(Weight, 0.f, 1.f);
	if (FMath::Abs(Weight - OverlayW) < 0.004f && !((Weight <= 0.f || Weight >= 1.f) && Weight != OverlayW)) return;
	OverlayW = Weight;
	ApplyBlendables();
}
