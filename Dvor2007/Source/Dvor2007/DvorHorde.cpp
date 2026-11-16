#include "DvorHorde.h"
#include "DvorEnemy.h"
#include "DvorCharacter.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "NavigationData.h"
#include "UObject/UObjectIterator.h"
#include "Sound/SoundBase.h"

static TAutoConsoleVariable<int32> CVarHordeMax(TEXT("dvor.horde.max"), 14, TEXT("Living horde fighters at once."));
// Realism trial follow-up (2026-11-16): the navigation mesh has islands on car roofs, kiosks and sheds, and a spot taken
// from one of them put the fighter on top of the thing (the author saw the hares up there; his play log had 4 such
// spawns of 24). A spot now has to have a whole path on foot to the hero.
static TAutoConsoleVariable<int32> CVarHordeReach(TEXT("dvor.horde.reach"), 1, TEXT("1 = a horde fighter appears only where a path on foot leads to the hero (not on car roofs); 0 = the old rule."));

// automation: "dvor.horde.probe 300" picks that many spots the way a wave does (nobody is spawned) and logs how many
// were off the hero's ground; read back by the expects horde_probe_*
static FAutoConsoleCommandWithWorldAndArgs CmdHordeProbe(TEXT("dvor.horde.probe"), TEXT("Pick N horde spawn spots without spawning; logs how many are above or below the hero's ground."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		const int32 N = Args.Num() > 0 ? FMath::Clamp(FCString::Atoi(*Args[0]), 1, 2000) : 200;
		for (TObjectIterator<UDvorHordeDirector> It; It; ++It)
			if (It->GetWorld() == W && It->IsActive()) It->ProbeSpots(N);
	}));

UDvorHordeDirector::UDvorHordeDirector()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

ADvorCharacter* UDvorHordeDirector::Hero() const { return Cast<ADvorCharacter>(GetOwner()); }

void UDvorHordeDirector::FindTemplates()
{
	Templates.Reset();
	static const TCHAR* Keys[] = { TEXT("fox"), TEXT("hare"), TEXT("hyena"), TEXT("raccoon"), TEXT("cat"), TEXT("skunk"), TEXT("bear") };
	for (TActorIterator<ADvorEnemy> It(GetWorld()); It; ++It)
	{
		// the placed species templates only: no story fighters, no earlier clones
		if (!It->BodyMesh || It->ActorHasTag(TEXT("DvorCaptivityEnemy")) || It->ActorHasTag(TEXT("DvorHorde")) || It->IsDown()) continue;
		const FString N = It->BodyMesh->GetName();
		for (const TCHAR* K : Keys) if (N.Contains(K) && !Templates.Contains(K)) Templates.Add(K, *It);
	}
}

void UDvorHordeDirector::Begin(const TArray<FVector>& Entrances, const FVector& Goal)
{
	Doors = Entrances; GoalPoint = Goal;
	FindTemplates();
	bActive = true; Phase = EPhase::Relax; PhaseT = 0.f; RelaxLen = 2.5f; WaveLeft = 0; PanicLeft = 0; LastCalls = 0;
	SetComponentTickEnabled(true);
	UE_LOG(LogTemp, Display, TEXT("DVOR_HORDE begin doors=%d templates=%d"), Doors.Num(), Templates.Num());
}

void UDvorHordeDirector::End(bool bKillRest)
{
	bActive = false;
	SetComponentTickEnabled(false);
	if (bKillRest) for (auto& E : Live) if (E.IsValid() && !E->IsDown()) E->Destroy();
	UE_LOG(LogTemp, Display, TEXT("DVOR_HORDE end spawned=%d killed=%d waves=%d max_alive=%d panics=%d"), Spawned, Killed, Waves, MaxAlive, Panics);
}

void UDvorHordeDirector::Restart()
{
	if (!bActive) return;
	for (auto& E : Live) if (E.IsValid() && !E->IsDown()) E->Destroy();
	Live.Reset();
	Phase = EPhase::Relax; PhaseT = 0.f; RelaxLen = 4.f; WaveLeft = 0; PanicLeft = 0; LastCalls = 0;
	Waves = FMath::Max(0, Waves - 1);   // the same wave again, not a harder one
	UE_LOG(LogTemp, Display, TEXT("DVOR_HORDE restart wave=%d"), Waves);
}

int32 UDvorHordeDirector::Alive() const
{
	int32 N = 0;
	for (const auto& E : Live) if (E.IsValid() && !E->IsDown()) ++N;
	return N;
}

