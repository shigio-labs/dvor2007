#pragma once
#include "CoreMinimal.h"
#include "DvorPedestrian.h"
#include "DvorEnemy.generated.h"

/** Local melee encounter: sight, approach/flank, readable wind-up, hit recovery and ragdoll. */
UCLASS()
class DVOR2007_API ADvorEnemy : public ADvorPedestrian
{
 GENERATED_BODY()
public:
 ADvorEnemy();
 virtual void BeginPlay() override;
 virtual void Tick(float Dt) override;
 virtual float TakeDamage(float Damage, const FDamageEvent& Event, AController* DamageInstigator, AActor* Causer) override;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float MaxHealth=90.f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AggroRange=1300.f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AttackDamage=12.f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AttackRange=145.f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float Windup=.65f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AttackCooldown=1.8f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") int32 EnemyRole=0;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") TObjectPtr<UAnimSequence> AttackAnim;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") TObjectPtr<UAnimSequence> HitAnim;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AttackStartTime=0.f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AttackEndTime=1.3f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AttackContactTime=.5f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AttackPlayRate=1.f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") TObjectPtr<UAnimSequence> RetreatAnim;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") TObjectPtr<UAnimSequence> SpecialAnim;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") TObjectPtr<UAnimSequence> ChargeAnim;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") TObjectPtr<UAnimSequence> DodgeAnim;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float SpecialStart=0.f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float SpecialEnd=2.f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float SpecialContact=.7f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float SpecialRate=1.f;
 float Health=90.f;
 int32 HitsGiven=0,HitsTaken=0;
 int32 Specials=0,Projectiles=0,Calls=0,Dodges=0,PathQueries=0,LocomotionChanges=0;
 float ActualSpeed=0.f,AnimationRate=1.f,BuffRemaining=0.f;
 float MaxMeshOffset=0.f,MaxSpeedChange=0.f;
 FVector LastKnown=FVector::ZeroVector;
 FString CombatState=TEXT("idle");
 void RelocateForTest(const FVector& P);
 void AlertAt(const FVector& Position,bool bRally=false);
 void BreakHold();
 bool IsAlerted() const { return Alert; }
 bool IsBusyAttacking() const;
 /** Stage 35 reactions: L4D shove (interrupts, staggers), parried blow (long stun, open for a finisher), kick into the
  *  environment (wall slam / over a railing / down a drop / long push) and a procedural flinch of the torso and head. */
 void Shove(const FVector& PushDir,bool bStrong);
 void Parried(const FVector& PushDir);
 void Kicked(const FVector& PushDir);
 void AddFlinch(const FVector& WorldDir,float Degrees);
 bool IsStunned() const { return !IsDown()&&StaggerT>.45f; }
 /** The raccoon doctor: his paws carry the syringe (a lot of «Гармония» per touch). */
 bool IsDoctor() const { return BodyMesh&&BodyMesh->GetName().Contains(TEXT("raccoon")); }
 /** Seconds until a committed melee blow lands (-1 when none is coming). Tests time the parry with it. */
 float TimeToContact() const { return Action==EAction::Melee&&!bActionHit?ContactT-ActionT:-1.f; }
 int32 ShovedCount=0,ParriedCount=0,WallSlams=0,KickedOver=0;
 /** Stage 36 "скользкая кровь": a runner that steps into a big blood mark loses his feet - slides on, arms out, open for a blow. */
 void Slip();
 int32 Slips=0;float SlipCool=0.f,SlipT=0.f;
 /** Stage 35: under the craft beer the furries take the hero for one of their own; a blow in front of them ends it for the witnesses. */
 bool bKawaiiProvoked=false;
 /** Stage 35 knife takedown: the victim is held in front of the hero (no AI, bent by the grip) until the last stab. */
 void BeginHeld(const FVector& TowardHero);
 void EndHeld();
 bool IsHeld() const { return bHeld; }
 bool IsHeavy() const { return IsBear(); }
 /** True when the hero at Point is outside the victim's field of attention (behind or to the side, or it is not alerted). */
 bool IsUnawareOf(const FVector& Point) const;
 FVector BoneWorld(const TCHAR* Bone,float FallbackZ) const;
 bool bHeld=false;
 bool IsKawaiiFriend() const { return !IsDown()&&CombatState==TEXT("friend"); }
 float MaxFlinch=0.f;
 // ---------------------------------------------------------------- stage 39: movement the feet can follow
 /** The species' measured walk and run loops (null: the old single walk clip is used). */
 const struct FDvorLocoSet* Loco=nullptr;
 FVector ActualVel=FVector::ZeroVector;
 float YawRate=0.f,LeanTilt=0.f,Frenzy=0.f,ReachA=0.f,LookA=0.f;
 /** Foot-slide meter: how far a toe that stands on the ground travels over it. 0 = the foot is planted. */
 float SlideDist=0.f,PlantTime=0.f,SlideMoveTime=0.f,SlideTravel=0.f;
 /** The same while the body goes straight at an even pace (a standing foot pivots whenever the body turns). */
 float SteadyDist=0.f,SteadyPlant=0.f,SteadyTime=0.f,SteadyTravel=0.f;
 float GetSlide() const { return PlantTime>.05f?SlideDist/PlantTime:0.f; }                      // cm/s
 float GetSlideSpeed() const { return SlideMoveTime>.05f?SlideTravel/SlideMoveTime:0.f; }     // cm/s of the body meanwhile
 float GetSteadySlide() const { return SteadyPlant>.05f?SteadyDist/SteadyPlant:0.f; }
 float GetSteadySpeed() const { return SteadyTime>.05f?SteadyTravel/SteadyTime:0.f; }
 void ResetSlide(){SlideDist=PlantTime=SlideMoveTime=SlideTravel=SteadyDist=SteadyPlant=SteadyTime=SteadyTravel=0.f;}
 /** Test drive: round a closed track of way points at a fixed speed, the body turned by FaceOffset from the way it goes
  *  (0 runs forward, 90 steps sideways, 180 backs away). No fighting meanwhile. */
 void Drive(const TArray<FVector>& Track,int32 First,float Speed,float FaceOffsetDeg);
 void StopDrive(){bDrive=false;}
 /** Stage 42: the speed of a scripted run can change while it runs (a hunter that closes on its prey). */
 void SetDriveSpeed(float Speed){DriveSpeed=Speed;}
 bool IsDriven() const { return bDrive; }
 int32 GetDriveIndex() const { return DriveIdx; }
 // ---------------------------------------------------------------- stage 40: recorded strikes, reactions and deaths
 /** The moves of this species (null: the old single attack and hit clips). */
 const struct FDvorMoveSet* Moves=nullptr;
 bool UseMoves() const;
 /** How often the library was used, the last move, and how far the nearer paw was from the hero's body when a blow landed. */
 int32 MoveStrikes=0,MoveReacts=0,MoveDeaths=0,MoveSpecials=0;FName LastMove;float LastPawGap=-1.f,PawGapSum=0.f;int32 PawGapN=0;
 /** Test stage: stands where it was put, faces the hero and does only what it is told (dvor.anim.duel / .do / .hit). */
 void SetStage(bool bOn){bStage=bOn;if(bOn){Alert=true;bDrive=false;}}
 bool IsStage() const { return bStage; }
 /** Test: start a strike now. Name = a move of the species ("jab", "hook" ...), "chop", or empty for the next of its list. */
 bool ForceStrike(const FString& Name);
