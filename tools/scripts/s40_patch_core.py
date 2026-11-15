# Stage 40, the core: the action layer in the animation graph, the sprint loop, joint motors for a recorded death,
# and the enemy using the move library (strikes with a step-in, hit reactions over walking legs, death starts).
import io

SRC = 'E:\\dvor2007\\Dvor2007\\Source\\Dvor2007\\'


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


def load(name):
    return io.open(SRC + name, encoding='utf-8').read()


def save(name, s):
    io.open(SRC + name, 'w', encoding='utf-8', newline='').write(s)


# ---------------------------------------------------------------- DvorBlendAnim.h
s = load('DvorBlendAnim.h')
s = sub(s, ''' float LocoTrim=1.f;int32 LocoLocks=0,LocoBreaks=0;
''', ''' float LocoTrim=1.f;int32 LocoLocks=0,LocoBreaks=0;
 /** Stage 40: share of the sprint loop 0..1 (straight ahead, above the run). */
 float LocoSprint=0.f;

 // ---------------------------------------------------------------- stage 40: the action layer
 /** A recorded move laid over whatever the body is doing (FDvorMove). Slot 0 is the move of this moment, slot 1 the one it
  *  replaced, fading out. Seq at Time (seconds), Weight 0..1 (a reaction may go a little above 1: a harder jolt).
  *  Legs 0: the legs stay as they are and only bend to keep the feet where they stand, 1: the whole body is the clip.
  *  Pelvis: share of the clip's pelvis (crouch, turn) that goes into the body.
  *  Additive: only what differs from the clip's own pose at RefTime is added (hit reactions). */
 struct FAct { const UAnimSequence* Seq=nullptr; float Time=0.f,Weight=0.f,Legs=0.f,Pelvis=.6f,RefTime=0.f; bool bAdditive=false; };
 FAct Acts[2];
 void ClearActs(){Acts[0]=FAct();Acts[1]=FAct();}
''')
save('DvorBlendAnim.h', s)

# ---------------------------------------------------------------- DvorBlendAnim.cpp
s = load('DvorBlendAnim.cpp')
# the sprint slot of the locomotion layer
s = sub(s, ''' // state: slots 0..7 walk, 8..15 run
 enum{NC=16};''', ''' // state: slots 0..7 walk, 8..15 run, 16 the sprint (stage 40)
 enum{NC=17};''')
s = sub(s, ''' float Phase=0.f,IdleT=0.f,Move=0.f,Gait=0.f,Rate=1.f,''', ''' float Phase=0.f,IdleT=0.f,Move=0.f,Gait=0.f,Sprint=0.f,Rate=1.f,''')
s = sub(s, '''  if(I<8)return Set->Walk.IsValidIndex(I)?&Set->Walk[I]:nullptr;''', '''  if(I==16)return Set->bSprint?&Set->Sprint:nullptr;
  if(I<8)return Set->Walk.IsValidIndex(I)?&Set->Walk[I]:nullptr;''')
s = sub(s, '''  Gait=bFresh?G:FMath::FInterpTo(Gait,G,Dt,8.f);
  float Target[NC]={};
  Target[WA]+=(1.f-Gait)*(1.f-WU);Target[WB]+=(1.f-Gait)*WU;Target[8+JA]+=Gait*(1.f-JU);Target[8+JB]+=Gait*JU;''',
        '''  Gait=bFresh?G:FMath::FInterpTo(Gait,G,Dt,8.f);
  // stage 40: faster than its run and going straight ahead, the body breaks into a sprint
  float G2=0.f;
  if(Set->bSprint&&Set->Sprint.Speed>Sj+20.f)G2=FMath::Clamp((S-Sj)/(Set->Sprint.Speed-Sj),0.f,1.f)*FMath::Clamp((Dir.Y-.75f)/.2f,0.f,1.f);
  Sprint=bFresh?G2:FMath::FInterpTo(Sprint,G2,Dt,6.f);
  const float Low=1.f-Sprint;
  float Target[NC]={};
  Target[WA]+=Low*(1.f-Gait)*(1.f-WU);Target[WB]+=Low*(1.f-Gait)*WU;Target[8+JA]+=Low*Gait*(1.f-JU);Target[8+JB]+=Low*Gait*JU;Target[16]=Sprint;''')
