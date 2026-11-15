#pragma once
#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "DvorMeleeKit.generated.h"

class ADvorCharacter;
class ADvorEnemy;
class UStaticMeshComponent;

UENUM()
enum class EDvorKitWeapon : uint8 { None, ChairLeg, Knife };

/**
 * Stage 30: first-person melee kit (broken chair leg + pocket knife).
 * Everything is procedural so it reacts instantly to input:
 *  - viewmodel springs (mouse sway, walk bob, landing dip, sprint carry, breathing, equip raise);
 *  - keyframed swings sampled with Catmull-Rom (positions) and eased slerp (rotations), anticipation -> strike -> follow-through;
 *  - one buffered input + cancel window so combos chain without waiting for the full recovery;
 *  - swept tip/edge hits (sub-stepped), cleave limit, hit-stop, camera kick spring, wall/floor blood, screen blood;
 *  - F finisher: knife into the throat of a staggered / weakened enemy.
 * The right hand follows the weapon grip through UDvorHandsComponent IK (GetGrip).
 */
UCLASS(ClassGroup=(Dvor))
class DVOR2007_API UDvorMeleeKit : public USceneComponent
{
 GENERATED_BODY()
public:
 UDvorMeleeKit();
 virtual void BeginPlay() override;
 virtual void EndPlay(const EEndPlayReason::Type Reason) override;

 void Give(EDvorKitWeapon W,bool bEquip=true);
 void Equip(EDvorKitWeapon W);
 void TakeAll();
 /** Stage 38: a weapon is gone for good (the chair leg left in a head). The hand is empty until another is equipped. */
 void Lose(EDvorKitWeapon W);
 /** Cinematic pickup: pose the actual viewmodel without input, sway or equip pop. Normal TickKit resumes from here. */
 void SetCinematicGrip(const FVector& Location,const FRotator& Rotation);
 bool IsArmed() const { return Weapon!=EDvorKitWeapon::None; }
 bool HasAny() const { return bHasLeg||bHasKnife; }
 bool HasLeg() const { return bHasLeg; }
 bool HasKnife() const { return bHasKnife; }
 EDvorKitWeapon GetWeapon() const { return Weapon; }
 bool IsAttacking() const { return MoveT>=0.f||bCharging||FinT>=0.f; }
 bool IsFinishing() const { return FinT>=0.f; }
 bool IsShoving() const { return MoveId==ShoveMove&&MoveT>=0.f; }
 /** Stage 36: the left hand grips the shaft too (leg held across / two-handed swing) - the hands close it around the handle. */
 bool IsLeftOnShaft() const { return bLeftOnShaft; }
 float SpeedMul() const;
 /** Driven by the character every frame (input + animation + hits). */
 void TickKit(float Dt,class APlayerController* PC,bool bActive);
 void AddLook(const FVector2D& D) { LookIn+=D; }
 /** Camera-space weapon grip for the hands IK. */
 bool GetGrip(FVector& RPos,FQuat& RRot,FVector& LPos,FQuat& LRot) const;
 FString HintLine() const;
 FString PromptLine() const;
 ADvorEnemy* FindFinisherTarget() const;
 /** Stage 38b: the living, free enemy in front of the hero (the finisher's cone), whatever its health; and its health
  *  as a share of the full one (-1: nobody there). */
 ADvorEnemy* FrontEnemy(float Reach=180.f) const;
 float FrontEnemyHealth() const;

