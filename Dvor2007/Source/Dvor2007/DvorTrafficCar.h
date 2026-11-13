#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorTrafficCar.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class USpotLightComponent;

/**
 * Courtyard traffic car (VAZ-2104 meshes from ThirdParty/car_vaz2104, separate wheels).
 * Kinematic: follows the closed polyline PathPoints (world space) with pure-pursuit steering,
 * wheels spin around their own centres, stops for the player, pedestrians (tag DvorPed) and other cars (tag DvorCar) ahead.
 */
UCLASS()
class DVOR2007_API ADvorTrafficCar : public AActor
{
	GENERATED_BODY()
public:
	ADvorTrafficCar();
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Xf) override;

	UPROPERTY(EditAnywhere, Category = "Dvor|Traffic") TArray<FVector> PathPoints;
	UPROPERTY(EditAnywhere, Category = "Dvor|Traffic") float MaxSpeed = 400.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Traffic") float Accel = 220.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Traffic") float Decel = 650.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Traffic") float LookAhead = 420.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Traffic") float MaxYawRate = 55.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Traffic") float StartDelay = 0.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Traffic") float StartS = 0.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Traffic") float VisualScale = 1.45f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Traffic") bool bHeadlights = true;

	float GetSpeed() const { return Speed; }
	float GetWheelTurns() const { return WheelAngle / 360.f; }
	float GetTravelled() const { return Travelled; }
	float GetSpinSign() const { return SpinSign; }
	float GetWheelRadius() const { return WheelR * VisualScale; }
	FString GetBlockReason() const { return BlockReason; }
	float GetStoppedSeconds() const { return StoppedT; }
	FVector GetPointAhead(float Dist) const { return PointAt(S + Dist); }
	/** 2D distance from P to the outside of the collision box (0 = inside). */
	float DistanceToBox(const FVector& P) const;
	/** World-space footprint points of the collision box (4 corners + front/rear middle). */
	void GetFootprint(TArray<FVector>& Out) const;

protected:
	virtual void BeginPlay() override;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Box;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> Visual;
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<USceneComponent>> WheelPivots;
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpotLightComponent> LightL;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpotLightComponent> LightR;

	TArray<float> CumLen;
	float TotalLen = 0.f;
	float S = 0.f, Speed = 0.f, Yaw = 0.f, WheelAngle = 0.f, Travelled = 0.f;
	float WheelR = 20.7f, SpinSign = 1.f, GroundZ = 0.f, GroundT = 0.f, T = 0.f, StoppedT = 0.f, CarBlockT = 0.f, IgnoreCarsT = 0.f;
	FVector MeshMin = FVector(-59.5f, -138.f, -1.4f), MeshMax = FVector(59.5f, 140.8f, 96.7f);
	FString BlockReason;
	bool bGathered = false;
	mutable TWeakObjectPtr<ADvorTrafficCar> BlockingCar;
	TArray<TWeakObjectPtr<AActor>> Peds, Cars;

	void BuildPath();
	FVector PointAt(float Arc) const;
	float NearestArc(const FVector& P) const;
	bool PathBlocked(FString& Why) const;
	float HalfLen() const { return 0.5f * (MeshMax.Y - MeshMin.Y) * VisualScale; }
	float HalfWid() const { return 0.5f * (MeshMax.X - MeshMin.X) * VisualScale; }
	void TraceGround(const FVector& P);
};
