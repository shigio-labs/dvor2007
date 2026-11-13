// Stage10 (new file): curtain built on the existing door interaction (E prompt, smooth reversible tween).
// Panels are gathered procedurally (scaled/compressed toward an anchor edge); this is not a cloth simulation.
#pragma once
#include "CoreMinimal.h"
#include "DvorDoor.h"
#include "DvorCurtain.generated.h"

class UBoxComponent;

UCLASS()
class DVOR2007_API ADvorCurtain : public ADvorDoor
{
	GENERATED_BODY()
public:
	ADvorCurtain();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Curtain") TArray<TObjectPtr<AActor>> Panels;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Curtain") TArray<FVector> Anchors;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Curtain") TArray<FVector> GatherAxes;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Curtain") TArray<int32> LocalAxis;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Curtain") TArray<float> RatioClosed;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Curtain") TArray<float> RatioOpen;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Curtain") float RefAngle = 90.f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Curtain") TObjectPtr<UBoxComponent> CurtainHit;

	UFUNCTION(BlueprintCallable, Category = "Curtain") float GetOpenFraction();
	UFUNCTION(BlueprintCallable, Category = "Curtain") float GetPanelRatio(int32 Index) const;

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	TArray<FTransform> OrigXf;
	TArray<float> CurRatio;
	float LastF = -1.f;
	void ApplyFraction(float F);
};