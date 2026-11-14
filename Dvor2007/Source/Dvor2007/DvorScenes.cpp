#include "DvorScenes.h"
#include "DvorCharacter.h"
#include "DvorDesktop.h"
#include "DvorAnimal.h"
#include "DvorDoor.h"
#include "DvorHands.h"
#include "DvorPrologue.h"
#include "DvorHudAtlas.h"
#include "DvorAudio.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "Engine/Texture.h"
#include "HAL/IConsoleManager.h"

namespace
{
 float ScSm(float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X);}
 void ScSound(AActor* Owner,const TCHAR* Name,const FVector& At,float Volume)
 {
  if(USoundBase* Sound=DvorAudio::Load(Name))if(UAudioComponent* Shot=DvorAudio::Make(Owner,Sound,At,Volume,200.f,2200.f,false)){Shot->bAutoDestroy=true;Shot->Play();}
 }
 const float ScTransitSeconds=2.05f,ScPetMin=4.5f,ScPetMax=14.f;   // a tap of E: one stroke along the back and one scratch behind the ear
 // stage 37c: the stroking can be tuned from the console while looking at it
 TAutoConsoleVariable<float> ScPetD(TEXT("dvor.pet.d"),29.f,TEXT("Stroking: the eyes' distance from the stroked place, flat (cm)."));
 TAutoConsoleVariable<float> ScPetH(TEXT("dvor.pet.h"),24.f,TEXT("Stroking: the eyes' height over the stroked place (cm)."));
 TAutoConsoleVariable<float> ScPetPeriod(TEXT("dvor.pet.period"),1.9f,TEXT("Stroking: seconds per stroke."));
 TAutoConsoleVariable<float> ScPetOff(TEXT("dvor.pet.off"),1.9f,TEXT("Stroking: the wrist joint above the fur (cm)."));
 TAutoConsoleVariable<float> ScPetBack(TEXT("dvor.pet.back"),7.5f,TEXT("Stroking: the wrist joint behind the middle of the palm (cm)."));
 TAutoConsoleVariable<float> ScPetCurl(TEXT("dvor.pet.curl"),.07f,TEXT("Stroking: curl of the fingers (0..1)."));
 TAutoConsoleVariable<float> ScPetLift(TEXT("dvor.pet.lift"),4.5f,TEXT("Stroking: how high the hand goes on its way back (cm)."));
 TAutoConsoleVariable<float> ScPetTilt(TEXT("dvor.pet.tilt"),.15f,TEXT("Stroking: how much the fingers follow the back instead of the view (0..1)."));
 TAutoConsoleVariable<float> ScPetSide(TEXT("dvor.pet.side"),.8f,TEXT("Stroking: how much the eyes go to the animal's side instead of staying on the hero's line (0..1)."));
 TAutoConsoleVariable<float> ScPetLean(TEXT("dvor.pet.lean"),.55f,TEXT("Stroking: how far the shoulder leans into the reach (0..1)."));
 TAutoConsoleVariable<float> ScPetLight(TEXT("dvor.pet.light"),2.4f,TEXT("Stroking: the soft light at the eyes (candelas; 0 = none)."));
 TAutoConsoleVariable<float> ScPetArm(TEXT("dvor.pet.arm"),.7f,TEXT("Stroking: how much the hand continues the forearm instead of pointing away from the eyes (0..1)."));
 TAutoConsoleVariable<int32> ScPetScratch(TEXT("dvor.pet.scratch"),2,TEXT("Stroking: every N-th time the hand stays behind the ear and scratches (0 = never)."));
}

UDvorScenes::UDvorScenes(){PrimaryComponentTick.bCanEverTick=false;}

ADvorCharacter* UDvorScenes::Ch() const {return Cast<ADvorCharacter>(GetOwner());}

bool UDvorScenes::IsTransitDoor(const AActor* Candidate)
{
 return Candidate&&(Candidate->ActorHasTag(TEXT("DvorTransit"))||Candidate->GetActorNameOrLabel().Contains(TEXT("Door_Entrance")));
}

