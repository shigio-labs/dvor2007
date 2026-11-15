#include "DvorLoco.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AttributesRuntime.h"
#include "Animation/AnimCurveTypes.h"
#include "Animation/BoneReference.h"
#include "BonePose.h"
#include "BoneContainer.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "ReferenceSkeleton.h"
#include "Misc/MemStack.h"

namespace
{
	TMap<FName, TUniquePtr<FDvorLocoSet>> GSets;

	struct FTrack { TArray<FVector> ToeL, ToeR, Hips; };

	FCompactPoseBoneIndex BoneIn(const FBoneContainer& BC, const TCHAR* Name)
	{
		FBoneReference R{ FName(Name) };
		R.Initialize(BC);
		return R.IsValidToEvaluate(BC) ? R.GetCompactPoseIndex(BC) : FCompactPoseBoneIndex(INDEX_NONE);
	}

	/** The clip in place (root motion locked), sampled in component space. */
	bool Sample(const UAnimSequence* Seq, const FBoneContainer& BC, int32 N, FTrack& Out)
	{
		const FCompactPoseBoneIndex ITL = BoneIn(BC, TEXT("LeftToeBase")), ITR = BoneIn(BC, TEXT("RightToeBase")), IH = BoneIn(BC, TEXT("Hips"));
		if (ITL.GetInt() == INDEX_NONE || ITR.GetInt() == INDEX_NONE || IH.GetInt() == INDEX_NONE) return false;
		FMemMark Mark(FMemStack::Get());
		FCompactPose Pose;
		Pose.SetBoneContainer(&BC);
		FBlendedCurve Curve;
		Curve.InitFrom(BC);
		UE::Anim::FStackAttributeContainer Attr;
		FAnimationPoseData Data(Pose, Curve, Attr);
		const double L = Seq->GetPlayLength();
		for (int32 i = 0; i <= N; ++i)
		{
			const double T = FMath::Min(L * i / N, L - 1e-4);
			Pose.ResetToRefPose();
			Seq->GetAnimationPose(Data, FAnimExtractContext(T, true));
			FCSPose<FCompactPose> CS;
			CS.InitPose(Pose);
			Out.ToeL.Add(CS.GetComponentSpaceTransform(ITL).GetLocation());
			Out.ToeR.Add(CS.GetComponentSpaceTransform(ITR).GetLocation());
			Out.Hips.Add(CS.GetComponentSpaceTransform(IH).GetLocation());
		}
		return true;
	}

	float Median(TArray<float>& A)
	{
		if (A.Num() == 0) return 0.f;
		A.Sort();
		return A.Num() % 2 ? A[A.Num() / 2] : (A[A.Num() / 2 - 1] + A[A.Num() / 2]) * .5f;
	}

	/** Samples where the toe is on the ground: within 2.5 cm of the low end of its travel, this sample and the next. */
	int32 Planted(const TArray<FVector>& Toe, TArray<bool>& P, float& OutLowZ)
	{
		const int32 N = Toe.Num() - 1;
		TArray<float> Z;
		for (const FVector& V : Toe) Z.Add(V.Z);
		Z.Sort();
		OutLowZ = Z[Z.Num() / 7];
		const float Thr = OutLowZ + 2.5f;
		P.SetNum(N);
		int32 Count = 0;
		for (int32 i = 0; i < N; ++i) { P[i] = Toe[i].Z < Thr && Toe[i + 1].Z < Thr; Count += P[i] ? 1 : 0; }
		return Count;
	}

