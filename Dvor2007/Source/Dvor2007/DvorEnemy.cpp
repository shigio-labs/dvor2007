#include "DvorEnemy.h"
#include "DvorBlendAnim.h"
#include "DvorLoco.h"
#include "DvorCharacter.h"
#include "DvorBloodFX.h"
#include "DvorThrownBottle.h"
#include "DvorDrivableCar.h"
#include "DvorKnockable.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "NavigationPath.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "EngineUtils.h"
#include "DvorGore.h"
#include "Engine/DamageEvents.h"
#include "Sound/SoundBase.h"
#include "DvorDismember.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<float> CVarGoreSeverChance(TEXT("dvor.gore.severchance"), -1.f,
 TEXT("Chance that a killing blow to a limb or the head severs it. -1 = by weapon (bullet 0.5-0.6, heavy swing 0.2-0.45, knife 0.12-0.35)."));

static TAutoConsoleVariable<int32> CVarAnimLoco(TEXT("dvor.anim.loco"), 1,
 TEXT("1: enemies move on the measured walk/run loops (stage 39). 0: the old single walk clip at any speed (for comparison)."));
static TAutoConsoleVariable<int32> CVarAnimFootIK(TEXT("dvor.anim.footik"), 1,
 TEXT("1: each foot of a moving enemy follows the ground under it (steps, kerbs)."));

