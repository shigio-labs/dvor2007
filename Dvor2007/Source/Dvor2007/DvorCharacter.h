#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "InputActionValue.h"
#include "DvorCharacter.generated.h"

class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class ADvorDoor;
class ADvorSwitch;
class ADvorSeat;
class UDvorHandsComponent;
class ADvorDrivableCar;
class UDvorShoppingComponent;
class UDvorPrologue;
class UDvorMeleeKit;
class UDvorScreenFilter;
class UDvorOpening;
class UDvorScenes;

/** First-person walker for Dvor2007: wakes up lying in bed (tagged TargetPoint "DvorWakeCam"), E = get up / interact. Input actions are created at runtime (no asset dependency). */
UCLASS()
class DVOR2007_API ADvorCharacter : public ACharacter
{
	GENERATED_BODY()
public:
	ADvorCharacter();
	UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Dvor") TObjectPtr<UDvorShoppingComponent> Shopping;
 UPROPERTY(VisibleAnywhere,Category="Dvor") TObjectPtr<UDvorPrologue> Prologue;
 /** Stage 30: chair leg + knife (procedural viewmodel, hit-stop, finisher). */
 UPROPERTY(VisibleAnywhere,Category="Dvor") TObjectPtr<UDvorMeleeKit> MeleeKit;
 /** Stage 33: whole-screen looks switched with F7/F8 (film, camera phone, PS1, VHS, noir). */
 UPROPERTY(VisibleAnywhere,Category="Dvor") TObjectPtr<UDvorScreenFilter> ScreenFilter;
 /** Stage 37: «Тяжёлое пробуждение» - the first minute of the game (see DvorOpening.h). */
 UPROPERTY(VisibleAnywhere,Category="Dvor") TObjectPtr<UDvorOpening> Opening;
 /** Stage 37b: short scenes that take the hero over - the street door as a way to another place, the computer,
  *  stroking a cat or the dog (see DvorScenes.h). */
 UPROPERTY(VisibleAnywhere,Category="Dvor") TObjectPtr<UDvorScenes> Scenes;
 /** The opening hands the standing hero back: control rotation = the last view of the sequence. */
 void EndOpening(const FRotator& ViewRot);
 /** Stage 37: the hero sees his own body (legs, trunk) when he looks down. The body stands a little behind the camera,
  *  further when the view tilts, so the camera never ends up inside the chest or the face. */
 float BodyBackFor(float PitchDeg) const;
 void TickBodyView(float Dt);
 bool bBodyArmsHidden=false,bBodyInView=false;
 /** Stage 37 pace of the peaceful chapter: a slow walk; Shift is a tired jog that runs out of breath. After the fight
  *  starts the old speeds are back. */
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Dvor") float CalmWalkSpeed=215.f;
 UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Dvor") float CalmJogSpeed=330.f;
 bool IsCalm() const;
 float JogT=0.f,StepPhase=0.f,StepW=0.f;
 bool bWinded=false;
 int32 StepsTaken=0,WindedCount=0;
 /** Stage 37b: the floor of the last step: 0 flat, 1 stairwell, 2 yard, 3 shop (the footstep recordings differ). */
 int32 LastStepFloor=-1;
 UPROPERTY(Transient) TArray<TObjectPtr<class USoundBase>> StepSounds;
 /** Stage 37 HUD: a parry flashes the shield picture instead of a line of text. */
 float ParryMarkT=0.f;
 /** Stage 37: the prompt as pictures (key cap + pictogram + hold ring); the text stays for logic and tests. */
 int32 PromptKey=-1,PromptIcon=-1;
 float PromptRing=-1.f;
 /** Stage 37: the legend of keys (pictures) instead of the text lines with controls: shown for a few seconds, or on Tab. */
 float LegendT=0.f;
 /** Stage 37c: on waking the game no longer lists every key: each is shown when it is first needed (walking on getting up,
  *  running after a while in the yard, the bottle when one is taken, the slide after the first sprint). The whole legend
  *  still comes when a fight or a car changes all the keys at once, and on Tab. */
 enum : uint8 { KeysAll=0, KeysMove=1, KeysRun=2, KeysBeer=3, KeysSlide=4 };
 uint8 LegendPart=KeysAll;
 void ShowLegend(float Seconds){LegendT=FMath::Max(LegendT,Seconds);LegendPart=KeysAll;}
 void ShowKeys(uint8 Part,float Seconds){if(LegendT>0.f&&LegendPart==KeysAll)return;LegendT=Seconds;LegendPart=Part;}
 /** Stage 37c: how far the hand reaches, measured flat (cm); InteractDistance stays as the longest ray (looking down at the floor). */
 float ReachFlat=135.f,LastReach=0.f,FocusDist=-1.f,OutWalkT=0.f;
 bool bTaughtRun=false;
 AActor* GetFocused() const { return Focused; }
 /** Automation: what the focus ray landed on last (label and point), whether or not it is something to use. */
 FString FocusHit;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Dvor") TObjectPtr<UCameraComponent> Camera;
	/** First-person hands: C = smoke, B = beer (see DvorHands.h). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Dvor") TObjectPtr<UDvorHandsComponent> Hands;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float InteractDistance = 230.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float WalkSpeed = 400.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float SprintSpeed = 680.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float GetUpSeconds = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float EyeHeight = 64.f;

	/** Same path as pressing E (used by automated checks too). */
	UFUNCTION(BlueprintCallable, Category = "Dvor") void DvorInteract();
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool IsLying() const { return bLying || bGettingUp; }
	UFUNCTION(BlueprintCallable, Category = "Dvor") FString GetPromptString() const { return Prompt; }
	UFUNCTION(BlueprintCallable, Category = "Dvor") FString GetHintString() const { return HintTime > 0.f ? Hint : FString(); }
	UFUNCTION(BlueprintCallable, Category = "Dvor") FString GetFocusedName() const;
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool IsSprinting() const { return bSprinting; }
	UFUNCTION(BlueprintCallable, Category = "Dvor") FString GetStatusString() const;
	void ShowHint(const FString& S, float Seconds) { Hint = S; HintTime = Seconds; }
	/** Stage 9 seats: E on a free ADvorSeat sits down (camera only, capsule stays), E/Space stands up. */
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool IsSeated() const { return SeatSt == 2; }
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool IsInSeat() const { return SeatSt != 0; }
	UFUNCTION(BlueprintCallable, Category = "Dvor") FString GetSeatName() const;
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool StandFromSeat();
	ADvorSeat* GetSeat() const { return Seat; }
	FVector GetSeatStandLoc() const { return SeatStandLoc; }
	/** Seated camera point after wall avoidance (== Seat->GetEyeWorld() when nothing is behind the eye). */
	FVector GetSeatCamTarget() const { return SeatEyeRes; }
	/** Seated look relative to the seat facing (Pitch, Yaw). */
	FRotator GetSeatLook() const { return SeatLook; }
	/** Stage 14 car: E at the driver door of an ADvorDrivableCar drives it (chase camera), E again gets out. */
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool IsDriving() const { return CarSt == 2; }
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool IsInCar() const { return CarSt != 0; }
	ADvorDrivableCar* GetCar() const { return Car; }
	bool EnterCar(ADvorDrivableCar* C);
	bool ExitCar();
	/** Result of the last E press: door/switch_on/switch_off/sit/stand/blocked/occupied/too_far/busy/none/car_enter/car_exit/car_far/car_fast/car_blocked. */
	FString LastInteract;
	int32 InteractCount = 0;
	/** Result code of the last C/B press (test visibility). */
	FString LastHandsResult;

