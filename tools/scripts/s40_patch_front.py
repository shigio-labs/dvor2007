# Stage 40: the reach of a strike is the foremost part of the body (paws, or the head when the blow hunches forward) over
# the moments of the blow, not the paws at one instant - a wide swipe has its paw at the side at the moment it "lands".
import io

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorMoves.cpp'
s = io.open(P, encoding='utf-8').read()


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


s = sub(s, '''		Pose.ResetToRefPose();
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
		return Best;''', '''		float Best = 0.f;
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
		return Best;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorEnemy.cpp'
s = io.open(P, encoding='utf-8').read()
# never closer than two bodies and a hand's breadth
s = sub(s, '''StepLeft=M&&New==EAction::Melee?FMath::Clamp(Dist0-(M->Reach+HeroR-6.f),0.f,M->Step):0.f;''',
        '''StepLeft=M&&New==EAction::Melee?FMath::Clamp(Dist0-FMath::Max(M->Reach+HeroR-6.f,HeroR+50.f),0.f,M->Step):0.f;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('front ok')
