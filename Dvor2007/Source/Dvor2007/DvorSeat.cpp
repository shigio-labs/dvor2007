#include "DvorSeat.h"
#include "Components/BoxComponent.h"

ADvorSeat::ADvorSeat()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Hit = CreateDefaultSubobject<UBoxComponent>(TEXT("Hit"));
	Hit->SetupAttachment(Root);
	Hit->SetBoxExtent(FVector(20.f, 20.f, 8.f));
	Hit->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Hit->SetCollisionResponseToAllChannels(ECR_Ignore);
	Hit->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Hit->SetGenerateOverlapEvents(false);
	Hit->SetCanEverAffectNavigation(false);
	SitPoint = CreateDefaultSubobject<USceneComponent>(TEXT("SitPoint"));
	SitPoint->SetupAttachment(Root);
}

FVector ADvorSeat::GetSitWorld() const
{
	return SitPoint ? SitPoint->GetComponentLocation() : GetActorLocation();
}

float ADvorSeat::GetSitFacingYaw() const
{
	const float Base = SitPoint ? SitPoint->GetComponentRotation().Yaw : GetActorRotation().Yaw;
	return FRotator::NormalizeAxis(Base + FacingYawOffset);
}

FVector ADvorSeat::GetEyeWorld() const
{
	const FVector F = FRotator(0.f, GetSitFacingYaw(), 0.f).Vector();
	return GetSitWorld() + FVector(0.f, 0.f, EyeHeight) - F * BackOffset;
}

bool ADvorSeat::Claim(AActor* A)
{
	if (!IsFreeFor(A)) return false;
	Occupant = A;
	return true;
}

void ADvorSeat::Release(AActor* A)
{
	if (Occupant == A) Occupant = nullptr;
}

void ADvorSeat::EndPlay(const EEndPlayReason::Type Reason)
{
	Occupant = nullptr;
	Super::EndPlay(Reason);
}

FString ADvorSeat::GetPrompt(const AActor* For) const
{
	if (!IsFreeFor(For)) return FString(TEXT("Занято"));
	return SeatKind == TEXT("bench") ? FString(TEXT("E - сесть на скамейку")) : FString(TEXT("E - сесть"));
}