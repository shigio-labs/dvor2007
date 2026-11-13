#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DvorHorde.generated.h"

class ADvorEnemy;
class ADvorCharacter;

/**
 * Stage 36: the horde director (Left 4 Dead rhythm). Lives on the hero while a chapter runs.
 *   relax -> build-up (a wave pours in from the entrances and from points the hero does not see) -> peak (the wave is on
 *   him, nothing new spawns) -> relax ...
 * Fighters are clones of the species templates placed in the world (same meshes, clips and roles as everywhere else), the
 * mix gets nastier with every wave (fox / hare -> hyena, cats, raccoon -> a skunk that calls for more -> a bear).
 * A skunk's scream adds a panic burst. Dead bodies stay (FDvorGore), so the director only counts the living.
 */
UCLASS()
class DVOR2007_API UDvorHordeDirector : public UActorComponent
{
	GENERATED_BODY()
public:
	UDvorHordeDirector();
	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn) override;
	/** Entrances: fixed spawn points (podyezd doors). Goal: where the hero is heading (spawns thin out near it). */
	void Begin(const TArray<FVector>& Entrances, const FVector& Goal);
	void End(bool bKillRest = false);
	/** The hero fell: the living leave, the rhythm starts from a short relax again (bodies and blood stay). */
	void Restart();
	bool IsActive() const { return bActive; }
	/** Alarm / scream: Extra fighters at once, regardless of the phase. */
	void Panic(int32 Extra);
	int32 Alive() const;
	FString PhaseName() const;
	int32 Spawned = 0, Waves = 0, MaxAlive = 0, Panics = 0, Killed = 0, SpawnFails = 0;
	float LastSpawnDist = 0.f;
	/** Test hook: one fighter of a species right now ("fox", "hare", "hyena", "raccoon", "cat", "skunk", "bear"). */
	ADvorEnemy* SpawnNow(const FString& Species, const FVector* At = nullptr);

private:
	enum class EPhase : uint8 { Relax, Build, Peak };
	bool bActive = false;
	EPhase Phase = EPhase::Relax;
	float PhaseT = 0.f, RelaxLen = 2.5f, SpawnT = 0.f, AlertT = 0.f;
	int32 WaveLeft = 0, PanicLeft = 0, LastCalls = 0;
	FVector GoalPoint = FVector::ZeroVector;
	TArray<FVector> Doors;
	TArray<TWeakObjectPtr<ADvorEnemy>> Live;
	TMap<FString, TWeakObjectPtr<ADvorEnemy>> Templates;
	ADvorCharacter* Hero() const;
	void FindTemplates();
	bool PickSpot(FVector& Out) const;
	FString PickSpecies() const;
	bool SpawnOne();
};
