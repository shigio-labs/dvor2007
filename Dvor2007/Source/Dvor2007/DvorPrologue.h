#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DvorPrologue.generated.h"

class ADvorCharacter;
class ASkeletalMeshActor;
class AStaticMeshActor;
class ADvorEnemy;

/** Story stages. Old numbers kept (tests read them); stage 30 values are appended, use Order() to compare. */
UENUM()
enum class EDvorPrologue : uint8 { Wake, Kitchen, ToShop, Shopping, ReturnHome, Encounter, Blackout, Complete, Loading, Title, Captive, Breakout, Fight, Cleared, Stairs, YardLoading, Yard };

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
 float GoalDistance=0.f;
 int32 StandTaken=0,Announcements=0;
 int32 StandLeft() const { return StandBottles.Num()-StandTaken; }
 /** The hero was beaten down: where he comes to. In the yard chapter - at the entrance door, the wave starts over (the dead stay). */
 bool OnHeroRespawn(FVector& At,float& Yaw);
 int32 YardDeaths=0;
 FVector GetStandLocation() const { return StandAt; }
private:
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
 void BuildStand(const FVector& At,float Yaw);
 void Announce(const FString& Text,float Seconds=4.8f);
 struct FLine {FString Who,Text;float Seconds;FName Cue;};
 struct FPuppet { TWeakObjectPtr<ASkeletalMeshActor> A; FString Species; FVector Stand=FVector::ZeroVector; FRotator Facing=FRotator::ZeroRotator;
  FVector SmL=FVector::ZeroVector,SmR=FVector::ZeroVector,SmLook=FVector::ZeroVector; bool bSm=false,bWalking=false; };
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
