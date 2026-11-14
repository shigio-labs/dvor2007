#include "DvorDismember.h"
#include "DvorPedestrian.h"
#include "DvorEnemy.h"
#include "DvorBlendAnim.h"
#include "DvorBloodFX.h"
#include "DvorGore.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/DamageEvents.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsEngine/AggregateGeom.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "ReferenceSkeleton.h"
#include "UObject/Package.h"

int32 FDvorDismember::PendingKind = 0;
int32 FDvorDismember::NumSevered = 0;
int32 FDvorDismember::NumExploded = 0;
int32 FDvorDismember::NumChunksSpawned = 0;
int32 FDvorDismember::NumPartsSpawned = 0;

static TAutoConsoleVariable<int32> CVarGibs(TEXT("dvor.gore.gibs"), 1, TEXT("0 = no dismemberment."));
static TAutoConsoleVariable<int32> CVarLocalKin(TEXT("dvor.gore.localkin"), 1, TEXT("1: bones of a severed limb stay on the stump (0 = engine default: they jump to the world origin and the cut stretches; kept only to test the check)."));

namespace
{
	struct FCutInfo { const TCHAR* Bone; const TCHAR* Next; int32 Slot; float Channel; int32 Distal; int32 Limb; };
	// order = EDvorSeg. Channel: 1 R left arm, 2 G right arm, 3 B legs, 4 A head. Limb: 0 head, 1 arm, 2 leg.
	const FCutInfo GCut[EDvorSeg::Count] = {
		{ TEXT("Head"),         nullptr,              0, 4.f, -1,                 0 },
		{ TEXT("LeftArm"),      TEXT("LeftForeArm"),  1, 1.f, EDvorSeg::ForeArmL, 1 },
		{ TEXT("LeftForeArm"),  TEXT("LeftHand"),     1, 1.f, -1,                 1 },
		{ TEXT("RightArm"),     TEXT("RightForeArm"), 2, 2.f, EDvorSeg::ForeArmR, 1 },
		{ TEXT("RightForeArm"), TEXT("RightHand"),    2, 2.f, -1,                 1 },
		{ TEXT("LeftUpLeg"),    TEXT("LeftLeg"),      3, 3.f, EDvorSeg::ShinL,    2 },
		{ TEXT("LeftLeg"),      TEXT("LeftFoot"),     3, 3.f, -1,                 2 },
		{ TEXT("RightUpLeg"),   TEXT("RightLeg"),     4, 3.f, EDvorSeg::ShinR,    2 },
		{ TEXT("RightLeg"),     TEXT("RightFoot"),    4, 3.f, -1,                 2 } };
	const TCHAR* GSegName[EDvorSeg::Count] = { TEXT("head"), TEXT("upper_arm_l"), TEXT("forearm_l"), TEXT("upper_arm_r"), TEXT("forearm_r"),
		TEXT("thigh_l"), TEXT("shin_l"), TEXT("thigh_r"), TEXT("shin_r") };
	const float GGate = 0.04f;

	struct FSegData
	{
		bool bOk = false;
		int32 Bone = INDEX_NONE, ParentBone = INDEX_NONE;
		FName BoneName, ParentName;
		FVector3f J = FVector3f::ZeroVector, N = FVector3f::UpVector;   // cut plane, reference pose, mesh space
		float Side = 0.f, Radius = 6.f, MassKg = 3.f;
		FVector3f Centre = FVector3f::ZeroVector;                        // middle of the part (mesh space)
		UStaticMesh* Part = nullptr;                                     // rooted
		UStaticMesh* BodyCap = nullptr;                                  // rooted
		UMaterialInstanceDynamic* PartMid = nullptr;                     // rooted
		FLinearColor GibP[4];
		FTransform RefBone, RefParent;
	};
	struct FSpecies
	{
		bool bOk = false;
		TWeakObjectPtr<USkeletalMesh> SK;
		UMaterialInterface* CutMat = nullptr;
		TArray<FColor> Colors;
		FSegData Seg[EDvorSeg::Count];
	};
	TMap<FName, TSharedPtr<FSpecies>> GSpecies;
	UMaterialInterface* GMeat = nullptr;
	UMaterialInstanceDynamic* GBoneMid = nullptr;
	UStaticMesh* GChunk[3] = { nullptr, nullptr, nullptr };

	struct FMeshBuild
	{
		TArray<FVector3f> P, N, T;
		TArray<FVector2f> UV;
		TArray<FColor> C;
		TArray<int32> Tri[2];   // 0 fur, 1 meat
		int32 Add(const FVector3f& Pos, const FVector3f& Nrm, const FVector3f& Tan, const FVector2f& Uv, const FColor& Col)
		{
			P.Add(Pos); N.Add(Nrm); T.Add(Tan); UV.Add(Uv); C.Add(Col);
			return P.Num() - 1;
		}
	};

	UMaterialInterface* Meat()
	{
		if (!GMeat)
		{
			GMeat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/FX/Blood/M_DvorMeat.M_DvorMeat"));
			if (GMeat) GMeat->AddToRoot();
		}
		return GMeat;
	}

	/** Static mesh from raw arrays (runtime fast path). Capsule = simple collision (null: none). */
	UStaticMesh* MakeMesh(const FMeshBuild& B, UMaterialInterface* M0, UMaterialInterface* M1, const FKSphylElem* Capsule)
	{
		if (B.P.Num() < 3 || B.Tri[0].Num() + B.Tri[1].Num() < 3) return nullptr;
		FMeshDescription MD;
		FStaticMeshAttributes At(MD);
		At.Register();
		TVertexAttributesRef<FVector3f> Pos = At.GetVertexPositions();
		TVertexInstanceAttributesRef<FVector3f> Nrm = At.GetVertexInstanceNormals();
		TVertexInstanceAttributesRef<FVector3f> Tan = At.GetVertexInstanceTangents();
		TVertexInstanceAttributesRef<float> Sgn = At.GetVertexInstanceBinormalSigns();
		TVertexInstanceAttributesRef<FVector4f> Col = At.GetVertexInstanceColors();
		TVertexInstanceAttributesRef<FVector2f> UVs = At.GetVertexInstanceUVs();
		TPolygonGroupAttributesRef<FName> Slot = At.GetPolygonGroupMaterialSlotNames();
		MD.ReserveNewVertices(B.P.Num());
		MD.ReserveNewVertexInstances(B.P.Num());
		MD.ReserveNewTriangles((B.Tri[0].Num() + B.Tri[1].Num()) / 3);
		TArray<FVertexInstanceID> VI;
		VI.SetNumUninitialized(B.P.Num());
		for (int32 i = 0; i < B.P.Num(); ++i)
		{
			const FVertexID V = MD.CreateVertex();
			Pos[V] = B.P[i];
			const FVertexInstanceID X = MD.CreateVertexInstance(V);
			Nrm[X] = B.N[i]; Tan[X] = B.T[i]; Sgn[X] = 1.f;
			// the builder writes ToFColor(sRGB): decode first so the stored byte is exactly ours
			Col[X] = FVector4f(FLinearColor(B.C[i]));
			UVs.Set(X, 0, B.UV[i]);
			VI[i] = X;
		}
		UStaticMesh* SM = NewObject<UStaticMesh>(GetTransientPackage(), NAME_None, RF_Transient);
		SM->AddToRoot();
		static const FName SlotName[2] = { TEXT("Fur"), TEXT("Meat") };
		UMaterialInterface* Mats[2] = { M0, M1 };
		int32 Tris = 0;
		for (int32 s = 0; s < 2; ++s)
		{
			if (B.Tri[s].Num() < 3) continue;
			const FPolygonGroupID G = MD.CreatePolygonGroup();
			Slot[G] = SlotName[s];
			SM->GetStaticMaterials().Add(FStaticMaterial(Mats[s], SlotName[s]));
			for (int32 t = 0; t + 2 < B.Tri[s].Num(); t += 3)
			{
				const int32 a = B.Tri[s][t], b = B.Tri[s][t + 1], c = B.Tri[s][t + 2];
				if (a == b || b == c || a == c) continue;
				const FVertexInstanceID Tr[3] = { VI[a], VI[b], VI[c] };
				MD.CreateTriangle(G, Tr);
				++Tris;
			}
		}
		if (Tris == 0) { SM->RemoveFromRoot(); return nullptr; }
		UStaticMesh::FBuildMeshDescriptionsParams Pm;
		Pm.bFastBuild = true; Pm.bBuildSimpleCollision = false; Pm.bMarkPackageDirty = false; Pm.bCommitMeshDescription = false;
		TArray<const FMeshDescription*> Ds;
		Ds.Add(&MD);
		if (!SM->BuildFromMeshDescriptions(Ds, Pm)) { SM->RemoveFromRoot(); return nullptr; }
		if (Capsule)
		{
			if (!SM->GetBodySetup()) SM->CreateBodySetup();
			if (UBodySetup* BS = SM->GetBodySetup())
			{
				BS->CollisionTraceFlag = CTF_UseSimpleAsComplex;
				BS->AggGeom.SphylElems.Reset();
				BS->AggGeom.SphylElems.Add(*Capsule);
				BS->InvalidatePhysicsData();
				BS->CreatePhysicsMeshes();
			}
		}
		return SM;
	}