bool UDvorScenes::TryBegin(AActor* Focused)
{
 ADvorCharacter* P=Ch();if(!P||!Focused||Owns())return false;
 if(ADvorAnimal* Pet2=Cast<ADvorAnimal>(Focused))return BeginPet(Pet2);
 if(ADvorDoor* Leaf=Cast<ADvorDoor>(Focused)){if(IsTransitDoor(Leaf))return BeginTransit(Leaf);return false;}
 if(P->Prologue&&P->Prologue->JoyIcon(Focused)==DvorHud::Computer)return BeginDesk();
 return false;
}

void UDvorScenes::TakeCamera()
{
 ADvorCharacter* P=Ch();if(!P)return;
 FromLoc=P->Camera->GetComponentLocation();FromRot=P->Camera->GetComponentQuat();FromFov=P->Camera->FieldOfView;
 P->Camera->bUsePawnControlRotation=false;
 bHadYaw=P->bUseControllerRotationYaw;P->bUseControllerRotationYaw=false;
 if(P->Controller)BaseRot=P->Controller->GetControlRotation();
 P->GetCharacterMovement()->StopMovementImmediately();P->GetCharacterMovement()->DisableMovement();
 LookYaw=LookPitch=0.f;
}

void UDvorScenes::GiveCameraBack(const FRotator& View)
{
 ADvorCharacter* P=Ch();if(!P)return;
 if(P->Controller)P->Controller->SetControlRotation(FRotator(FMath::Clamp(FRotator::NormalizeAxis(View.Pitch),-70.f,70.f),View.Yaw,0.f));
 P->Camera->SetRelativeLocationAndRotation(FVector(0.f,0.f,P->EyeHeight),FRotator::ZeroRotator);
 P->Camera->bUsePawnControlRotation=true;P->Camera->SetFieldOfView(FromFov);
 P->bUseControllerRotationYaw=bHadYaw;
 P->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
}

FRotator UDvorScenes::ReadLook()
{
 // the mouse still turns the control rotation: what it turned since the last frame is ours, and it goes back to where it was
 ADvorCharacter* P=Ch();if(!P||!P->Controller)return FRotator::ZeroRotator;
 const FRotator Now=P->Controller->GetControlRotation();
 const FRotator Delta(FRotator::NormalizeAxis(Now.Pitch-BaseRot.Pitch),FRotator::NormalizeAxis(Now.Yaw-BaseRot.Yaw),0.f);
 P->Controller->SetControlRotation(BaseRot);
 return Delta;
}

void UDvorScenes::EndScene()
{
 Scene=None;SceneT=0.f;Step=0;LeaveT=-1.f;
 PromptKey=PromptIcon=CornerKey=CornerIcon=-1;bSpinner=false;DeskFull=0.f;
 if(PetFill){PetFill->SetIntensity(0.f);PetFill->SetVisibility(false);}
}

UTexture* UDvorScenes::DeskPicture() const
{
 const ADvorDesktop* Pc=DeskActor.Get();
 return Pc?Pc->Picture():nullptr;
}

