#pragma once
#include "CoreMinimal.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundAttenuation.h"
#include "GameFramework/Actor.h"

/** Stage 37: small helpers for positional sounds without attenuation assets (falloff is set on the component). */
namespace DvorAudio
{
 inline USoundBase* Load(const FString& Name)
 {
  if(Name.IsEmpty())return nullptr;
  const FString Path=Name.Contains(TEXT("/"))?Name:FString::Printf(TEXT("/Game/Dvor2007/Audio/S37/%s.%s"),*Name,*Name);
  return LoadObject<USoundBase>(nullptr,*Path);
 }
 inline void SetFalloff(UAudioComponent* C,float Inner,float Fall)
 {
  if(!C)return;
  C->bAllowSpatialization=true;C->bOverrideAttenuation=true;
  FSoundAttenuationSettings& A=C->AttenuationOverrides;
  A.bAttenuate=true;A.bSpatialize=true;A.AttenuationShape=EAttenuationShape::Sphere;
  A.AttenuationShapeExtents=FVector(FMath::Max(1.f,Inner));A.FalloffDistance=FMath::Max(10.f,Fall);
  A.DistanceAlgorithm=EAttenuationDistanceModel::Linear;
 }
 /** A positional sound owned by an actor (kept alive, not auto-destroyed): loops and re-triggered one-shots. */
 inline UAudioComponent* Make(AActor* Owner,USoundBase* Sound,const FVector& At,float Volume,float Inner,float Fall,bool bPlay=true)
 {
  if(!Owner||!Owner->GetWorld())return nullptr;
  UAudioComponent* C=NewObject<UAudioComponent>(Owner);
  C->bAutoActivate=false;C->bAutoDestroy=false;C->bStopWhenOwnerDestroyed=true;
  if(Sound)C->SetSound(Sound);
  if(Fall>0.f)SetFalloff(C,Inner,Fall);else C->bAllowSpatialization=false;
  if(USceneComponent* Root=Owner->GetRootComponent())C->SetupAttachment(Root);
  C->SetUsingAbsoluteLocation(true);C->SetUsingAbsoluteRotation(true);
  C->RegisterComponent();C->SetWorldLocation(At);
  C->SetVolumeMultiplier(FMath::Max(.001f,Volume));
  if(bPlay&&Sound)C->Play();
  return C;
 }
}