 FRotator KickRot=FRotator::ZeroRotator;
 FVector KickLoc=FVector::ZeroVector;
 float ScreenBlood=0.f,ScreenFlash=0.f;
 /** Screen blood, stage 37: small sprays of drops only in a band along the edges of the frame (the middle always stays
  *  clean), each lives SplatLife seconds. Pos = middle of the spray (0..1), Size = its radius in screen heights.
  *  Drawn procedurally by the HUD (no textures, no squares). */
 struct FScreenSplat { FVector2D Pos=FVector2D::ZeroVector; float Size=0.f,Age=0.f,Strength=0.f; int32 Seed=0; };
 TArray<FScreenSplat> Splats;
 void AddScreenSplat(float Strength,int32 Count=1);
 static constexpr float SplatLife=2.5f;
 /** Automation: the oldest age a spray reached before it was removed, how many were added. */
 float SplatMaxAge=0.f;
 int32 SplatsAdded=0;
 /** Stage 37 HUD: 0 = nothing to finish, 1 = F finishes, 2 = the enemy is open (stunned), 3 = he does not see the hero.
  *  Stage 38b: 1 and 2 only on an enemy with little health left (dvor.kit.finishhp); 3 = he has not noticed the hero at all. */
 int32 FinisherPrompt() const;
 int32 Kills=0,Hits=0,Swings=0,Finishers=0,WallHits=0;
 FString LastEvent;
 /** Automation: 0 light, 1 heavy, 2 stab, 3 finisher, 4 shove. */
 bool TestAttack(int32 Kind);
 /** Stage 35: the character resolved a parry (slow-mo, recoil, the attacker is open for F). */
 void OnParry(class ADvorEnemy* E);
 int32 ComboSpins=0,ShoveMoves=0,Stabs=0,Takedowns=0;
 /** Stage 36: swings that landed on a dead body / a severed part. */
 int32 CorpseHits=0,GibHits=0;
 /** Degrees the view narrows during the takedown (the character subtracts it from the field of view). */
 float FovZoom=0.f;
 float GuardW=0.f;
 /** Stage 41, automation and report: swings shown by the keys laid out for the eye; for the last finished swing - the
  *  seconds its weapon spent outside the frame and the share of the frame's width it covered during the hit window. */
 int32 VisMoves=0;
 float LastSwingOut=0.f,LastSwingSeen=0.f;
 bool IsVisRunning() const { return VisId>=0; }

private:
 struct FKey { float T; FVector L; FRotator R; };
 struct FMove { TArray<FKey> Keys; float From=0,To=0,Damage=0,Push=0,Len=0,Pitch=1.f,Radius=8.f,Reach=30.f; int32 Cleave=1; bool bHeavy=false; };
 enum EMove : int32 { LegA=0,LegB,LegHeavy,LegHeavyQuick,KnifeSlash,KnifeStab,Finisher,LegC,ShoveMove,Takedown,MoveCount };
 // Stage 35 takedown state
 struct FWound { FName Bone; FVector Local=FVector::ZeroVector; };
 TArray<FWound> Wounds;
 FVector FinFrom=FVector::ZeroVector,TakeL=FVector::ZeroVector;FQuat TakeLQ=FQuat::Identity;float TakeLW=0.f,BleedT=0.f;
 void Stab(ADvorEnemy* E,int32 Index,bool bFinal);
 FVector WoundPoint(const ADvorEnemy* E,int32 Index) const;
 bool bShoveFired=false,bKnifeHoldUsed=false,bWasInactive=false;
 mutable bool bLeftOnShaft=false;
 FString RestOverride;

 ADvorCharacter* Owner() const;
 void BuildMoves();
 void StartMove(int32 Id);
 void SamplePose(int32 Id,float T,FVector& L,FRotator& R) const;
 void RestPose(EDvorKitWeapon W,FVector& L,FRotator& R) const;
 void SweepHits(float From,float To);
 void ResolveHit(const FHitResult& H,const FVector& Dir);
 void ExtraBlood(const FVector& At,const FVector& Dir,int32 Count,float Reach);
 /** Stage 35: blood that stays on the weapon where it touched the body, and on the hands for close hits. */
 void StainKit(const FVector& Impact,float Radius,float Amount,float HandRadius);
public:
 class UStaticMeshComponent* GetWeaponMesh(EDvorKitWeapon W) const;
private:
 void StartHitStop(float RealSeconds,float Dilation);
 void Kick(float Pitch,float Yaw,float Roll,float Back=0.f);
 void TickSprings(float Dt);
 void TickFinisher(float Dt,class APlayerController* PC);
 void ApplyVisual();
 bool TryStart(int32 Id);
 void EnsureSounds();

