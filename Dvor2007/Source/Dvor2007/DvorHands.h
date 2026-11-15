#pragma once
#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "DvorHands.generated.h"

class UPoseableMeshComponent;
class UStaticMeshComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;
class UTexture;
class ADvorCharacter;

/**
 * First-person hands for the "smoke" (C) and "beer" (B) actions.
 * Placeholder arms: Epic SKM_Manny_Simple driven procedurally (two-bone IK + hand orientation + finger curls) on a
 * UPoseableMeshComponent attached to the camera; head/legs collapsed, mesh only visible while an action runs.
 * Props are own primitives (engine BasicShapes + project material instances). Beer gives a temporary, game-only
 * movement bonus (no stacking, timer refresh). All state is transient: nothing is saved, a new session starts clean.
 */
UCLASS(ClassGroup = (Dvor), meta = (BlueprintSpawnableComponent))
class DVOR2007_API UDvorHandsComponent : public USceneComponent
{
	GENERATED_BODY()
public:
	UDvorHandsComponent();
	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// --- tuning (documented in OPENING_NOTES) ---
	UPROPERTY(EditAnywhere, Category = "Dvor|Beer") float BeerSpeedMul = 1.0f;    // stage 35: the buzz no longer speeds the hero up
	UPROPERTY(EditAnywhere, Category = "Dvor|Beer") float BeerDuration = 20.f;    // seconds of buzz per bottle
	UPROPERTY(EditAnywhere, Category = "Dvor|Beer") int32 SipsPerBottle = 1;
	UPROPERTY(EditAnywhere, Category = "Dvor|Beer") float BeerCooldown = 1.0f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Smoke") float SmokeCooldown = 4.0f;

	/** Key handlers. Return a short result code: "start", "finish_early", "blocked_lying", "busy", "cooldown", "empty", "moving", "ignored". */
	FString RequestSmoke();
	FString RequestBeer();
	/** Clean, fast put-away (sprint/jump/fall). No bonus if the sip did not complete. */
	void Interrupt(const FString& Reason);

