#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorRain.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UDvorScreenFilter;
class UMaterialInterface;
class UStaticMesh;

/** Runtime rain around the active camera. Each drop is respawned only where an upward trace sees open sky,
 *  and dies at the first surface below it -> no rain inside flats/stairwells/under canopies.
 *  Rain pass (2026-11-16): the streaks and splashes are lit by the lamps and the sky (console: dvor.rain.lit / glow /
 *  opacity), and drops gather on the lens while the hero looks up into the rain under the open sky; they dry in a few
 *  seconds under a roof (dvor.rain.lens, 0 = no drops on the lens). */
UCLASS()
class DVOR2007_API ADvorRain : public AActor
{
	GENERATED_BODY()
public:
	ADvorRain();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool ShouldTickIfViewportsOnly() const override { return false; }

	UPROPERTY(VisibleAnywhere, Category = "Dvor") TObjectPtr<UInstancedStaticMeshComponent> Drops;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") int32 NumDrops = 5200;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float Radius = 2200.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float Height = 1400.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float FallSpeed = 1050.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") FVector Wind = FVector(60.f, -35.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") FVector DropScale = FVector(0.0022f, 0.0022f, 0.30f);  // stage8: 2.2 mm x 30 cm streaks (was 6 mm x 42 cm rods)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TObjectPtr<UMaterialInterface> DropMaterial;
	/** stage8: short-lived splash discs where drops hit open ground near the camera. */
	UPROPERTY(VisibleAnywhere, Category = "Dvor") TObjectPtr<UInstancedStaticMeshComponent> Splashes;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TObjectPtr<UMaterialInterface> SplashMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") int32 NumSplashes = 360;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float SplashRadius = 1100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float SplashLife = 0.16f;
	UFUNCTION(BlueprintCallable, Category = "Dvor") int32 GetSplashCount() const { return SplashSpawned; }

	UFUNCTION(BlueprintCallable, Category = "Dvor") int32 GetActiveDropCount() const { return ActiveCount; }
	/** How wet the lens is, 0..1, and whether the camera stands under the open sky (automation). */
	float LensWet = 0.f;
	bool bSkyOpen = false;
	UFUNCTION(BlueprintCallable, Category = "Dvor") int32 GetRespawnCount() const { return Respawns; }
	/** Visible (live) drops whose position lies inside the box - used to prove that no rain falls indoors. */
	UFUNCTION(BlueprintCallable, Category = "Dvor") int32 CountLiveDropsInBox(FVector BoxMin, FVector BoxMax) const
	{
		int32 N = 0;
		const FBox Box(BoxMin, BoxMax);
		for (int32 i = 0; i < Pos.Num(); ++i) { if (Live[i] && Box.IsInside(Pos[i])) ++N; }
		return N;
	}

protected:
	void Respawn(int32 i, const FVector& Center, bool bAnyHeight);
	TArray<FVector> Pos;
	TArray<float> KillZ;
	TArray<uint8> Live;
	TArray<uint8> HitSurface;
	TArray<FVector> SplashPos;
	TArray<float> SplashAge;
	TArray<FTransform> SplashXf;
	int32 SplashNext = 0;
	int32 SplashSpawned = 0;
	TArray<FTransform> Xf;
	int32 ActiveCount = 0;
	int32 Respawns = 0;
	FRandomStream Rng;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> DropMid;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SplashMid;
	TWeakObjectPtr<UDvorScreenFilter> Filter;
	float SkyT = 0.f, MatSig = -1.f, BuiltRadius = -1.f, BuiltHeight = 0.f;
	FVector BuiltScale = FVector::OneVector;
	void TickLens(float Dt, const FVector& Cam, float CamPitch);
	void PushMaterialNumbers();
};
