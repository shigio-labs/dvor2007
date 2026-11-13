#pragma once
#include "CoreMinimal.h"

// One clock drives presentation, active sweeps and recovery (seconds, camera-space centimetres).
namespace DvorMelee
{
 struct FTiming { float ActiveStart, Contact, ActiveEnd, Duration, Cost, Damage; };
 inline FTiming Timing(int32 Kind)
 {
  if(Kind==2)return {.26f,.34f,.40f,.80f,20.f,32.f};
  if(Kind==1)return {.25f,.33f,.39f,.80f,24.f,36.f};
  return {.13f,.19f,.24f,.50f,10.f,20.f};
 }
 inline float Ease(float X){ X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X); }
 inline FVector Tip(int32 Kind,int32 Combo,float T)
 {
  const FTiming A=Timing(Kind);
  const bool Left=Combo%2==1;
  const float Side=Left?-1.f:1.f;
  const FVector Guard(29,Side*15,-16);
  const FVector Chamber=Kind==2?FVector(35,18,-66):Guard+FVector(-8,Side*9,Kind==1?-3.f:1.f);
  const FVector Contact=Kind==2?FVector(104,17,-38):FVector(Kind==1?67:60,Side*3,-10);
  if(T<A.ActiveStart)return FMath::Lerp(Kind==2?FVector(9,18,-132):Guard,Chamber,Ease(T/A.ActiveStart));
  if(T<A.Contact)return FMath::Lerp(Chamber,Contact,Ease((T-A.ActiveStart)/(A.Contact-A.ActiveStart)));
  const float R=Ease((T-A.Contact)/(A.Duration-A.Contact));
  return FMath::Lerp(Contact,Kind==2?FVector(9,18,-132):Guard,R);
 }
 inline FVector Foot(bool Low,float T)
 {
  // Samples of the exported RightFoot bone, relative to the character's soles.
  const float Times[]={.26f,.30f,.34f,.40f};
  const FVector High[]={FVector(86.5,18.4,71.6),FVector(94.6,18.4,107.2),FVector(93.5,18.4,113.5),FVector(94.8,18.4,99.7)};
  const FVector Ground[]={FVector(71.9,18.4,36.4),FVector(87.2,18.4,50.1),FVector(87.2,18.4,50.1),FVector(80.2,18.4,42.7)};
  const FVector* P=Low?Ground:High;
  for(int I=0;I<3;++I)if(T<=Times[I+1])return FMath::Lerp(P[I],P[I+1],FMath::Clamp((T-Times[I])/(Times[I+1]-Times[I]),0.f,1.f));
  return P[3];
 }
}
