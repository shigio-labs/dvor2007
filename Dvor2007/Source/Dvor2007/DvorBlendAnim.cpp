#include "DvorBlendAnim.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNode_SequencePlayer.h"
#include "Animation/AnimSequence.h"
#include "AnimNodes/AnimNode_TwoWayBlend.h"
#include "Animation/BoneReference.h"
#include "BonePose.h"
#include "TwoBoneIK.h"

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
  if(Goals[0].Alpha<=0.f&&Goals[1].Alpha<=0.f&&LookAlpha<=0.f&&BendAlpha<=0.f&&FMath::Abs(FlinchDeg)<.05f)return;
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
  if(LookAlpha>0.f&&Neck.IsValidToEvaluate(BC)&&Head.IsValidToEvaluate(BC)&&Front.IsValidToEvaluate(BC))
  {
   const FCompactPoseBoneIndex NeckIndex=Neck.GetCompactPoseIndex(BC),HeadIndex=Head.GetCompactPoseIndex(BC),FrontIndex=Front.GetCompactPoseIndex(BC);
   const FTransform N=CS.GetComponentSpaceTransform(NeckIndex),H=CS.GetComponentSpaceTransform(HeadIndex);
   const FVector Face=(CS.GetComponentSpaceTransform(FrontIndex).GetLocation()-H.GetLocation()).GetSafeNormal(),To=(LookTarget-H.GetLocation()).GetSafeNormal();
   if(!Face.IsNearlyZero()&&!To.IsNearlyZero())
   {
    FVector Axis;float Angle;FQuat::FindBetweenNormals(Face,To).ToAxisAndAngle(Axis,Angle);Angle=FMath::Min(Angle,FMath::DegreesToRadians(LookLimitDegrees));
    const float NeckWeight=FMath::Clamp(LookNeckWeight,0.f,1.f);
    const FQuat QN(Axis,Angle*NeckWeight),QH(Axis,Angle*(1.f-NeckWeight));
    FTransform N2=N;N2.SetRotation((QN*N.GetRotation()).GetNormalized());
    FTransform H2=H;H2.SetLocation(N.GetLocation()+QN.RotateVector(H.GetLocation()-N.GetLocation()));H2.SetRotation((QH*QN*H.GetRotation()).GetNormalized());
    TArray<FBoneTransform> T;T.Add(FBoneTransform(NeckIndex,N2));T.Add(FBoneTransform(HeadIndex,H2));
    CS.LocalBlendCSBoneTransforms(T,FMath::Clamp(LookAlpha,0.f,1.f));Any=true;
   }
  }
  for(int32 S=0;S<2;++S)if(Bones[S][2].IsValidToEvaluate(BC))HandCS[S]=CS.GetComponentSpaceTransform(Bones[S][2].GetCompactPoseIndex(BC)).GetLocation();
  if(Any)FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(CS),Out.Pose);
 }
 virtual void GatherDebugData(FNodeDebugData& D) override{In.GatherDebugData(D);}
};

struct FDvorBlendProxy : FAnimInstanceProxy
{
 FAnimNode_SequencePlayer_Standalone Old,Now;
 FAnimNode_TwoWayBlend Mix;
 FDvorHandIKNode IK;
 int32 Seen=-1;float Elapsed=1.f,Duration=.18f;
 FDvorBlendProxy(UAnimInstance* I):FAnimInstanceProxy(I){Mix.A.SetLinkNode(&Old);Mix.B.SetLinkNode(&Now);Mix.Alpha=1.f;IK.In.SetLinkNode(&Mix);}
 virtual FAnimNode_Base* GetCustomRootNode() override{return &IK;}
 virtual void GetCustomNodes(TArray<FAnimNode_Base*>& N) override{N.Add(&Old);N.Add(&Now);N.Add(&Mix);N.Add(&IK);}
 virtual void PreUpdate(UAnimInstance* I,float Dt) override
 {
  FAnimInstanceProxy::PreUpdate(I,Dt);auto* A=Cast<UDvorBlendAnim>(I);if(!A)return;
  IK.Goals[0]=A->HandGoals[0];IK.Goals[1]=A->HandGoals[1];IK.LookTarget=A->LookTarget;IK.LookAlpha=A->LookAlpha;IK.BendForward=A->BendForward;IK.BendDegrees=A->BendDegrees;IK.BendAlpha=A->BendAlpha;IK.FlinchDir=A->FlinchDir;IK.FlinchDeg=A->FlinchDeg;A->HandCS[0]=IK.HandCS[0];A->HandCS[1]=IK.HandCS[1];
  IK.LookNeckWeight=A->LookNeckWeight;IK.LookLimitDegrees=A->LookLimitDegrees;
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
  }
  Now.SetLoopAnimation(A->Looping);Now.SetPlayRate(A->Speed);
  Elapsed+=Dt;float T=FMath::Clamp(Elapsed/Duration,0.f,1.f);Mix.Alpha=T*T*(3-2*T);
 }
};
UDvorBlendAnim::UDvorBlendAnim(){bUseMultiThreadedAnimationUpdate=false;}
void UDvorBlendAnim::PlayClip(UAnimSequence* Clip,bool Loop,float Rate,float Blend,bool Restart,float Start)
{if(!Clip)return;if(Requested!=Clip||Restart){Requested=Clip;++Serial;BlendSeconds=Blend;StartSeconds=Start;}Looping=Loop;Speed=Rate;}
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
