# Stage 41, one-off: puts the visual swing layer into DvorMeleeKit.cpp (run once; refuses when it is already there).
#   python D:\dvor2007_work\scripts\s41_patch_kit.py
import io

p = 'E:/dvor2007/Dvor2007/Source/Dvor2007/DvorMeleeKit.cpp'
s = io.open(p, encoding='utf-8').read()
assert 'DvorHeroMovesData.h' not in s, 'already patched'
n0 = len(s)


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:80], s.count(a))
    s = s.replace(a, b)


# 1. include + cvar
rep('#include "DvorHands.h"\n#include "HAL/IConsoleManager.h"\n',
    '#include "DvorHands.h"\n#include "DvorHeroMovesData.h"\n#include "HAL/IConsoleManager.h"\n')
rep('static TAutoConsoleVariable<FString> CVarKitRest(',
    'static TAutoConsoleVariable<int32> CVarKitVis(TEXT("dvor.kit.vis"), 1, TEXT("Stage 41: 1 = a swing is shown by the keys laid out for the eye (DvorHeroMovesData.h), 0 = by the old keyed path. The hits are the same either way."));\n'
    'static TAutoConsoleVariable<FString> CVarKitRest(')

# 2. BuildMoves end
rep(' for(auto& M:Moves)M.Len=M.Keys.Num()?M.Keys.Last().T:0.f;\n}\n',
    ' for(auto& M:Moves)M.Len=M.Keys.Num()?M.Keys.Last().T:0.f;\n BuildVis();\n}\n')

