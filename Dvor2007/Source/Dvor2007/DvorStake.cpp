#include "DvorStake.h"
#include "DvorCharacter.h"
#include "DvorEnemy.h"
#include "DvorPrologue.h"
#include "DvorMeleeKit.h"
#include "DvorHands.h"
#include "DvorBlendAnim.h"
#include "DvorBloodFX.h"
#include "DvorGore.h"
#include "DvorDismember.h"
#include "DvorHudAtlas.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
 // ---- the stairwell at the hero's floor (cm): his door is in the wall y = -5108 at x 520..600, the upper landing is at
 // 680 with a railing along its edge y = -5236 (top at 774) over the lower flight; the landing below is at 540, from
 // y = -5480 to the far wall y = -5600.
 constexpr float StUpZ=680.f,StLowZ=540.f,StRailY=-5236.f,StRailTop=774.f,StDoorX=560.f,StDoorY=-5108.f,StWallY=-5598.6f;
 const FVector StVictimAt(545.f,-5548.f,StLowZ);
 TAutoConsoleVariable<float> CvStakeSlow(TEXT("dvor.stake.slow"),.45f,TEXT("Stake: time dilation of the last moment of the flight."));
 // seconds of each phase
 constexpr float TPeekIn=.8f,TRun=.5f,TVault=.36f,TPlunge=.55f,TTug=1.75f,TRise=1.15f;
 // the chair leg in the hand, camera space: carried (as the breakout cut leaves it), out of the frame during the vault,
 // over the head as a stake, driven in. The pivot's +X runs from the grip to the splintered end.
 const FVector GripHeld(39.f,18.f,-17.f),GripAway(24.f,34.f,24.f),GripUp(30.f,6.f,27.f),GripHit(36.f,3.f,-2.f);
 const FRotator RotHeld(55.f,4.f,-14.f),RotAway(74.f,20.f,-20.f),RotUp(-24.f,-4.f,0.f),RotHit(-45.f,0.f,0.f);
 constexpr float HitPitch=-55.f;                    // the view at the blow: the head and the leg going into it are in the frame
 constexpr float LegTip=33.f,LegButt=-9.5f;
 inline float StSm(float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X);}
 inline float StBump(float T,float A,float B){if(T<=A||T>=B)return 0.f;const float S=FMath::Sin(PI*(T-A)/(B-A));return S*S;}

 // a notice on the wall: a sheet of paper with lines of print and the pink heading of «Гармония»; it faces +X of the actor
 AActor* MakeNotice(UWorld* W,const FVector& At,const FRotator& Rot)
 {
  AActor* A=W->SpawnActor<AActor>();if(!A)return nullptr;
  auto* Root=NewObject<USceneComponent>(A);A->SetRootComponent(Root);Root->RegisterComponent();
  A->Tags.Add(TEXT("DvorStakeNotice"));
  UStaticMesh* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
  UMaterialInterface* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper"));
  auto Part=[&](const FVector& L,const FVector& Size,const FLinearColor& Tint)
  {
   auto* C=NewObject<UStaticMeshComponent>(A);C->SetupAttachment(Root);C->SetStaticMesh(Cube);
   C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCanEverAffectNavigation(false);C->SetCastShadow(false);
   if(Mat)if(auto* MID=UMaterialInstanceDynamic::Create(Mat,C)){MID->SetVectorParameterValue(TEXT("Tint"),Tint);C->SetMaterial(0,MID);}
   C->SetRelativeLocation(L);C->SetRelativeScale3D(Size/100.f);C->RegisterComponent();
  };
  const FLinearColor Paper(.8f,.78f,.72f),Ink(.03f,.03f,.035f),Pink(.85f,.25f,.5f);
  Part(FVector(0,0,0),FVector(.12f,30.f,42.f),Paper);
  Part(FVector(.1f,0,17.f),FVector(.1f,20.f,2.4f),Pink);
  Part(FVector(.1f,0,12.5f),FVector(.1f,24.f,1.f),Ink);
  for(int32 I=0;I<11;++I)Part(FVector(.1f,(I%4==3)?-3.f:0.f,8.5f-I*2.2f),FVector(.1f,(I%4==3)?18.f:24.f,.5f),Ink);
  Part(FVector(.1f,6.f,-17.5f),FVector(.1f,9.f,2.6f),Pink);            // the heart at the bottom: «С любовью»
  A->SetActorLocationAndRotation(At,Rot);
  return A;
 }
}

UDvorStake::UDvorStake(){PrimaryComponentTick.bCanEverTick=false;}

void UDvorStake::EndPlay(const EEndPlayReason::Type Reason)
{
 if(bStop||bSlow){UGameplayStatics::SetGlobalTimeDilation(this,1.f);bStop=bSlow=false;}
 Super::EndPlay(Reason);
}

void UDvorStake::SetPhase(uint8 P)
{
 Phase=P;PhaseT=0.f;Cues=0;
 UE_LOG(LogTemp,Display,TEXT("DVOR_STAKE phase=%d t=%.2f"),int32(P),SceneT);
}

