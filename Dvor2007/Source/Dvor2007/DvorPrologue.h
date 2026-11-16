#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DvorPrologue.generated.h"

class ADvorCharacter;
class ASkeletalMeshActor;
class AStaticMeshActor;
class ADvorEnemy;
class UDvorCaptiveRig;
class UDvorStake;

/** Story stages. Old numbers kept (tests read them); stage 30 values are appended, use Order() to compare. */
UENUM()
// Stage 37: Balcony (the last cigarette, between the fridge and the way to the shop) is appended; its place in the story is set by OrderOf.
enum class EDvorPrologue : uint8 { Wake, Kitchen, ToShop, Shopping, ReturnHome, Encounter, Blackout, Complete, Loading, Title, Captive, Breakout, Fight, Cleared, Stairs, YardLoading, Yard, Balcony };

/** The first playable chapter. All transitions require actual player actions.
 *  Stage 30 adds: door -> loading black -> podyezd encounter (harsh light, spinning tail rig, snap turn, knockout) -> title
 *  -> captivity on the desk chair (rock it with A/D before the "vaccine") -> breakout -> fight in the flat (chair leg + knife). */
UCLASS()
class DVOR2007_API UDvorPrologue : public UActorComponent
{
 GENERATED_BODY()
public:
 UDvorPrologue();
 virtual void BeginPlay() override;
 virtual void TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fn) override;
 bool Enabled=false;
 EDvorPrologue Stage=EDvorPrologue::Wake;
 FString Speaker,Line,Objective,Title,SubTitle,StoryPrompt;
 float LineLeft=0,LineAge=0,Black=0,Flash=0,LoadingIcon=0,RockMeter=0,DangerMeter=0;
 bool bAppointment=false,bGreeted=false,bEnded=false;
 int32 EncounterCount=0,HiddenEnemies=0,CaptiveTries=0,FightEnemies=0,FightDown=0;
 /** Runtime QA of the actual scene, also used by the in-game automation. */
 float CaptorDrift=0.f,ChairFloorError=0.f,ChairTravel=0.f,PickupHandError=0.f,LowestFallEye=10000.f;
 int32 AutoLegPickups=0;
 /** Stage 34: rocking timing cue for the HUD (direction the chair moves now, how close to the middle of the swing,
  *  flash + quality of the last accepted push). */
 float RockCueDir=0.f,RockCueGlow=0.f,RockPushFlash=0.f,RockPushQuality=0.f;
 float GetSceneTime() const { return SceneTime; }
 float GetRockAngle() const { return RockAngle; }
 bool HasVaccineProps() const { return Syringe.IsValid()&&Vial.IsValid(); }

 static int32 OrderOf(EDvorPrologue S);
 int32 Order() const { return OrderOf(Stage); }
 bool Peaceful() const { return Enabled&&Order()<OrderOf(EDvorPrologue::Fight); }
 /** Cinematic stages: no look, no move. */
 bool LookLocked() const;
 /** Story-owned body: captivity and the scripted fall/get-up. */
 bool MoveLocked() const;
 bool InputLocked() const { return MoveLocked(); }
 bool CaptiveView() const;
 bool HideBody() const;
 /** Stage 38: the tied hero sees his own body on the chair - the story places it (not the character's body view). */
 bool OwnsBody() const;
 UPROPERTY(Transient) TObjectPtr<UDvorCaptiveRig> Rig;
 /** Stage 38, the talk in captivity: lines said so far in this run of the scene, lines of the whole script, the scene
  *  time the doctor started toward the hero with the needle (-1 before that). */
 int32 LinesShown=0,ScriptLines=0;
 /** Stage 38 «Осиновый кол»: the scene on the stairs between the cleared flat and the way down (see DvorStake.h). */
 UPROPERTY(Transient) TObjectPtr<UDvorStake> Stake;
 bool StakeOwns() const;
 /** The prompt of the scene for the character (pictures). */
 void StakePrompt(int32& Key,int32& Icon,float& Ring) const;
 float NeedleAt=-1.f;
 bool IsNeedle() const { return NeedleAt>=0.f; }
 /** Degrees between the front of the chair and the way to the middle of the captors (0 = the chair faces them). */
 float ChairFacingError=0.f;
 // stage 38b (autotest): the syringe in the doctor's paw - how far its middle is from the wrist joint (cm), how far the
 // point of the needle is from the hero's neck (cm) and how far off it the needle points (degrees); -1 = no syringe
 float SyringeGrip=-1.f,NeedleNeck=-1.f,NeedleAim=-1.f,SyringeOffPaw=-1.f;
 float GetChairYaw() const { return ChairYaw; }
 // stage 38 (autotest): where the consent form the cat holds out is
 bool SheetPoint(FVector& Out) const { if(!Sheet.IsValid())return false; Out=Sheet->GetActorLocation(); return true; }
 float GetChairFacing() const { return ChairFacing; }
 float GetRaccoonT() const { return RaccoonT; }     // stage 38b (autotest): the doctor's own clock
 bool InCaptivity() const { return Enabled&&Stage==EDvorPrologue::Captive; }
 bool GetCameraOffset(FRotator& R,FVector& L) const;
 bool TryInteract();
 bool HasDialogue() const {return LineLeft>0&&!Line.IsEmpty();}
 void Say(const FString& Who,const FString& Text,float Seconds=5.f,FName Cue=NAME_None);
 void Queue(const FString& Who,const FString& Text,float Seconds=5.f,FName Cue=NAME_None);
 void OnDoor(AActor* Door,bool Open);
 void OnShopEntry();
 void OnSashaGreeting();
 void OnPurchase();
 /** Automation: jump straight to a stage of the stage 30 sequence ("encounter", "captive", "fight"). */
 void DebugJump(const FString& To);
 static UDvorPrologue* Get(const UObject* Context);
 /** Stage 36: the way out. Stairs (two come up from the lobby) -> entrance door (loading) -> the yard horde up to the shop.
  *  On the way stands the «НЯ!» tasting table of «Гармония-Фарм»; the yard loudspeaker comments on what the hero does. */
 UPROPERTY(Transient) TObjectPtr<class UDvorHordeDirector> Horde;
 /** Stage 42: the outbreak in the yard (fire, wrecks, the cordon, neighbours caught in front of the hero); null with dvor.outbreak 0. */
 UPROPERTY(Transient) TObjectPtr<class UDvorOutbreak> Outbreak;
 bool bStandIsVan=false;
 float GoalDistance=0.f;
 int32 StandTaken=0,Announcements=0;
 int32 StandLeft() const { return StandBottles.Num()-StandTaken; }
 /** The hero was beaten down: where he comes to. In the yard chapter - at the entrance door, the wave starts over (the dead stay). */
 bool OnHeroRespawn(FVector& At,float& Yaw);
 int32 YardDeaths=0;
 FVector GetStandLocation() const { return StandAt; }
 /** Stage 37: the new opening of the game.
  *  - the heavy awakening runs only in the real story (not when automation jumps into a later chapter, not with -DvorQuickWake);
  *  - the peaceful yard has no people in it: the residents of stage 29 are hidden, the life of the yard is ADvorYardLife;
  *  - after the fridge comes the balcony: the last cigarette with a view of the yard (a car alarm goes off and somebody yells);
  *  - small joys of the flat (tag DvorJoy + Joy=kind): TV, radio, kettle, radiator, the old computer, pelmeni, the cassette. */
 bool WantsOpening() const;
 bool AllowSmoke();
 /** Picture for the E prompt when the actor is a small joy, -1 otherwise. */
 int32 JoyIcon(const AActor* A) const;
 /** The nearest small joy whose bounds the focus ray crosses. Many of them have no collision of their own (the TV, the
  *  keyboard), so the ray passes through; To is the first solid thing the ray met (or its end). */
 AActor* JoyOnRay(const FVector& From,const FVector& To) const;
 bool OnJoy(AActor* A);
 bool IsOnBalcony() const { return bOnBalcony; }
 /** The story prompt as pictures (key cap + pictogram), see ADvorCharacter::PromptKey. */
 int32 StoryKey=-1,StoryIcon=-1;
 /** The objective for the HUD: pictogram, where it is (if it is a place), seconds since it changed. */
 int32 GoalIcon=-1;
 FVector GoalAt=FVector::ZeroVector;
 bool bGoalAt=false;
 float ObjectiveAge=0.f;
 /** Counted goals (enemies to beat): the HUD draws them as pips, not as numbers. */
 int32 GoalTotal=0,GoalDone=0;
 int32 JoysFound=0,HiddenResidents=0,VisibleResidents=0;
 /** Stage 37b: a small joy found by one of the scenes (the computer, a cat, the dog). */
 /** Stage 37c: the television of the flat with its picture (spawned when the set is first switched on). */
 TWeakObjectPtr<class ADvorTvSet> TvSet;
 void NoteJoy(const FString& Kind){if(!JoysSeen.Contains(Kind)){JoysSeen.Add(Kind);++JoysFound;}}
 bool bSmoked=false;
 UPROPERTY(Transient) TObjectPtr<class ADvorYardLife> YardLife;
 friend class UDvorOutbreak;   // stage 42: the outbreak speaks through the yard loudspeaker