ADvorEnemy::ADvorEnemy()
{
 Capsule->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
 Tags.Add(TEXT("DvorEnemy"));WalkSpeed=330;AnimWalkSpeed=330;RecoverSeconds=100000;bPersistentCorpse=true;
 Tint=FLinearColor::White;Tint2=FLinearColor::White;
 HeldBottle=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HeldBottle"));
 HeldBottle->SetupAttachment(Body,TEXT("RightHand"));HeldBottle->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 HeldBottle->SetCanEverAffectNavigation(false);HeldBottle->SetVisibility(false);
}
void ADvorEnemy::BeginPlay()
{
 Super::BeginPlay();Body->SetAnimInstanceClass(UDvorBlendAnim::StaticClass());Health=MaxHealth;HomeLoc=GetActorLocation();
 Body->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
 Body->bEnableUpdateRateOptimizations=false;Body->PrimaryComponentTick.AddPrerequisite(this,PrimaryActorTick);
 DodgeSide=(Seed%2)?1.f:-1.f;SenseT=(Seed%9)*.025f;PathT=SenseT;SpecialCool=.7f+(Seed%4)*.2f;
 if(IsCat()){
  HeldBottle->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/beer_bottle_empty_nolabel/SM_beer_bottle_empty_nolabel.SM_beer_bottle_empty_nolabel")));
  ADvorThrownBottle::FitBottle(HeldBottle);HeldBottle->SetRelativeRotation(FRotator(10,0,85));
 }
 Play(IdleAnim,true);
 FDvorDismember::CanSever(this);   // stage 36: build the parts of this species now, not at the first kill
 // stage 39: the measured walk and run loops of this species; the standing clip stays the species' own
 Loco=FDvorLoco::Get(Body);
 if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))A->SetLocomotion(Loco,IdleAnim,Seed*31+int32(GetUniqueID()%977));
}
void ADvorEnemy::RelocateForTest(const FVector& P)
{
 BreakHold();SetActorLocation(P,false,nullptr,ETeleportType::TeleportPhysics);HomeLoc=P;GroundZ=P.Z;
 Route.Reset();PathT=0;MoveVelocity=FVector::ZeroVector;ActualSpeed=0;ActualVel=FVector::ZeroVector;YawRate=0;PreviousSpeed=0;StuckT=0;bToeValid=false;
 MaxMeshOffset=0;MaxSpeedChange=0;LocomotionChanges=0;Alert=false;CanSee=false;SenseT=0;
 StaggerT=0;CoolT=.15f;SpecialCool=.7f;LostT=0;ReflankT=0;Action=EAction::None;AttackT=-1;HeldBottle->SetVisibility(false);
 Play(IdleAnim,true,1,0,.1f,true);
}
void ADvorEnemy::Play(UAnimSequence* Anim,bool Loop,float Rate,float Start,float Blend,bool Force)
{
 if(!Anim)return;bool Restart=Playing!=Anim||Force;Playing=Anim;
 if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))A->PlayClip(Anim,Loop,Rate,Blend,Restart,Start);
}
void ADvorEnemy::AlertAt(const FVector& Position,bool Rally)
{if(IsDown())return;Alert=true;LostT=0;LastKnown=Position;if(Rally)BuffRemaining=8;}
bool ADvorEnemy::Sight(const AActor* Target) const
{
 if(!Target)return false;FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemySight),false,this);Q.AddIgnoredActor(Target);
 for(const auto& Other:Peds)if(Other.IsValid())Q.AddIgnoredActor(Other.Get());
 FHitResult H;return !GetWorld()->LineTraceSingleByChannel(H,GetActorLocation()+FVector(0,0,40),Target->GetActorLocation()+FVector(0,0,35),ECC_Visibility,Q);
}
bool ADvorEnemy::ClearTravel(const FVector& From,const FVector& To) const
{
 FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemyTravel),false,this);
 if(TargetPlayer.IsValid())Q.AddIgnoredActor(TargetPlayer.Get());
 for(const auto& Other:Peds)if(Other.IsValid())Q.AddIgnoredActor(Other.Get());
 FHitResult H;
 // Feet clearance permits a kerb; the upper capsule rejects fences, cars and door frames.
 return !GetWorld()->SweepSingleByChannel(H,From+FVector(0,0,20),FVector(To.X,To.Y,From.Z+20),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(32,68),Q);
}
FVector ADvorEnemy::NavigationDirection(const FVector& Goal,float Dt)
{
 PathT-=Dt;const FVector Here=GetActorLocation();
 if(PathT<=0){
  PathT=.65f+(Seed%5)*.035f;Route.Reset();RouteIndex=1;
  if(!ClearTravel(Here,Goal)){
   if(auto* Path=UNavigationSystemV1::FindPathToLocationSynchronously(this,Here,Goal))if(Path->IsValid())Route=Path->PathPoints;
   ++PathQueries;
  }
 }
 // Reach narrow corners before turning. A 65 cm arrival radius cut straight
 // through the playground slide/fence even though the navmesh route was valid.
 while(Route.IsValidIndex(RouteIndex)&&FVector::Dist2D(Here,Route[RouteIndex])<18){
  if(Route.IsValidIndex(RouteIndex+1)&&!ClearTravel(Here,Route[RouteIndex+1]))break;
  ++RouteIndex;
 }
 return ((Route.IsValidIndex(RouteIndex)?Route[RouteIndex]:Goal)-Here).GetSafeNormal2D();
}
void ADvorEnemy::MoveGround(const FVector& Velocity,float Dt)
{
 const FVector Before=GetActorLocation();float Left=FMath::Min(Dt,.2f);
 while(Left>SMALL_NUMBER){
  float Step=FMath::Min(Left,1.f/60.f);Left-=Step;FVector Delta=Velocity*Step;FHitResult Hit;
  SetActorLocation(GetActorLocation()+Delta,true,&Hit);
  if(Hit.bBlockingHit){
   bool Stepped=false;
   // At a low kerb the rounded capsule gives a sloped contact normal even when
   // the actual obstacle face is vertical. Use the surface normal and foot height.
   if(!Hit.bStartPenetrating&&Hit.ImpactNormal.Z<.7f&&Hit.ImpactPoint.Z-(GetActorLocation().Z-90)<=26
    &&Hit.GetActor()&&!Hit.GetActor()->IsA<ADvorPedestrian>()&&!Hit.GetActor()->IsA<APawn>()){
    FVector At=GetActorLocation();FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemyStep),false,this);FHitResult Up,Across,Down;
    auto Shape=FCollisionShape::MakeCapsule(33,88);FVector Ahead=Delta.GetSafeNormal2D()*38;
    if(!GetWorld()->SweepSingleByChannel(Up,At,At+FVector(0,0,26),FQuat::Identity,ECC_Pawn,Shape,Q)
     &&!GetWorld()->SweepSingleByChannel(Across,At+FVector(0,0,26),At+FVector(0,0,26)+Ahead,FQuat::Identity,ECC_Pawn,Shape,Q)
     &&GetWorld()->LineTraceSingleByChannel(Down,At+Ahead+FVector(0,0,26),At+Ahead-FVector(0,0,105),ECC_WorldStatic,Q)
     &&Down.ImpactNormal.Z>.7f&&Down.ImpactPoint.Z+90-At.Z<=26&&Down.ImpactPoint.Z+90>At.Z+2){
      SetActorLocation(At+FVector(0,0,Down.ImpactPoint.Z+91-At.Z),false);GroundZ=GetActorLocation().Z;
      SetActorLocation(GetActorLocation()+Delta,true);Stepped=true;
    }
   }
   if(!Stepped){FVector Slide=FVector::VectorPlaneProject(Delta*(1-Hit.Time),Hit.Normal);SetActorLocation(GetActorLocation()+FVector(Slide.X,Slide.Y,0),true);}
  }
 }
 GroundT-=Dt;
 if(GroundT<=0){
  // A centre-only ray drops the feet back below a kerb while the capsule rim is
  // still crossing it, leaving the actor penetrating the edge on the next tick.
  FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemyFloor),false,this);
  if(TargetPlayer.IsValid())Q.AddIgnoredActor(TargetPlayer.Get());
  for(const auto& Other:Peds)if(Other.IsValid())Q.AddIgnoredActor(Other.Get());
  const FVector At=GetActorLocation();FHitResult Floor;
  if(GetWorld()->SweepSingleByChannel(Floor,At+FVector(0,0,30),At-FVector(0,0,90),FQuat::Identity,
   ECC_Pawn,FCollisionShape::MakeCapsule(34,90),Q)&&!Floor.bStartPenetrating&&Floor.Normal.Z>.65f)
   GroundZ=Floor.Location.Z+1;
  GroundT=.10f;
 }
 FVector Loc=GetActorLocation();Loc.Z=FMath::FInterpTo(Loc.Z,GroundZ,Dt,18);SetActorLocation(Loc,false);
 float Speed=FVector::Dist2D(Before,Loc)/FMath::Max(Dt,.001f);
 ActualSpeed=FMath::FInterpTo(ActualSpeed,Speed,Dt,9);Travelled+=FVector::Dist2D(Before,Loc);
 ActualVel=FMath::VInterpTo(ActualVel,FVector(Loc.X-Before.X,Loc.Y-Before.Y,0.f)/FMath::Max(Dt,.001f),Dt,20.f);
 MaxSpeedChange=FMath::Max(MaxSpeedChange,FMath::Abs(Speed-PreviousSpeed));PreviousSpeed=Speed;
 if(Velocity.Size2D()>70&&Speed<20)StuckT+=Dt;else StuckT=FMath::Max(0.f,StuckT-Dt*2);
 if(StuckT>.5f){PathT=0;StuckT=0;++StuckCount;DodgeSide=-DodgeSide;}
}
void ADvorEnemy::AnimateMovement(float Dt,const FVector& Facing)
{
 bLocoFrame=true;
 auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance());
 if(!Loco||!A||CVarAnimLoco.GetValueOnGameThread()==0){AnimateMovementOld(Dt,Facing);return;}
 if(ActualSpeed>28){IdleT=0;if(!bMoving){bMoving=true;++LocomotionChanges;}}
 else if(ActualSpeed<12){IdleT+=Dt;if(IdleT>.22f&&bMoving){bMoving=false;++LocomotionChanges;}}
 // what the body really does over the ground, in its own frame (mesh space: x = left, y = forward)
 const FRotator R(0.f,GetActorRotation().Yaw,0.f);
 const FVector F=R.Vector(),Rt=FRotationMatrix(R).GetScaledAxis(EAxis::Y);
 FVector2D Mesh(-FVector::DotProduct(ActualVel,Rt),FVector::DotProduct(ActualVel,F));
 // turning on the spot it steps round instead of spinning on its soles
 if(ActualSpeed<30.f&&FMath::Abs(YawRate)>50.f)Mesh+=FVector2D(YawRate>0.f?-20.f:20.f,40.f);
 A->DriveLocomotion(Mesh,.22f);
 A->LocoTilt=LeanTilt;
 AnimationRate=A->LocoRate;
 if(CVarAnimFootIK.GetValueOnGameThread()!=0)TickFeet();else A->LocoGround[0]=A->LocoGround[1]=0.f;
}
void ADvorEnemy::TurnTo(float WantYaw,float Dt,float MaxRate)
{
 // eases into the turn and out of it; the body leans into it while it runs
 const float Cur=GetActorRotation().Yaw,Delta=FMath::FindDeltaAngleDegrees(Cur,WantYaw);
 YawRate=FMath::FInterpTo(YawRate,FMath::Clamp(Delta*8.f,-MaxRate,MaxRate),Dt,14.f);
 float Step=YawRate*Dt;if(FMath::Abs(Step)>FMath::Abs(Delta))Step=Delta;
 SetActorRotation(FRotator(0.f,Cur+Step,0.f));
 const float Run=Loco?FMath::Clamp(ActualSpeed/FMath::Max(1.f,Loco->JogSpeed),0.f,1.2f):0.f;
 LeanTilt=FMath::FInterpTo(LeanTilt,FMath::Clamp(-YawRate*.035f*Run,-9.f,9.f),Dt,6.f);
}
void ADvorEnemy::TickFeet()
{
 // the ground under each foot against the floor the capsule stands on: steps and kerbs lift or drop the foot
 auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance());if(!A||!bToeValid)return;
 const float Floor=GetActorLocation().Z-Capsule->GetUnscaledCapsuleHalfHeight();
 FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemyFeet),false,this);
 for(int32 S=0;S<2;++S)
 {
  FHitResult H;const FVector At(ToePrev[S].X,ToePrev[S].Y,Floor);float Off=0.f;
  if(GetWorld()->LineTraceSingleByChannel(H,At+FVector(0,0,45.f),At-FVector(0,0,45.f),ECC_WorldStatic,Q)&&H.ImpactNormal.Z>.5f)Off=H.ImpactPoint.Z-Floor-1.f;
  A->LocoGround[S]=FMath::Abs(Off)<2.5f?0.f:FMath::Clamp(Off,-24.f,24.f);
 }
}
void ADvorEnemy::TickSlide(float Dt,bool bMeasure)
{
 // Foot-slide meter. A foot counts as standing once its toe AND its ankle have both stayed for 0.06 s close to the lowest
 // heights they reach - the foot lies flat (a toe alone is low all through the swing of a walk). Those heights are slowly
 // forgotten, so any clip set finds its own floor. What the toe then travels over the ground is slide.
 if(Dt<=1e-4f||!Body)return;
 static const FName Toes[2]={TEXT("LeftToeBase"),TEXT("RightToeBase")},Ankles[2]={TEXT("LeftFoot"),TEXT("RightFoot")};
 const float Floor=GetActorLocation().Z-Capsule->GetUnscaledCapsuleHalfHeight();
 const bool bCount=bToeValid&&bMeasure&&ActualSpeed>40.f;
 // steady: no turn and no change of pace for a third of a second
 const float YawNow=GetActorRotation().Yaw,Turn=FMath::Abs(FMath::FindDeltaAngleDegrees(MeterYaw,YawNow))/Dt;
 const bool bEven=Turn<20.f&&FMath::Abs(ActualSpeed-MeterSpeed)<ActualSpeed*.06f+6.f;
 SteadyT=bEven?SteadyT+Dt:0.f;MeterYaw=YawNow;MeterSpeed=FMath::FInterpTo(MeterSpeed,ActualSpeed,Dt,4.f);
 const bool bSteady=bCount&&SteadyT>.35f;
 for(int32 S=0;S<2;++S)
 {
  const FVector P=Body->GetSocketLocation(Toes[S]);const float Z=P.Z-Floor;
  const float ZA=Body->GetSocketLocation(Ankles[S]).Z-Floor;
  ToeLow[S]=FMath::Min(ToeLow[S]+Dt*3.f,Z);AnkleLow[S]=FMath::Min(AnkleLow[S]+Dt*3.f,ZA);
  ToeLowT[S]=Z<ToeLow[S]+1.8f&&ZA<AnkleLow[S]+2.5f?ToeLowT[S]+Dt:0.f;
  if(bCount&&ToeLowT[S]>.06f)
  {
   const float D=FVector::Dist2D(P,ToePrev[S]);
   SlideDist+=D;PlantTime+=Dt;
   if(bSteady){SteadyDist+=D;SteadyPlant+=Dt;}
  }
  ToePrev[S]=P;
 }
 if(bCount){SlideMoveTime+=Dt;SlideTravel+=ActualSpeed*Dt;}
 if(bSteady){SteadyTime+=Dt;SteadyTravel+=ActualSpeed*Dt;}
 FloorPrev=Floor;bToeValid=true;
}
void ADvorEnemy::Drive(const TArray<FVector>& Track,int32 First,float Speed,float FaceOffsetDeg)
{
 BreakHold();Action=EAction::None;AttackT=-1;StaggerT=0;Alert=false;HeldBottle->SetVisibility(false);
 bDrive=Track.Num()>1;DriveTrack=Track;DriveIdx=Track.Num()>0?FMath::Abs(First)%Track.Num():0;DriveSpeed=Speed;DriveFace=FaceOffsetDeg;
}
void ADvorEnemy::TickDrive(float Dt)
{
 CombatState=TEXT("drive");
 if(DriveTrack.Num()<2){bDrive=false;return;}
 FVector To=DriveTrack[DriveIdx]-GetActorLocation();To.Z=0.f;
 if(To.Size()<80.f){DriveIdx=(DriveIdx+1)%DriveTrack.Num();To=DriveTrack[DriveIdx]-GetActorLocation();To.Z=0.f;}
 const FVector Way=To.GetSafeNormal();
 MoveVelocity=FMath::VInterpConstantTo(MoveVelocity,Way*DriveSpeed,Dt,950.f);
 MoveGround(MoveVelocity,Dt);
 const float FaceYaw=Way.Rotation().Yaw+DriveFace;
 if(Loco&&CVarAnimLoco.GetValueOnGameThread()!=0)TurnTo(FaceYaw,Dt,300.f);
 else SetActorRotation(FRotator(0.f,FMath::FixedTurn(GetActorRotation().Yaw,FaceYaw,Dt*260.f),0.f));
 FrenzyWant=FMath::Abs(DriveFace)<45.f?.7f:.2f;
 AnimateMovement(Dt,FRotator(0.f,FaceYaw,0.f).Vector());
}
void ADvorEnemy::AnimateMovementOld(float Dt,const FVector& Facing)
{
 if(ActualSpeed>28){IdleT=0;if(!bMoving){bMoving=true;++LocomotionChanges;}}
 else if(ActualSpeed<12){IdleT+=Dt;if(IdleT>.22f&&bMoving){bMoving=false;++LocomotionChanges;}}
 if(!bMoving){Play(IdleAnim,true,1,0,.16f);return;}
 float Dot=FVector::DotProduct(MoveVelocity,Facing);
 if(Dot<-40)bBackpedal=true;else if(Dot>25)bBackpedal=false;
 UAnimSequence* Clip=bBackpedal&&RetreatAnim?RetreatAnim.Get():WalkAnim.Get();
 float Nominal=bBackpedal&&RetreatAnim?130.f:AnimWalkSpeed;
 float Desired=FMath::Clamp(ActualSpeed/FMath::Max(1.f,Nominal),.65f,1.45f);
 AnimationRate=FMath::FInterpTo(AnimationRate,Desired,Dt,4);
 Play(Clip,true,AnimationRate*(bBackpedal&&!RetreatAnim?-1.f:1.f),0,.12f);
}
bool ADvorEnemy::IsBusyAttacking() const
{return Action==EAction::Melee||Action==EAction::Pounce||Action==EAction::Charge||Action==EAction::Grab||Action==EAction::Slam;}
int32 ADvorEnemy::AttackersNearPlayer() const
{
 int32 N=0;for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
  if(*It!=this&&!It->IsDown()&&It->IsBusyAttacking()&&TargetPlayer.IsValid()&&FVector::Dist2D(It->GetActorLocation(),TargetPlayer->GetActorLocation())<1100)++N;
 return N;
}
void ADvorEnemy::StartAction(EAction New,UAnimSequence* Anim,float Start,float End,float Contact,float Rate)
{
 Action=New;ActionT=0;ActionLength=FMath::Max(.4f,(End-Start)/Rate);ContactT=(Contact-Start)/Rate;
 bActionHit=false;bReleased=false;MoveVelocity=FVector::ZeroVector;AttackT=0;Delivered=false;
 ActionFrom=GetActorLocation();ActionTarget=TargetPlayer.IsValid()?TargetPlayer->GetActorLocation():LastKnown;
 ActionDir=(ActionTarget-ActionFrom).GetSafeNormal2D();
 // stage 39: the body turns into the action over a few frames instead of snapping to it
 if(Loco&&CVarAnimLoco.GetValueOnGameThread()!=0&&!ActionDir.IsNearlyZero()){SnapYaw=ActionDir.Rotation().Yaw;SnapT=.12f;}else SetActorRotation(ActionDir.Rotation());
 Play(Anim,false,Rate,Start,.075f,true);if(New!=EAction::Melee)++Specials;
 if(New==EAction::Throw){HeldBottle->SetVisibility(true);CombatState=TEXT("throw");}
 else if(New==EAction::Scream)CombatState=TEXT("scream");
 else if(New==EAction::Pounce)CombatState=TEXT("pounce");
 else if(New==EAction::Charge)CombatState=TEXT("charge_windup");
 else if(New==EAction::Slam)CombatState=TEXT("slam");
 else if(New==EAction::Grab)CombatState=TEXT("grab");
 else if(New==EAction::Dodge)CombatState=TEXT("dodge");
 else CombatState=TEXT("windup");
 UE_LOG(LogTemp,Display,TEXT("DVOR_ROLE %s action=%s"),*GetActorNameOrLabel(),*CombatState);
}
void ADvorEnemy::FinishAction(float Recovery)
{Action=EAction::None;AttackT=-1;CoolT=Recovery;PathT=0;ActualSpeed=0;ActualVel=FVector::ZeroVector;YawRate=0;HeldBottle->SetVisibility(false);CombatState=TEXT("recover");Play(IdleAnim,true,1,0,.12f);}
bool ADvorEnemy::StrikePlayer(float Damage,float Reach,float Push,bool Radial)
{
 ADvorCharacter* P=TargetPlayer.Get();if(!P||P->CombatHealth<=0||P->IsInCar()||P->IsLying())return false;
 FVector To=P->GetActorLocation()-GetActorLocation();
 if(To.Size2D()>Reach+34||FMath::Abs(To.Z)>125||!Sight(P))return false;
 if(!Radial&&FVector::DotProduct(ActionDir,To.GetSafeNormal2D())<.65f)return false;
 if(!Radial){
  FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemyStrike),false,this);FHitResult H;
  FVector Start=GetActorLocation()+FVector(0,0,22)+ActionDir*25;
  // The committed blow must reach the player's capsule before a prop, wall or another fighter.
  if(!GetWorld()->SweepSingleByChannel(H,Start,Start+ActionDir*(Reach+10),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(28),Q)||H.GetActor()!=P)return false;
 }
 if(Radial&&P->GetCharacterMovement()->IsFalling()&&P->GetActorLocation().Z>GetActorLocation().Z+45)return false;
 int32 Before=P->Blocks;const int32 ParriedBefore=ParriedCount;P->ReceiveMeleeDamage(Damage,this,!Radial);
 if(ParriedCount!=ParriedBefore)return false;   // stage 35: parried - no hit, no push
 ++HitsGiven;
 if(Push>0&&P->Blocks==Before)P->ReceiveCombatImpulse(To.GetSafeNormal2D()*Push+FVector(0,0,Radial?90:45),Radial?.35f:.16f);
 return P->Blocks==Before;
}
void ADvorEnemy::RallyPack()
{
 ++Calls;FVector Pos=TargetPlayer.IsValid()?TargetPlayer->GetActorLocation():LastKnown;int32 Count=0;
 for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
  if(*It!=this&&!It->IsDown()&&FVector::DistSquared(GetActorLocation(),It->GetActorLocation())<=3500.f*3500.f){It->AlertAt(Pos,true);++Count;}
 if(auto* S=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/S24/S_HordeCall.S_HordeCall")))UGameplayStatics::PlaySoundAtLocation(this,S,GetActorLocation(),.65f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_ROLE rally %s allies=%d duration=8"),*GetActorNameOrLabel(),Count);
}
void ADvorEnemy::ReleaseBottle(ADvorCharacter* P)
{
 HeldBottle->SetVisibility(false);FVector From=Body->GetSocketLocation(TEXT("RightHand"))+GetActorForwardVector()*18;
 From.Z=FMath::Max(From.Z,GetActorLocation().Z+20);
 FActorSpawnParameters SP;SP.Owner=this;SP.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
 if(auto* B=GetWorld()->SpawnActor<ADvorThrownBottle>(From,FRotator::ZeroRotator,SP)){
  float Flight=FMath::Clamp(FVector::Dist2D(From,P->GetActorLocation())/1050.f,.55f,1.55f);
  FVector Target=P->GetCar()?P->GetCar()->GetActorLocation():P->GetActorLocation()+FVector(0,0,15)+P->GetVelocity().GetClampedToMaxSize(400)*Flight*.45f;
  B->Launch((Target-From)/Flight+FVector(0,0,490*Flight));++Projectiles;
 }
}
void ADvorEnemy::BreakHold()
{
 if(TargetPlayer.IsValid())TargetPlayer->ReleaseGrab(this);
 if(Action==EAction::Grab){Action=EAction::None;AttackT=-1;StaggerT=.85f;CoolT=1.2f;Play(HitAnim,false,1,0,.06f,true);}
}
void ADvorEnemy::TickAction(float Dt,ADvorCharacter* P)
{
 ActionT+=Dt;AttackT=ActionT;
 if(Action==EAction::Dodge){
  float V=FMath::Sin(FMath::Clamp(ActionT/.42f,0.f,1.f)*PI)*380;MoveGround(TacticDir*V,Dt);
  if(ActionT>.60f){FinishAction(.10f);return;}
 }else if(Action==EAction::Pounce){
  constexpr float Launch=.4f,Flight=.80f;
  if(ActionT>Launch&&ActionT-Dt<Launch+Flight){
   float U=FMath::Clamp((ActionT-Launch)/Flight,0.f,1.f);FVector Dest=FMath::Lerp(ActionFrom,ActionTarget,U);Dest.Z=ActionFrom.Z+4*140*U*(1-U);
   FHitResult H;SetActorLocation(Dest,true,&H);
   if(!bActionHit&&FVector::Dist2D(GetActorLocation(),P->GetActorLocation())<135&&FMath::Abs(GetActorLocation().Z-P->GetActorLocation().Z)<110){int32 Before=HitsGiven;bool Landed=StrikePlayer(10,135,0);bActionHit=HitsGiven>Before;
    if(Landed&&!P->Grabber.IsValid()){StartAction(EAction::Grab,AttackAnim,AttackStartTime,AttackEndTime,AttackContactTime,AttackPlayRate);P->BeginGrab(this);return;}}
   if(H.bBlockingHit&&H.GetActor()!=P){UE_LOG(LogTemp,Display,TEXT("DVOR_ROLE pounce obstacle=%s"),*GetNameSafe(H.GetActor()));ActionT=Launch+Flight;}
  }
  if(ActionT>=Launch+Flight){MoveGround(FVector::ZeroVector,Dt);CombatState=TEXT("pounce_recover");}
 }else if(Action==EAction::Charge){
  if(ActionT>.50f){
   CombatState=TEXT("charge");
   FVector Before=GetActorLocation();MoveGround(ActionDir*(IsBear()?620.f:780.f),Dt);
   if(Loco&&CVarAnimLoco.GetValueOnGameThread()!=0){FrenzyWant=1.f;LookWant=1.f;ReachWant=IsBear()?0.f:.8f;AnimateMovement(Dt,ActionDir);}
   else Play(ChargeAnim?ChargeAnim.Get():WalkAnim.Get(),true,1.15f,0,.08f);
   if(FVector::Dist2D(P->GetActorLocation(),GetActorLocation())<125&&Sight(P)){
    if(IsBear()){StrikePlayer(20,145,620);FinishAction(1.1f);return;}
    int32 Blocks=P->Blocks,HitsBefore=HitsGiven;StrikePlayer(6,145,0);
    if(HitsGiven==HitsBefore){FinishAction(.8f);return;}
    if(P->Blocks>Blocks){FinishAction(1);StaggerT=.6f;Play(HitAnim,false,1,0,.06f,true);return;}
    StartAction(EAction::Grab,SpecialAnim,SpecialStart,SpecialEnd,SpecialContact,SpecialRate);P->BeginGrab(this);return;
   }
   if(FVector::Dist2D(Before,GetActorLocation())<Dt*90){FinishAction(1.4f);StaggerT=1.4f;Play(HitAnim,false,1,0,.08f,true);return;}
  }
 }else if(Action==EAction::Grab){
  if(!P->IsGrabbedBy(this)){FinishAction(1);return;}
  ActionLength=3.3f;SetActorRotation((P->GetActorLocation()-GetActorLocation()).GetSafeNormal2D().Rotation());
  if(ActionT>=3.2f){P->ReleaseGrab(this);StrikePlayer(16,165,420);FinishAction(1.3f);return;}
 }else if(Action==EAction::Throw){
  if(ActionT<ContactT*.55f){ActionDir=(P->GetActorLocation()-GetActorLocation()).GetSafeNormal2D();SetActorRotation(FMath::RInterpTo(GetActorRotation(),ActionDir.Rotation(),Dt,5));}
  if(!bReleased&&ActionT>=ContactT){bReleased=true;
   if(HeavyProp.IsValid()){auto* K=HeavyProp.Get();K->Body->SetSimulatePhysics(true);K->SetHeld(nullptr);
    FVector Target=P->GetCar()?P->GetCar()->GetActorLocation():P->GetActorLocation();float T=FMath::Clamp(FVector::Dist2D(K->GetActorLocation(),Target)/1100.f,.65f,1.8f);
    K->Throw(this,(Target-K->GetActorLocation())/T+FVector(0,0,490*T));HeavyProp.Reset();++Projectiles;
   }else if(Sight(P)||P->IsInCar())ReleaseBottle(P);else HeldBottle->SetVisibility(false);
  }
  if(HeavyProp.IsValid())HeavyProp->SetActorLocation(GetActorLocation()+GetActorForwardVector()*65+FVector(0,0,90+FMath::Sin(FMath::Clamp(ActionT/ContactT,0.f,1.f)*PI)*30));
 }else if(Action==EAction::Scream){
  if(!bReleased&&ActionT>=ContactT){bReleased=true;RallyPack();}
 }else if(Action==EAction::Slam){
  if(!bReleased&&ActionT>=ContactT){
   bReleased=true;StrikePlayer(22,280,370,true);TArray<FOverlapResult> O;FCollisionQueryParams Q(SCENE_QUERY_STAT(SlamProps),false,this);
   GetWorld()->OverlapMultiByObjectType(O,GetActorLocation(),FQuat::Identity,FCollisionObjectQueryParams(ECC_PhysicsBody),FCollisionShape::MakeSphere(280),Q);
   for(auto& H:O)if(auto* C=H.GetComponent())if(C->IsSimulatingPhysics())C->AddRadialImpulse(GetActorLocation()-FVector(0,0,90),280,170,ERadialImpulseFalloff::RIF_Linear,true);
  }
 }else if(Action==EAction::Melee){
  CombatState=ActionT<ContactT?TEXT("windup"):TEXT("recover");
  if(ActionT<ContactT*.45f){FRotator R=(P->GetActorLocation()-GetActorLocation()).Rotation();R.Pitch=0;SetActorRotation(FMath::RInterpTo(GetActorRotation(),R,Dt,4));ActionDir=GetActorForwardVector();}
  if(!bActionHit&&ActionT>=ContactT){bActionHit=true;StrikePlayer(AttackDamage,AttackRange,IsBear()?330.f:65.f);}
 }
 if(ActionT>=ActionLength){bool Pounced=Action==EAction::Pounce;FinishAction(Pounced?1.2f:AttackCooldown);}
}
void ADvorEnemy::Tick(float Dt)
{
 {
  // stage 39: measure what the last frame showed, then let the chase shaping fade unless this tick asks for it again
  const bool bWasLoco=bLocoFrame;bLocoFrame=false;
  if(!IsDown()&&!bHeld)TickSlide(Dt,bWasLoco);
  LookA=FMath::FInterpTo(LookA,LookWant,Dt,4.f);ReachA=FMath::FInterpTo(ReachA,ReachWant,Dt,5.f);Frenzy=FMath::FInterpTo(Frenzy,FrenzyWant,Dt,3.f);
  LookWant=0.f;ReachWant=0.f;FrenzyWant=.2f;
  if(!bWasLoco){YawRate=FMath::FInterpTo(YawRate,0.f,Dt,10.f);LeanTilt=FMath::FInterpTo(LeanTilt,0.f,Dt,6.f);}
  if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance())){A->ChaseLookAlpha=IsDown()?0.f:LookA;A->LocoReachAlpha=ReachA;A->LocoFrenzy=Frenzy;}
 }
 if(!IsDown())TickFlinch(Dt);
 if(bHeld&&!IsDown()){CombatState=TEXT("held");MoveVelocity=FVector::ZeroVector;return;}   // stage 35: in the hero's grip
 if(IsDown()){CombatState=TEXT("down");HeldBottle->SetVisibility(false);BreakHold();Super::Tick(Dt);return;}
 ADvorCharacter* P=Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(this,0));if(!P)return;TargetPlayer=P;
 if(bDrive){TickDrive(Dt);return;}
 CoolT=FMath::Max(0.f,CoolT-Dt);SpecialCool=FMath::Max(0.f,SpecialCool-Dt);DodgeCool=FMath::Max(0.f,DodgeCool-Dt);
 BuffRemaining=FMath::Max(0.f,BuffRemaining-Dt);StaggerT=FMath::Max(0.f,StaggerT-Dt);
 SlipCool=FMath::Max(0.f,SlipCool-Dt);SlipT-=Dt;
 if(SlipT<=0.f)
 {
  SlipT=.12f;
  if(SlipCool<=0.f&&ActualSpeed>300.f&&StaggerT<=0.f&&!IsBear()&&FDvorGore::IsSlippery(GetWorld(),GetActorLocation()-FVector(0,0,88.f),62.f)&&Rng.FRand()<.4f)Slip();   // pools and heavy splats only
 }
 ReflankT=FMath::Max(0.f,ReflankT-Dt);
 FVector Hip=Body->GetComponentTransform().InverseTransformPosition(Body->GetSocketLocation(TEXT("Hips")));MaxMeshOffset=FMath::Max(MaxMeshOffset,Hip.Size2D());
 if(P->CombatHealth<=0||P->IsLying()){
  BreakHold();Alert=false;Action=EAction::None;AttackT=-1;HeldBottle->SetVisibility(false);Play(IdleAnim,true);return;
 }
 if(P->IsInCar()&&P->GetCar()){BreakHold();TickVehicle(Dt,P->GetCar(),P);return;}
 CarAttackT=-1;
 if(StaggerT>0){
  if(CombatState!=TEXT("parried")&&CombatState!=TEXT("stunned"))CombatState=bSlamming?TEXT("kicked"):TEXT("stagger");
  const FVector Before=GetActorLocation();MoveGround(RecoilVelocity,Dt);
  if(bSlamming)
  {
   // stage 35: flying into the wall after a kick - stopped short = the impact
   const float Want=RecoilVelocity.Size2D()*FMath::Min(Dt,.2f),Moved=FVector::Dist2D(Before,GetActorLocation());
   SlamT-=Dt;if(Want>4.f&&Moved<Want*.4f)SlamImpact();else if(SlamT<=0.f)bSlamming=false;
  }
  RecoilVelocity*=FMath::Exp(-(bSlamming?1.2f:8.f)*Dt);return;
 }
 // Stage 35: under «НЯ!» the furries see one of their own - they stop, turn and watch, until he hits somebody in front of them.
 if(P->IsKawaii()&&!bKawaiiProvoked)
 {
  BreakHold();if(Action!=EAction::None){Action=EAction::None;AttackT=-1;HeldBottle->SetVisibility(false);}
  MoveVelocity=FVector::ZeroVector;CombatState=TEXT("friend");
  FRotator Face=(P->GetActorLocation()-GetActorLocation()).Rotation();Face.Pitch=0;Face.Roll=0;
  SetActorRotation(FMath::RInterpTo(GetActorRotation(),Face,Dt,3.f));
  Play(IdleAnim,true);return;
 }
 if(!P->IsKawaii())bKawaiiProvoked=false;
 FVector To=P->GetActorLocation()-GetActorLocation();float Dist=To.Size2D();SenseT-=Dt;LostT+=Dt;
 if(SenseT<=0){
  SenseT=.16f;CanSee=FMath::Abs(To.Z)<220&&Sight(P);
  if(CanSee&&(Dist<AggroRange||Alert)){
   AlertAt(P->GetActorLocation());
   if(!bPackAlerted){
    bPackAlerted=true;
    for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)if(*It!=this&&FVector::Dist2D(It->GetActorLocation(),GetActorLocation())<9000)It->AlertAt(P->GetActorLocation());
   }
  }
 }
 // Engaged enemies follow a navigable last-known position instead of toggling at a home-distance boundary.
 if(LostT>18&&FVector::Dist2D(GetActorLocation(),LastKnown)<130)Alert=false;
 if(SnapT>0.f)
 {
  const float Cur=GetActorRotation().Yaw;
  SetActorRotation(FRotator(0.f,Cur+FMath::FindDeltaAngleDegrees(Cur,SnapYaw)*FMath::Clamp(Dt/SnapT,0.f,1.f),0.f));SnapT-=Dt;
  if(Action==EAction::None)SnapT=0.f;
 }
 if(Action!=EAction::None){TickAction(Dt,P);return;}
 if(!Alert){MoveVelocity=FVector::ZeroVector;CombatState=TEXT("idle");Play(IdleAnim,true);return;}
 FVector Fwd=To.GetSafeNormal2D(),Side(-Fwd.Y,Fwd.X,0);CloseT=Dist<280&&CanSee?CloseT+Dt:0;
 int32 Busy=AttackersNearPlayer();
 bool Aimed=CanSee&&FVector::DotProduct(P->Camera->GetForwardVector().GetSafeNormal2D(),-Fwd)>.90f;
 AimT=Aimed?AimT+Dt:0;
 if(EnemyRole==1&&DodgeCool<=0&&Dist<650&&Dist>125&&Aimed
  &&((P->StrikeTime>=0&&P->StrikeTime<.16f)||(P->bWeaponEquipped&&AimT>.8f))){
  TacticDir=Side*DodgeSide;if(!ClearTravel(GetActorLocation(),GetActorLocation()+TacticDir*170))TacticDir=-TacticDir;
  if(ClearTravel(GetActorLocation(),GetActorLocation()+TacticDir*170)){StartAction(EAction::Dodge,DodgeAnim,0,.65f,.3f,1);++Dodges;DodgeCool=2.5f;return;}
 }
 if(IsBear()&&SpecialCool<=0&&CanSee&&Dist>700&&Dist<2200&&TryHeavyThrow(P))return;
 if(SpecialCool<=0&&CanSee&&SpecialAnim){
  if(EnemyRole==5&&Dist<3000){StartAction(EAction::Scream,SpecialAnim,SpecialStart,SpecialEnd,SpecialContact,SpecialRate);SpecialCool=10;return;}
  if(IsCat()&&Dist>430&&Dist<1800){StartAction(EAction::Throw,SpecialAnim,SpecialStart,SpecialEnd,SpecialContact,SpecialRate);SpecialCool=3.3f;return;}
  if(EnemyRole==4&&Dist>380&&Dist<850&&Busy<2&&ClearTravel(GetActorLocation(),P->GetActorLocation())){
   StartAction(EAction::Pounce,SpecialAnim,SpecialStart,SpecialEnd,SpecialContact,SpecialRate);
   ActionLength=1.85f;ActionTarget=P->GetActorLocation()-Fwd*90;ActionTarget.Z=ActionFrom.Z;SpecialCool=5.5f;return;
  }
  if((EnemyRole==2||IsBear())&&Dist>380&&Dist<900&&Busy<2&&ClearTravel(GetActorLocation(),P->GetActorLocation())){StartAction(EAction::Charge,IdleAnim,0,1.6f,.5f,1);SpecialCool=6;return;}
  if(IsBear()&&CloseT>1.5f&&Busy<2){StartAction(EAction::Slam,SpecialAnim,SpecialStart,SpecialEnd,SpecialContact,SpecialRate);SpecialCool=6;CloseT=0;return;}
 }
 if(Dist<AttackRange&&CanSee&&CoolT<=0&&Busy<2&&FVector::DotProduct(GetActorForwardVector(),Fwd)>.78f){StartAction(EAction::Melee,AttackAnim,AttackStartTime,AttackEndTime,AttackContactTime,AttackPlayRate);return;}
 FVector MoveDir=NavigationDirection(LastKnown,Dt);float Speed=WalkSpeed*(BuffRemaining>0?1.15f:1.f);
 bool Waiting=CoolT>0||Busy>=2;CombatState=TEXT("approach");
 if(CanSee){
  if(IsCat()||EnemyRole==5){
   float Inner=IsCat()?650.f:1000.f,Outer=IsCat()?1000.f:1600.f;
   if(Dist<Inner)bRangedRetreat=true;else if(Dist>Outer)bRangedRetreat=false;
   if(bRangedRetreat){MoveDir=-Fwd+Side*DodgeSide*.25f;Speed=IsCat()?160.f:300.f;CombatState=TEXT("retreat");}
   else if(Dist<Outer+150){MoveDir=Side*DodgeSide;Speed=70;CombatState=TEXT("circle");}
  }else if(EnemyRole==0&&ReflankT>0&&Dist<650){MoveDir=(-Fwd*.65f+Side*DodgeSide*.65f).GetSafeNormal2D();Speed=300;CombatState=TEXT("reflank");}
  else if(Waiting&&Dist<330){MoveDir=Dist<215?-Fwd+Side*DodgeSide*.2f:Side*DodgeSide;Speed=EnemyRole==0?180.f:95.f;CombatState=TEXT("recover");}
  else if(Dist<AttackRange-5){MoveDir=FVector::ZeroVector;Speed=0;}
  else if((EnemyRole==0||EnemyRole==1)&&Dist<750&&Dist>220)MoveDir=(Fwd+Side*DodgeSide*.35f).GetSafeNormal2D();
 }
 FVector Separate=FVector::ZeroVector;
 for(const auto& O:Peds)if(auto* Other=Cast<ADvorEnemy>(O.Get()))if(!Other->IsDown()){
  FVector Away=GetActorLocation()-Other->GetActorLocation();float D=Away.Size2D();if(D<110&&D>1)Separate+=Away.GetSafeNormal2D()*(1-D/110.f)*.7f;
 }
 MoveDir=(MoveDir+Separate).GetClampedToMaxSize(1);
 if(!MoveDir.IsNearlyZero()&&!ClearTravel(GetActorLocation(),GetActorLocation()+MoveDir*95)){
  FVector Chosen=FVector::ZeroVector;
  for(float Angle:{65.f,90.f,115.f,-65.f,-90.f,-115.f}){
   FVector Candidate=MoveDir.RotateAngleAxis(Angle*DodgeSide,FVector::UpVector);
   if(ClearTravel(GetActorLocation(),GetActorLocation()+Candidate*110)){Chosen=Candidate;break;}
  }
  MoveDir=Chosen;
  // Replanning is throttled even when every candidate is blocked. Never run a path search every frame.
  if(MoveDir.IsNearlyZero())PathT=FMath::Min(PathT,.2f);
 }
 MoveVelocity=FMath::VInterpConstantTo(MoveVelocity,MoveDir*Speed,Dt,CanSee&&Dist<260?1800.f:950.f);
 MoveGround(MoveVelocity,Dt);FVector Face=(CanSee&&Dist<430)?Fwd:MoveVelocity.GetSafeNormal2D();if(Face.IsNearlyZero())Face=Fwd;
 if(Loco&&CVarAnimLoco.GetValueOnGameThread()!=0)
 {
  TurnTo(Face.Rotation().Yaw,Dt,FMath::Lerp(330.f,220.f,FMath::Clamp(ActualSpeed/500.f,0.f,1.f)));
  // the infected look: eyes on the prey, a harder run while it is in sight, hands out for it over the last metres
  const bool bChase=CombatState==TEXT("approach")&&CanSee;
  LookWant=CanSee?1.f:0.f;FrenzyWant=bChase?(BuffRemaining>0?1.f:.75f):.3f;
  ReachWant=bChase&&Dist<340.f&&Dist>100.f?FMath::Clamp((340.f-Dist)/150.f,0.f,1.f):0.f;
  if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))
  {
   const FTransform ToMesh=Body->GetComponentTransform();
   A->LocoReach=ToMesh.InverseTransformPosition(P->GetActorLocation()+FVector(0,0,30.f));
   A->ChaseLook=ToMesh.InverseTransformPosition(P->Camera?P->Camera->GetComponentLocation():P->GetActorLocation()+FVector(0,0,60.f));
  }
 }
 else SetActorRotation(FRotator(0,FMath::FixedTurn(GetActorRotation().Yaw,Face.Rotation().Yaw,Dt*260),0));
 AnimateMovement(Dt,Face);
}
float ADvorEnemy::TakeDamage(float Damage,const FDamageEvent& Event,AController* DamageInstigator,AActor* Causer)
{
 const int32 BlowKind=FDvorDismember::PendingKind;FDvorDismember::PendingKind=0;
 if(IsDown()||Damage<=0)return 0;Health=FMath::Max(0.f,Health-Damage);++HitsTaken;AlertAt(Causer?Causer->GetActorLocation():GetActorLocation());
 FVector Direction=Causer?(GetActorLocation()-Causer->GetActorLocation()).GetSafeNormal2D():GetActorForwardVector();
 FVector Impact=GetActorLocation()+FVector(0,0,35);
 if(Event.IsOfType(FPointDamageEvent::ClassID)){auto& Hit=static_cast<const FPointDamageEvent&>(Event);Impact=Hit.HitInfo.ImpactPoint;Direction=Hit.ShotDirection.GetSafeNormal();}
 bool Heavy=Damage>=30;
 if(const ADvorCharacter* Hero=Cast<ADvorCharacter>(Causer))if(Hero->IsKawaii())
 {
  // "ты не наш!" - the one who was hit and everybody close enough to see it turn on him again
  bKawaiiProvoked=true;
  for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)if(!It->IsDown()&&FVector::DistSquared(It->GetActorLocation(),GetActorLocation())<650.f*650.f)It->bKawaiiProvoked=true;
 }
 // Stage 35: the stain stays on the fur exactly where the hit landed (overlay spheres in bind-pose space), also on the corpse.
 FDvorGore::AddBlood(Body,Impact,Health<=0?16.f:(Heavy?13.f:9.f),Health<=0?.22f:.07f);
 if(EnemyRole==0&&Health<MaxHealth*.5f&&Rng.FRand()<.4f){ReflankT=2.5f;DodgeSide=-DodgeSide;}
 if(Health<=0){
  BreakHold();if(HeavyProp.IsValid()){HeavyProp->Body->SetSimulatePhysics(true);HeavyProp->SetHeld(nullptr);HeavyProp.Reset();}
  const FVector FallAxis=FVector::CrossProduct(FVector::UpVector,Direction.GetSafeNormal2D());
  KnockdownSpin(Direction*(Heavy?330.f:190.f)+FVector(0,0,85),FallAxis*125.f);
  CombatState=TEXT("down");
  // Stage 36: the killing blow may take a part of the body with it (bullet: head bursts or a limb flies; a heavy swing
  // knocks the head off; the knife cuts a paw).
  if(BlowKind!=4&&FDvorDismember::CanSever(this))
  {
   int32 Seg=FDvorDismember::SegmentAt(Body,Impact);
   if(Impact.Z>GetActorLocation().Z+52.f)Seg=EDvorSeg::Head;
   float Chance=0.f;bool Burst=false;
   if(BlowKind==1){Chance=Seg==EDvorSeg::Head?.6f:.5f;Burst=Seg==EDvorSeg::Head&&(!Causer||FVector::DistSquared(Causer->GetActorLocation(),GetActorLocation())<800.f*800.f||Rng.FRand()<.35f);}
   else if(BlowKind==3)Chance=Seg==EDvorSeg::Head?.45f:.2f;
   else if(BlowKind==2)Chance=Seg==EDvorSeg::Head?.12f:.35f;
   static const auto* Force=IConsoleManager::Get().FindConsoleVariable(TEXT("dvor.gore.severchance"));
   if(Force&&Force->GetFloat()>=0.f)Chance=Force->GetFloat();
   if(Seg>=0&&Rng.FRand()<Chance)FDvorDismember::Sever(this,Seg,Direction,BlowKind==1?520.f:400.f,Burst);
  }
 }
 else if((!IsBear()||Damage>=60)&&!(Action==EAction::Grab&&Damage<30)){
  BreakHold();if(HeavyProp.IsValid()){HeavyProp->Body->SetSimulatePhysics(true);HeavyProp->SetHeld(nullptr);HeavyProp.Reset();}Action=EAction::None;AttackT=-1;MoveVelocity=FVector::ZeroVector;HeldBottle->SetVisibility(false);CoolT=Heavy?.9f:.5f;StaggerT=Heavy?.58f:.30f;
  Play(HitAnim,false,Heavy?1.05f:1.2f,0,.045f,true);RecoilVelocity=Direction.GetSafeNormal2D()*(Heavy?200.f:85.f);
  AddFlinch(Direction,Heavy?24.f:14.f);
 }else MoveGround(Direction.GetSafeNormal2D()*70,.06f);
 if(auto* FX=GetWorld()->SpawnActor<ADvorBloodFX>(Impact,FRotator::ZeroRotator))FX->Burst(Direction*(Heavy?330.f:180.f),Health<=0?Body.Get():nullptr,Heavy?20:12,this);
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT hit %s damage=%.0f hp=%.0f"),*GetName(),Damage,Health);return Damage;
}