void UDvorStake::Say(const TCHAR* Who,const TCHAR* Text,float Sec)
{
 if(ADvorCharacter* C=Hero.Get())if(C->Prologue)C->Prologue->Say(Who,Text,Sec);
}

FVector UDvorStake::VictimHead() const
{
 const ADvorEnemy* E=Victim.Get();if(!E)return VictimAt+FVector(0,0,165.f);
 // inside the skull, where the point of the stake goes in: up the head from the joint of the neck, but never as far as
 // the end bone (on a hare that is the tip of the ears)
 const FVector Base=E->BoneWorld(TEXT("Head"),70.f),Top=E->BoneWorld(TEXT("head_end"),90.f);
 const float Len=float(FVector::Dist(Base,Top));
 return Base+(Len>1.f?(Top-Base)/Len:FVector::UpVector)*FMath::Clamp(Len-5.f,6.f,19.f);
}

float UDvorStake::LegHeadGap() const
{
 const ADvorEnemy* E=Victim.Get();if(!E||!LegProp||!bLegLeft)return -1.f;
 return float(FVector::Dist(LegProp->GetComponentTransform().TransformPosition(TipInProp),E->BoneWorld(TEXT("Head"),70.f)));
}

bool UDvorStake::Arm(ADvorCharacter* InHero)
{
 Hero=InHero;ADvorCharacter* C=Hero.Get();UWorld* W=GetWorld();
 if(!C||!W||Phase!=Off||!C->MeleeKit||!C->MeleeKit->HasLeg())return false;
 // a furry nobody has met yet: a hare if the level has one, any other species otherwise
 ADvorEnemy* Tpl=nullptr;
 for(const TCHAR* Key:{TEXT("hare"),TEXT("skunk"),TEXT("fox"),TEXT("cat"),TEXT("raccoon"),TEXT("hyena")})
 {
  for(TActorIterator<ADvorEnemy> It(W);It;++It)
   if(!It->ActorHasTag(TEXT("DvorCaptivityEnemy"))&&!It->ActorHasTag(TEXT("DvorHorde"))&&!It->IsDown()&&It->BodyMesh&&It->BodyMesh->GetName().Contains(Key)){Tpl=*It;break;}
  if(Tpl){VictimName=FString(Key)==TEXT("hare")?TEXT("Заяц"):(FString(Key)==TEXT("skunk")?TEXT("Скунс"):TEXT("Фурри"));break;}
 }
 if(!Tpl){UE_LOG(LogTemp,Warning,TEXT("DVOR_STAKE no furry to put on the landing"));return false;}
 FActorSpawnParameters SP;SP.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;SP.Template=Tpl;
 VictimAt=StVictimAt;
 const FVector Spot=VictimAt+FVector(0.f,0.f,93.f);
 const FRotator Face(0.f,-90.f,0.f);                   // its back to the hero's door, its nose to the wall
 ADvorEnemy* E=W->SpawnActor<ADvorEnemy>(Tpl->GetClass(),FTransform(Face,Spot),SP);
 if(!E)return false;
 E->Tags.AddUnique(TEXT("DvorCaptivityEnemy"));E->Tags.AddUnique(TEXT("DvorStakeVictim"));
 E->SetActorHiddenInGame(false);E->SetActorEnableCollision(true);E->SetActorTickEnabled(true);
 E->RelocateForTest(Spot);E->SetActorRotation(Face);
 E->AggroRange=0.f;E->bHeld=true;                      // busy with its notice: it neither looks for the hero nor walks
 Victim=E;
 Notice=MakeNotice(W,FVector(VictimAt.X,StWallY+.7f,StLowZ+150.f),FRotator(0.f,90.f,0.f));
 {FString Auto;bSelfPaced=!FParse::Value(FCommandLine::Get(),TEXT("DvorAuto="),Auto);}
 SceneT=0.f;bHit=bLegLeft=bVictimDown=false;Tugs=0;BloodBursts=0;TipError=-1.f;FlightSeconds=LeapCm=DropCm=PeekSeconds=MaxSpeed=0.f;
 SetPhase(Armed);
 UE_LOG(LogTemp,Display,TEXT("DVOR_STAKE armed victim=%s at %s notice=%d"),*E->GetName(),*Spot.ToCompactString(),Notice.IsValid()?1:0);
 return true;
}

void UDvorStake::Cancel()
{
 if(Phase!=Armed)return;
 if(ADvorEnemy* E=Victim.Get())E->Destroy();
 if(AActor* N=Notice.Get())N->Destroy();
 Victim.Reset();Notice.Reset();
 SetPhase(Off);
}

