#include "DvorGore.h"
#include "DvorPedestrian.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DecalComponent.h"
#include "Components/MeshComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SkinnedMeshComponent.h"
#include "Engine/SkinnedAsset.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ReferenceSkeleton.h"
#include "DvorCharacter.h"
#include "DvorEnemy.h"
#include "DvorHands.h"
#include "EngineUtils.h"
#include "Engine/DamageEvents.h"
#include "DvorBloodFX.h"
#include "Components/PoseableMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "DvorDismember.h"

static TAutoConsoleVariable<int32> CVarGoreMaxCorpses(TEXT("dvor.gore.maxcorpses"), 200,
	TEXT("Corpses kept per level. Above it only bodies that are off-screen and far from the camera are removed, oldest first."));
static TAutoConsoleVariable<int32> CVarGoreMaxDecals(TEXT("dvor.gore.maxdecals"), 1600,
	TEXT("Stationary blood splats kept. Above it only far or behind-the-camera splats are removed, oldest first."));
static TAutoConsoleVariable<int32> CVarGoreMaxGibs(TEXT("dvor.gore.maxgibs"), 260,
	TEXT("Severed parts and meat lumps kept. Above it only resting parts that are off-screen and far away are removed, lumps first."));
static TAutoConsoleVariable<int32> CVarGoreLog(TEXT("dvor.gore.log"), 0, TEXT("1 = log every blood stain mapping (bone, pre-skinned point)."));
static TAutoConsoleVariable<int32> CVarGoreCellDecals(TEXT("dvor.gore.celldecals"), 4,
	TEXT("Splats per 40 cm cell; a smaller splat into a full cell is skipped (the spot is already soaked)."));

namespace
{
	constexpr float GoreCell = 40.f;
	struct FCellMark { TWeakObjectPtr<UDecalComponent> D; FVector P; float Size; };
	struct FOrderMark { TWeakObjectPtr<UDecalComponent> D; FVector P; };
	struct FSpots { FVector4 S[6]; int32 N = 0; float Blood = 0.f; TWeakObjectPtr<UMaterialInstanceDynamic> Mi; };

	TWeakObjectPtr<UWorld> GGoreWorld;
	TArray<TWeakObjectPtr<ADvorPedestrian>> GCorpses;
	TArray<TWeakObjectPtr<ADvorGib>> GGibs;                      // oldest first
	TMap<FIntVector, TArray<FCellMark>> GCells;
	TArray<FOrderMark> GOrder;                                   // oldest first
	TMap<TWeakObjectPtr<const UMeshComponent>, FSpots> GSpots;
	int32 GMerged = 0, GCulledDecals = 0, GCulledCorpses = 0;
	bool GGoreKawaii = false;
	const FName GSlot[6] = { TEXT("HitA"), TEXT("HitB"), TEXT("HitC"), TEXT("HitD"), TEXT("HitE"), TEXT("HitF") };

	FIntVector CellOf(const FVector& P)
	{
		return FIntVector(FMath::FloorToInt(P.X / GoreCell), FMath::FloorToInt(P.Y / GoreCell), FMath::FloorToInt(P.Z / GoreCell));
	}
	void CheckWorld(UWorld* W)
	{
		if (GGoreWorld.Get() == W) return;
		GGoreWorld = W; GCorpses.Reset(); GGibs.Reset(); GCells.Reset(); GOrder.Reset(); GSpots.Reset(); GGoreKawaii = false;
		GMerged = GCulledDecals = GCulledCorpses = 0;
	}
	bool ViewOf(UWorld* W, FVector& Cam, FVector& Fwd)
	{
		if (APlayerCameraManager* M = UGameplayStatics::GetPlayerCameraManager(W, 0))
		{
			Cam = M->GetCameraLocation(); Fwd = M->GetCameraRotation().Vector(); return true;
		}
		return false;
	}
	/** World point -> pre-skinned (bind pose) mesh-space point through the closest bone. */
	bool ToPreSkinned(const USkinnedMeshComponent* S, const FVector& W, FVector& Out, FName* OutBone = nullptr)
	{
		const USkinnedAsset* A = S ? S->GetSkinnedAsset() : nullptr;
		if (!A) return false;
		FVector BoneAt = W;
		const FName Bone = S->FindClosestBone(W, &BoneAt);
		if (OutBone) *OutBone = Bone;
		const int32 I = S->GetBoneIndex(Bone);
		const FReferenceSkeleton& RS = A->GetRefSkeleton();
		if (I == INDEX_NONE || I >= RS.GetNum()) return false;
		FTransform Ref = RS.GetRefBonePose()[I];
		for (int32 P = RS.GetParentIndex(I); P != INDEX_NONE; P = RS.GetParentIndex(P)) Ref = Ref * RS.GetRefBonePose()[P];
		// Hits arrive on the collision capsule, outside the fur: pull the point toward the bone so the stain sits on the skin.
		const FVector D = W - BoneAt;
		const float Len = D.Size();
		const FVector OnBody = Len > 6.f ? BoneAt + D * (FMath::Max(6.f, Len * .6f) / Len) : W;
		Out = Ref.TransformPosition(S->GetBoneTransform(I).InverseTransformPosition(OnBody));
		return true;
	}
}