// ---------------------------------------------------------------- stage 35: reactions
void ADvorEnemy::AddFlinch(const FVector& WorldDir,float Degrees)
{
 const FVector D=WorldDir.GetSafeNormal2D();if(D.IsNearlyZero())return;
 // torso + head kick away along D, a damped spring brings them back (no clip needed, stacks with the hit clip)
 FlinchDirW=FlinchDeg>1.f?(FlinchDirW*FlinchDeg+D*Degrees).GetSafeNormal2D():D;
 FlinchVel+=Degrees*13.f;
}
void ADvorEnemy::TickFlinch(float Dt)
{
 const float D=FMath::Min(Dt,1.f/30.f),K=130.f,C=2.f*FMath::Sqrt(K)*.5f;
 FlinchVel+=(-K*FlinchDeg-C*FlinchVel)*D;FlinchDeg+=FlinchVel*D;
 if(FMath::Abs(FlinchDeg)<.02f&&FMath::Abs(FlinchVel)<.2f){FlinchDeg=0.f;FlinchVel=0.f;}
 MaxFlinch=FMath::Max(MaxFlinch,FMath::Abs(FlinchDeg));
 if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))
 {
  A->FlinchDir=Body->GetComponentTransform().InverseTransformVectorNoScale(FlinchDirW);
  A->FlinchDeg=FMath::Clamp(FlinchDeg,-40.f,40.f);
 }
}
void ADvorEnemy::Slip()
{
 if(IsDown()||SlipCool>0.f)return;
 SlipCool=5.f;++Slips;
 BreakHold();Action=EAction::None;AttackT=-1;HeldBottle->SetVisibility(false);CoolT=1.2f;StaggerT=1.3f;
 const FVector Run=MoveVelocity.GetSafeNormal2D().IsNearlyZero()?GetActorForwardVector().GetSafeNormal2D():MoveVelocity.GetSafeNormal2D();
 RecoilVelocity=Run*FMath::Clamp(ActualSpeed*1.15f,380.f,640.f);MoveVelocity=FVector::ZeroVector;   // the feet go on without him
 Play(HitAnim,false,.8f,0,.05f,true);AddFlinch(-Run,36.f);
 FDvorGore::AddBlood(Body,GetActorLocation()-FVector(0,0,55.f)+Run*12.f,13.f,.06f);
 if(auto* Pl=Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(this,0)))Pl->OnEnemySlip(this);
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT slip %s speed=%.0f slips=%d"),*GetName(),ActualSpeed,Slips);
}
void ADvorEnemy::Shove(const FVector& PushDir,bool bStrong)
{
 if(IsDown())return;
 BreakHold();++ShovedCount;
 if(HeavyProp.IsValid()&&bStrong){HeavyProp->Body->SetSimulatePhysics(true);HeavyProp->SetHeld(nullptr);HeavyProp.Reset();}
 Action=EAction::None;AttackT=-1;MoveVelocity=FVector::ZeroVector;HeldBottle->SetVisibility(false);bSlamming=false;
 const bool Big=IsBear();
 CoolT=FMath::Max(CoolT,bStrong?.8f:.35f);
 const bool Stunned=StaggerT>.6f;   // parried / slammed: the push adds distance, never shortens the stun
 if(bStrong){if(!Stunned)Play(HitAnim,false,1.15f,0,.05f,true);StaggerT=FMath::Max(StaggerT,Big?.25f:.6f);RecoilVelocity=PushDir.GetSafeNormal2D()*(Big?90.f:300.f);}
 else{StaggerT=FMath::Max(StaggerT,.18f);RecoilVelocity=PushDir.GetSafeNormal2D()*120.f;}
 if(!Stunned)CombatState=TEXT("stagger");
 AddFlinch(PushDir,bStrong?(Big?8.f:18.f):8.f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT shoved %s strong=%d"),*GetName(),bStrong?1:0);
}
void ADvorEnemy::Parried(const FVector& PushDir)
{
 if(IsDown())return;
 BreakHold();++ParriedCount;bSlamming=false;
 Action=EAction::None;AttackT=-1;MoveVelocity=FVector::ZeroVector;HeldBottle->SetVisibility(false);
 StaggerT=IsBear()?.8f:1.35f;CoolT=FMath::Max(CoolT,1.6f);RecoilVelocity=PushDir.GetSafeNormal2D()*140.f;
 Play(HitAnim,false,.8f,0,.05f,true);AddFlinch(PushDir,22.f);CombatState=TEXT("parried");
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT parried %s"),*GetName());
}
void ADvorEnemy::Kicked(const FVector& PushDir)
{
 if(IsDown())return;
 BreakHold();Action=EAction::None;AttackT=-1;MoveVelocity=FVector::ZeroVector;HeldBottle->SetVisibility(false);
 const FVector D=PushDir.GetSafeNormal2D();const FVector At=GetActorLocation();
 FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemyKicked),false,this);
 if(TargetPlayer.IsValid())Q.AddIgnoredActor(TargetPlayer.Get());
 for(TActorIterator<ADvorPedestrian> It(GetWorld());It;++It)Q.AddIgnoredActor(*It);
 FHitResult Knee,Chest,Floor;
 const bool bKnee=GetWorld()->SweepSingleByChannel(Knee,At-FVector(0,0,45),At-FVector(0,0,45)+D*150.f,FQuat::Identity,ECC_WorldStatic,FCollisionShape::MakeSphere(22.f),Q);
 const bool bChest=GetWorld()->SweepSingleByChannel(Chest,At+FVector(0,0,35),At+FVector(0,0,35)+D*150.f,FQuat::Identity,ECC_WorldStatic,FCollisionShape::MakeSphere(26.f),Q);
 // what is beyond: floor level 90 cm past the low obstacle (or 120 cm ahead when nothing is hit)
 const float Ahead=bKnee?Knee.Distance+90.f:120.f;
 const FVector Probe=At+D*Ahead;
 const bool bFloor=GetWorld()->LineTraceSingleByChannel(Floor,Probe+FVector(0,0,60),Probe-FVector(0,0,400),ECC_WorldStatic,Q);
 const float Drop=bFloor?(At.Z-90.f)-Floor.ImpactPoint.Z:400.f;
 const FVector Spin=FVector::CrossProduct(FVector::UpVector,D)*160.f;
 if(!bChest&&Drop>140.f)
 {
  // over the railing / off the edge: it does not end well
  ++KickedOver;if(TargetPlayer.IsValid())++TargetPlayer->KickedOver;
  UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT kicked_over %s drop=%.0f railing=%d"),*GetName(),Drop,bKnee?1:0);
  Health=0.f;CombatState=TEXT("down");
  KnockdownSpin(D*560.f+FVector(0,0,bKnee?330.f:180.f),Spin);
  return;
 }
 if(bChest&&Chest.Distance<150.f)
 {
  // into the wall: fly until the contact, then the slam (damage, blood on the wall, stun)
  bSlamming=true;SlamT=.45f;StaggerT=.6f;RecoilVelocity=D*880.f;CoolT=FMath::Max(CoolT,1.5f);
  CombatState=TEXT("kicked");Play(HitAnim,false,1.1f,0,.04f,true);AddFlinch(D,26.f);
  UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT kicked_wall %s dist=%.0f"),*GetName(),Chest.Distance);
  return;
 }
 // open floor: a long stumble back
 StaggerT=FMath::Max(StaggerT,.75f);RecoilVelocity=D*(IsBear()?160.f:430.f);CoolT=FMath::Max(CoolT,1.2f);
 CombatState=TEXT("stagger");AddFlinch(D,30.f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT kicked_floor %s"),*GetName());
}
void ADvorEnemy::SlamImpact()
{
 bSlamming=false;++WallSlams;
 const FVector D=RecoilVelocity.GetSafeNormal2D();
 FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemySlam),false,this);
 for(TActorIterator<ADvorPedestrian> It(GetWorld());It;++It)Q.AddIgnoredActor(*It);
 if(TargetPlayer.IsValid())Q.AddIgnoredActor(TargetPlayer.Get());
 FHitResult H;const FVector Head=GetActorLocation()+FVector(0,0,45);
 if(GetWorld()->LineTraceSingleByChannel(H,Head,Head+D*90.f,ECC_Visibility,Q))
 {
  ADvorBloodFX::SplatAt(this,H,FMath::FRandRange(60.f,95.f),true);
  if(auto* FX=GetWorld()->SpawnActor<ADvorBloodFX>(H.ImpactPoint-D*12.f,FRotator::ZeroRotator))FX->Burst(-D*160.f+FVector(0,0,60),nullptr,14,this);
  FDvorGore::AddBlood(Body,H.ImpactPoint,12.f,.1f);
 }
 if(TargetPlayer.IsValid())
 {
  if(auto* S=TargetPlayer->MeleeHard.Get())UGameplayStatics::PlaySoundAtLocation(this,S,Head,.9f,.7f);
  if(auto* S=TargetPlayer->MeleeFlesh.Get())UGameplayStatics::PlaySoundAtLocation(this,S,Head,.8f,.8f);
  ++TargetPlayer->WallSlams;
 }
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT wall_slam %s"),*GetName());
 UGameplayStatics::ApplyDamage(this,34.f,TargetPlayer.IsValid()?TargetPlayer->GetController():nullptr,TargetPlayer.Get(),nullptr);
 if(IsDown())return;
 StaggerT=1.4f;RecoilVelocity=-D*70.f;CombatState=TEXT("stunned");AddFlinch(-D,30.f);
}

