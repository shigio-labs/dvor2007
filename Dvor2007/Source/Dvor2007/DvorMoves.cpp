#include "DvorMoves.h"
#include "DvorLoco.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AttributesRuntime.h"
#include "Animation/AnimCurveTypes.h"
#include "Animation/BoneReference.h"
#include "BonePose.h"
#include "BoneContainer.h"
#include "Engine/SkeletalMesh.h"
#include "ReferenceSkeleton.h"
#include "Misc/MemStack.h"

namespace
{
	TMap<FName, TUniquePtr<FDvorMoveSet>> GMoveSets;

	UAnimSequence* LibClip(const FString& Sp, const TCHAR* Name)
	{
		UAnimSequence* S = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Dvor2007/Anim/Lib/%s/%s.%s"), *Sp, Name, Name), nullptr, LOAD_NoWarn);
		if (S) S->AddToRoot();   // the sets hold plain pointers
		return S;
	}

	// The moments were read off the clips frame by frame (tools/scripts/s40_sticks.py): the blow is where the striking paw
	// is at its fastest and nearly out; they are the same for every species, the retarget keeps the timing.
	struct FRow { const TCHAR* Key; const TCHAR* Clip; const TCHAR* Next; float Start, Contact, End, Strike, Legs, Pelvis, Step; bool bAdd; };
	const FRow GRows[] = {
		//  key               clip                              follows                   start  blow   end    strike legs pelvis step
		{ TEXT("jab"),      TEXT("Punch_Jab"),                nullptr,                  0.00f, 0.20f, 0.62f, .12f, 0.f, .50f, 80.f, false },
		{ TEXT("cross"),    TEXT("Punch_Cross"),              nullptr,                  0.00f, 0.28f, 0.80f, .14f, 0.f, .60f, 80.f, false },
		{ TEXT("hook"),     TEXT("Melee_Hook"),               TEXT("Melee_Hook_Rec"),   0.00f, 0.26f, 1.07f, .12f, 0.f, .35f, 80.f, false },
		{ TEXT("scratch"),  TEXT("Zombie_Scratch"),           nullptr,                  0.12f, 0.56f, 1.30f, .16f, 0.f, .60f, 80.f, false },
		{ TEXT("straight"), TEXT("MM_Attack_01"),             nullptr,                  0.00f, 0.39f, 0.85f, .14f, 0.f, .50f, 80.f, false },
		{ TEXT("lefthook"), TEXT("MM_Attack_02"),             nullptr,                  0.06f, 0.42f, 0.88f, .14f, 0.f, .55f, 80.f, false },
		{ TEXT("charged"),  TEXT("MM_ChargedAttack"),         nullptr,                  0.25f, 1.10f, 1.62f, .20f, 0.f, .60f, 80.f, false },
		{ TEXT("chop"),     TEXT("Sword_Attack"),             nullptr,                  0.00f, 0.40f, 1.25f, .16f, 0.f, .60f, 80.f, false },
		{ TEXT("throw"),    TEXT("OverhandThrow"),            nullptr,                  0.00f, 0.38f, 1.15f, .16f, 0.f, .70f,  0.f, false },
		// reactions: added on top of whatever the body is doing
		{ TEXT("hit1"),     TEXT("MM_HitReact_Front_Lgt_01"), nullptr,                  0.00f, 0.f,   0.70f, 0.f,  0.f, .5f,   0.f, true },
		{ TEXT("hit2"),     TEXT("MM_HitReact_Front_Lgt_02"), nullptr,                  0.00f, 0.f,   0.80f, 0.f,  0.f, .5f,   0.f, true },
		{ TEXT("hit3"),     TEXT("MM_HitReact_Front_Med_01"), nullptr,                  0.00f, 0.f,   0.77f, 0.f,  0.f, .5f,   0.f, true },
		{ TEXT("hit4"),     TEXT("Hit_Chest"),                nullptr,                  0.00f, 0.f,   0.33f, 0.f,  0.f, .5f,   0.f, true },
		{ TEXT("heavy1"),   TEXT("MM_HitReact_Front_Hvy_01"), nullptr,                  0.00f, 0.f,   0.80f, 0.f,  0.f, .5f,   0.f, true },
		{ TEXT("heavy2"),   TEXT("MM_HitReact_Front_Med_02"), nullptr,                  0.00f, 0.f,   0.80f, 0.f,  0.f, .5f,   0.f, true },
		{ TEXT("head"),     TEXT("Hit_Head"),                 nullptr,                  0.00f, 0.f,   0.43f, 0.f,  0.f, .5f,   0.f, true },
		{ TEXT("back"),     TEXT("MM_HitReact_Back_Med_01"),  nullptr,                  0.00f, 0.f,   0.87f, 0.f,  0.f, .5f,   0.f, true },
		{ TEXT("stagger"),  TEXT("Idle_Shield_Break"),        nullptr,                  0.00f, 0.f,   1.07f, 0.f,  0.f, .5f,   0.f, true },
		// kicked off its feet: the airborne part of a knockback, the whole body
		{ TEXT("fly"),      TEXT("Hit_Knockback"),            nullptr,                  0.05f, 0.f,   0.21f, 0.f,  1.f, 1.f,   0.f, false },
	};