	/** Fan over the cross-section: Pairs = plane/triangle intersection segments. Returns the radius (0 = nothing). */
	float AddCap(FMeshBuild& B, const TArray<FVector3f>& Pairs, const FVector3f& Out, float Grow, float Bulge)
	{
		const int32 NS = Pairs.Num() / 2;
		if (NS < 3) return 0.f;
		FVector3f C(0.f); float W = 0.f;
		for (int32 i = 0; i < NS; ++i)
		{
			const float L = FVector3f::Dist(Pairs[2 * i], Pairs[2 * i + 1]);
			C += (Pairs[2 * i] + Pairs[2 * i + 1]) * (.5f * L); W += L;
		}
		if (W < 1e-3f) return 0.f;
		C /= W;
		TArray<float> R;
		R.Reserve(NS);
		for (int32 i = 0; i < NS; ++i) R.Add(FVector3f::Dist((Pairs[2 * i] + Pairs[2 * i + 1]) * .5f, C));
		TArray<float> Sorted = R;
		Sorted.Sort();
		const float Med = FMath::Max(.5f, Sorted[NS / 2]);
		// stray loops (a collar, a hood, a tuft of hair crossing the plane) stay out of the fan
		FVector3f C2(0.f); W = 0.f;
		TArray<bool> Keep;
		Keep.Init(false, NS);
		for (int32 i = 0; i < NS; ++i)
		{
			if (R[i] > Med * 2.2f) continue;
			Keep[i] = true;
			const float L = FVector3f::Dist(Pairs[2 * i], Pairs[2 * i + 1]);
			C2 += (Pairs[2 * i] + Pairs[2 * i + 1]) * (.5f * L); W += L;
		}
		if (W < 1e-3f) return 0.f;
		C2 /= W;
		float Rmax = 0.f;
		for (int32 i = 0; i < NS; ++i) if (Keep[i]) Rmax = FMath::Max3(Rmax, FVector3f::Dist(Pairs[2 * i], C2), FVector3f::Dist(Pairs[2 * i + 1], C2));
		if (Rmax < .5f) return 0.f;
		FVector3f U, V;
		Out.FindBestAxisVectors(U, V);
		const FColor White(255, 255, 255, 255);
		const int32 Apex = B.Add(C2 + Out * (Rmax * Bulge), Out, U, FVector2f(.5f, .5f), White);
		for (int32 i = 0; i < NS; ++i)
		{
			if (!Keep[i]) continue;
			int32 Idx[2];
			for (int32 k = 0; k < 2; ++k)
			{
				const FVector3f D = Pairs[2 * i + k] - C2;
				const float Ang = FMath::Atan2(D | V, D | U);
				const float G = Grow * (1.f + .045f * FMath::Sin(Ang * 5.f) + .03f * FMath::Sin(Ang * 11.f + 1.3f));   // ragged rim
				const FVector3f Pp = C2 + D * G;
				const FVector2f Uv(.5f + .5f * (D | U) / Rmax, .5f + .5f * (D | V) / Rmax);
				Idx[k] = B.Add(Pp, (Out + D.GetSafeNormal() * .45f).GetSafeNormal(), U, Uv, White);
			}
			// one winding for the whole fan (the segments come in any order): mixed windings shade like a striped umbrella
			if ((FVector3f::CrossProduct(Pairs[2 * i] - C2, Pairs[2 * i + 1] - C2) | Out) < 0.f) Swap(Idx[0], Idx[1]);
			B.Tri[1].Add(Apex); B.Tri[1].Add(Idx[0]); B.Tri[1].Add(Idx[1]);
		}
		return Rmax;
	}