FString UDvorHordeDirector::PhaseName() const
{
	return !bActive ? TEXT("off") : (Phase == EPhase::Relax ? TEXT("relax") : (Phase == EPhase::Build ? TEXT("build") : TEXT("peak")));
}

void UDvorHordeDirector::Panic(int32 Extra)
{
	if (!bActive || Extra <= 0) return;
	PanicLeft += Extra; ++Panics;
	UE_LOG(LogTemp, Display, TEXT("DVOR_HORDE panic +%d"), Extra);
}

bool UDvorHordeDirector::PickSpot(FVector& Out) const
{
	ADvorCharacter* P = Hero();
	UWorld* W = GetWorld();
	if (!P || !W) return false;
	const FVector Me = P->GetActorLocation();
	const FVector Cam = P->Camera ? P->Camera->GetComponentLocation() : Me;
	const FVector Fwd = P->Camera ? P->Camera->GetForwardVector() : P->GetActorForwardVector();
	UNavigationSystemV1* Nav = UNavigationSystemV1::GetCurrent(W);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorHordeSpot), false, P);
	TArray<FVector, TInlineAllocator<24>> Cand;
	for (const FVector& D : Doors) Cand.Add(D);
	for (int32 i = 0; i < 14; ++i)
	{
		const float A = FMath::FRandRange(0.f, 2.f * PI), R = FMath::FRandRange(1500.f, 2700.f);
		Cand.Add(Me + FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, 0.f));
	}
	// where the hero stands on the navigation mesh, for the "can walk to him" test
	FNavLocation HeroNav;
	const ANavigationData* NavData = Nav ? Nav->GetDefaultNavDataInstance(FNavigationSystem::DontCreate) : nullptr;
	const bool bReach = CVarHordeReach.GetValueOnGameThread() != 0 && Nav && NavData
		&& Nav->ProjectPointToNavigation(Me - FVector(0, 0, 60), HeroNav, FVector(160.f, 160.f, 260.f));
	FVector Best = FVector::ZeroVector; float BestScore = -1e9f;
	for (FVector C : Cand)
	{
		const float D2 = FVector::Dist2D(C, Me);
		if (D2 < 1150.f || D2 > 4200.f) continue;
		if (Nav)
		{
			FNavLocation L;
			if (!Nav->ProjectPointToNavigation(FVector(C.X, C.Y, Me.Z), L, FVector(260.f, 260.f, 500.f))) continue;
			C = L.Location;
			// a roof of a car or of a shed is a piece of the mesh nothing leads to: no whole path, no spot
			if (bReach && !Nav->TestPathSync(FPathFindingQuery(P, *NavData, C, HeroNav.Location))) { ++Unreachable; continue; }
		}
		FHitResult H;
		// The floor is looked for from knee height above the point of the navigation mesh, not from above head height: a ray
		// from 2.2 m found the head of a fighter who stood there, or the roof of the car the hero can drive (it is not cut
		// out of the mesh), and the newcomer was put on top of them.
		if (!W->LineTraceSingleByChannel(H, C + FVector(0, 0, Nav ? 45.f : 220.f), C - FVector(0, 0, 500), ECC_Visibility, Q)) continue;
		C = H.ImpactPoint + FVector(0, 0, 92.f);
		if (FMath::Abs(C.Z - Me.Z) > 320.f) continue;   // same ground as the hero, not a roof or a cellar
		// room to stand
		if (W->OverlapAnyTestByChannel(C, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(34.f, 80.f), Q)) continue;
		const FVector To = C + FVector(0, 0, 40) - Cam;
		const bool bInCone = FVector::DotProduct(Fwd, To.GetSafeNormal()) > .45f;
		const bool bSeen = bInCone && !W->LineTraceSingleByChannel(H, Cam, C + FVector(0, 0, 40), ECC_Visibility, Q);
		// never pop in before his eyes; nearer hidden spots first, a little jitter
		float Score = (bSeen ? -3000.f : 0.f) - D2 * .35f + FMath::FRandRange(0.f, 700.f);
		if (FVector::Dist2D(C, GoalPoint) < 900.f) Score -= 1500.f;
		if (bSeen && D2 < 3000.f) continue;
		if (Score > BestScore) { BestScore = Score; Best = C; }
	}
	if (BestScore < -1e8f) return false;
	Out = Best;
	return true;
}

