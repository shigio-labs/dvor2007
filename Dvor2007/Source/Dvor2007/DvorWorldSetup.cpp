#include "DvorWorldSetup.h"
#include "DvorLook.h"
#include "DvorModels.h"
#include "DvorKnockable.h"
#include "DvorMatrixScreen.h"
#include "DvorDrivableCar.h"
#include "DvorTrafficCar.h"
#include "DvorPedestrian.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/RectLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Level.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

ADvorWorldSetup::ADvorWorldSetup()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;
}

ADvorWorldSetup* ADvorWorldSetup::Get(const UObject* Ctx)
{
	UWorld* W = Ctx ? Ctx->GetWorld() : nullptr;
	if (!W) return nullptr;
	for (TActorIterator<ADvorWorldSetup> It(W); It; ++It) return *It;
	return nullptr;
}

ADvorKnockable* ADvorWorldSetup::MobilizeProp(UStaticMeshComponent* Source)
{
 if(!Source||!Source->GetOwner())return nullptr;
 float Mass=0;
 // Use the interior rule: any bounded loose object, except structural/anchored fixtures.
 if(!WantsKnock(Source->GetOwner(),Source,false,Mass))return nullptr;
 const FTransform X=ADvorKnockable::SpawnXf(Source);
 auto* K=GetWorld()->SpawnActorDeferred<ADvorKnockable>(ADvorKnockable::StaticClass(),X,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
 if(!K)return nullptr;
 K->SetupFrom(Source,Mass);K->FinishSpawning(X);
 if(!K->ValidatePlacement()){K->Destroy();return nullptr;}
 K->Activate();Knockables.Add(K);++NumKnockables;return K;
}

void ADvorWorldSetup::BeginPlay()
{
	Super::BeginPlay();
	Tick(0.f);
}

void ADvorWorldSetup::Tick(float Dt)
{
	Super::Tick(Dt);
	UWorld* W = GetWorld();
	if (!W) return;
	FDvorLook::Tick(W);   // realism trial: the switchable light and air of the yard
	FDvorModels::Tick(W);   // stage 43: the trial of the new models (dvor.models), off by default
	for (ULevel* L : W->GetLevels())
	{
		if (!L || !L->bIsVisible || Done.Contains(L)) continue;
		Done.Add(L);
		ProcessLevel(L);
	}
	// safety net for the lazy stand-ins (ADvorKnockable::Reveal): anything moved/awake without a wake event gets its movable mesh shown
	for (TActorIterator<ADvorKnockable> It(W); It; ++It)
		if (!It->IsRevealed() && It->Body && (It->Body->IsAnyRigidBodyAwake() || It->GetDisplacement() > 1.f)) It->Reveal();
}

static bool HasTagCI(const AActor* A, const TCHAR* T)
{
	for (const FName& N : A->Tags) if (N.ToString().Equals(T, ESearchCase::IgnoreCase)) return true;
	return false;
}

bool ADvorWorldSetup::IsLeafLike(const AActor* A, const UPrimitiveComponent* C)
{
	if (HasTagCI(A, TEXT("DvorNoCollide")) || C->ComponentHasTag(TEXT("DvorNoCollide"))) return true;
	const FString L = A->GetActorNameOrLabel();
	if (L.StartsWith(TEXT("Leaves_")) || L.StartsWith(TEXT("S15_Leaf")) || L.StartsWith(TEXT("LeafDecal")) || L.Contains(TEXT("LeafCard")) || L.Contains(TEXT("LeafPile")) || L.Contains(TEXT("FallenLeaves"))) return true;
	if (const UStaticMeshComponent* S = Cast<UStaticMeshComponent>(C))
	{
		const FString MeshN = S->GetStaticMesh() ? S->GetStaticMesh()->GetName() : FString();
		if (MeshN.Contains(TEXT("LeafCard")) || MeshN.Contains(TEXT("LeafPile")) || MeshN.StartsWith(TEXT("SM_Leaf"))) return true;
		if (S->GetNumMaterials() > 0)
			if (UMaterialInterface* M = S->GetMaterial(0))
			{
				const FString P = M->GetPathName();
				if (P.Contains(TEXT("M_DvorLeaf")) || P.Contains(TEXT("MI_LeafCard")) || P.Contains(TEXT("MI_Leaf_")) || (P.Contains(TEXT("Autumn")) && P.Contains(TEXT("Leaf")))) return true;
			}
	}
	return false;
}

bool ADvorWorldSetup::WantsKnock(const AActor* A, const UStaticMeshComponent* C, bool bOutdoor, float& OutMass)
{
	UStaticMesh* SM = C->GetStaticMesh();
	if (!SM || C->IsA<UInstancedStaticMeshComponent>() || HasTagCI(A, TEXT("NoKnock"))) return false;
	if (A->IsHidden() || C->bHiddenInGame || !C->IsVisible()) return false; // placeholders / helpers stay as they are
	const bool bTagged = HasTagCI(A, TEXT("Knockable")) || C->ComponentHasTag(TEXT("Knockable"));
	if (!bTagged)
	{
		if (!A->IsA<AStaticMeshActor>()) return false;
		if (SM->GetPathName().StartsWith(TEXT("/Engine/"))) return false;
		const FString Lb = A->GetActorNameOrLabel().ToLower() + TEXT("|") + SM->GetName().ToLower();
		static const TCHAR* Ex[] = { TEXT("ceiling"), TEXT("floor"), TEXT("window"), TEXT("curtain"), TEXT("radiator"), TEXT("cable"), TEXT("pipe"), TEXT("facade"), TEXT("frame"), TEXT("cabinet"), TEXT("shelf"), TEXT("sink"), TEXT("toilet"), TEXT("bathtub"), TEXT("bath_"), TEXT("poster"), TEXT("decal"), TEXT("screen"), TEXT("switch"), TEXT("socket"), TEXT("sandbox"), TEXT("mailbox"), TEXT("signbox"), TEXT("car_"), TEXT("paz"), TEXT("s15_car"), TEXT("busstop"), TEXT("bus_"), TEXT("kiosk"),
			TEXT("flowerbed"), TEXT("col_"), TEXT("drivable"), TEXT("matiz"), TEXT("graffiti"), TEXT("stair"), TEXT("door"), TEXT("garage"), TEXT("swing"), TEXT("slide"), TEXT("carousel"),
			TEXT("fence"), TEXT("railing"), TEXT("rail_"), TEXT("barrier"), TEXT("gate"), TEXT("post"), TEXT("bollard"), TEXT("anchored"), TEXT("lamp"), TEXT("pole"), TEXT("tree"), TEXT("building"), TEXT("wall"), TEXT("road"), TEXT("curb"), TEXT("kerb"), TEXT("hydrant"), TEXT("leaf"), TEXT("leaves") };
		for (const TCHAR* E : Ex) if (Lb.Contains(E)) return false;
		static const TCHAR* In[] = { TEXT("trash"), TEXT("bin"), TEXT("dumpster"), TEXT("canistre"), TEXT("canister"), TEXT("crate"), TEXT("carton"), TEXT("box"),
			TEXT("bottle"), TEXT("tyre"), TEXT("tire"), TEXT("bucket"), TEXT("chair"), TEXT("stool"), TEXT("sign"), TEXT("cone"), TEXT("barrel"), TEXT("pallet"),
			TEXT("ballone"), TEXT("bag"), TEXT("can_"), TEXT("jar") };
		bool bHit = false;
		for (const TCHAR* I : In) if (Lb.Contains(I)) { bHit = true; break; }
		if (!bHit && bOutdoor) return false;
	}
	const FVector E = C->Bounds.BoxExtent;
	if (!bTagged && (FMath::Max(E.X, E.Y) * 2.f > 260.f || E.Z * 2.f > 210.f)) return false;
	const float M3 = (E.X * 2.f / 100.f) * (E.Y * 2.f / 100.f) * (E.Z * 2.f / 100.f);
	OutMass = FMath::Clamp(M3 * 60.f, 3.f, 220.f);
	// Small glassware is not a three-kilogram weight. Keep large furniture estimates unchanged.
	const FString Kind = A->GetActorNameOrLabel().ToLower() + SM->GetName().ToLower();
	if (E.GetMax() < 30.f)
	{
		if (Kind.Contains(TEXT("bottle"))) OutMass = Kind.Contains(TEXT("empty")) ? .35f : .8f;
		else if (Kind.Contains(TEXT("cup"))) OutMass = .3f;
		else if (Kind.Contains(TEXT("jar"))) OutMass = .6f;
	}
	return true;
}

void ADvorWorldSetup::ProcessLevel(ULevel* L)
{
	const FString LName = L->GetOuter() ? L->GetOuter()->GetName() : FString();
	const bool bOutdoor = !LName.Contains(TEXT("Flat")) && !LName.Contains(TEXT("Shop"));
	const bool bNoAuto = FParse::Param(FCommandLine::Get(), TEXT("DvorNoKnock"));
	TArray<TPair<UStaticMeshComponent*, float>> ToKnock;
	UStaticMeshComponent* Monitor = nullptr;
	int32 Leaf = 0;
	for (AActor* A : L->Actors)
	{
		if (!A || A->IsA<ADvorDrivableCar>() || A->IsA<ADvorTrafficCar>() || A->IsA<ADvorPedestrian>() || A->IsA<ADvorKnockable>()) continue;
		TInlineComponentArray<UPrimitiveComponent*> Prims(A);
		for (UPrimitiveComponent* C : Prims)
		{
			if (!C || C->GetCollisionEnabled() == ECollisionEnabled::NoCollision) continue;
			if (IsLeafLike(A, C)) { C->SetCollisionEnabled(ECollisionEnabled::NoCollision); ++Leaf; continue; }
		}
		if (UStaticMeshComponent* S = Cast<UStaticMeshComponent>(A->GetRootComponent()))
		{
			const FString Lb = A->GetActorNameOrLabel();
			const FString MeshN = S->GetStaticMesh() ? S->GetStaticMesh()->GetName() : FString();
			if (!Monitor && !Screen.IsValid() && (Lb.Equals(TEXT("CRT_Monitor")) || MeshN.StartsWith(TEXT("Monitor_002")) || HasTagCI(A, TEXT("DvorMatrixScreen")))) Monitor = S;
			float Mass = 0.f;
			if (!bNoAuto && S->IsVisible() && WantsKnock(A, S, bOutdoor, Mass)) ToKnock.Add({ S, Mass });
		}
	}
	FActorSpawnParameters SP; SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	int32 K = 0;
	for (const TPair<UStaticMeshComponent*, float>& P : ToKnock)
	{
		const FTransform X = ADvorKnockable::SpawnXf(P.Key);
		ADvorKnockable* Kn = GetWorld()->SpawnActorDeferred<ADvorKnockable>(ADvorKnockable::StaticClass(), X, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (!Kn) continue;
		Kn->SetupFrom(P.Key, P.Value);
		Kn->FinishSpawning(X);
		FString Why;
		if (!Kn->ValidatePlacement(&Why))
		{
			UE_LOG(LogTemp, Display, TEXT("DVOR_KNOCK skip %s: %s (stays static)"), *Kn->GetOrigLabel(), *Why);
			Kn->Destroy();
			continue;
		}
		Kn->Activate();
		Knockables.Add(Kn);
		++K;
	}
	if (Monitor)
	{
		URectLightComponent* Glow = nullptr; float Best = 200.f;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (!It->GetActorNameOrLabel().Contains(TEXT("CRT"))) continue;
			if (URectLightComponent* R = It->FindComponentByClass<URectLightComponent>())
			{
				const float D = FVector::Dist(R->GetComponentLocation(), Monitor->Bounds.Origin);
				if (D < Best) { Best = D; Glow = R; }
			}
		}
		// viewer side: towards the chair/keyboard if any, else the glow light, else -Y (the desk faces the room)
		FVector Toward = Monitor->Bounds.Origin - FVector(0.f, 300.f, 0.f);
		for (AActor* A : L->Actors)
		{
			// bounds centre, not the pivot: the PC set parts share one pivot behind the desk
			UStaticMeshComponent* S = A ? Cast<UStaticMeshComponent>(A->GetRootComponent()) : nullptr;
			if (!S || FVector::Dist(S->Bounds.Origin, Monitor->Bounds.Origin) > 250.f) continue;
			const FString MN = S->GetStaticMesh() ? S->GetStaticMesh()->GetName() : FString();
			if (MN.StartsWith(TEXT("KeyBoard")) || MN.StartsWith(TEXT("Keyboard")) || A->GetActorNameOrLabel().Contains(TEXT("Keyboard"))) { Toward = S->Bounds.Origin; break; }
		}
		// the CRT glow light is placed in front of the glass: best hint for the viewer side
		if (Glow) Toward = Glow->GetComponentLocation();
		if (ADvorMatrixScreen* Sc = GetWorld()->SpawnActor<ADvorMatrixScreen>(ADvorMatrixScreen::StaticClass(), FTransform::Identity, SP))
		{
			Sc->PlaceOn(Monitor, Toward, Glow);
			Screen = Sc;
		}
	}
	NumKnockables += K; NumLeafNoCol += Leaf;
	UE_LOG(LogTemp, Display, TEXT("DVOR_WORLD level=%s outdoor=%d knockables=%d leafNoCol=%d screen=%d"), *LName, bOutdoor ? 1 : 0, K, Leaf, Monitor ? 1 : 0);
}

int32 ADvorWorldSetup::CountKnocked(float MinMove) const
{
	int32 N = 0;
	for (const TWeakObjectPtr<ADvorKnockable>& K : Knockables) if (K.IsValid() && (K->GetDisplacement() > MinMove || K->GetHits() > 0)) ++N;
	return N;
}

ADvorKnockable* ADvorWorldSetup::FindKnockable(const FString& Part) const
{
	for (const TWeakObjectPtr<ADvorKnockable>& K : Knockables) if (K.IsValid() && K->GetOrigLabel().Contains(Part)) return K.Get();
	return nullptr;
}
