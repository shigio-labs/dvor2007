#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorSwitch.generated.h"

class UBoxComponent;
class UMaterialInterface;

/**
 * Wall light switch (stage 9). E toggles the light components of LightActors (only those lights, never sun/sky),
 * hides/shows OnOnly/OffOnly actors and swaps the listed fixture material slots to OffMaterial while off.
 * Hit box blocks the Visibility channel only (focus trace), no pawn collision. State is transient (session only).
 */
UCLASS()
class DVOR2007_API ADvorSwitch : public AActor
{
	GENERATED_BODY()
public:
	ADvorSwitch();
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Dvor") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Dvor") TObjectPtr<UBoxComponent> Hit;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") bool bOn = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") FString RoomName;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TArray<TObjectPtr<AActor>> LightActors;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TArray<TObjectPtr<AActor>> EmissiveActors;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TArray<int32> EmissiveSlots;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TObjectPtr<UMaterialInterface> OffMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TArray<TObjectPtr<AActor>> OnOnlyActors;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TArray<TObjectPtr<AActor>> OffOnlyActors;
	/** Optional switch mesh; its relative roll flips by RockerDeg so the state is visible. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TObjectPtr<AActor> RockerActor;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float RockerDeg = 0.f;

	UFUNCTION(BlueprintCallable, Category = "Dvor") void Toggle();
	UFUNCTION(BlueprintCallable, Category = "Dvor") void SetOn(bool bNewOn);
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool IsOn() const { return bOn; }
	UFUNCTION(BlueprintCallable, Category = "Dvor") int32 CountVisibleLights() const;
	UFUNCTION(BlueprintCallable, Category = "Dvor") int32 CountLights() const;
	FString GetPrompt() const;

protected:
	virtual void BeginPlay() override;
	void Apply();
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInterface>> OrigMats;
	FRotator RockerBase = FRotator::ZeroRotator;
	bool bCached = false;
};