	/** Test hooks: feed a simulated key/mouse event through APlayerController::InputKey -> Enhanced Input mapping (no OS input). */
	UFUNCTION(BlueprintCallable, Category = "Dvor|Test") bool DvorTestKey(FName KeyName, bool bPressed);
	UFUNCTION(BlueprintCallable, Category = "Dvor|Test") bool DvorTestMouse(float DX, float DY);
	UFUNCTION(BlueprintCallable, Category = "Dvor|Test") bool DvorTestWheel(float Notches);

	/** Stage 16 parkour: Space near an obstacle vaults low/thin ones (fences, rails, benches, bars) and mantles ledges up to ~2 m.
	 *  Holding Space in the air also grabs a ledge. Pure traces + a scripted capsule move (no animation assets). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Parkour") bool bParkour = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Parkour") float VaultMaxHeight = 125.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Parkour") float VaultMaxDepth = 95.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Parkour") float MantleMaxHeight = 210.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Parkour") float ParkourReach = 75.f;
	bool IsParkouring() const { return PkSt != 0; }
	/** vault / mantle / air_mantle / none:<reason> */
	FString LastParkour;
	int32 ParkourCount = 0;
	/** Light knockable props kicked while walking. */
	int32 KickCount = 0, KickAttempts = 0;
	float KickQueued = 0.f;
	/** Same path as pressing Space on the ground (tests). */
	bool TryParkour(bool bInAir);
	UPROPERTY(BlueprintReadOnly, Category="Dvor|Combat") float CombatHealth=100.f;
	UPROPERTY(BlueprintReadOnly, Category="Dvor|Combat") float CombatStamina=100.f;
	bool bCombatBlocking=false;
	int32 MeleeHits=0, Blocks=0;
	/** Stage 35: bParryable = a committed melee blow (not a bottle, a prop or a ground slam). */
	void ReceiveMeleeDamage(float Amount,AActor* Attacker,bool bParryable=false);
	/** Stage 35 defence on the right mouse button (fists and weapons): the press shoves (L4D), the first ParryWindow
	 *  seconds parry a committed blow, holding blocks. GuardHeldT = seconds since the press (-1 = released). */
	float GuardHeldT=-1.f,ShoveFatigue=0.f;
	static constexpr float ParryWindow=.2f;
	int32 Parries=0,Shoves=0,ShoveHits=0,WallSlams=0,KickedOver=0;
	bool IsParryWindow() const { return GuardHeldT>=0.f&&GuardHeldT<=ParryWindow; }
	int32 DoShove();
	/** Stage 35: «Гармония» (0..100) - the vaccine in the blood. Grows from furry blows, holds and hugs, only beer takes it down.
	 *  At 100 the hero "becomes fluffy": fail and restart. */
	float Garmonia=0.f,GarmoniaFlash=0.f;
	bool bFurryFail=false;
	int32 FurryFails=0;
	void AddGarmonia(float Amount);
	/** Beer buzz: BuzzT seconds left (sway, spread; harder hits, thicker skin); three bottles in a minute -> RageT, then HangoverT. */
	float BuzzT=0.f,RageT=0.f,HangoverT=0.f,BeerHealLeft=0.f;
	int32 BuzzStack=0;float BuzzStackT=0.f;
	int32 Rages=0;
	void OnBeerDrunk(int32 Brand);
	float MeleeDamageMul() const { return RageT>0.f?1.5f:(HangoverT>0.f?.85f:(BuzzT>0.f?1.2f:1.f)); }
	float DamageTakenMul() const { return RageT>0.f?.6f:(BuzzT>0.f?.8f:1.f); }
	float SpreadMul() const { return (BuzzT>0.f?1.6f:1.f)*(RageT>0.f?1.3f:1.f)*(HangoverT>0.f?1.25f:1.f); }
	void TickVice(float Dt);
	/** Stage 35: the craft beer «НЯ!» flips the world pink and cute; furries take the hero for one of their own until he hits one. */
	float KawaiiT=0.f,KawaiiW=0.f,KawaiiEndT=-1.f,KawaiiMarkT=0.f;
	bool bKawaiiMarked=false;
	int32 KawaiiTrips=0;
	bool IsKawaii() const { return KawaiiT>0.f; }
	void StartKawaii(float Seconds);
	UPROPERTY(Transient) TObjectPtr<class UAudioComponent> KawaiiAudio;
	/** Parry at the press: a committed blow from the front lands within ParryWindow -> parried now. */
	bool TryParryNow();
	void ResolveParry(class ADvorEnemy* E,const FVector& ToAttacker);
	void ReceiveCombatImpulse(const FVector& Impulse,float StunSeconds);