	FSpecies* GetSpecies(const USkeletalMeshComponent* Body)
	{
		USkeletalMesh* SK = Body ? Body->GetSkeletalMeshAsset() : nullptr;
		if (!SK) return nullptr;
		const FName Key(*SK->GetPathName());
		if (TSharedPtr<FSpecies>* F = GSpecies.Find(Key)) return F->Get();
		TSharedPtr<FSpecies> Sp = MakeShared<FSpecies>();
		GSpecies.Add(Key, Sp);
		Sp->SK = SK;
		const double T0 = FPlatformTime::Seconds();
		// SK_fox -> M_FurCut_fox
		FString Nm = SK->GetName();
		Nm.RemoveFromStart(TEXT("SK_"));
		Sp->CutMat = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Dvor2007/Materials/S36/M_FurCut_%s.M_FurCut_%s"), *Nm, *Nm), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!Sp->CutMat || !Meat()) { UE_LOG(LogTemp, Display, TEXT("DVOR_GORE dismember: no cut material for %s"), *SK->GetName()); return Sp.Get(); }
		Sp->CutMat->AddToRoot();
		FSkeletalMeshRenderData* RD = SK->GetResourceForRendering();
		if (!RD || RD->LODRenderData.Num() == 0) return Sp.Get();
		const FSkeletalMeshLODRenderData& L = RD->LODRenderData[0];
		const FPositionVertexBuffer& PB = L.StaticVertexBuffers.PositionVertexBuffer;
		const FStaticMeshVertexBuffer& VB = L.StaticVertexBuffers.StaticMeshVertexBuffer;
		const FSkinWeightVertexBuffer& WB = L.SkinWeightVertexBuffer;
		const FRawStaticIndexBuffer16or32Interface* IB = L.MultiSizeIndexContainer.IsIndexBufferValid() ? L.MultiSizeIndexContainer.GetIndexBuffer() : nullptr;
		const int32 NV = int32(PB.GetNumVertices());
		if (NV < 3 || !PB.GetVertexData() || !VB.GetTangentData() || !IB || IB->Num() < 3 || int32(WB.GetNumVertices()) != NV || int32(VB.GetNumVertices()) != NV)
		{
			UE_LOG(LogTemp, Warning, TEXT("DVOR_GORE dismember: no CPU mesh data for %s"), *SK->GetName());
			return Sp.Get();
		}
		const FReferenceSkeleton& RS = SK->GetRefSkeleton();
		const int32 NB = RS.GetNum();
		TArray<FTransform> CS;
		CS.SetNum(NB);
		for (int32 i = 0; i < NB; ++i) { const int32 P = RS.GetParentIndex(i); CS[i] = P >= 0 ? RS.GetRefBonePose()[i] * CS[P] : RS.GetRefBonePose()[i]; }
		auto Bone = [&](const TCHAR* N) { return N ? RS.FindBoneIndex(FName(N)) : INDEX_NONE; };
		// limb membership of every bone: 0 R left arm, 1 G right arm, 2 B legs, 3 A head
		TArray<int8> Chan;
		Chan.Init(-1, NB);
		// the head goes with the neck: the cut is placed where the neck is thinnest (below)
		const int32 NeckB = Bone(TEXT("neck")) != INDEX_NONE ? Bone(TEXT("neck")) : Bone(TEXT("Head"));
		const int32 Roots[5] = { Bone(TEXT("LeftArm")), Bone(TEXT("RightArm")), Bone(TEXT("LeftUpLeg")), Bone(TEXT("RightUpLeg")), NeckB };
		const int8 RootCh[5] = { 0, 1, 2, 2, 3 };
		for (int32 b = 0; b < NB; ++b)
			for (int32 a = b; a != INDEX_NONE && Chan[b] < 0; a = RS.GetParentIndex(a))
				for (int32 r = 0; r < 5; ++r) if (a == Roots[r]) { Chan[b] = RootCh[r]; break; }
		// per vertex membership
		TArray<FVector4f> M;
		M.Init(FVector4f(0, 0, 0, 0), NV);
		const int32 MaxInf = int32(WB.GetMaxBoneInfluences());
		for (const FSkelMeshRenderSection& S : L.RenderSections)
		{
			const int32 V0 = int32(S.BaseVertexIndex), V1 = FMath::Min(NV, V0 + int32(S.NumVertices));
			for (int32 v = V0; v < V1; ++v)
				for (int32 k = 0; k < MaxInf; ++k)
				{
					const uint16 Wt = WB.GetBoneWeight(v, k);
					if (!Wt) continue;
					const uint32 Bi = WB.GetBoneIndex(v, k);
					if (!S.BoneMap.IsValidIndex(Bi)) continue;
					const int32 Mb = S.BoneMap[Bi];
					if (Mb < NB && Chan[Mb] >= 0) M[v][Chan[Mb]] += float(Wt) / 65535.f;
				}
		}
		// The auto-rig weights tails (and other loose volumes) to the nearest arm or leg. A vertex belongs to a limb only if it
		// lies about as close to the limb's bone line as the limb's own surface does; the thinner side of a left/right pair is the
		// reference (a tail hangs on one of them).
		{
			struct FChain { TArray<FVector3f> Pt; int32 Ch; float Side; };
			auto P3 = [&](int32 b) { return FVector3f(CS[b].GetLocation()); };
			auto Make = [&](const TCHAR* A, const TCHAR* B2, const TCHAR* C2, const TCHAR* D2, float Extra, int32 Ch, FChain& Out)
			{
				Out.Ch = Ch; Out.Side = 0.f;
				for (const TCHAR* N : { A, B2, C2, D2 }) { const int32 b = Bone(N); if (b != INDEX_NONE) Out.Pt.Add(P3(b)); }
				if (Out.Pt.Num() < 2) { Out.Pt.Reset(); return; }
				Out.Side = Out.Pt[0].X >= 0.f ? 1.f : -1.f;
				const FVector3f Dn = (Out.Pt.Last() - Out.Pt[Out.Pt.Num() - 2]).GetSafeNormal();
				Out.Pt.Add(Out.Pt.Last() + Dn * Extra);   // the paw / the toes past the last joint
			};
			FChain Chains[4];
			Make(TEXT("LeftArm"), TEXT("LeftForeArm"), TEXT("LeftHand"), nullptr, 14.f, 0, Chains[0]);
			Make(TEXT("RightArm"), TEXT("RightForeArm"), TEXT("RightHand"), nullptr, 14.f, 1, Chains[1]);
			Make(TEXT("LeftUpLeg"), TEXT("LeftLeg"), TEXT("LeftFoot"), TEXT("LeftToeBase"), 10.f, 2, Chains[2]);
			Make(TEXT("RightUpLeg"), TEXT("RightLeg"), TEXT("RightFoot"), TEXT("RightToeBase"), 10.f, 2, Chains[3]);
			auto Nearest = [](const FChain& C, const FVector3f& X, int32& K)
			{
				float Best = BIG_NUMBER; K = 0;
				for (int32 i = 0; i + 1 < C.Pt.Num(); ++i)
				{
					const FVector3f AB = C.Pt[i + 1] - C.Pt[i];
					const float T = FMath::Clamp(((X - C.Pt[i]) | AB) / FMath::Max(1e-4f, AB.SizeSquared()), 0.f, 1.f);
					const float D2 = FVector3f::DistSquared(X, C.Pt[i] + AB * T);
					if (D2 < Best) { Best = D2; K = i; }
				}
				return FMath::Sqrt(Best);
			};
			auto ChainOf = [&](int32 v, int32 Ch) -> const FChain*
			{
				if (Ch == 0) return &Chains[0];
				if (Ch == 1) return &Chains[1];
				return PB.VertexPosition(v).X * Chains[2].Side >= 0.f ? &Chains[2] : &Chains[3];
			};
			TArray<float> Dists[4][4];
			for (int32 v = 0; v < NV; ++v)
				for (int32 Ch = 0; Ch < 3; ++Ch)
				{
					if (M[v][Ch] < .5f) continue;
					const FChain* C = ChainOf(v, Ch);
					if (C->Pt.Num() < 2) continue;
					int32 K; const float D = Nearest(*C, PB.VertexPosition(v), K);
					Dists[int32(C - Chains)][FMath::Min(K, 3)].Add(D);
				}
			float Ref[2][4];   // 0 arms, 1 legs
			for (int32 Pair = 0; Pair < 2; ++Pair)
				for (int32 K = 0; K < 4; ++K)
				{
					float Med[2] = { BIG_NUMBER, BIG_NUMBER };
					for (int32 S = 0; S < 2; ++S)
					{
						TArray<float>& A = Dists[Pair * 2 + S][K];
						if (A.Num() >= 24) { A.Sort(); Med[S] = A[A.Num() / 2]; }
					}
					Ref[Pair][K] = FMath::Min(Med[0], Med[1]);
				}
			int32 Dropped = 0;
			for (int32 v = 0; v < NV; ++v)
				for (int32 Ch = 0; Ch < 3; ++Ch)
				{
					if (M[v][Ch] <= 0.f) continue;
					const FChain* C = ChainOf(v, Ch);
					if (C->Pt.Num() < 2) continue;
					int32 K; const float D = Nearest(*C, PB.VertexPosition(v), K);
					const float R0 = Ref[Ch < 2 ? 0 : 1][FMath::Min(K, 3)];
					if (R0 < BIG_NUMBER * .5f && D > R0 * 1.75f + 1.5f) { M[v][Ch] = 0.f; ++Dropped; continue; }
					// nearest to the upper bone but hanging past the elbow / knee: a tail tip, not the limb
					if (K == 0 && C->Pt.Num() >= 3 && ((PB.VertexPosition(v) - C->Pt[1]) | (C->Pt[2] - C->Pt[1]).GetSafeNormal()) > 3.f) { M[v][Ch] = 0.f; ++Dropped; }
				}
			UE_LOG(LogTemp, Display, TEXT("DVOR_GORE limbs %s arm r=%.1f/%.1f/%.1f leg r=%.1f/%.1f/%.1f/%.1f dropped=%d"), *SK->GetName(),
				Ref[0][0], Ref[0][1], Ref[0][2], Ref[1][0], Ref[1][1], Ref[1][2], Ref[1][3], Dropped);
		}
		Sp->Colors.SetNumUninitialized(NV);
		for (int32 v = 0; v < NV; ++v)
			Sp->Colors[v] = FColor(uint8(FMath::Clamp(M[v].X, 0.f, 1.f) * 255.f + .5f), uint8(FMath::Clamp(M[v].Y, 0.f, 1.f) * 255.f + .5f),
				uint8(FMath::Clamp(M[v].Z, 0.f, 1.f) * 255.f + .5f), uint8(FMath::Clamp(M[v].W, 0.f, 1.f) * 255.f + .5f));
		// cut planes
		for (int32 s = 0; s < EDvorSeg::Count; ++s)
		{
			FSegData& D = Sp->Seg[s];
			const FCutInfo& CI = GCut[s];
			D.Bone = Bone(CI.Bone);
			if (D.Bone == INDEX_NONE) continue;
			D.ParentBone = RS.GetParentIndex(D.Bone);
			if (D.ParentBone == INDEX_NONE) continue;
			D.BoneName = RS.GetBoneName(D.Bone); D.ParentName = RS.GetBoneName(D.ParentBone);
			D.RefBone = CS[D.Bone]; D.RefParent = CS[D.ParentBone];
			const FVector Jd = CS[D.Bone].GetLocation();
			FVector Nd;
			const int32 Nx = Bone(CI.Next);
			if (CI.Limb == 0) Nd = (Jd - CS[D.ParentBone].GetLocation()).GetSafeNormal();
			else if (Nx != INDEX_NONE) Nd = (CS[Nx].GetLocation() - Jd).GetSafeNormal();
			else continue;
			if (Nd.IsNearlyZero()) Nd = FVector::UpVector;
			const FVector Lat(Jd.X >= 0. ? 1. : -1., 0., 0.);
			if (s == EDvorSeg::UpperArmL || s == EDvorSeg::UpperArmR) Nd = (Nd * .6 + Lat * .8).GetSafeNormal();   // the shoulder goes with the arm, not the ribs
			if (s == EDvorSeg::ThighL || s == EDvorSeg::ThighR) Nd = (Nd * .8 + Lat * .45).GetSafeNormal();        // along the leg hole
			D.J = FVector3f(Jd); D.N = FVector3f(Nd);
			D.Side = CI.Limb == 2 ? (Jd.X >= 0. ? 1.f : -1.f) : 0.f;
			D.bOk = true;
		}
		auto Mem = [&](int32 v, int32 s) { return M[v][int32(GCut[s].Channel) - 1]; };
		auto Dist = [&](int32 v, int32 s) { return (PB.VertexPosition(v) - Sp->Seg[s].J) | Sp->Seg[s].N; };
		auto Gate = [&](int32 v, int32 s) { return Mem(v, s) > GGate && (Sp->Seg[s].Side == 0.f || PB.VertexPosition(v).X * Sp->Seg[s].Side > 0.f); };
		const int32 NI = IB->Num();
		// The head comes off where the neck is thinnest: a fursuit head hangs low over the collar, a cut through the skull
		// base would leave a disc as wide as the head.
		if (Sp->Seg[EDvorSeg::Head].bOk && NeckB != INDEX_NONE)
		{
			FSegData& H = Sp->Seg[EDvorSeg::Head];
			const FVector3f A0(CS[NeckB].GetLocation()), A1(CS[H.Bone].GetLocation());
			float BestR = BIG_NUMBER, BestT = 1.f;
			TArray<FVector3f> Mid;
			for (const float Tt : { .25f, .4f, .55f, .7f, .85f, 1.f })
			{
				const FVector3f Jc = FMath::Lerp(A0, A1, Tt);
				Mid.Reset();
				for (int32 i = 0; i + 2 < NI; i += 3)
				{
					const int32 I[3] = { int32(IB->Get(i)), int32(IB->Get(i + 1)), int32(IB->Get(i + 2)) };
					if (I[0] >= NV || I[1] >= NV || I[2] >= NV) continue;
					if (M[I[0]].W <= GGate || M[I[1]].W <= GGate || M[I[2]].W <= GGate) continue;
					const float d0 = (PB.VertexPosition(I[0]) - Jc) | H.N, d1 = (PB.VertexPosition(I[1]) - Jc) | H.N, d2 = (PB.VertexPosition(I[2]) - Jc) | H.N;
					if ((d0 > 0.f) == (d1 > 0.f) && (d1 > 0.f) == (d2 > 0.f)) continue;
					Mid.Add((PB.VertexPosition(I[0]) + PB.VertexPosition(I[1]) + PB.VertexPosition(I[2])) / 3.f);
				}
				if (Mid.Num() < 12) continue;
				FVector3f Cc(0.f);
				for (const FVector3f& X : Mid) Cc += X;
				Cc /= float(Mid.Num());
				TArray<float> Rr;
				for (const FVector3f& X : Mid) Rr.Add(FVector3f::Dist(X, Cc));
				Rr.Sort();
				const float R80 = Rr[Rr.Num() * 4 / 5];
				if (R80 < BestR) { BestR = R80; BestT = Tt; }
			}
			H.J = FMath::Lerp(A0, A1, BestT);
			UE_LOG(LogTemp, Display, TEXT("DVOR_GORE neck %s cut at %.2f of neck->head, r=%.1f"), *SK->GetName(), BestT, BestR);
		}
		TArray<int32> Remap;
		int32 Built = 0;
		int32 PartTris[EDvorSeg::Count] = { 0 };
		for (int32 s = 0; s < EDvorSeg::Count; ++s)
		{
			FSegData& D = Sp->Seg[s];
			if (!D.bOk) continue;
			const int32 Ds = GCut[s].Distal;
			const bool bDistal = Ds >= 0 && Sp->Seg[Ds].bOk;
			auto In = [&](int32 v) { return Gate(v, s) && Dist(v, s) > 0.f && (!bDistal || Dist(v, Ds) <= 0.f); };
			FMeshBuild B;
			Remap.Init(-1, NV);
			TArray<int32> Src;      // triangles of the part (source vertex indices)
			FVector3f Sum(0.f); int32 NIn = 0;
			for (int32 i = 0; i + 2 < NI; i += 3)
			{
				const int32 a = int32(IB->Get(i)), b = int32(IB->Get(i + 1)), c = int32(IB->Get(i + 2));
				if (a >= NV || b >= NV || c >= NV) continue;
				if (!In(a) && !In(b) && !In(c)) continue;
				Src.Add(a); Src.Add(b); Src.Add(c);
			}
			if (Src.Num() < 9) { D.bOk = false; continue; }
			const int32 Ch = int32(GCut[s].Channel) - 1;
			for (int32 i = 0; i < Src.Num(); ++i)
			{
				const int32 v = Src[i];
				if (Remap[v] < 0)
				{
					const FVector4f Tz = VB.VertexTangentZ(v), Tx = VB.VertexTangentX(v);
					Remap[v] = B.Add(PB.VertexPosition(v), FVector3f(Tz.X, Tz.Y, Tz.Z), FVector3f(Tx.X, Tx.Y, Tx.Z), VB.GetVertexUV(v, 0),
						FColor(uint8(FMath::Clamp(M[v][Ch], 0.f, 1.f) * 255.f + .5f), 0, 0, 255));
					if (In(v)) { Sum += PB.VertexPosition(v); ++NIn; }
				}
				B.Tri[0].Add(Remap[v]);
			}
			D.Centre = NIn > 0 ? Sum / float(NIn) : D.J;
			// cross-sections
			auto Section = [&](int32 Cs, TArray<FVector3f>& Pairs)
			{
				for (int32 i = 0; i + 2 < Src.Num(); i += 3)
				{
					const int32 I[3] = { Src[i], Src[i + 1], Src[i + 2] };
					const float d[3] = { Dist(I[0], Cs), Dist(I[1], Cs), Dist(I[2], Cs) };
					if ((d[0] > 0.f) == (d[1] > 0.f) && (d[1] > 0.f) == (d[2] > 0.f)) continue;
					FVector3f Pt[2]; int32 n = 0;
					for (int32 e = 0; e < 3 && n >= 0 && n < 2; ++e)
					{
						const int32 x = e, y = (e + 1) % 3;
						if ((d[x] > 0.f) == (d[y] > 0.f)) continue;
						const float u = d[x] / (d[x] - d[y]);
						const FVector3f X = FMath::Lerp(PB.VertexPosition(I[x]), PB.VertexPosition(I[y]), u);
						if (FMath::Lerp(Mem(I[x], s), Mem(I[y], s), u) <= GGate || (D.Side != 0.f && X.X * D.Side <= 0.f)) { n = -1; break; }
						Pt[n++] = X;
					}
					if (n == 2) { Pairs.Add(Pt[0]); Pairs.Add(Pt[1]); }
				}
			};
			TArray<FVector3f> Prox, DistP;
			Section(s, Prox);
			D.Radius = FMath::Max(2.f, AddCap(B, Prox, -D.N, 1.05f, .16f));
			if (bDistal) { Section(Ds, DistP); AddCap(B, DistP, Sp->Seg[Ds].N, 1.05f, .16f); }
			// collision capsule along the part
			FVector3f Ax = D.N;
			if (GCut[s].Limb != 0) { const int32 Nx = Bone(GCut[s].Next); if (Nx != INDEX_NONE) Ax = FVector3f((CS[Nx].GetLocation() - CS[D.Bone].GetLocation()).GetSafeNormal()); }
			float T0c = BIG_NUMBER, T1c = -BIG_NUMBER;
			TArray<float> Rad;
			for (int32 v = 0; v < NV; ++v)
			{
				if (Remap[v] < 0 || !In(v)) continue;
				const FVector3f Rel = PB.VertexPosition(v) - D.J;
				const float Tt = Rel | Ax;
				T0c = FMath::Min(T0c, Tt); T1c = FMath::Max(T1c, Tt);
				Rad.Add((Rel - Ax * Tt).Size());
			}
			if (Rad.Num() < 8) { D.bOk = false; continue; }
			Rad.Sort();
			const float Len = T1c - T0c;
			const float Rc = FMath::Clamp(Rad[Rad.Num() * 3 / 4], 2.5f, FMath::Max(3.f, Len * .5f));
			FKSphylElem Cap;
			Cap.Center = FVector(D.J + Ax * ((T0c + T1c) * .5f));
			Cap.Rotation = FRotationMatrix::MakeFromZ(FVector(Ax)).Rotator();
			Cap.Radius = Rc; Cap.Length = FMath::Max(0.f, Len - 2.f * Rc);
			D.MassKg = FMath::Clamp(PI * Rc * Rc * FMath::Max(Len, 2.f * Rc) * .00028f, 1.f, 12.f);
			// materials
			D.GibP[0] = FLinearColor(D.J.X, D.J.Y, D.J.Z, 1.f);
			D.GibP[1] = FLinearColor(D.N.X, D.N.Y, D.N.Z, 0.f);
			D.GibP[2] = bDistal ? FLinearColor(Sp->Seg[Ds].J.X, Sp->Seg[Ds].J.Y, Sp->Seg[Ds].J.Z, 1.f) : FLinearColor(0, 0, 0, 0);
			D.GibP[3] = bDistal ? FLinearColor(Sp->Seg[Ds].N.X, Sp->Seg[Ds].N.Y, Sp->Seg[Ds].N.Z, 0.f) : FLinearColor(0, 0, 0, 0);
			D.PartMid = UMaterialInstanceDynamic::Create(Sp->CutMat, GetTransientPackage());
			if (D.PartMid)
			{
				D.PartMid->AddToRoot();
				static const FName GN[4] = { TEXT("GibA"), TEXT("GibNA"), TEXT("GibB"), TEXT("GibNB") };
				for (int32 k = 0; k < 4; ++k) D.PartMid->SetVectorParameterValue(GN[k], D.GibP[k]);
			}
			D.Part = MakeMesh(B, D.PartMid, Meat(), &Cap);
			// the cap that stays on the body
			FMeshBuild Bc;
			if (AddCap(Bc, Prox, D.N, 1.06f, .14f) > 0.f) D.BodyCap = MakeMesh(Bc, nullptr, Meat(), nullptr);
			D.bOk = D.Part != nullptr && D.PartMid != nullptr;
			if (D.bOk) ++Built;
			PartTris[s] = B.Tri[0].Num() / 3;
			UE_LOG(LogTemp, Display, TEXT("DVOR_GORE part %s.%s tris=%d cap=%d r=%.1f len=%.1f mass=%.1f ok=%d bodycap=%d"), *SK->GetName(), GSegName[s],
				B.Tri[0].Num() / 3, B.Tri[1].Num() / 3, D.Radius, Len, D.MassKg, D.bOk ? 1 : 0, D.BodyCap ? 1 : 0);
		}
		// A limb that is much heavier than its mirror still carries something that is not it (a tail the rig tied to that
		// thigh or shoulder): that cut is off, a blow there takes the limb at the next joint instead.
		static const int32 Pairs[4][2] = { { EDvorSeg::UpperArmL, EDvorSeg::UpperArmR }, { EDvorSeg::ForeArmL, EDvorSeg::ForeArmR },
			{ EDvorSeg::ThighL, EDvorSeg::ThighR }, { EDvorSeg::ShinL, EDvorSeg::ShinR } };
		for (const auto& Pr : Pairs)
			for (int32 k = 0; k < 2; ++k)
			{
				const int32 a = Pr[k], b = Pr[1 - k];
				if (Sp->Seg[a].bOk && PartTris[b] > 0 && PartTris[a] > PartTris[b] * 8 / 5)
				{
					Sp->Seg[a].bOk = false; --Built;
					UE_LOG(LogTemp, Display, TEXT("DVOR_GORE part %s.%s off: %d tris against %d on the other side"), *SK->GetName(), GSegName[a], PartTris[a], PartTris[b]);
				}
			}
		Sp->bOk = Built > 0;
		UE_LOG(LogTemp, Display, TEXT("DVOR_GORE dismember ready %s parts=%d verts=%d in %.1f ms"), *SK->GetName(), Built, NV, (FPlatformTime::Seconds() - T0) * 1000.0);
		return Sp.Get();
	}

