#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DvorOpening.generated.h"

class ADvorCharacter;
class UAudioComponent;
class UPointLightComponent;

/**
 * Stage 37 «Тяжёлое пробуждение»: the first minute of the game, first person with the hero's own body in the frame.
 * Dark screen (a TV mumbles behind the wall, the phone buzzes on the nightstand) -> the eyes open slowly and blurred ->
 * he lies and looks around (heavy, lagging look), shuts the phone up with the left hand -> sits up on the edge of the bed
 * -> rubs the face with both hands -> stands up. Then the control comes back gradually (slow legs, lagging look, sway).
 * The player drives every step with E (hold: the ring on the key cap fills), nothing is skipped by a single tap.
 * The body is the hero's own mesh posed by turning single bones (UDvorBlendAnim::Turns); the arms are the first-person
 * arms (UDvorHandsComponent story pose), the arms and the head of the body are hidden while the sequence runs.
 */
UCLASS(ClassGroup=(Dvor))
class DVOR2007_API UDvorOpening : public UActorComponent
{
 GENERATED_BODY()
public:
 UDvorOpening();
 enum EPhase : uint8 { Off=0, Dark, Eyes, Lying, Phone, SitUp, Sitting, Rub, Ready, StandUp, Groggy, Done, PhaseCount };
 /** Starts the sequence at the bed (WakeEye / WakeYaw: the tagged wake point at the pillow, looking at the feet). */
 bool Begin(const FVector& WakeEye,float WakeYaw);
 /** Driven by the character every frame while Running(). */
 void TickOpening(float Dt);
 /** The sequence owns the camera, the body and the hands (the character counts as lying). */
 bool Owns() const { return Phase>=Dark&&Phase<=StandUp; }
 bool Running() const { return Phase!=Off&&Phase!=Done; }
 uint8 Phase=Off;
 float PhaseT=0.f,Clock=0.f;
 // presentation, read by the HUD
 float EyeOpen=1.f,Blur=0.f,HeadRush=0.f;
 int32 PromptKey=-1,PromptIcon=-1;
 float PromptRing=-1.f;
 // gradual return of control after standing up
 float SpeedMul() const;
 float LookMul() const;
 float SwayDeg() const;
 // metrics for the automation
 float PhaseAt[PhaseCount];
 float BodyInView=0.f,HandsInView=0.f,WakeSeconds=0.f,MaxBlur=0.f;
 int32 PhoneHandled=0,Holds=0;
 bool IsPhoneBuzzing() const { return bBuzz; }
private:
 struct FBody { FVector Hip=FVector::ZeroVector; float Yaw=0.f,Lean=0.f,Thigh=0.f,Shin=0.f; };
 struct FHand { FVector Pos=FVector::ZeroVector; FQuat Q=FQuat::Identity; float Curl=.25f; };
 ADvorCharacter* Ch() const;
 void SetPhase(uint8 P);
 void ReadRig();
 void PoseBody(const FBody& B);
 FVector BodyPoint(const FVector& CS) const { return MeshOrigin+MeshQ.RotateVector(CS); }
 FVector BodyDir(const FVector& CS) const { return MeshQ.RotateVector(CS); }
 /** The eye of the sequence: the body's eye point, lifted off the chest line while the head lies on the pillow. */
 FVector BodyEye() const { return BodyPoint(EyeCS)+BodyDir(FVector(0,1,0))*HeadLift; }
 float HeadLift=0.f;
 void SetView(const FVector& Eye,const FRotator& Base,float Dt);
 void ReadLook(float Dt,float Weight,float YawLim,float PitchUp,float PitchDown);
 bool Hold(float Dt,float Seconds,int32 Key,int32 Icon,bool bAlsoW=false);
 FHand MakeHand(bool bRight,const FVector& PalmWorld,const FVector& FingersWorld,const FVector& PalmNormalWorld,float Curl) const;
 FHand MakeHandCam(bool bRight,const FVector& WristCam,const FVector& FingersCam,const FVector& PalmNormalCam,float Curl) const;
 static FHand Mix(const FHand& A,const FHand& B,float W);
 void RestHandsLying(FHand& R,FHand& L) const;
 void RestHandsSitting(FHand& R,FHand& L) const;
 void ApplyHands(const FHand& R,const FHand& L,float Weight);
 void ApplyFocus(float Dt);
 void TickPhoneProp(float Dt);
 void PhoneOff(bool bByHand);
 void Play2D(const TCHAR* Name,float Volume=1.f,float Pitch=1.f);
 void Finish();

 // rig (component space of the body mesh: +Y forward, +X left, +Z up)
 FVector HipCS=FVector(0,0,92),EyeCS=FVector(0,9,152),ShoulderCS=FVector(17,0,146);
 float ThighLen=45.f,KneeZ=50.f,SitThigh=64.f;
 bool bRig=false;
 // places
 FVector LieHip=FVector::ZeroVector,SitHip=FVector::ZeroVector,StandLoc=FVector::ZeroVector;
 float LieYaw=90.f,SitYaw=0.f,FloorZ=680.f;
 // state
 FQuat MeshQ=FQuat::Identity;FVector MeshOrigin=FVector::ZeroVector;
 FRotator LookRaw=FRotator::ZeroRotator,LookSm=FRotator::ZeroRotator,ViewRot=FRotator::ZeroRotator;
 FVector ViewEye=FVector::ZeroVector;
 float HoldT=0.f,BlinkT=-1.f,NextBlink=5.f,BuzzClock=0.f,PhoneLight=0.f,RushT=0.f;
 bool bBuzz=false,bPhoneDone=false,bBonesHidden=false,bDof=false,bPhoneFound=false,bSelfPaced=true;
 uint32 Cues=0;
 bool Cue(int32 Bit,float At){if(PhaseT>=At&&!(Cues&(1u<<Bit))){Cues|=1u<<Bit;return true;}return false;}
 TWeakObjectPtr<AActor> PhoneActor;
 FVector PhoneBase=FVector::ZeroVector;FRotator PhoneRot=FRotator::ZeroRotator;
 UPROPERTY(Transient) TObjectPtr<UAudioComponent> BuzzAudio;
 UPROPERTY(Transient) TObjectPtr<UPointLightComponent> PhoneGlow;
};