void FDvorGore::RegisterCorpse(ADvorPedestrian* P)
{
	UWorld* W = P ? P->GetWorld() : nullptr;
	if (!W) return;
	CheckWorld(W);
	GCorpses.RemoveAll([](const TWeakObjectPtr<ADvorPedestrian>& C) { return !C.IsValid(); });
	GCorpses.AddUnique(P);
	const int32 Max = FMath::Max(1, CVarGoreMaxCorpses.GetValueOnGameThread());
	if (GCorpses.Num() <= Max) return;
	FVector Cam = P->GetActorLocation(), Fwd = FVector::ForwardVector;
	ViewOf(W, Cam, Fwd);
	int32 Need = GCorpses.Num() - Max;
	for (int32 i = 0; i < GCorpses.Num() && Need > 0;)
	{
		ADvorPedestrian* C = GCorpses[i].Get();
		const UPrimitiveComponent* B = C ? Cast<UPrimitiveComponent>(C->GetBodyComp()) : nullptr;
		const bool bSeen = B && B->WasRecentlyRendered(2.f);
		if (C && C != P && !bSeen && B && FVector::DistSquared(B->GetComponentLocation(), Cam) > 2500.f * 2500.f)
		{
			C->Destroy(); GCorpses.RemoveAt(i); --Need; ++GCulledCorpses; continue;
		}
		++i;
	}
	// Safety net far above any planned crowd: the oldest goes even if visible.
	while (GCorpses.Num() > Max * 3 / 2)
	{
		if (ADvorPedestrian* C = GCorpses[0].Get()) if (C != P) C->Destroy();
		GCorpses.RemoveAt(0); ++GCulledCorpses;
	}
}

bool FDvorGore::AdmitDecal(UWorld* W, const FVector& P, float Size, bool bMayCover)
{
	if (!W) return true;
	CheckWorld(W);
	TArray<FCellMark>* L = GCells.Find(CellOf(P));
	if (!L) return true;
	L->RemoveAll([](const FCellMark& M) { return !M.D.IsValid(); });
	if (bMayCover)
	{
		// a smaller splat that lies completely under the new one is invisible from now on: drop it
		for (int32 i = L->Num() - 1; i >= 0; --i)
		{
			const FCellMark& M = (*L)[i];
			if (FVector::Dist(M.P, P) + M.Size * .5f <= Size * .5f * .85f)
			{
				if (UDecalComponent* D = M.D.Get()) D->DestroyComponent();
				L->RemoveAt(i); ++GMerged;
			}
		}
	}
	if (L->Num() < FMath::Max(1, CVarGoreCellDecals.GetValueOnGameThread())) return true;
	float Largest = 0.f;
	for (const FCellMark& M : *L) Largest = FMath::Max(Largest, M.Size);
	if (Size > Largest * 1.25f) return true;  // a big new splat always lands (pools, heavy hits)
	++GMerged;
	return false;
}