bool UDvorStake::Begin()
{
 ADvorCharacter* C=Hero.Get();ADvorEnemy* E=Victim.Get();
 if(Phase!=Armed||!C||!C->Camera||!E||E->IsDown()||!C->MeleeKit||!C->MeleeKit->HasLeg()){if(Phase==Armed)Cancel();return false;}
 // the scene takes the hero: the view as it is now, the leg in his hand
 FMinimalViewInfo View;C->Camera->GetCameraView(0.f,View);
 EyeFrom=View.Location;RotFrom=View.Rotation.Quaternion();EyeNow=EyeFrom;RotNow=RotFrom;
 C->CancelStrike();
 C->GetCharacterMovement()->StopMovementImmediately();C->GetCharacterMovement()->DisableMovement();
 C->Camera->bUsePawnControlRotation=false;C->Camera->ClearAdditiveOffset();
 C->Camera->SetWorldLocationAndRotation(EyeFrom,RotFrom);
 if(C->Hands){C->Hands->Interrupt(TEXT("story"));C->Hands->AddTickPrerequisiteComponent(C->Prologue);}
 C->MeleeKit->Equip(EDvorKitWeapon::ChairLeg);
 C->MeleeKit->SetCinematicGrip(GripHeld,RotHeld);
 const float EyeUp=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.f+C->EyeHeight;
 PeekEye=FVector(StDoorX-4.f,StDoorY-11.f,StUpZ+EyeUp);
 RailEye=FVector(StDoorX-22.f,StRailY+38.f,StUpZ+EyeUp);
 ApexEye=FVector(StDoorX-30.f,StRailY-26.f,StUpZ+EyeUp+62.f);
 // he gets up beside the body, on the free side of the landing (the well of the stairs is on the other side)
 StandLoc=FVector(VictimAt.X-55.f,VictimAt.Y+40.f,StLowZ+C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.f);
 if(auto* PC=Cast<APlayerController>(C->GetController())){FRotator First=(VictimHead()-PeekEye).Rotation();First.Pitch-=6.f;PC->SetControlRotation(First);}
 SetPhase(Peek);
 UE_LOG(LogTemp,Display,TEXT("DVOR_STAKE begin eye=%s victim_head=%s"),*EyeFrom.ToCompactString(),*VictimHead().ToCompactString());
 return true;
}

void UDvorStake::PoseVictim(float Dt)
{
 ADvorEnemy* E=Victim.Get();if(!E||E->IsDown())return;
 auto* Sk=Cast<USkeletalMeshComponent>(E->GetBodyComp());auto* A=Sk?Cast<UDvorBlendAnim>(Sk->GetAnimInstance()):nullptr;if(!A)return;
 const FTransform X=Sk->GetComponentTransform();
 const FVector Sheet(VictimAt.X,StWallY,StLowZ+150.f);
 if(!bHit)
 {
  // both paws smooth the sheet from the middle outwards, the head follows them
  const float S=FMath::Sin(SceneT*1.9f),S2=FMath::Sin(SceneT*1.3f+1.f);
  const FVector L=Sheet+FVector(-9.f-5.f*(.5f+.5f*S),5.f,-2.f+7.f*S2),R=Sheet+FVector(9.f+5.f*(.5f+.5f*S),5.f,2.f-7.f*S2);
  A->SetHandGoal(0,X.InverseTransformPosition(L),1.f);A->SetHandGoal(1,X.InverseTransformPosition(R),1.f);
  A->LookTarget=X.InverseTransformPosition(Sheet+FVector(7.f*S,0.f,4.f*S2));A->LookAlpha=.8f;
  A->BendForward=FVector(0.f,1.f,0.f);A->BendDegrees=4.f+1.5f*S2;A->BendAlpha=1.f;
  return;
 }
 // hit: the knees go - it comes down on them against the wall, the forehead on its notice, the paws sliding down the
 // paint; a pull at the leg lifts the head a little. (The wall is half a metre in front of it: it cannot fold further.)
 const float Deg=8.f*Fold-4.f*TugNow+19.f*Sag;       // let go, it sags forward till the forehead is on the wall
 A->BendForward=FVector(0.f,1.f,0.f);A->BendDegrees=Deg;A->BendAlpha=1.f;
 A->LookAlpha=FMath::Max(0.f,A->LookAlpha-Dt*4.f);
 {
  // thighs a little forward, shins back flat on the floor
  const FVector Ax(1,0,0);
  TArray<UDvorBlendAnim::FBoneTurn> T;
  T.Add({TEXT("LeftUpLeg"),Ax,22.f*Fold});T.Add({TEXT("RightUpLeg"),Ax,22.f*Fold});
  T.Add({TEXT("LeftLeg"),Ax,-112.f*Fold});T.Add({TEXT("RightLeg"),Ax,-112.f*Fold});
  A->SetTurns(T);
 }
 const float Slide=StSm(Fold);
 const FVector L=Sheet+FVector(-13.f,5.f,-10.f-66.f*Slide),R=Sheet+FVector(15.f,5.f,-4.f-74.f*Slide);
 // the paws slide down the wall and drop off it while he pulls at the leg
 const float Paws=(1.f-.5f*Slide)*(Phase>Tug?0.f:(Phase==Tug?1.f-StSm(PhaseT/1.1f):1.f));
 A->SetHandGoal(0,X.InverseTransformPosition(L),Paws);A->SetHandGoal(1,X.InverseTransformPosition(R),Paws);
 E->SetActorLocation(VictimAt+FVector(0.f,-3.f*Fold-3.f*Sag,93.f-45.f*Fold+5.f*TugNow-5.f*Sag),false,nullptr,ETeleportType::TeleportPhysics);
}

