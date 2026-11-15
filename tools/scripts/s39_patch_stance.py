# Stage 39: what counts as a standing foot. In a walk the toe clears the ground by a centimetre or two while it swings,
# so "the toe is low" is not enough.
#  - the foot lock takes a toe only when it is low AND nearly still over the ground, and lets go when it starts to travel;
#  - the slide meter counts a foot only when toe AND ankle are both down (the foot lies flat), which does not depend on
#    the very speed it measures.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:80], s.count(old))
    return s.replace(old, new)


P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorBlendAnim.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, ''' float LowT[2]={0.f,0.f},LastDt=0.f,Trim=1.f,ToePlant=5.f;int32 Locks=0,Breaks=0;''',
        ''' float LowT[2]={0.f,0.f},LastDt=0.f,Trim=1.f,ToePlant=5.f,BodySpeed=0.f;int32 Locks=0,Breaks=0;
 FVector ToeWas[2]={FVector::ZeroVector,FVector::ZeroVector};bool bToeWas=false;''')
s = sub(s, '''  if(bFresh){bLock[0]=bLock[1]=false;Corr[0]=Corr[1]=FVector::ZeroVector;LowT[0]=LowT[1]=0.f;Trim=1.f;}''',
        '''  if(bFresh){bLock[0]=bLock[1]=false;Corr[0]=Corr[1]=FVector::ZeroVector;LowT[0]=LowT[1]=0.f;Trim=1.f;bToeWas=false;}''')
s = sub(s, '''  const float S=Vel.Size();
  if(bFresh){Phase=FMath::Frac(Sd*.6180339f);Move=S>20.f?1.f:0.f;}''', '''  const float S=Vel.Size();BodySpeed=S;
  if(bFresh){Phase=FMath::Frac(Sd*.6180339f);Move=S>20.f?1.f:0.f;}''')
a = s.index('     // a foot that has come down keeps its toe where it stands until it lifts; it lets go when the leg would be pulled too far')
b = s.index('     P+=Corr[S];')
s = s[:a] + '''     // A foot that has come down keeps its toe where it stands until it lifts. Down means low AND nearly still over
     // the ground (in a walk the toe skims a centimetre above it all through the swing); it lets go when the loop starts
     // to carry it on, when it rises, or when holding it would pull the leg too far.
     const FVector ToeP=CS.GetComponentSpaceTransform(Toe[S].GetCompactPoseIndex(BC)).GetLocation()+Shift;
     const FVector ToeW=ToWorld.TransformPosition(ToeP);
     const float Travel=bToeWas&&LastDt>1e-4f?float(FVector::Dist2D(ToeW,ToeWas[S]))/LastDt:1e6f;
     ToeWas[S]=ToeW;
     if(!bLock[S])
     {
      LowT[S]=ToeP.Z<ToePlant+2.5f&&Travel<FMath::Max(45.f,BodySpeed*.3f)?LowT[S]+LastDt:0.f;
      Corr[S]=FMath::VInterpTo(Corr[S],FVector::ZeroVector,LastDt,14.f);
      if(LowT[S]>.03f&&M>.9f){bLock[S]=true;++Locks;LockW[S]=ToWorld.TransformPosition(ToeP+Corr[S]);}
     }
     else
     {
      FVector Off=ToWorld.InverseTransformPosition(LockW[S])-ToeP;Off.Z=0.f;
      const bool bLift=ToeP.Z>ToePlant+4.f||M<.5f||Travel>FMath::Max(90.f,BodySpeed*.6f);
      if(bLift||Off.SizeSquared()>FMath::Square(22.f)){bLock[S]=false;LowT[S]=0.f;if(!bLift)++Breaks;}
      else{Corr[S]=Off;TrimErr+=Off.X*Dir.X+Off.Y*Dir.Y;++TrimN;}
     }
''' + s[b:]
s = sub(s, '''   Trim=TrimN>0?FMath::Clamp(Trim-TrimErr/TrimN*.03f*LastDt,.82f,1.18f):FMath::FInterpTo(Trim,1.f,LastDt,.5f);''',
        '''   Trim=TrimN>0?FMath::Clamp(Trim-TrimErr/TrimN*.03f*LastDt,.82f,1.18f):FMath::FInterpTo(Trim,1.f,LastDt,.5f);
   bToeWas=bToes;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorEnemy.h'
s = io.open(P, encoding='utf-8').read()
s = sub(s, ''' float DriveSpeed=0.f,DriveFace=0.f,ToeLow[2]={1e6f,1e6f},ToeLowT[2]={0.f,0.f},FloorPrev=0.f,MeterYaw=0.f,MeterSpeed=0.f,SteadyT=0.f;''',
        ''' float DriveSpeed=0.f,DriveFace=0.f,ToeLow[2]={1e6f,1e6f},AnkleLow[2]={1e6f,1e6f},ToeLowT[2]={0.f,0.f},FloorPrev=0.f,MeterYaw=0.f,MeterSpeed=0.f,SteadyT=0.f;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorEnemy.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, ''' // Foot-slide meter. A toe counts as standing once it has stayed for 0.06 s within 1.8 cm of the lowest height it reaches
 // (that height is slowly forgotten, so any clip set finds its own floor); what it then travels over the ground is slide.''',
        ''' // Foot-slide meter. A foot counts as standing once its toe AND its ankle have both stayed for 0.06 s close to the lowest
 // heights they reach - the foot lies flat (a toe alone is low all through the swing of a walk). Those heights are slowly
 // forgotten, so any clip set finds its own floor. What the toe then travels over the ground is slide.''')
s = sub(s, ''' static const FName Toes[2]={TEXT("LeftToeBase"),TEXT("RightToeBase")};''', ''' static const FName Toes[2]={TEXT("LeftToeBase"),TEXT("RightToeBase")},Ankles[2]={TEXT("LeftFoot"),TEXT("RightFoot")};''')
s = sub(s, '''  ToeLow[S]=FMath::Min(ToeLow[S]+Dt*3.f,Z);
  ToeLowT[S]=Z<ToeLow[S]+1.8f?ToeLowT[S]+Dt:0.f;''', '''  const float ZA=Body->GetSocketLocation(Ankles[S]).Z-Floor;
  ToeLow[S]=FMath::Min(ToeLow[S]+Dt*3.f,Z);AnkleLow[S]=FMath::Min(AnkleLow[S]+Dt*3.f,ZA);
  ToeLowT[S]=Z<ToeLow[S]+1.8f&&ZA<AnkleLow[S]+2.5f?ToeLowT[S]+Dt:0.f;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('stance patched')
