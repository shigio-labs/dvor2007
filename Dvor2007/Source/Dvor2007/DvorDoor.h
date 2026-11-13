#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorDoor.generated.h"

class UStaticMeshComponent;
class UMaterialInterface;

/** Hinged door: E toggles it. Leaf is the engine cube scaled to LeafSize (X thickness, Y width, Z height), hinge at local origin, leaf extends along +Y. */
UCLASS()
class DVOR2007_API ADvorDoor : public AActor
{
	GENERATED_BODY()
public:
	ADvorDoor();
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, Category = "Dvor") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Dvor") TObjectPtr<USceneComponent> Hinge;
	UPROPERTY(VisibleAnywhere, Category = "Dvor") TObjectPtr<UStaticMeshComponent> Leaf;
	UPROPERTY(VisibleAnywhere, Category = "Dvor") TObjectPtr<UStaticMeshComponent> Handle;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") FVector LeafSize = FVector(5.f, 88.f, 205.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float OpenAngle = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float OpenSpeedDeg = 140.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") bool bStartOpen = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TObjectPtr<UMaterialInterface> LeafMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TObjectPtr<UMaterialInterface> HandleMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") FString PromptOpen = TEXT("E — открыть дверь");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") FString PromptClose = TEXT("E — закрыть дверь");

	UFUNCTION(BlueprintCallable, Category = "Dvor") void Toggle();
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool IsOpen() const { return bOpen; }
	UFUNCTION(BlueprintCallable, Category = "Dvor") float GetCurrentAngle() const { return Current; }
	FString GetPrompt() const { return bOpen ? PromptClose : PromptOpen; }

protected:
	virtual void BeginPlay() override;
	void ApplyLayout();
	bool bOpen = false;
	float Current = 0.f;
};