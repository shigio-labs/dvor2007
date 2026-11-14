#include "DvorOpening.h"
#include "DvorCharacter.h"
#include "DvorPrologue.h"
#include "DvorHands.h"
#include "DvorBlendAnim.h"
#include "DvorAudio.h"
#include "DvorHudAtlas.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/SkeletalMesh.h"
#include "ReferenceSkeleton.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
 inline float OpSm(float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X);}
 inline float OpSeg(float T,float A,float B){return OpSm((T-A)/FMath::Max(.001f,B-A));}
 inline float OpBump(float T,float A,float B){if(T<=A||T>=B)return 0.f;return FMath::Sin(PI*(T-A)/(B-A));}
 // eased curve through (time, value) keys
 float OpCurve(float T,std::initializer_list<FVector2D> Keys)
 {
  const FVector2D* Prev=nullptr;
  for(const FVector2D& K:Keys)
  {
   if(T<=K.X)return Prev?FMath::Lerp(float(Prev->Y),float(K.Y),OpSm((T-Prev->X)/FMath::Max(.001,K.X-Prev->X))):float(K.Y);
   Prev=&K;
  }
  return Prev?float(Prev->Y):0.f;
 }
 constexpr float OpPillow=13.f;   // the pillow holds the head this much over the line of the chest
 // sitting: nearly upright and staring down between the knees - with this body (short thighs, long shins) the knees are
 // right under the eyes of a hunched man, so only a steep look down keeps his own legs and hands in the frame
 constexpr float OpSitLean=8.f,OpSitPitch=-60.f,OpReadyPitch=-52.f,OpSitUpSeconds=3.8f,OpRubSeconds=3.4f,OpStandSeconds=2.8f,OpGroggySeconds=11.f;
 const TCHAR* const OpHiddenBones[]={TEXT("Head"),TEXT("LeftArm"),TEXT("RightArm")};
}

UDvorOpening::UDvorOpening()
{
 PrimaryComponentTick.bCanEverTick=false;
 for(float& T:PhaseAt)T=-1.f;
}
ADvorCharacter* UDvorOpening::Ch() const {return Cast<ADvorCharacter>(GetOwner());}

void UDvorOpening::SetPhase(uint8 P)
{
 Phase=P;PhaseT=0.f;Cues=0;HoldT=0.f;
 if(P<PhaseCount)PhaseAt[P]=Clock;
 UE_LOG(LogTemp,Display,TEXT("DVOR_OPENING phase=%d at=%.2f"),int32(P),Clock);
}

void UDvorOpening::ReadRig()
{
 ADvorCharacter* C=Ch();USkeletalMeshComponent* M=C?C->GetMesh():nullptr;
 const USkeletalMesh* Asset=M?M->GetSkeletalMeshAsset():nullptr;if(!Asset)return;
 const FReferenceSkeleton& RS=Asset->GetRefSkeleton();
 auto CS=[&RS](const TCHAR* Bone,FVector& Out)->bool
 {
  int32 I=RS.FindBoneIndex(FName(Bone));if(I<0)return false;
  FTransform T=FTransform::Identity;
  for(;I>=0;I=RS.GetParentIndex(I))T=T*RS.GetRefBonePose()[I];
  Out=T.GetLocation();return true;
 };
 FVector HipL,HipR,KneeL,Top,Sh;
 if(CS(TEXT("LeftUpLeg"),HipL)&&CS(TEXT("RightUpLeg"),HipR)&&CS(TEXT("LeftLeg"),KneeL))
 {
  HipCS=(HipL+HipR)*.5f;HipCS.X=0.f;ThighLen=FMath::Max(20.f,float(FVector::Dist(HipL,KneeL)));KneeZ=KneeL.Z;bRig=true;
  if(HipL.X<HipR.X)UE_LOG(LogTemp,Warning,TEXT("DVOR_OPENING the body's left side is on -X: hand rests are mirrored"));
 }
 if(CS(TEXT("head_end"),Top))EyeCS=FVector(0.f,9.f,Top.Z*.854f);   // the game camera rides at 152 of 178 cm
 if(CS(TEXT("LeftArm"),Sh))ShoulderCS=FVector(FMath::Abs(Sh.X),Sh.Y,Sh.Z);
 UE_LOG(LogTemp,Display,TEXT("DVOR_OPENING rig hip=%s thigh=%.1f knee_z=%.1f eye=%s shoulder=%s"),*HipCS.ToString(),ThighLen,KneeZ,*EyeCS.ToString(),*ShoulderCS.ToString());
}

