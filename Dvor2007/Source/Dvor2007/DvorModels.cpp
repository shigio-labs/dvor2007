#include "DvorModels.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "Internationalization/Regex.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

static TAutoConsoleVariable<int32> CVarModels(TEXT("dvor.models"), 1, TEXT("The downloaded models of stage 43: 1 = in the game (cars, benches, furniture swapped where they stand, new props placed, the outbreak's props taken from the table Config/DvorModels.json), 0 = the game as it was. No level asset is changed."));
static TAutoConsoleVariable<FString> CVarModelsOnly(TEXT("dvor.models.only"), TEXT(""), TEXT("The downloaded models: apply only the table entries of this group (empty = all). Read when dvor.models is switched on."));

int32 FDvorModels::Applied = -1;
int32 FDvorModels::Placed = 0;
int32 FDvorModels::Hidden = 0;
int32 FDvorModels::Remeshed = 0;
int32 FDvorModels::Missing = 0;

namespace
{
	struct FPlace { FString Id, Mesh, Group; FName When; FVector Pos = FVector::ZeroVector; FRotator Rot = FRotator::ZeroRotator; FVector Scale = FVector::OneVector; bool bGround = false; bool bCollide = true; };
	struct FHideBox { FBox Box; FString Group, Label; bool bBox = false; };
	struct FRemesh { FString Label, MeshRx, Skip, Group, Fit; TArray<FString> Meshes; float KMin = 0.5f, KMax = 2.f, Yaw = 0.f, Lift = 0.f; bool bKeepMaterials = false; };
	struct FSpawned { TWeakObjectPtr<AActor> Actor; FName When; };
	struct FSwapped
	{
		TWeakObjectPtr<UStaticMeshComponent> Comp;
		TWeakObjectPtr<UStaticMesh> OldMesh;
		TArray<TWeakObjectPtr<UMaterialInterface>> OldMaterials;
		FTransform OldWorld;
		TEnumAsByte<EComponentMobility::Type> OldMobility = EComponentMobility::Static;
	};

	TArray<FPlace> GPlace;
	TArray<FHideBox> GHide;
	TArray<FRemesh> GRemesh;
	TMap<FString, FString> GAlias;
	TMap<FString, float> GAliasYaw, GAliasScale;
	TArray<FSpawned> GSpawned;
	TArray<TWeakObjectPtr<AActor>> GHidden;
	TArray<FSwapped> GSwapped;
	TSet<TWeakObjectPtr<AActor>> GSeen;
	TSet<FName> GFlags;
	TWeakObjectPtr<UWorld> GMdlWorld;
	int32 GTicks = 0;

	FVector Vec3(const TArray<TSharedPtr<FJsonValue>>* A, const FVector& Def, int32 Start = 0)
	{
		if (!A || A->Num() < Start + 3) return Def;
		return FVector((*A)[Start]->AsNumber(), (*A)[Start + 1]->AsNumber(), (*A)[Start + 2]->AsNumber());
	}