// ------------------------------------------------------------------------------------------------ the street door
bool UDvorScenes::BeginTransit(ADvorDoor* Leaf)
{
 ADvorCharacter* P=Ch();if(!P||!Leaf)return false;
 // back from the shop the story cuts to its own black screen here
 if(P->Prologue){P->Prologue->OnDoor(Leaf,true);if(P->Prologue->MoveLocked()){LastResult=TEXT("story");return true;}}
 const FBox Box=Leaf->GetComponentsBoundingBox(true);
 const FVector Mid=Box.GetCenter(),Ext=Box.GetExtent();
 const FVector Across=Ext.X<Ext.Y?FVector(1,0,0):FVector(0,1,0);   // the thin side of a shut door is the way through it
 const FVector Here=P->GetActorLocation();
 const double Side=((Here-Mid)|Across)>=0.?1.:-1.;
 const float Half=P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),Radius=P->GetCapsuleComponent()->GetScaledCapsuleRadius();
 FCollisionQueryParams Query(SCENE_QUERY_STAT(DvorTransit),false,P);Query.AddIgnoredActor(Leaf);
 bool bFound=false;
 for(const float Step2:{92.f,115.f,75.f,140.f,170.f})
 {
  FVector To=Mid-Across*Side*(FMath::Min(Ext.X,Ext.Y)+double(Step2));To.Z=Here.Z;
  FHitResult Floor;
  if(!GetWorld()->LineTraceSingleByChannel(Floor,To+FVector(0.,0.,60.),To-FVector(0.,0.,220.),ECC_Visibility,Query))continue;
  To.Z=Floor.ImpactPoint.Z+Half+2.;
  if(GetWorld()->OverlapBlockingTestByChannel(To+FVector(0.,0.,3.),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Radius*.9f,Half*.95f),Query))continue;
  TransitTo=To;bFound=true;break;
 }
 if(!bFound){LastResult=TEXT("blocked");return false;}
 Door=Leaf;DoorAt=Mid;TransitYaw=float((-Across*Side).Rotation().Yaw);
 if(Leaf->IsOpen())Leaf->Toggle();   // the leaf itself stays shut: the door is a way to another place
 Scene=Transit;SceneT=0.f;Step=0;++Transits;LastResult=TEXT("transit");
 P->GetCharacterMovement()->StopMovementImmediately();P->GetCharacterMovement()->DisableMovement();
 if(P->Hands)P->Hands->Interrupt(TEXT("story"));
 ScSound(P,TEXT("S37_DoorHeavyOpen"),Mid,.8f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_SCENE transit through %s from %s to %s"),*Leaf->GetActorNameOrLabel(),*Here.ToCompactString(),*TransitTo.ToCompactString());
 return true;
}

void UDvorScenes::TickTransit(float Dt)
{
 ADvorCharacter* P=Ch();if(!P){EndScene();return;}
 SceneT+=Dt;
 if(Step==0&&SceneT>=.4f)
 {
  // in the dark: the other side of the door, facing away from it
  Step=1;
  const FVector Was=P->GetActorLocation();
  P->SetActorLocation(TransitTo,false,nullptr,ETeleportType::TeleportPhysics);
  if(P->Controller)P->Controller->SetControlRotation(FRotator(0.f,TransitYaw,0.f));
  LastTransitMove=float(FVector::Dist2D(Was,TransitTo));
 }
 if(Step==1&&SceneT>=1.15f){Step=2;ScSound(P,TEXT("S37_DoorHeavyShut"),DoorAt,.9f);}
 bSpinner=SceneT>.4f&&SceneT<1.6f;
 Fade=SceneT<.4f?ScSm(SceneT/.34f):(SceneT<1.6f?1.f:1.f-ScSm((SceneT-1.6f)/.42f));
 if(SceneT>=ScTransitSeconds)
 {
  Fade=0.f;
  P->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
  EndScene();
 }
}

// ------------------------------------------------------------------------------------------------ the computer
bool UDvorScenes::BeginDesk()
{
 ADvorCharacter* P=Ch();ADvorDesktop* Pc=DeskActor.Get();
 if(!P||!Pc||!Pc->IsReady()){LastResult=TEXT("no_desk");return false;}
 if(P->Hands&&P->Hands->IsBusy()){LastResult=TEXT("hands_busy");return false;}
 TakeCamera();
 if(P->Hands)P->Hands->Interrupt(TEXT("story"));
 Pc->Sit(true);
 if(P->Prologue)P->Prologue->NoteJoy(TEXT("computer"));
 Scene=Desk;SceneT=0.f;Step=0;LeaveT=-1.f;++DeskSessions;LastResult=TEXT("desk");
 UE_LOG(LogTemp,Display,TEXT("DVOR_SCENE desk session %d"),DeskSessions);
 return true;
}