bool UDvorOpening::Begin(const FVector& WakeEye,float WakeYaw)
{
 ADvorCharacter* C=Ch();if(!C||!C->Camera)return false;
 ReadRig();if(!bRig)return false;
 LieYaw=WakeYaw;SitYaw=WakeYaw-90.f;
 const FVector F=FRotator(0.f,LieYaw,0.f).Vector(),Side=FRotator(0.f,SitYaw,0.f).Vector();
 // the wake point is the old lying eye: 166 cm from the feet, 90 cm over the floor
 FloorZ=WakeEye.Z-90.f;
 LieHip=WakeEye+F*(166.f-HipCS.Z)+FVector(0.f,0.f,-10.f);
 SitHip=LieHip+Side*24.f+F*6.f;SitHip.Z=FloorZ+67.f;
 StandLoc=SitHip+Side*62.f;StandLoc.Z=FloorZ+C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.f;
 SitThigh=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp((float(SitHip.Z)-FloorZ-KneeZ)/ThighLen,.1f,.95f)));
 C->SetActorLocation(StandLoc,false,nullptr,ETeleportType::TeleportPhysics);
 C->SetActorRotation(FRotator(0.f,SitYaw,0.f));
 USkeletalMeshComponent* M=C->GetMesh();
 M->SetOwnerNoSee(false);M->SetVisibility(true);
 for(const TCHAR* B:OpHiddenBones)M->HideBoneByName(FName(B),EPhysBodyOp::PBO_None);
 bBonesHidden=true;
 if(C->Hands)C->Hands->Interrupt(TEXT("opening"));
 for(float& T:PhaseAt)T=-1.f;
 // a player who presses nothing is carried on after a while; automation drives every step itself
 {FString Auto;bSelfPaced=!FParse::Value(FCommandLine::Get(),TEXT("DvorAuto="),Auto);}
 Clock=0.f;EyeOpen=0.f;Blur=1.f;HeadRush=0.f;bBuzz=false;bPhoneDone=false;
 SetPhase(Dark);
 FBody Lie;Lie.Hip=LieHip;Lie.Yaw=LieYaw;Lie.Lean=-90.f;Lie.Thigh=90.f;Lie.Shin=90.f;
 PoseBody(Lie);HeadLift=OpPillow;
 ViewRot=FRotator(56.f,LieYaw,0.f);ViewEye=BodyEye();
 C->Camera->SetWorldLocationAndRotation(ViewEye,ViewRot);
 ApplyFocus(0.f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_OPENING begin lie_hip=%s sit_hip=%s stand=%s sit_thigh=%.1f"),*LieHip.ToString(),*SitHip.ToString(),*StandLoc.ToString(),SitThigh);
 return true;
}

void UDvorOpening::PoseBody(const FBody& B)
{
 ADvorCharacter* C=Ch();USkeletalMeshComponent* M=C?C->GetMesh():nullptr;if(!M)return;
 // facing first, then the lean about the body's own side axis (forward lean takes the head toward +Y of the mesh)
 MeshQ=FRotator(0.f,B.Yaw-90.f,0.f).Quaternion()*FQuat(FVector(1,0,0),FMath::DegreesToRadians(-B.Lean));
 MeshOrigin=B.Hip-MeshQ.RotateVector(HipCS);
 M->SetWorldLocationAndRotation(MeshOrigin,MeshQ);
 if(UDvorBlendAnim* A=Cast<UDvorBlendAnim>(M->GetAnimInstance()))
 {
  // world angles (0 = the leg hangs down, 90 = level, forward) -> turns about the side axis in the leaned body
  const float Th=B.Thigh+B.Lean,Sh=B.Shin-B.Thigh;
  const FVector Ax(1,0,0);
  TArray<UDvorBlendAnim::FBoneTurn> T;
  T.Add({TEXT("LeftUpLeg"),Ax,Th});T.Add({TEXT("RightUpLeg"),Ax,Th});
  T.Add({TEXT("LeftLeg"),Ax,Sh});T.Add({TEXT("RightLeg"),Ax,Sh});
  A->SetTurns(T);
 }
}

void UDvorOpening::ReadLook(float Dt,float Weight,float YawLim,float PitchUp,float PitchDown)
{
 ADvorCharacter* C=Ch();APlayerController* PC=C?Cast<APlayerController>(C->GetController()):nullptr;if(!PC)return;
 // the mouse goes into the control rotation as usual; take what arrived this frame and start from zero again
 const FRotator CR=PC->GetControlRotation();
 const float DY=FRotator::NormalizeAxis(CR.Yaw),DP=FRotator::NormalizeAxis(CR.Pitch);
 PC->SetControlRotation(FRotator::ZeroRotator);
 // a heavy head: half of the travel is lost, the rest arrives late
 float RY=FMath::Clamp(float(LookRaw.Yaw)+DY*.55f*Weight,-YawLim,YawLim);
 float RP=FMath::Clamp(float(LookRaw.Pitch)+DP*.55f*Weight,-PitchDown,PitchUp);
 if(Weight<.999f){const float K=FMath::Exp(-Dt*3.5f*(1.f-Weight));RY*=K;RP*=K;}
 LookRaw=FRotator(RP,RY,0.f);
 LookSm=FRotator(FMath::FInterpTo(float(LookSm.Pitch),RP,Dt,3.2f),FMath::FInterpTo(float(LookSm.Yaw),RY,Dt,3.2f),0.f);
}