	/** How far in front of the body the further paw is at a moment of a clip (mesh space: +Y is forward), in place. */
	float PawReach(const UAnimSequence* Seq, float Time, const FBoneContainer& BC)
	{
		FMemMark Mark(FMemStack::Get());
		FCompactPose Pose;
		Pose.SetBoneContainer(&BC);
		FBlendedCurve Curve;
		Curve.InitFrom(BC);
		UE::Anim::FStackAttributeContainer Attr;
		FAnimationPoseData Data(Pose, Curve, Attr);
		float Best = 0.f;
		// the foremost part of the body over the moments of the blow: a paw, or the muzzle when the blow hunches forward
		for (int32 K = 0; K <= 6; ++K)
		{
			const float T = FMath::Clamp(Time - .18f + .04f * K, 0.f, float(Seq->GetPlayLength()) - .005f);
			Pose.ResetToRefPose();
			Seq->GetAnimationPose(Data, FAnimExtractContext(double(T), true));
			FCSPose<FCompactPose> CS;
			CS.InitPose(Pose);
			for (const TCHAR* Name : { TEXT("LeftHand"), TEXT("RightHand"), TEXT("Head") })
			{
				FBoneReference R{ FName(Name) };
				R.Initialize(BC);
				if (!R.IsValidToEvaluate(BC)) continue;
				const float Y = float(CS.GetComponentSpaceTransform(R.GetCompactPoseIndex(BC)).GetLocation().Y) + (FCString::Strcmp(Name, TEXT("Head")) == 0 ? 14.f : 0.f);
				Best = FMath::Max(Best, Y);
			}
		}
		return Best;
	}

	FDvorMove Make(const FString& Sp, const TCHAR* Key)
	{
		FDvorMove M;
		for (const FRow& R : GRows)
		{
			if (FCString::Stricmp(R.Key, Key) != 0) continue;
			M.Name = FName(R.Key);
			M.Seq = LibClip(Sp, R.Clip);
			M.Next = R.Next ? LibClip(Sp, R.Next) : nullptr;
			M.Start = R.Start; M.Contact = R.Contact; M.End = R.End; M.Strike = R.Strike;
			M.Legs = R.Legs; M.Pelvis = R.Pelvis; M.Step = R.Step; M.bAdditive = R.bAdd;
			if (M.Seq && !M.Next) M.End = FMath::Min(M.End, float(M.Seq->GetPlayLength()) - .01f);
			// the zombie scratch folds the body in two and the hook dives: on an upright furry half of that is plenty
			if (FCString::Stricmp(R.Key, TEXT("scratch")) == 0) M.Lean = .3f;
			else if (FCString::Stricmp(R.Key, TEXT("hook")) == 0) M.Lean = .6f;
			break;
		}
		return M;
	}

	const TCHAR* StrikesOf(const FString& S)
	{
		if (S.Contains(TEXT("bear"))) return TEXT("charged,lefthook,cross");          // slow and heavy
		if (S.Contains(TEXT("hyena"))) return TEXT("hook,scratch,lefthook,cross");    // low lunges
		if (S.Contains(TEXT("cat"))) return TEXT("scratch,jab,cross");                // claws first
		if (S.Contains(TEXT("hare"))) return TEXT("jab,cross,straight,lefthook");     // a boxer
		if (S.Contains(TEXT("skunk"))) return TEXT("scratch,cross,lefthook");
		if (S.Contains(TEXT("raccoon"))) return TEXT("jab,cross,scratch");
		return TEXT("jab,cross,hook,straight");                                       // fox
	}
}

float FDvorMove::SeqLength() const { return Seq ? float(Seq->GetPlayLength()) : 0.f; }

float FDvorMove::ClipTime(float T, float Wind, float Total) const
{
	T = FMath::Max(0.f, T);
	if (Wind <= KINDA_SMALL_NUMBER)
		return Start + FMath::Clamp(T / FMath::Max(.05f, Total), 0.f, 1.f) * (End - Start);
	if (T < Wind)
	{
		const float S = FMath::Min3(Strike, (Contact - Start) * .7f, Wind * .6f);   // the blow itself, at its own speed
		const float Pre = Wind - S;                                                 // game seconds of getting ready
		if (T < Pre) return Start + (Contact - S - Start) * (Pre > KINDA_SMALL_NUMBER ? T / Pre : 1.f);
		return Contact - S + (T - Pre);
	}
	const float R = FMath::Clamp((End - Contact) / FMath::Max(.05f, Total - Wind), .6f, 1.6f);
	return FMath::Min(End, Contact + (T - Wind) * R);
}