private:
 TArray<FString> JoysSeen;
 TArray<TWeakObjectPtr<AActor>> JoyActors;
 UPROPERTY(Transient) TMap<FName,TObjectPtr<class UAudioComponent>> JoyAudio;
 TWeakObjectPtr<AActor> BalconyDoor,FridgeDoor,TvLight;
 bool bOnBalcony=false,bLightsOff=false,bBalconyLine=false,bSmokeStarted=false,bBalconyHint=false;
 float WarmT=0.f,PeaceT=0.f;
 int32 SmokesBase=0;
 void TickPeace(float Dt);
 void UpdateGoal();
 bool ToggleJoySound(const FName& Kind,const TCHAR* Sound,const FVector& At,float Volume,float Inner,float Fall);
 TArray<TWeakObjectPtr<AActor>> StandBottles,StandNecks,Balloons;
 TArray<FVector> BalloonBase;
 FVector StandAt=FVector::ZeroVector;
 bool bStandSeen=false,bStairsAmbush=false,bYardBuilt=false,bSaidLow=false,bSaidHello=false,bSaidFirst=false,bSaidEight=false;
 float YardT=0.f;
 int32 CutsAtYard=0,KicksAtYard=0,TripsAtYard=0,ShotsAtYard=0,SlipsAtYard=0;
 void StartStairs();
 void TickStairs(float Dt);
 void StartYardLoading();
 void TickYardLoading(float Dt);
 void StartYard();
 void TickYard(float Dt);
 void BuildStand(const FVector& At,float Yaw,bool bCrates=false);
 void Announce(const FString& Text,float Seconds=4.8f);
 struct FLine {FString Who,Text;float Seconds;FName Cue;};
 struct FPuppet { TWeakObjectPtr<ASkeletalMeshActor> A; FString Species; FVector Stand=FVector::ZeroVector,Home=FVector::ZeroVector; FRotator Facing=FRotator::ZeroRotator;
  FVector SmL=FVector::ZeroVector,SmR=FVector::ZeroVector,SmLook=FVector::ZeroVector; bool bSm=false,bWalking=false;
  // stage 38b: the paws in the hand bones' own frames (0 left, 1 right) and where the scene points them now
  FVector PawAxis[2]={FVector::ForwardVector,FVector::ForwardVector},PawPalm[2]={FVector::UpVector,FVector::UpVector};
  FVector SmAim[2]={FVector::ZeroVector,FVector::ZeroVector},SmPalm[2]={FVector::ZeroVector,FVector::ZeroVector}; bool bPaw=false; };
 TArray<FLine> Pending;
 TWeakObjectPtr<ADvorCharacter> Player;
 TArray<TWeakObjectPtr<ASkeletalMeshActor>> EncounterActors;
 TArray<FRotator> CastFacing;
 TArray<FVector> CastLocations;
 TArray<TWeakObjectPtr<AActor>> SpinnerParts;
 TArray<FVector> SpinnerScale;
 TArray<TWeakObjectPtr<AActor>> Residents;
 TArray<FVector> ResidentOrigins;
 TArray<FPuppet> Puppets;
 TArray<TWeakObjectPtr<ADvorEnemy>> Fighters;
 TArray<TWeakObjectPtr<AActor>> Spawned;
 TWeakObjectPtr<AStaticMeshActor> ChairBody,ChairLeg,ChairBroken,LegPickup;
 TWeakObjectPtr<AActor> Syringe,Vial;
 FTransform FallChairFrom;
 FVector FallEyeFrom,FallFloorEye,FloorGrip,StandingEye;
 FQuat FallViewFrom,FloorGripQ;
 bool bLegGripped=false;
 TWeakObjectPtr<AActor> KeyLight;
 TWeakObjectPtr<AStaticMeshActor> Tail;TWeakObjectPtr<ASkeletalMeshActor> TailHolder;float TailSpin=0.f,TailDroop=0.f;
 void UpdateTail(float Dt);
 /** Stage 30b: the reference staging - hyena bent over, cat turning the orange spiral at its rear, fox and raccoon watching. */
 TWeakObjectPtr<AStaticMeshActor> Spiral;float SpiralSpin=0.f,PoseBlend=1.f;
 void UpdateEncounterPoses(float Dt,float TTurn);
 TArray<TWeakObjectPtr<AActor>> HiddenDeskChair;
 bool bLoaded=false,bWasOutside=false,bTurned=false,bStruck=false,bImpact=false;
 bool bNeighbourSpoke=false,bMechanicSpoke=false,bFridgeChecked=false,bFridgeBeer=false;
 bool bTipped=false,bInjected=false,bFightSpawned=false,bFightAlerted=false,bControlBack=false;
 float WorldScan=0,SceneTime=0,Elapsed=0,RockAngle=0,RockVel=0,FallSide=1,CreakCool=0,PrevRockVel=0,FadeIn=0;
 int32 ScriptLine=0,RockSign=0;bool bRockUsed=false;
 float RockBufDir=0.f,RockBufT=0.f;
 FVector SpiralRoot=FVector::ZeroVector;bool bSpiralRootInit=false,bDofSet=false;
 /** Stage 34: physical fall state. */
 float FallTheta=0.f,FallOmega=0.f,FallTheta0=0.f,HitTime=-1.f;double SlowMoUntil=0.0;bool bSlowMo=false;
 FVector FallPivot=FVector::ZeroVector;
 TArray<TWeakObjectPtr<AStaticMeshActor>> ChairChunks;
 void BreakChair(const FTransform& ChairXf,const FVector& EyeAtHit);
 void EndSlowMo();
 void SetCaptiveFocus(float Distance,float FStop);
 void ClearCaptiveFocus();
 FVector ViewFrom;FRotator ViewRotation;
 FVector ChairSpot=FVector(600,-4700,680);float ChairFacing=-90.f;
 // stage 38: the chair stands the way the tied man looks (it used to stand sideways); the doctor acts on his own clock
 float ChairYaw=180.f,RaccoonT=0.f,NextLineAt=0.f,InjectAt=0.f,SheetAt=-1.f,TalkW[4]={0.f,0.f,0.f,0.f};
 bool bPrep=false,bRockEver=false;
 TWeakObjectPtr<AActor> Sheet;
 void PlaceChair();
 void UpdateRig(float Dt,bool bCamera,float Strain);
 void CreateSheet();
 void TickStakeScene(float Dt);
 bool bStakeDone=false;
 TWeakObjectPtr<AActor> SceneCamera;
 void SetStage(EDvorPrologue Value,const FString& Task);
 void PrepareWorld();
 void StartLoading();
 void StartEncounter();
 void TickLoading(float Dt);
 void TickEncounter(float Dt);
 void StartTitle();
 void TickTitle(float Dt);
 void StartCaptive();
 void TickCaptive(float Dt);
 void StartBreakout();
 void TickBreakout(float Dt);
 void SpawnFighters();
 /** Open floor near a point (not on furniture, capsule-sized gap, away from the player and other picks). */
 FVector FreeFloorNear(const FVector& Want,const TArray<FVector>& Taken) const;
 void TickFight(float Dt);
 void TickPuppets(float Dt);
 void SetupPuppets();
 void CreateVaccineProps();
 void PlayPuppet(ASkeletalMeshActor* A,const FString& Species,const TCHAR* Clip,bool Loop=true,float Rate=1.f);
 AStaticMeshActor* SpawnProp(const TCHAR* Mesh,const FTransform& Xf,bool Physics,const FName& Tag);
 void RestoreView();
 class APlayerController* PC() const;
};