void UDvorOpening::SetView(const FVector& Eye,const FRotator& Base,float Dt)
{
 ADvorCharacter* C=Ch();if(!C)return;
 // the scripted line of sight is followed softly (no steps where two phases meet)
 const float K=Dt>0.f?1.f-FMath::Exp(-Dt*9.f):1.f;
 const float BP=float(ViewRot.Pitch)+(float(Base.Pitch)-float(ViewRot.Pitch))*K;
 const float BY=float(ViewRot.Yaw)+FMath::FindDeltaAngleDegrees(float(ViewRot.Yaw),float(Base.Yaw))*K;
 const float BR=float(ViewRot.Roll)+(float(Base.Roll)-float(ViewRot.Roll))*K;
 ViewRot=FRotator(BP,BY,BR);
 const float Breath=FMath::Sin(Clock*1.25f);
 ViewEye=Eye+FVector(0.f,0.f,.45f*Breath);
 const FRotator Out(FMath::Clamp(BP+float(LookSm.Pitch)+.3f*Breath,-80.f,85.f),BY+float(LookSm.Yaw),BR+.4f*FMath::Sin(Clock*.53f+1.f));
 C->Camera->SetWorldLocationAndRotation(ViewEye,Out);
}

bool UDvorOpening::Hold(float Dt,float Seconds,int32 Key,int32 Icon,bool bAlsoW)
{
 ADvorCharacter* C=Ch();APlayerController* PC=C?Cast<APlayerController>(C->GetController()):nullptr;
 const bool Down=PC&&(PC->IsInputKeyDown(EKeys::E)||(bAlsoW&&PC->IsInputKeyDown(EKeys::W)));
 if(PC&&PC->WasInputKeyJustPressed(EKeys::E))HoldT=FMath::Min(1.f,HoldT+.1f);
 HoldT=FMath::Clamp(HoldT+(Down?Dt/FMath::Max(.05f,Seconds):-Dt*.8f),0.f,1.f);
 PromptKey=Key;PromptIcon=Icon;PromptRing=HoldT;
 if(HoldT>=1.f){HoldT=0.f;++Holds;PromptRing=1.f;return true;}
 return false;
}

UDvorOpening::FHand UDvorOpening::MakeHandCam(bool bRight,const FVector& WristCam,const FVector& FingersCam,const FVector& PalmNormalCam,float Curl) const
{
 const FVector F=FingersCam.GetSafeNormal();
 FVector N=PalmNormalCam-F*(PalmNormalCam|F);N=N.GetSafeNormal();
 // the thumb side: right hand N x F, left hand F x N (see UDvorHandsComponent::InitRig)
 const FVector A=bRight?FVector::CrossProduct(N,F):FVector::CrossProduct(F,N);
 FHand H;H.Q=FRotationMatrix::MakeFromXY(A,bRight?-N:N).ToQuat();H.Pos=WristCam;H.Curl=Curl;
 return H;
}
UDvorOpening::FHand UDvorOpening::MakeHand(bool bRight,const FVector& PalmWorld,const FVector& FingersWorld,const FVector& PalmNormalWorld,float Curl) const
{
 const ADvorCharacter* C=Ch();
 const FTransform Cam=C->Camera->GetComponentTransform();
 const FVector F=Cam.InverseTransformVectorNoScale(FingersWorld.GetSafeNormal()),N=Cam.InverseTransformVectorNoScale(PalmNormalWorld.GetSafeNormal());
 // the target is the wrist: behind the middle of the palm and off the surface the palm lies on
 FHand H=MakeHandCam(bRight,Cam.InverseTransformPosition(PalmWorld)-F*8.5f-N*2.2f,F,N,Curl);
 return H;
}
UDvorOpening::FHand UDvorOpening::Mix(const FHand& A,const FHand& B,float W)
{
 W=FMath::Clamp(W,0.f,1.f);
 FHand H;H.Pos=FMath::Lerp(A.Pos,B.Pos,W);H.Q=FQuat::Slerp(A.Q,B.Q,W);H.Curl=FMath::Lerp(A.Curl,B.Curl,W);
 return H;
}
void UDvorOpening::RestHandsLying(FHand& R,FHand& L) const
{
 // both hands on the stomach, fingers across the body and a little toward the feet
 R=MakeHand(true,BodyPoint(FVector(-7.f,12.5f,HipCS.Z+27.f)),BodyDir(FVector(.86f,0.f,-.5f)),BodyDir(FVector(0,-1,0)),.24f);
 L=MakeHand(false,BodyPoint(FVector(8.f,12.5f,HipCS.Z+19.f)),BodyDir(FVector(-.86f,0.f,-.5f)),BodyDir(FVector(0,-1,0)),.24f);
}
void UDvorOpening::RestHandsSitting(FHand& R,FHand& L) const
{
 const ADvorCharacter* C=Ch();const USkeletalMeshComponent* M=C->GetMesh();
 const FVector In=BodyDir(FVector(1,0,0));   // toward the body's left
 auto One=[&](bool bRight,FHand& H)
 {
  const FVector Hp=M->GetSocketLocation(bRight?TEXT("RightUpLeg"):TEXT("LeftUpLeg")),Kn=M->GetSocketLocation(bRight?TEXT("RightLeg"):TEXT("LeftLeg"));
  const FVector Along=(Kn-Hp).GetSafeNormal();
  // palms on the knees, fingers over the kneecap and down, a little inward
  H=MakeHand(bRight,Kn-Along*5.f+FVector(0.f,0.f,8.f),Along+FVector(0.f,0.f,-.6f)+In*(bRight?.2f:-.2f),FVector(0.f,0.f,-1.f),.34f);
 };
 One(true,R);One(false,L);
}
void UDvorOpening::ApplyHands(const FHand& R,const FHand& L,float Weight)
{
 ADvorCharacter* C=Ch();if(!C||!C->Hands)return;
 C->Hands->SetStoryPose(R.Pos,R.Q,L.Pos,L.Q,R.Curl,L.Curl,Weight,0.f);
}

