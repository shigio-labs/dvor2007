# Stage 39: foot lock. A foot that has come down keeps its toe at one place of the world until it lifts (leg IK); the pace
# of the loops follows the feet. The stride is scaled about the point under the body, not about the swaying pelvis.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:80], s.count(old))
    return s.replace(old, new)


P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorBlendAnim.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, ''' FVector2D Dir=FVector2D(0.f,1.f);bool bFresh=true;
 FBoneReference Hips=FBoneReference(TEXT("Hips"));''', ''' FVector2D Dir=FVector2D(0.f,1.f);bool bFresh=true;
 // foot lock: the toe of a standing foot is held at one place of the world (0 left, 1 right)
 bool bLock[2]={false,false};FVector LockW[2]={FVector::ZeroVector,FVector::ZeroVector},Corr[2]={FVector::ZeroVector,FVector::ZeroVector};
 float LowT[2]={0.f,0.f},LastDt=0.f,Trim=1.f;int32 Locks=0,Breaks=0;
 FBoneReference Toe[2]={FBoneReference(TEXT("LeftToeBase")),FBoneReference(TEXT("RightToeBase"))};
 FBoneReference Hips=FBoneReference(TEXT("Hips"));''')
s = sub(s, '''  for(int32 S=0;S<2;++S){Up[S].Initialize(B);Leg[S].Initialize(B);Foot[S].Initialize(B);Arm[S].Initialize(B);Fore[S].Initialize(B);Hand[S].Initialize(B);}''',
        '''  for(int32 S=0;S<2;++S){Up[S].Initialize(B);Leg[S].Initialize(B);Foot[S].Initialize(B);Toe[S].Initialize(B);Arm[S].Initialize(B);Fore[S].Initialize(B);Hand[S].Initialize(B);}''')
s = sub(s, '''  Dt=FMath::Min(Dt,.1f);Clock+=Dt;
  const FDvorLocoTraits& Tr=Set->Traits;''', '''  Dt=FMath::Min(Dt,.1f);Clock+=Dt;LastDt=Dt;
  if(bFresh){bLock[0]=bLock[1]=false;Corr[0]=Corr[1]=FVector::ZeroVector;LowT[0]=LowT[1]=0.f;Trim=1.f;}
  const FDvorLocoTraits& Tr=Set->Traits;''')
s = sub(s, '''  const float DP=Dt*F*Rate;''', '''  const float DP=Dt*F*Rate*Trim;''')
s = sub(s, '''  const bool bLegWork=bLegs&&(FMath::Abs(K-1.f)>.01f||Tr.HipDrop>.1f||FMath::Abs(Tr.Widen)>.1f||Tr.Sway>.1f||FMath::Abs(Tr.Bounce-1.f)>.01f
   ||FMath::Abs(RollDeg)>.1f||PitchDeg>.1f||FMath::Abs(GroundSm[0])>.1f||FMath::Abs(GroundSm[1])>.1f);
  if(!bLegWork&&LeanDeg<.1f&&Flail<.01f&&ReachA<.01f)return;''',
        '''  const bool bToes=Toe[0].IsValidToEvaluate(BC)&&Toe[1].IsValidToEvaluate(BC);
  const bool bLegWork=bLegs;''')
s = sub(s, '''   for(int32 S=0;S<2;++S)
   {
    const FTransform F=CS.GetComponentSpaceTransform(Foot[S].GetCompactPoseIndex(BC));FVector P=F.GetLocation();
    const float Along=(P.X-Hip0.X)*Dir.X+(P.Y-Hip0.Y)*Dir.Y;
    P.X+=Dir.X*Along*(K-1.f)+(S==0?1.f:-1.f)*Tr.Widen*M;P.Y+=Dir.Y*Along*(K-1.f);P.Z+=GroundSm[S];
    FootAt[S]=P;FootRot[S]=F.GetRotation();
   }''', '''   const FTransform& ToWorld=Out.AnimInstanceProxy->GetComponentTransform();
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
     // a foot that has come down keeps its toe where it stands until it lifts; it lets go when the leg would be pulled too far
     const FVector ToeP=CS.GetComponentSpaceTransform(Toe[S].GetCompactPoseIndex(BC)).GetLocation()+Shift;
     if(!bLock[S])
     {
      LowT[S]=ToeP.Z<Set->ToePlantZ+2.2f?LowT[S]+LastDt:0.f;
      Corr[S]=FMath::VInterpTo(Corr[S],FVector::ZeroVector,LastDt,14.f);
      if(LowT[S]>.03f&&M>.9f){bLock[S]=true;++Locks;LockW[S]=ToWorld.TransformPosition(ToeP+Corr[S]);}
     }
     else
     {
      FVector Off=ToWorld.InverseTransformPosition(LockW[S])-ToeP;Off.Z=0.f;
      const bool bLift=ToeP.Z>Set->ToePlantZ+3.6f||M<.5f;
      if(bLift||Off.SizeSquared()>FMath::Square(18.f)){bLock[S]=false;LowT[S]=0.f;if(!bLift)++Breaks;}
      else{Corr[S]=Off;TrimErr+=Off.X*Dir.X+Off.Y*Dir.Y;++TrimN;}
     }
     P+=Corr[S];
    }
    P.Z+=GroundSm[S];
    FootAt[S]=P;FootRot[S]=F.GetRotation();
   }
   // the pace follows the feet: when the loops carry a standing foot back faster than the ground passes, they slow a little
   Trim=TrimN>0?FMath::Clamp(Trim-TrimErr/TrimN*.015f*LastDt,.85f,1.15f):FMath::FInterpTo(Trim,1.f,LastDt,.5f);''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

# read back for the report
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''A->LocoPhase=Loco.Phase;A->LocoWeight=LocoAlpha;''', '''A->LocoPhase=Loco.Phase;A->LocoWeight=LocoAlpha;A->LocoTrim=Loco.Trim;A->LocoLocks=Loco.Locks;A->LocoBreaks=Loco.Breaks;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorBlendAnim.h'
s = io.open(P, encoding='utf-8').read()
s = sub(s, ''' float LocoRate=1.f,LocoStride=1.f,LocoGait=0.f,LocoMove=0.f,LocoNatural=0.f,LocoPhase=0.f,LocoWeight=0.f;''',
        ''' float LocoRate=1.f,LocoStride=1.f,LocoGait=0.f,LocoMove=0.f,LocoNatural=0.f,LocoPhase=0.f,LocoWeight=0.f;
 /** Foot lock: the pace trim that keeps the standing feet in place, how many times a foot was planted and how many times
  *  the lock had to let go because the leg would have been pulled too far. */
 float LocoTrim=1.f;int32 LocoLocks=0,LocoBreaks=0;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorDebug.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''gait=%.2f rate=%.2f stride=%.2f natural=%.0f layer=%.2f state=%s"),''', '''gait=%.2f rate=%.2f stride=%.2f natural=%.0f layer=%.2f trim=%.2f locks=%d breaks=%d state=%s"),''')
s = sub(s, '''A ? A->LocoNatural : 0.f, A ? A->LocoWeight : 0.f, *E->CombatState);''', '''A ? A->LocoNatural : 0.f, A ? A->LocoWeight : 0.f, A ? A->LocoTrim : 1.f, A ? A->LocoLocks : 0, A ? A->LocoBreaks : 0, *E->CombatState);''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('lock patched')