void FDvorGore::RegisterDecal(UWorld* W, UDecalComponent* D, const FVector& P, float Size)
{
	if (!W || !D) return;
	CheckWorld(W);
	GCells.FindOrAdd(CellOf(P)).Add({ D, P, Size });
	GOrder.Add({ D, P });
	const int32 Max = FMath::Max(16, CVarGoreMaxDecals.GetValueOnGameThread());
	if (GOrder.Num() <= Max) return;
	GOrder.RemoveAll([](const FOrderMark& M) { return !M.D.IsValid(); });
	if (GOrder.Num() <= Max) return;
	FVector Cam = P, Fwd = FVector::ForwardVector;
	ViewOf(W, Cam, Fwd);
	int32 Need = GOrder.Num() - Max;
	for (int32 i = 0; i < GOrder.Num() && Need > 0;)
	{
		const FVector To = GOrder[i].P - Cam;
		const float D2 = To.SizeSquared();
		const bool bHidden = D2 > 3500.f * 3500.f || (D2 > 600.f * 600.f && FVector::DotProduct(To.GetSafeNormal(), Fwd) < -.3f);
		if (bHidden)
		{
			if (UDecalComponent* Dc = GOrder[i].D.Get()) Dc->DestroyComponent();
			GOrder.RemoveAt(i); --Need; ++GCulledDecals; continue;
		}
		++i;
	}
	while (GOrder.Num() > Max * 2)
	{
		if (UDecalComponent* Dc = GOrder[0].D.Get()) Dc->DestroyComponent();
		GOrder.RemoveAt(0); ++GCulledDecals;
	}
}

void FDvorGore::AddBlood(UMeshComponent* C, const FVector& WorldPos, float RadiusCm, float Amount, float MaxRadiusCm)
{
	UWorld* W = C ? C->GetWorld() : nullptr;
	if (!W) return;
	static TWeakObjectPtr<UMaterialInterface> Base;
	if (!Base.IsValid()) Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/FX/Blood/M_DvorBloodOverlay.M_DvorBloodOverlay"));
	if (!Base.IsValid()) return;
	CheckWorld(W);
	if (GSpots.Num() > 512)
		for (auto It = GSpots.CreateIterator(); It; ++It) if (!It.Key().IsValid()) It.RemoveCurrent();
	const float Sc = FMath::Max(1e-4f, C->GetComponentScale().GetAbsMax());
	FSpots& Sp = GSpots.FindOrAdd(C);
	UMaterialInstanceDynamic* Mi = Sp.Mi.Get();
	if (!Mi || C->GetOverlayMaterial() != Mi)
	{
		Mi = UMaterialInstanceDynamic::Create(Base.Get(), C);
		if (!Mi) return;
		Sp = FSpots(); Sp.Mi = Mi; Sp.Blood = .5f;
		Mi->SetScalarParameterValue(TEXT("NoiseScale"), Sc / 4.f);   // ~4 cm noise cells in world units
		C->SetOverlayMaterial(Mi);
		C->SetOverlayMaterialMaxDrawDistance(6000.f);
		FDvorDismember::ApplyCutParams(C, Mi);   // stage 36: no stains in the air where a limb used to be
	}
	FVector L; FName Bone = NAME_None;
	if (const USkinnedMeshComponent* Sk = Cast<USkinnedMeshComponent>(C)) { if (!ToPreSkinned(Sk, WorldPos, L, &Bone)) return; }
	else L = C->GetComponentTransform().InverseTransformPosition(WorldPos);
	if (CVarGoreLog.GetValueOnGameThread())
		UE_LOG(LogTemp, Display, TEXT("DVOR_GORE stain %s.%s bone=%s world=%s local=%s r=%.1fcm"), *GetNameSafe(C->GetOwner()), *C->GetName(),
			*Bone.ToString(), *WorldPos.ToCompactString(), *L.ToCompactString(), RadiusCm);
	const float MaxR = FMath::Max(RadiusCm, MaxRadiusCm) / Sc, R = FMath::Min(RadiusCm / Sc, MaxR);
	int32 Near = -1; float NearD = BIG_NUMBER;
	for (int32 i = 0; i < Sp.N; ++i)
	{
		const float D = FVector::Dist(FVector(Sp.S[i].X, Sp.S[i].Y, Sp.S[i].Z), L);
		if (D < NearD) { NearD = D; Near = i; }
	}
	if (Near >= 0 && (NearD < (Sp.S[Near].W + R) * .6f || Sp.N >= 6))
	{
		// overlap (or all six spots used): grow the nearest spot toward the new hit; its old area always stays covered
		FVector4& S = Sp.S[Near];
		const FVector C0(S.X, S.Y, S.Z);
		const float Rn = FMath::Min(MaxR, FMath::Max(S.W, (NearD + S.W + R) * .5f) * 1.04f);
		const float Shift = FMath::Clamp(Rn - S.W, 0.f, NearD);
		const FVector Cn = NearD > KINDA_SMALL_NUMBER ? C0 + (L - C0) / NearD * Shift : C0;
		S = FVector4(Cn.X, Cn.Y, Cn.Z, FMath::Max(Rn, S.W));
	}
	else Sp.S[Sp.N++] = FVector4(L.X, L.Y, L.Z, R);
	for (int32 i = 0; i < Sp.N; ++i) Mi->SetVectorParameterValue(GSlot[i], FLinearColor(Sp.S[i].X, Sp.S[i].Y, Sp.S[i].Z, Sp.S[i].W));
	Sp.Blood = FMath::Clamp(Sp.Blood + Amount, 0.f, 1.f);
	Mi->SetScalarParameterValue(TEXT("Blood"), Sp.Blood);
	Mi->SetScalarParameterValue(TEXT("BloodTime"), W->GetTimeSeconds());
}

