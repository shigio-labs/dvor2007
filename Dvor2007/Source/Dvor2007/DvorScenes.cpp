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
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"

namespace
{
 float ScSm(float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X);}
 void ScSound(AActor* Owner,const TCHAR* Name,const FVector& At,float Volume)
 {
  if(USoundBase* Sound=DvorAudio::Load(Name))if(UAudioComponent* Shot=DvorAudio::Make(Owner,Sound,At,Volume,200.f,2200.f,false)){Shot->bAutoDestroy=true;Shot->Play();}
 }
 const float ScTransitSeconds=2.05f,ScPetMin=2.8f,ScPetMax=14.f;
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
 PromptKey=PromptIcon=CornerKey=CornerIcon=-1;bSpinner=false;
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
 Scene=Pet;SceneT=0.f;LeaveT=-1.f;HandW=0.f;LastResult=TEXT("pet");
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
 const FVector Stand=P->GetActorLocation()+FVector(0.f,0.f,P->EyeHeight);
 const FVector Head=Pet2->HeadTop();
 // the view leans in: half a metre from the head, a little above it, on the hero's side
 FVector Side=Stand-Head;Side.Z=0.;Side=Side.GetSafeNormal();if(Side.IsNearlyZero())Side=-P->GetActorForwardVector();
 const bool Big=Pet2->Kind==ADvorAnimal::Dog;
 FVector Eye=Head+Side*(Big?82.:62.)+FVector(0.,0.,Big?44.:30.);
 const FVector Reach=Eye-Stand;
 if(Reach.Size()>135.)Eye=Stand+Reach.GetSafeNormal()*135.;
 const FRotator Turned=ReadLook();
 LookYaw=FMath::Clamp(LookYaw+Turned.Yaw*.5f,-16.f,16.f);LookPitch=FMath::Clamp(LookPitch+Turned.Pitch*.5f,-10.f,12.f);
 const FRotator ViewRot=((Head-FVector(0.,0.,5.))-Eye).Rotation()+FRotator(LookPitch,LookYaw,0.f);
 APlayerController* PC=Cast<APlayerController>(P->Controller);
 const bool Held=PC&&PC->IsInputKeyDown(EKeys::E);
 if(LeaveT<0.f&&((SceneT>ScPetMin&&!Held)||SceneT>ScPetMax))LeaveT=0.f;
 float In=ScSm(SceneT/.6f);
 if(LeaveT>=0.f)
 {
  LeaveT+=Dt;In=1.f-ScSm(LeaveT/.5f);
 }
 const FVector CamAt=FMath::Lerp(LeaveT>=0.f?Stand:FromLoc,Eye,double(In));
 OutRot=(Head-Stand).Rotation();
 const FQuat CamRot=FQuat::Slerp(LeaveT>=0.f?OutRot.Quaternion():FromRot,ViewRot.Quaternion(),In);
 P->Camera->SetWorldLocationAndRotation(CamAt,CamRot);
 // the hand: from the head along the back, lifted on the way back
 const float Period=1.25f,Since=SceneT-.45f;
 const float Phase=Since>0.f?FMath::Frac(Since/Period):0.f;
 float Along,Lift;
 if(Phase<.62f){Along=ScSm(Phase/.62f);Lift=-.6f;}else{const float Back=(Phase-.62f)/.38f;Along=1.f-ScSm(Back);Lift=3.6f*FMath::Sin(PI*Back);}
 const float Length=Pet2->Kind==ADvorAnimal::Dog?19.f:12.f;
 const FVector Palm=Head+Pet2->BackDir()*double(1.5f+Length*Along)+FVector(0.,0.,double(Lift)+(Since>0.f?0.:9.));
 HandW=FMath::FInterpTo(HandW,(LeaveT<0.f&&SceneT>.2f)?1.f:0.f,Dt,LeaveT<0.f?4.5f:7.f);
 if(P->Hands)
 {
  const FTransform CamXf(CamRot,CamAt);
  FVector PalmCam=CamXf.InverseTransformPosition(Palm);
  if(PalmCam.Size()>60.)PalmCam=PalmCam.GetSafeNormal()*60.;       // an arm is only so long
  const FVector Fingers=FVector(.84,-.16,-.5).GetSafeNormal();
  const FVector Down=CamXf.InverseTransformVectorNoScale(FVector(0.,0.,-1.));
  const FVector Wrist=PalmCam-Fingers*8.5;
  P->Hands->SetStoryPose(Wrist,UDvorHandsComponent::StoryQuat(true,Fingers,Down),FVector(14.,-24.,-62.),UDvorHandsComponent::StoryQuat(false,FVector(1.,.1,-.2),FVector(0.,0.,-1.)),.28f,.2f,HandW,0.f);
 }
 Pet2->SetHand(Palm,Phase);
 PetSeconds+=Dt;
 PromptKey=LeaveT<0.f?DvorHud::KeyE:-1;PromptIcon=LeaveT<0.f?DvorHud::Hand:-1;CornerKey=CornerIcon=-1;
 if(LeaveT>=.5f)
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