const UAnimSequence* FDvorMove::At(float ClipSeconds, float& OutTime) const
{
	const float L = SeqLength();
	if (Next && ClipSeconds > L)
	{
		OutTime = FMath::Clamp(ClipSeconds - L, 0.f, float(Next->GetPlayLength()) - .005f);
		return Next;
	}
	OutTime = FMath::Clamp(ClipSeconds, 0.f, FMath::Max(0.f, L - .005f));
	return Seq;
}

const FDvorMoveSet* FDvorMoves::Get(USkeletalMeshComponent* Comp)
{
	const FString Sp = FDvorLoco::SpeciesOf(Comp);
	if (Sp.IsEmpty()) return nullptr;
	const FName Key(*Sp);
	if (const TUniquePtr<FDvorMoveSet>* Found = GMoveSets.Find(Key)) return (*Found)->bValid ? Found->Get() : nullptr;
	FDvorMoveSet* S = GMoveSets.Add(Key, MakeUnique<FDvorMoveSet>()).Get();
	S->Species = Key;
	USkeletalMesh* Mesh = Comp->GetSkeletalMeshAsset();
	const FReferenceSkeleton& RS = Mesh->GetRefSkeleton();
	TArray<FBoneIndexType> Req;
	for (int32 i = 0; i < RS.GetNum(); ++i) Req.Add(FBoneIndexType(i));
	FBoneContainer BC;
	BC.InitializeTo(Req, UE::Anim::FCurveFilterSettings(), *Mesh);
	TArray<FString> Keys;
	FString(StrikesOf(Sp)).ParseIntoArray(Keys, TEXT(","));
	for (const FString& K : Keys)
	{
		FDvorMove M = Make(Sp, *K);
		if (!M.IsValid()) continue;
		M.Reach = PawReach(M.Seq, M.Contact, BC) - (1.f - M.Lean) * 25.f;   // a straighter back reaches less far
		S->Strikes.Add(M);
	}
	S->Heavy = Make(Sp, TEXT("chop"));
	if (S->Heavy.IsValid()) S->Heavy.Reach = PawReach(S->Heavy.Seq, S->Heavy.Contact, BC);
	S->Throw = Make(Sp, TEXT("throw"));
	for (const TCHAR* K : { TEXT("hit1"), TEXT("hit2"), TEXT("hit3"), TEXT("hit4") }) { FDvorMove M = Make(Sp, K); if (M.IsValid()) S->HitLight.Add(M); }
	for (const TCHAR* K : { TEXT("heavy1"), TEXT("heavy2") }) { FDvorMove M = Make(Sp, K); if (M.IsValid()) S->HitHeavy.Add(M); }
	S->HitHead = Make(Sp, TEXT("head"));
	S->HitBack = Make(Sp, TEXT("back"));
	S->Stagger = Make(Sp, TEXT("stagger"));
	S->Fly = Make(Sp, TEXT("fly"));
	for (const TCHAR* N : { TEXT("MM_Death_Front_01"), TEXT("MM_Death_Front_02"), TEXT("MM_Death_Front_03") }) if (UAnimSequence* A = LibClip(Sp, N)) S->DeathFront.Add(A);
	S->DeathBack = LibClip(Sp, TEXT("MM_Death_Back_01"));
	S->DeathLeft = LibClip(Sp, TEXT("MM_Death_Left_01"));
	S->DeathRight = LibClip(Sp, TEXT("MM_Death_Right_01"));
	S->DeathFall = LibClip(Sp, TEXT("Death01"));
	S->bValid = S->Strikes.Num() > 0 && S->HitLight.Num() > 0 && S->HitHeavy.Num() > 0 && S->DeathFront.Num() > 0;
	UE_LOG(LogTemp, Display, TEXT("DVOR_MOVES %s"), *Describe(*S));
	return S->bValid ? S : nullptr;
}

FString FDvorMoves::Describe(const FDvorMoveSet& S)
{
	FString Out = FString::Printf(TEXT("set %s valid=%d strikes="), *S.Species.ToString(), S.bValid ? 1 : 0);
	for (const FDvorMove& M : S.Strikes) Out += FString::Printf(TEXT("%s:%.0fcm,"), *M.Name.ToString(), M.Reach);
	Out += FString::Printf(TEXT(" heavy=%d throw=%d hits=%d+%d head=%d back=%d stagger=%d fly=%d deaths=%d+%d"), S.Heavy.IsValid() ? 1 : 0, S.Throw.IsValid() ? 1 : 0,
		S.HitLight.Num(), S.HitHeavy.Num(), S.HitHead.IsValid() ? 1 : 0, S.HitBack.IsValid() ? 1 : 0, S.Stagger.IsValid() ? 1 : 0, S.Fly.IsValid() ? 1 : 0,
		S.DeathFront.Num(), (S.DeathBack ? 1 : 0) + (S.DeathLeft ? 1 : 0) + (S.DeathRight ? 1 : 0) + (S.DeathFall ? 1 : 0));
	return Out;
}