float FDvorGore::GetBloodAmount(const UMeshComponent* C)
{
	const FSpots* S = C ? GSpots.Find(C) : nullptr;
	return S && S->Mi.IsValid() ? S->Blood : 0.f;
}

int32 FDvorGore::GetBloodSpots(const UMeshComponent* C)
{
	const FSpots* S = C ? GSpots.Find(C) : nullptr;
	return S && S->Mi.IsValid() ? S->N : 0;
}

void FDvorGore::CopyBlood(const UMeshComponent* From, UMeshComponent* To)
{
	UWorld* W = To ? To->GetWorld() : nullptr;
	const FSpots* Src = From ? GSpots.Find(From) : nullptr;
	if (!W || !Src || !Src->Mi.IsValid() || Src->N == 0) return;
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/FX/Blood/M_DvorBloodOverlay.M_DvorBloodOverlay"));
	UMaterialInstanceDynamic* Mi = Base ? UMaterialInstanceDynamic::Create(Base, To) : nullptr;
	if (!Mi) return;
	const FSpots Copy = *Src;   // FindOrAdd below may move the map
	FSpots& Sp = GSpots.FindOrAdd(To);
	Sp = Copy; Sp.Mi = Mi;
	Mi->SetScalarParameterValue(TEXT("NoiseScale"), FMath::Max(1e-4f, To->GetComponentScale().GetAbsMax()) / 4.f);
	for (int32 i = 0; i < Sp.N; ++i) Mi->SetVectorParameterValue(GSlot[i], FLinearColor(Sp.S[i].X, Sp.S[i].Y, Sp.S[i].Z, Sp.S[i].W));
	Mi->SetScalarParameterValue(TEXT("Blood"), Sp.Blood);
	Mi->SetScalarParameterValue(TEXT("BloodTime"), W->GetTimeSeconds());
	To->SetOverlayMaterial(Mi);
	To->SetOverlayMaterialMaxDrawDistance(6000.f);
	FDvorDismember::ApplyCutParams(To, Mi);
}

