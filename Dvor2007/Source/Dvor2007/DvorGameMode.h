#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "DvorGameMode.generated.h"

/** Spawns ADvorCharacter at the PlayerStart tagged "Wake" (the bed in L_Flat) if present. */
UCLASS()
class DVOR2007_API ADvorGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ADvorGameMode();
	virtual void StartPlay() override;
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;
	virtual bool ShouldSpawnAtStartSpot(AController* Player) override { return false; }
};
