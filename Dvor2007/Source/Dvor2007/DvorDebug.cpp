// Stage 35: debug / review console commands (not gameplay).
#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "DvorCharacter.h"
#include "Kismet/GameplayStatics.h"

// dvor.yard.dump <file>: every small static mesh near the ground with the surface it stands on (label, mesh, material).
// Used to review what is standing on the yard drives.
static FAutoConsoleCommandWithWorldAndArgs GYardDump(TEXT("dvor.yard.dump"), TEXT("dvor.yard.dump <file.tsv> [maxZ]: list small props near the ground and the surface under them."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		if (!W || Args.Num() < 1) return;
		const float MaxZ = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 260.f;
		FString Out = TEXT("label\tclass\tmesh\tx\ty\tz\tex\tey\tez\tmobility\thidden\tunder_label\tunder_mesh\tunder_mat\tunder_z\tlevel\n");
		int32 N = 0;
		for (TActorIterator<AActor> It(W); It; ++It)
		{
			AActor* A = *It;
			TInlineComponentArray<UStaticMeshComponent*> Comps(A);
			for (UStaticMeshComponent* C : Comps)
			{
				if (!C || !C->GetStaticMesh() || C->IsA<UInstancedStaticMeshComponent>() || !C->IsRegistered()) continue;
				const FBoxSphereBounds B = C->Bounds;
				if (B.BoxExtent.GetMax() > 420.f || B.Origin.Z - B.BoxExtent.Z > MaxZ || B.Origin.Z + B.BoxExtent.Z < -120.f) continue;
				FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorYardDump), false, A);
				FHitResult H;
				const FVector Top(B.Origin.X, B.Origin.Y, B.Origin.Z + B.BoxExtent.Z + 5.f);
				FString UL, UM, UMat; float UZ = -99999.f;
				if (W->LineTraceSingleByChannel(H, Top, Top - FVector(0, 0, B.BoxExtent.Z * 2.f + 400.f), ECC_Visibility, Q))
				{
					UL = H.GetActor() ? H.GetActor()->GetActorNameOrLabel() : TEXT("-");
					if (const UStaticMeshComponent* SC = Cast<UStaticMeshComponent>(H.GetComponent())) { UM = GetNameSafe(SC->GetStaticMesh()); UMat = GetNameSafe(SC->GetMaterial(0)); }
					else if (H.GetComponent()) { UM = H.GetComponent()->GetClass()->GetName(); UMat = GetNameSafe(H.GetComponent()->GetMaterial(0)); }
					UZ = H.ImpactPoint.Z;
				}
				Out += FString::Printf(TEXT("%s\t%s\t%s\t%.0f\t%.0f\t%.0f\t%.0f\t%.0f\t%.0f\t%d\t%d\t%s\t%s\t%s\t%.0f\t%s\n"),
					*A->GetActorNameOrLabel(), *A->GetClass()->GetName(), *GetNameSafe(C->GetStaticMesh()), B.Origin.X, B.Origin.Y, B.Origin.Z,
					B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z, int32(C->Mobility.GetValue()), (A->IsHidden() || !C->IsVisible()) ? 1 : 0,
					*UL, *UM, *UMat, UZ, A->GetLevel() ? *A->GetLevel()->GetOuter()->GetName() : TEXT("-"));
				++N;
			}
		}
		const bool bOk = FFileHelper::SaveStringToFile(Out, *Args[0], FFileHelper::EEncodingOptions::ForceUTF8);
		UE_LOG(LogTemp, Display, TEXT("DVOR_DEBUG yard dump rows=%d saved=%d %s"), N, bOk ? 1 : 0, *Args[0]);
	}));

static FAutoConsoleCommandWithWorldAndArgs GGiveRifle(TEXT("dvor.give.akm"), TEXT("dvor.give.akm [rounds] [reserve]: give and equip the AKM (test)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* C = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!C) return;
		C->GiveRifle(Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 30, Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 90);
		UE_LOG(LogTemp, Display, TEXT("DVOR_WEAPON give akm ammo=%d reserve=%d"), C->Ammo, C->ReserveAmmo);
	}));