	UStaticMesh* ChunkMesh(int32 Variant)
	{
		Variant = FMath::Clamp(Variant, 0, 2);
		if (GChunk[Variant]) return GChunk[Variant];
		if (!Meat()) return nullptr;
		// a lumpy ball of unit radius
		FMeshBuild B;
		FRandomStream R(360 + Variant * 17);
		const int32 Rings = 5, Segs = 7;
		const FVector3f Squash(R.FRandRange(.75f, 1.2f), R.FRandRange(.6f, 1.f), R.FRandRange(.45f, .8f));
		TArray<float> Lump;
		for (int32 i = 0; i < (Rings + 1) * Segs; ++i) Lump.Add(R.FRandRange(.72f, 1.22f));
		for (int32 r = 0; r <= Rings; ++r)
			for (int32 s = 0; s <= Segs; ++s)
			{
				const float Th = PI * float(r) / Rings, Ph = 2.f * PI * float(s) / Segs;
				const FVector3f Dn(FMath::Sin(Th) * FMath::Cos(Ph), FMath::Sin(Th) * FMath::Sin(Ph), FMath::Cos(Th));
				const float K = (r == 0 || r == Rings) ? .9f : Lump[r * Segs + (s % Segs)];
				B.Add(Dn * Squash * K, Dn, FVector3f(-FMath::Sin(Ph), FMath::Cos(Ph), 0.f), FVector2f(float(s) / Segs, float(r) / Rings), FColor::White);
			}
		for (int32 r = 0; r < Rings; ++r)
			for (int32 s = 0; s < Segs; ++s)
			{
				const int32 a = r * (Segs + 1) + s, b = a + 1, c = a + Segs + 1, d = c + 1;
				if (r > 0) { B.Tri[1].Add(a); B.Tri[1].Add(c); B.Tri[1].Add(b); }
				if (r < Rings - 1) { B.Tri[1].Add(b); B.Tri[1].Add(c); B.Tri[1].Add(d); }
			}
		FKSphylElem Cap;
		Cap.Center = FVector::ZeroVector; Cap.Radius = .62f; Cap.Length = .3f;
		GChunk[Variant] = MakeMesh(B, nullptr, Meat(), &Cap);
		return GChunk[Variant];
	}
}