 UPROPERTY(Transient) TObjectPtr<USceneComponent> Pivot;
 UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> LegMesh;
 UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> KnifeMesh;
 UPROPERTY(Transient) TObjectPtr<class USoundBase> SwingSound;
 UPROPERTY(Transient) TObjectPtr<class USoundBase> FleshSound;
 UPROPERTY(Transient) TObjectPtr<class USoundBase> HardSound;

 TArray<FMove> Moves;
 EDvorKitWeapon Weapon=EDvorKitWeapon::None, Shown=EDvorKitWeapon::None, FinReturn=EDvorKitWeapon::None;
 bool bHasLeg=false,bHasKnife=false;
 int32 MoveId=-1,ComboStep=0,Buffered=-1,MoveCleaved=0;
 float MoveT=-1.f,BufferT=0.f,HoldT=0.f,ChargeT=0.f,EquipT=1.f,Time=0.f,ComboGrace=0.f;
 bool bCharging=false,bHoldConsumed=false;
 TArray<TWeakObjectPtr<AActor>> MoveHit;
 FVector MoveStartL=FVector::ZeroVector; FRotator MoveStartR=FRotator::ZeroRotator;
 // finisher
 float FinT=-1.f; bool bFinContact=false; TWeakObjectPtr<ADvorEnemy> FinTarget;
 TMap<TWeakObjectPtr<ADvorEnemy>,float> RecentHit;
 // springs (camera kick + viewmodel)
 FVector KickRotV=FVector::ZeroVector,KickRotX=FVector::ZeroVector,KickLocV=FVector::ZeroVector;
 FVector2D LookIn=FVector2D::ZeroVector,Sway=FVector2D::ZeroVector,SwayV=FVector2D::ZeroVector;
 float BobPhase=0.f,BobW=0.f,LandZ=0.f,LandV=0.f,SprintW=0.f,PrevVz=0.f;
 bool bWasFalling=false;
 // hit stop
 double HitStopEnd=0.0; bool bHitStop=false;
 // final camera-space pose (for hands + hit tests)
 FVector CurL=FVector::ZeroVector; FRotator CurR=FRotator::ZeroRotator;
 // Stage 41: what the player sees of a swing. The hits still run on Moves (SamplePose, CurL/CurR); this is a second set
 // of keys laid out for the eye (DvorHeroMovesData.h): the weapon crosses the view side-on and stays in the frame. It
 // plays on its own clock, so the follow-through can outlast the move, and a new swing starts from where the picture is.
 struct FVisKey { float T; FVector L; FVector X; FVector Z; };
 TArray<TArray<FVisKey>> Vis;
 int32 VisId=-1; float VisT=0.f,ShowFade=1.f;
 FVector VisStartL=FVector::ZeroVector,VisStartV=FVector::ZeroVector,VisStartX=FVector::ForwardVector,VisStartZ=FVector::UpVector;
 FVector ShowL=FVector::ZeroVector,ShowV=FVector::ZeroVector,FadeL=FVector::ZeroVector; FRotator ShowR=FRotator::ZeroRotator; FQuat FadeQ=FQuat::Identity;
 // the measure of the swing being shown: seconds out of the frame, the seen length summed over the hit window
 int32 MeasId=-1; float MeasT=0.f,MeasOut=0.f,MeasSeen=0.f,MeasSeenT=0.f;
 void BuildVis();
 void StartVis(int32 Id);
 bool SampleVis(int32 Id,float T,FVector& L,FQuat& Q) const;
 void TickVis(float Dt);
 void MeasureSwing(float Dt);
 FVector PrevTip=FVector::ZeroVector; bool bPrevTip=false;
};