void UDvorStake::SetHands(const FVector& GripCam,const FQuat& PivotCam,bool bReverse,float LeftOnButt,float Weight,const FVector* LeftWorld)
{
 ADvorCharacter* C=Hero.Get();if(!C||!C->Hands)return;
 // The right hand: the middle of the fist on the grip. In a hammer grip the far end of the leg is on the thumb side; held
 // as a stake the point comes out under the little finger (the hand is turned over on the same handle).
 const FQuat HandQ=bReverse?PivotCam*FQuat(FVector(0,1,0),PI):PivotCam;
 const FVector RH=GripCam+HandQ.RotateVector(FVector(-1.f,2.6f,-1.6f));
 // The left hand: on guard at the side; flat on the butt of the stake to drive it; or on the railing
 FVector LH(31.f,-19.f,-17.f);FQuat LQ=FRotator(80.f,0.f,0.f).Quaternion();float LCurl=1.25f;
 const FTransform Cam=C->Camera->GetComponentTransform();
 if(LeftWorld)
 {
  const FVector Fwd=Cam.InverseTransformVectorNoScale(FVector(0.f,-1.f,0.f)),Down=Cam.InverseTransformVectorNoScale(FVector(0.f,0.f,-1.f));
  LH=Cam.InverseTransformPosition(*LeftWorld)-Fwd*8.5f-Down*2.2f;
  LQ=UDvorHandsComponent::StoryQuat(false,Fwd,Down);LCurl=.55f;
 }
 else if(LeftOnButt>.01f)
 {
  // both hands on the shaft, the left above the right, wrapped round it from the other side (the same frame turns a
  // left palm the other way)
  const FVector Axis=PivotCam.RotateVector(FVector(1,0,0));            // along the leg toward its point
  const FVector OnShaft=GripCam-Axis*7.6f+HandQ.RotateVector(FVector(-1.f,-2.6f,-1.6f));
  LH=FMath::Lerp(LH,OnShaft,LeftOnButt);
  LQ=FQuat::Slerp(LQ,HandQ,LeftOnButt);LCurl=FMath::Lerp(LCurl,1.16f,LeftOnButt);
 }
 C->Hands->SetStoryPose(RH,HandQ,LH,LQ,1.18f,LCurl,Weight,0.f);
}