const TCHAR* FDvorDismember::SegName(int32 S) { return S >= 0 && S < EDvorSeg::Count ? GSegName[S] : TEXT("torso"); }

int32 FDvorDismember::SegmentAt(const USkeletalMeshComponent* Body, const FVector& WorldPoint, FName BoneHint)
{
	if (!Body) return EDvorSeg::None;
	FName B = BoneHint;
	if (B.IsNone()) B = Body->FindClosestBone(WorldPoint);
	const FString S = B.ToString();
	const bool L = S.StartsWith(TEXT("Left")), R = S.StartsWith(TEXT("Right"));
	if (S.StartsWith(TEXT("Head")) || S.StartsWith(TEXT("head"))) return EDvorSeg::Head;
	if (!L && !R) return EDvorSeg::None;
	if (S.EndsWith(TEXT("ForeArm")) || S.EndsWith(TEXT("Hand"))) return L ? EDvorSeg::ForeArmL : EDvorSeg::ForeArmR;
	if (S.EndsWith(TEXT("Arm"))) return L ? EDvorSeg::UpperArmL : EDvorSeg::UpperArmR;
	if (S.EndsWith(TEXT("UpLeg"))) return L ? EDvorSeg::ThighL : EDvorSeg::ThighR;
	if (S.EndsWith(TEXT("Leg")) || S.EndsWith(TEXT("Foot")) || S.EndsWith(TEXT("ToeBase"))) return L ? EDvorSeg::ShinL : EDvorSeg::ShinR;
	return EDvorSeg::None;
}