	float GetSpeedMul() const { return BeerTimeLeft > 0.f ? BeerSpeedMul : 1.f; }
	float GetBeerTimeLeft() const { return BeerTimeLeft; }
	/** Stage 35: beer is a resource - up to MaxBeer bottles of three brands, one press drinks one bottle. */
	static constexpr int32 MaxBeer = 3;
	int32 Beer[3] = { 1, 0, 0 };   // 0 «Волжское светлое», 1 «Девятка крепкое», 2 «НЯ! клубничный крафтовый эль»
	int32 SelBeer = 0, DrinkingBrand = 0, BottlesDrunk = 0;
	int32 BeerTotal() const { return Beer[0] + Beer[1] + Beer[2]; }
	/** Returns how many bottles fit (the rest stay where they were). */
	int32 AddBeer(int32 Brand, int32 Count = 1);
	void CycleBeer();
	static const TCHAR* BeerName(int32 Brand);
	static const TCHAR* BeerShort(int32 Brand);
	int32 GetSipsLeft() const { return BeerTotal(); }
	void AddBeerBottles(int32 Count) { AddBeer(0, Count); }
	float GetCooldownLeft() const { return Cooldown; }
	FString GetActName() const;
	FString GetPhaseName() const;
	float GetActTime() const { return ActT; }
	bool IsBusy() const { return Act != 0; }
	FString GetStatusLine() const;
	bool IsArmsVisible() const;
	float GetHeadTilt() const { return HeadTilt; }
	/** Stage 36 test metric: degrees between the forearm and the line wrist -> middle knuckle (0 = straight, > 60 reads broken). */
	float WristBend(bool bRight) const;
	float MaxWristBend[2] = { 0.f, 0.f };
	/** Stage 35: the arms mesh (blood stains stay on the hands and the sleeve). */
	class UMeshComponent* GetArmsMesh() const;
	bool IsFlameOn() const { return bFlame; }
	bool IsLit() const { return bLit; }
	bool AnyPropVisible() const;
	/** Stage 15: the flicked cigarette butt flying / lying on the ground (not counted as a held prop). */
	bool IsButtActive() const { return bButt; }
	bool IsButtResting() const { return bButt && bButtRest; }
	bool IsMaleArms() const { return bMaleArms; }
	/** Stage 37c: the shoulder joint in the camera's space and the length of the arm to the wrist (for scenes that reach for something). */
	FVector ShoulderAt(bool bRight) const { return ShoulderCam[bRight ? 0 : 1]; }
	float ArmLength(bool bRight) const { return ArmLen[bRight ? 0 : 1]; }
	float ArmLen[2] = { 54.f, 54.f };
	void PlayPunch(bool Heavy);
	void SetGuard(bool On) { bGuard=On; }
	void SetWeaponPose(bool On,float Recoil,bool Reload,const FVector& Offset=FVector::ZeroVector) { bWeaponPose=On;WeaponRecoil=Recoil;bReloadPose=Reload;WeaponOffset=Offset; }
	FVector WeaponOffset=FVector::ZeroVector;
	/** Stage 41: the rifle held exactly while it is raised or reloaded - where its grip and the left hand are (camera space),
	 *  how it is turned, the left hand's roll (0 = under the rifle, PI = palm over it) and curl. W = 0: the old fixed poses. */
	void SetWeaponHands(float W,const FVector& R,const FVector& L,const FQuat& Q,float LRoll,float LCurl) { WHandW=W;WHandR=R;WHandL=L;WHandQ=Q;WHandRoll=LRoll;WHandCurl=LCurl; }
	float WHandW=0.f,WHandRoll=0.f,WHandCurl=.65f;
	FVector WHandR=FVector::ZeroVector,WHandL=FVector::ZeroVector;
	FQuat WHandQ=FQuat::Identity;
	bool bWeaponPose=false,bReloadPose=false,bLeftPunch=false;
	float WeaponRecoil=0.f,CombatPoseWeight=0.f;
	float PunchT=-1.f;
	bool bGuard=false,bHeavyPunch=false;
	/** Story-owned first-person hands; positions/rotations use the same grip frame as the melee kit. */
	void SetStoryPose(const FVector& R,const FQuat& RQ,const FVector& L,const FQuat& LQ,float RCurl,float LCurl,float Weight=1.f,float Lean=0.f);
	void ClearStoryPose() { bStoryPose=false; CombatPoseWeight=1.f; }
	/** Stage 37: orientation for SetStoryPose from where the fingers point and where the palm faces (camera space).
	 *  The thumb side is N x F for the right hand and F x N for the left one (see InitRig). */
	static FQuat StoryQuat(bool bRight, const FVector& Fingers, const FVector& PalmNormal)
	{
		const FVector F = Fingers.GetSafeNormal();
		const FVector N = (PalmNormal - F * (PalmNormal | F)).GetSafeNormal();
		const FVector A = bRight ? FVector::CrossProduct(N, F) : FVector::CrossProduct(F, N);
		return FRotationMatrix::MakeFromXY(A, bRight ? -N : N).ToQuat();
	}
	float StoryHandTargetError=0.f;