# 3. new functions before Give
anchor = 'void UDvorMeleeKit::Give(EDvorKitWeapon W,bool bEquip)'
new = """// ---------- stage 41: the picture of a swing ----------
void UDvorMeleeKit::BuildVis()
{
 Vis.Reset();Vis.SetNum(MoveCount);
 for(const FDvorVisKeyData& K:GDvorVisKeys)
 {
  if(K.Move<0||K.Move>=MoveCount)continue;
  const FRotationMatrix M(FRotator(K.Pitch,K.Yaw,K.Roll));
  Vis[K.Move].Add({K.T,FVector(K.X,K.Y,K.Z),M.GetUnitAxis(EAxis::X),M.GetUnitAxis(EAxis::Z)});
 }
 // every picture ends in the rest pose of its weapon and (but the blow that starts raised) begins in it; the pose can be
 // overridden for review (dvor.kit.rest), so it is taken from RestPose, not from the table
 for(int32 Id=0;Id<MoveCount;++Id)
 {
  auto& K=Vis[Id];if(K.Num()<2)continue;
  FVector L;FRotator R;RestPose(Id==KnifeSlash||Id==KnifeStab?EDvorKitWeapon::Knife:EDvorKitWeapon::ChairLeg,L,R);
  const FRotationMatrix M(R);
  const FVisKey Rest{0.f,L,M.GetUnitAxis(EAxis::X),M.GetUnitAxis(EAxis::Z)};
  const float End=K.Last().T;K.Last()=Rest;K.Last().T=End;
  if(Id!=LegHeavy){K[0]=Rest;}
 }
}

void UDvorMeleeKit::StartVis(int32 Id)
{
 if(CVarKitVis.GetValueOnGameThread()<=0||!Vis.IsValidIndex(Id)||Vis[Id].Num()<2)return;   // no picture for this move: TickVis lets the old path show
 const bool Have=!ShowL.IsNearlyZero();
 const FRotationMatrix M(Have?ShowR:CurR);
 VisStartL=Have?ShowL:CurL;VisStartV=ShowV.GetClampedToMaxSize(400.f);
 VisStartX=M.GetUnitAxis(EAxis::X);VisStartZ=M.GetUnitAxis(EAxis::Z);
 VisId=Id;VisT=0.f;ShowFade=1.f;++VisMoves;
}

bool UDvorMeleeKit::SampleVis(int32 Id,float T,FVector& L,FQuat& Q) const
{
 if(!Vis.IsValidIndex(Id)||Vis[Id].Num()<2)return false;
 const auto& K=Vis[Id];const int32 N=K.Num();
 const float Tc=FMath::Clamp(T,K[0].T,K[N-1].T);
 int32 I=0;while(I<N-2&&Tc>K[I+1].T)++I;
 const float Dt=FMath::Max(1e-4f,K[I+1].T-K[I].T),U=(Tc-K[I].T)/Dt;
 const float U2=U*U,U3=U2*U,H00=2.f*U3-3.f*U2+1.f,H10=U3-2.f*U2+U,H01=-2.f*U3+3.f*U2,H11=U3-U2;
 // Hermite through the keys with tangents that know the time between keys (no jump of speed at a key, no stop of the
 // turn at every key as the old path had); the first key is the pose and the speed the hand really has
 auto Herm=[&](auto&& F,const FVector& V0)->FVector
 {
  auto Tan=[&](int32 J)->FVector{return J<=0?V0:(J>=N-1?FVector::ZeroVector:(F(J+1)-F(J-1))/FMath::Max(1e-4f,K[J+1].T-K[J-1].T));};
  return H00*F(I)+H10*Dt*Tan(I)+H01*F(I+1)+H11*Dt*Tan(I+1);
 };
 L=Herm([&](int32 J)->FVector{return J==0?VisStartL:K[J].L;},VisStartV);
 const FVector Xv=Herm([&](int32 J)->FVector{return J==0?VisStartX:K[J].X;},FVector::ZeroVector).GetSafeNormal();
 FVector Zv=Herm([&](int32 J)->FVector{return J==0?VisStartZ:K[J].Z;},FVector::ZeroVector);
 Zv=(Zv-Xv*(Zv|Xv)).GetSafeNormal();
 if(Xv.IsNearlyZero()||Zv.IsNearlyZero())return false;
 Q=FRotationMatrix::MakeFromXZ(Xv,Zv).ToQuat();
 return true;
}

void UDvorMeleeKit::TickVis(float Dt)
{
 const FVector PrevShow=ShowL;
 FVector TL=CurL;FQuat TQ=CurR.Quaternion();          // what is shown without a picture: the kit's own pose
 if(VisId>=0)
 {
  // the picture gives way at once to anything that is not its own swing: a held wind-up, the guard, the takedown,
  // a move that has no picture (the shove) - with a short blend from where the weapon was
  const bool Drop=CVarKitVis.GetValueOnGameThread()<=0||FinT>=0.f||!IsArmed()||bCharging||GuardW>.2f||(MoveT>=0.f&&MoveId!=VisId);
  if(Drop){VisId=-1;FadeL=ShowL;FadeQ=ShowR.Quaternion();ShowFade=0.f;}
  else
  {
   VisT+=Dt;
   FVector VL;FQuat VQ;
   if(SampleVis(VisId,VisT,VL,VQ)){TL=VL;TQ=VQ;}
   if(VisT>=Vis[VisId].Last().T)VisId=-1;
  }
 }
 if(ShowFade<1.f)
 {
  ShowFade=FMath::Min(1.f,ShowFade+Dt/.09f);const float W=KitSmooth(ShowFade);
  TL=FMath::Lerp(FadeL,TL,W);TQ=FQuat::Slerp(FadeQ,TQ,W);
 }
 ShowL=TL;ShowR=TQ.Rotator();
 ShowV=Dt>1e-4f?(ShowL-PrevShow)/Dt:FVector::ZeroVector;
}

void UDvorMeleeKit::MeasureSwing(float Dt)
{
 if(MeasId<0||!Pivot)return;
 const auto& M=Moves[MeasId];
 const bool bOver=Dt<0.f||(MoveT<0.f&&VisId<0)||(MoveT>=0.f&&MoveId!=MeasId);
 if(!bOver)
 {
  const FTransform P=Pivot->GetRelativeTransform();
  const FVector A=P.TransformPosition(FVector(Weapon==EDvorKitWeapon::Knife?-6.f:-9.f,0.f,0.f)),B=P.TransformPosition(FVector(M.Reach,0.f,0.f)),Mid=(A+B)*.5f;
  // the frame at 90 degrees, 16:9: |y| <= x and |z| <= 0.5625 x
  if(Mid.X<5.f||FMath::Abs(Mid.Y)>Mid.X||FMath::Abs(Mid.Z)>.5625f*Mid.X)MeasOut+=Dt;
  if(MeasT>=M.From&&MeasT<=M.To)
  {
   // the part of the weapon inside the frame, as a share of the frame's width
   auto S=[](const FVector& V){const float X=FMath::Max(float(V.X),5.f);return FVector2D(V.Y/X,V.Z/X);};
   const FVector2D A2=S(A),B2=S(B),D2=B2-A2;float T0=0.f,T1=1.f;bool bIn=true;
   const float Pp[4]={-float(D2.X),float(D2.X),-float(D2.Y),float(D2.Y)},Qq[4]={float(A2.X)+1.f,1.f-float(A2.X),float(A2.Y)+.5625f,.5625f-float(A2.Y)};
   for(int32 I=0;I<4&&bIn;++I)
   {
    if(FMath::Abs(Pp[I])<1e-6f){if(Qq[I]<0.f)bIn=false;continue;}
    const float R=Qq[I]/Pp[I];
    if(Pp[I]<0.f)T0=FMath::Max(T0,R);else T1=FMath::Min(T1,R);
    if(T0>T1)bIn=false;
   }
   MeasSeen+=(bIn?float(D2.Size())*(T1-T0)*.5f:0.f)*Dt;MeasSeenT+=Dt;
  }
  MeasT+=Dt;
  return;
 }
 LastSwingOut=MeasOut;LastSwingSeen=MeasSeenT>0.f?MeasSeen/MeasSeenT:0.f;
 UE_LOG(LogTemp,Display,TEXT("DVOR_KITVIS swing=%d vis=%d out=%.3f seen=%.3f len=%.2f"),MeasId,CVarKitVis.GetValueOnGameThread(),LastSwingOut,LastSwingSeen,MeasT);
 MeasId=-1;
}

"""
rep(anchor, new + anchor)