void UDvorStake::Hit()
{
 ADvorCharacter* C=Hero.Get();ADvorEnemy* E=Victim.Get();UWorld* W=GetWorld();if(!C||!E||!W)return;
 bHit=true;
 const FVector Head=VictimHead();HeadAtHit=Head;
 // the leg stays where it went in: a prop fixed to the bone of the head, exactly where the hand held it
 UStaticMeshComponent* Held=C->MeleeKit?C->MeleeKit->GetWeaponMesh(EDvorKitWeapon::ChairLeg):nullptr;
 auto* Sk=Cast<USkeletalMeshComponent>(E->GetBodyComp());
 if(Held&&Sk)
 {
  const FTransform HeldXf=Held->GetComponentTransform();
  const FVector Tip=C->Camera->GetComponentTransform().TransformPosition(GripHit+RotHit.Quaternion().RotateVector(FVector(LegTip,0.f,0.f)));
  TipError=float(FVector::Dist(Tip,Head));
  LegProp=NewObject<UStaticMeshComponent>(E,TEXT("StakeInHead"));
  LegProp->SetStaticMesh(Held->GetStaticMesh());
  for(int32 M=0;M<Held->GetNumMaterials();++M)LegProp->SetMaterial(M,Held->GetMaterial(M));
  LegProp->SetCollisionEnabled(ECollisionEnabled::NoCollision);LegProp->SetCanEverAffectNavigation(false);LegProp->SetCastShadow(true);
  LegProp->SetMobility(EComponentMobility::Movable);
  LegProp->SetupAttachment(Sk,TEXT("Head"));
  LegProp->RegisterComponent();
  LegProp->SetWorldTransform(HeldXf);
  LegProp->AttachToComponent(Sk,FAttachmentTransformRules::KeepWorldTransform,TEXT("Head"));
  FDvorGore::CopyBlood(Held,LegProp);
  // where the hand's grip is on that prop: the hands hold on to it while the body folds
  const FTransform PivotWorld(C->Camera->GetComponentTransform().TransformRotation(RotHit.Quaternion()),C->Camera->GetComponentTransform().TransformPosition(GripHit));
  PivotInProp=PivotWorld.GetRelativeTransform(HeldXf);
  TipInProp=HeldXf.InverseTransformPosition(Tip);
  bLegLeft=true;
  C->MeleeKit->Lose(EDvorKitWeapon::ChairLeg);
 }
 // blood: on the fur, up into the face of the hero, forward over the notice and the wall, on the floor
 FDvorGore::AddBlood(Sk,Head,15.f,.3f);
 if(LegProp)FDvorGore::AddBlood(LegProp,Head,9.f,.3f,22.f);
 const FVector Up(0,0,1),ToWall(0,-1,0);
 if(auto* FX=W->SpawnActor<ADvorBloodFX>(Head,FRotator::ZeroRotator)){FX->Burst(Up*320.f-ToWall*90.f,Sk,44,E);++BloodBursts;}
 if(auto* FX=W->SpawnActor<ADvorBloodFX>(Head,FRotator::ZeroRotator)){FX->Burst(ToWall*300.f+Up*120.f,nullptr,30,E);++BloodBursts;}
 FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorStakeBlood),false,C);Q.AddIgnoredActor(E);
 for(int32 I=0;I<7;++I)
 {
  const FVector D=(ToWall+FVector(FMath::FRandRange(-.5f,.5f),0.f,FMath::FRandRange(-.7f,.35f))).GetSafeNormal();
  FHitResult H;
  if(W->LineTraceSingleByChannel(H,Head,Head+D*260.f,ECC_Visibility,Q))ADvorBloodFX::SplatAt(this,H,FMath::FRandRange(26.f,70.f),true);
 }
 if(C->MeleeKit){C->MeleeKit->ScreenBlood=FMath::Max(C->MeleeKit->ScreenBlood,.9f);C->MeleeKit->AddScreenSplat(1.f,4);++C->MeleeKit->Hits;}
 if(C->Hands)if(UMeshComponent* Arms=C->Hands->GetArmsMesh())FDvorGore::AddBlood(Arms,C->Hands->GetBoneWorld(TEXT("hand_r")),9.f,.2f);
 if(C->MeleeFlesh)UGameplayStatics::PlaySoundAtLocation(this,C->MeleeFlesh,Head,1.f,.72f);
 if(C->MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,C->MeleeHard,Head,.9f,.5f);
 E->AddFlinch(ToWall,30.f);
 Shake=1.f;C->HitMarkerTime=.18f;
 // the blow freezes for a moment
 if(bSlow){bSlow=false;}
 UGameplayStatics::SetGlobalTimeDilation(this,.06f);bStop=true;StopUntil=FPlatformTime::Seconds()+.09;
 UE_LOG(LogTemp,Display,TEXT("DVOR_STAKE hit head=%s tip_error=%.1f leg_left=%d flight=%.2f leap=%.0f drop=%.0f max_speed=%.0f"),*Head.ToCompactString(),TipError,bLegLeft?1:0,FlightSeconds,LeapCm,DropCm,MaxSpeed);
}

void UDvorStake::Kill()
{
 ADvorCharacter* C=Hero.Get();ADvorEnemy* E=Victim.Get();if(!C||!E||E->IsDown())return;
 // the body is the game's own now: the last of its life goes with a blow straight down at the head - it is not thrown
 // anywhere, it drops where it knelt and stays as a corpse (with the leg in it)
 E->bHeld=false;E->Health=1.f;
 const FVector Head=E->BoneWorld(TEXT("Head"),70.f);
 FHitResult H;H.ImpactPoint=Head;H.Location=Head;H.ImpactNormal=FVector(0,0,1);
 FDvorDismember::PendingKind=4;
 UGameplayStatics::ApplyPointDamage(E,5.f,FVector(0.f,-.45f,-.89f),H,C->GetController(),C,nullptr);   // down and a little into the wall: it slides down it
 bVictimDown=E->IsDown();
 if(bVictimDown&&C->MeleeKit)++C->MeleeKit->Kills;
 // it has already sagged against the wall: it stays exactly so (a rag doll started from this folded pose bursts apart
 // and goes down the stairs). A later blow or kick wakes it like any other corpse.
 if(bVictimDown)E->FreezeCorpse();
 UE_LOG(LogTemp,Display,TEXT("DVOR_STAKE kill down=%d leg_gap=%.1f"),bVictimDown?1:0,LegHeadGap());
}

void UDvorStake::Finish()
{
 ADvorCharacter* C=Hero.Get();if(!C)return;
 if(bStop||bSlow){UGameplayStatics::SetGlobalTimeDilation(this,1.f);bStop=bSlow=false;}
 if(C->MeleeKit){C->MeleeKit->FovZoom=0.f;if(C->MeleeKit->HasKnife())C->MeleeKit->Equip(EDvorKitWeapon::Knife);}
 if(C->Hands)C->Hands->ClearStoryPose();
 C->SetActorLocation(StandLoc,false,nullptr,ETeleportType::TeleportPhysics);
 C->SetActorEnableCollision(true);
 const FRotator Last=RotNow.Rotator();
 if(auto* PC=Cast<APlayerController>(C->GetController()))PC->SetControlRotation(FRotator(FMath::Clamp(float(Last.Pitch),-60.f,30.f),Last.Yaw,0.f));
 C->Camera->SetRelativeLocationAndRotation(FVector(0,0,C->EyeHeight),FRotator::ZeroRotator);C->Camera->bUsePawnControlRotation=true;
 C->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
 PromptKey=PromptIcon=-1;PromptRing=-1.f;
 SetPhase(Done);
 UE_LOG(LogTemp,Display,TEXT("DVOR_STAKE done hit=%d leg_left=%d victim_down=%d tugs=%d bursts=%d tip_error=%.1f leg_gap=%.1f has_leg=%d"),bHit?1:0,bLegLeft?1:0,bVictimDown?1:0,Tugs,BloodBursts,TipError,LegHeadGap(),C->MeleeKit&&C->MeleeKit->HasLeg()?1:0);
}