s = sub(s, '''  const float RollDeg=Tilt+Tr.Roll*FMath::Sin(Ph)*M,PitchDeg=Frenzy*3.f*Gait*M*Ahead;
  const float LeanDeg=(Tr.Lean*(.35f+.65f*Gait)+Frenzy*5.f*Gait)*M*Ahead;''',
        '''  // the sprint loop leans by itself: the added lean fades as it takes over
  const float RollDeg=Tilt+Tr.Roll*FMath::Sin(Ph)*M,PitchDeg=Frenzy*3.f*Gait*M*Ahead*(1.f-.8f*Sprint);
  const float LeanDeg=(Tr.Lean*(.35f+.65f*Gait)+Frenzy*5.f*Gait)*M*Ahead*(1.f-.8f*Sprint);''')

ACT_NODE = r'''/** Stage 40 action layer: a recorded move over the body (UDvorBlendAnim::FAct). A strike is laid on in mesh space: the
 *  pelvis takes the crouch and the turn of the clip, the legs are bent so that the feet stay where the walking layer put
 *  them, and the back, the head and the arms are the clip. A reaction to a hit is added on top of what the body does. */
struct FDvorActNode : FAnimNode_Base
{
 FPoseLink In;
 UDvorBlendAnim::FAct Acts[2];
 FBoneReference Hips=FBoneReference(TEXT("Hips"));
 FBoneReference Up[2]={FBoneReference(TEXT("LeftUpLeg")),FBoneReference(TEXT("RightUpLeg"))},Leg[2]={FBoneReference(TEXT("LeftLeg")),FBoneReference(TEXT("RightLeg"))},Foot[2]={FBoneReference(TEXT("LeftFoot")),FBoneReference(TEXT("RightFoot"))};
 enum{NU=13};
 // parents first
 FBoneReference Upper[NU]={FBoneReference(TEXT("Spine02")),FBoneReference(TEXT("Spine01")),FBoneReference(TEXT("Spine")),FBoneReference(TEXT("neck")),FBoneReference(TEXT("Head")),
  FBoneReference(TEXT("LeftShoulder")),FBoneReference(TEXT("LeftArm")),FBoneReference(TEXT("LeftForeArm")),FBoneReference(TEXT("LeftHand")),
  FBoneReference(TEXT("RightShoulder")),FBoneReference(TEXT("RightArm")),FBoneReference(TEXT("RightForeArm")),FBoneReference(TEXT("RightHand"))};
 float UpperW[NU]={.6f,.85f,1.f,1.f,1.f,1.f,1.f,1.f,1.f,1.f,1.f,1.f,1.f};
 float AddW[NU]={.9f,1.f,1.f,1.f,1.f,1.f,1.f,1.f,.6f,1.f,1.f,1.f,.6f};
 virtual void Initialize_AnyThread(const FAnimationInitializeContext& C) override{In.Initialize(C);}
 virtual void CacheBones_AnyThread(const FAnimationCacheBonesContext& C) override
 {
  In.CacheBones(C);const FBoneContainer& B=C.AnimInstanceProxy->GetRequiredBones();Hips.Initialize(B);
  for(int32 S=0;S<2;++S){Up[S].Initialize(B);Leg[S].Initialize(B);Foot[S].Initialize(B);}
  for(auto& R:Upper)R.Initialize(B);
 }
 virtual void Update_AnyThread(const FAnimationUpdateContext& C) override{In.Update(C);}
 virtual void Evaluate_AnyThread(FPoseContext& Out) override
 {
  In.Evaluate(Out);
  for(int32 K=1;K>=0;--K)if(Acts[K].Seq&&Acts[K].Weight>.002f)Apply(Out,Acts[K]);
 }
 void Apply(FPoseContext& Out,const UDvorBlendAnim::FAct& A)
 {
  const FBoneContainer& BC=Out.Pose.GetBoneContainer();
  FCompactPose Clip;Clip.SetBoneContainer(&BC);
  FBlendedCurve ClipCurve;ClipCurve.InitFrom(Out.Curve);
  UE::Anim::FStackAttributeContainer ClipAttr;
  {FAnimationPoseData D(Clip,ClipCurve,ClipAttr);A.Seq->GetAnimationPose(D,FAnimExtractContext(double(A.Time),true));}
  if(A.bAdditive)
  {
   // what the clip does against its own rest pose, joint by joint, on top of the body
   FCompactPose Ref;Ref.SetBoneContainer(&BC);
   FBlendedCurve RefCurve;RefCurve.InitFrom(Out.Curve);
   UE::Anim::FStackAttributeContainer RefAttr;
   {FAnimationPoseData D(Ref,RefCurve,RefAttr);A.Seq->GetAnimationPose(D,FAnimExtractContext(double(A.RefTime),true));}
   const float G=FMath::Clamp(A.Weight,0.f,1.8f);
   if(Hips.IsValidToEvaluate(BC))
   {
    const FCompactPoseBoneIndex X=Hips.GetCompactPoseIndex(BC);
    const FQuat Delta=(Clip[X].GetRotation()*Ref[X].GetRotation().Inverse()).GetNormalized();
    Out.Pose[X].SetRotation((FQuat::Slerp(FQuat::Identity,Delta,G*.6f)*Out.Pose[X].GetRotation()).GetNormalized());
   }
   for(int32 I=0;I<NU;++I)if(Upper[I].IsValidToEvaluate(BC))
   {
    const FCompactPoseBoneIndex X=Upper[I].GetCompactPoseIndex(BC);
    const FQuat Delta=(Clip[X].GetRotation()*Ref[X].GetRotation().Inverse()).GetNormalized();
    Out.Pose[X].SetRotation((FQuat::Slerp(FQuat::Identity,Delta,G*AddW[I])*Out.Pose[X].GetRotation()).GetNormalized());
   }
   return;
  }
  const float W=FMath::Clamp(A.Weight,0.f,1.f);
  FCSPose<FCompactPose> CS;CS.InitPose(Out.Pose);
  FCSPose<FCompactPose> CB;CB.InitPose(Clip);
  bool bLegs=Hips.IsValidToEvaluate(BC);
  for(int32 S=0;S<2;++S)bLegs=bLegs&&Up[S].IsValidToEvaluate(BC)&&Leg[S].IsValidToEvaluate(BC)&&Foot[S].IsValidToEvaluate(BC);
  if(bLegs)
  {
   const float L=W*FMath::Clamp(A.Legs,0.f,1.f);
   FVector FootAt[2],Bend[2];FQuat FootRot[2];
   for(int32 S=0;S<2;++S)
   {
    const FCompactPoseBoneIndex I0=Up[S].GetCompactPoseIndex(BC),I1=Leg[S].GetCompactPoseIndex(BC),I2=Foot[S].GetCompactPoseIndex(BC);
    const FTransform F=CS.GetComponentSpaceTransform(I2),FB=CB.GetComponentSpaceTransform(I2);
    FootAt[S]=FMath::Lerp(F.GetLocation(),FB.GetLocation(),L);FootRot[S]=FQuat::Slerp(F.GetRotation(),FB.GetRotation(),L).GetNormalized();
    // the way the knee bends: off the line from the hip to the foot, in the body and in the clip
    const FVector K0=CS.GetComponentSpaceTransform(I1).GetLocation()-(CS.GetComponentSpaceTransform(I0).GetLocation()+F.GetLocation())*.5f;
    const FVector K1=CB.GetComponentSpaceTransform(I1).GetLocation()-(CB.GetComponentSpaceTransform(I0).GetLocation()+FB.GetLocation())*.5f;
    Bend[S]=FMath::Lerp(K0.GetSafeNormal(),K1.GetSafeNormal(),L).GetSafeNormal();
    if(Bend[S].IsNearlyZero())Bend[S]=FVector(0,1,0);
   }
   const FCompactPoseBoneIndex IH=Hips.GetCompactPoseIndex(BC);
   FTransform H=CS.GetComponentSpaceTransform(IH);const FTransform HB=CB.GetComponentSpaceTransform(IH);
   const float PW=W*FMath::Clamp(FMath::Max(A.Pelvis,A.Legs),0.f,1.f);
   H.SetLocation(FMath::Lerp(H.GetLocation(),HB.GetLocation(),PW));H.SetRotation(FQuat::Slerp(H.GetRotation(),HB.GetRotation(),PW).GetNormalized());
   {TArray<FBoneTransform> One;One.Add(FBoneTransform(IH,H));CS.LocalBlendCSBoneTransforms(One,1.f);}
   for(int32 S=0;S<2;++S)
   {
    const FCompactPoseBoneIndex I0=Up[S].GetCompactPoseIndex(BC),I1=Leg[S].GetCompactPoseIndex(BC),I2=Foot[S].GetCompactPoseIndex(BC);
    FTransform A0=CS.GetComponentSpaceTransform(I0),B0=CS.GetComponentSpaceTransform(I1),E0=CS.GetComponentSpaceTransform(I2);
    AnimationCore::SolveTwoBoneIK(A0,B0,E0,(A0.GetLocation()+FootAt[S])*.5f+Bend[S]*60.f,FootAt[S],false,1.,1.);
    E0.SetRotation(FootRot[S]);
    TArray<FBoneTransform> T3;T3.Add(FBoneTransform(I0,A0));T3.Add(FBoneTransform(I1,B0));T3.Add(FBoneTransform(I2,E0));
    CS.LocalBlendCSBoneTransforms(T3,1.f);
   }
  }
  for(int32 I=0;I<NU;++I)if(Upper[I].IsValidToEvaluate(BC))
  {
   const FCompactPoseBoneIndex X=Upper[I].GetCompactPoseIndex(BC);
   FTransform T=CS.GetComponentSpaceTransform(X);
   T.SetRotation(FQuat::Slerp(T.GetRotation(),CB.GetComponentSpaceTransform(X).GetRotation(),W*UpperW[I]).GetNormalized());
   TArray<FBoneTransform> One;One.Add(FBoneTransform(X,T));CS.LocalBlendCSBoneTransforms(One,1.f);
  }
  FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS),Out.Pose);
 }
 virtual void GatherDebugData(FNodeDebugData& D) override{In.GatherDebugData(D);}
};

struct FDvorBlendProxy : FAnimInstanceProxy
{'''
s = sub(s, '''struct FDvorBlendProxy : FAnimInstanceProxy
{''', ACT_NODE)
s = sub(s, ''' FAnimNode_TwoWayBlend Final;   // stage 39: clip players <-> locomotion layer
 FDvorHandIKNode IK;''', ''' FAnimNode_TwoWayBlend Final;   // stage 39: clip players <-> locomotion layer
 FDvorActNode Act;              // stage 40: a recorded move over the body
 FDvorHandIKNode IK;''')
