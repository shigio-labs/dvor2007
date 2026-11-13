#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorAutoPilot.generated.h"

class ADvorCharacter;
class ADvorDrivableCar;

/**
 * Automated standalone checks, spawned by ADvorGameMode only when the command line has -DvorAuto=<scenario>.
 * Scenarios: perf (warm-up, then flat + courtyard frame timing), features (smoking/beer/traffic/pedestrian checks).
 * Writes "DVOR_AUTO" log lines and a JSON report to -DvorAutoOut=<dir> (default Saved/DvorAuto). No effect in normal play.
 */
UCLASS(NotPlaceable)
class DVOR2007_API ADvorAutoPilot : public AActor
{
	GENERATED_BODY()
public:
	ADvorAutoPilot();
	virtual void Tick(float DeltaSeconds) override;
	FString Scenario;
	FString OutDir;
	float MeasureSeconds = 40.f;

	/** Step helpers usable from scenario code. */
	void Log(const FString& S);
protected:
	virtual void BeginPlay() override;
	struct FSample { float Dt, Game, Render, RHI, GPU; };
	void BeginMeasure(const FString& Name);
	void EndMeasure();
	void Finish();
	ADvorCharacter* Pawn() const;
	void TickPerf(float RealDt);
	void TickFeatures(float RealDt);
	void TickTraffic(float RealDt);
	void TickHands(float RealDt);
	void BuildHands();
	void TickInteract(float RealDt);
	void BuildInteract();
	FVector IFrom = FVector::ZeroVector;
	bool HCheck(const FString& Name, float A, FString& Detail);
	void HRecord(const FString& Name, bool bPass, const FString& Detail);
	TArray<TSharedPtr<class FJsonValue>> HChecks, HTimeline;
	FString HLastPhase;
	int32 HPass = 0, HFail = 0;
	float HSavedBeer = 0.f;
	// stage 14 car steps
	ADvorDrivableCar* FindCar(const FString& Label) const;
	TWeakObjectPtr<ADvorDrivableCar> TestCar;
	FVector CarMarkLoc = FVector::ZeroVector;
	float CarMarkYaw = 0.f;
	int32 CarMarkPedHits = 0, CarMarkWallHits = 0;
	void Go(int32 NewPhase);
	bool Warm(float RealDt, float NeedStable, float MaxWait);
	void Shot(const FString& Name);

	int32 Phase = 0;
	float PhaseT = 0.f;
	float Stable = 0.f;
	double LastReal = 0.0;
	FString MeasureName;
	TArray<FSample> Samples;
	TSharedPtr<class FJsonObject> Report;
	TArray<FString> Lines;
	int32 Step = 0;
	float StepT = 0.f;
	TMap<FString, float> Num;
	// route scenario
	struct FWp { FString Op; FString S; float A = 0, B = 0, C = 0; FString X; };
	TArray<FWp> Wps;
	int32 Wi = 0;
	float Best = 1e9f, BestT = 0.f;
	bool bHoldW = false;
	int32 Stuck = 0;
	void BuildRoute();
	void HoldW(bool b);
	void NextWp();
	TSharedPtr<FJsonObject> RouteObj;
};

