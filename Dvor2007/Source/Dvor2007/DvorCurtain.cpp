// Stage10 (new file). See DvorCurtain.h.
#include "DvorCurtain.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"

ADvorCurtain::ADvorCurtain()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	CurtainHit = CreateDefaultSubobject<UBoxComponent>(TEXT("CurtainHit"));
	CurtainHit->SetupAttachment(GetRootComponent());
	CurtainHit->SetBoxExtent(FVector(6.f, 60.f, 80.f));
	CurtainHit->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	CurtainHit->SetCollisionResponseToAllChannels(ECR_Ignore);
	CurtainHit->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	CurtainHit->SetHiddenInGame(true);
}

float ADvorCurtain::GetOpenFraction()
{
	return FMath::Clamp(FMath::Abs(GetCurrentAngle()) / FMath::Max(1.f, FMath::Abs(RefAngle)), 0.f, 1.f);
}

float ADvorCurtain::GetPanelRatio(int32 Index) const
{
	return CurRatio.IsValidIndex(Index) ? CurRatio[Index] : -1.f;
}

void ADvorCurtain::BeginPlay()
{
	Super::BeginPlay();
	TArray<UStaticMeshComponent*> Comps;
	GetComponents<UStaticMeshComponent>(Comps);
	for (UStaticMeshComponent* C : Comps)
	{
		if (!C) continue;
		const FString N = C->GetName();
		if (N == TEXT("Leaf") || N == TEXT("Handle"))
		{
			C->SetVisibility(false, true);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
	OrigXf.SetNum(Panels.Num());
	CurRatio.Init(1.f, Panels.Num());
	for (int32 i = 0; i < Panels.Num(); ++i)
	{
		if (Panels[i]) OrigXf[i] = Panels[i]->GetActorTransform();
	}
	LastF = -1.f;
	ApplyFraction(GetOpenFraction());
}

void ADvorCurtain::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float F = GetOpenFraction();
	if (FMath::Abs(F - LastF) > 1.e-4f) ApplyFraction(F);
}

void ADvorCurtain::ApplyFraction(float F)
{
	const int32 PrevQ = (LastF < 0.f) ? -1 : FMath::FloorToInt(LastF * 4.f + 0.001f);
	const int32 NewQ = FMath::FloorToInt(F * 4.f + 0.001f);
	const bool bLog = (PrevQ != NewQ);
	LastF = F;
	const float E = F * F * (3.f - 2.f * F);
	for (int32 i = 0; i < Panels.Num(); ++i)
	{
		AActor* P = Panels[i];
		if (!P || !OrigXf.IsValidIndex(i)) continue;
		const float Rc = RatioClosed.IsValidIndex(i) ? RatioClosed[i] : 1.f;
		const float Ro = RatioOpen.IsValidIndex(i) ? RatioOpen[i] : 0.4f;
		const float Rt = FMath::Lerp(Rc, Ro, E);
		const FVector A = Anchors.IsValidIndex(i) ? Anchors[i] : OrigXf[i].GetLocation();
		const FVector Ax = (GatherAxes.IsValidIndex(i) ? GatherAxes[i] : FVector::XAxisVector).GetSafeNormal();
		const FVector Rel = OrigXf[i].GetLocation() - A;
		const float Along = FVector::DotProduct(Rel, Ax);
		const FVector Perp = Rel - Ax * Along;
		FVector S = OrigXf[i].GetScale3D();
		const int32 La = LocalAxis.IsValidIndex(i) ? FMath::Clamp(LocalAxis[i], 0, 2) : 0;
		S[La] *= Rt;
		P->SetActorLocation(A + Perp + Ax * Along * Rt, false, nullptr, ETeleportType::TeleportPhysics);
		P->SetActorScale3D(S);
		if (CurRatio.IsValidIndex(i)) CurRatio[i] = Rt;
		if (bLog)
		{
			FVector O, Ext; P->GetActorBounds(false, O, Ext);
			UE_LOG(LogTemp, Display, TEXT("DVOR_CURTAIN %s panel=%d F=%.3f ratio=%.3f x=[%.1f..%.1f]"), *GetActorNameOrLabel(), i, F, Rt, O.X - Ext.X, O.X + Ext.X);
		}
	}
}