# Stage 40: the blow is chosen by the distance. Every strike knows how far its paw goes on this species (measured at load),
# the body steps in just as far as it takes for the paw to land on the hero, and a blow that would go through him at this
# distance is not picked. The crouch of the lunging strikes is taken more lightly (the legs under them are walking legs).
import io

SRC = 'E:\\dvor2007\\Dvor2007\\Source\\Dvor2007\\'


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


def load(name):
    return io.open(SRC + name, encoding='utf-8').read()


def save(name, s):
    io.open(SRC + name, 'w', encoding='utf-8', newline='').write(s)


s = load('DvorMoves.h')
s = sub(s, '''	float Step = 50.f;                  // cm the body may step in during the wind-up
''', '''	float Step = 50.f;                  // cm the body may step in during the wind-up
	float Reach = 60.f;                 // cm in front of the body where the striking paw is at the blow (measured per species)
''')
save('DvorMoves.h', s)

s = load('DvorMoves.cpp')
s = sub(s, '''#include "Components/SkeletalMeshComponent.h"
''', '''#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AttributesRuntime.h"
#include "Animation/AnimCurveTypes.h"
#include "Animation/BoneReference.h"
#include "BonePose.h"
#include "BoneContainer.h"
#include "Engine/SkeletalMesh.h"
#include "ReferenceSkeleton.h"
#include "Misc/MemStack.h"
''')
s = sub(s, '''		{ TEXT("jab"),      TEXT("Punch_Jab"),                nullptr,                  0.00f, 0.20f, 0.62f, .12f, 0.f, .50f, 45.f, false },
		{ TEXT("cross"),    TEXT("Punch_Cross"),              nullptr,                  0.00f, 0.28f, 0.80f, .14f, 0.f, .60f, 50.f, false },
		{ TEXT("hook"),     TEXT("Melee_Hook"),               TEXT("Melee_Hook_Rec"),   0.00f, 0.26f, 1.07f, .12f, 0.f, .85f, 70.f, false },
		{ TEXT("scratch"),  TEXT("Zombie_Scratch"),           nullptr,                  0.12f, 0.56f, 1.30f, .16f, 0.f, .80f, 40.f, false },
		{ TEXT("straight"), TEXT("MM_Attack_01"),             nullptr,                  0.00f, 0.39f, 0.85f, .14f, 0.f, .50f, 60.f, false },
		{ TEXT("lefthook"), TEXT("MM_Attack_02"),             nullptr,                  0.06f, 0.42f, 0.88f, .14f, 0.f, .55f, 45.f, false },
		{ TEXT("charged"),  TEXT("MM_ChargedAttack"),         nullptr,                  0.25f, 1.10f, 1.62f, .20f, 0.f, .70f, 75.f, false },
		{ TEXT("chop"),     TEXT("Sword_Attack"),             nullptr,                  0.00f, 0.40f, 1.25f, .16f, 0.f, .90f, 75.f, false },''',
        '''		{ TEXT("jab"),      TEXT("Punch_Jab"),                nullptr,                  0.00f, 0.20f, 0.62f, .12f, 0.f, .50f, 80.f, false },
		{ TEXT("cross"),    TEXT("Punch_Cross"),              nullptr,                  0.00f, 0.28f, 0.80f, .14f, 0.f, .60f, 80.f, false },
		{ TEXT("hook"),     TEXT("Melee_Hook"),               TEXT("Melee_Hook_Rec"),   0.00f, 0.26f, 1.07f, .12f, 0.f, .50f, 80.f, false },
		{ TEXT("scratch"),  TEXT("Zombie_Scratch"),           nullptr,                  0.12f, 0.56f, 1.30f, .16f, 0.f, .60f, 80.f, false },
		{ TEXT("straight"), TEXT("MM_Attack_01"),             nullptr,                  0.00f, 0.39f, 0.85f, .14f, 0.f, .50f, 80.f, false },
		{ TEXT("lefthook"), TEXT("MM_Attack_02"),             nullptr,                  0.06f, 0.42f, 0.88f, .14f, 0.f, .55f, 80.f, false },
		{ TEXT("charged"),  TEXT("MM_ChargedAttack"),         nullptr,                  0.25f, 1.10f, 1.62f, .20f, 0.f, .60f, 80.f, false },
		{ TEXT("chop"),     TEXT("Sword_Attack"),             nullptr,                  0.00f, 0.40f, 1.25f, .16f, 0.f, .60f, 80.f, false },''')
s = sub(s, '''	FDvorMove Make(const FString& Sp, const TCHAR* Key)
	{''', '''	/** How far in front of the body the further paw is at a moment of a clip (mesh space: +Y is forward), in place. */
	float PawReach(const UAnimSequence* Seq, float Time, const FBoneContainer& BC)
	{
		FMemMark Mark(FMemStack::Get());
		FCompactPose Pose;
		Pose.SetBoneContainer(&BC);
		FBlendedCurve Curve;
		Curve.InitFrom(BC);
		UE::Anim::FStackAttributeContainer Attr;
		FAnimationPoseData Data(Pose, Curve, Attr);
		Pose.ResetToRefPose();
		Seq->GetAnimationPose(Data, FAnimExtractContext(double(Time), true));
		FCSPose<FCompactPose> CS;
		CS.InitPose(Pose);
		float Best = 0.f;
		for (const TCHAR* Name : { TEXT("LeftHand"), TEXT("RightHand") })
		{
			FBoneReference R{ FName(Name) };
			R.Initialize(BC);
			if (R.IsValidToEvaluate(BC)) Best = FMath::Max(Best, float(CS.GetComponentSpaceTransform(R.GetCompactPoseIndex(BC)).GetLocation().Y));
		}
		return Best;
	}

	FDvorMove Make(const FString& Sp, const TCHAR* Key)
	{''')