void UDvorStake::TickStake(float Dt)
{
 ADvorCharacter* C=Hero.Get();if(!C||Phase==Off||Phase==Done)return;
 SceneT+=Dt;
 if(bStop&&FPlatformTime::Seconds()>=StopUntil){UGameplayStatics::SetGlobalTimeDilation(this,1.f);bStop=false;}
 PoseVictim(Dt);
 if(Phase==Armed)return;
 PhaseT+=Dt;PromptKey=PromptIcon=-1;PromptRing=-1.f;
 auto* PC=Cast<APlayerController>(C->GetController());
 const FVector Head=VictimHead();
 const FVector PrevEye=EyeNow;
 FVector Grip=GripHeld;FQuat Pivot=RotHeld.Quaternion();bool bReverse=false;float Butt=0.f,HandW=1.f;const FVector* RailHand=nullptr;
 const FVector Rail(RailEye.X-19.f,StRailY+1.f,StRailTop+3.f);
 float Fov=0.f;
 switch(Phase)
 {
 case Peek:
 {
  PeekSeconds+=Dt;
  // one step into the doorway; the eyes find the furry over the railing. Then the look is the player's, within reason.
  const float U=StSm(PhaseT/TPeekIn);
  EyeNow=FMath::Lerp(EyeFrom,PeekEye,U)+FVector(0.f,0.f,1.6f*FMath::Sin(PI*U)*FMath::Sin(PhaseT*9.f));
  FRotator Aim=(Head-EyeNow).Rotation();Aim.Pitch-=6.f;      // the furry stands above the key prompt
  if(PC)
  {
   const FRotator CR=PC->GetControlRotation();
   const float Y=FMath::Clamp(FMath::FindDeltaAngleDegrees(float(Aim.Yaw),float(CR.Yaw)),-34.f,34.f),Pi=FMath::Clamp(FRotator::NormalizeAxis(CR.Pitch)-float(Aim.Pitch),-18.f,22.f);
   PC->SetControlRotation(FRotator(Aim.Pitch+Pi,Aim.Yaw+Y,0.f));
   RotNow=FQuat::Slerp(RotFrom,PC->GetControlRotation().Quaternion(),U);
  }
  if(Cue(0,.5f))Say(*VictimName,TEXT("«Уважаемые жильцы! Прививка — это не больно»… Ровненько. Красота."),4.2f);
  if(Cue(1,4.9f))Say(TEXT("Серёга"),TEXT("Красота, блядь."),1.9f);
  if(PhaseT>.9f)
  {
   PromptKey=DvorHud::KeyF;PromptIcon=DvorHud::Club;PromptRing=.5f+.5f*FMath::Sin(SceneT*5.f);
   if((PC&&PC->WasInputKeyJustPressed(EKeys::F))||(bSelfPaced&&PhaseT>10.f))
   {
    EyeFrom=EyeNow;RotFrom=RotNow;
    C->SetActorEnableCollision(false);          // over the railing and onto the furry: the capsule touches nothing till he stands again
    SetPhase(Run);
    for(int32 I=0;I<2;++I)if(C->StepSounds.IsValidIndex(5+I)&&C->StepSounds[5+I])UGameplayStatics::PlaySoundAtLocation(this,C->StepSounds[5+I],EyeNow-FVector(0,0,150),.7f,1.1f+.1f*I,.16f*I);
   }
  }
  break;
 }
 case Run:
 {
  // two fast steps to the railing; the leg goes up and back, the left hand reaches for the rail
  const float U=FMath::Clamp(PhaseT/TRun,0.f,1.f),A=U*U;
  EyeNow=FMath::Lerp(EyeFrom,RailEye,A)+FVector(0.f,0.f,-2.4f*FMath::Abs(FMath::Sin(PI*2.f*U)));
  RotNow=FQuat::Slerp(RotFrom,FRotator(-24.f,-93.f,-2.f).Quaternion(),StSm(U));
  Grip=FMath::Lerp(GripHeld,GripAway,StSm(U));Pivot=FQuat::Slerp(RotHeld.Quaternion(),RotAway.Quaternion(),StSm(U));
  if(U>.45f)RailHand=&Rail;
  Fov=-5.f*U;
  if(PhaseT>=TRun){EyeFrom=EyeNow;RotFrom=RotNow;SetPhase(Vault);if(C->MeleeSwing)UGameplayStatics::PlaySoundAtLocation(this,C->MeleeSwing,EyeNow,.5f,.6f);}
  break;
 }
 case Vault:
 {
  // over the rail on the left hand: up, across, the view tips down onto the furry
  const float U=FMath::Clamp(PhaseT/TVault,0.f,1.f),S=StSm(U);
  EyeNow=FMath::Lerp(EyeFrom,ApexEye,S)+FVector(0.f,0.f,14.f*FMath::Sin(PI*U));
  RotNow=FQuat::Slerp(RotFrom,FRotator(-44.f,-95.f,-7.f).Quaternion(),S);
  Grip=GripAway;Pivot=RotAway.Quaternion();
  RailHand=&Rail;Fov=-5.f-4.f*U;
  if(PhaseT>=TVault)
  {
   // the flight: it leaves the rail going a little up and falls onto the furry; the end of the flight is where the point of
   // the stake, held in front of the chest, meets the head
   const FQuat HitRot=FRotator(HitPitch,(Head-ApexEye).Rotation().Yaw,0.f).Quaternion();
   ImpactEye=Head-HitRot.RotateVector(GripHit+RotHit.Quaternion().RotateVector(FVector(LegTip,0.f,0.f)));
   EyeFrom=ApexEye+FVector(0.f,0.f,0.f);RotFrom=RotNow;EyeFrom=EyeNow;
   DropCm=float(EyeFrom.Z-ImpactEye.Z);LeapCm=float(FVector::Dist2D(EyeFrom,ImpactEye));
   FlyUp=45.f;
   FlyLen=(FlyUp+FMath::Sqrt(FlyUp*FlyUp+1960.f*FMath::Max(10.f,DropCm)))/980.f;
   FlightSeconds=0.f;
   SetPhase(Fly);
  }
  break;
 }
 case Fly:
 {
  FlightSeconds+=Dt;
  const float T=FMath::Min(PhaseT,FlyLen),U=T/FlyLen;
  // the head sways over the notice: the end of the flight goes with it
  ImpactEye=Head-FRotator(HitPitch,(Head-ApexEye).Rotation().Yaw,0.f).Quaternion().RotateVector(GripHit+RotHit.Quaternion().RotateVector(FVector(LegTip,0.f,0.f)));
  const FVector Flat=FMath::Lerp(EyeFrom,ImpactEye,U);
  // free fall from the rail; the last of it is pulled onto the head exactly
  const float Z=float(EyeFrom.Z)+FlyUp*T-490.f*T*T;
  EyeNow=FVector(Flat.X,Flat.Y,FMath::Lerp(Z,float(ImpactEye.Z),StSm((U-.7f)/.3f)));
  const FQuat HitRot=FRotator(HitPitch,(Head-ApexEye).Rotation().Yaw,0.f).Quaternion();
  RotNow=FQuat::Slerp(RotFrom,HitRot,StSm(U*1.15f))*FQuat(FVector(1,0,0),FMath::DegreesToRadians(2.5f*FMath::Sin(PhaseT*11.f)*(1.f-U)));
  // the leg comes over the head point down in both hands and goes down with the whole weight
  const float Down=StSm((U-.18f)/.82f);
  Grip=FMath::Lerp(GripUp,GripHit,Down*Down);Pivot=FQuat::Slerp(RotUp.Quaternion(),RotHit.Quaternion(),Down);
  bReverse=true;Butt=StSm((U-.1f)/.3f);HandW=StSm(U/.16f);
  Fov=-9.f*(1.f-StSm((U-.75f)/.25f))-2.f;
  // the last moment hangs
  if(!bSlow&&FlyLen-T<.15f){bSlow=true;UGameplayStatics::SetGlobalTimeDilation(this,FMath::Clamp(CvStakeSlow.GetValueOnGameThread(),.1f,1.f));}
  if(PhaseT>=FlyLen)
  {
   EyeNow=ImpactEye;RotNow=HitRot;Grip=GripHit;Pivot=RotHit.Quaternion();
   C->Camera->SetWorldLocationAndRotation(EyeNow,RotNow);
   if(C->MeleeKit)C->MeleeKit->SetCinematicGrip(Grip,Pivot.Rotator());
   Hit();
   EyeFrom=EyeNow;RotFrom=RotNow;Fold=0.f;TugNow=0.f;
   SetPhase(Plunge);
  }
  break;
 }
 case Plunge:
 case Tug:
 {
  // he rides the folding body down to its knees against the wall, both hands on the leg; then pulls at it - twice
  if(Phase==Plunge)Fold=StSm(PhaseT/(TPlunge*.9f));
  else
  {
   const float Was=TugNow;
   TugNow=StBump(PhaseT,.3f,.72f)+StBump(PhaseT,.92f,1.36f);
   for(int32 K=0;K<2;++K)
   {
    const float Peak=K==0?.51f:1.14f;
    if(PhaseT>=Peak&&PhaseT-Dt<Peak)
    {
     ++Tugs;
     const FVector At=VictimHead();
     if(auto* FX=GetWorld()->SpawnActor<ADvorBloodFX>(At,FRotator::ZeroRotator)){FX->Spurt(FVector(FMath::FRandRange(-60.f,60.f),90.f,190.f),9,Victim.Get());++BloodBursts;}
     if(C->MeleeFlesh)UGameplayStatics::PlaySoundAtLocation(this,C->MeleeFlesh,At,.75f,1.15f+.1f*K);
     if(C->MeleeKit)C->MeleeKit->AddScreenSplat(.6f,1);
     Shake=FMath::Max(Shake,.45f);
    }
   }
   if(Cue(0,.2f))Say(TEXT("Серёга"),TEXT("Отдай."),1.f);
   if(Cue(1,.86f))Say(TEXT("Серёга"),TEXT("Отдай, сука!"),1.2f);
   if(Cue(2,1.45f))Say(TEXT("Серёга"),TEXT("…Ладно. Оставь себе."),2.6f);
   (void)Was;
  }
  const FVector HeadNow=VictimHead();
  // he comes down behind it and a little to its left: the head and the leg in it are seen past the ears
  EyeNow=HeadNow+(ImpactEye-HeadAtHit)+FVector(-8.f*Fold,4.f*Fold+2.f*TugNow,2.f*Fold+3.f*TugNow);
  EyeNow.Y=FMath::Max(EyeNow.Y,double(StWallY+52.f));EyeNow.Z=FMath::Max(EyeNow.Z,double(StLowZ+96.f));
  RotNow=FQuat(FVector::UpVector,FMath::DegreesToRadians(9.f*Fold))*RotFrom*FQuat(FVector(0,1,0),FMath::DegreesToRadians(8.f*Fold-2.5f*TugNow));
  // the hands hold on to the leg that is in the head now
  if(LegProp)
  {
   const FTransform PivotNow=PivotInProp*LegProp->GetComponentTransform();
   const FTransform Cam(RotNow,EyeNow);
   Grip=Cam.InverseTransformPosition(PivotNow.GetLocation());Pivot=Cam.InverseTransformRotation(PivotNow.GetRotation());
  }
  else{Grip=GripHit;Pivot=RotHit.Quaternion();}
  bReverse=true;Butt=1.f;
  HandW=Phase==Tug?1.f-StSm((PhaseT-1.45f)/.28f):1.f;
  Fov=-2.f;
  if(Phase==Plunge&&PhaseT>=TPlunge){SetPhase(Tug);}
  else if(Phase==Tug&&PhaseT>=TTug){EyeFrom=EyeNow;RotFrom=RotNow;Sag=0.f;SetPhase(Rise);}
  break;
 }
 case Rise:
 {
  // up on his feet beside the body, without the leg: the eyes stay on it. Let go, the furry sags against the wall and
  // is a corpse from then on.
  Sag=StSm(PhaseT/.55f);
  if(Cue(0,.6f))Kill();
  const float U=FMath::Clamp(PhaseT/TRise,0.f,1.f),S=StSm(U);
  const FVector StandEye=StandLoc+FVector(0.f,0.f,C->EyeHeight);
  EyeNow=FMath::Lerp(EyeFrom,StandEye,S)+FVector(0.f,0.f,-3.f*FMath::Sin(PI*U));
  const FVector LookAt=LegProp?LegProp->GetComponentLocation():Head;
  FRotator Aim=(LookAt-StandEye).Rotation();Aim.Pitch=FMath::Clamp(float(Aim.Pitch),-58.f,-12.f);Aim.Roll=0.f;
  RotNow=FQuat::Slerp(RotFrom,Aim.Quaternion(),S);
  HandW=0.f;Fov=-2.f*(1.f-S);
  if(PhaseT>=TRise){C->Camera->SetWorldLocationAndRotation(EyeNow,RotNow);Finish();return;}
  break;
 }
 default:break;
 }
 // the blow shakes the view, less and less
 Shake=FMath::Max(0.f,Shake-Dt*2.6f);
 const FQuat ShakeQ=FRotator(1.6f*Shake*FMath::Sin(SceneT*47.f),1.1f*Shake*FMath::Sin(SceneT*39.f+1.f),2.2f*Shake*FMath::Sin(SceneT*31.f+2.f)).Quaternion();
 C->Camera->bUsePawnControlRotation=false;
 C->Camera->SetWorldLocationAndRotation(EyeNow,RotNow*ShakeQ);
 if(Dt>1e-4f)MaxSpeed=FMath::Max(MaxSpeed,float(FVector::Dist(EyeNow,PrevEye))/Dt);
 // the capsule goes with the eyes (no sweep: the railing is vaulted, the furry is landed on)
 if(Phase>=Run)C->SetActorLocation(EyeNow-FVector(0.f,0.f,C->EyeHeight),false,nullptr,ETeleportType::TeleportPhysics);
 if(C->MeleeKit)
 {
  C->MeleeKit->FovZoom=Fov;
  if(!bLegLeft)C->MeleeKit->SetCinematicGrip(Grip,Pivot.Rotator());
 }
 SetHands(Grip,Pivot,bReverse,Butt,HandW,RailHand);
}