bool FDvorDismember::CanSever(const ADvorPedestrian* V)
{
	if (!V || !CVarGibs.GetValueOnGameThread()) return false;
	const FSpecies* Sp = GetSpecies(Cast<USkeletalMeshComponent>(V->GetBodyComp()));
	return Sp && Sp->bOk;
}

bool FDvorDismember::IsSevered(const ADvorPedestrian* V, int32 Segment)
{
	return V && Segment >= 0 && Segment < EDvorSeg::Count && (V->SeveredMask & (1u << Segment)) != 0;
}

void FDvorDismember::ApplyCutParams(const UMeshComponent* C, UMaterialInstanceDynamic* Mi)
{
	if (!C || !Mi) return;
	static const FName A[5] = { TEXT("CutA0"), TEXT("CutA1"), TEXT("CutA2"), TEXT("CutA3"), TEXT("CutA4") };
	static const FName B[5] = { TEXT("CutB0"), TEXT("CutB1"), TEXT("CutB2"), TEXT("CutB3"), TEXT("CutB4") };
	static const FName G[4] = { TEXT("GibA"), TEXT("GibNA"), TEXT("GibB"), TEXT("GibNB") };
	if (const ADvorGib* Gb = Cast<ADvorGib>(C->GetOwner()))
	{
		if (Gb->Segment >= 0) for (int32 i = 0; i < 4; ++i) Mi->SetVectorParameterValue(G[i], Gb->GibP[i]);
		return;
	}
	if (const ADvorPedestrian* P = Cast<ADvorPedestrian>(C->GetOwner()))
	{
		if (P->GetBodyComp() != C || !P->SeveredMask) return;
		for (int32 i = 0; i < 5; ++i) { Mi->SetVectorParameterValue(A[i], P->CutA[i]); Mi->SetVectorParameterValue(B[i], P->CutB[i]); }
	}
}

int32 FDvorDismember::Chunks(UObject* Ctx, const FVector& At, const FVector& Vel, int32 Count, float SizeCm, bool bBone)
{
	UWorld* W = Ctx ? Ctx->GetWorld() : nullptr;
	if (!W || Count <= 0 || !CVarGibs.GetValueOnGameThread()) return 0;
	if (FDvorGore::NumGibs() > FDvorGore::MaxGibs()) Count = FMath::Min(Count, 1);   // the budget is nearly spent: a token lump
	if (bBone && !GBoneMid && Meat())
	{
		GBoneMid = UMaterialInstanceDynamic::Create(Meat(), GetTransientPackage());
		if (GBoneMid) { GBoneMid->AddToRoot(); GBoneMid->SetScalarParameterValue(TEXT("BoneR"), 3.f); }
	}
	int32 N = 0;
	for (int32 i = 0; i < Count; ++i)
	{
		UStaticMesh* SM = ChunkMesh(FMath::RandRange(0, 2));
		if (!SM) break;
		const float Sz = SizeCm * FMath::FRandRange(.6f, 1.25f) * (bBone ? .6f : 1.f);
		FActorSpawnParameters SpawnParams;
		SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ADvorGib* G = W->SpawnActor<ADvorGib>(ADvorGib::StaticClass(), FTransform(FRotator(FMath::FRandRange(-180.f, 180.f), FMath::FRandRange(-180.f, 180.f), 0.f), At + FMath::VRand() * 4.f, FVector(Sz)), SpawnParams);
		if (!G) continue;
		G->bChunk = true;
		G->Mesh->SetStaticMesh(SM);
		if (bBone && GBoneMid) G->Mesh->SetMaterial(0, GBoneMid);
		const FVector V = Vel * FMath::FRandRange(.5f, 1.15f) + FMath::VRand() * (120.f + Vel.Size() * .45f) + FVector(0, 0, FMath::FRandRange(40.f, 220.f));
		G->Launch(V, FMath::VRand() * FMath::FRandRange(300.f, 1100.f), FMath::Clamp(Sz * Sz * Sz * .003f, .08f, 1.5f), bBone ? 0.f : 1.1f);
		FDvorGore::RegisterGib(G);
		++N; ++NumChunksSpawned;
	}
	return N;
}

int32 FDvorDismember::Sever(ADvorPedestrian* V, int32 Seg, const FVector& Dir, float Speed, bool bExplode)
{
	if (!V || Seg < 0 || Seg >= EDvorSeg::Count || !CVarGibs.GetValueOnGameThread()) return 0;
	USkeletalMeshComponent* Body = Cast<USkeletalMeshComponent>(V->GetBodyComp());
	FSpecies* Sp = GetSpecies(Body);
	UWorld* W = V->GetWorld();
	if (!Sp || !Sp->bOk || !W) return 0;
	if (!Sp->Seg[Seg].bOk && GCut[Seg].Distal >= 0) Seg = GCut[Seg].Distal;   // this cut is off for the species: the next joint
	if (!Sp->Seg[Seg].bOk || (V->SeveredMask & (1u << Seg))) return 0;
	const FCutInfo& CI = GCut[Seg];
	const FSegData& SD = Sp->Seg[Seg];
	// what leaves: this segment and the distal one of the limb, if it is still there
	TArray<int32, TInlineAllocator<2>> Go;
	Go.Add(Seg);
	if (CI.Distal >= 0 && Sp->Seg[CI.Distal].bOk && !(V->SeveredMask & (1u << CI.Distal))) Go.Add(CI.Distal);
	// a forearm that is already gone leaves its upper arm with an open far end: the part mesh has that cap
	TArray<FTransform, TInlineAllocator<2>> Xf;
	for (int32 s : Go) Xf.Add(Sp->Seg[s].RefBone.Inverse() * Body->GetBoneTransform(Sp->Seg[s].Bone));
	const FTransform ParentXf = SD.RefParent.Inverse() * Body->GetBoneTransform(SD.ParentBone);
	const FVector JointW = ParentXf.TransformPosition(FVector(SD.J));
	const FVector NW = ParentXf.TransformVectorNoScale(FVector(SD.N)).GetSafeNormal();
	const FVector D0 = Dir.GetSafeNormal();
	for (int32 s : Go) V->SeveredMask |= 1u << s;

	// ---- the body: mask, physics, pose
	if (!V->CutMid)
	{
		V->CutMid = UMaterialInstanceDynamic::Create(Sp->CutMat, V);
		Body->SetMaterial(0, V->CutMid);
		Body->SetVertexColorOverride(0, Sp->Colors);
	}
	V->CutA[CI.Slot] = FLinearColor(SD.J.X, SD.J.Y, SD.J.Z, CI.Channel);
	V->CutB[CI.Slot] = FLinearColor(SD.N.X, SD.N.Y, SD.N.Z, SD.Side);
	ApplyCutParams(Body, V->CutMid);
	ApplyCutParams(Body, Cast<UMaterialInstanceDynamic>(Body->GetOverlayMaterial()));
	V->WakeCorpse();
	// A bone whose physics body is terminated is placed by the engine at the WORLD ORIGIN (PerformBlendPhysicsBones reads the
	// dead body's world transform): the hidden limb goes there and the triangles on the edge of the cut stretch into a beam
	// across the level. Local-space kinematics keeps such bones on their parent instead.
	Body->bLocalSpaceKinematics = CVarLocalKin.GetValueOnGameThread() != 0;
	if (V->IsRagdoll()) Body->TermBodiesBelow(SD.BoneName);
	if (UDvorBlendAnim* An = Cast<UDvorBlendAnim>(Body->GetAnimInstance())) An->AddSeveredBone(SD.BoneName);

	// ---- the stump: one cap per limb, a more proximal cut replaces the old one
	if (V->Stumps.Num() < 5) V->Stumps.SetNum(5);
	if (UDvorStumpComponent* Old = V->Stumps[CI.Slot]) { Old->DestroyComponent(); V->Stumps[CI.Slot] = nullptr; }
	if (SD.BodyCap)
	{
		UDvorStumpComponent* Cap = NewObject<UDvorStumpComponent>(V);
		Cap->SetStaticMesh(SD.BodyCap);
		Cap->Slot = CI.Slot;
		Cap->SetupAttachment(Body, SD.ParentName);
		Cap->SetRelativeTransform(SD.RefParent.Inverse());
		Cap->RegisterComponent();
		Cap->StartBleeding(FVector(SD.J), FVector(SD.N), 3.6f);
		V->Stumps[CI.Slot] = Cap;
	}
	FDvorGore::AddBlood(Body, JointW - NW * 5.f, 15.f, .22f);
	if (ADvorBloodFX* FX = W->SpawnActor<ADvorBloodFX>(JointW, FRotator::ZeroRotator)) FX->Burst(NW * 260.f + D0 * 140.f, nullptr, 14, V);

	// ---- the parts
	int32 Spawned = 0;
	for (int32 k = 0; k < Go.Num(); ++k)
	{
		const int32 s = Go[k];
		const FSegData& D = Sp->Seg[s];
		if (bExplode && s == EDvorSeg::Head)
		{
			const FVector At = Xf[k].TransformPosition(FVector(D.Centre));
			Chunks(V, At, D0 * Speed * .45f + FVector(0, 0, 160.f), 7, 6.5f, false);
			Chunks(V, At, D0 * Speed * .6f + FVector(0, 0, 220.f), 3, 5.f, true);
			if (ADvorBloodFX* FX = W->SpawnActor<ADvorBloodFX>(At, FRotator::ZeroRotator)) FX->Burst(D0 * 240.f + FVector(0, 0, 260.f), nullptr, 34, V);
			++NumExploded;
			continue;
		}
		FActorSpawnParameters SpawnParams;
		SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ADvorGib* G = W->SpawnActor<ADvorGib>(ADvorGib::StaticClass(), Xf[k], SpawnParams);
		if (!G) continue;
		G->Segment = s;
		for (int32 i = 0; i < 4; ++i) G->GibP[i] = D.GibP[i];
		G->Mesh->SetStaticMesh(D.Part);
		G->Mesh->SetMaterial(0, D.PartMid);
		FDvorGore::CopyBlood(Body, G->Mesh);
		FDvorGore::AddBlood(G->Mesh, Xf[k].TransformPosition(FVector(D.J + D.N * 4.f)), 13.f, .12f);
		const FVector Vel = D0 * Speed * FMath::FRandRange(.7f, 1.1f) + FVector(0, 0, Speed * FMath::FRandRange(.3f, .55f)) + FMath::VRand() * Speed * .22f + (k > 0 ? FMath::VRand() * 110.f : FVector::ZeroVector);
		G->Launch(Vel, FMath::VRand() * FMath::FRandRange(180.f, 560.f), D.MassKg, 2.6f);
		FDvorGore::RegisterGib(G);
		++Spawned; ++NumPartsSpawned;
	}
	++NumSevered;
	UE_LOG(LogTemp, Display, TEXT("DVOR_GORE sever %s seg=%s explode=%d parts=%d mask=%u at %s"), *V->GetName(), SegName(Seg), bExplode ? 1 : 0, Spawned, V->SeveredMask, *JointW.ToCompactString());
	return Spawned;
}