void UDvorScenes::TickDesk(float Dt)
{
 ADvorCharacter* P=Ch();ADvorDesktop* Pc=DeskActor.Get();
 if(!P||!Pc){if(P)GiveCameraBack(P->GetActorRotation());EndScene();return;}
 SceneT+=Dt;
 FVector Eye;FRotator Rot;float Fov=50.f;
 Pc->GetView(Eye,Rot,Fov);
 const FRotator Turned=ReadLook();
 APlayerController* PC=Cast<APlayerController>(P->Controller);
 if(LeaveT<0.f)
 {
  // sitting: the mouse is the pointer, the left button clicks, the keys type
  Pc->MoveCursor(Turned.Yaw*16.f,-Turned.Pitch*16.f);
  if(PC&&SceneT>.5f)
  {
   if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))Pc->Click();
   if(PC->WasInputKeyJustPressed(EKeys::Enter))Pc->Enter();
   if(Pc->WantsKeys())
   {
    static const FKey Typing[]={EKeys::A,EKeys::B,EKeys::C,EKeys::D,EKeys::E,EKeys::F,EKeys::G,EKeys::H,EKeys::I,EKeys::J,EKeys::K,EKeys::L,EKeys::M,EKeys::N,EKeys::O,EKeys::P,EKeys::Q,EKeys::R,
     EKeys::S,EKeys::T,EKeys::U,EKeys::V,EKeys::W,EKeys::X,EKeys::Y,EKeys::Z,EKeys::SpaceBar,EKeys::Comma,EKeys::Period,EKeys::Semicolon,EKeys::Apostrophe,EKeys::LeftBracket,EKeys::RightBracket,
     EKeys::Zero,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
    for(const FKey& Key:Typing)if(PC->WasInputKeyJustPressed(Key))Pc->Key();
   }
  }
  const float In=ScSm(SceneT/.9f);
  DeskFull=ScSm((SceneT-.5f)/.45f);   // stage 37c: once the eyes are at the screen, the screen is all there is
  // the eyes follow the pointer a little: a head that is alive
  const FRotator Alive(-(float(Pc->Cursor.Y)-384.f)*.006f+.25f*FMath::Sin(SceneT*.9f),(float(Pc->Cursor.X)-512.f)*.006f+.2f*FMath::Sin(SceneT*.63f+1.f),0.f);
  P->Camera->SetWorldLocationAndRotation(FMath::Lerp(FromLoc,Eye,double(In)),FQuat::Slerp(FromRot,(Rot+Alive).Quaternion(),In));
  P->Camera->SetFieldOfView(FMath::Lerp(FromFov,Fov,In));
  // pictures: what the hand should do now, and how to get up
  if(Pc->WantsKeys()){PromptKey=DvorHud::Keyboard;PromptIcon=-1;CornerKey=CornerIcon=-1;}
  else if(Pc->WantsEnter()){PromptKey=DvorHud::KeyEnter;PromptIcon=-1;CornerKey=CornerIcon=-1;}
  else{PromptKey=DvorHud::MouseL;PromptIcon=-1;CornerKey=DvorHud::KeyE;CornerIcon=DvorHud::ArrowUp;}
 }
 else
 {
  // getting up: back to the standing eyes, looking at the screen
  LeaveT+=Dt;
  const FVector Stand=P->GetActorLocation()+FVector(0.f,0.f,P->EyeHeight);
  OutRot=(Pc->GetScreenCentre()-Stand).Rotation();
  const float Out=ScSm(LeaveT/.7f);
  DeskFull=1.f-ScSm(LeaveT/.25f);
  P->Camera->SetWorldLocationAndRotation(FMath::Lerp(Eye,Stand,double(Out)),FQuat::Slerp(Rot.Quaternion(),OutRot.Quaternion(),Out));
  P->Camera->SetFieldOfView(FMath::Lerp(Fov,FromFov,Out));
  PromptKey=PromptIcon=CornerKey=CornerIcon=-1;
  if(LeaveT>=.7f){GiveCameraBack(OutRot);EndScene();}
 }
}