# 4. StartMove: the picture and the measure start with the move
rep(' MoveId=Id;MoveT=0;MoveCleaved=0;MoveHit.Reset();bPrevTip=false;++Swings;Buffered=-1;\n const auto& M=Moves[Id];\n',
    ' if(MeasId>=0)MeasureSwing(-1.f);   // stage 41, a chained swing: the measure of the one before ends here\n'
    ' MoveId=Id;MoveT=0;MoveCleaved=0;MoveHit.Reset();bPrevTip=false;++Swings;Buffered=-1;\n const auto& M=Moves[Id];\n'
    ' StartVis(Id);\n'
    ' if(M.From>=0.f){MeasId=Id;MeasT=0.f;MeasOut=0.f;MeasSeen=0.f;MeasSeenT=0.f;}\n')

# 5. TickKit
rep('bWasInactive=true;return;}\n', 'bWasInactive=true;VisId=-1;ShowFade=1.f;ShowL=FVector::ZeroVector;MeasId=-1;return;}\n')
rep(' CurL=BaseL;CurR=BaseR;\n TickSprings(Dt);\n ApplyVisual();\n}\n',
    ' CurL=BaseL;CurR=BaseR;\n TickVis(Dt);\n TickSprings(Dt);\n ApplyVisual();\n MeasureSwing(Dt);\n}\n')

# 6. ApplyVisual
rep(' const FVector L=CurL+Add;const FRotator R=(FQuat(AddR)*FQuat(CurR)).Rotator();\n',
    ' const FVector L=ShowL+Add;const FRotator R=(FQuat(AddR)*FQuat(ShowR)).Rotator();   // stage 41: the picture (TickVis), not the pose the hits are tested on\n')

# 7. SetCinematicGrip
rep(' CurL=Location;CurR=Rotation;EquipT=1.f;MoveT=-1.f;MoveId=-1;Buffered=-1;bCharging=false;bPrevTip=false;\n',
    ' CurL=Location;CurR=Rotation;EquipT=1.f;MoveT=-1.f;MoveId=-1;Buffered=-1;bCharging=false;bPrevTip=false;\n'
    ' ShowL=Location;ShowR=Rotation;ShowV=FVector::ZeroVector;VisId=-1;ShowFade=1.f;MeasId=-1;\n')

# 8. Equip
rep(' Weapon=W;MoveT=-1;MoveId=-1;bCharging=false;Buffered=-1;EquipT=0;ComboStep=0;bPrevTip=false;\n',
    ' Weapon=W;MoveT=-1;MoveId=-1;bCharging=false;Buffered=-1;EquipT=0;ComboStep=0;bPrevTip=false;\n'
    ' VisId=-1;ShowFade=1.f;MeasId=-1;   // stage 41: the picture of a swing does not carry over to the other weapon\n')

# 9. the free hand answers the swing
rep('  LPos+=FVector(0,Sway.X*.3f,-Sway.Y*.2f);LRot=FQuat::Identity;\n',
    '  LPos+=FVector(0,Sway.X*.3f,-Sway.Y*.2f);LRot=FQuat::Identity;\n'
    '  if(CVarKitVis.GetValueOnGameThread()>0&&!ShowL.IsNearlyZero())\n'
    '  {\n'
    '   // stage 41: the free hand answers the swing - comes up a little as a guard while the weapon is wound up on its own\n'
    '   // side, is drawn back, out and down while the weapon crosses over to its side\n'
    '   FVector RL;FRotator RR;RestPose(Weapon,RL,RR);\n'
    '   const float Dy=float(ShowL.Y-RL.Y),Over=FMath::Clamp(-Dy/38.f,0.f,1.f),Up=FMath::Clamp(Dy/12.f,0.f,1.f);\n'
    '   LPos+=FVector(-4.f,-7.f,-5.f)*KitSmooth(Over)+FVector(3.f,1.5f,3.f)*KitSmooth(Up);\n'
    '  }\n')
io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('ok', n0, '->', len(s))