s = sub(s, '''Final.A.SetLinkNode(&Mix);Final.B.SetLinkNode(&Loco);Final.Alpha=0.f;IK.In.SetLinkNode(&Final);}''',
        '''Final.A.SetLinkNode(&Mix);Final.B.SetLinkNode(&Loco);Final.Alpha=0.f;Act.In.SetLinkNode(&Final);IK.In.SetLinkNode(&Act);}''')
s = sub(s, '''N.Add(&Loco);N.Add(&Final);N.Add(&IK);}''', '''N.Add(&Loco);N.Add(&Final);N.Add(&Act);N.Add(&IK);}''')
s = sub(s, '''  IK.ChaseLook=A->ChaseLook;IK.ChaseLookAlpha=A->ChaseLookAlpha;
''', '''  IK.ChaseLook=A->ChaseLook;IK.ChaseLookAlpha=A->ChaseLookAlpha;
  Act.Acts[0]=A->Acts[0];Act.Acts[1]=A->Acts[1];
''')
s = sub(s, '''A->LocoTrim=Loco.Trim;A->LocoLocks=Loco.Locks;A->LocoBreaks=Loco.Breaks;''', '''A->LocoTrim=Loco.Trim;A->LocoLocks=Loco.Locks;A->LocoBreaks=Loco.Breaks;A->LocoSprint=Loco.Sprint;''')
save('DvorBlendAnim.cpp', s)

