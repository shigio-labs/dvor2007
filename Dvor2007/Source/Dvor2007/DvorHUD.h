#pragma once
#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "DvorHUD.generated.h"

UCLASS()
class DVOR2007_API ADvorHUD : public AHUD
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
};