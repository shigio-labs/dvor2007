#include "DvorBlendAnim.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNode_SequencePlayer.h"
#include "Animation/AnimSequence.h"
#include "AnimNodes/AnimNode_TwoWayBlend.h"
#include "Animation/BoneReference.h"
#include "BonePose.h"
#include "TwoBoneIK.h"
#include "AnimationRuntime.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AttributesRuntime.h"
#include "Animation/AnimCurveTypes.h"
#include "DvorLoco.h"

/** Root node: clip blend -> optional hand IK (component space) -> local pose. */
struct FDvorHandIKNode : FAnimNode_Base
{
 FPoseLink In;
 UDvorBlendAnim::FHandGoal Goals[2];
 FBoneReference Bones[2][3]={{FBoneReference(TEXT("LeftArm")),FBoneReference(TEXT("LeftForeArm")),FBoneReference(TEXT("LeftHand"))},
                             {FBoneReference(TEXT("RightArm")),FBoneReference(TEXT("RightForeArm")),FBoneReference(TEXT("RightHand"))}};
 FVector HandCS[2]={FVector::ZeroVector,FVector::ZeroVector};
 FVector LookTarget=FVector::ZeroVector;float LookAlpha=0.f;
 float LookNeckWeight=.4f,LookLimitDegrees=70.f;
 FVector ChaseLook=FVector::ZeroVector;float ChaseLookAlpha=0.f;   // stage 39: the head follows the prey unless a staged look is set
 FBoneReference Neck=FBoneReference(TEXT("neck")),Head=FBoneReference(TEXT("Head")),Front=FBoneReference(TEXT("headfront"));
 FVector BendForward=FVector::ZeroVector;float BendDegrees=0.f,BendAlpha=0.f;
 FBoneReference Spine[3]={FBoneReference(TEXT("Spine02")),FBoneReference(TEXT("Spine01")),FBoneReference(TEXT("Spine"))};
 FVector FlinchDir=FVector::ZeroVector;float FlinchDeg=0.f;
 TArray<FBoneReference> Severed;bool bSeveredDirty=false;
 // stage 37: single-bone turns (see UDvorBlendAnim::FBoneTurn)
 TArray<FBoneReference> TurnRefs;TArray<FVector> TurnAxis;TArray<float> TurnDeg;bool bTurnsDirty=false;
 virtual void Initialize_AnyThread(const FAnimationInitializeContext& C) override{In.Initialize(C);}
 virtual void CacheBones_AnyThread(const FAnimationCacheBonesContext& C) override
 {In.CacheBones(C);const FBoneContainer& B=C.AnimInstanceProxy->GetRequiredBones();for(auto& S:Bones)for(auto& R:S)R.Initialize(B);Neck.Initialize(B);Head.Initialize(B);Front.Initialize(B);for(auto& R:Spine)R.Initialize(B);bSeveredDirty=true;bTurnsDirty=true;}
 virtual void Update_AnyThread(const FAnimationUpdateContext& C) override{In.Update(C);}
 virtual void Evaluate_AnyThread(FPoseContext& Out) override
 {
  In.Evaluate(Out);
  if(Severed.Num()>0)
  {
   // stage 36: the joint of a severed part rests in its reference pose
   const FBoneContainer& B0=Out.Pose.GetBoneContainer();
   if(bSeveredDirty){for(auto& R:Severed)R.Initialize(B0);bSeveredDirty=false;}
   for(const auto& R:Severed)if(R.IsValidToEvaluate(B0)){const FCompactPoseBoneIndex I=R.GetCompactPoseIndex(B0);Out.Pose[I]=B0.GetRefPoseTransform(I);}
  }
  if(TurnRefs.Num()>0)
  {
   // stage 37: turn single bones about a component-space axis through their own joint; everything below follows
   const FBoneContainer& B1=Out.Pose.GetBoneContainer();
   if(bTurnsDirty){for(auto& R:TurnRefs)R.Initialize(B1);bTurnsDirty=false;}
   bool bAnyTurn=false;for(float Dg:TurnDeg)if(FMath::Abs(Dg)>.01f){bAnyTurn=true;break;}
   if(bAnyTurn)
   {
    FCSPose<FCompactPose> C2;C2.InitPose(Out.Pose);
    for(int32 K=0;K<TurnRefs.Num();++K)if(TurnRefs[K].IsValidToEvaluate(B1)&&FMath::Abs(TurnDeg[K])>.01f)
    {
     const FCompactPoseBoneIndex I=TurnRefs[K].GetCompactPoseIndex(B1);
     FTransform T=C2.GetComponentSpaceTransform(I);
     T.SetRotation((FQuat(TurnAxis[K],FMath::DegreesToRadians(TurnDeg[K]))*T.GetRotation()).GetNormalized());
     TArray<FBoneTransform> One;One.Add(FBoneTransform(I,T));C2.LocalBlendCSBoneTransforms(One,1.f);
    }
    FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(C2),Out.Pose);
   }
  }
  // stage 39: with no staged look the head may follow a chase target (a softer, narrower turn)
  const bool bChase=LookAlpha<=0.f&&ChaseLookAlpha>0.f;
  const FVector LookAt=bChase?ChaseLook:LookTarget;
  const float LookA=bChase?ChaseLookAlpha:LookAlpha,LookNeck=bChase?.5f:LookNeckWeight,LookLimit=bChase?55.f:LookLimitDegrees;
  if(Goals[0].Alpha<=0.f&&Goals[1].Alpha<=0.f&&LookA<=0.f&&BendAlpha<=0.f&&FMath::Abs(FlinchDeg)<.05f)return;
  const FBoneContainer& BC=Out.Pose.GetBoneContainer();
  FCSPose<FCompactPose> CS;CS.InitPose(Out.Pose);
  bool Any=false;
  if(BendAlpha>0.f&&!BendForward.IsNearlyZero())
  {
   // Bend the torso link by link (parents first); children follow, then the arms/head work on the bent body.
   const FVector Up=FVector::UpVector,Fwd=FVector(BendForward.X,BendForward.Y,0.f).GetSafeNormal();
   const FVector Axis=FVector::CrossProduct(Up,Fwd).GetSafeNormal();
   const float W[3]={.45f,.33f,.22f};
   if(!Axis.IsNearlyZero())for(int32 K=0;K<3;++K)if(Spine[K].IsValidToEvaluate(BC))
   {
    const FCompactPoseBoneIndex I=Spine[K].GetCompactPoseIndex(BC);
    FTransform T=CS.GetComponentSpaceTransform(I);
    T.SetRotation((FQuat(Axis,FMath::DegreesToRadians(BendDegrees*W[K]))*T.GetRotation()).GetNormalized());
    TArray<FBoneTransform> One;One.Add(FBoneTransform(I,T));CS.LocalBlendCSBoneTransforms(One,FMath::Clamp(BendAlpha,0.f,1.f));Any=true;
   }
  }
  if(FMath::Abs(FlinchDeg)>=.05f&&!FlinchDir.IsNearlyZero())
  {
   // Stage 35 flinch: parents first (Spine -> Spine01 -> Spine02 -> neck -> Head), the rotation accumulates up the chain.
   const FVector Fwd=FVector(FlinchDir.X,FlinchDir.Y,0.f).GetSafeNormal();
   const FVector Axis=FVector::CrossProduct(FVector::UpVector,Fwd).GetSafeNormal();
   const FBoneReference* Chain[5]={&Spine[2],&Spine[1],&Spine[0],&Neck,&Head};
   const float W[5]={.14f,.18f,.22f,.18f,.28f};
   if(!Axis.IsNearlyZero())for(int32 K=0;K<5;++K)if(Chain[K]->IsValidToEvaluate(BC))
   {
    const FCompactPoseBoneIndex I=Chain[K]->GetCompactPoseIndex(BC);
    FTransform T=CS.GetComponentSpaceTransform(I);
    T.SetRotation((FQuat(Axis,FMath::DegreesToRadians(FlinchDeg*W[K]))*T.GetRotation()).GetNormalized());
    TArray<FBoneTransform> One;One.Add(FBoneTransform(I,T));CS.LocalBlendCSBoneTransforms(One,1.f);Any=true;
   }
  }
  for(int32 S=0;S<2;++S)
  {
   const auto& G=Goals[S];if(G.Alpha<=0.f)continue;
   if(!Bones[S][0].IsValidToEvaluate(BC)||!Bones[S][1].IsValidToEvaluate(BC)||!Bones[S][2].IsValidToEvaluate(BC))continue;
   const FCompactPoseBoneIndex I0=Bones[S][0].GetCompactPoseIndex(BC),I1=Bones[S][1].GetCompactPoseIndex(BC),I2=Bones[S][2].GetCompactPoseIndex(BC);
   FTransform A=CS.GetComponentSpaceTransform(I0),B=CS.GetComponentSpaceTransform(I1),E=CS.GetComponentSpaceTransform(I2);
   FVector Pole=G.Pole;
   if(!G.bPole)
   {
    // Keep the clip's elbow direction: push the current elbow away from the shoulder-wrist line.
    const FVector Mid=(A.GetLocation()+E.GetLocation())*.5f;FVector Bend=B.GetLocation()-Mid;
    if(Bend.SizeSquared()<1.f)Bend=FVector(0,0,-1);
    Pole=B.GetLocation()+Bend.GetSafeNormal()*40.f;
   }
   const FQuat WristLocal=B.GetRotation().Inverse()*E.GetRotation();
   AnimationCore::SolveTwoBoneIK(A,B,E,Pole,G.Target,false,1.,1.);
   // Without an explicit hand rotation the wrist keeps the clip's angle relative to the forearm (no twisted mittens);
   // an aim direction then bends the wrist from the forearm line onto it (fingers down onto keys, palm flat on the counter).
   FQuat HandQ=(B.GetRotation()*WristLocal).GetNormalized();
   if(G.bAim&&!G.Aim.IsNearlyZero())
   {
    const FVector Fore=(E.GetLocation()-B.GetLocation()).GetSafeNormal();
    HandQ=(FQuat::FindBetweenNormals(Fore,G.Aim.GetSafeNormal())*HandQ).GetNormalized();
   }
   E.SetRotation(G.bRot?G.Rot:HandQ);
   TArray<FBoneTransform> T;T.Add(FBoneTransform(I0,A));T.Add(FBoneTransform(I1,B));T.Add(FBoneTransform(I2,E));
   CS.LocalBlendCSBoneTransforms(T,FMath::Clamp(G.Alpha,0.f,1.f));Any=true;
  }
  if(LookA>0.f&&Neck.IsValidToEvaluate(BC)&&Head.IsValidToEvaluate(BC)&&Front.IsValidToEvaluate(BC))
  {
   const FCompactPoseBoneIndex NeckIndex=Neck.GetCompactPoseIndex(BC),HeadIndex=Head.GetCompactPoseIndex(BC),FrontIndex=Front.GetCompactPoseIndex(BC);
   const FTransform N=CS.GetComponentSpaceTransform(NeckIndex),H=CS.GetComponentSpaceTransform(HeadIndex);
   const FVector Face=(CS.GetComponentSpaceTransform(FrontIndex).GetLocation()-H.GetLocation()).GetSafeNormal(),To=(LookAt-H.GetLocation()).GetSafeNormal();
   if(!Face.IsNearlyZero()&&!To.IsNearlyZero())
   {
    FVector Axis;float Angle;FQuat::FindBetweenNormals(Face,To).ToAxisAndAngle(Axis,Angle);Angle=FMath::Min(Angle,FMath::DegreesToRadians(LookLimit));
    const float NeckWeight=FMath::Clamp(LookNeck,0.f,1.f);
    const FQuat QN(Axis,Angle*NeckWeight),QH(Axis,Angle*(1.f-NeckWeight));
    FTransform N2=N;N2.SetRotation((QN*N.GetRotation()).GetNormalized());
    FTransform H2=H;H2.SetLocation(N.GetLocation()+QN.RotateVector(H.GetLocation()-N.GetLocation()));H2.SetRotation((QH*QN*H.GetRotation()).GetNormalized());
    TArray<FBoneTransform> T;T.Add(FBoneTransform(NeckIndex,N2));T.Add(FBoneTransform(HeadIndex,H2));
    CS.LocalBlendCSBoneTransforms(T,FMath::Clamp(LookA,0.f,1.f));Any=true;
   }
  }
  for(int32 S=0;S<2;++S)if(Bones[S][2].IsValidToEvaluate(BC))HandCS[S]=CS.GetComponentSpaceTransform(Bones[S][2].GetCompactPoseIndex(BC)).GetLocation();
  if(Any)FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS),Out.Pose);
 }
 virtual void GatherDebugData(FNodeDebugData& D) override{In.GatherDebugData(D);}
};