void UDvorOpening::ApplyFocus(float Dt)
{
 ADvorCharacter* C=Ch();if(!C||!C->Camera)return;
 FPostProcessSettings& S=C->Camera->PostProcessSettings;
 const float B=FMath::Clamp(Blur+.45f*HeadRush,0.f,1.f);MaxBlur=FMath::Max(MaxBlur,B);
 const bool On=B>.012f||HeadRush>.02f;
 S.bOverride_DepthOfFieldFocalDistance=On;S.bOverride_DepthOfFieldFstop=On;S.bOverride_VignetteIntensity=On;
 if(On)
 {
  // sleepy eyes are short-sighted: the focus sits close (own hands and chest stay readable), the room swims.
  // Far blur as a share of the frame width, 5 % at most; with FOV 90 (12.3 mm lens on the 24.6 mm gate) at f/1
  // the focus distance for that share is 0.614 / share, cm.
  const float Share=FMath::Max(.0006f,.05f*FMath::Pow(B,1.3f));
  S.DepthOfFieldFstop=1.f;S.DepthOfFieldFocalDistance=FMath::Clamp(.6144f/Share,9.f,1200.f);
  S.VignetteIntensity=.4f+1.2f*FMath::Max(B*.7f,HeadRush);
  C->Camera->PostProcessBlendWeight=1.f;
 }
 bDof=On;
}

void UDvorOpening::Play2D(const TCHAR* Name,float Volume,float Pitch)
{
 if(USoundBase* S=DvorAudio::Load(Name))UGameplayStatics::PlaySound2D(this,S,Volume,Pitch);
}