	void Analyse(const FTrack& K, FDvorLocoClip& C, float& OutLowZ)
	{
		const int32 N = K.ToeL.Num() - 1;
		const float Dt = C.Length / N;
		TArray<bool> PL, PR;
		float LowL = 0.f, LowR = 0.f;
		const int32 NL = Planted(K.ToeL, PL, LowL), NR = Planted(K.ToeR, PR, LowR);
		OutLowZ = (LowL + LowR) * .5f;
		C.ToeZ = OutLowZ;
		// the ground speed: how fast a standing toe travels back under the body
		TArray<float> VX, VY;
		for (int32 i = 0; i < N; ++i)
		{
			if (PL[i]) { VX.Add((K.ToeL[i + 1].X - K.ToeL[i].X) / Dt); VY.Add((K.ToeL[i + 1].Y - K.ToeL[i].Y) / Dt); }
			if (PR[i]) { VX.Add((K.ToeR[i + 1].X - K.ToeR[i].X) / Dt); VY.Add((K.ToeR[i + 1].Y - K.ToeR[i].Y) / Dt); }
		}
		C.Vel = (NL + NR) > 0 ? FVector2D(-Median(VX), -Median(VY)) : FVector2D::ZeroVector;
		C.Speed = C.Vel.Size();
		C.AngleDeg = C.Speed > 1.f ? FMath::RadiansToDegrees(FMath::Atan2(C.Vel.X, C.Vel.Y)) : 0.f;
		// strides: in place the left toe goes back while it stands and forward while it swings, once per stride. Count the
		// swings along the way the clip travels (with a dead band, over the loop twice so the start state is settled) and take
		// the moment the toe is furthest ahead - the landing - as the start of the stride.
		const FVector2D Way = C.Speed > 1.f ? C.Vel / C.Speed : FVector2D(0.f, 1.f);
		TArray<float> S;
		S.SetNum(N);
		float Lo = 1e9f, Hi = -1e9f;
		for (int32 i = 0; i < N; ++i) { S[i] = K.ToeL[i].X * Way.X + K.ToeL[i].Y * Way.Y; Lo = FMath::Min(Lo, S[i]); Hi = FMath::Max(Hi, S[i]); }
		const float Mid = (Lo + Hi) * .5f, Band = (Hi - Lo) * .2f;
		int32 State = 0, Swings = 0, Best = INDEX_NONE, FirstLanding = INDEX_NONE;
		for (int32 Pass = 0; Pass < 2; ++Pass)
			for (int32 i = 0; i < N; ++i)
			{
				if (S[i] > Mid + Band)
				{
					if (State != 1) { State = 1; Best = i; if (Pass == 1) ++Swings; }
					else if (Best != INDEX_NONE && S[i] > S[Best]) Best = i;
				}
				else if (S[i] < Mid - Band)
				{
					if (State == 1 && Pass == 1 && FirstLanding == INDEX_NONE && Best != INDEX_NONE) FirstLanding = Best;
					State = -1;
				}
			}
		C.Cycles = FMath::Max(1, Swings);
		C.Period = C.Length / C.Cycles;
		C.Start = FirstLanding != INDEX_NONE ? FMath::Fmod(FirstLanding * Dt, C.Period) : 0.f;
		float H = 0.f;
		for (const FVector& V : K.Hips) H += V.Z;
		C.HipsZ = H / K.Hips.Num();
	}

	FDvorLocoTraits TraitsOf(const FString& S)
	{
		FDvorLocoTraits T;
		if (S.Contains(TEXT("bear"))) { T.Cadence = .86f; T.Sway = 4.5f; T.Roll = 4.f; T.Widen = 5.f; T.Lean = 4.f; T.Bounce = .85f; T.Flail = .25f; T.Reach = .8f; T.GaitBias = 1.f; }
		else if (S.Contains(TEXT("hyena"))) { T.HipDrop = 8.f; T.Lean = 15.f; T.Cadence = 1.06f; T.Flail = .45f; T.Reach = .7f; T.GaitBias = .6f; }
		else if (S.Contains(TEXT("cat"))) { T.Bounce = 1.35f; T.Cadence = 1.12f; T.Lean = 3.f; T.Flail = .35f; T.Reach = .4f; }
		else if (S.Contains(TEXT("hare"))) { T.Bounce = 1.5f; T.Cadence = .92f; T.Lean = 3.f; T.Flail = .55f; }
		else if (S.Contains(TEXT("skunk"))) { T.Cadence = 1.38f; T.Lean = 2.f; T.Flail = .8f; T.Reach = .5f; T.Bounce = .9f; }
		else if (S.Contains(TEXT("raccoon"))) { T.HipDrop = 3.f; T.Lean = 8.f; T.Flail = .5f; }
		else { T.Lean = 6.f; T.Flail = .6f; T.Reach = .7f; }   // fox: the plain runner
		return T;
	}
}

FString FDvorLoco::SpeciesOf(const USkeletalMeshComponent* Comp)
{
	const USkeletalMesh* M = Comp ? Comp->GetSkeletalMeshAsset() : nullptr;
	if (!M) return FString();
	const FString Path = M->GetPathName();
	int32 At = Path.Find(TEXT("/Furries/"));
	if (At == INDEX_NONE) return FString();
	At += 9;
	const int32 End = Path.Find(TEXT("/"), ESearchCase::CaseSensitive, ESearchDir::FromStart, At);
	return End == INDEX_NONE ? FString() : Path.Mid(At, End - At);
}