FString UDvorHordeDirector::PickSpecies() const
{
	int32 Skunks = 0, Bears = 0;
	for (const auto& E : Live) if (E.IsValid() && !E->IsDown() && E->BodyMesh)
	{
		const FString N = E->BodyMesh->GetName();
		if (N.Contains(TEXT("skunk"))) ++Skunks;
		if (N.Contains(TEXT("bear"))) ++Bears;
	}
	struct FW { const TCHAR* K; float W; };
	TArray<FW, TInlineAllocator<8>> Mix;
	Mix.Add({ TEXT("fox"), 5.f });
	Mix.Add({ TEXT("hare"), Waves >= 2 ? 3.f : 2.f });
	if (Waves >= 2) { Mix.Add({ TEXT("hyena"), 2.5f }); Mix.Add({ TEXT("cat"), 2.f }); Mix.Add({ TEXT("raccoon"), 2.f }); }
	else Mix.Add({ TEXT("cat"), 1.f });
	if (Waves >= 2 && Skunks == 0) Mix.Add({ TEXT("skunk"), 1.2f });
	if (Waves >= 3 && Bears == 0) Mix.Add({ TEXT("bear"), 1.f });
	float Sum = 0.f;
	for (const FW& M : Mix) if (Templates.Contains(M.K)) Sum += M.W;
	float R = FMath::FRandRange(0.f, Sum);
	for (const FW& M : Mix)
	{
		if (!Templates.Contains(M.K)) continue;
		R -= M.W;
		if (R <= 0.f) return M.K;
	}
	return TEXT("fox");
}

ADvorEnemy* UDvorHordeDirector::SpawnNow(const FString& Species, const FVector* At)
{
	ADvorCharacter* P = Hero();
	UWorld* W = GetWorld();
	if (!P || !W) return nullptr;
	if (Templates.Num() == 0) FindTemplates();
	TWeakObjectPtr<ADvorEnemy>* T = Templates.Find(Species);
	ADvorEnemy* Tpl = T ? T->Get() : nullptr;
	if (!Tpl) return nullptr;
	FVector Spot;
	if (At) Spot = *At;
	else if (!PickSpot(Spot)) { ++SpawnFails; return nullptr; }
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	SpawnParams.Template = Tpl;
	const FRotator Face(0.f, (P->GetActorLocation() - Spot).Rotation().Yaw, 0.f);
	ADvorEnemy* E = W->SpawnActor<ADvorEnemy>(Tpl->GetClass(), FTransform(Face, Spot), SpawnParams);
	if (!E) { ++SpawnFails; return nullptr; }
	E->Tags.AddUnique(TEXT("DvorHorde"));
	E->SetActorHiddenInGame(false); E->SetActorEnableCollision(true); E->SetActorTickEnabled(true);
	E->AggroRange = 9000.f;
	E->RelocateForTest(Spot);
	E->SetActorRotation(Face);
	E->AlertAt(P->GetActorLocation(), true);
	Live.Add(E);
	++Spawned;
	// a fighter put at a given place is staged (a test, a scene of the outbreak): it says nothing about how waves pick spots
	if (!At)
	{
		LastSpawnDist = FVector::Dist2D(Spot, P->GetActorLocation());
		if (OnTopOfThing(Spot)) ++HighSpawns;
	}
	UE_LOG(LogTemp, Display, TEXT("DVOR_HORDE spawn %s %s at %s dist=%.0f alive=%d wave=%d"), *E->GetName(), *Species, *Spot.ToCompactString(), float(FVector::Dist2D(Spot, P->GetActorLocation())), Alive(), Waves);
	return E;
}

bool UDvorHordeDirector::SpawnOne() { return SpawnNow(PickSpecies()) != nullptr; }

bool UDvorHordeDirector::OnTopOfThing(const FVector& Spot) const
{
	// "up on a thing" = well above the hero's own ground AND under the open sky: a car roof, a shed, a kiosk. A landing of a
	// staircase inside an entrance is also higher than the yard, but it has a ceiling and the fighters walk out of it.
	const ADvorCharacter* P = Hero();
	UWorld* W = GetWorld();
	if (!P || !W || Spot.Z - P->GetActorLocation().Z < 60.f) return false;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorHordeSky), false, P);
	return !W->LineTraceTestByChannel(Spot + FVector(0, 0, 60), Spot + FVector(0, 0, 3000), ECC_Visibility, Q);
}