// ---------------------------------------------------------------- ADvorGib
ADvorGib::ADvorGib()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionObjectType(ECC_PhysicsBody);
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Mesh->SetCollisionResponseToAllChannels(ECR_Block);
	Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Mesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->SetGenerateOverlapEvents(false);
	Mesh->bReceivesDecals = false;
	Mesh->bVisibleInRayTracing = false;
	Mesh->BodyInstance.bNotifyRigidBodyCollision = true;
	Mesh->BodyInstance.bUseCCD = true;
	Tags.Add(TEXT("DvorGib"));
}

void ADvorGib::Launch(const FVector& Vel, const FVector& SpinDeg, float MassKg, float BleedSeconds)
{
	Mesh->OnComponentHit.AddUniqueDynamic(this, &ADvorGib::OnBodyHit);
	Mesh->SetSimulatePhysics(true);
	Mesh->SetMassOverrideInKg(NAME_None, FMath::Max(.05f, MassKg), true);
	Mesh->SetLinearDamping(.05f);
	Mesh->SetAngularDamping(.7f);
	Mesh->SetPhysicsLinearVelocity(Vel);
	Mesh->SetPhysicsAngularVelocityInDegrees(SpinDeg);
	BleedLeft = BleedSeconds; bRest = false; Age = 0.f; StillT = 0.f; TrailT = .05f;
	SetActorTickEnabled(true);
}

void ADvorGib::Hit(const FVector& At, const FVector& VelChange, bool bBlood)
{
	++HitsTaken;
	if (bRest)
	{
		bRest = false;
		Mesh->SetSimulatePhysics(true);
		SetActorTickEnabled(true);
	}
	Age = FMath::Max(Age, .3f); StillT = 0.f;
	Mesh->WakeAllRigidBodies();
	Mesh->AddImpulseAtLocation(VelChange * Mesh->GetMass(), At);
	if (bBlood && !bChunk)
	{
		FDvorGore::AddBlood(Mesh, At, 5.f, .05f);
		BleedLeft = FMath::Max(BleedLeft, .6f);
		if (UWorld* W = GetWorld())
			if (ADvorBloodFX* FX = W->SpawnActor<ADvorBloodFX>(At, FRotator::ZeroRotator)) FX->Spurt(VelChange.GetSafeNormal() * 220.f + FVector(0, 0, 90.f), 7, this);
	}
}

void ADvorGib::Rest()
{
	if (bRest) return;
	bRest = true;
	Mesh->SetSimulatePhysics(false);
	SetActorTickEnabled(false);
	// what is left in it runs out where it lies
	if (UWorld* W = GetWorld())
	{
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorGibRest), false, this);
		const FVector At = Mesh->Bounds.Origin;
		if (W->LineTraceSingleByChannel(H, At + FVector(0, 0, 10), At - FVector(0, 0, 60), ECC_Visibility, Q) && !Cast<ADvorPedestrian>(H.GetActor()))
			ADvorBloodFX::SplatAt(this, H, bChunk ? FMath::FRandRange(9.f, 18.f) : FMath::FRandRange(34.f, 58.f), true, false);
	}
}

void ADvorGib::OnBodyHit(UPrimitiveComponent* Comp, AActor* Other, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit)
{
	if (bRest || SplatCool > 0.f || Bounces >= 7 || BleedLeft <= 0.f) return;
	if (Other && (Other->IsA<ADvorGib>() || Other->IsA<ADvorPedestrian>())) return;
	const float Imp = NormalImpulse.Size() / FMath::Max(.05f, Mesh->GetMass());   // cm/s of velocity change
	if (Imp < 90.f) return;
	++Bounces; SplatCool = .12f;
	ADvorBloodFX::SplatAt(this, Hit, FMath::Clamp(Imp * (bChunk ? .03f : .06f), bChunk ? 5.f : 12.f, bChunk ? 14.f : 36.f), true);
}

void ADvorGib::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bRest) return;
	Age += Dt; SplatCool = FMath::Max(0.f, SplatCool - Dt);
	const FVector P = GetActorLocation();
	if (P.Z < -50000.f) { Destroy(); return; }
	const float V = Mesh->GetPhysicsLinearVelocity().Size(), Wd = Mesh->GetPhysicsAngularVelocityInDegrees().Size();
	if (BleedLeft > 0.f)
	{
		BleedLeft -= Dt; TrailT -= Dt;
		if (TrailT <= 0.f && V > 60.f)
		{
			// drops under the flight path
			TrailT = bChunk ? .16f : .085f;
			FHitResult H;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorGibTrail), false, this);
			if (GetWorld()->LineTraceSingleByChannel(H, P, P - FVector(0, 0, 260.f), ECC_Visibility, Q) && !Cast<ADvorPedestrian>(H.GetActor()))
				ADvorBloodFX::SplatAt(this, H, bChunk ? FMath::FRandRange(3.f, 7.f) : FMath::FRandRange(6.f, 15.f), true);
		}
	}
	StillT = (V < 14.f && Wd < 40.f) ? StillT + Dt : 0.f;
	if ((Age > .5f && StillT > .55f) || Age > 14.f) Rest();
}