	/** Test metrics (reset per action). */
	TMap<FString, float> Metric;
	FString LastInterrupt;
	int32 SipsCompleted = 0;
	int32 SmokesCompleted = 0;
	/** World-space points for the autotest (valid while busy). */
	FVector GetBoneWorld(FName Bone) const;
	FVector MouthWorld() const;
	FVector CigFilterWorld() const;
	FVector CigTipWorld() const;
	/** Stage 37d, automation: +1 when the model's burning end looks away from the mouth end, -1 when it is the wrong way round, 0 without the model. */
	float CigWay() const;
	FVector FlameWorld() const;
	FVector BottleMouthWorld() const;

protected:
	bool bStoryPose=false;
	FVector StoryR,StoryL; FQuat StoryRQ,StoryLQ;
	float StoryRCurl=0.f,StoryLCurl=0.f,StoryWeight=0.f,StoryLean=0.f;
	/** Auto: 0 = Rot as given; 1 = keep the thumb-side axis (the axis of the held thing), take the palm from the forearm line;
	 *  2 = keep the palm normal, take the thumb side from the forearm line. Either way the fingers leave the wrist straight. */
	struct FPose { FVector Pos = FVector::ZeroVector; FQuat Rot = FQuat::Identity; float CurlIM = 0.f, CurlRP = 0.f, CurlT = 0.f; uint8 Auto = 0;
		/** Wrap: radius (cm) of a handle the four fingers close around (per-joint flexion from the phalanx lengths), WrapW its
		 *  weight; Oblique (deg, Auto 1): how far the handle is turned from the knuckle line toward the fingers. */
		float Wrap = 0.f, WrapW = 0.f, Oblique = 0.f; };
	struct FKey { float T; FPose P; };
	struct FFinger { int32 Bone; float MaxDeg; int32 Group; FVector AxisLocal; float Mul = 1.f; float Phase = 0.f; float Om = 16.f; FVector OppAxisLocal = FVector::ZeroVector; float LenPrev = 0.f, LenThis = 0.f; };

	void InitRig();
	void CalibrateBottle();
	float BotCurl = 0.6f, BotGrip = 3.8f, BotMinR = 0.f;
	/** Stage 36: finger curl and palm clearance for a handle of a given radius (the middle of the closed fist is the anchor). */
	FPose MakeGrip(const FVector& Pos, const FVector& Handle, float Radius, float ObliqueDeg, float ThumbCurl = 1.f) const;
	float GripRho[2] = { 2.3f, 2.3f };   // handle radius + half a finger, per hand (anchor A_Grip)
	void BuildTimelines();
	FPose MakePose(const FVector& Pos, FVector ThumbSide, FVector Palm, float IM, float RP, float T, uint8 Auto = 0) const;
	FPose Sample(const TArray<FKey>& K, float T) const;
	static FPose Blend(const FPose& A, const FPose& B, float W);
	void SolveFrame(const FPose& R, const FPose& L, int32 AnchorR, int32 AnchorL);
	void FK(const TArray<FTransform>& Loc, TArray<FTransform>& Out) const;
	void PlaceArm(bool bRight, const FVector& HandPos, const FQuat& HandRot, const FPose& P, TArray<FTransform>& Loc);
	FVector AnchorPoint(bool bRight, int32 Anchor, const TArray<FTransform>& Cam) const;
	void UpdateProps();
	void TickEvents(float Prev, float Now);
	void EndAction(bool bCompleted);
	void StartAway(float Dur);
	void Hint(const FString& S, float Sec = 2.5f);
	void SpawnPuff(const FVector& WorldPos, const FVector& Vel, float Size0, float Size1, float Alpha, float Life, const FLinearColor& Tint = FLinearColor(0.62f, 0.62f, 0.64f));
	void CigFrame(FVector& Filter, FVector& Axis) const;
	void ApplyBeerLook(int32 Brand);
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> BeerLabelMid;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> BeerGlassMid;
	UPROPERTY(Transient) TObjectPtr<class UTexture> BeerLabels[3];
	void PackFrame(FVector& Top, FVector& Up, FVector& Centre, FVector& Nrm) const;
	void LaunchButt();
	void TickButt(float Dt);
	void TickPuffs(float Dt);
	UStaticMeshComponent* MakePart(UStaticMesh* Mesh, UMaterialInterface* Mat);
	FTransform CamToWorld() const { return GetComponentTransform(); }
	ADvorCharacter* Char() const;

	UPROPERTY(Transient) TObjectPtr<UPoseableMeshComponent> Arms;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Mids;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> FlameLight;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> EmberLight;

