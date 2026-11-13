#pragma once
#include "CoreMinimal.h"
namespace DvorPropMotion {
inline FVector KnifeHand(float T) {
 const FVector Rest(28,16,-15),Windup(21,20,-10),Contact(56,3,-7);
 if(T<.20f)return FMath::Lerp(Rest,Windup,FMath::SmoothStep(0.f,.20f,T));
 if(T<.42f)return FMath::Lerp(Windup,Contact,FMath::SmoothStep(.20f,.42f,T));
 return FMath::Lerp(Contact,Rest,FMath::SmoothStep(.50f,.95f,T));
}
inline FRotator KnifeAngle(float T) {const float A=FMath::SmoothStep(.20f,.42f,T)*(1-FMath::SmoothStep(.50f,.95f,T));return FRotator(60-45*A,30-30*A,-20);}
}
