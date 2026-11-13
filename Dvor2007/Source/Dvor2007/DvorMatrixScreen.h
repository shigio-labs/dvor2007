#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorMatrixScreen.generated.h"

class UStaticMeshComponent;
class UCanvasRenderTarget2D;
class UMaterialInstanceDynamic;
class URectLightComponent;
class UFont;
class UCanvas;

/**
 * Stage 16: the bedroom CRT plays the "Wake up, Seregga..." scene (green monospace text typed character by character,
 * blinking block cursor, scanlines, vignette/flicker in M_DvorScreen) on a canvas render target, always on.
 * Spawned by ADvorWorldSetup in front of the monitor mesh; it also tints the existing CRT rect light green and
 * modulates it with the amount of text on screen.
 */
UCLASS()
class DVOR2007_API ADvorMatrixScreen : public AActor
{
	GENERATED_BODY()
public:
	ADvorMatrixScreen();
	virtual void Tick(float DeltaSeconds) override;
	/** Fit the screen plane on the front face of Monitor (front = towards Toward, e.g. the keyboard/chair). */
	void PlaceOn(UPrimitiveComponent* Monitor, const FVector& Toward, URectLightComponent* Light);

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Screen;
	UPROPERTY(EditAnywhere, Category = "Dvor|Screen") float CharsPerSecond = 9.f;
	/** stage 16z: type the text once and stop with a blinking cursor (no loop). */
	UPROPERTY(EditAnywhere, Category = "Dvor|Screen") bool bTypeOnce = true;
	UPROPERTY(EditAnywhere, Category = "Dvor|Screen") float UpdateHz = 24.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Screen") float ActiveDistance = 2500.f;
	/** Plane size as a fraction of the monitor case width, and centre offset (cm, viewer-right / up) onto the CRT glass. */
	UPROPERTY(EditAnywhere, Category = "Dvor|Screen") float SizeFrac = 0.62f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Screen") float OffsetRight = 1.7f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Screen") float OffsetUp = 2.2f;
	/** Emissive gain of the text (material "Boost"). */
	UPROPERTY(EditAnywhere, Category = "Dvor|Screen") float Brightness = 5.f;

	int32 GetTypedChars() const { return TotalTyped; }
	int32 GetDrawCount() const { return Draws; }
	int32 GetPage() const { return Page; }
	FString GetShownText() const { return Shown; }
	bool IsPlaced() const { return bPlaced; }

protected:
	virtual void BeginPlay() override;
	UFUNCTION() void OnDraw(UCanvas* C, int32 W, int32 H);
	UPROPERTY(Transient) TObjectPtr<UCanvasRenderTarget2D> RT;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> MID;
	UPROPERTY(Transient) TObjectPtr<UFont> Font;
	TWeakObjectPtr<URectLightComponent> Glow;
	float GlowBase = 0.f;
	TArray<FString> Pages;
	int32 Page = 0, Typed = 0, TotalTyped = 0;
	float PageT = 0.f, NextChar = 0.f, DrawAcc = 0.f, Time = 0.f;
	int32 Phase = 0;   // 0 typing, 1 hold, 2 blank
	bool bStarted = false; float NearT = 0.f;
	FString Shown;
	bool bCursor = true, bPlaced = false, bDirty = true;
	float TextScale = 0.f;   // auto-fit: longest page fills ~86% of the render target width
	int32 Draws = 0;
	FRandomStream Rng;
};