// ------------------------------------------------------------------------------------------------ a cat, a dog
bool UDvorScenes::BeginPet(ADvorAnimal* Pet2)
{
 ADvorCharacter* P=Ch();
 if(!P||!Pet2||!Pet2->CanPet(P->GetActorLocation(),float(P->GetVelocity().Size2D()))){LastResult=TEXT("no_pet");return false;}
 if(P->Hands&&P->Hands->IsBusy()){LastResult=TEXT("hands_busy");return false;}
 TakeCamera();
 Animal=Pet2;Pet2->BeginPet();
 Scene=Pet;SceneT=0.f;LeaveT=-1.f;HandW=0.f;StrokeGap=StrokeFar=0.f;bPetView=false;LastResult=TEXT("pet");
 UE_LOG(LogTemp,Display,TEXT("DVOR_SCENE pet %s kind=%d"),*Pet2->GetName(),int32(Pet2->Kind));
 return true;
}

void UDvorScenes::TickPet(float Dt)
{
 ADvorCharacter* P=Ch();ADvorAnimal* Pet2=Animal.Get();
 if(!P||!Pet2||Pet2->bGone)
 {
  if(P){if(P->Hands){P->Hands->ClearStoryPose();P->Hands->CombatPoseWeight=0.f;}GiveCameraBack(P->GetActorRotation());}
  EndScene();return;
 }
 SceneT+=Dt;
 // Stage 37c. The hero crouches beside the animal and strokes it the way a hand does: the palm lies flat on the fur, the
 // fingers point away from him, the hand glides from the top of the head back along the neck and the back, lifts and
 // returns through the air. The path is on the animal itself (marker bones on its fur), so the palm neither hovers
 // nor sinks into the body whatever the animal does with its head.
 const FVector Stand=P->GetActorLocation()+FVector(0.f,0.f,P->EyeHeight);
 const bool Big=Pet2->Kind==ADvorAnimal::Dog;
 const float Span=Pet2->StrokeSpan();
 FVector Mid,MidN;Pet2->StrokeAt(Span*.5f,Mid,MidN);
 // the eyes: beside the animal, so that its head is on the left and its back runs to the right - the right hand then
 // strokes away from the head without the forearm crossing the view; never higher than the hero stands
 FVector ToHero=Stand-Mid;ToHero.Z=0.;ToHero=ToHero.GetSafeNormal();if(ToHero.IsNearlyZero())ToHero=-P->GetActorForwardVector();
 FVector Spine=Pet2->BodyBack();              // the body, not the head: the head turns under the hand and the view must not swing with it
 FVector Beside=Spine.IsNearlyZero()?ToHero:-(Spine^FVector::UpVector);
 if((Beside|ToHero)<-.35)Beside=-Beside;            // the hero does not walk round the animal
 const float SideW=FMath::Clamp(ScPetSide.GetValueOnGameThread(),0.f,1.f);
 FVector Side=(Beside*double(SideW)+ToHero*double(1.f-SideW)).GetSafeNormal();if(Side.IsNearlyZero())Side=ToHero;
 const float Near=ScPetD.GetValueOnGameThread()*(Big?1.08f:1.f),High=ScPetH.GetValueOnGameThread()*(Big?1.1f:1.f);
 FVector EyeWant=Mid+Side*double(Near)+FVector(0.,0.,double(High));
 EyeWant.Z=FMath::Min(EyeWant.Z,Stand.Z);
 const FVector Lean=EyeWant-Stand;
 if(Lean.Size2D()>130.){const FVector Flat=FVector(Lean.X,Lean.Y,0.).GetSafeNormal();EyeWant.X=Stand.X+Flat.X*130.;EyeWant.Y=Stand.Y+Flat.Y*130.;}
 const FVector AimWant=Mid-Spine*5.+FVector(0.,0.,5.);     // the stroke sits a little right of and below the middle of the view: nearer to the shoulder
 if(!bPetView){bPetView=true;PetEye=EyeWant;PetAim=AimWant;}
 else{PetEye=FMath::VInterpTo(PetEye,EyeWant,Dt,1.1f);PetAim=FMath::VInterpTo(PetAim,AimWant,Dt,1.8f);}
 const FVector Eye=PetEye;
 const FRotator Turned=ReadLook();
 LookYaw=FMath::Clamp(LookYaw+Turned.Yaw*.5f,-14.f,14.f);LookPitch=FMath::Clamp(LookPitch+Turned.Pitch*.5f,-9.f,10.f);
 const FRotator ViewRot=(PetAim-Eye).Rotation()+FRotator(LookPitch,LookYaw,0.f);
 APlayerController* PC=Cast<APlayerController>(P->Controller);
 const bool Held=PC&&PC->IsInputKeyDown(EKeys::E);
 if(LeaveT<0.f&&((SceneT>ScPetMin&&!Held)||SceneT>ScPetMax))LeaveT=0.f;
 float In=ScSm(SceneT/.7f);
 if(LeaveT>=0.f){LeaveT+=Dt;In=1.f-ScSm(LeaveT/.55f);}
 const FVector CamAt=FMath::Lerp(LeaveT>=0.f?Stand:FromLoc,Eye,double(In));
 OutRot=(Mid-Stand).Rotation();
 const FQuat CamRot=FQuat::Slerp(LeaveT>=0.f?OutRot.Quaternion():FromRot,ViewRot.Quaternion(),In);
 P->Camera->SetWorldLocationAndRotation(CamAt,CamRot);
 // a soft light at the eyes: the yard at night is too dark to see a hand on a cat
 if(!PetFill)
 {
  PetFill=NewObject<UPointLightComponent>(P,TEXT("DvorPetFill"));
  PetFill->SetupAttachment(P->Camera);PetFill->SetMobility(EComponentMobility::Movable);PetFill->RegisterComponent();
  PetFill->SetIntensityUnits(ELightUnits::Candelas);PetFill->SetAttenuationRadius(170.f);PetFill->SetSourceRadius(22.f);PetFill->SetSoftSourceRadius(30.f);
  PetFill->SetCastShadows(false);PetFill->SetLightColor(FLinearColor(1.f,.9f,.78f));PetFill->SetRelativeLocation(FVector(-6.f,-14.f,10.f));
 }
 PetFill->SetIntensity(ScPetLight.GetValueOnGameThread()*In);PetFill->SetVisibility(In>.01f);
 // ---- one stroke: the palm settles on the head, glides back, lifts, comes back through the air
 const float Period=ScPetPeriod.GetValueOnGameThread()*(Big?1.1f:1.f),Since=SceneT-.6f,LiftMax=ScPetLift.GetValueOnGameThread();
 const float Phase=Since>0.f?FMath::Frac(Since/Period):0.f;
 const int32 StrokeNo=Since>0.f?FMath::FloorToInt(Since/Period):-1,Every=ScPetScratch.GetValueOnGameThread();
 // stage 37d: every second time the hand stays behind the ear and scratches; no two strokes are the same length
 const bool bScratch=StrokeNo>=0&&Every>0&&(StrokeNo%Every)==Every-1;
 const float Far=StrokeNo>=0?.8f+.2f*FMath::Frac(FMath::Sin(float(StrokeNo)*12.9898f)*43758.5453f):1.f;
 float Along,Lift,Flex=0.f;
 if(Since<=0.f){Along=0.f;Lift=LiftMax*1.6f*(1.f-ScSm(SceneT/.6f));}            // the hand comes down for the first time
 else if(bScratch)
 {
  if(Phase<.14f){Along=.34f*ScSm(Phase/.14f);Lift=0.f;}
  else if(Phase<.8f){const float Beat=(Phase-.14f)*Period*2.f*PI*4.2f;Along=.34f+.03f*FMath::Sin(Beat);Lift=0.f;Flex=.5f+.5f*FMath::Sin(Beat+1.2f);}
  else{const float Back=(Phase-.8f)/.2f;Along=.34f*(1.f-ScSm(Back));Lift=LiftMax*.6f*FMath::Sin(PI*Back);}
  if(Phase>=.14f&&Phase<.8f)++Scratches;
 }
 else if(Phase<.07f){Along=0.f;Lift=0.f;}
 else if(Phase<.6f){Along=Far*ScSm((Phase-.07f)/.53f);Lift=0.f;}
 else{const float Back=(Phase-.6f)/.4f;Along=Far*(1.f-ScSm(Back));Lift=LiftMax*FMath::Sin(PI*Back);}
 const FTransform CamXf(CamRot,CamAt);
 FVector On,Out;Pet2->StrokeAt(Along*Span,On,Out);
 const float LeanIn=FMath::Clamp(ScPetLean.GetValueOnGameThread(),0.f,1.f);
 float Reach=58.f;FVector ShoulderCam(-4.,19.,-16.);
 if(P->Hands){Reach=P->Hands->ArmLength(true)*.97f;ShoulderCam=P->Hands->ShoulderAt(true)+FVector(12.,0.,14.)*double(LeanIn);}   // the hands lean the shoulder the same way
 const FVector Shoulder=CamXf.TransformPosition(ShoulderCam);
 // what the arm cannot reach is not stroked: the stroke ends earlier rather than the hand hovering short of the fur
 for(int32 Try=0;Try<8&&FVector::Dist(Shoulder,On)>double(Reach-1.5f);++Try){Along*=.82f;Pet2->StrokeAt(Along*Span,On,Out);}
 FVector Ahead,Behind,Unused;Pet2->StrokeAt(FMath::Min(1.f,Along*Span+.06f),Ahead,Unused);Pet2->StrokeAt(FMath::Max(0.f,Along*Span-.06f),Behind,Unused);
 // the fingers (stage 37d): the hand continues the forearm - a straight wrist, and from the side its whole length lies on
 // the animal (pointing away from the eyes it was foreshortened into a fist); turned a little along the back
 FVector View=CamRot.GetForwardVector();View=(View-Out*(View|Out)).GetSafeNormal();
 FVector Arm=On-Shoulder;Arm=(Arm-Out*(Arm|Out)).GetSafeNormal();
 const float ArmW=FMath::Clamp(ScPetArm.GetValueOnGameThread(),0.f,1.f);
 FVector Base=(Arm*double(ArmW)+View*double(1.f-ArmW)).GetSafeNormal();if(Base.IsNearlyZero())Base=View;
 FVector Down=(Ahead-Behind);Down=(Down-Out*(Down|Out)).GetSafeNormal();
 if((Down|Base)<0.)Down=-Down;
 const float Tilt=FMath::Clamp(ScPetTilt.GetValueOnGameThread(),0.f,1.f);
 FVector Fingers=(Base*double(1.f-Tilt)+Down*double(Tilt)).GetSafeNormal();if(Fingers.IsNearlyZero())Fingers=Base;
 const FVector WristAt=On+Out*double(ScPetOff.GetValueOnGameThread()+Lift)-Fingers*double(ScPetBack.GetValueOnGameThread());
 HandW=FMath::FInterpTo(HandW,(LeaveT<0.f&&SceneT>.15f)?1.f:0.f,Dt,LeaveT<0.f?4.5f:7.f);
 if(P->Hands)
 {
  const FVector WristCam=CamXf.InverseTransformPosition(WristAt);
  const FVector FingersCam=CamXf.InverseTransformVectorNoScale(Fingers),PalmCam=CamXf.InverseTransformVectorNoScale(-Out);
  // the fingers cup the head, lie flat along the back, work when they scratch
  const float Curl=ScPetCurl.GetValueOnGameThread()+(Lift>.5f?.05f:0.f)+(bScratch?0.f:.1f*FMath::Clamp(1.f-Along/.25f,0.f,1.f))+.24f*Flex;
  P->Hands->SetStoryPose(WristCam,UDvorHandsComponent::StoryQuat(true,FingersCam,PalmCam),FVector(14.,-24.,-62.),UDvorHandsComponent::StoryQuat(false,FVector(1.,.1,-.2),FVector(0.,0.,-1.)),Curl,.2f,HandW,LeanIn);
  if(HandW>.95f){StrokeGap=FMath::Max(StrokeGap,P->Hands->StoryHandTargetError);StrokeFar=FMath::Max(StrokeFar,float(FVector::Dist(Shoulder,WristAt)));}
 }
 Pet2->SetHand(On+Out*double(Lift),Phase);
 PetSeconds+=Dt;
 PromptKey=LeaveT<0.f?DvorHud::KeyE:-1;PromptIcon=LeaveT<0.f?DvorHud::Hand:-1;CornerKey=CornerIcon=-1;
 if(LeaveT>=.55f)
 {
  if(P->Hands){P->Hands->ClearStoryPose();P->Hands->CombatPoseWeight=0.f;}
  Pet2->EndPet();++PetsDone;
  GiveCameraBack(OutRot);
  if(P->Prologue)
  {
   const bool Dog=Pet2->Kind==ADvorAnimal::Dog,Walker=Pet2->Kind==ADvorAnimal::CatWalk;
   P->Prologue->NoteJoy(Dog?TEXT("dog"):TEXT("cat"));
   if(Dog&&!bDogLine){bDogLine=true;P->Prologue->Queue(TEXT("Серёга"),TEXT("Хороший пёс. Просто цепь короткая."),3.6f);}
   else if(Walker&&!bWalkerLine){bWalkerLine=true;P->Prologue->Queue(TEXT("Серёга"),TEXT("Этот хотя бы не убежал."),3.f);}
   else if(!Dog&&!Walker&&!bCatLine){bCatLine=true;P->Prologue->Queue(TEXT("Серёга"),TEXT("Мурчит. Хоть кому-то сегодня хорошо."),3.6f);}
  }
  EndScene();
 }
}