	bool LoadTable(const FString& Only)
	{
		GPlace.Reset(); GHide.Reset(); GRemesh.Reset(); GAlias.Reset(); GAliasYaw.Reset(); GAliasScale.Reset();
		FString Text;
		const FString Path = FPaths::ProjectConfigDir() / TEXT("DvorModels.json");
		if (!FFileHelper::LoadFileToString(Text, *Path)) { UE_LOG(LogTemp, Warning, TEXT("DVOR_MODELS no table %s"), *Path); return false; }
		TSharedPtr<FJsonObject> Root;
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid()) { UE_LOG(LogTemp, Warning, TEXT("DVOR_MODELS the table does not parse")); return false; }
		auto Wanted = [&Only](const FString& G) { return Only.IsEmpty() || G == Only; };
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (Root->TryGetArrayField(TEXT("place"), Arr))
			for (const TSharedPtr<FJsonValue>& V : *Arr)
			{
				const TSharedPtr<FJsonObject> O = V->AsObject();
				if (!O.IsValid()) continue;
				FPlace P;
				FString When;
				O->TryGetStringField(TEXT("id"), P.Id); O->TryGetStringField(TEXT("mesh"), P.Mesh); O->TryGetStringField(TEXT("group"), P.Group);
				if (O->TryGetStringField(TEXT("when"), When) && !When.IsEmpty()) P.When = FName(*When);
				const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
				if (O->TryGetArrayField(TEXT("pos"), A)) P.Pos = Vec3(A, FVector::ZeroVector);
				double D = 0.0;
				if (O->TryGetNumberField(TEXT("yaw"), D)) P.Rot.Yaw = float(D);
				if (O->TryGetNumberField(TEXT("pitch"), D)) P.Rot.Pitch = float(D);
				if (O->TryGetNumberField(TEXT("roll"), D)) P.Rot.Roll = float(D);
				if (O->TryGetNumberField(TEXT("scale"), D)) P.Scale = FVector(float(D));
				if (O->TryGetArrayField(TEXT("scale3"), A)) P.Scale = Vec3(A, FVector::OneVector);
				O->TryGetBoolField(TEXT("ground"), P.bGround); O->TryGetBoolField(TEXT("collide"), P.bCollide);
				if (Wanted(P.Group)) GPlace.Add(P);
			}
		if (Root->TryGetArrayField(TEXT("hide"), Arr))
			for (const TSharedPtr<FJsonValue>& V : *Arr)
			{
				const TSharedPtr<FJsonObject> O = V->AsObject();
				if (!O.IsValid()) continue;
				FHideBox H;
				O->TryGetStringField(TEXT("group"), H.Group); O->TryGetStringField(TEXT("label"), H.Label);
				const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
				if (O->TryGetArrayField(TEXT("box"), A) && A->Num() >= 6)
				{
					const FVector C = Vec3(A, FVector::ZeroVector), E = Vec3(A, FVector::ZeroVector, 3);
					H.Box = FBox(C - E, C + E);
					H.bBox = true;
				}
				// a box hides whatever has its middle inside; a label (a pattern) hides exactly the named things; both = named things inside the box
				if ((H.bBox || !H.Label.IsEmpty()) && Wanted(H.Group)) GHide.Add(H);
			}
		if (Root->TryGetArrayField(TEXT("remesh"), Arr))
			for (const TSharedPtr<FJsonValue>& V : *Arr)
			{
				const TSharedPtr<FJsonObject> O = V->AsObject();
				if (!O.IsValid()) continue;
				FRemesh R;
				O->TryGetStringField(TEXT("label"), R.Label); O->TryGetStringField(TEXT("mesh"), R.MeshRx); O->TryGetStringField(TEXT("skip"), R.Skip);
				O->TryGetStringField(TEXT("group"), R.Group); O->TryGetStringField(TEXT("fit"), R.Fit);
				const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
				if (O->TryGetArrayField(TEXT("meshes"), A)) for (const TSharedPtr<FJsonValue>& M : *A) R.Meshes.Add(M->AsString());
				double D = 0.0;
				if (O->TryGetNumberField(TEXT("kmin"), D)) R.KMin = float(D);
				if (O->TryGetNumberField(TEXT("kmax"), D)) R.KMax = float(D);
				if (O->TryGetNumberField(TEXT("yaw"), D)) R.Yaw = float(D);
				if (O->TryGetNumberField(TEXT("lift"), D)) R.Lift = float(D);
				O->TryGetBoolField(TEXT("keep_materials"), R.bKeepMaterials);
				if (Wanted(R.Group) && (!R.Label.IsEmpty() || !R.MeshRx.IsEmpty()) && R.Meshes.Num() > 0) GRemesh.Add(R);
			}
		// props that game code builds itself: [{"key": "flood", "mesh": "/Game/...", "yaw": 0, "scale": 1}]
		if (Root->TryGetArrayField(TEXT("alias"), Arr))
			for (const TSharedPtr<FJsonValue>& V : *Arr)
			{
				const TSharedPtr<FJsonObject> O = V->AsObject();
				if (!O.IsValid()) continue;
				FString Key, Mesh, Group;
				O->TryGetStringField(TEXT("key"), Key); O->TryGetStringField(TEXT("mesh"), Mesh); O->TryGetStringField(TEXT("group"), Group);
				if (Key.IsEmpty() || Mesh.IsEmpty() || !Wanted(Group)) continue;
				GAlias.Add(Key, Mesh);
				double D = 0.0;
				if (O->TryGetNumberField(TEXT("yaw"), D)) GAliasYaw.Add(Key, float(D));
				if (O->TryGetNumberField(TEXT("scale"), D)) GAliasScale.Add(Key, float(D));
			}
		return true;
	}

	bool IsOurs(const AActor* A)
	{
		return A->ActorHasTag(TEXT("DvorModelTrial"));
	}

	/** Places the entries that wait for this state (NAME_None = the ones that always stand). */
	void PlaceGroup(UWorld* W, FName When)
	{
		for (const FPlace& P : GPlace)
		{
			if (P.When != When) continue;
			UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *P.Mesh);
			if (!M) { ++FDvorModels::Missing; UE_LOG(LogTemp, Warning, TEXT("DVOR_MODELS no mesh %s (%s)"), *P.Mesh, *P.Id); continue; }
			FVector At = P.Pos;
			if (P.bGround)
			{
				FHitResult H;
				FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorModelFloor), false);
				for (const FSpawned& S : GSpawned) if (S.Actor.IsValid()) Q.AddIgnoredActor(S.Actor.Get());
				// with "ground" the z of the entry is a lift above the floor found under it
				if (W->LineTraceSingleByChannel(H, FVector(At.X, At.Y, 150.f), FVector(At.X, At.Y, -400.f), ECC_WorldStatic, Q)) At.Z = H.ImpactPoint.Z + P.Pos.Z;
			}
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform(P.Rot, At, P.Scale), SP);
			if (!A) continue;
			UStaticMeshComponent* C = A->GetStaticMeshComponent();
			C->SetMobility(EComponentMobility::Movable);
			C->SetStaticMesh(M);
			A->SetActorScale3D(P.Scale);
			C->SetCollisionProfileName(P.bCollide ? TEXT("BlockAll") : TEXT("NoCollision"));
			C->SetCanEverAffectNavigation(false);
			A->Tags.Add(TEXT("DvorModelTrial"));
			GSpawned.Add({ A, When });
			++FDvorModels::Placed;
		}
	}

	void RemoveGroup(FName When)
	{
		for (int32 i = GSpawned.Num() - 1; i >= 0; --i)
			if (GSpawned[i].When == When)
			{
				if (GSpawned[i].Actor.IsValid()) { GSpawned[i].Actor->Destroy(); --FDvorModels::Placed; }
				GSpawned.RemoveAtSwap(i);
			}
	}

	/** Hides the level's own things inside the boxes and swaps the meshes of the matching ones; safe to call again (levels that stream in later). */
	void SweepLevel(UWorld* W)
	{
		if (GHide.Num() == 0 && GRemesh.Num() == 0) return;
		TArray<TSharedPtr<FRegexPattern>> PatLabel, PatMesh, PatSkip;
		for (const FRemesh& R : GRemesh)
		{
			auto Pat = [](const FString& Rx) { return Rx.IsEmpty() ? TSharedPtr<FRegexPattern>() : TSharedPtr<FRegexPattern>(MakeShared<FRegexPattern>(Rx)); };
			PatLabel.Add(Pat(R.Label));
			PatMesh.Add(Pat(R.MeshRx));
			PatSkip.Add(Pat(R.Skip));
		}
		for (TActorIterator<AActor> It(W); It; ++It)
		{
			AActor* A = *It;
			if (!A || GSeen.Contains(A) || IsOurs(A)) continue;
			GSeen.Add(A);
			if (A->IsA<APawn>()) continue;                                                                    // what walks is not furniture
			if (A->ActorHasTag(TEXT("DvorOutbreak")) || A->ActorHasTag(TEXT("DvorNyaStand"))) continue;       // built by game code: those take their meshes through Alias()
			TInlineComponentArray<UStaticMeshComponent*> Comps(A);
			if (Comps.Num() == 0) continue;
			UStaticMeshComponent* Main = Cast<UStaticMeshComponent>(A->GetRootComponent());
			if (!Main) Main = Comps[0];
#if WITH_EDITOR
			const FString Label = A->GetActorLabel();
#else
			const FString Label = A->GetName();
#endif
			bool bHid = false;
			if (Main->GetStaticMesh())
			{
				const FVector Mid = Main->Bounds.Origin;
				for (const FHideBox& H : GHide)
				{
					if (H.bBox && !H.Box.IsInsideOrOn(Mid)) continue;
					if (!H.Label.IsEmpty()) { const FRegexPattern Pt(H.Label); FRegexMatcher Mt(Pt, Label); if (!Mt.FindNext()) continue; }
					if (!A->IsHidden())
					{
						A->SetActorHiddenInGame(true);
						A->SetActorEnableCollision(false);
						GHidden.Add(A);
						++FDvorModels::Hidden;
					}
					bHid = true;
					break;
				}
			}
			if (bHid || GRemesh.Num() == 0) continue;
			// an actor may carry several meshes (a bench with its bin): a rule by label speaks of the main one, a rule by the
			// name of the old model of any of them
			for (UStaticMeshComponent* C : Comps)
			{
				if (!C || !C->GetStaticMesh()) continue;
				const FString MeshName = C->GetStaticMesh()->GetName();
				for (int32 i = 0; i < GRemesh.Num(); ++i)
				{
					bool bHit = false;
					if (PatLabel[i].IsValid() && C == Main) { FRegexMatcher Mt(*PatLabel[i], Label); bHit = Mt.FindNext(); }
					if (!bHit && PatMesh[i].IsValid()) { FRegexMatcher Mt(*PatMesh[i], MeshName); bHit = Mt.FindNext(); }
					if (!bHit) continue;
					if (PatSkip[i].IsValid()) { FRegexMatcher Mt(*PatSkip[i], Label); if (Mt.FindNext()) continue; }
					const FRemesh& R = GRemesh[i];
					// which of the offered meshes: the same one for the same thing every time
					const uint32 Hsh = GetTypeHash(Label) + GetTypeHash(C->GetName());
					UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *R.Meshes[Hsh % R.Meshes.Num()]);
					if (!M) { ++FDvorModels::Missing; break; }
					FSwapped S;
					S.Comp = C; S.OldMesh = C->GetStaticMesh(); S.OldWorld = C->GetComponentTransform(); S.OldMobility = C->Mobility;
					for (int32 k = 0; k < C->GetNumOverrideMaterials(); ++k) S.OldMaterials.Add(C->OverrideMaterials[k].Get());
					const FBox OldBox = C->Bounds.GetBox();
					const FVector OldSize = OldBox.GetSize();
					const FVector NewSize = M->GetBoundingBox().GetSize().ComponentMax(FVector(0.1f));
					const float OldYaw = S.OldWorld.Rotator().Yaw;
					// the new thing turned as the old one stands; if its footprint fits better turned a quarter, turn it
					float Yaw = OldYaw + R.Yaw;
					const FVector OldLocal = S.OldWorld.GetScale3D().GetAbs() * S.OldMesh->GetBoundingBox().GetSize();
					FVector Fp(NewSize.X, NewSize.Y, NewSize.Z);
					if ((OldLocal.X > OldLocal.Y) != (NewSize.X > NewSize.Y)) { Yaw += 90.f; Fp = FVector(NewSize.Y, NewSize.X, NewSize.Z); }
					float K = 1.f;
					if (R.Fit == TEXT("height")) K = OldSize.Z / NewSize.Z;
					else if (R.Fit == TEXT("real")) K = 1.f;
					else if (R.Fit == TEXT("length")) K = FMath::Max(OldLocal.X, OldLocal.Y) / FMath::Max(NewSize.X, NewSize.Y);
					else K = FMath::Min3(OldLocal.X / Fp.X, OldLocal.Y / Fp.Y, OldLocal.Z / Fp.Z);
					K = FMath::Clamp(K, R.KMin, R.KMax);
					C->SetMobility(EComponentMobility::Movable);
					C->SetStaticMesh(M);
					if (!R.bKeepMaterials) C->EmptyOverrideMaterials();
					// the new meshes stand on their origin; the old ones may have it anywhere
					const FVector NewMid = M->GetBoundingBox().GetCenter() * K;
					const FVector Turned = FRotator(0.f, Yaw, 0.f).RotateVector(FVector(NewMid.X, NewMid.Y, 0.f));
					const FVector At(OldBox.GetCenter().X - Turned.X, OldBox.GetCenter().Y - Turned.Y, OldBox.Min.Z + R.Lift - M->GetBoundingBox().Min.Z * K);
					C->SetWorldTransform(FTransform(FRotator(0.f, Yaw, 0.f), At, FVector(K)));
					GSwapped.Add(S);
					++FDvorModels::Remeshed;
					break;
				}
			}
		}
	}

	void RemoveAll()
	{
		for (const FSpawned& S : GSpawned) if (S.Actor.IsValid()) S.Actor->Destroy();
		for (const TWeakObjectPtr<AActor>& A : GHidden) if (A.IsValid()) { A->SetActorHiddenInGame(false); A->SetActorEnableCollision(true); }
		for (FSwapped& S : GSwapped)
			if (S.Comp.IsValid())
			{
				UStaticMeshComponent* C = S.Comp.Get();
				if (S.OldMesh.IsValid()) C->SetStaticMesh(S.OldMesh.Get());
				for (int32 k = 0; k < S.OldMaterials.Num(); ++k) C->SetMaterial(k, S.OldMaterials[k].Get());
				C->SetWorldTransform(S.OldWorld);
				C->SetMobility(S.OldMobility);
			}
		GSpawned.Reset(); GHidden.Reset(); GSwapped.Reset(); GSeen.Reset();
		FDvorModels::Placed = FDvorModels::Hidden = FDvorModels::Remeshed = FDvorModels::Missing = 0;
	}
}