void FDvorGore::RegisterGib(ADvorGib* G)
{
	UWorld* W = G ? G->GetWorld() : nullptr;
	if (!W) return;
	CheckWorld(W);
	GGibs.RemoveAll([](const TWeakObjectPtr<ADvorGib>& X) { return !X.IsValid(); });
	GGibs.Add(G);
	const int32 Max = MaxGibs();
	if (GGibs.Num() <= Max) return;
	FVector Cam = G->GetActorLocation(), Fwd = FVector::ForwardVector;
	ViewOf(W, Cam, Fwd);
	int32 Need = GGibs.Num() - Max;
	for (int32 Pass = 0; Pass < 2 && Need > 0; ++Pass)   // lumps first, then limbs
		for (int32 i = 0; i < GGibs.Num() && Need > 0;)
		{
			ADvorGib* X = GGibs[i].Get();
			const bool bHidden = X && X != G && X->IsResting() && !X->Mesh->WasRecentlyRendered(2.f)
				&& FVector::DistSquared(X->GetActorLocation(), Cam) > 2200.f * 2200.f;
			if (bHidden && (Pass == 1 || X->bChunk)) { X->Destroy(); GGibs.RemoveAt(i); --Need; continue; }
			++i;
		}
	// safety net far above any planned battle
	while (GGibs.Num() > Max * 2)
	{
		if (ADvorGib* X = GGibs[0].Get()) if (X != G) X->Destroy();
		GGibs.RemoveAt(0);
	}
}
bool FDvorGore::IsSlippery(UWorld* W, const FVector& Feet, float MinSize)
{
	if (!W || GGoreWorld.Get() != W) return false;
	const FIntVector C0 = CellOf(Feet);
	for (int32 dx = -2; dx <= 2; ++dx) for (int32 dy = -2; dy <= 2; ++dy) for (int32 dz = -1; dz <= 1; ++dz)
	{
		const TArray<FCellMark>* L = GCells.Find(FIntVector(C0.X + dx, C0.Y + dy, C0.Z + dz));
		if (!L) continue;
		for (const FCellMark& M : *L)
			if (M.Size >= MinSize && M.D.IsValid() && FMath::Abs(M.P.Z - Feet.Z) < 35.f && FVector::DistSquared2D(M.P, Feet) < FMath::Square(M.Size * .42f)) return true;
	}
	return false;
}
int32 FDvorGore::MaxGibs() { return FMath::Max(8, CVarGoreMaxGibs.GetValueOnGameThread()); }
int32 FDvorGore::NumGibs() { int32 N = 0; for (const auto& G : GGibs) if (G.IsValid()) ++N; return N; }
int32 FDvorGore::NumGibsResting() { int32 N = 0; for (const auto& G : GGibs) if (G.IsValid() && G->IsResting()) ++N; return N; }

void FDvorGore::SetKawaii(bool bOn) { GGoreKawaii = bOn; }
bool FDvorGore::IsKawaii() { return GGoreKawaii; }

int32 FDvorGore::NumCorpses() { int32 N = 0; for (const auto& C : GCorpses) if (C.IsValid()) ++N; return N; }
int32 FDvorGore::NumFrozen() { int32 N = 0; for (const auto& C : GCorpses) if (C.IsValid() && C->IsCorpseFrozen()) ++N; return N; }
int32 FDvorGore::NumDecals() { int32 N = 0; for (const auto& M : GOrder) if (M.D.IsValid()) ++N; return N; }
int32 FDvorGore::NumMerged() { return GMerged; }
int32 FDvorGore::NumCulledDecals() { return GCulledDecals; }
int32 FDvorGore::NumCulledCorpses() { return GCulledCorpses; }
int32 FDvorGore::NumBloodMeshes() { int32 N = 0; for (const auto& S : GSpots) if (S.Key.IsValid() && S.Value.Mi.IsValid()) ++N; return N; }

FString FDvorGore::Stats(UWorld* W)
{
	if (W && GGoreWorld.Get() != W) return TEXT("corpses=0 frozen=0 decals=0 merged=0 culled_decals=0 culled_corpses=0 blood_meshes=0");
	return FString::Printf(TEXT("corpses=%d frozen=%d decals=%d merged=%d culled_decals=%d culled_corpses=%d blood_meshes=%d gibs=%d gibs_rest=%d severed=%d"),
		NumCorpses(), NumFrozen(), NumDecals(), NumMerged(), NumCulledDecals(), NumCulledCorpses(), NumBloodMeshes(), NumGibs(), NumGibsResting(), FDvorDismember::NumSevered);
}