// ---------------------------------------------------------------- UDvorStumpComponent
UDvorStumpComponent::UDvorStumpComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetGenerateOverlapEvents(false);
	SetCanEverAffectNavigation(false);
	SetCastShadow(false);
	bReceivesDecals = false;
	bVisibleInRayTracing = false;
}

void UDvorStumpComponent::StartBleeding(const FVector& MeshPoint, const FVector& MeshDir, float Seconds)
{
	Point = MeshPoint; Dir = MeshDir.GetSafeNormal();
	Left = Total = FMath::Max(.1f, Seconds); NextT = .12f; bPooled = false;
	SetComponentTickEnabled(true);
}

void UDvorStumpComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	UWorld* W = GetWorld();
	if (!W || Left <= 0.f) { SetComponentTickEnabled(false); return; }
	Left -= DeltaTime; NextT -= DeltaTime;
	const FTransform X = GetComponentTransform();
	const FVector At = X.TransformPosition(Point), D = X.TransformVectorNoScale(Dir).GetSafeNormal();
	if (NextT <= 0.f)
	{
		// the heart is still pushing: strong spurts first, then a dribble
		const float K = FMath::Clamp(Left / Total, 0.f, 1.f);
		NextT = FMath::Lerp(.5f, .24f, K);
		if (ADvorBloodFX* FX = W->SpawnActor<ADvorBloodFX>(At + D * 3.f, FRotator::ZeroRotator))
			FX->Spurt(D * (90.f + 210.f * K) + FVector(0, 0, 30.f + 60.f * K), 3 + FMath::RoundToInt(6.f * K), GetOwner());
		++Spurts;
	}
	if (Left <= 0.f)
	{
		if (!bPooled)
		{
			bPooled = true;
			FHitResult H;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorStumpPool), false, GetOwner());
			if (W->LineTraceSingleByChannel(H, At, At - FVector(0, 0, 300.f), ECC_Visibility, Q) && !Cast<ADvorPedestrian>(H.GetActor()))
				ADvorBloodFX::SplatAt(this, H, FMath::FRandRange(55.f, 85.f), false, false);
		}
		SetComponentTickEnabled(false);
	}
}

float FDvorDismember::MaxStretch(UWorld* W)
{
	// How far a severed (hidden) limb has drifted from its stump, over every body: 0 when the cut bone sits on its parent
	// as in the reference pose. Anything over a few cm shows as stretched triangles at the cut.
	float Max = 0.f;
	if (!W) return Max;
	for (TActorIterator<ADvorPedestrian> It(W); It; ++It)
	{
		if (!It->SeveredMask) continue;
		USkeletalMeshComponent* Body = Cast<USkeletalMeshComponent>(It->GetBodyComp());
		FSpecies* Sp = Body ? GetSpecies(Body) : nullptr;
		if (!Sp || !Sp->bOk) continue;
		for (int32 s = 0; s < EDvorSeg::Count; ++s)
		{
			const FSegData& D = Sp->Seg[s];
			if (!(It->SeveredMask & (1u << s)) || !D.bOk) continue;
			const float Now = FVector::Dist(Body->GetBoneTransform(D.Bone).GetLocation(), Body->GetBoneTransform(D.ParentBone).GetLocation());
			const float Ref = FVector::Dist(D.RefBone.GetLocation(), D.RefParent.GetLocation()) * Body->GetComponentScale().GetAbsMax();
			Max = FMath::Max(Max, FMath::Abs(Now - Ref));
		}
	}
	return Max;
}

// ---------------------------------------------------------------- test commands
static ADvorEnemy* NearestEnemy(UWorld* W, bool bDown, int32 NeedSeg = -1)
{
	APawn* P = W ? UGameplayStatics::GetPlayerPawn(W, 0) : nullptr;
	ADvorEnemy* Best = nullptr; float BestD = BIG_NUMBER;
	for (TActorIterator<ADvorEnemy> It(W); It; ++It)
	{
		if (It->IsHidden() || It->IsDown() != bDown) continue;
		if (NeedSeg >= 0 && FDvorDismember::IsSevered(*It, NeedSeg)) continue;   // a body that still has that part
		const USceneComponent* B = It->GetBodyComp();
		const float D = P ? FVector::DistSquared(B ? B->GetComponentLocation() : It->GetActorLocation(), P->GetActorLocation()) : 0.f;
		if (D < BestD) { BestD = D; Best = *It; }
	}
	return Best;
}

static FAutoConsoleCommandWithWorldAndArgs GGoreSever(TEXT("dvor.gore.sever"), TEXT("dvor.gore.sever <segment 0..8> [explode 0/1]: cut a part off the nearest enemy (kills it first)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		APawn* P = W ? UGameplayStatics::GetPlayerPawn(W, 0) : nullptr;
		if (Args.Num() < 1) return;
		ADvorEnemy* E = NearestEnemy(W, true, FCString::Atoi(*Args[0]));
		if (!E) E = NearestEnemy(W, false);
		if (!E || !P) return;
		const FVector Dir = (E->GetActorLocation() - P->GetActorLocation()).GetSafeNormal2D();
		if (!E->IsDown())
		{
			FHitResult H; H.ImpactPoint = H.Location = E->GetActorLocation() + FVector(0, 0, 30) - Dir * 30.f; H.ImpactNormal = -Dir;
			FDvorDismember::PendingKind = 4;
			UGameplayStatics::ApplyPointDamage(E, 999.f, Dir, H, P->GetController(), P, nullptr);
		}
		const int32 N = FDvorDismember::Sever(E, FCString::Atoi(*Args[0]), Dir, 420.f, Args.Num() > 1 && FCString::Atoi(*Args[1]) != 0);
		UE_LOG(LogTemp, Display, TEXT("DVOR_GORE cmd sever %s seg=%s parts=%d"), *E->GetName(), FDvorDismember::SegName(FCString::Atoi(*Args[0])), N);
	}));

static FAutoConsoleCommandWithWorldAndArgs GGoreCorpseHit(TEXT("dvor.gore.corpsehit"), TEXT("dvor.gore.corpsehit <segment -1..8> [kind 0 blunt 1 bullet 2 blade 3 heavy] [damage] [count]: hit the nearest corpse."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		APawn* P = W ? UGameplayStatics::GetPlayerPawn(W, 0) : nullptr;
		const int32 Seg = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : -1, Kind = Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 1;
		ADvorEnemy* E = NearestEnemy(W, true, Seg);
		USkeletalMeshComponent* Body = E ? Cast<USkeletalMeshComponent>(E->GetBodyComp()) : nullptr;
		if (!Body || !P) return;
		const float Dmg = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 34.f;
		const int32 Cnt = Args.Num() > 3 ? FCString::Atoi(*Args[3]) : 1;
		const FName Bone = Seg >= 0 && Seg < EDvorSeg::Count ? FName(GCut[Seg].Next ? GCut[Seg].Next : GCut[Seg].Bone) : FName(TEXT("Spine01"));
		for (int32 i = 0; i < Cnt; ++i)
		{
			FHitResult H;
			H.ImpactPoint = H.Location = Body->GetBoneLocation(Bone) + FMath::VRand() * 2.f;
			H.BoneName = Seg >= 0 && Seg < EDvorSeg::Count ? FName(GCut[Seg].Bone) : Bone;
			const FVector Dir = (H.ImpactPoint - P->GetActorLocation()).GetSafeNormal();
			H.ImpactNormal = -Dir; H.Component = Body;
			E->CorpseHit(H, Dir, Dmg, Kind);
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_GORE cmd corpsehit %s seg=%s x%d mask=%u hits=%d"), *E->GetName(), FDvorDismember::SegName(Seg), Cnt, E->SeveredMask, E->CorpseHits);
	}));