protected:
 bool bDrive=false,bToeValid=false,bLocoFrame=false;
 TArray<FVector> DriveTrack;int32 DriveIdx=0;
 FVector ToePrev[2]={FVector::ZeroVector,FVector::ZeroVector};
 float DriveSpeed=0.f,DriveFace=0.f,ToeLow[2]={1e6f,1e6f},AnkleLow[2]={1e6f,1e6f},ToeLowT[2]={0.f,0.f},FloorPrev=0.f,MeterYaw=0.f,MeterSpeed=0.f,SteadyT=0.f;
 float LookWant=0.f,ReachWant=0.f,FrenzyWant=.2f,SnapYaw=0.f,SnapT=0.f;
 // stage 40
 const struct FDvorMove* Act=nullptr;const struct FDvorMove* ActOld=nullptr;const struct FDvorMove* ForcedMove=nullptr;
 float ActT=0.f,ActWind=0.f,ActTotal=0.f,ActIn=.08f,ActGain=1.f,ActW=0.f,ActOldClip=0.f,ActOldW=0.f,ActOldGain=1.f;
 FRandomStream MoveRng;
 float StepLeft=0.f,StepGone=0.f,GapMin=1e9f;int32 LastStrike=-1;bool bActionClip=true,bStaggerClip=true,bStage=false;
 void BeginMove(const struct FDvorMove& M,float WindSeconds,float TotalSeconds,float BlendIn=.08f,float Gain=1.f);
 void TickMove(float Dt);
 void EndMove();
 const struct FDvorMove* PickStrike(float Dist,float HeroRadius);
 /** Kind: 0 a light hit, 1 a heavy one, 2 a long stagger, 3 thrown off the feet. False: no library, play the old clip. */
 bool React(int32 Kind,const FVector& WorldDir,float ImpactZ,float Seconds);
 void HitPose(int32 Kind,const FVector& WorldDir,float ImpactZ,float Seconds,float OldRate,float OldBlend);
 class UAnimSequence* PickDeath(const FVector& WorldDir,bool bHeavy);
 float PawGap() const;
 void TickStage(float Dt,class ADvorCharacter* Player);
 void TickSlide(float Dt,bool bMeasure);
 void TickDrive(float Dt);
 void TickFeet();
 void TurnTo(float WantYaw,float Dt,float MaxRate);
 void AnimateMovementOld(float Dt,const FVector& Facing);
 float AttackT=-1.f,CoolT=0.f,StaggerT=0.f,LostT=0.f;
 bool Alert=false,Delivered=false;
 float AttackDuration=1.2f;
 FVector RecoilVelocity=FVector::ZeroVector,MoveVelocity=FVector::ZeroVector;
 float AttackYaw=0;
 UAnimSequence* Playing=nullptr;
 enum class EAction : uint8 { None,Melee,Pounce,Throw,Scream,Charge,Grab,Slam,Dodge };
 EAction Action=EAction::None;
 float ActionT=0.f,ActionLength=0.f,ContactT=0.f,SpecialCool=0.f,DodgeCool=0.f;
 float PathT=0.f,SenseT=0.f,StuckT=0.f,CloseT=0.f,IdleT=0.f,AimT=0.f,ReflankT=0.f;
 float DodgeSide=1.f,PreviousSpeed=0.f;
 bool CanSee=false,bMoving=false,bBackpedal=false,bRangedRetreat=false,bPackAlerted=false;
 bool bActionHit=false,bReleased=false;
 FVector ActionFrom,ActionDir,ActionTarget,TacticDir;
 TArray<FVector> Route;
 int32 RouteIndex=1;
 TWeakObjectPtr<class ADvorCharacter> TargetPlayer;
 UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> HeldBottle;
 FVector FlinchDirW=FVector::ZeroVector;float FlinchDeg=0.f,FlinchVel=0.f;
 bool bSlamming=false;float SlamT=0.f;
 void SlamImpact();
 void TickFlinch(float Dt);
 bool IsBear() const { return EnemyRole==3||EnemyRole==8; }
 bool IsCat() const { return EnemyRole==6||EnemyRole==7; }
 void Play(UAnimSequence* Anim,bool Loop,float Rate=1.f,float Start=0.f,float Blend=.12f,bool Force=false);
 bool Sight(const AActor* Target) const;
 bool ClearTravel(const FVector& From,const FVector& To) const;
 FVector NavigationDirection(const FVector& Goal,float Dt);
 void MoveGround(const FVector& Velocity,float Dt);
 void AnimateMovement(float Dt,const FVector& Facing);
 void StartAction(EAction New,UAnimSequence* Anim,float Start,float End,float Contact,float Rate=1.f);
 void FinishAction(float Recovery=.45f);
 void TickAction(float Dt,class ADvorCharacter* Player);
 bool StrikePlayer(float Damage,float Reach,float Push=0.f,bool Radial=false);
 int32 AttackersNearPlayer() const;
 void ReleaseBottle(class ADvorCharacter* Player);
 void RallyPack();
 void TickVehicle(float Dt,class ADvorDrivableCar* Car,class ADvorCharacter* Player);
 bool TryHeavyThrow(class ADvorCharacter* Player);
 TWeakObjectPtr<class ADvorKnockable> HeavyProp;
 float CarAttackT=-1.f;bool CarContact=false;
};
