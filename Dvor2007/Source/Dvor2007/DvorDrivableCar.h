#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorDrivableCar.generated.h"

class UBoxComponent;
class UStaticMesh;
class UStaticMeshComponent;
class USpringArmComponent;
class UCameraComponent;
class USpotLightComponent;
class ADvorCharacter;

/**
 * Stage 14: drivable courtyard car (no Chaos Vehicles plugin needed).
 * "Physics-lite" arcade model: engine/brake/reverse, coast + air drag, speed-dependent smoothed steering (bicycle model),
 * lateral grip, Space = handbrake drift. Box root is moved with a sweep, so the car collides with the world; walls bounce
 * and slide, pedestrians (ADvorPedestrian) are knocked down with a velocity change proportional to the impact speed.
 * Visual only: wheels spin/steer, body pitches/rolls on a spring (fake suspension), follows the ground under the wheels.
 * Driving is done by ADvorCharacter (no possession): E near the driver door -> view target blends to the chase camera
 * (spring arm + lag); E again -> exits to a free spot next to the car (capsule check), first person again.
 * Meshes are properties so editor Python can switch between the VAZ-2104 pack (default) and e.g. SM_Luaz_01 + SM_Luaz_01_Wheel.
 */
UCLASS()
class DVOR2007_API ADvorDrivableCar : public AActor
{
	GENERATED_BODY()
public:
	ADvorDrivableCar();
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Xf) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	// ---------------------------------------------------------------- visuals
	/** Body parts (all attached to the tilting body). Up to 6 used. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") TArray<TObjectPtr<UStaticMesh>> BodyMeshes;
	/** Wheel meshes, slot 0..3 (a single entry is reused for all four). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") TArray<TObjectPtr<UStaticMesh>> WheelMeshes;
	/** Optional hub caps, slot 0..3 (spin/steer with the wheel). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") TArray<TObjectPtr<UStaticMesh>> CapMeshes;
	/** true: wheel meshes are modelled in place in body space (VAZ-2104 pack), wheel centre = mesh bounds centre.
	 *  false: wheel meshes are centred on their origin and placed at WheelCenters (mesh space of the body). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") bool bWheelsInBodySpace = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") TArray<FVector> WheelCenters;
	/** Used when !bWheelsInBodySpace: wheels on the right side get yaw 180 (one mesh for both sides). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") bool bMirrorRightWheels = true;
	/** Wheel radius in mesh units (0 = from the wheel mesh bounds). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") float WheelRadiusOverride = 0.f;
	/** Mesh yaw so that the car front points along actor +X (VAZ pack: -90). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") float VisualYaw = -90.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") float VisualScale = 1.45f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") FVector VisualOffset = FVector::ZeroVector;
	/** Collision box half size (0 = from the body bounds). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") FVector CollisionExtent = FVector::ZeroVector;
	/** Box bottom above the ground: curbs lower than this are driven over. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") float GroundClearance = 18.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Mesh") bool bHeadlights = true;

	// ---------------------------------------------------------------- driving model (cm, s)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float MaxSpeed = 1600.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float MaxReverseSpeed = 450.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float EngineAccel = 470.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float ReverseAccel = 300.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float BrakeDecel = 1250.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float HandbrakeDecel = 520.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float CoastDecel = 110.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float AirDrag = 0.00012f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float MaxSteerAngle = 33.f;
	/** Steering angle multiplier at MaxSpeed (1 at standstill). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float HighSpeedSteer = 0.36f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float SteerRate = 3.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float SteerReturnRate = 5.5f;
	/** 0 = from the wheel positions. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float WheelBase = 0.f;
	/** Lateral slip damping (1/s): higher = more grip. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float Grip = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float HandbrakeGrip = 1.2f;
	/** How much of a yaw change the velocity follows directly (1 = rails, 0 = ice). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float VelocityAlign = 0.85f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float HandbrakeAlign = 0.12f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float DriftYawBoost = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float WallRestitution = 0.25f;
	/** Below this impact speed a pedestrian is just an obstacle. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float PedHitMinSpeed = 150.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float PedImpulseScale = 1.f;
	/** Head-on hits below this speed (cm/s, ~20 km/h) knock the pedestrian under the car instead of throwing them. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float RollOverSpeed = 560.f;
	/** Stage 16: highest curb/step (cm above the ground under the car) the car climbs instead of stopping at it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float MaxStepUp = 32.f;
	/** Stage 16: scale of the velocity given to knockable props (ADvorKnockable) the car runs into. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") float PropPushScale = 1.f;
	/** Stage 16: comic pedestrian launch (exaggerated, speed scaled, upward + spin) and test blood. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") bool bComicHits = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") bool bHitBlood = true;
	/** Stage 16: 0.3 s of 0.3x slow motion on a hard pedestrian hit (off with -DvorNoSlowMo). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Drive") bool bHitSlowMo = true;

	// ---------------------------------------------------------------- fake suspension
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Body") float PitchPerAccel = 0.0018f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Body") float RollPerLatAccel = 0.0022f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Body") float MaxTilt = 4.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Body") float SpringStiffness = 55.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Body") float SpringDamping = 9.f;

	// ---------------------------------------------------------------- interaction / camera (actor space, origin = box centre)
	/** Where the hidden driver capsule is kept while driving (0 = auto, left front seat). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Driver") FVector DriverSeat = FVector::ZeroVector;
	/** Driver door point at ground level (0 = auto, left side). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Driver") FVector DriverDoor = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Driver") float EnterReach = 170.f;
	/** Exit is refused above this speed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Driver") float ExitMaxSpeed = 280.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float ArmLength = 560.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float ArmPivotHeight = 70.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float CamPitch = -11.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float CamLagSpeed = 7.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float CamRotLagSpeed = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float BlendIn = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float BlendOut = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float BaseFOV = 80.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float MaxSpeedFOV = 92.f;
	// stage 15: free orbit camera (mouse = full 360 around the car, stays where you put it)
	/** Total arm pitch limits (deg, negative = camera above looking down). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float OrbitPitchMin = -35.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float OrbitPitchMax = 25.f;
	/** Mouse wheel zoom range and step (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float ArmLengthMin = 350.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float ArmLengthMax = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float ZoomStep = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float ZoomInterpSpeed = 8.f;
	/** Off by default: the camera never swings back behind the car on its own. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") bool bAutoRecentre = false;
	/** With bAutoRecentre: seconds without mouse input before recentring, minimum forward speed (cm/s), rate. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float RecentreDelay = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float RecentreMinSpeed = 700.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float RecentreRate = 1.2f;
	/** How fast the look-back (middle mouse held) swings the camera (1/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor|Car|Camera") float LookBackSpeed = 14.f;

	// ---------------------------------------------------------------- API (character / tests)

 void ReceiveImpact(float Damage,const FVector& At,const FVector& Impulse,AActor* Attacker=nullptr);
 void ToggleView();void InitDamage();void TickDamage(float Dt);void StainBody(const FVector& WorldPoint);
 bool IsFirstPerson() const {return bCockpit;}
 float Health=250.f,DoorHealth=85.f;
 bool bDoorTorn=false,bCockpit=false;
 int32 EnemyHits=0,BloodMarks=0;
 UPROPERTY(Transient) TObjectPtr<UCameraComponent> CabinCam;
 UPROPERTY(Transient) TObjectPtr<class UPoseableMeshComponent> DriverVisual;
 UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> DriverDoorPart;
 UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> EngineSmoke;
 UPROPERTY(Transient) TArray<TObjectPtr<class UDecalComponent>> BodyStains;
 float SmokeAge=0.f,DamageCooldown=0.f;
 bool SetDriver(ADvorCharacter* C);
	void ClearDriver();
	ADvorCharacter* GetDriver() const { return Driver; }
	bool HasDriver() const { return Driver != nullptr; }
	/** Per-frame input (consumed and cleared by Tick). Throttle: +1 W, -1 S. Steer: +1 right. */
	void SetDriveInput(float Throttle, float Steer) { InThrottle = FMath::Clamp(Throttle, -1.f, 1.f); InSteer = FMath::Clamp(Steer, -1.f, 1.f); }
	void SetHandbrake(bool b) { bHandbrake = b; }
	/** Chase camera orbit relative to the car (deg). */
	void SetCameraLook(float RelYaw, float RelPitch) { LookYaw = RelYaw; LookPitch = RelPitch; }
	/** Mouse wheel: +1 = one notch towards the car. */
	void AddCameraZoom(float Notches) { TargetArm = FMath::Clamp(TargetArm - Notches * ZoomStep, ArmLengthMin, ArmLengthMax); }
	void SetLookBack(bool b) { bLookBack = b; }
	bool IsLookBack() const { return bLookBack; }
	float GetArmTarget() const { return TargetArm; }
	float GetArmCurrent() const { return CurArm; }
	/** Where the chase camera looks relative to the car nose (deg, 0 = behind the car looking forward). */
	float GetCamRelYaw() const;
	float GetCamPitch() const;
	FVector GetDriverSeatWorld() const;
	FVector GetDriverDoorWorld() const;
	bool IsNearDriverDoor(const FVector& P) const;
	FString GetPrompt(const AActor* For) const;
	/** Free standing spot for a capsule next to the car (driver side first). */
	bool FindExitSpot(const AActor* Who, float Radius, float HalfHeight, FVector& Out) const;
	UCameraComponent* GetChaseCamera() const { return ChaseCam; }

	UFUNCTION(BlueprintCallable, Category = "Dvor|Car") float GetForwardSpeed() const { return FVector::DotProduct(Vel, GetActorForwardVector()); }
	UFUNCTION(BlueprintCallable, Category = "Dvor|Car") float GetSpeedKmh() const { return Vel.Size2D() * 0.036f; }
	float GetSteerDeg() const { return SteerDeg; }
	float GetWheelTurns() const { return WheelAngle / 360.f; }
	float GetBodyPitch() const { return TiltPitch; }
	float GetBodyRoll() const { return TiltRoll; }
	float GetSlipSpeed() const { return FMath::Abs(FVector::DotProduct(Vel, GetActorRightVector())); }
	float GetYaw() const { return Yaw; }
	int32 GetPedHits() const { return PedHits; }
	int32 GetRunOvers() const { return RunOvers; }
	int32 GetWallHits() const { return WallHits; }
	int32 GetKnockHits() const { return KnockHits; }
	int32 GetStepUps() const { return StepUps; }
	bool IsSlowMo() const { return SlowMoUntil > 0.0; }
	int32 GetSlowMoCount() const { return SlowMoCount; }
	FString GetLastHit() const { return LastHit; }
	bool IsHandbrake() const { return bHandbrake; }
	/** Test-only: teleport + stop. */
	UFUNCTION(BlueprintCallable, Category = "Dvor|Car|Test") void TestPlace(FVector Loc, float NewYaw);