# ---------------------------------------------------------------- DvorLoco.h / .cpp: the sprint loop
s = load('DvorLoco.h')
s = sub(s, '''	float WalkSpeed = 200.f, JogSpeed = 450.f;   // forward loops
''', '''	float WalkSpeed = 200.f, JogSpeed = 450.f;   // forward loops
	FDvorLocoClip Sprint;              // stage 40: a real sprint, straight ahead only (Quaternius)
	bool bSprint = false;
''')
save('DvorLoco.h', s)
s = load('DvorLoco.cpp')
s = sub(s, '''	S->bValid = S->Walk.Num() >= 4 && S->Jog.Num() >= 4;
''', '''	// stage 40: a real sprint for the charge, measured the same way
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
''')
s = sub(s, '''	for (int32 G = 0; G < 2; ++G)
		for (const FDvorLocoClip& C : (G ? S.Jog : S.Walk))
			Out += FString::Printf(TEXT(" %s%+.0f:%.0fcm/s,%dx%.2fs@%.2f"), G ? TEXT("J") : TEXT("W"), C.AngleDeg, C.Speed, C.Cycles, C.Period, C.Start);
''', '''	for (int32 G = 0; G < 2; ++G)
		for (const FDvorLocoClip& C : (G ? S.Jog : S.Walk))
			Out += FString::Printf(TEXT(" %s%+.0f:%.0fcm/s,%dx%.2fs@%.2f"), G ? TEXT("J") : TEXT("W"), C.AngleDeg, C.Speed, C.Cycles, C.Period, C.Start);
	if (S.bSprint) Out += FString::Printf(TEXT(" | sprint %.0fcm/s,%dx%.2fs@%.2f"), S.Sprint.Speed, S.Sprint.Cycles, S.Sprint.Period, S.Sprint.Start);
''')
save('DvorLoco.cpp', s)