void UDvorOpening::TickPhoneProp(float Dt)
{
 ADvorCharacter* C=Ch();UWorld* W=GetWorld();if(!C||!W)return;
 if(!bPhoneFound)
 {
  // the flat is a streamed level: the phone may show up a moment later than the hero
  for(TActorIterator<AActor> It(W);It;++It)if(It->ActorHasTag(TEXT("DvorWakePhone")))
  {PhoneActor=*It;PhoneBase=It->GetActorLocation();PhoneRot=It->GetActorRotation();bPhoneFound=true;break;}
  if(!bPhoneFound)
  {
   const FVector F=FRotator(0.f,LieYaw,0.f).Vector(),Side=FRotator(0.f,SitYaw,0.f).Vector();
   PhoneBase=LieHip+Side*56.f-F*70.f;PhoneBase.Z=FloorZ+62.f;
  }
 }
 AActor* P=PhoneActor.Get();
 if(bBuzz)
 {
  if(!BuzzAudio)BuzzAudio=DvorAudio::Make(C,DvorAudio::Load(TEXT("S37_PhoneBuzz")),PhoneBase,.95f,70.f,750.f);
  if(BuzzAudio)BuzzAudio->SetWorldLocation(PhoneBase);
  BuzzClock+=Dt;
  // the loop: 0.85 s of motor, 0.35 s of rest, twice in 2.4 s - the case rattles and crawls only while the motor runs
  const float Ph=FMath::Fmod(BuzzClock,2.4f);const float J=(Ph<.85f||(Ph>=1.2f&&Ph<2.05f))?1.f:0.f;
  if(P)P->SetActorLocationAndRotation(PhoneBase+FVector(FMath::Sin(BuzzClock*171.f)*.13f*J,FMath::Sin(BuzzClock*213.f+1.f)*.13f*J,0.f),PhoneRot+FRotator(0.f,FMath::Sin(BuzzClock*97.f)*1.4f*J,0.f));
  PhoneLight=FMath::FInterpTo(PhoneLight,1.f,Dt,3.f);
 }
 else PhoneLight=FMath::FInterpTo(PhoneLight,0.f,Dt,1.6f);
 if(!PhoneGlow&&PhoneLight>.01f)
 {
  PhoneGlow=NewObject<UPointLightComponent>(C);PhoneGlow->SetupAttachment(C->GetRootComponent());PhoneGlow->SetUsingAbsoluteLocation(true);
  PhoneGlow->SetIntensityUnits(ELightUnits::Candelas);
  PhoneGlow->SetLightColor(FLinearColor(.52f,.7f,1.f));PhoneGlow->SetAttenuationRadius(330.f);PhoneGlow->SetSourceRadius(3.f);
  PhoneGlow->SetCastShadows(false);PhoneGlow->SetIntensity(0.f);PhoneGlow->RegisterComponent();
 }
 if(PhoneGlow)
 {
  PhoneGlow->SetWorldLocation(PhoneBase+FVector(0.f,0.f,9.f));
  PhoneGlow->SetIntensity(11.f*PhoneLight*(.78f+.22f*FMath::Sin(Clock*2.6f)));
 }
}
void UDvorOpening::PhoneOff(bool bByHand)
{
 if(!bBuzz&&bPhoneDone)return;
 bBuzz=false;bPhoneDone=true;
 if(BuzzAudio)BuzzAudio->Stop();
 if(AActor* P=PhoneActor.Get())P->SetActorLocationAndRotation(PhoneBase,PhoneRot);
 if(bByHand){++PhoneHandled;Play2D(TEXT("S37_LampTick"),.5f,1.25f);}
 UE_LOG(LogTemp,Display,TEXT("DVOR_OPENING phone off by_hand=%d"),bByHand?1:0);
}

void UDvorOpening::Finish()
{
 ADvorCharacter* C=Ch();if(!C)return;
 USkeletalMeshComponent* M=C->GetMesh();
 for(const TCHAR* B:OpHiddenBones)M->UnHideBoneByName(FName(B));
 bBonesHidden=false;
 if(UDvorBlendAnim* A=Cast<UDvorBlendAnim>(M->GetAnimInstance()))A->ClearTurns();
 M->SetRelativeLocationAndRotation(FVector(-C->BodyBackFor(ViewRot.Pitch),0.f,-C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()),FRotator(0.f,-90.f,0.f));
 if(C->Hands){C->Hands->ClearStoryPose();C->Hands->CombatPoseWeight=0.f;}
 PhoneOff(false);
 WakeSeconds=Clock-FMath::Max(0.f,PhaseAt[Eyes]);   // from the moment the eyes start to open
 LookRaw=LookSm=FRotator::ZeroRotator;
 const FRotator Last=C->Camera->GetComponentRotation();
 C->EndOpening(FRotator(Last.Pitch,Last.Yaw,0.f));
 SetPhase(Groggy);
 UE_LOG(LogTemp,Display,TEXT("DVOR_OPENING done seconds=%.1f body_in_view=%.1f hands_in_view=%.1f phone=%d holds=%d"),WakeSeconds,BodyInView,HandsInView,PhoneHandled,Holds);
}

float UDvorOpening::SpeedMul() const {return Phase==Groggy?FMath::Lerp(.45f,1.f,OpSm(PhaseT/OpGroggySeconds)):1.f;}
float UDvorOpening::LookMul() const {return Phase==Groggy?FMath::Lerp(.6f,1.f,OpSm(PhaseT/(OpGroggySeconds*.8f))):1.f;}
float UDvorOpening::SwayDeg() const {return Phase==Groggy?1.7f*(1.f-OpSm(PhaseT/OpGroggySeconds)):0.f;}