void FDvorModels::SetFlag(FName Flag, bool bOn)
{
	if (Flag.IsNone() || GFlags.Contains(Flag) == bOn) return;
	if (bOn) GFlags.Add(Flag); else GFlags.Remove(Flag);
	if (Applied > 0 && GMdlWorld.IsValid())
	{
		if (bOn) PlaceGroup(GMdlWorld.Get(), Flag); else RemoveGroup(Flag);
		UE_LOG(LogTemp, Display, TEXT("DVOR_MODELS state %s %s: placed %d"), *Flag.ToString(), bOn ? TEXT("on") : TEXT("off"), Placed);
	}
}

FString FDvorModels::Alias(const TCHAR* Key, const TCHAR* Default)
{
	if (Applied > 0)
		if (const FString* P = GAlias.Find(Key))
			if (LoadObject<UStaticMesh>(nullptr, **P)) return *P;
	return FString(Default);
}

bool FDvorModels::HasAlias(const TCHAR* Key)
{
	if (Applied <= 0) return false;
	const FString* P = GAlias.Find(Key);
	return P && LoadObject<UStaticMesh>(nullptr, **P) != nullptr;
}

float FDvorModels::AliasYaw(const TCHAR* Key, float Default)
{
	const float* P = GAliasYaw.Find(Key);
	return P ? *P : Default;
}

