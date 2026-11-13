#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "DvorAssetRepair.generated.h"

class USkeletalMesh;

// Explicit editor repair for legacy imports whose FBX root changed.
// Kept out of gameplay: no skeleton is modified at runtime.
UCLASS()
class DVOR2007_API UDvorAssetRepair : public UBlueprintFunctionLibrary
{
 GENERATED_BODY()
public:
 UFUNCTION(BlueprintCallable, Category="Dvor|Editor")
 static FString InspectSkeleton(USkeletalMesh* Mesh);
 UFUNCTION(BlueprintCallable, Category="Dvor|Editor")
 static bool RebuildSkeletonFromMesh(USkeletalMesh* Mesh);
};
