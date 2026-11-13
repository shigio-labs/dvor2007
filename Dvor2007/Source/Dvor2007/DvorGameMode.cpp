#include "DvorGameMode.h"
#include "DvorCharacter.h"
#include "DvorHUD.h"
#include "GameFramework/PlayerStart.h"
#include "EngineUtils.h"
#include "DvorAutoPilot.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "DvorWorldSetup.h"

ADvorGameMode::ADvorGameMode()
{
	DefaultPawnClass = ADvorCharacter::StaticClass();
	HUDClass = ADvorHUD::StaticClass();
}

void ADvorGameMode::StartPlay()
{
	Super::StartPlay();
	// stage 16: runtime world rules (knockable props, leaf collision off, Matrix CRT)
	{
		FActorSpawnParameters WP; WP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		GetWorld()->SpawnActor<ADvorWorldSetup>(ADvorWorldSetup::StaticClass(), FTransform::Identity, WP);
	}
	FString Scen;
	if (FParse::Value(FCommandLine::Get(), TEXT("DvorAuto="), Scen) && !Scen.IsEmpty())
	{
		FActorSpawnParameters SP; SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ADvorAutoPilot* A = GetWorld()->SpawnActorDeferred<ADvorAutoPilot>(ADvorAutoPilot::StaticClass(), FTransform::Identity);
		if (A)
		{
			A->Scenario = Scen;
			FParse::Value(FCommandLine::Get(), TEXT("DvorAutoOut="), A->OutDir);
			float M = 0.f; if (FParse::Value(FCommandLine::Get(), TEXT("DvorAutoSec="), M) && M > 1.f) A->MeasureSeconds = M;
			A->FinishSpawning(FTransform::Identity);
		}
	}
}

AActor* ADvorGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
	{
		if (It->PlayerStartTag == FName(TEXT("Wake"))) return *It;
	}
	return Super::ChoosePlayerStart_Implementation(Player);
}