/** Stage 39 locomotion layer: the measured walk and run loops of the species (FDvorLoco), blended by direction and speed
 *  on one shared stride phase, then shaped in component space: the stride is made as long as the real speed needs, the
 *  pelvis leans, drops and sways the way the species carries itself, and the feet stay where the blend put them. */
struct FDvorLocoNode : FAnimNode_Base
{
 // set by the proxy on the game thread
 const FDvorLocoSet* Set=nullptr;const UAnimSequence* Idle=nullptr;
 FVector2D Vel=FVector2D::ZeroVector;float Tilt=0.f,Frenzy=0.f,ReachAlpha=0.f;FVector Reach=FVector::ZeroVector;float Ground[2]={0.f,0.f};int32 Seed=0;
 // state: slots 0..7 walk, 8..15 run, 16 the sprint (stage 40)
 enum{NC=17};
 float W[NC]={},T[NC]={};
 float Phase=0.f,IdleT=0.f,Move=0.f,Gait=0.f,Sprint=0.f,Rate=1.f,Stride=1.f,Natural=0.f,Clock=0.f,HipsMean=90.f,GroundSm[2]={0.f,0.f};
 FVector2D Dir=FVector2D(0.f,1.f);bool bFresh=true,bNoSprint=false;
 // foot lock: the toe of a standing foot is held at one place of the world (0 left, 1 right)
 bool bLock[2]={false,false};FVector LockW[2]={FVector::ZeroVector,FVector::ZeroVector},Corr[2]={FVector::ZeroVector,FVector::ZeroVector};
 float LowT[2]={0.f,0.f},LastDt=0.f,Trim=1.f,ToePlant=5.f,BodySpeed=0.f;int32 Locks=0,Breaks=0;
 FVector ToeWas[2]={FVector::ZeroVector,FVector::ZeroVector};bool bToeWas=false;
 FBoneReference Toe[2]={FBoneReference(TEXT("LeftToeBase")),FBoneReference(TEXT("RightToeBase"))};
 FBoneReference Hips=FBoneReference(TEXT("Hips"));
 FBoneReference Up[2]={FBoneReference(TEXT("LeftUpLeg")),FBoneReference(TEXT("RightUpLeg"))},Leg[2]={FBoneReference(TEXT("LeftLeg")),FBoneReference(TEXT("RightLeg"))},Foot[2]={FBoneReference(TEXT("LeftFoot")),FBoneReference(TEXT("RightFoot"))};
 FBoneReference Spine[3]={FBoneReference(TEXT("Spine02")),FBoneReference(TEXT("Spine01")),FBoneReference(TEXT("Spine"))};
 FBoneReference Arm[2]={FBoneReference(TEXT("LeftArm")),FBoneReference(TEXT("RightArm"))},Fore[2]={FBoneReference(TEXT("LeftForeArm")),FBoneReference(TEXT("RightForeArm"))},Hand[2]={FBoneReference(TEXT("LeftHand")),FBoneReference(TEXT("RightHand"))};
 const FDvorLocoClip* Clip(int32 I) const
 {
  if(I==16)return Set->bSprint?&Set->Sprint:nullptr;
  if(I<8)return Set->Walk.IsValidIndex(I)?&Set->Walk[I]:nullptr;
  return Set->Jog.IsValidIndex(I-8)?&Set->Jog[I-8]:nullptr;
 }
 /** The two loops whose own travel directions enclose Ang (the arrays are sorted by angle, -180..180). */
 static void Pair(const TArray<FDvorLocoClip>& A,float Ang,int32& I0,int32& I1,float& U)
 {
  const int32 N=A.Num();I0=N-1;
  for(int32 i=0;i<N;++i)if(A[i].AngleDeg<=Ang)I0=i;
  if(A[0].AngleDeg>Ang)I0=N-1;
  I1=(I0+1)%N;
  float Span=FMath::Fmod(A[I1].AngleDeg-A[I0].AngleDeg+360.f,360.f);if(Span<1.f)Span=360.f;
  U=FMath::Clamp(FMath::Fmod(Ang-A[I0].AngleDeg+360.f,360.f)/Span,0.f,1.f);
 }
 virtual void Initialize_AnyThread(const FAnimationInitializeContext& C) override{bFresh=true;}
 virtual void CacheBones_AnyThread(const FAnimationCacheBonesContext& C) override
 {
  const FBoneContainer& B=C.AnimInstanceProxy->GetRequiredBones();Hips.Initialize(B);
  for(int32 S=0;S<2;++S){Up[S].Initialize(B);Leg[S].Initialize(B);Foot[S].Initialize(B);Toe[S].Initialize(B);Arm[S].Initialize(B);Fore[S].Initialize(B);Hand[S].Initialize(B);}
  for(auto& R:Spine)R.Initialize(B);
 }
 virtual void Update_AnyThread(const FAnimationUpdateContext& C) override{Advance(C.GetDeltaTime());}
 void Advance(float Dt)
 {
  if(!Set||!Set->bValid||Set->Walk.Num()<2||Set->Jog.Num()<2)return;
  Dt=FMath::Min(Dt,.1f);Clock+=Dt;LastDt=Dt;
  if(bFresh){bLock[0]=bLock[1]=false;Corr[0]=Corr[1]=FVector::ZeroVector;LowT[0]=LowT[1]=0.f;Trim=1.f;bToeWas=false;}
  const FDvorLocoTraits& Tr=Set->Traits;
  const int32 Sd=FMath::Abs(Seed)%100000;
  const float S=Vel.Size();BodySpeed=S;
  if(bFresh){Phase=FMath::Frac(Sd*.6180339f);Move=S>20.f?1.f:0.f;}
  Move=FMath::FInterpConstantTo(Move,S>(Move>.5f?10.f:24.f)?1.f:0.f,Dt,1.f/.24f);
  if(S>6.f)Dir=Vel/S;   // keeps the last heading while it stops
  const float Ang=FMath::RadiansToDegrees(FMath::Atan2(Dir.X,Dir.Y));
  int32 WA,WB,JA,JB;float WU,JU;
  Pair(Set->Walk,Ang,WA,WB,WU);Pair(Set->Jog,Ang,JA,JB,JU);
  const float Sw=FMath::Lerp(Set->Walk[WA].Speed,Set->Walk[WB].Speed,WU),Sj=FMath::Lerp(Set->Jog[JA].Speed,Set->Jog[JB].Speed,JU);
  // the share of the run grows with the speed between the two loops, so the blend itself travels at about that speed
  float G=Sj>Sw+1.f?FMath::Clamp((S-Sw)/(Sj-Sw),0.f,1.f):0.f;
  G=FMath::Pow(G,Tr.GaitBias);
  // in a frenzy the body breaks into the run as soon as it is faster than its walk: shorter steps, but a run
  G=FMath::Max(G,FMath::Clamp((Frenzy-.4f)/.3f,0.f,1.f)*.92f*FMath::Clamp((S-Sw*1.05f)/(Sw*.22f),0.f,1.f));
  Gait=bFresh?G:FMath::FInterpTo(Gait,G,Dt,8.f);
  // stage 40: faster than its run and going straight ahead, the body breaks into a sprint
  float G2=0.f;
  if(Set->bSprint&&!bNoSprint&&Set->Sprint.Speed>Sj+20.f)G2=FMath::Clamp((S-Sj)/(Set->Sprint.Speed-Sj),0.f,1.f)*FMath::Clamp((Dir.Y-.75f)/.2f,0.f,1.f);
  Sprint=bFresh?G2:FMath::FInterpTo(Sprint,G2,Dt,6.f);
  const float Low=1.f-Sprint;
  float Target[NC]={};
  Target[WA]+=Low*(1.f-Gait)*(1.f-WU);Target[WB]+=Low*(1.f-Gait)*WU;Target[8+JA]+=Low*Gait*(1.f-JU);Target[8+JB]+=Low*Gait*JU;Target[16]=Sprint;
  float Sum=0.f;
  for(int32 i=0;i<NC;++i)
  {
   const FDvorLocoClip* C=Clip(i);if(!C){W[i]=0.f;continue;}
   const float Was=W[i];
   W[i]=bFresh?Target[i]:FMath::FInterpConstantTo(W[i],Target[i],Dt,1.f/.15f);
   if(Was<=0.f&&W[i]>0.f)
   {
    // joins in step with the others: the same stride phase, any of its own strides
    const int32 Pick=C->Cycles>1?(Sd*7+i*3)%C->Cycles:0;
    T[i]=FMath::Fmod(C->Start+(Phase+Pick)*C->Period,C->Length);
   }
   Sum+=W[i];
  }
  if(Sum<=KINDA_SMALL_NUMBER){bFresh=false;return;}
  float F=0.f,HM=0.f,TZ=0.f;FVector2D SV(0.f,0.f);
  for(int32 i=0;i<NC;++i)if(W[i]>0.f){W[i]/=Sum;const FDvorLocoClip* C=Clip(i);F+=W[i]/C->Period;SV+=C->Vel*(W[i]*C->Period);HM+=W[i]*C->HipsZ;TZ+=W[i]*C->ToeZ;}
  Natural=F*SV.Size();HipsMean=HM;ToePlant=TZ;
  // the speed still missing is split between the pace and the length of the stride: neither looks forced
  const float Total=Natural>1.f?S/Natural:1.f;
  float R,K;
  if(Total<1.f){R=FMath::Clamp(FMath::Sqrt(Total),.72f,1.f);K=FMath::Clamp(Total/R,.3f,1.f);}
  else{R=FMath::Clamp(Total,1.f,1.3f);K=FMath::Clamp(Total/R,1.f,1.18f);}
  const float Cad=Tr.Cadence*(1.f+float(((Sd*37)%13)-6)*.008f);
  R*=Cad;K=FMath::Clamp(K/Cad,.3f,1.25f);
  Rate=bFresh?R:FMath::FInterpTo(Rate,R,Dt,16.f);Stride=bFresh?K:FMath::FInterpTo(Stride,K,Dt,16.f);
  const float DP=Dt*F*Rate*Trim;
  Phase=FMath::Frac(Phase+DP);
  for(int32 i=0;i<NC;++i)if(W[i]>0.f){const FDvorLocoClip* C=Clip(i);T[i]=FMath::Fmod(T[i]+DP*C->Period,C->Length);}
  if(Idle)IdleT=FMath::Fmod(IdleT+Dt,FMath::Max(.1f,Idle->GetPlayLength()));
  for(int32 s=0;s<2;++s)GroundSm[s]=FMath::FInterpTo(GroundSm[s],Ground[s],Dt,12.f);
  bFresh=false;
 }
 virtual void Evaluate_AnyThread(FPoseContext& Out) override
 {
  if(!Set||!Set->bValid){Out.ResetToRefPose();return;}
  const FBoneContainer& BC=Out.Pose.GetBoneContainer();
  // up to four loops by weight, and the standing loop while it starts or stops
  int32 Idx[4]={0,0,0,0};float Wt[4]={0.f,0.f,0.f,0.f};int32 N=0;
  for(int32 i=0;i<NC;++i)if(W[i]>.01f&&Clip(i))
  {
   int32 At=N<4?N:3;if(N==4&&W[i]<=Wt[3])continue;
   while(At>0&&Wt[At-1]<W[i]){Idx[At]=Idx[At-1];Wt[At]=Wt[At-1];--At;}
   Idx[At]=i;Wt[At]=W[i];if(N<4)++N;
  }
  const float M=N>0?(Idle?Move:1.f):0.f;
  struct FSrc{const UAnimSequence* Seq;float Time,Weight;};
  TArray<FSrc,TInlineAllocator<5>> Src;
  float WS=0.f;for(int32 k=0;k<N;++k)WS+=Wt[k];
  if(M>.001f)for(int32 k=0;k<N;++k)Src.Add({Clip(Idx[k])->Seq,T[Idx[k]],M*Wt[k]/WS});
  if(M<.999f&&Idle)Src.Add({Idle,IdleT,1.f-(M>.001f?M:0.f)});
  if(Src.Num()==0){Out.ResetToRefPose();return;}
  if(Src.Num()==1)
  {
   FAnimationPoseData D(Out);
   Src[0].Seq->GetAnimationPose(D,FAnimExtractContext(double(Src[0].Time),true));
  }
  else
  {
   TArray<FCompactPose,TInlineAllocator<5>> Poses;TArray<FBlendedCurve,TInlineAllocator<5>> Curves;
   TArray<UE::Anim::FStackAttributeContainer,TInlineAllocator<5>> Attrs;TArray<float,TInlineAllocator<5>> Ws;
   Poses.AddZeroed(Src.Num());Curves.AddZeroed(Src.Num());Attrs.AddZeroed(Src.Num());
   for(int32 k=0;k<Src.Num();++k)
   {
    Poses[k].SetBoneContainer(&BC);Curves[k].InitFrom(Out.Curve);
    FAnimationPoseData D(Poses[k],Curves[k],Attrs[k]);
    Src[k].Seq->GetAnimationPose(D,FAnimExtractContext(double(Src[k].Time),true));
    Ws.Add(Src[k].Weight);
   }
   FAnimationPoseData OutD(Out);
   FAnimationRuntime::BlendPosesTogether(Poses,Curves,Attrs,Ws,OutD);
  }
  if(M>.01f)Shape(Out,M);
 }
 void Shape(FPoseContext& Out,float M)
 {
  const FBoneContainer& BC=Out.Pose.GetBoneContainer();
  const FDvorLocoTraits& Tr=Set->Traits;
  const float K=FMath::Lerp(1.f,Stride,M),Ph=2.f*PI*Phase,Ahead=FMath::Max(0.f,Dir.Y);
  // the sprint loop leans by itself: the added lean fades as it takes over
  const float RollDeg=Tilt+Tr.Roll*FMath::Sin(Ph)*M,PitchDeg=Frenzy*3.f*Gait*M*Ahead*(1.f-.8f*Sprint);
  const float LeanDeg=(Tr.Lean*(.35f+.65f*Gait)+Frenzy*5.f*Gait)*M*Ahead*(1.f-.8f*Sprint);
  const float Flail=Tr.Flail*(.3f+.7f*Frenzy)*Gait*M,ReachA=FMath::Clamp(ReachAlpha*Tr.Reach,0.f,1.f);
  bool bLegs=Hips.IsValidToEvaluate(BC);
  for(int32 S=0;S<2;++S)bLegs=bLegs&&Up[S].IsValidToEvaluate(BC)&&Leg[S].IsValidToEvaluate(BC)&&Foot[S].IsValidToEvaluate(BC);
  const bool bToes=Toe[0].IsValidToEvaluate(BC)&&Toe[1].IsValidToEvaluate(BC);
  const bool bLegWork=bLegs;
  FCSPose<FCompactPose> CS;CS.InitPose(Out.Pose);
  if(bLegWork)
  {
   const FCompactPoseBoneIndex IH=Hips.GetCompactPoseIndex(BC);
   FTransform H=CS.GetComponentSpaceTransform(IH);const FVector Hip0=H.GetLocation();
   // where each foot goes: the blended place, the step shortened or lengthened along the way it travels
   FVector FootAt[2];FQuat FootRot[2];
   const FTransform& ToWorld=Out.AnimInstanceProxy->GetComponentTransform();
   float TrimErr=0.f;int32 TrimN=0;
   for(int32 S=0;S<2;++S)
   {
    const FTransform F=CS.GetComponentSpaceTransform(Foot[S].GetCompactPoseIndex(BC));FVector P=F.GetLocation();
    // the step is made shorter or longer along the way it travels, about the point under the body
    const float Along=P.X*Dir.X+P.Y*Dir.Y;
    const FVector Shift(Dir.X*Along*(K-1.f)+(S==0?1.f:-1.f)*Tr.Widen*M,Dir.Y*Along*(K-1.f),0.f);
    P+=Shift;
    if(bToes)
    {
     // A foot that has come down keeps its toe where it stands until it lifts. Down means low AND nearly still over
     // the ground (in a walk the toe skims a centimetre above it all through the swing); it lets go when the loop starts
     // to carry it on, when it rises, or when holding it would pull the leg too far.
     const FVector ToeP=CS.GetComponentSpaceTransform(Toe[S].GetCompactPoseIndex(BC)).GetLocation()+Shift;
     const FVector ToeW=ToWorld.TransformPosition(ToeP);
     const float Travel=bToeWas&&LastDt>1e-4f?float(FVector::Dist2D(ToeW,ToeWas[S]))/LastDt:1e6f;
     ToeWas[S]=ToeW;
     if(!bLock[S])
     {
      LowT[S]=ToeP.Z<ToePlant+2.5f&&Travel<FMath::Max(45.f,BodySpeed*.4f)?LowT[S]+LastDt:0.f;
      Corr[S]=FMath::VInterpTo(Corr[S],FVector::ZeroVector,LastDt,14.f);
      if(LowT[S]>.03f&&M>.9f){bLock[S]=true;++Locks;LockW[S]=ToWorld.TransformPosition(ToeP+Corr[S]);}
     }
     else
     {
      FVector Off=ToWorld.InverseTransformPosition(LockW[S])-ToeP;Off.Z=0.f;
      const bool bLift=ToeP.Z>ToePlant+4.f||M<.5f||Travel>FMath::Max(90.f,BodySpeed*.7f);
      if(bLift||Off.SizeSquared()>FMath::Square(22.f)){bLock[S]=false;LowT[S]=0.f;if(!bLift)++Breaks;}
      else{Corr[S]=Off;TrimErr+=Off.X*Dir.X+Off.Y*Dir.Y;++TrimN;}
     }
     P+=Corr[S];
    }
    P.Z+=GroundSm[S];
    FootAt[S]=P;FootRot[S]=F.GetRotation();
   }
   // the pace follows the feet: when the loops carry a standing foot back faster than the ground passes, they slow a little
   Trim=TrimN>0?FMath::Clamp(Trim-TrimErr/TrimN*.03f*LastDt,.82f,1.18f):FMath::FInterpTo(Trim,1.f,LastDt,.5f);
   bToeWas=bToes;
   // the pelvis: lower, springier, over the standing foot, leaning about the point on the ground under it
   const FVector Pivot(Hip0.X,Hip0.Y,0.f);
   const FQuat Q=FQuat(FVector(0,1,0),FMath::DegreesToRadians(RollDeg))*FQuat(FVector(1,0,0),FMath::DegreesToRadians(-PitchDeg));
   const FVector Off(Tr.Sway*FMath::Sin(Ph)*M,0.f,(-Tr.HipDrop+(Hip0.Z-HipsMean)*(Tr.Bounce-1.f))*M+FMath::Min3(GroundSm[0],GroundSm[1],0.f));
   H.SetLocation(Pivot+Q.RotateVector(Hip0-Pivot)+Off);H.SetRotation((Q*H.GetRotation()).GetNormalized());
   {TArray<FBoneTransform> One;One.Add(FBoneTransform(IH,H));CS.LocalBlendCSBoneTransforms(One,1.f);}
   for(int32 S=0;S<2;++S)
   {
    const FCompactPoseBoneIndex I0=Up[S].GetCompactPoseIndex(BC),I1=Leg[S].GetCompactPoseIndex(BC),I2=Foot[S].GetCompactPoseIndex(BC);
    FTransform A=CS.GetComponentSpaceTransform(I0),B=CS.GetComponentSpaceTransform(I1),E=CS.GetComponentSpaceTransform(I2);
    // the knee keeps the way it bends in the loop
    const FVector Mid=(A.GetLocation()+E.GetLocation())*.5f;FVector Bend=B.GetLocation()-Mid;
    if(Bend.SizeSquared()<1.f)Bend=FVector(0,1,0);
    AnimationCore::SolveTwoBoneIK(A,B,E,B.GetLocation()+Bend.GetSafeNormal()*40.f,FootAt[S],false,1.,1.);
    E.SetRotation(FootRot[S]);
    TArray<FBoneTransform> L;L.Add(FBoneTransform(I0,A));L.Add(FBoneTransform(I1,B));L.Add(FBoneTransform(I2,E));
    CS.LocalBlendCSBoneTransforms(L,1.f);
   }
  }
  if(LeanDeg>=.1f)
  {
   // the back leans into the run, link by link
   const FVector Axis=FVector::CrossProduct(FVector::UpVector,FVector(Dir.X,Dir.Y,0.f)).GetSafeNormal();
   const float Wg[3]={.4f,.33f,.27f};
   if(!Axis.IsNearlyZero())for(int32 I=0;I<3;++I)if(Spine[I].IsValidToEvaluate(BC))
   {
    const FCompactPoseBoneIndex X=Spine[I].GetCompactPoseIndex(BC);
    FTransform Tm=CS.GetComponentSpaceTransform(X);
    Tm.SetRotation((FQuat(Axis,FMath::DegreesToRadians(LeanDeg*Wg[I]))*Tm.GetRotation()).GetNormalized());
    TArray<FBoneTransform> One;One.Add(FBoneTransform(X,Tm));CS.LocalBlendCSBoneTransforms(One,1.f);
   }
  }
  const int32 Sd=FMath::Abs(Seed)%1000;
  for(int32 S=0;S<2;++S)
  {
   if(!Arm[S].IsValidToEvaluate(BC)||!Fore[S].IsValidToEvaluate(BC)||!Hand[S].IsValidToEvaluate(BC))continue;
   const FCompactPoseBoneIndex I0=Arm[S].GetCompactPoseIndex(BC),I1=Fore[S].GetCompactPoseIndex(BC),I2=Hand[S].GetCompactPoseIndex(BC);
   if(Flail>=.01f)
   {
    // loose arms of a body that only wants to get there: each shoulder wanders on its own slow waves
    const float A1=Flail*16.f*FMath::Sin(Clock*(5.1f+S*.9f)+Sd*1.7f+S*2.1f),A2=Flail*12.f*FMath::Sin(Clock*(3.3f+S*.7f)+Sd*.9f)*(S==0?1.f:-1.f);
    FTransform Tm=CS.GetComponentSpaceTransform(I0);
    Tm.SetRotation((FQuat(FVector(1,0,0),FMath::DegreesToRadians(A1))*FQuat(FVector(0,1,0),FMath::DegreesToRadians(A2))*Tm.GetRotation()).GetNormalized());
    TArray<FBoneTransform> One;One.Add(FBoneTransform(I0,Tm));CS.LocalBlendCSBoneTransforms(One,1.f);
   }
   if(ReachA>=.01f)
   {
    // close to the prey the hands go for it
    FTransform A=CS.GetComponentSpaceTransform(I0),B=CS.GetComponentSpaceTransform(I1),E=CS.GetComponentSpaceTransform(I2);
    const FVector Side(S==0?1.f:-1.f,0.f,0.f);
    FVector To=Reach+Side*9.f-A.GetLocation();const float D=To.Size();
    if(D>1.f)
    {
     const FVector Goal=A.GetLocation()+To/D*FMath::Min(D,Set->ArmLength*.92f);
     const FQuat Wrist=B.GetRotation().Inverse()*E.GetRotation();
     AnimationCore::SolveTwoBoneIK(A,B,E,B.GetLocation()+Side*25.f-FVector(0,0,30.f),Goal,false,1.,1.);
     E.SetRotation((B.GetRotation()*Wrist).GetNormalized());
     TArray<FBoneTransform> L;L.Add(FBoneTransform(I0,A));L.Add(FBoneTransform(I1,B));L.Add(FBoneTransform(I2,E));
     CS.LocalBlendCSBoneTransforms(L,ReachA);
    }
   }
  }
  FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS),Out.Pose);
 }
 virtual void GatherDebugData(FNodeDebugData& D) override{}
};