# ---------------------------------------------------------------- DvorPedestrian: joint motors at the start of a death
s = load('DvorPedestrian.h')
s = sub(s, '''	void FreezeCorpse();
	void WakeCorpse();
''', '''	void FreezeCorpse();
	void WakeCorpse();
	/** Stage 40: for the first moments of a ragdoll the joints still try to follow the animation that plays on (the start of
	 *  a recorded death), then the body goes limp. Strength and damping of the joint motors; both fade to nothing. */
	void StartDeathMotors(float Seconds, float Spring, float Damping);
	bool IsMotorDeath() const { return MotorLen > 0.f; }
	/** The fastest any part of the falling body went (cm/s) and how high its pelvis lies over the floor it stood on. */
	float MaxFallSpeed = 0.f, DeathFloorZ = 0.f;
	float CorpseHipHeight() const;
''')
s = sub(s, '''	float StillT = 0.f;
''', '''	float StillT = 0.f;
	float MotorT = 0.f, MotorLen = 0.f, MotorSpring = 0.f, MotorDamp = 0.f;
	void StopDeathMotors();
''')
save('DvorPedestrian.h', s)
s = load('DvorPedestrian.cpp')
s = sub(s, '''#include "DvorPedestrian.h"
''', '''#include "DvorPedestrian.h"
#include "PhysicsEngine/ConstraintInstance.h"
''')
s = sub(s, '''	bDown = true; DownT = 0.f; LieA = 0.f; ++DownCount;
''', '''	bDown = true; DownT = 0.f; LieA = 0.f; ++DownCount;
	DeathFloorZ = GetActorLocation().Z - Capsule->GetUnscaledCapsuleHalfHeight(); MaxFallSpeed = 0.f;
''')
s = sub(s, '''	DownT += Dt;
	if (bPersistentCorpse && bRagdoll)
''', '''	DownT += Dt;
	if (MotorLen > 0.f)
	{
		// stage 40: the joints let go of the recorded death little by little
		MotorT += Dt;
		const float K = 1.f - MotorT / MotorLen;
		if (K <= 0.f) StopDeathMotors();
		else for (FConstraintInstance* CI : Body->Constraints) if (CI) CI->SetAngularDriveParams(MotorSpring * K * K, MotorDamp * K, 0.f);
	}
	if (bPersistentCorpse && bRagdoll)
''')
s = sub(s, '''		const float V = FMath::Sqrt(V2);
''', '''		const float V = FMath::Sqrt(V2);
		MaxFallSpeed = FMath::Max(MaxFallSpeed, V);
''')
s = sub(s, '''	if (bCorpseFrozen || !bDown) return;
	bCorpseFrozen = true; StillT = 0.f;
''', '''	if (bCorpseFrozen || !bDown) return;
	StopDeathMotors();
	bCorpseFrozen = true; StillT = 0.f;
''')
s = sub(s, '''void ADvorPedestrian::Recover()
{
	Body->bPauseAnims=false;
''', '''void ADvorPedestrian::Recover()
{
	StopDeathMotors();
	Body->bPauseAnims=false;
''')
s += '''
// ---------------------------------------------------------------- stage 40: a recorded death drives the joints for a moment
void ADvorPedestrian::StartDeathMotors(float Seconds, float Spring, float Damping)
{
	if (!bDown || !bRagdoll || bCorpseFrozen || Seconds <= 0.f || Spring <= 0.f) return;
	MotorT = 0.f; MotorLen = Seconds; MotorSpring = Spring; MotorDamp = Damping;
	Body->bPauseAnims = false;                    // the death clip plays on under the physics: its joint angles are the targets
	Body->bUpdateJointsFromAnimation = true;
	for (FConstraintInstance* CI : Body->Constraints) if (CI)
	{
		CI->SetAngularDriveMode(EAngularDriveMode::TwistAndSwing);
		CI->SetOrientationDriveTwistAndSwing(true, true);
		CI->SetAngularDriveParams(Spring, Damping, 0.f);
	}
}

void ADvorPedestrian::StopDeathMotors()
{
	if (MotorLen <= 0.f) return;
	MotorLen = 0.f;
	for (FConstraintInstance* CI : Body->Constraints) if (CI) CI->SetOrientationDriveTwistAndSwing(false, false);
	Body->bUpdateJointsFromAnimation = false;
	Body->bPauseAnims = true;
}

float ADvorPedestrian::CorpseHipHeight() const
{
	return Body && Body->GetBoneIndex(TEXT("Hips")) != INDEX_NONE ? float(Body->GetSocketLocation(TEXT("Hips")).Z) - DeathFloorZ : 0.f;
}
'''
save('DvorPedestrian.cpp', s)
print('core ok')