// ---------------------------------------------------------------- stage 35: knife takedown victim
void ADvorEnemy::BeginHeld(const FVector& TowardHero)
{
 if(IsDown())return;
 BreakHold();Action=EAction::None;AttackT=-1;StaggerT=0.f;bSlamming=false;MoveVelocity=RecoilVelocity=FVector::ZeroVector;HeldBottle->SetVisibility(false);
 if(HeavyProp.IsValid()){HeavyProp->Body->SetSimulatePhysics(true);HeavyProp->SetHeld(nullptr);HeavyProp.Reset();}
 bHeld=true;CombatState=TEXT("held");
 Capsule->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);   // pulled chest to chest with the hero
 Play(HitAnim,false,.55f,0,.08f,true);
 if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))
 {
  // held off by the collar and arched back: the chest is open to the knife, the head out of the way
  A->BendForward=Body->GetComponentTransform().InverseTransformVectorNoScale(-TowardHero.GetSafeNormal2D());A->BendDegrees=11.f;A->BendAlpha=1.f;
 }
}
void ADvorEnemy::EndHeld()
{
 if(!bHeld)return;
 bHeld=false;
 Capsule->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
 if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))A->BendAlpha=0.f;
}
bool ADvorEnemy::IsUnawareOf(const FVector& Point) const
{
 if(IsDown())return false;
 const FVector To=(Point-GetActorLocation()).GetSafeNormal2D();
 return !Alert||FVector::DotProduct(GetActorForwardVector(),To)<.2f;
}
FVector ADvorEnemy::BoneWorld(const TCHAR* Bone,float FallbackZ) const
{
 return Body&&Body->GetBoneIndex(Bone)!=INDEX_NONE?Body->GetSocketLocation(Bone):GetActorLocation()+FVector(0,0,FallbackZ);
}