// ---------------------------------------------------------------- debug / test commands
static FAutoConsoleCommandWithWorld GGoreKillAll(TEXT("dvor.gore.killall"), TEXT("Kill every standing enemy (corpse + blood test)."),
	FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* W)
	{
		if (!W) return;
		APawn* P = UGameplayStatics::GetPlayerPawn(W, 0);
		int32 N = 0;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It)
		{
			ADvorEnemy* E = *It;
			if (!E || E->IsDown() || E->IsHidden()) continue;
			const FVector From = P ? P->GetActorLocation() : E->GetActorLocation() - E->GetActorForwardVector() * 100.f;
			const FVector Dir = (E->GetActorLocation() - From).GetSafeNormal();
			FHitResult H; H.ImpactPoint = H.Location = E->GetActorLocation() + FVector(0, 0, 40) - Dir * 30.f; H.ImpactNormal = -Dir;
			UGameplayStatics::ApplyPointDamage(E, 999.f, Dir, H, P ? P->GetController() : nullptr, P, nullptr);
			++N;
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_GORE killall %d"), N);
	}));

static FAutoConsoleCommandWithWorldAndArgs GGoreStainBone(TEXT("dvor.gore.stainbone"), TEXT("dvor.gore.stainbone <bone> [radius cm]: stain the player's arms at a bone."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* C = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		USkinnedMeshComponent* A = C && C->Hands ? Cast<USkinnedMeshComponent>(C->Hands->GetArmsMesh()) : nullptr;
		if (!A || Args.Num() < 1) return;
		const FName Bone(*Args[0]);
		if (A->GetBoneIndex(Bone) == INDEX_NONE) { UE_LOG(LogTemp, Warning, TEXT("DVOR_GORE no bone %s"), *Args[0]); return; }
		const float R = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 8.f;
		const FVector At = A->GetBoneLocation(Bone);
		FDvorGore::AddBlood(A, At, R, .3f);
		const FVector Cam = C->Camera ? C->Camera->GetComponentLocation() : C->GetActorLocation();
		const FVector Right = C->Camera ? C->Camera->GetRightVector() : C->GetActorRightVector();
		UE_LOG(LogTemp, Display, TEXT("DVOR_GORE stainbone %s at %s right_dot=%.1f"), *Args[0], *At.ToCompactString(), FVector::DotProduct(At - Cam, Right));
	}));

static FAutoConsoleCommandWithWorldAndArgs GGoreStress(TEXT("dvor.gore.stress"), TEXT("dvor.gore.stress <corpses> <splats>: spawn and kill enemies around the player, throw splats (perf test)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		APawn* P = W ? UGameplayStatics::GetPlayerPawn(W, 0) : nullptr;
		if (!P) return;
		const int32 NC = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 40, NS = Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 0;
		ADvorEnemy* Tpl = nullptr;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It) { Tpl = *It; if (!It->IsDown()) break; }
		FRandomStream R(35);
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorGoreStress), false, P);
		int32 Spawned = 0, Splats = 0;
		for (int32 i = 0; Tpl && i < NC; ++i)
		{
			const FVector From = P->GetActorLocation() + FVector(0, 0, 30);
			FVector To = From + FVector(R.FRandRange(-1.f, 1.f), R.FRandRange(-1.f, 1.f), 0).GetSafeNormal() * R.FRandRange(80.f, 400.f);
			FHitResult H;
			if (W->LineTraceSingleByChannel(H, From, To, ECC_Visibility, Q)) To = H.Location - (To - From).GetSafeNormal() * 45.f;
			FActorSpawnParameters SP; SP.Template = Tpl; SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ADvorEnemy* E = W->SpawnActor<ADvorEnemy>(Tpl->GetClass(), FTransform(FRotator(0, R.FRandRange(-180.f, 180.f), 0), To + FVector(0, 0, 40 + 25 * (i % 4))), SP);
			if (!E) continue;
			E->SetActorHiddenInGame(false); E->SetActorEnableCollision(true); E->SetActorTickEnabled(true);
			const FVector Dir = (To - From).GetSafeNormal2D();
			FHitResult Hd; Hd.ImpactPoint = Hd.Location = E->GetActorLocation() + FVector(0, 0, 40) - Dir * 30.f; Hd.ImpactNormal = -Dir;
			UGameplayStatics::ApplyPointDamage(E, 999.f, Dir, Hd, P->GetController(), P, nullptr);
			++Spawned;
		}
		for (int32 i = 0; i < NS; ++i)
		{
			const FVector From = P->GetActorLocation() + FVector(0, 0, 40);
			const FVector D = FVector(R.FRandRange(-1.f, 1.f), R.FRandRange(-1.f, 1.f), R.FRandRange(-1.f, .3f)).GetSafeNormal();
			FHitResult H;
			if (W->LineTraceSingleByChannel(H, From, From + D * 1200.f, ECC_Visibility, Q) && ADvorBloodFX::SplatAt(P, H, R.FRandRange(8.f, 70.f))) ++Splats;
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_GORE stress corpses=%d splats=%d | %s"), Spawned, Splats, *FDvorGore::Stats(W));
	}));

