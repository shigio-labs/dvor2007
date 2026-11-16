#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DvorOutbreak.generated.h"

class ADvorCharacter;
class ADvorEnemy;
class ADvorPedestrian;
class AStaticMeshActor;
class UAudioComponent;
class UDvorHordeDirector;
class UDvorPrologue;
class UInstancedStaticMeshComponent;
class ULocalLightComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;

/**
 * Stage 42: the outbreak in the yard. The author (interview, 2026-11-14): "now there is no chaos - it needs chaos, ruin,
 * turmoil": crashes and fire, people dying in front of the player, traces of panic, the «Гармония» cordon.
 *
 * Lives on the hero while the yard chapter runs (made by the story when the yard is set up behind the loading screen).
 * Nothing is placed in the level: the set is built here from what the yard already has, so the peaceful evening of the
 * opening stays untouched.
 *   - a car burns (flames, smoke, a flickering light that casts shadows, crackle), another one screams with its alarm and
 *     blinks, two more have met head-on in the road;
 *   - the cordon: barriers, a «Гармония» car, two floodlights that shine down the road into the fog, a loudspeaker, balloons;
 *   - "resting" residents under pink blankets, dropped things;
 *   - the delivery van of «Гармония-Фарм» with spilled crates of «НЯ!» (it replaces the tasting table the author called silly);
 *   - people die in front of the player: a neighbour runs down the road, a furry catches him, a pink puff, and a minute
 *     later he gets up as one of them. A second pair runs out to meet the hero half-way.
 * Console: dvor.outbreak 0 builds the old quiet yard with the tasting table.
 */
UCLASS()
class DVOR2007_API UDvorOutbreak : public UActorComponent
{
	GENERATED_BODY()
public:
	UDvorOutbreak();
	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Builds the set. Story = who speaks for it (loudspeaker lines) and who holds the spawned things. */
	void Build(UDvorPrologue* Story, UDvorHordeDirector* Horde);
	/** Where the crates of «НЯ!» stand (the story puts its six bottles there); false if the van was not found. */
	bool GetVanSpot(FVector& OutAt, float& OutYaw) const { OutAt = VanSpot; OutYaw = VanYaw; return bVan; }
	bool IsBuilt() const { return bBuilt; }

	// automation
	int32 Fires = 0, Wrecks = 0, Blankets = 0, Barriers = 0, Litter = 0, Floodlights = 0, Alarms = 0;
	int32 VictimsSpawned = 0, VictimsCaught = 0, Converted = 0, ScenesStarted = 0, NavBlocks = 0, Saved = 0;
	float FireLight = 0.f, NearestFire = 1e9f, CordonDist = 1e9f;
	FVector FirstFire = FVector::ZeroVector, CordonAt = FVector::ZeroVector, FirstBlanket = FVector::ZeroVector;

private:
	struct FFire
	{
		FVector At = FVector::ZeroVector;
		float Size = 1.f, Seed = 0.f, Base = 0.f;
		TWeakObjectPtr<UPointLightComponent> Light;
		TWeakObjectPtr<UAudioComponent> Audio;
		int32 FirstFlame = 0, NumFlames = 0, FirstPuff = 0, NumPuffs = 0;
		bool bPopped = false, bShadow = false;
	};
	struct FBlink { TWeakObjectPtr<UPointLightComponent> Light; TWeakObjectPtr<AActor> Lamp; float Phase = 0.f, Peak = 0.f, Rate = .9f; };
	struct FChase
	{
		TWeakObjectPtr<ADvorPedestrian> Victim;
		TWeakObjectPtr<ADvorEnemy> Hunter;
		TArray<FVector> Path;
		FString Species, Line;
		float T = 0.f, DownT = -1.f, Delay = 0.f, RunSpeed = 470.f, HuntSpeed = 600.f;
		int32 State = 0;          // 0 waiting, 4 let go (not running yet), 1 running, 2 caught (lying), 3 over
		bool bStarted = false, bSaved = false;
	};
	struct FPuff { FVector At = FVector::ZeroVector; float Age = 1000.f, Life = 1.f, Size = 1.f; };

	TWeakObjectPtr<UDvorPrologue> Owner;
	TWeakObjectPtr<UDvorHordeDirector> Director;
	TArray<TWeakObjectPtr<AActor>> Made;
	TArray<FFire> FireList;
	TArray<FBlink> Blinks;
	TArray<TWeakObjectPtr<ULocalLightComponent>> Floods;
	TArray<bool> FloodShadow;
	int32 ShadowsNow = -1;
	float FloodsNow = -1.f, HazeNow = -1.f;
	TArray<FChase> Chases;
	TArray<FPuff> PinkPuffs;
	TArray<TWeakObjectPtr<AActor>> BalloonActors;
	TArray<FVector> BalloonHome;
	TArray<FVector> SmokeVel;
	TArray<float> SmokeAge, SmokeLife;
	TArray<int32> SmokeFire;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Flames;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Smoke;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Pink;
	UPROPERTY(Transient) TObjectPtr<AActor> Holder;
	TArray<FTransform> FlameXf, SmokeXf, PinkXf;
	FVector VanSpot = FVector::ZeroVector;
	float VanYaw = 0.f, Clock = 0.f, SaidT = 0.f;
	bool bBuilt = false, bVan = false, bSaidFire = false, bSaidBlanket = false, bSaidCordon = false, bSecondScene = false;

	ADvorCharacter* Hero() const;
	AStaticMeshActor* Prop(const TCHAR* Mesh, const FTransform& Xf, bool bCollide, UMaterialInterface* Mat = nullptr, const FLinearColor* Tint = nullptr, float Glow = 0.f);
	AStaticMeshActor* FindCar(const TCHAR* MeshName, const FVector* Near = nullptr) const;
	bool FloorAt(FVector& InOut) const;
	void BlockNav(AActor* A, const FVector& Extent);
	void AddFire(const FVector& At, float Size, bool bShadow);
	void AddBlink(const FVector& At, float Phase, float Peak, const FLinearColor& Colour, float Rate = .9f, float LampSize = .07f);
	void AddBlanket(const FVector& At, float Yaw, bool bBalloon);
	void AddLitter(const FVector& Around, int32 Count, float Radius);
	void BuildBurningCar();
	void BuildAlarmCar();
	void BuildPileUp();
	void BuildCordon();
	void BuildVan();
	void StartChase(const TArray<FVector>& Path, const FString& Species, float HunterLag, float Delay, const FString& Line, const TCHAR* BodyPath, const TCHAR* WalkPath, const TCHAR* RunPath, float RunGround, float RunSpeed, float HuntSpeed);
	void TickFires(float Dt);
	void TickChases(float Dt);
	void PinkBurst(const FVector& At, float Size);
	void Say(const FString& Text);
};
