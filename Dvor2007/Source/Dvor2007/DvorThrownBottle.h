#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorThrownBottle.generated.h"
class UStaticMeshComponent;
class UInstancedStaticMeshComponent;
/** Swept ballistic projectile. Glass fragments settle visually; only a small grounded patch cuts feet. */
UCLASS()
class DVOR2007_API ADvorThrownBottle : public AActor
{
 GENERATED_BODY()
public:
 ADvorThrownBottle();
 virtual void Tick(float Dt) override;
 void Launch(FVector Velocity);
 static void FitBottle(UStaticMeshComponent* Mesh);
 static int32 Launched;
 static int32 Shattered;
 static int32 PlayerHits;
 UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Bottle;
 UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Shards;
private:
 void Break(const FHitResult& Hit);
 FVector V,Patch;
 struct FShard {FVector P,V;FRotator R;bool Rest=false;};
 TArray<FShard> Pieces;
 bool Broken=false,Grounded=false;
 float Age=0,HazardT=0;
};