static FAutoConsoleCommandWithWorldAndArgs GGorePool(TEXT("dvor.gore.pool"), TEXT("dvor.gore.pool [size cm] [count] [radius cm] [ahead cm]: blood pools on the floor - a ring around the player, or one pool ahead of him (test)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		APawn* P = W ? UGameplayStatics::GetPlayerPawn(W, 0) : nullptr;
		if (!P) return;
		const float Size = Args.Num() > 0 ? FCString::Atof(*Args[0]) : 110.f;
		const int32 N = Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 1;
		const float R = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 0.f, Ahead = Args.Num() > 3 ? FCString::Atof(*Args[3]) : 0.f;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorGorePool), false, P);
		int32 Made = 0;
		for (int32 i = 0; i < N; ++i)
		{
			const float A = 2.f * PI * float(i) / float(FMath::Max(1, N));
			const FVector At = P->GetActorLocation() + P->GetActorForwardVector() * Ahead + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * R;
			FHitResult H;
			if (W->LineTraceSingleByChannel(H, At + FVector(0, 0, 30), At - FVector(0, 0, 300), ECC_Visibility, Q) && ADvorBloodFX::SplatAt(P, H, Size, true, true)) ++Made;
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_GORE pools made=%d size=%.0f | %s"), Made, Size, *FDvorGore::Stats(W));
	}));

static FAutoConsoleCommandWithWorldAndArgs GViceBeer(TEXT("dvor.beer"), TEXT("dvor.beer <brand 0..2> [count]: give beer bottles (test)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* C = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!C || !C->Hands || Args.Num() < 1) return;
		const int32 Fit = C->Hands->AddBeer(FCString::Atoi(*Args[0]), Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 1);
		UE_LOG(LogTemp, Display, TEXT("DVOR_VICE give brand=%s fit=%d total=%d"), *Args[0], Fit, C->Hands->BeerTotal());
	}));
static FAutoConsoleCommandWithWorldAndArgs GHeroHurt(TEXT("dvor.hero.hurt"), TEXT("dvor.hero.hurt <damage>: hit the hero as a furry would (test of beat-downs and respawns)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* C = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!C) return;
		C->ReceiveMeleeDamage(Args.Num() ? FCString::Atof(*Args[0]) : 25.f, nullptr, false);
		UE_LOG(LogTemp, Display, TEXT("DVOR_COMBAT test hurt hp=%.0f"), C->CombatHealth);
	}));
static FAutoConsoleCommandWithWorldAndArgs GViceGarmonia(TEXT("dvor.garmonia"), TEXT("dvor.garmonia <delta>: add to the Гармония meter (test)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* C = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!C || Args.Num() < 1) return;
		C->AddGarmonia(FCString::Atof(*Args[0]));
		UE_LOG(LogTemp, Display, TEXT("DVOR_VICE garmonia now %.0f"), C->Garmonia);
	}));