int32 UDvorHordeDirector::ProbeSpots(int32 Count)
{
	// automation: pick spots as a wave would, spawn nobody; count the ones up on a thing under the open sky
	ProbeOk = 0; ProbeHigh = 0; ProbeMaxDz = 0.f;
	const ADvorCharacter* P = Hero();
	UWorld* W = GetWorld();
	if (!P || !W) return 0;
	int32 Shown = 0, Raised = 0;
	for (int32 i = 0; i < Count; ++i)
	{
		FVector S;
		if (!PickSpot(S)) continue;
		const float Dz = S.Z - P->GetActorLocation().Z;
		if (Dz > 60.f) ++Raised;
		if (OnTopOfThing(S))
		{
			++ProbeHigh; ProbeMaxDz = FMath::Max(ProbeMaxDz, Dz);
			if (Shown++ < 5)
			{
				FHitResult H; FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorHordeProbe), false, P);
				W->LineTraceSingleByChannel(H, S, S - FVector(0, 0, 200), ECC_Visibility, Q);
				UE_LOG(LogTemp, Display, TEXT("DVOR_HORDE probe on_top at %s dz=%.0f stands_on=%s"), *S.ToCompactString(), Dz, *GetNameSafe(H.GetActor()));
			}
		}
		else ++ProbeOk;
	}
	UE_LOG(LogTemp, Display, TEXT("DVOR_HORDE probe count=%d ok=%d on_top=%d max_dz=%.0f raised_under_roof=%d reach=%d unreachable_skipped=%d"), Count, ProbeOk, ProbeHigh,
		ProbeMaxDz, Raised - ProbeHigh, CVarHordeReach.GetValueOnGameThread(), Unreachable);
	return ProbeHigh;
}

void UDvorHordeDirector::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn)
{
	Super::TickComponent(Dt, Type, Fn);
	ADvorCharacter* P = Hero();
	if (!bActive || !P) return;
	// the dead leave the list (their bodies stay in the world)
	int32 Calls = 0;
	for (int32 i = Live.Num() - 1; i >= 0; --i)
	{
		ADvorEnemy* E = Live[i].Get();
		if (!E || E->IsDown()) { Live.RemoveAt(i); ++Killed; continue; }
		Calls += E->Calls;
	}
	const int32 N = Live.Num();
	MaxAlive = FMath::Max(MaxAlive, N);
	if (Calls > LastCalls) Panic(4);   // a skunk screamed
	LastCalls = Calls;
	// nobody forgets where he is
	AlertT -= Dt;
	if (AlertT <= 0.f) { AlertT = 1.5f; for (auto& E : Live) if (E.IsValid()) E->AlertAt(P->GetActorLocation()); }
	const int32 Cap = FMath::Max(1, CVarHordeMax.GetValueOnGameThread());
	const bool bNearGoal = FVector::Dist2D(P->GetActorLocation(), GoalPoint) < 700.f;
	PhaseT += Dt; SpawnT -= Dt;
	if (PanicLeft > 0 && SpawnT <= 0.f && N < Cap + 4) { if (SpawnOne()) --PanicLeft; SpawnT = .3f; }
	switch (Phase)
	{
	case EPhase::Relax:
		if (PhaseT >= RelaxLen && !bNearGoal)
		{
			Phase = EPhase::Build; PhaseT = 0.f; ++Waves;
			WaveLeft = FMath::Min(6 + Waves * 3, 18);
			if (USoundBase* S = LoadObject<USoundBase>(nullptr, TEXT("/Game/Dvor2007/Audio/S24/S_HordeCall.S_HordeCall")))
				UGameplayStatics::PlaySound2D(this, S, .55f, FMath::FRandRange(.9f, 1.05f));
			UE_LOG(LogTemp, Display, TEXT("DVOR_HORDE wave %d size=%d"), Waves, WaveLeft);
		}
		break;
	case EPhase::Build:
		if (SpawnT <= 0.f && WaveLeft > 0 && N < Cap)
		{
			if (SpawnOne()) --WaveLeft;
			SpawnT = FMath::FRandRange(.3f, .8f);
		}
		if (WaveLeft <= 0 || PhaseT > 25.f) { Phase = EPhase::Peak; PhaseT = 0.f; }
		break;
	case EPhase::Peak:
		if (N <= 2 || PhaseT > 20.f) { Phase = EPhase::Relax; PhaseT = 0.f; RelaxLen = FMath::FRandRange(5.f, 8.f); }
		break;
	}
}
