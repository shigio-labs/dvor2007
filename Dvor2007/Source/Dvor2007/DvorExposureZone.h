// Stage 7 (Grok Bot 2026-11-08): bounded exposure/post-process zone for interiors (flat, kitchen, stairwell).
// UPostProcessComponent with bUnbound=false blends inside its parent shape (the box).
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorExposureZone.generated.h"

class UBoxComponent;
class UPostProcessComponent;

UCLASS()
class DVOR2007_API ADvorExposureZone : public AActor
{
	GENERATED_BODY()
public:
	ADvorExposureZone();
	virtual void OnConstruction(const FTransform& Transform) override;

	UPROPERTY(VisibleAnywhere, Category = "Dvor") TObjectPtr<UBoxComponent> Box;
	UPROPERTY(VisibleAnywhere, Category = "Dvor") TObjectPtr<UPostProcessComponent> PP;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") FVector Extent = FVector(200.f, 200.f, 150.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float ExposureBias = -0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float EVMin = -2.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float EVMax = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float Priority = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float BlendRadius = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float BloomIntensity = 0.2f;
};
