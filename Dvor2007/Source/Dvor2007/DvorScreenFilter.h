#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DvorScreenFilter.generated.h"

class APostProcessVolume;
class UMaterialInstanceDynamic;

/**
 * Stage 33: switchable whole-screen looks, F8 next / F7 previous (console: dvor.filter N, command line: -DvorFilter=N).
 * 0 none, 1 film, 2 camera phone, 3 PS1, 4 VHS tape, 5 noir comic.
 * Each look is a post-process material on an unbound, top-priority volume, so it works for every camera (on foot, car,
 * cinematics). PS1 also lowers the real render resolution (nearest upscale, no temporal AA, softer textures) and restores
 * the previous console values when another look is picked. The choice is kept in GameUserSettings.ini.
 */
UCLASS()
class DVOR2007_API UDvorScreenFilter : public UActorComponent
{
	GENERATED_BODY()
public:
	UDvorScreenFilter();
	enum EMode : int32 { None = 0, Kino, Phone, PS1, VHS, Noir, Count };
	void Cycle(int32 Dir) { SetMode(Mode + Dir, true); }
	void SetMode(int32 NewMode, bool bShowLabel);
	int32 GetMode() const { return Mode; }
	FString GetModeName() const;
	/** Seconds since the player switched (the HUD shows the name for a few seconds); large when switched silently. */
	float GetLabelAge() const;
	/** Seconds spent in the current look (VHS tape counter, phone clock). */
	float GetModeAge() const;
	/** Stage 35: a temporary whole-world overlay under the chosen look (the craft beer's pink world), weight 0..1. */
	void SetOverlay(float Weight);
	float GetOverlay() const { return OverlayW; }
	/** Rain pass: drops on the lens, 0..1 = how many (each bends the picture like a small lens). Set by the rain actor. */
	void SetLensRain(float Amount);
	float GetLensRain() const { return LensW; }
protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
	void Apply();
	void ApplyBlendables();
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> OverlayMid;
	float OverlayW = 0.f;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> LensMid;
	float LensW = 0.f;
	void SetCVar(const TCHAR* Name, const FString& Value);
	void RestoreCVars();
	UPROPERTY(Transient) TObjectPtr<APostProcessVolume> Volume;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Mids;
	TMap<FString, FString> SavedCVars;
	int32 Mode = 0;
	double LabelStart = -1000.0, ModeStart = 0.0;
};