	UStaticMeshComponent *CigPaper = nullptr, *CigFilter = nullptr, *Ember = nullptr, *Lighter = nullptr, *LighterCap = nullptr, *Flame = nullptr;
	UStaticMeshComponent* DetailedCig=nullptr;
	UStaticMeshComponent *BotBody = nullptr, *BotShoulder = nullptr, *BotNeck = nullptr, *BotCap = nullptr;
	UMaterialInstanceDynamic *EmberMid = nullptr, *FlameMid = nullptr;
	struct FPuff { UStaticMeshComponent* C = nullptr; UMaterialInstanceDynamic* M = nullptr; FVector P, V; float Age = 0, Life = 0, S0 = 0, S1 = 0, A = 0, Spin = 0, SpinV = 0; };
	UStaticMeshComponent *PackBox = nullptr, *PackTip1 = nullptr, *PackTip2 = nullptr;
	UStaticMeshComponent *ButtPaper = nullptr, *ButtFilter = nullptr, *ButtEmber = nullptr;
	UMaterialInstanceDynamic* ButtEmberMid = nullptr;
	UPROPERTY(Transient) TArray<TObjectPtr<UTexture>> SmokeTex;
	bool bSpriteSmoke = false, bMaleArms = false, bMetaArms = false, bCigGone = false;
	/** Stage 35: the head goes back with the bottle - degrees of view pitch currently added by the sip. */
	float HeadTilt = 0.f, HeadTiltApplied = 0.f;
	float CigBurn = 0.f;
	bool bButt = false, bButtRest = false;
	FVector ButtP = FVector::ZeroVector, ButtV = FVector::ZeroVector, ButtAxis = FVector::ForwardVector, ButtSpinAx = FVector::RightVector;
	float ButtAge = 0.f, ButtLen = 8.4f, ButtPuffT = 0.f;
	TArray<FPuff> Puffs;

	// rig
	bool bRig = false;
	FTransform MeshRel;
	TArray<FTransform> RefLocal, RefCam, CamPose;
	TArray<int32> Parent;
	int32 BClav[2], BUpper[2], BLower[2], BHand[2];
	int32 BIdx2[2], BIdx3[2], BMid2[2], BMid3[2], BIdx1[2], BPinky1[2], BPinky2[2], BMid1[2], BRing2[2], BThumb3[2];
	TArray<int32> Hide;
	TArray<float> TwistFrac;   // forearm twist bones: share of the hand roll (by position along the forearm), -1 = not a twist bone
	TArray<FFinger> Fingers[2];
	FQuat HandFrameLocal[2];
	FVector PalmLocal[2], ThumbSideLocal[2];
	FVector AnchorOff[2];
	FVector ShoulderCam[2];
	// stage 30c: overlapping motion - the hands trail camera turns and breathe, each finger settles on its own spring
	// (index leads, pinky trails), so grips close in a wave instead of all joints moving as one rubber piece.
	void UpdateSway(float Dt);
	float SwayWeight(const FPose& R) const;
	bool IsFreeFist(bool bRight) const;
	FVector SwayOff = FVector::ZeroVector, SwayVel = FVector::ZeroVector;
	FQuat PrevCamQ = FQuat::Identity;
	bool bHavePrevCam = false, bKitGripFrame = false;
	float TickDt = 0.f, LastSolveClock = -1.f;
	TArray<float> FCurl[2], FCurlV[2];

	// timelines (camera space; Pos = anchor point of the held prop)
	TArray<FKey> SmokeR, SmokeL, BeerR, BeerL;
	FPose LowR, LowL;
	FPose CurR, CurL, AwayFromR, AwayFromL;

	// state
	int32 Act = 0; // 0 none, 1 smoke, 2 beer
	float ActT = 0.f;
	float ActLen = 0.f;
	bool bAway = false;
	float AwayT = 0.f, AwayLen = 0.6f;
	bool bLit = false, bFlame = false, bSipGiven = false;
	float EmberHeat = 0.f;
	float Cooldown = 0.f;
	float BeerTimeLeft = 0.f;
	int32 SipsLeft = 4;
	float PuffClock = 0.f;
	float HintGate = 0.f;
	float Clock = 0.f;
	float FallT = 0.f;
};