s = sub(s, '''	TArray<FString> Keys;
	FString(StrikesOf(Sp)).ParseIntoArray(Keys, TEXT(","));
	for (const FString& K : Keys)
	{
		FDvorMove M = Make(Sp, *K);
		if (M.IsValid()) S->Strikes.Add(M);
	}
	S->Heavy = Make(Sp, TEXT("chop"));''', '''	USkeletalMesh* Mesh = Comp->GetSkeletalMeshAsset();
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
		M.Reach = PawReach(M.Seq, M.Contact, BC);
		S->Strikes.Add(M);
	}
	S->Heavy = Make(Sp, TEXT("chop"));
	if (S->Heavy.IsValid()) S->Heavy.Reach = PawReach(S->Heavy.Seq, S->Heavy.Contact, BC);''')
s = sub(s, '''	for (const FDvorMove& M : S.Strikes) Out += M.Name.ToString() + TEXT(",");''', '''	for (const FDvorMove& M : S.Strikes) Out += FString::Printf(TEXT("%s:%.0fcm,"), *M.Name.ToString(), M.Reach);''')
save('DvorMoves.cpp', s)

s = load('DvorEnemy.h')
s = sub(s, ''' const struct FDvorMove* PickStrike();''', ''' const struct FDvorMove* PickStrike(float Dist,float HeroRadius);''')
save('DvorEnemy.h', s)

s = load('DvorEnemy.cpp')
s = sub(s, '''  if(New==EAction::Melee)M=PickStrike();''', '''  if(New==EAction::Melee)M=PickStrike(Dist0,HeroR);''')
s = sub(s, ''' // stage 40: a recorded move over the walking body instead of one whole-body clip. The timing stays the game's own.
 const FDvorMove* M=nullptr;''', ''' // stage 40: a recorded move over the walking body instead of one whole-body clip. The timing stays the game's own.
 const float Dist0=float(FVector::Dist2D(ActionTarget,ActionFrom));
 const float HeroR=TargetPlayer.IsValid()&&TargetPlayer->GetCapsuleComponent()?TargetPlayer->GetCapsuleComponent()->GetScaledCapsuleRadius():34.f;
 const FDvorMove* M=nullptr;''')
s = sub(s, ''' StepGone=0.f;StepLeft=M&&New==EAction::Melee?FMath::Clamp(float(FVector::Dist2D(ActionTarget,ActionFrom))-95.f,0.f,M->Step):0.f;''',
        ''' // it steps in just far enough for the paw to land on him
 StepGone=0.f;StepLeft=M&&New==EAction::Melee?FMath::Clamp(Dist0-(M->Reach+HeroR-6.f),0.f,M->Step):0.f;''')
s = sub(s, '''const FDvorMove* ADvorEnemy::PickStrike()
{
 if(ForcedMove){const FDvorMove* M=ForcedMove;ForcedMove=nullptr;return M;}
 const int32 Cnt=Moves?Moves->Strikes.Num():0;if(Cnt==0)return nullptr;
 int32 I=Rng.RandRange(0,Cnt-1);
 if(Cnt>1&&I==LastStrike)I=(I+1+Rng.RandRange(0,Cnt-2))%Cnt;   // never the same blow twice in a row
 LastStrike=I;return &Moves->Strikes[I];
}''', '''const FDvorMove* ADvorEnemy::PickStrike(float Dist,float HeroRadius)
{
 if(ForcedMove){const FDvorMove* M=ForcedMove;ForcedMove=nullptr;return M;}
 const int32 Cnt=Moves?Moves->Strikes.Num():0;if(Cnt==0)return nullptr;
 // The blow fits the distance: a long lunge from close up would send the paw through him, so only the blows whose paw
 // lands on his body from here (or after a step in) are in the draw; closer than any of them, the shortest one.
 TArray<int32,TInlineAllocator<8>> Fit;int32 Shortest=0;
 for(int32 I=0;I<Cnt;++I)
 {
  if(Moves->Strikes[I].Reach<Moves->Strikes[Shortest].Reach)Shortest=I;
  if(Moves->Strikes[I].Reach+HeroRadius-6.f<=Dist+14.f)Fit.Add(I);
 }
 if(Fit.Num()==0)Fit.Add(Shortest);
 int32 K=Rng.RandRange(0,Fit.Num()-1);
 if(Fit.Num()>1&&Fit[K]==LastStrike)K=(K+1+Rng.RandRange(0,Fit.Num()-2))%Fit.Num();   // never the same blow twice in a row
 LastStrike=Fit[K];return &Moves->Strikes[LastStrike];
}''')
save('DvorEnemy.cpp', s)
print('reach ok')