/** Stage 40 action layer: a recorded move over the body (UDvorBlendAnim::FAct). A strike is laid on in mesh space: the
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
    Out.Pose[X].SetRotation((FQuat::Slerp(FQuat::Identity,Delta,G*.4f)*Out.Pose[X].GetRotation()).GetNormalized());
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
   const float Bend=FMath::Clamp(A.Lean,0.f,1.f);
   FQuat Want=CB.GetComponentSpaceTransform(X).GetRotation();
   if(I>=5&&Bend<.999f)
   {
    // with a straighter back the arms keep what they do against the chest, not against the ground
    const FQuat Rel=(CS.GetComponentSpaceTransform(BC.GetParentBoneIndex(X)).GetRotation()*Clip[X].GetRotation()).GetNormalized();
    Want=FQuat::Slerp(Rel,Want,Bend);
   }
   // the first five are the back, the neck and the head: a move may take only a share of their bend
   T.SetRotation(FQuat::Slerp(T.GetRotation(),Want,W*UpperW[I]*(I<5?Bend:1.f)).GetNormalized());
   TArray<FBoneTransform> One;One.Add(FBoneTransform(X,T));CS.LocalBlendCSBoneTransforms(One,1.f);
  }
  FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS),Out.Pose);
 }
 virtual void GatherDebugData(FNodeDebugData& D) override{In.GatherDebugData(D);}
};

struct FDvorBlendProxy : FAnimInstanceProxy
{
 FAnimNode_SequencePlayer_Standalone Old,Now;
 FAnimNode_TwoWayBlend Mix;
 FDvorLocoNode Loco;
 FAnimNode_TwoWayBlend Final;   // stage 39: clip players <-> locomotion layer
 FDvorActNode Act;              // stage 40: a recorded move over the body
 FDvorHandIKNode IK;
 int32 Seen=-1;float Elapsed=1.f,Duration=.18f,LocoAlpha=0.f;
 FDvorBlendProxy(UAnimInstance* I):FAnimInstanceProxy(I)
 {Mix.A.SetLinkNode(&Old);Mix.B.SetLinkNode(&Now);Mix.Alpha=1.f;Final.A.SetLinkNode(&Mix);Final.B.SetLinkNode(&Loco);Final.Alpha=0.f;Act.In.SetLinkNode(&Final);IK.In.SetLinkNode(&Act);}
 virtual FAnimNode_Base* GetCustomRootNode() override{return &IK;}
 virtual void GetCustomNodes(TArray<FAnimNode_Base*>& N) override{N.Add(&Old);N.Add(&Now);N.Add(&Mix);N.Add(&Loco);N.Add(&Final);N.Add(&Act);N.Add(&IK);}
 virtual void PreUpdate(UAnimInstance* I,float Dt) override
 {
  FAnimInstanceProxy::PreUpdate(I,Dt);auto* A=Cast<UDvorBlendAnim>(I);if(!A)return;
  IK.Goals[0]=A->HandGoals[0];IK.Goals[1]=A->HandGoals[1];IK.LookTarget=A->LookTarget;IK.LookAlpha=A->LookAlpha;IK.BendForward=A->BendForward;IK.BendDegrees=A->BendDegrees;IK.BendAlpha=A->BendAlpha;IK.FlinchDir=A->FlinchDir;IK.FlinchDeg=A->FlinchDeg;A->HandCS[0]=IK.HandCS[0];A->HandCS[1]=IK.HandCS[1];
  IK.LookNeckWeight=A->LookNeckWeight;IK.LookLimitDegrees=A->LookLimitDegrees;
  IK.ChaseLook=A->ChaseLook;IK.ChaseLookAlpha=A->ChaseLookAlpha;
  Act.Acts[0]=A->Acts[0];Act.Acts[1]=A->Acts[1];
  {
   // stage 39: the locomotion layer fades in over the clip players while the owner drives it, and out when a clip is asked for
   Loco.Set=A->LocoSet;Loco.Idle=A->LocoIdle;Loco.Vel=A->LocoVel;Loco.Tilt=A->LocoTilt;Loco.Frenzy=A->LocoFrenzy;
   Loco.ReachAlpha=A->LocoReachAlpha;Loco.Reach=A->LocoReach;Loco.Ground[0]=A->LocoGround[0];Loco.Ground[1]=A->LocoGround[1];Loco.Seed=A->LocoSeed;Loco.bNoSprint=A->bLocoNoSprint;
   const float Want=A->bLoco&&A->LocoSet?1.f:0.f;
   if(Want>0.f&&LocoAlpha<=0.f)Loco.bFresh=true;   // comes in on the speed of this moment, not on the weights it left with
   LocoAlpha=FMath::FInterpConstantTo(LocoAlpha,Want,Dt,1.f/FMath::Max(.05f,Want>0.f?A->LocoBlend:A->BlendSeconds));
   Final.Alpha=LocoAlpha*LocoAlpha*(3.f-2.f*LocoAlpha);
   A->LocoRate=Loco.Rate;A->LocoStride=Loco.Stride;A->LocoGait=Loco.Gait;A->LocoMove=Loco.Move;A->LocoNatural=Loco.Natural;A->LocoPhase=Loco.Phase;A->LocoWeight=LocoAlpha;A->LocoTrim=Loco.Trim;A->LocoLocks=Loco.Locks;A->LocoBreaks=Loco.Breaks;A->LocoSprint=Loco.Sprint;
  }
  {
   // stage 37: bone turns; the references are rebuilt only when the list of bones changes
   bool bSame=IK.TurnRefs.Num()==A->Turns.Num();
   for(int32 K=0;bSame&&K<A->Turns.Num();++K)bSame=IK.TurnRefs[K].BoneName==A->Turns[K].Bone;
   if(!bSame){IK.TurnRefs.Reset();for(const auto& T:A->Turns)IK.TurnRefs.Add(FBoneReference(T.Bone));IK.bTurnsDirty=true;}
   IK.TurnAxis.SetNum(A->Turns.Num());IK.TurnDeg.SetNum(A->Turns.Num());
   for(int32 K=0;K<A->Turns.Num();++K){IK.TurnAxis[K]=A->Turns[K].Axis.GetSafeNormal();IK.TurnDeg[K]=A->Turns[K].Deg;}
  }
  if(!A->Requested)return;
  if(Seen!=A->Serial){
   Old.SetSequence(Now.GetSequence()?Now.GetSequence():A->Requested.Get());Old.SetLoopAnimation(Now.IsLooping());Old.SetPlayRate(Now.GetPlayRate());Old.SetAccumulatedTime(Now.GetAccumulatedTime());
   Now.SetSequence(A->Requested);Now.SetAccumulatedTime(A->StartSeconds);Elapsed=Seen<0?1.f:0.f;Duration=FMath::Max(.05f,A->BlendSeconds);Seen=A->Serial;
   // out of the locomotion layer the new clip is met by that layer's own fade, not through the clip that stood here before it
   if(LocoAlpha>.5f)Elapsed=Duration;
  }
  Now.SetLoopAnimation(A->Looping);Now.SetPlayRate(A->Speed);
  Elapsed+=Dt;float T=FMath::Clamp(Elapsed/Duration,0.f,1.f);Mix.Alpha=T*T*(3-2*T);
 }
};
UDvorBlendAnim::UDvorBlendAnim(){bUseMultiThreadedAnimationUpdate=false;}
void UDvorBlendAnim::PlayClip(UAnimSequence* Clip,bool Loop,float Rate,float Blend,bool Restart,float Start)
{if(!Clip)return;bLoco=false;if(Requested!=Clip||Restart){Requested=Clip;++Serial;BlendSeconds=Blend;StartSeconds=Start;}Looping=Loop;Speed=Rate;}
void UDvorBlendAnim::SetLocomotion(const FDvorLocoSet* Set,UAnimSequence* Idle,int32 Seed)
{LocoSet=Set&&Set->bValid?Set:nullptr;LocoIdle=Idle;LocoSeed=Seed;if(!LocoSet)bLoco=false;}
void UDvorBlendAnim::SetHandGoal(int32 Side,const FVector& Target,float Alpha,const FVector* Pole,const FQuat* Rot,const FVector* Aim)
{
 if(Side<0||Side>1)return;FHandGoal& G=HandGoals[Side];
 G.Target=Target;G.Alpha=Alpha;G.bPole=Pole!=nullptr;if(Pole)G.Pole=*Pole;G.bRot=Rot!=nullptr;if(Rot)G.Rot=*Rot;
 G.bAim=Aim!=nullptr;if(Aim)G.Aim=*Aim;
}
void UDvorBlendAnim::AddSeveredBone(FName Bone)
{
 FDvorBlendProxy& P=GetProxyOnGameThread<FDvorBlendProxy>();
 for(const auto& R:P.IK.Severed)if(R.BoneName==Bone)return;
 P.IK.Severed.Add(FBoneReference(Bone));P.IK.bSeveredDirty=true;
}
FAnimInstanceProxy* UDvorBlendAnim::CreateAnimInstanceProxy(){return new FDvorBlendProxy(this);}
void UDvorBlendAnim::DestroyAnimInstanceProxy(FAnimInstanceProxy* P){delete P;}
