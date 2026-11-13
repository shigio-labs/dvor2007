#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorWorldSetup.generated.h"

class ULevel;
class ADvorKnockable;
class ADvorMatrixScreen;

/**
 * Stage 16 runtime world rules (spawned by ADvorGameMode::StartPlay), so content workers only tag actors:
 *  - "Knockable" tag  -> physics stand-in (ADvorKnockable); "NoKnock" opts out of the name-based auto list (outdoor levels only).
 *  - "DvorNoCollide" tag, or leaf cards/decals by label/material -> collision off (they used to stop the car at the curb).
 *  - the bedroom CRT gets the Matrix screen.
 * Each streamed level is processed once, when it becomes visible.
 */
UCLASS()
class DVOR2007_API ADvorWorldSetup : public AActor
{
	GENERATED_BODY()
public:
	ADvorWorldSetup();
	virtual void Tick(float DeltaSeconds) override;

	int32 NumKnockables = 0;
	int32 NumLeafNoCol = 0;
	TArray<TWeakObjectPtr<ADvorKnockable>> Knockables;
	TWeakObjectPtr<ADvorMatrixScreen> Screen;

	static ADvorWorldSetup* Get(const UObject* Ctx);
	ADvorKnockable* MobilizeProp(UStaticMeshComponent* Source);
	int32 CountKnocked(float MinMove = 25.f) const;
	ADvorKnockable* FindKnockable(const FString& OrigLabelPart) const;

protected:
	virtual void BeginPlay() override;
	void ProcessLevel(ULevel* L);
	static bool IsLeafLike(const AActor* A, const UPrimitiveComponent* C);
	static bool WantsKnock(const AActor* A, const UStaticMeshComponent* C, bool bOutdoor, float& OutMass);
	TSet<TWeakObjectPtr<ULevel>> Done;
};