protected:
	virtual void BeginPlay() override;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Box;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> Visual;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> Tilt;
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UStaticMeshComponent>> BodyParts;
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<USceneComponent>> SteerPivots;
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<USceneComponent>> SpinPivots;
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UStaticMeshComponent>> WheelParts;
	UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UStaticMeshComponent>> CapParts;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> SpringArm;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> ChaseCam;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpotLightComponent> LightL;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpotLightComponent> LightR;
	UPROPERTY(Transient) TObjectPtr<ADvorCharacter> Driver;

	// derived layout (actor space)
	FVector BoxExt = FVector(200.f, 85.f, 55.f);
	float RootHeight = 73.f;      // actor origin above the ground
	float WheelR = 30.f;          // world cm
	float Track = 140.f;
	float HalfLen = 200.f, HalfWid = 86.f;
	FVector AxleLocal = FVector(-1.f, 0.f, 0.f);
	float SpinSign = 1.f;
	TArray<FVector> WheelActor;   // wheel centres (actor space)
	TArray<bool> bFront;

	// state
	FVector Vel = FVector::ZeroVector;
	float VelZ = 0.f, Yaw = 0.f, YawRate = 0.f, SteerDeg = 0.f, WheelAngle = 0.f;
	float TerrainPitch = 0.f, TerrainRoll = 0.f;
	float TiltPitch = 0.f, TiltRoll = 0.f, TiltPitchV = 0.f, TiltRollV = 0.f;
	float InThrottle = 0.f, InSteer = 0.f, LookYaw = 0.f, LookPitch = 0.f;
	float FollowYaw = 0.f, BackBlend = 0.f, TargetArm = 560.f, CurArm = 560.f;
	bool bLookBack = false;
	bool bHandbrake = false, bSettled = false;
	TArray<TWeakObjectPtr<AActor>> GroundIgnore;
	int32 PedHits = 0, WallHits = 0, KnockHits = 0, StepUps = 0, SlowMoCount = 0, RunOvers = 0;
	TMap<TWeakObjectPtr<AActor>, float> RunOverX;
	void RunOverPeds(float Dt);
	double SlowMoUntil = 0.0; // platform seconds (real time) when the hit slow motion ends
	bool TryStepUp(const FVector& Remain, const FHitResult& Block, FHitResult& OutHit);
	void PushProps(float Dt);
	void OnPedHit(class ADvorPedestrian* P, const FVector& Imp, const FHitResult& Hit, float Sp);
	void UpdateSlowMo();
	FString LastHit;

	void ApplyConfig();
	void Simulate(float Dt);
	void MoveSwept(const FVector& Delta, const FRotator& NewRot);
	bool GroundUnder(const FVector& World, float& OutZ) const;
	bool GroundTrace(FHitResult& H, const FVector& A, const FVector& B, struct FCollisionQueryParams Q) const;
	void FollowGround(float Dt, FVector& Loc);
	void UpdateVisuals(float Dt, float LongAcc, float LatAcc);
	void AddQueryIgnores(struct FCollisionQueryParams& Q) const;
	float ActorWheelBase() const;
};