void UDvorOpening::TickOpening(float Dt)
{
 ADvorCharacter* C=Ch();if(!C||Phase==Off||Phase==Done)return;
 Clock+=Dt;PhaseT+=Dt;PromptKey=PromptIcon=-1;PromptRing=-1.f;
 if(Phase==Groggy)
 {
  // the body is the player's again; the eyes and the head catch up
  Blur=.2f*(1.f-OpSm(PhaseT/(OpGroggySeconds*.75f)));HeadRush=FMath::Max(0.f,HeadRush-Dt*.3f);EyeOpen=1.f;
  ApplyFocus(Dt);
  if(PhaseT>=OpGroggySeconds){Blur=HeadRush=0.f;ApplyFocus(Dt);SetPhase(Done);}
  return;
 }
 TickPhoneProp(Dt);
 FBody Lie;Lie.Hip=LieHip;Lie.Yaw=LieYaw;Lie.Lean=-90.f;Lie.Thigh=90.f;Lie.Shin=90.f;
 FBody Sit;Sit.Hip=SitHip;Sit.Yaw=SitYaw;Sit.Lean=OpSitLean;Sit.Thigh=SitThigh;Sit.Shin=0.f;
 FHand HR,HL;float HandW=1.f;
 // slow blinks of somebody who is not awake yet
 auto Blinks=[&]()
 {
  NextBlink-=Dt;
  if(BlinkT<0.f&&NextBlink<=0.f){BlinkT=0.f;NextBlink=FMath::FRandRange(3.5f,7.f);}
  if(BlinkT>=0.f){BlinkT+=Dt;EyeOpen=1.f-.94f*FMath::Sin(PI*FMath::Clamp(BlinkT/.46f,0.f,1.f));if(BlinkT>=.46f)BlinkT=-1.f;}
  else EyeOpen=1.f;
 };
 switch(Phase)
 {
 case Dark:
 {
  PoseBody(Lie);ReadLook(Dt,0.f,1.f,1.f,1.f);
  EyeOpen=0.f;Blur=1.f;
  SetView(BodyEye(),FRotator(56.f,LieYaw,0.f),Dt);
  RestHandsLying(HR,HL);
  if(Cue(0,.4f))Play2D(TEXT("S37_WakeRing"),.55f);
  if(Cue(1,2.2f))bBuzz=true;
  if(PhaseT>3.2f&&(Hold(Dt,.8f,DvorHud::KeyE,DvorHud::Eye)||(bSelfPaced&&PhaseT>15.f)))SetPhase(Eyes);
  break;
 }
 case Eyes:
 {
  PoseBody(Lie);ReadLook(Dt,.6f*OpSeg(PhaseT,2.6f,4.8f),50.f,20.f,25.f);
  EyeOpen=OpCurve(PhaseT,{{0.,0.},{1.,.24},{1.5,.04},{2.5,.55},{2.95,.14},{3.9,.9},{4.8,1.}});
  Blur=FMath::Lerp(1.f,.55f,OpSeg(PhaseT,.5f,4.8f));
  // the ceiling first, then the head comes off the pillow toward the noise
  SetView(BodyEye(),FRotator(FMath::Lerp(56.f,10.f,OpSeg(PhaseT,1.7f,4.8f)),LieYaw,0.f),Dt);
  RestHandsLying(HR,HL);
  if(Cue(0,2.7f))Play2D(TEXT("S37_Sigh"),.7f);
  if(PhaseT>=4.8f)SetPhase(Lying);
  break;
 }
 case Lying:
 {
  PoseBody(Lie);ReadLook(Dt,1.f,62.f,34.f,28.f);Blinks();
  Blur=FMath::FInterpTo(Blur,.42f,Dt,.6f);
  SetView(BodyEye(),FRotator(10.f,LieYaw,0.f),Dt);
  RestHandsLying(HR,HL);
  if(bBuzz&&bSelfPaced&&PhaseT>18.f)PhoneOff(false);   // nobody answered: it gives up by itself
  if(bBuzz){if(Hold(Dt,.45f,DvorHud::KeyE,DvorHud::Phone))SetPhase(Phone);}
  else if(PhaseT>.6f&&(Hold(Dt,.9f,DvorHud::KeyE,DvorHud::ArrowUp)||(bSelfPaced&&PhaseT>45.f)))SetPhase(SitUp);
  break;
 }
 case Phone:
 {
  PoseBody(Lie);ReadLook(Dt,.3f,62.f,34.f,28.f);EyeOpen=1.f;
  const FVector Eye=BodyEye();
  const FRotator To=(PhoneBase-Eye).Rotation();
  const float W=OpSeg(PhaseT,0.f,.85f)*(1.f-OpSeg(PhaseT,2.1f,3.f));
  SetView(Eye,FRotator(FMath::Lerp(10.f,float(To.Pitch)+7.f,W),LieYaw+FMath::FindDeltaAngleDegrees(LieYaw,float(To.Yaw))*.86f*W,-3.f*W),Dt);
  RestHandsLying(HR,HL);
  // the left hand goes over, drops on the phone, comes back to the stomach
  FVector Reach=PhoneBase-BodyPoint(ShoulderCS);Reach.Z*=.2f;
  const float Lift=FMath::Lerp(9.f,2.4f,OpSeg(PhaseT,.75f,1.05f))+7.f*OpSeg(PhaseT,1.65f,2.f);
  const FHand Over=MakeHand(false,PhoneBase+FVector(0.f,0.f,Lift),Reach,FVector(0.f,0.f,-1.f),.12f);
  HL=Mix(HL,Over,OpSeg(PhaseT,.05f,.8f)*(1.f-OpSeg(PhaseT,1.8f,2.75f)));
  if(Cue(0,1.05f))PhoneOff(true);
  if(Cue(1,1.9f)&&C->Prologue)C->Prologue->Queue(TEXT("Серёга"),TEXT("Будильник. На семь вечера. Сам себе враг."),3.6f);
  if(PhaseT>=3.f)SetPhase(Lying);
  break;
 }
 case SitUp:
 {
  const float U=PhaseT/OpSitUpSeconds,A=OpSm(U/.46f),B2=OpSm((U-.46f)/.54f);
  // the trunk comes up over straight legs, then the legs go off the bed and the whole body turns to the room
  FBody Bd;
  Bd.Hip=FMath::Lerp(LieHip,SitHip,B2)+FVector(0.f,0.f,3.f*FMath::Sin(PI*B2));
  Bd.Yaw=LieYaw+FMath::FindDeltaAngleDegrees(LieYaw,SitYaw)*B2;
  Bd.Lean=FMath::Lerp(FMath::Lerp(-90.f,-12.f,A),OpSitLean,B2);
  Bd.Thigh=FMath::Lerp(90.f,SitThigh,B2);Bd.Shin=FMath::Lerp(90.f,0.f,OpSm((U-.5f)/.5f));
  PoseBody(Bd);HeadLift=OpPillow*(1.f-A);
  ReadLook(Dt,OpSeg(U,.85f,1.f),70.f,45.f,22.f);
  SetView(BodyEye(),FRotator(FMath::Lerp(FMath::Lerp(10.f,-10.f,A),OpSitPitch,B2),Bd.Yaw,2.5f*FMath::Sin(PI*U)),Dt);
  EyeOpen=1.f-.9f*OpBump(U,.38f,.56f);Blur=.42f+.25f*OpBump(U,.3f,.75f);
  FHand LR,LL,SR,SL;RestHandsLying(LR,LL);RestHandsSitting(SR,SL);
  // the hands leave the stomach to push the bed and land on the knees at the end
  const bool Late=U>.5f;HR=Late?SR:LR;HL=Late?SL:LL;
  HandW=Late?OpSeg(U,.72f,.98f):1.f-OpSeg(U,.02f,.3f);
  if(Cue(0,.15f))Play2D(TEXT("S37_BedCreak"),.7f);
  if(Cue(1,.7f))Play2D(TEXT("S37_Cloth"),.6f);
  if(Cue(2,1.9f))Play2D(TEXT("S37_BedCreak"),.6f,.9f);
  if(Cue(3,3.f))Play2D(TEXT("S37_Exhale"),.6f);
  if(PhaseT>=OpSitUpSeconds)SetPhase(Sitting);
  break;
 }
 case Sitting:
 {
  PoseBody(Sit);ReadLook(Dt,1.f,70.f,45.f,22.f);Blinks();
  Blur=FMath::FInterpTo(Blur,.4f,Dt,1.f);
  SetView(BodyEye(),FRotator(OpSitPitch,SitYaw,0.f),Dt);
  RestHandsSitting(HR,HL);
  if(PhaseT>=1.3f)SetPhase(Rub);
  break;
 }
 case Rub:
 {
  PoseBody(Sit);ReadLook(Dt,.3f,70.f,45.f,22.f);
  const float T=PhaseT;
  const float Up=OpSeg(T,0.f,.75f)*(1.f-OpSeg(T,2.45f,3.3f));        // hands at the face
  const float Rubbing=OpSeg(T,.7f,1.f)*(1.f-OpSeg(T,2.2f,2.5f));
  const float Drag=OpSeg(T,2.3f,3.1f);                             // the palms pull down the face on the way out
  const float Osc=FMath::Sin(T*2.f*PI*1.9f);
  SetView(BodyEye(),FRotator(OpSitPitch+16.f*Up+1.1f*Rubbing*Osc,SitYaw,0.f),Dt);
  FHand SR,SL;RestHandsSitting(SR,SL);
  // camera space: wrists under the eyes, fingers up, palms to the face - the palm covers the eye of its side
  const FHand FR=MakeHandCam(true,FVector(10.5f-Rubbing,6.2f,-8.5f+2.4f*Osc*Rubbing-9.f*Drag),FVector(-.12f,-.2f,1.f),FVector(-1.f,0.f,-.1f),.1f);
  const FHand FL=MakeHandCam(false,FVector(10.5f-Rubbing,-6.2f,-8.5f-2.4f*Osc*Rubbing-9.f*Drag),FVector(-.12f,.2f,1.f),FVector(-1.f,0.f,-.1f),.1f);
  HR=Mix(SR,FR,Up);HL=Mix(SL,FL,Up);
  EyeOpen=1.f-.93f*OpSeg(T,.55f,.9f)*(1.f-OpSeg(T,2.25f,2.7f));
  Blur=FMath::Lerp(.4f,.2f,OpSeg(T,2.3f,OpRubSeconds));
  if(Cue(0,.5f))Play2D(TEXT("S37_Cloth"),.55f,1.1f);
  if(Cue(1,2.5f))Play2D(TEXT("S37_Exhale"),.65f,.95f);
  if(T>=OpRubSeconds)SetPhase(Ready);
  break;
 }
 case Ready:
 {
  PoseBody(Sit);ReadLook(Dt,1.f,75.f,45.f,22.f);Blinks();
  Blur=FMath::FInterpTo(Blur,.2f,Dt,1.f);
  SetView(BodyEye(),FRotator(OpReadyPitch,SitYaw,0.f),Dt);
  RestHandsSitting(HR,HL);
  if(Hold(Dt,.8f,DvorHud::KeyE,DvorHud::ArrowUp,true)||(bSelfPaced&&PhaseT>30.f))SetPhase(StandUp);   // W works too: wanting to walk is wanting to get up
  break;
 }
 case StandUp:
 {
  const float U=PhaseT/OpStandSeconds,Fwd=OpSm(U/.4f),Rise=OpSm((U-.22f)/.78f);
  const FVector Side=FRotator(0.f,SitYaw,0.f).Vector();
  FVector StandHip=StandLoc-Side*C->BodyBackFor(0.f);StandHip.Z=FloorZ+HipCS.Z;
  // lean over the knees, push up, straighten
  FBody Bd;Bd.Yaw=SitYaw;
  Bd.Hip=FMath::Lerp(SitHip,StandHip,Rise)+Side*(8.f*Fwd*(1.f-Rise));
  Bd.Lean=FMath::Lerp(FMath::Lerp(OpSitLean,44.f,Fwd),0.f,Rise);
  Bd.Thigh=FMath::Lerp(SitThigh,0.f,Rise);Bd.Shin=-16.f*FMath::Sin(PI*Rise);
  PoseBody(Bd);
  ReadLook(Dt,0.f,75.f,45.f,22.f);EyeOpen=1.f;
  const FVector Eye=FMath::Lerp(BodyEye(),StandLoc+FVector(0.f,0.f,C->EyeHeight),OpSm((U-.5f)/.5f));
  SetView(Eye,FRotator(FMath::Lerp(OpReadyPitch,-3.f,OpSm((U-.3f)/.7f)),SitYaw,0.f),Dt);
  RestHandsSitting(HR,HL);HandW=1.f-OpSeg(U,.3f,.75f);
  HeadRush=.8f*OpSeg(U,.45f,.95f);Blur=.2f;   // up too fast: it goes dark in the eyes for a moment
  if(Cue(0,.15f))Play2D(TEXT("S37_BedCreak"),.65f,1.05f);
  if(Cue(1,1.2f))Play2D(TEXT("S37_Sigh"),.6f,1.06f);
  if(PhaseT>=OpStandSeconds){ApplyHands(HR,HL,0.f);ApplyFocus(Dt);Finish();return;}
  break;
 }
 default:break;
 }
 ApplyHands(HR,HL,HandW);
 ApplyFocus(Dt);
 // is the hero's own body really in the frame? (16:9, FOV 90: 45 deg sideways, 29.5 deg up and down)
 if(EyeOpen>.5f)
 {
  const FTransform Cam=C->Camera->GetComponentTransform();
  auto Seen=[&Cam](const FVector& WorldPoint){const FVector D=Cam.InverseTransformPosition(WorldPoint);return D.X>5.f&&FMath::Abs(D.Y)<D.X&&FMath::Abs(D.Z)<D.X*.566f;};
  if(Seen(BodyPoint(HipCS))||Seen(BodyPoint(FVector(0.f,6.f,HipCS.Z-ThighLen)))||Seen(BodyPoint(FVector(0.f,10.f,HipCS.Z+22.f))))BodyInView+=Dt;
  if(C->Hands&&C->Hands->IsArmsVisible()&&HandW>.5f&&(Seen(Cam.TransformPosition(HR.Pos))||Seen(Cam.TransformPosition(HL.Pos))))HandsInView+=Dt;
 }
}