void UDvorScenes::OnInteract()
{
 if(Scene==Desk)
 {
  ADvorDesktop* Pc=DeskActor.Get();
  // E is a letter while an answer is being typed; otherwise it gets the hero up
  if(Pc&&Pc->WantsKeys())return;
  if(LeaveT<0.f&&SceneT>.9f){LeaveT=0.f;if(Pc)Pc->Sit(false);}
 }
}

void UDvorScenes::TickScene(float Dt)
{
 switch(Scene)
 {
  case Transit:TickTransit(Dt);break;
  case Desk:TickDesk(Dt);break;
  case Pet:TickPet(Dt);break;
  default:break;
 }
}

void UDvorScenes::TickAlways(float Dt)
{
 if(Scene!=Transit&&Fade>0.f)Fade=FMath::Max(0.f,Fade-Dt*3.f);
 // the flat streams in a moment after the start: the computer is found then
 if(!DeskActor.IsValid())
 {
  AttachT-=Dt;
  if(AttachT<=0.f)
  {
   AttachT=1.5f;
   UWorld* World=GetWorld();
   ADvorDesktop* Pc=nullptr;
   for(TActorIterator<ADvorDesktop> It(World);It;++It){Pc=*It;break;}
   if(!Pc)Pc=World->SpawnActor<ADvorDesktop>();
   if(Pc&&Pc->Attach())DeskActor=Pc;
  }
 }
}