float FDvorModels::AliasScale(const TCHAR* Key, float Default)
{
	const float* P = GAliasScale.Find(Key);
	return P ? *P : Default;
}

FString FDvorModels::NameOf(const UStaticMeshComponent* C)
{
	if (!C) return FString();
	for (const FSwapped& S : GSwapped)
		if (S.Comp.Get() == C && S.OldMesh.IsValid()) return S.OldMesh->GetName();
	return C->GetStaticMesh() ? C->GetStaticMesh()->GetName() : FString();
}

void FDvorModels::Tick(UWorld* World)
{
	if (!World || !World->IsGameWorld()) return;
	if (GMdlWorld.Get() != World)
	{
		// another map: whatever was placed went with the old one
		GSpawned.Reset(); GHidden.Reset(); GSwapped.Reset(); GSeen.Reset(); GFlags.Reset();
		Placed = Hidden = Remeshed = Missing = 0;
		Applied = -1;
		GMdlWorld = World;
	}
	const int32 Want = FMath::Max(0, CVarModels.GetValueOnGameThread());
	if (Want != Applied)
	{
		RemoveAll();
		if (Want > 0 && LoadTable(CVarModelsOnly.GetValueOnGameThread()))
		{
			Applied = Want;
			SweepLevel(World);   // first: what the table hides must be out of the way before new things look for the floor under them
			PlaceGroup(World, NAME_None);
			for (const FName& F : GFlags) PlaceGroup(World, F);
			UE_LOG(LogTemp, Display, TEXT("DVOR_MODELS on: placed %d, hidden %d, remeshed %d, missing %d (table: %d place, %d hide, %d remesh, %d alias)"), Placed, Hidden, Remeshed, Missing, GPlace.Num(), GHide.Num(), GRemesh.Num(), GAlias.Num());
		}
		else if (Applied > 0) UE_LOG(LogTemp, Display, TEXT("DVOR_MODELS off"));
		Applied = Want;
		GTicks = 0;
	}
	else if (Want > 0 && (++GTicks % 8) == 0) SweepLevel(World);   // levels that came in later
}
