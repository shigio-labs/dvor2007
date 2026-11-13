#include "DvorSwitch.h"
#include "Components/BoxComponent.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInterface.h"

ADvorSwitch::ADvorSwitch()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Hit = CreateDefaultSubobject<UBoxComponent>(TEXT("Hit"));
	Hit->SetupAttachment(Root);
	Hit->SetBoxExtent(FVector(6.f, 9.f, 9.f));
	Hit->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Hit->SetCollisionResponseToAllChannels(ECR_Ignore);
	Hit->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Hit->SetGenerateOverlapEvents(false);
	Hit->SetCanEverAffectNavigation(false);
}

void ADvorSwitch::BeginPlay()
{
	Super::BeginPlay();
	OrigMats.Reset();
	for (int32 i = 0; i < EmissiveActors.Num(); ++i)
	{
		UMaterialInterface* M = nullptr;
		if (AActor* A = EmissiveActors[i])
			if (UStaticMeshComponent* C = A->FindComponentByClass<UStaticMeshComponent>())
				M = C->GetMaterial(EmissiveSlots.IsValidIndex(i) ? EmissiveSlots[i] : 0);
		OrigMats.Add(M);
	}
	if (RockerActor && RockerActor->GetRootComponent()) RockerBase = RockerActor->GetActorRotation();
	bCached = true;
	Apply();
}

void ADvorSwitch::Toggle() { SetOn(!bOn); }

void ADvorSwitch::SetOn(bool bNewOn)
{
	bOn = bNewOn;
	Apply();
}

void ADvorSwitch::Apply()
{
	for (AActor* A : LightActors)
	{
		if (!A) continue;
		TArray<ULightComponent*> Ls; A->GetComponents<ULightComponent>(Ls);
		for (ULightComponent* L : Ls) L->SetVisibility(bOn);
	}
	for (AActor* A : OnOnlyActors) if (A) A->SetActorHiddenInGame(!bOn);
	for (AActor* A : OffOnlyActors) if (A) A->SetActorHiddenInGame(bOn);
	if (bCached)
	{
		for (int32 i = 0; i < EmissiveActors.Num(); ++i)
		{
			AActor* A = EmissiveActors[i];
			if (!A) continue;
			UStaticMeshComponent* C = A->FindComponentByClass<UStaticMeshComponent>();
			if (!C) continue;
			const int32 Slot = EmissiveSlots.IsValidIndex(i) ? EmissiveSlots[i] : 0;
			UMaterialInterface* M = bOn ? (OrigMats.IsValidIndex(i) ? OrigMats[i].Get() : nullptr) : OffMaterial.Get();
			if (M) C->SetMaterial(Slot, M);
		}
	}
	if (RockerActor && RockerDeg != 0.f && RockerActor->GetRootComponent() && RockerActor->GetRootComponent()->Mobility == EComponentMobility::Movable)
		RockerActor->SetActorRotation(RockerBase + FRotator(0.f, 0.f, bOn ? 0.f : RockerDeg));
}

int32 ADvorSwitch::CountLights() const
{
	int32 N = 0;
	for (AActor* A : LightActors) if (A) { TArray<ULightComponent*> Ls; A->GetComponents<ULightComponent>(Ls); N += Ls.Num(); }
	return N;
}

int32 ADvorSwitch::CountVisibleLights() const
{
	int32 N = 0;
	for (AActor* A : LightActors) if (A) { TArray<ULightComponent*> Ls; A->GetComponents<ULightComponent>(Ls); for (ULightComponent* L : Ls) if (L->IsVisible()) ++N; }
	return N;
}

FString ADvorSwitch::GetPrompt() const
{
	return bOn ? FString(TEXT("E - выключить свет")) : FString(TEXT("E - включить свет"));
}