const FDvorLocoSet* FDvorLoco::Get(USkeletalMeshComponent* Comp)
{
	const FString Sp = SpeciesOf(Comp);
	if (Sp.IsEmpty()) return nullptr;
	const FName Key(*Sp);
	if (const TUniquePtr<FDvorLocoSet>* Found = GSets.Find(Key)) return (*Found)->bValid ? Found->Get() : nullptr;
	FDvorLocoSet* S = GSets.Add(Key, MakeUnique<FDvorLocoSet>()).Get();
	S->Species = Key;
	S->Traits = TraitsOf(Sp);
	USkeletalMesh* Mesh = Comp->GetSkeletalMeshAsset();
	const FReferenceSkeleton& RS = Mesh->GetRefSkeleton();
	TArray<FBoneIndexType> Req;
	for (int32 i = 0; i < RS.GetNum(); ++i) Req.Add(FBoneIndexType(i));
	FBoneContainer BC;
	BC.InitializeTo(Req, UE::Anim::FCurveFilterSettings(), *Mesh);
	auto RefLen = [&RS](const TCHAR* A, const TCHAR* B, const TCHAR* C3)
	{
		const int32 I1 = RS.FindBoneIndex(A), I2 = RS.FindBoneIndex(B), I3 = RS.FindBoneIndex(C3);
		if (I1 == INDEX_NONE || I2 == INDEX_NONE || I3 == INDEX_NONE) return 60.f;
		// the lower bones are children of the upper ones: their local offsets are the bone lengths
		return float(RS.GetRefBonePose()[I2].GetLocation().Size() + RS.GetRefBonePose()[I3].GetLocation().Size());
	};
	S->LegLength = RefLen(TEXT("LeftUpLeg"), TEXT("LeftLeg"), TEXT("LeftFoot"));
	S->ArmLength = RefLen(TEXT("LeftArm"), TEXT("LeftForeArm"), TEXT("LeftHand"));
	static const TCHAR* Dirs[8] = { TEXT("Fwd"), TEXT("Fwd_Left"), TEXT("Left"), TEXT("Bwd_Left"), TEXT("Bwd"), TEXT("Bwd_Right"), TEXT("Right"), TEXT("Fwd_Right") };
	float LowSum = 0.f; int32 LowN = 0;
	for (int32 Gait = 0; Gait < 2; ++Gait)
	{
		TArray<FDvorLocoClip>& Arr = Gait ? S->Jog : S->Walk;
		for (const TCHAR* D : Dirs)
		{
			const FString Name = FString::Printf(TEXT("MF_Unarmed_%s_%s"), Gait ? TEXT("Jog") : TEXT("Walk"), D);
			UAnimSequence* Seq = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Dvor2007/Anim/Lib/%s/%s.%s"), *Sp, *Name, *Name), nullptr, LOAD_NoWarn);
			if (!Seq) continue;
			Seq->AddToRoot();   // the library stays loaded: the set holds plain pointers
			FDvorLocoClip C;
			C.Seq = Seq; C.Length = Seq->GetPlayLength();
			FTrack K; float Low = 0.f;
			if (!Sample(Seq, BC, 64, K)) continue;
			Analyse(K, C, Low);
			if (C.Speed < 20.f) continue;
			LowSum += Low; ++LowN;
			Arr.Add(C);
		}
		Arr.Sort([](const FDvorLocoClip& A, const FDvorLocoClip& B) { return A.AngleDeg < B.AngleDeg; });
	}
	// stage 40: a real sprint for the charge, measured the same way
	if (UAnimSequence* Seq = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Dvor2007/Anim/Lib/%s/Sprint_Loop.Sprint_Loop"), *Sp), nullptr, LOAD_NoWarn))
	{
		Seq->AddToRoot();
		FDvorLocoClip C;
		C.Seq = Seq; C.Length = Seq->GetPlayLength();
		FTrack K; float Low = 0.f;
		if (Sample(Seq, BC, 64, K))
		{
			Analyse(K, C, Low);
			if (C.Speed > 300.f && FMath::Abs(C.AngleDeg) < 20.f) { S->Sprint = C; S->bSprint = true; }
		}
	}
	S->bValid = S->Walk.Num() >= 4 && S->Jog.Num() >= 4;
	if (LowN > 0) S->ToePlantZ = LowSum / LowN;
	auto Forward = [](const TArray<FDvorLocoClip>& A) { float Best = 1e9f, Sp2 = 0.f; for (const FDvorLocoClip& C : A) if (FMath::Abs(C.AngleDeg) < Best) { Best = FMath::Abs(C.AngleDeg); Sp2 = C.Speed; } return Sp2; };
	if (S->bValid) { S->WalkSpeed = Forward(S->Walk); S->JogSpeed = Forward(S->Jog); }
	UE_LOG(LogTemp, Display, TEXT("DVOR_LOCO %s"), *Describe(*S));
	return S->bValid ? S : nullptr;
}

FString FDvorLoco::Describe(const FDvorLocoSet& S)
{
	FString Out = FString::Printf(TEXT("set %s valid=%d walk=%.0f jog=%.0f toe=%.1f leg=%.1f arm=%.1f |"), *S.Species.ToString(), S.bValid ? 1 : 0, S.WalkSpeed, S.JogSpeed, S.ToePlantZ, S.LegLength, S.ArmLength);
	for (int32 G = 0; G < 2; ++G)
		for (const FDvorLocoClip& C : (G ? S.Jog : S.Walk))
			Out += FString::Printf(TEXT(" %s%+.0f:%.0fcm/s,%dx%.2fs@%.2f"), G ? TEXT("J") : TEXT("W"), C.AngleDeg, C.Speed, C.Cycles, C.Period, C.Start);
	if (S.bSprint) Out += FString::Printf(TEXT(" | sprint %.0fcm/s,%dx%.2fs@%.2f"), S.Sprint.Speed, S.Sprint.Cycles, S.Sprint.Period, S.Sprint.Start);
	return Out;
}
