#include "DvorExposureZone.h"
#include "Components/BoxComponent.h"
#include "Components/PostProcessComponent.h"

ADvorExposureZone::ADvorExposureZone()
{
	PrimaryActorTick.bCanEverTick = false;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	RootComponent = Box;
	// A bounded UPostProcessComponent tests EncompassesPoint via the shape's collision body,
	// so the box needs a query-only body; it ignores every channel (no traces / blocking / overlaps).
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCanEverAffectNavigation(false);
	Box->SetGenerateOverlapEvents(false);
	Box->bHiddenInGame = true;
	PP = CreateDefaultSubobject<UPostProcessComponent>(TEXT("PP"));
	PP->SetupAttachment(Box);
	PP->bUnbound = false;
}

void ADvorExposureZone::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Box->SetBoxExtent(Extent);
	PP->bUnbound = false;
	PP->Priority = Priority;
	PP->BlendRadius = BlendRadius;
	PP->BlendWeight = 1.f;
	FPostProcessSettings& S = PP->Settings;
	S.bOverride_AutoExposureBias = true; S.AutoExposureBias = ExposureBias;
	S.bOverride_AutoExposureMinBrightness = true; S.AutoExposureMinBrightness = EVMin;
	S.bOverride_AutoExposureMaxBrightness = true; S.AutoExposureMaxBrightness = EVMax;
	S.bOverride_BloomIntensity = true; S.BloomIntensity = BloomIntensity;
}