 UPROPERTY(Transient) TObjectPtr<class UPhysicsHandleComponent> PropHandle;
 UPROPERTY(Transient) TObjectPtr<class ADvorKnockable> HeldProp;
 UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> KnifeView;
 TWeakObjectPtr<class ADvorEnemy> FinisherTarget;
 float PropSwing=-1.f,FinisherTime=-1.f;
 bool PropContact=false,FinisherContact=false;
 int32 PropsPicked=0,PropsThrown=0,PropStrikes=0,Finishers=0;
 bool PickupProp();void ReleaseProp(bool Throw=false);bool TickProps(float Dt);
 void BeginGrab(class ADvorEnemy* Enemy);
	void ReleaseGrab(class ADvorEnemy* Enemy);
	bool IsGrabbedBy(const class ADvorEnemy* Enemy) const {return Grabber.Get()==Enemy;}
	TWeakObjectPtr<class ADvorEnemy> Grabber;
	float CombatStun=0.f;
	int32 GrabEscapeInputs=0,GrabsEscaped=0;
	void MeleeAttack(bool Heavy=false);
	void TickCombat(float Dt);
	float CombatCool=0.f,CombatDeadT=0.f,CombatImpactT=0.f;
	bool CombatHeavy=false;
	int32 Combo=0;
 int32 StrikeKind=0,QueuedStrike=-1,WorldHits=0;
 float StrikeTime=-1.f,QueueTime=0.f,StaminaDelay=0.f,ComboGrace=0.f,CombatHold=0.f,ImpactFeedback=0.f,HitMarkerTime=0.f;
 bool bStrikeLanded=false;
 FString LastMeleeTarget;
 void BeginStrike(int32 Kind);
 void SweepStrike(float Previous,float Current);
 void ResolveStrike(const FHitResult& Hit);
 void CancelStrike();
 UPROPERTY(Transient) TObjectPtr<class USkeletalMeshComponent> KickView;
 bool bLowKick=false;
 UPROPERTY(Transient) TObjectPtr<class USoundBase> MeleeSwing;
 UPROPERTY(Transient) TObjectPtr<class USoundBase> MeleeFlesh;
 UPROPERTY(Transient) TObjectPtr<class USoundBase> MeleeHard;
 int32 KickHits=0,ShotsFired=0,Ammo=30,ReserveAmmo=90;
 /** Stage 36: rounds into dead bodies / severed parts, kicks at severed parts. */
 int32 CorpseShots=0,GibShots=0,GibKicks=0;
 /** Stage 36 "скользкая кровь". */
 void OnEnemySlip(class ADvorEnemy* E);
 int32 EnemySlips=0,BloodSlides=0;bool bOnBloodSlide=false;
 bool bHasWeapon=false,bWeaponEquipped=false,bCombatKick=false;
 float KickAnimT=0.f,ReloadT=0.f,ShotCool=0.f,Recoil=0.f;
 void StartKick();void FireWeapon();void TickPresentation(float Dt);bool PickupWeapon();AActor* FindWeaponPickup() const;
 // Stage 35 movement feel: slide, sprint field of view, strafe roll
 bool bSliding=false,bSlideHint=false;
 float SlideT=0.f,SlideSpeed=0.f,SlideCool=0.f,SlideDrop=0.f,FovWide=0.f,StrafeRoll=0.f,SprintRunT=0.f,SinceSprintT=10.f,SprintCarryW=0.f;
 FVector SlideDir=FVector::ForwardVector;
 int32 Slides=0,SlideTackles=0;
 TArray<TWeakObjectPtr<class ADvorEnemy>> SlideHit;
 void TickMoveFeel(float Dt);
 void EndSlide();
 bool IsSliding() const { return bSliding; }
 // rifle feel
 float GunPunch=0.f,GunShake=0.f,KillMarkerTime=0.f;
 struct FCasing { FVector P=FVector::ZeroVector,V=FVector::ZeroVector,Spin=FVector::ZeroVector; FQuat Q=FQuat::Identity; float Age=-1.f,FloorZ=0.f; bool bBounced=false; };
 TArray<FCasing> CasingState;
 UPROPERTY(Transient) TArray<TObjectPtr<class UStaticMeshComponent>> Casings;
 int32 CasingsOut=0;
 // Stage 35 gunplay
 float GunBloom=0.f,GunRecoilLeft=0.f,AdsW=0.f,GunFlash=0.f,GunBob=0.f,HeadMarkerTime=0.f;
 FVector2D GunSway=FVector2D::ZeroVector,GunSwayV=FVector2D::ZeroVector,GunLook=FVector2D::ZeroVector;
 // stage 41: the rifle is raised into the view when it is taken (0..1), and what the reload shows: 0..1 while the
 // rifle is held tilted for it (automation reads both)
 float GunEquipT=1.f,GunReloadWork=0.f;
 bool bGunWasShown=false;
 int32 Headshots=0,GunHits=0,GunKills=0,BulletMarks=0;
 bool bAds=false;
 float CurrentSpreadDeg() const;
 void SpawnTracer(const FVector& From,const FVector& To);
 void BulletImpact(const FHitResult& Hit,const FVector& Dir);
 void GiveRifle(int32 Rounds,int32 Reserve);
 UPROPERTY(Transient) TArray<TObjectPtr<class UStaticMeshComponent>> Tracers;
 struct FTracer { FVector From=FVector::ZeroVector,To=FVector::ZeroVector; float Age=-1.f,Life=.06f; };
 TArray<FTracer> TracerState;
 UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> MuzzleFlash;
 UPROPERTY(Transient) TObjectPtr<class UPointLightComponent> ImpactLight;
 float ImpactLightT=0.f;
 UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> TracerMid;
 UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> WeaponView;
 UPROPERTY(Transient) TObjectPtr<class UPointLightComponent> MuzzleLight;
 UPROPERTY(Transient) TObjectPtr<class UAnimSequence> BodyIdle;
 UPROPERTY(Transient) TObjectPtr<class UAnimSequence> BodyWalk;
 UPROPERTY(Transient) TObjectPtr<class UAnimSequence> BodyRun;
 UPROPERTY(Transient) TObjectPtr<class UAnimSequence> BodyKick;
 UPROPERTY(Transient) TObjectPtr<class USoundBase> GunSound;


protected:
	friend class UDvorOpening;
	friend class UDvorScenes;
	void Move(const FInputActionValue& V);
	void Look(const FInputActionValue& V);
	void SprintOn(const FInputActionValue& V);
	void SprintOff(const FInputActionValue& V);
	void JumpPressed(const FInputActionValue& V);
	void JumpReleased(const FInputActionValue& V);
	void InteractPressed(const FInputActionValue& V);
	void SmokePressed(const FInputActionValue& V);
	void BeerPressed(const FInputActionValue& V);
	void KickPressed(const FInputActionValue& V);
	void CarZoom(const FInputActionValue& V);
	void LookBackOn(const FInputActionValue& V);
	void LookBackOff(const FInputActionValue& V);
	void ApplySpeed();
	void BuildInput();
	void FinishGetUp();
	void UpdateFocus();
	void TickParkour(float Dt);
	void KickProps(float Dt);
	int32 PkSt = 0;            // 0 none, 1 moving
	float PkT = 0.f, PkDur = 0.5f, PkSpeed = 0.f, PkHeight = 0.f, PkCool = 0.f, KickScan = 0.f;
	bool bPkVault = false, bJumpHeld = false;
	FVector PkFrom = FVector::ZeroVector, PkMid = FVector::ZeroVector, PkTo = FVector::ZeroVector, PkDir = FVector::ForwardVector;

	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> IMC;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Move;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Look;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Jump;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Interact;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Sprint;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Smoke;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Beer;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Kick;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Zoom;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_LookBack;
	UPROPERTY(Transient) TObjectPtr<AActor> Focused;
	UPROPERTY(Transient) TObjectPtr<ADvorSeat> Seat;
	void SitOn(ADvorSeat* S);
	void TickSeat(float Dt);
	void FinishStand();
	bool FindStandSpot(FVector& Out) const;
	FVector ResolveSeatEye(const FVector& Eye) const;
	FVector SeatExitLoc = FVector::ZeroVector;
	FVector SeatEyeRes = FVector::ZeroVector;
	/** Sphere radius for the seated camera wall check. */
	float SeatCamRadius = 11.f;
	// stage 14 car
	UPROPERTY(Transient) TObjectPtr<ADvorDrivableCar> Car;
	void TickCar(float Dt);
	int32 CarSt = 0;           // 0 none, 1 entering (camera blend), 2 driving, 3 leaving (camera blend)
	float CarT = 0.f;
	float LookIdleT = 0.f;
	bool bLieInit = false;
	FRotator LieCR0 = FRotator::ZeroRotator;
	int32 SeatSt = 0;          // 0 none, 1 sitting down, 2 seated, 3 standing up
	float SeatT = 0.f;
	FVector SeatStandLoc = FVector::ZeroVector;
	FVector SeatFromLoc = FVector::ZeroVector;
	FQuat SeatFromRot = FQuat::Identity;
	FRotator SeatLook = FRotator::ZeroRotator;
	float SitSeconds = 0.55f;
	float StandSeconds = 0.5f;

	bool bLying = false;
	bool bGettingUp = false;
	bool bSprinting = false;
	float GetUpT = 0.f;
	float SinceStart = 0.f;
	FVector LieLoc;
	FRotator LieRot;
	FRotator LieLook = FRotator::ZeroRotator;
	FVector BlendFromLoc;
	FQuat BlendFromRot;
	FRotator StandRot;
	FString Prompt;
	FString Hint;
	float HintTime = 0.f;
};
