#include "DvorCharacter.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/DecalComponent.h"
#include "DvorGore.h"
#include "DvorDismember.h"
#include "Components/AudioComponent.h"
#include "DvorShop.h"
#include "DvorPrologue.h"
#include "DvorMeleeKit.h"
#include "PhysicsEngine/PhysicsHandleComponent.h"
#include "DvorMelee.h"
#include "DvorWorldSetup.h"
#include "Components/BoxComponent.h"
#include "DvorBlendAnim.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/AnimSequence.h"
#include "Sound/SoundBase.h"
#include "DvorDoor.h"
#include "DvorSwitch.h"
#include "DvorSeat.h"
#include "DvorDrivableCar.h"
#include "DvorHands.h"
#include "DvorScreenFilter.h"
#include "DvorEnemy.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputMappingContext.h"
#include "InputAction.h"
#include "InputModifiers.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/TargetPoint.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<int32> CVarGunAnim(TEXT("dvor.gun.anim"), 1, TEXT("Stage 41: 1 = the rifle is raised into the view when taken and reloaded as a motion (held tilted, the left hand to the magazine and to the bolt), 0 = the old way (appears in place, dips below the frame to reload)."));
#include "InputKeyEventArgs.h"
#include "DvorKnockable.h"
#include "DvorOpening.h"
#include "DvorScenes.h"
#include "DvorAnimal.h"
#include "Components/BoxComponent.h"
#include "DvorHudAtlas.h"
#include "DvorAudio.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"

ADvorCharacter::ADvorCharacter()
{
	Shopping=CreateDefaultSubobject<UDvorShoppingComponent>(TEXT("Shopping"));
 Prologue=CreateDefaultSubobject<UDvorPrologue>(TEXT("Prologue"));
	PrimaryActorTick.bCanEverTick = true;
 PropHandle=CreateDefaultSubobject<UPhysicsHandleComponent>(TEXT("PropHandle"));
 PropHandle->LinearStiffness=2800;PropHandle->LinearDamping=160;PropHandle->AngularStiffness=2200;PropHandle->AngularDamping=140;
	GetCapsuleComponent()->InitCapsuleSize(34.f, 88.f);
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(GetCapsuleComponent());
	Camera->SetRelativeLocation(FVector(0.f, 0.f, EyeHeight));
	Camera->bUsePawnControlRotation = true;
	Camera->SetFieldOfView(90.f);
 Camera->SetEnableFirstPersonScale(true);Camera->SetFirstPersonScale(.35f);
	Hands = CreateDefaultSubobject<UDvorHandsComponent>(TEXT("Hands"));
	Hands->SetupAttachment(Camera);
 MeleeKit=CreateDefaultSubobject<UDvorMeleeKit>(TEXT("MeleeKit"));MeleeKit->SetupAttachment(Camera);
 ScreenFilter=CreateDefaultSubobject<UDvorScreenFilter>(TEXT("ScreenFilter"));
 Opening=CreateDefaultSubobject<UDvorOpening>(TEXT("Opening"));
 Scenes=CreateDefaultSubobject<UDvorScenes>(TEXT("Scenes"));
	bUseControllerRotationYaw = true;
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
	GetCharacterMovement()->MaxStepHeight = 40.f;
	GetCharacterMovement()->SetWalkableFloorAngle(50.f);
	// Stage 30 feel: near-instant start/stop, some air control (the old values felt "heavy").
	GetCharacterMovement()->JumpZVelocity = 420.f;
	GetCharacterMovement()->MaxAcceleration = 4200.f;
	GetCharacterMovement()->BrakingDecelerationWalking = 3800.f;
	GetCharacterMovement()->GroundFriction = 9.f;
	GetCharacterMovement()->AirControl = 0.32f;
	// stage 16y: walking into props never shoves them (only the car and the explicit kick, F)
	GetCharacterMovement()->bEnablePhysicsInteraction = false;
}

void ADvorCharacter::BuildInput()
{
	if (IMC) return;
	IMC = NewObject<UInputMappingContext>(this, TEXT("IMC_DvorRuntime"));
	IA_Move = NewObject<UInputAction>(this, TEXT("IA_DvorMove")); IA_Move->ValueType = EInputActionValueType::Axis2D;
	IA_Look = NewObject<UInputAction>(this, TEXT("IA_DvorLook")); IA_Look->ValueType = EInputActionValueType::Axis2D;
	IA_Jump = NewObject<UInputAction>(this, TEXT("IA_DvorJump")); IA_Jump->ValueType = EInputActionValueType::Boolean;
	IA_Interact = NewObject<UInputAction>(this, TEXT("IA_DvorInteract")); IA_Interact->ValueType = EInputActionValueType::Boolean;
	IA_Sprint = NewObject<UInputAction>(this, TEXT("IA_DvorSprint")); IA_Sprint->ValueType = EInputActionValueType::Boolean;
	IA_Smoke = NewObject<UInputAction>(this, TEXT("IA_DvorSmoke")); IA_Smoke->ValueType = EInputActionValueType::Boolean;
	IA_Beer = NewObject<UInputAction>(this, TEXT("IA_DvorBeer")); IA_Beer->ValueType = EInputActionValueType::Boolean;
	IA_Zoom = NewObject<UInputAction>(this, TEXT("IA_DvorZoom")); IA_Zoom->ValueType = EInputActionValueType::Axis1D;
	IA_LookBack = NewObject<UInputAction>(this, TEXT("IA_DvorLookBack")); IA_LookBack->ValueType = EInputActionValueType::Boolean;
	IA_Kick = NewObject<UInputAction>(this, TEXT("IA_DvorKick")); IA_Kick->ValueType = EInputActionValueType::Boolean;

	auto Swz = [this]() { return NewObject<UInputModifierSwizzleAxis>(this); };
	auto Neg = [this](bool X, bool Y) { UInputModifierNegate* N = NewObject<UInputModifierNegate>(this); N->bX = X; N->bY = Y; N->bZ = false; return N; };
	// W/S -> Y axis (forward), A/D -> X axis (right)
	IMC->MapKey(IA_Move, EKeys::W).Modifiers.Add(Swz());
	{ FEnhancedActionKeyMapping& M = IMC->MapKey(IA_Move, EKeys::S); M.Modifiers.Add(Swz()); M.Modifiers.Add(Neg(true, true)); }
	IMC->MapKey(IA_Move, EKeys::A).Modifiers.Add(Neg(true, false));
	IMC->MapKey(IA_Move, EKeys::D);
	IMC->MapKey(IA_Move, EKeys::Up).Modifiers.Add(Swz());
	{ FEnhancedActionKeyMapping& M = IMC->MapKey(IA_Move, EKeys::Down); M.Modifiers.Add(Swz()); M.Modifiers.Add(Neg(true, true)); }
	IMC->MapKey(IA_Look, EKeys::Mouse2D).Modifiers.Add(Neg(false, true));
	IMC->MapKey(IA_Jump, EKeys::SpaceBar);
	IMC->MapKey(IA_Interact, EKeys::E);
	IMC->MapKey(IA_Sprint, EKeys::LeftShift);
	IMC->MapKey(IA_Smoke, EKeys::C);
	IMC->MapKey(IA_Beer, EKeys::B);
	IMC->MapKey(IA_Zoom, EKeys::MouseWheelAxis);           // car camera zoom
	IMC->MapKey(IA_LookBack, EKeys::MiddleMouseButton);    // car: hold to look back
	IMC->MapKey(IA_Kick, EKeys::F);                        // kick a light prop in front
}

void ADvorCharacter::SetupPlayerInputComponent(UInputComponent* PIC)
{
	Super::SetupPlayerInputComponent(PIC);
	BuildInput();
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			Sub->AddMappingContext(IMC, 10);
		}
	}
	if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(PIC))
	{
		EIC->BindAction(IA_Move, ETriggerEvent::Triggered, this, &ADvorCharacter::Move);
		EIC->BindAction(IA_Look, ETriggerEvent::Triggered, this, &ADvorCharacter::Look);
		EIC->BindAction(IA_Jump, ETriggerEvent::Started, this, &ADvorCharacter::JumpPressed);
		EIC->BindAction(IA_Jump, ETriggerEvent::Completed, this, &ADvorCharacter::JumpReleased);
		EIC->BindAction(IA_Interact, ETriggerEvent::Started, this, &ADvorCharacter::InteractPressed);
		EIC->BindAction(IA_Sprint, ETriggerEvent::Started, this, &ADvorCharacter::SprintOn);
		EIC->BindAction(IA_Sprint, ETriggerEvent::Completed, this, &ADvorCharacter::SprintOff);
		EIC->BindAction(IA_Smoke, ETriggerEvent::Started, this, &ADvorCharacter::SmokePressed);
		EIC->BindAction(IA_Beer, ETriggerEvent::Started, this, &ADvorCharacter::BeerPressed);
		EIC->BindAction(IA_Zoom, ETriggerEvent::Triggered, this, &ADvorCharacter::CarZoom);
		EIC->BindAction(IA_LookBack, ETriggerEvent::Started, this, &ADvorCharacter::LookBackOn);
		EIC->BindAction(IA_LookBack, ETriggerEvent::Completed, this, &ADvorCharacter::LookBackOff);
	EIC->BindAction(IA_Kick, ETriggerEvent::Started, this, &ADvorCharacter::KickPressed);
	}
}

void ADvorCharacter::BeginPlay()
{
	Super::BeginPlay();
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
 if(auto* BodyAsset=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/SK_Player.SK_Player"))){
  GetMesh()->SetSkeletalMeshAsset(BodyAsset);GetMesh()->SetRelativeLocationAndRotation(FVector(0,0,-88),FRotator(0,-90,0));GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
  // Stage 37: the owner sees the body too (legs and trunk when he looks down); the head stays out of the frame because the
  // body stands behind the camera (TickBodyView), and the body's arms fold away while the first-person arms are shown.
  GetMesh()->SetOwnerNoSee(false);GetMesh()->SetCastHiddenShadow(true);GetMesh()->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
  GetMesh()->SetBoundsScale(2.5f);
  GetMesh()->SetAnimInstanceClass(UDvorBlendAnim::StaticClass());
 }
 BodyIdle=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/A_Player_Idle.A_Player_Idle"));
 BodyWalk=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/A_Walk.A_Walk"));
 BodyRun=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/A_Run.A_Run"));
 BodyKick=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/FirstPerson/A_KickFP.A_KickFP"));
 KickView=NewObject<USkeletalMeshComponent>(this,TEXT("FirstPersonKick"));KickView->SetupAttachment(Camera);
 KickView->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Dvor2007/Characters/FirstPerson/SK_KickLeg.SK_KickLeg")));
 KickView->SetRelativeLocationAndRotation(FVector(27,0,-120),FRotator(0,-90,0));
 KickView->SetCollisionEnabled(ECollisionEnabled::NoCollision);KickView->SetOnlyOwnerSee(true);KickView->SetCastShadow(false);
 KickView->SetBoundsScale(4.f);
 KickView->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
 KickView->RegisterComponent();KickView->PlayAnimation(BodyKick,false);KickView->SetPlayRate(0);KickView->SetVisibility(false);
 MeleeSwing=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/S_MeleeSwing.S_MeleeSwing"));
 MeleeFlesh=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/S_MeleeFlesh.S_MeleeFlesh"));
 MeleeHard=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/S_MeleeHard.S_MeleeHard"));
 WeaponView=NewObject<UStaticMeshComponent>(this);WeaponView->SetupAttachment(Camera);WeaponView->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Dvor2007/Weapons/SM_AKM.SM_AKM")));WeaponView->SetCollisionEnabled(ECollisionEnabled::NoCollision);WeaponView->SetCastShadow(false);WeaponView->RegisterComponent();WeaponView->SetVisibility(false);
 MuzzleLight=NewObject<UPointLightComponent>(this);MuzzleLight->SetupAttachment(Camera);MuzzleLight->SetRelativeLocation(FVector(90,13,-13));MuzzleLight->SetLightColor(FLinearColor(1.f,.5f,.12f));MuzzleLight->SetAttenuationRadius(300);MuzzleLight->SetIntensity(0);MuzzleLight->SetCastShadows(false);MuzzleLight->RegisterComponent();
 GunSound=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Weapons/S_AKM.S_AKM"));
 // Stage 37b: footsteps cut from real recordings - five takes for each floor: the flat (linoleum), the stairwell
 // (concrete, with its echo), the yard (asphalt), the shop (tile)
 for(const TCHAR* Kind:{TEXT("In"),TEXT("Stair"),TEXT("Out"),TEXT("Shop")})for(int32 I=1;I<=5;++I)StepSounds.Add(DvorAudio::Load(FString::Printf(TEXT("S37_Step%s%d"),Kind,I)));
 {
  // Stage 35: tracers (a pool of hot streaks), a muzzle flash and one impact flash light
  UStaticMesh* Cyl=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
  UStaticMesh* Sph=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere"));
  if(auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper")))
  {
   TracerMid=UMaterialInstanceDynamic::Create(Base,this);
   TracerMid->SetVectorParameterValue(TEXT("Tint"),FLinearColor(1.f,.78f,.35f));
   TracerMid->SetVectorParameterValue(TEXT("EmissiveColor"),FLinearColor(1.f,.66f,.25f));
   TracerMid->SetScalarParameterValue(TEXT("EmissiveMask"),1.f);TracerMid->SetScalarParameterValue(TEXT("EmissiveStrength"),60.f);
  }
  auto Make=[&](UStaticMesh* M)->UStaticMeshComponent*{
   auto* C=NewObject<UStaticMeshComponent>(this);C->SetStaticMesh(M);if(TracerMid)C->SetMaterial(0,TracerMid);
   C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCastShadow(false);C->SetGenerateOverlapEvents(false);
   C->SetUsingAbsoluteLocation(true);C->SetUsingAbsoluteRotation(true);C->SetUsingAbsoluteScale(true);
   C->SetupAttachment(Camera);C->RegisterComponent();C->SetVisibility(false);return C;};
  for(int32 I=0;I<8;++I)Tracers.Add(Make(Cyl));
  TracerState.SetNum(8);
  {
   // brass
   UMaterialInstanceDynamic* Brass=nullptr;
   if(auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_Chrome.MI_Col_Chrome")))
   {Brass=UMaterialInstanceDynamic::Create(Base,this);Brass->SetVectorParameterValue(TEXT("Tint"),FLinearColor(.78f,.56f,.2f));}
   for(int32 I=0;I<12;++I){auto* C=Make(Cyl);if(Brass)C->SetMaterial(0,Brass);Casings.Add(C);}
   CasingState.SetNum(12);
  }
  MuzzleFlash=Make(Sph);
  ImpactLight=NewObject<UPointLightComponent>(this);ImpactLight->SetupAttachment(Camera);ImpactLight->SetUsingAbsoluteLocation(true);
  ImpactLight->SetLightColor(FLinearColor(1.f,.7f,.35f));ImpactLight->SetAttenuationRadius(220);ImpactLight->SetIntensity(0);ImpactLight->SetCastShadows(false);ImpactLight->RegisterComponent();
 }

	for (TActorIterator<ATargetPoint> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(TEXT("DvorWakeCam")) && FVector::Dist(It->GetActorLocation(), GetActorLocation()) < 600.f)
		{
			bLying = true;
			LieLoc = It->GetActorLocation();
			LieRot = It->GetActorRotation();
			break;
		}
	}
	StandRot = GetActorRotation();
	if (bLying)
	{
		Camera->bUsePawnControlRotation = false;
		bUseControllerRotationYaw = false;
		GetCharacterMovement()->DisableMovement();
		Camera->SetWorldLocationAndRotation(LieLoc, LieRot);
		Hint = (Prologue&&Prologue->Enabled)?TEXT(""):TEXT("Пора вставать.");
		HintTime = 4.f;
	}
	// Stage 37: the story starts with the heavy awakening (automation that jumps into a later chapter, and -DvorQuickWake,
	// keep the old two-second get-up).
	const bool bOpening = bLying && Opening && Prologue && Prologue->WantsOpening() && Opening->Begin(LieLoc, LieRot.Yaw);
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
	{
		// the opening keeps the screen dark itself (closed eyelids drawn by the HUD)
		if (PC->PlayerCameraManager && !bOpening) PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, bLying ? 3.0f : 0.8f, FLinearColor::Black, false, false);
	}
}

bool ADvorCharacter::IsCalm() const { return Prologue && Prologue->Peaceful(); }

float ADvorCharacter::BodyBackFor(float PitchDeg) const
{
	// level view: 18 cm; looking down the chest must not cut through the near plane, looking up the chin must stay out
	return 18.f + (PitchDeg < 0.f ? FMath::Min(10.f, -PitchDeg * .14f) : FMath::Min(14.f, PitchDeg * .2f));
}

void ADvorCharacter::EndOpening(const FRotator& ViewRot)
{
	bLying = false; bGettingUp = false;
	StandRot = ViewRot;
	FinishGetUp();
}

void ADvorCharacter::TickBodyView(float Dt)
{
	USkeletalMeshComponent* M = GetMesh();
	// stage 38: the tied hero's body sits on the chair - the story places it
	if (!M || !M->GetSkeletalMeshAsset() || (Opening && Opening->Owns()) || (Prologue && Prologue->OwnsBody())) return;
	APlayerController* PC = Cast<APlayerController>(Controller);
	const bool OwnView = PC && PC->GetViewTarget() == this;
	const float Pitch = PC ? FRotator::NormalizeAxis(PC->GetControlRotation().Pitch) : 0.f;
	// third-person cameras (story cuts, review shots) see the body where the capsule is
	M->SetRelativeLocation(FVector(OwnView ? -BodyBackFor(Pitch) : 0.f, 0.f, -GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
	// two pairs of arms in one frame: the body's own fold away while the first-person arms are on the screen
	const bool HideArms = OwnView && Hands && Hands->IsArmsVisible();
	if (HideArms != bBodyArmsHidden)
	{
		bBodyArmsHidden = HideArms;
		for (const TCHAR* B : { TEXT("LeftArm"), TEXT("RightArm") })
		{
			if (HideArms) M->HideBoneByName(FName(B), EPhysBodyOp::PBO_None); else M->UnHideBoneByName(FName(B));
		}
	}
	bBodyInView = OwnView && M->IsVisible() && Pitch < -38.f;
}

void ADvorCharacter::Move(const FInputActionValue& V)
{
 if(Prologue&&Prologue->MoveLocked())return;
 if(Scenes&&Scenes->Owns())return;   // stage 37b: a scene holds the hero
	if(CombatHealth<=0)return;
	const FVector2D In = V.Get<FVector2D>();
	if (CarSt != 0)
	{
		// W/S = throttle/brake/reverse, A/D = steering (same mapping context, routed to the car)
		if (Car && (CarSt == 2 || (CarSt == 1 && CarT > 0.25f))) Car->SetDriveInput(In.Y, In.X);
		return;
	}
	if (IsLying() || SeatSt != 0 || !Controller || PkSt != 0) return;
	const FRotator Yaw(0.f, Controller->GetControlRotation().Yaw, 0.f);
	AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::X), In.Y);
	AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::Y), In.X);
}

void ADvorCharacter::Look(const FInputActionValue& V)
{
 if(Prologue&&Prologue->LookLocked())return;
	const FVector2D In = V.Get<FVector2D>();
 // stage 37b: at the computer and while stroking the mouse is read by the scene (as a turn of the control rotation)
 if(Scenes&&Scenes->Owns()){if(Scenes->ReadsLook()){AddControllerYawInput(In.X);AddControllerPitchInput(In.Y);}return;}
 if(MeleeKit)MeleeKit->AddLook(In);
 GunLook+=In;
	if (bGettingUp || SeatSt == 3 || CarSt == 3) return;
	// Stage 14: one look path for walking, lying, seated and driving. The controller rotation gets the exact same sign and
	// sensitivity as walking (it used to be a separate "+In.Y" path, which inverted pitch on seats/bed);
	// the seat/bed/car code reads it back each tick and clamps it relative to its own facing.
	if (!In.IsNearlyZero()) LookIdleT = 0.f;
	// Stage 37: right after the awakening the head is heavy - the look comes back gradually
	const float LookK = Opening ? Opening->LookMul() : 1.f;
	AddControllerYawInput(In.X * LookK);
	AddControllerPitchInput(In.Y * LookK);
}

void ADvorCharacter::ApplySpeed()
{
	const float Mul = (Hands ? Hands->GetSpeedMul() : 1.f) * (RageT > 0.f ? 1.1f : (HangoverT > 0.f ? 0.85f : 1.f));
	if (bSliding) return;   // stage 35: the slide drives the speed itself
	// Stage 37: the peaceful chapter is slow - a walk, and a tired jog on Shift that gives out after a few seconds
	const bool Calm = IsCalm();
	const float Base = Calm ? (bSprinting ? (bWinded ? CalmWalkSpeed + 15.f : CalmJogSpeed) : CalmWalkSpeed) : (bSprinting ? SprintSpeed : WalkSpeed);
	GetCharacterMovement()->MaxWalkSpeed = Base * (Opening ? Opening->SpeedMul() : 1.f) * Mul * (Grabber.IsValid()?0.f:(CombatStun>0?.2f:1.f)) * (StrikeTime>=0?(bCombatKick?.55f:.85f):(bCombatBlocking?.75f:1.f)) * (MeleeKit?MeleeKit->SpeedMul():1.f) * (bAds?.7f:1.f);
}
void ADvorCharacter::SprintOn(const FInputActionValue&) { if (SeatSt != 0 || CarSt != 0) return; bSprinting = true; if (Hands && !IsLying() && SeatSt == 0) Hands->Interrupt(TEXT("sprint")); ApplySpeed(); }
void ADvorCharacter::SprintOff(const FInputActionValue&) { bSprinting = false; ApplySpeed(); }
void ADvorCharacter::JumpReleased(const FInputActionValue&) { bJumpHeld = false; if (Car) Car->SetHandbrake(false); }
void ADvorCharacter::JumpPressed(const FInputActionValue&)
{
 if(Prologue&&Prologue->MoveLocked())return;
 if(Scenes&&Scenes->Owns())return;
	if (CarSt != 0) { if (Car && CarSt != 3) Car->SetHandbrake(true); return; }
	if (SeatSt == 2) { StandFromSeat(); return; }
	if (SeatSt != 0 || IsLying() || PkSt != 0) return;
	bJumpHeld = true;
	if (Hands) Hands->Interrupt(TEXT("jump"));
	if (TryParkour(GetCharacterMovement()->IsFalling())) return;
	Jump();
}
void ADvorCharacter::SmokePressed(const FInputActionValue&)
{
 if(Prologue&&Prologue->MoveLocked())return;
 if(Scenes&&Scenes->Owns())return;
	if (CarSt != 0) { LastHandsResult = TEXT("car"); ShowHint(TEXT("За рулём не до сигарет."), 1.5f); return; }
	// Stage 37: in the peaceful chapter there is one cigarette left, and it is for the balcony
	if (Prologue && !Prologue->AllowSmoke()) { LastHandsResult = TEXT("story"); return; }
	LastHandsResult = Hands ? Hands->RequestSmoke() : FString(TEXT("none"));
}
void ADvorCharacter::BeerPressed(const FInputActionValue&)
{
 if(Prologue&&Prologue->MoveLocked())return;
 if(Scenes&&Scenes->Owns())return;
 if(CombatHealth<=0)return;
	if (CarSt != 0) { LastHandsResult = TEXT("car"); ShowHint(TEXT("За рулём - ни капли."), 1.5f); return; }
	LastHandsResult = Hands ? Hands->RequestBeer() : FString(TEXT("none"));
}
FString ADvorCharacter::GetStatusString() const
{
	if (Car && CarSt == 2) return FString::Printf(TEXT("%.0f км/ч%s"), Car->GetSpeedKmh(), Car->IsHandbrake() ? TEXT("   ручник") : TEXT(""));
	return Hands ? Hands->GetStatusLine() : FString();
}
void ADvorCharacter::InteractPressed(const FInputActionValue&) {
 if(!(Prologue&&Prologue->Peaceful())&&!IsLying()&&!IsInCar()&&PickupWeapon())return;
 DvorInteract(); }
void ADvorCharacter::CarZoom(const FInputActionValue& V) { const float N = V.Get<float>(); if (Car && CarSt != 3 && !FMath::IsNearlyZero(N)) Car->AddCameraZoom(N); }
void ADvorCharacter::LookBackOn(const FInputActionValue&) { if (Car && CarSt != 3) Car->SetLookBack(true); }
void ADvorCharacter::LookBackOff(const FInputActionValue&) { if (Car) Car->SetLookBack(false); }

void ADvorCharacter::DvorInteract()
{
 if(Opening&&Opening->Owns())return;   // stage 37: the awakening reads E itself (holds)
 if(Scenes&&Scenes->Owns()){Scenes->OnInteract();return;}   // stage 37b: E inside a scene (get up from the computer)
 if(Prologue&&Prologue->TryInteract())return;
 if(Prologue&&Prologue->MoveLocked())return;
	if (bGettingUp) return;
	if (bLying)
	{
		if (SinceStart < 0.8f) return;
		bLying = false;
		bGettingUp = true;
		GetUpT = 0.f;
		BlendFromLoc = Camera->GetComponentLocation();
		BlendFromRot = Camera->GetComponentQuat();
		Prompt.Empty();
		return;
	}
	++InteractCount;
	if (CarSt == 2) { if (ExitCar()) LastInteract = TEXT("car_exit"); return; }
	if (CarSt != 0) { LastInteract = TEXT("busy"); return; }
	if (SeatSt == 2)
	{
		LastInteract = TEXT("busy");
		if (StandFromSeat()) LastInteract = TEXT("stand"); // StandFromSeat sets "blocked" when there is no free spot
		return;
	}
	if (SeatSt != 0) { LastInteract = TEXT("busy"); return; }
	UpdateFocus(); // Validate the current view again on the input frame.
 // Stage 37b: the street door (a way to another place), the computer, a cat or the dog
 if(Scenes&&Focused&&Scenes->TryBegin(Focused)){LastInteract=Scenes->LastResult;return;}
	if(ADvorShopItem* I=Cast<ADvorShopItem>(Focused)){LastInteract=Shopping->Add(I);return;}
	if(ADvorShopTill* T=Cast<ADvorShopTill>(Focused)){LastInteract=T->Interact(this);return;}
	if (ADvorDoor* D = Cast<ADvorDoor>(Focused)) { D->Toggle(); if(Prologue)Prologue->OnDoor(D,D->IsOpen()); LastInteract = TEXT("door"); return; }
	if (ADvorSwitch* W = Cast<ADvorSwitch>(Focused)) { W->Toggle(); LastInteract = W->IsOn() ? TEXT("switch_on") : TEXT("switch_off"); return; }
	if (ADvorSeat* S = Cast<ADvorSeat>(Focused)) { SitOn(S); return; }
	if (ADvorDrivableCar* C = Cast<ADvorDrivableCar>(Focused)) { EnterCar(C); return; }
	// Stage 37: small joys of the flat and the yard (TV, radio, kettle, warm radiator, the old computer...)
	if (Focused && Prologue && Prologue->OnJoy(Focused)) { LastInteract = TEXT("joy"); return; }
	LastInteract = TEXT("none");
}

void ADvorCharacter::FinishGetUp()
{
	bGettingUp = false;
	bUseControllerRotationYaw = true;
	if (Controller) Controller->SetControlRotation(StandRot);
	Camera->SetRelativeLocationAndRotation(FVector(0.f, 0.f, EyeHeight), FRotator::ZeroRotator);
	Camera->bUsePawnControlRotation = true;
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	// Stage 37: the controls are shown as key pictures (the legend), not as a line of text
	Hint.Empty(); HintTime = 0.f;
	ShowKeys(KeysMove, 6.f);   // stage 37c: only how to walk; the other keys come when they are needed
}

bool ADvorCharacter::DvorTestKey(FName KeyName, bool bPressed)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	const FKey Key(KeyName);
	if (!PC || !Key.IsValid()) return false;
	return PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bPressed ? IE_Pressed : IE_Released, bPressed ? 1.f : 0.f));
}

bool ADvorCharacter::DvorTestWheel(float Notches)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return false;
	return PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseWheelAxis, IE_Axis, Notches, 1));
}

bool ADvorCharacter::DvorTestMouse(float DX, float DY)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return false;
	const bool A = PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX, IE_Axis, DX, 1));
	const bool B = PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseY, IE_Axis, DY, 1));
	return A || B;
}

FString ADvorCharacter::GetFocusedName() const { return Focused ? Focused->GetName() : FString(); }

void ADvorCharacter::UpdateFocus()
{
	Focused = nullptr; FocusHit.Reset();
	if (IsLying() || SeatSt != 0 || CarSt != 0) return;
	FHitResult Hit;
	const FVector S = Camera->GetComponentLocation();
	// Stage 37c: things are used from arm's length (the prompt used to come from across the room). The reach is measured
	// flat, so what lies on the floor or stands on a shelf is as near as what hangs at the height of the eyes.
	const FVector LookDir = Camera->GetForwardVector();
	LastReach = FMath::Min(InteractDistance, ReachFlat / FMath::Max(.3f, float(LookDir.Size2D())));
	const FVector E = S + LookDir * LastReach;
	FocusDist = -1.f;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorFocus), false, this);
	// Stage 37b: an animal within reach wins over whatever is around it (the cat on the bonnet sits inside the car's rough collision box)
	if (Scenes)
	{
		ADvorAnimal* Nearest = nullptr; double NearestD = 1e12;
		const FVector PetEnd = S + LookDir * (LastReach + 45.f);
		for (TActorIterator<ADvorAnimal> It(GetWorld()); It; ++It)
		{
			ADvorAnimal* Beast = *It;
			if (!Beast->Touch || !Beast->CanPet(GetActorLocation(), float(GetVelocity().Size2D()))) continue;
			const FBox Body = Beast->Touch->Bounds.GetBox().ExpandBy(5.f);
			if (!FMath::LineBoxIntersection(Body, S, PetEnd, PetEnd - S)) continue;
			const double D = FVector::DistSquared(S, Body.GetCenter());
			if (D < NearestD) { NearestD = D; Nearest = Beast; }
		}
		if (Nearest) { Focused = Nearest; FocusDist = float(FMath::Sqrt(NearestD)); FocusHit = FString::Printf(TEXT("%s (animal)"), *Nearest->GetName()); return; }
	}
	if (GetWorld()->LineTraceSingleByChannel(Hit, S, E, ECC_Visibility, Q))
	{
		AActor* A = Hit.GetActor();
		FocusHit = FString::Printf(TEXT("%s at %s"), A ? *A->GetActorNameOrLabel() : TEXT("-"), *Hit.ImpactPoint.ToCompactString());
		const ADvorShopDoor* Sliding = Cast<ADvorShopDoor>(A);
		if (Sliding && Sliding->bAutomatic) {}   // stage 37b: the shop doors open by themselves
		else if (Cast<ADvorDoor>(A) || Cast<ADvorSwitch>(A) || Cast<ADvorSeat>(A) || Cast<ADvorDrivableCar>(A) || Cast<ADvorShopItem>(A) || Cast<ADvorShopTill>(A)) Focused = A;
		else if (ADvorAnimal* Beast = Cast<ADvorAnimal>(A)) { if (Beast->CanPet(GetActorLocation(), float(GetVelocity().Size2D()))) Focused = A; }   // stage 37b: lets itself be stroked
		else if (A && Prologue && Prologue->JoyIcon(A) >= 0) Focused = A;   // stage 37: small joys
		// ... most of them have no collision: the ray passes through them and lands on the wall behind
		if (!Focused && Prologue) Focused = Prologue->JoyOnRay(S, Hit.ImpactPoint + Camera->GetForwardVector() * 12.f);
		if (Focused) FocusDist = float(Hit.Distance);
	}
	else if (Prologue) Focused = Prologue->JoyOnRay(S, E);
}

void ADvorCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
 // Stage 33: screen looks, F8 next / F7 previous (works in every state, including captivity and the car).
 if(ScreenFilter)if(auto* FPC=Cast<APlayerController>(Controller)){if(FPC->WasInputKeyJustPressed(EKeys::F8))ScreenFilter->Cycle(1);if(FPC->WasInputKeyJustPressed(EKeys::F7))ScreenFilter->Cycle(-1);}
 PromptKey=PromptIcon=-1;PromptRing=-1.f;
 if(LegendT>0.f)LegendT-=DeltaSeconds;
 if(ParryMarkT>0.f)ParryMarkT-=DeltaSeconds;
 // Captivity / breakout: the story owns the camera and the prompt, presentation still runs (camera offsets).
 // (stage 38: the stake scene on the stairs shows its own key - F with the club)
 if(Prologue&&Prologue->CaptiveView()){Prompt.Empty();Hint.Empty();Prologue->StakePrompt(PromptKey,PromptIcon,PromptRing);TickPresentation(DeltaSeconds);return;}
 if(Prologue&&Prologue->LookLocked()){Prompt.Empty();Hint.Empty();return;}
	TickCombat(DeltaSeconds);
 TickMoveFeel(DeltaSeconds);
 TickPresentation(DeltaSeconds);
	SinceStart += DeltaSeconds;
	if (HintTime > 0.f) HintTime -= DeltaSeconds;
	if (Opening && Opening->Running())
	{
		// Stage 37: the heavy awakening owns the camera, the body and the hands until the hero stands; then it only slows him down
		Opening->TickOpening(DeltaSeconds);
		if (Opening->Owns())
		{
			PromptKey = Opening->PromptKey; PromptIcon = Opening->PromptIcon; PromptRing = Opening->PromptRing;
			Prompt = PromptKey >= 0 ? FString(TEXT("E")) : FString();
			return;
		}
	}
	if (Scenes)
	{
		// Stage 37b: a scene (the street door, the computer, stroking) owns the camera, the prompt and the keys
		Scenes->TickAlways(DeltaSeconds);
		if (Scenes->Owns())
		{
			Scenes->TickScene(DeltaSeconds);
			Focused = nullptr;
			PromptKey = Scenes->PromptKey; PromptIcon = Scenes->PromptIcon;
			Prompt = PromptKey >= 0 ? FString(TEXT("E")) : FString();
			return;
		}
	}
	if (bLying)
	{
		if (Controller)
		{
			// look while lying = control rotation relative to its value when we woke up, clamped
			if (!bLieInit) { LieCR0 = Controller->GetControlRotation(); bLieInit = true; }
			const FRotator CR = Controller->GetControlRotation();
			const float P = FMath::Clamp(FRotator::NormalizeAxis(CR.Pitch - LieCR0.Pitch), -35.f, 35.f);
			const float Y = FMath::Clamp(FRotator::NormalizeAxis(CR.Yaw - LieCR0.Yaw), -55.f, 55.f);
			LieLook = FRotator(P, Y, 0.f);
			Controller->SetControlRotation(FRotator(LieCR0.Pitch + P, LieCR0.Yaw + Y, 0.f));
		}
		const float Breath = FMath::Sin(SinceStart * 1.3f) * 0.6f;
		Camera->SetWorldLocationAndRotation(LieLoc + FVector(0.f, 0.f, Breath), (LieRot.Quaternion() * LieLook.Quaternion()));
		Prompt = SinceStart > 1.2f ? FString(TEXT("E — встать")) : FString();
		if (!Prompt.IsEmpty()) { PromptKey = DvorHud::KeyE; PromptIcon = DvorHud::ArrowUp; }
		return;
	}
	if (bGettingUp)
	{
		GetUpT += DeltaSeconds / FMath::Max(0.1f, GetUpSeconds);
		const float A = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp(GetUpT, 0.f, 1.f), 2.2f);
		const FVector To = GetActorLocation() + FVector(0.f, 0.f, EyeHeight);
		const FVector Mid = FMath::Lerp(BlendFromLoc, To, 0.55f) + FVector(0.f, 0.f, 18.f);
		const FVector P = FMath::Lerp(FMath::Lerp(BlendFromLoc, Mid, A), FMath::Lerp(Mid, To, A), A);
		Camera->SetWorldLocationAndRotation(P, FQuat::Slerp(BlendFromRot, StandRot.Quaternion(), A));
		if (GetUpT >= 1.f) FinishGetUp();
		return;
	}
	if (CarSt != 0) { TickCar(DeltaSeconds); return; }
	if (SeatSt != 0) { TickSeat(DeltaSeconds); return; }
	if (PkSt != 0) { TickParkour(DeltaSeconds); return; }
	if (PkCool > 0.f) PkCool -= DeltaSeconds;
	// holding Space while in the air grabs a ledge in front (jump + mantle)
	if (bJumpHeld && bParkour && PkCool <= 0.f && GetCharacterMovement()->IsFalling()) { if (!TryParkour(true)) PkCool = 0.12f; }
	KickProps(DeltaSeconds);
	ApplySpeed();
	UpdateFocus();
	Prompt.Empty();
	// Stage 37: every prompt is also a picture: the key cap and what the key does
	int32 Pic = -1;
	if (ADvorDoor* D = Cast<ADvorDoor>(Focused)) { Prompt = D->GetPrompt(); Pic = DvorHud::Door; }
	else if (ADvorSwitch* W = Cast<ADvorSwitch>(Focused)) { Prompt = W->GetPrompt(); Pic = DvorHud::Bulb; }
	else if (ADvorSeat* S = Cast<ADvorSeat>(Focused)) { Prompt = S->GetPrompt(this); Pic = DvorHud::Sit; }
	else if (ADvorDrivableCar* C = Cast<ADvorDrivableCar>(Focused)) { Prompt = C->GetPrompt(this); Pic = DvorHud::Car; }
	else if(ADvorShopItem* I=Cast<ADvorShopItem>(Focused)){Prompt=I->GetPrompt();Pic=DvorHud::Basket;}
	else if(ADvorShopTill* T=Cast<ADvorShopTill>(Focused)){Prompt=T->GetPrompt(this);Pic=DvorHud::Coins;}
	else if(Cast<ADvorAnimal>(Focused)){Prompt=TEXT("E");Pic=DvorHud::Hand;}
	else if(Focused&&Prologue&&Prologue->JoyIcon(Focused)>=0){Prompt=TEXT("E");Pic=Prologue->JoyIcon(Focused);}
 else if(FindWeaponPickup()){Prompt=TEXT("E — подобрать АКМ");Pic=DvorHud::Rifle;}
 if(!Prompt.IsEmpty()){PromptKey=DvorHud::KeyE;PromptIcon=Pic;}
 if(Prompt.IsEmpty()&&Prologue&&!Prologue->StoryPrompt.IsEmpty()){Prompt=Prologue->StoryPrompt;PromptKey=Prologue->StoryKey;PromptIcon=Prologue->StoryIcon;}
}

// ---------------------------------------------------------------- stage 9: seats
FString ADvorCharacter::GetSeatName() const { return Seat ? Seat->GetActorNameOrLabel() : FString(); }

void ADvorCharacter::SitOn(ADvorSeat* S)
{
	if (!S) { LastInteract = TEXT("none"); return; }
	const FVector D = S->GetSitWorld() - GetActorLocation();
	if (FVector(D.X, D.Y, 0.f).Size() > S->MaxReach) { LastInteract = TEXT("too_far"); ShowHint(TEXT("Подойди ближе."), 1.5f); return; }
	if (GetCharacterMovement()->IsFalling()) { LastInteract = TEXT("busy"); return; }
	if (!S->Claim(this)) { LastInteract = TEXT("occupied"); ShowHint(TEXT("Здесь занято."), 1.5f); return; }
	Seat = S;
	SeatSt = 1; SeatT = 0.f;
	SeatStandLoc = GetActorLocation();
	SeatExitLoc = SeatStandLoc;
	SeatFromLoc = Camera->GetComponentLocation();
	SeatFromRot = Camera->GetComponentQuat();
	// Stage 14: always sit facing the seat direction (looking straight ahead, a bit towards the table),
	// not along whatever direction the player happened to look while walking up.
	const float Facing = S->GetSitFacingYaw();
	SeatLook = FRotator(FMath::Clamp(S->StartPitch, S->PitchMin, S->PitchMax), 0.f, 0.f);
	if (Controller) Controller->SetControlRotation(FRotator(SeatLook.Pitch, Facing, 0.f));
	SeatEyeRes = ResolveSeatEye(S->GetEyeWorld());
	bSprinting = false;
	bUseControllerRotationYaw = false;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	Camera->bUsePawnControlRotation = false;
	Prompt.Empty();
	Focused = nullptr;
	LastInteract = TEXT("sit");
}

FVector ADvorCharacter::ResolveSeatEye(const FVector& Eye) const
{
	// Camera wall avoidance: sphere sweep from a pivot over the knees (in front of the backrest/wall) to the eye;
	// if something (wall, stove, cupboard) is behind the eye, the camera stops in front of it.
	if (!Seat || !GetWorld()) return Eye;
	const FVector F = FRotator(0.f, Seat->GetSitFacingYaw(), 0.f).Vector();
	const FVector Sit = Seat->GetSitWorld();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorSeatCam), false, this);
	Q.AddIgnoredActor(Seat);
	const FCollisionShape Sh = FCollisionShape::MakeSphere(SeatCamRadius);
	const FVector Pivots[2] = { Sit + FVector(0.f, 0.f, 45.f) + F * 16.f, Sit + FVector(0.f, 0.f, Seat->EyeHeight) + F * 26.f };
	for (const FVector& P : Pivots)
	{
		FHitResult H;
		if (!GetWorld()->SweepSingleByChannel(H, P, Eye, FQuat::Identity, ECC_Camera, Sh, Q)) return Eye;
		if (!H.bStartPenetrating) return H.Location + (P - Eye).GetSafeNormal() * 1.f;
	}
	return Eye;
}

bool ADvorCharacter::FindStandSpot(FVector& Out) const
{
	UWorld* W = GetWorld();
	const UCapsuleComponent* Cap = GetCapsuleComponent();
	if (!W || !Cap) return false;
	const float R = Cap->GetScaledCapsuleRadius(), HH = Cap->GetScaledCapsuleHalfHeight();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorStand), false, this);
	if (Seat) Q.AddIgnoredActor(Seat);
	const FCollisionShape Capsule = FCollisionShape::MakeCapsule(R - 1.f, HH - 2.f);
	auto Free = [&](const FVector& P) { return !W->OverlapBlockingTestByChannel(P, FQuat::Identity, ECC_Pawn, Capsule, Q); };
	// 1) where we stood before sitting down (normal case: nothing changed)
	if (Free(SeatStandLoc)) { Out = SeatStandLoc; return true; }
	if (!Seat) return false;
	// 2) seat-specific spots, then a ring around the seat (behind/sides first: in front is usually the table)
	const float Facing = Seat->GetSitFacingYaw();
	const FVector F = FRotator(0.f, Facing, 0.f).Vector();
	const FVector Rt = FRotator(0.f, Facing + 90.f, 0.f).Vector();
	const FVector Sit = Seat->GetSitWorld();
	TArray<FVector2D> Rel;
	for (const FVector& S : Seat->StandSpots) Rel.Add(FVector2D(S.X, S.Y));
	const float d = R + 34.f;
	for (const FVector2D& S : { FVector2D(-d, 0.f), FVector2D(0.f, -d), FVector2D(0.f, d), FVector2D(-d, -d), FVector2D(-d, d),
		FVector2D(d, 0.f), FVector2D(d, -d), FVector2D(d, d), FVector2D(-1.6f * d, 0.f), FVector2D(0.f, -1.6f * d), FVector2D(0.f, 1.6f * d) })
		Rel.Add(S);
	for (const FVector2D& S : Rel)
	{
		const FVector G = Sit + F * S.X + Rt * S.Y;
		FVector P(G.X, G.Y, SeatStandLoc.Z);
		FHitResult H;
		if (W->LineTraceSingleByChannel(H, FVector(G.X, G.Y, SeatStandLoc.Z + 40.f), FVector(G.X, G.Y, SeatStandLoc.Z - HH - 80.f), ECC_Visibility, Q) && H.ImpactNormal.Z > 0.7f)
			P.Z = H.ImpactPoint.Z + HH + 2.f;
		if (!Free(P)) continue;
		FHitResult B; // reachable from the seat (no wall between)
		if (W->SweepSingleByChannel(B, Sit + FVector(0.f, 0.f, 50.f), FVector(P.X, P.Y, Sit.Z + 50.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(12.f), Q)) continue;
		Out = P;
		return true;
	}
	return false;
}

bool ADvorCharacter::StandFromSeat()
{
	if (SeatSt != 2 || SeatT < 0.35f) return false;
	FVector Spot;
	if (!FindStandSpot(Spot)) { LastInteract = TEXT("blocked"); ShowHint(TEXT("Не встать - мешает."), 1.5f); return false; }
	SeatExitLoc = Spot;
	SeatSt = 3; SeatT = 0.f;
	SeatFromLoc = Camera->GetComponentLocation();
	SeatFromRot = Camera->GetComponentQuat();
	return true;
}

void ADvorCharacter::TickSeat(float Dt)
{
	SeatT += Dt;
	const float Facing = Seat ? Seat->GetSitFacingYaw() : GetActorRotation().Yaw;
	if (Controller && SeatSt != 3)
	{
		// look = control rotation relative to the seat facing, clamped (written back so it never drifts past the limit)
		const FRotator CR = Controller->GetControlRotation();
		const float YR = Seat ? Seat->YawRange : 100.f;
		const float PMin = Seat ? Seat->PitchMin : -60.f, PMax = Seat ? Seat->PitchMax : 50.f;
		const float RY = FRotator::NormalizeAxis(CR.Yaw - Facing), RP = FRotator::NormalizeAxis(CR.Pitch);
		const float CY = FMath::Clamp(RY, -YR, YR), CP = FMath::Clamp(RP, PMin, PMax);
		if (!FMath::IsNearlyEqual(CY, RY, 0.01f) || !FMath::IsNearlyEqual(CP, RP, 0.01f)) Controller->SetControlRotation(FRotator(CP, Facing + CY, 0.f));
		SeatLook = FRotator(CP, CY, 0.f);
	}
	const FQuat Look = FRotator(SeatLook.Pitch, Facing + SeatLook.Yaw, 0.f).Quaternion();
	if (Seat) SeatEyeRes = ResolveSeatEye(Seat->GetEyeWorld());
	else SeatEyeRes = GetActorLocation() + FVector(0.f, 0.f, EyeHeight);
	const FVector Eye = SeatEyeRes;
	if (SeatSt == 1)
	{
		const float A = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp(SeatT / SitSeconds, 0.f, 1.f), 2.f);
		Camera->SetWorldLocationAndRotation(FMath::Lerp(SeatFromLoc, Eye, A), FQuat::Slerp(SeatFromRot, Look, A));
		if (SeatT >= SitSeconds) { SeatSt = 2; SeatT = 0.f; }
		Prompt.Empty();
		return;
	}
	if (SeatSt == 2)
	{
		const float Breath = FMath::Sin(SinceStart * 1.1f) * 0.35f;
		Camera->SetWorldLocationAndRotation(Eye + FVector(0.f, 0.f, Breath), Look);
		Prompt = TEXT("E - встать"); PromptKey = DvorHud::KeyE; PromptIcon = DvorHud::ArrowUp;
		ApplySpeed();
		return;
	}
	if (SeatSt == 3)
	{
		const FVector To = SeatExitLoc + FVector(0.f, 0.f, EyeHeight);
		const FRotator EndRot(SeatLook.Pitch, Facing + SeatLook.Yaw, 0.f);
		const float A = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp(SeatT / StandSeconds, 0.f, 1.f), 2.f);
		Camera->SetWorldLocationAndRotation(FMath::Lerp(SeatFromLoc, To, A), FQuat::Slerp(SeatFromRot, EndRot.Quaternion(), A));
		Prompt.Empty();
		if (SeatT >= StandSeconds) FinishStand();
	}
}

void ADvorCharacter::FinishStand()
{
	const float Facing = Seat ? Seat->GetSitFacingYaw() : GetActorRotation().Yaw;
	ReleaseProp(false);
	if (Seat) Seat->Release(this);
	Seat = nullptr;
	SeatSt = 0; SeatT = 0.f;
	if (FVector::Dist(SeatExitLoc, GetActorLocation()) > 2.f)
		SetActorLocation(SeatExitLoc, false, nullptr, ETeleportType::TeleportPhysics);
	bUseControllerRotationYaw = true;
	if (Controller) Controller->SetControlRotation(FRotator(SeatLook.Pitch, Facing + SeatLook.Yaw, 0.f));
	Camera->SetRelativeLocationAndRotation(FVector(0.f, 0.f, EyeHeight), FRotator::ZeroRotator);
	Camera->bUsePawnControlRotation = true;
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
}

// ---------------------------------------------------------------- stage 14: drivable car
bool ADvorCharacter::EnterCar(ADvorDrivableCar* C)
{
	if (Prologue && Prologue->Peaceful()) { LastInteract=TEXT("story_walk"); ShowHint(TEXT("До магазина рукой подать. Пройдусь пешком."),3.f); return false; }
	if (!C) { LastInteract = TEXT("none"); return false; }
	if (C->HasDriver()) { LastInteract = TEXT("occupied"); return false; }
	if (!C->IsNearDriverDoor(GetActorLocation())) { LastInteract = TEXT("car_far"); ShowHint(TEXT("Подойди к водительской двери."), 1.5f); return false; }
	if (GetCharacterMovement()->IsFalling()) { LastInteract = TEXT("busy"); return false; }
	if (!C->SetDriver(this)) { LastInteract = TEXT("occupied"); return false; }
	if (Hands) Hands->Interrupt(TEXT("car"));
	ReleaseProp(false);
	Car = C;
	CarSt = 1; CarT = 0.f; LookIdleT = 0.f;
	bSprinting = false;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	// freeze the first-person view where it is: the camera manager blends from it to the chase camera
	Camera->bUsePawnControlRotation = false;
	bUseControllerRotationYaw = false;
	SetActorEnableCollision(false);
	SetActorHiddenInGame(true);
	if (APlayerController* PC = Cast<APlayerController>(Controller))
	{
		PC->SetControlRotation(FRotator(0.f, C->GetYaw(), 0.f));
		PC->SetViewTargetWithBlend(C, C->BlendIn, VTBlend_EaseInOut, 2.f, false);
	}
	Focused = nullptr;
	Prompt.Empty();
	LastInteract = TEXT("car_enter");
	ShowLegend(6.f);   // stage 37: the car keys as pictures
	return true;
}

bool ADvorCharacter::ExitCar()
{
	if (!Car || CarSt != 2) return false;
	if (FMath::Abs(Car->GetForwardSpeed()) > Car->ExitMaxSpeed) { LastInteract = TEXT("car_fast"); ShowHint(TEXT("Сначала притормози."), 1.5f); return false; }
	const UCapsuleComponent* Cap = GetCapsuleComponent();
	FVector Spot;
	if (!Car->FindExitSpot(this, Cap->GetScaledCapsuleRadius(), Cap->GetScaledCapsuleHalfHeight(), Spot))
	{
		LastInteract = TEXT("car_blocked"); ShowHint(TEXT("Дверь не открыть - тесно."), 1.5f); return false;
	}
	const float CarYaw = Car->GetYaw();
	SetActorLocationAndRotation(Spot, FRotator(0.f, CarYaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	SetActorEnableCollision(true);
	SetActorHiddenInGame(false);
	Camera->SetRelativeLocationAndRotation(FVector(0.f, 0.f, EyeHeight), FRotator::ZeroRotator);
	Camera->bUsePawnControlRotation = true;
	bUseControllerRotationYaw = true;
	Car->ClearDriver();
	if (APlayerController* PC = Cast<APlayerController>(Controller))
	{
		PC->SetControlRotation(FRotator(-5.f, CarYaw, 0.f));
		PC->SetViewTargetWithBlend(this, Car->BlendOut, VTBlend_EaseInOut, 2.f, false);
	}
	CarSt = 3; CarT = 0.f;
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	Prompt.Empty();
	LastInteract = TEXT("car_exit");
	return true;
}

void ADvorCharacter::TickCar(float Dt)
{
	if(auto* PC=Cast<APlayerController>(Controller))if(PC->WasInputKeyJustPressed(EKeys::V)&&Car)Car->ToggleView();
	CarT += Dt;
	LookIdleT += Dt;
	if (!Car)
	{
		// car destroyed under us: back to walking
		CarSt = 0;
		SetActorEnableCollision(true); SetActorHiddenInGame(false);
		Camera->SetRelativeLocationAndRotation(FVector(0.f, 0.f, EyeHeight), FRotator::ZeroRotator);
		Camera->bUsePawnControlRotation = true; bUseControllerRotationYaw = true;
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		if (APlayerController* PC = Cast<APlayerController>(Controller)) PC->SetViewTarget(this);
		return;
	}
	if (CarSt == 3)
	{
		Prompt.Empty();
		if (CarT >= Car->BlendOut) { CarSt = 0; Car = nullptr; ApplySpeed(); }
		return;
	}
	if (CarSt == 1 && CarT >= Car->BlendIn) CarSt = 2;
	if (CarSt == 2) SetActorLocationAndRotation(Car->GetDriverSeatWorld(), FRotator(0.f, Car->GetYaw(), 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	if (Controller)
	{
		// stage 15: free orbit. Control rotation relative to the car = camera offset, full 360 in yaw, pitch clamped so the
		// total arm pitch stays in [OrbitPitchMin, OrbitPitchMax]. No auto-recentre unless the car has bAutoRecentre
		// (then only after RecentreDelay s without mouse input and while driving forward fast).
		const FRotator CR = Controller->GetControlRotation();
		float RY = FRotator::NormalizeAxis(CR.Yaw - Car->GetYaw());
		float RP = FMath::Clamp(FRotator::NormalizeAxis(CR.Pitch), Car->OrbitPitchMin - Car->CamPitch, Car->OrbitPitchMax - Car->CamPitch);
		if (Car->bAutoRecentre && LookIdleT > Car->RecentreDelay && Car->GetForwardSpeed() > Car->RecentreMinSpeed)
		{
			RY = FMath::FInterpTo(RY, 0.f, Dt, Car->RecentreRate);
			RP = FMath::FInterpTo(RP, 0.f, Dt, Car->RecentreRate);
		}
		Controller->SetControlRotation(FRotator(RP, Car->GetYaw() + RY, 0.f));
		Car->SetCameraLook(RY, RP);
	}
	Prompt = (CarSt == 2 && FMath::Abs(Car->GetForwardSpeed()) <= Car->ExitMaxSpeed) ? FString(TEXT("E - выйти")) : FString();
	if (!Prompt.IsEmpty()) { PromptKey = DvorHud::KeyE; PromptIcon = DvorHud::Door; }
}

void ADvorCharacter::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Seat) Seat->Release(this);
	Seat = nullptr;
	if (Car) Car->ClearDriver();
	Car = nullptr;
	Super::EndPlay(Reason);
}
// ---------------------------------------------------------------- stage 16: parkour (vault / mantle) and kicking light props
bool ADvorCharacter::TryParkour(bool bInAir)
{
	if (!bParkour || PkSt != 0 || CarSt != 0 || SeatSt != 0 || IsLying() || !Controller) { LastParkour = TEXT("none:state"); return false; }
	UWorld* W = GetWorld();
	const float R = GetCapsuleComponent()->GetScaledCapsuleRadius();
	const float HH = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Loc = GetActorLocation();
	const float Feet = Loc.Z - HH;
	FVector Fwd = FRotator(0.f, Controller->GetControlRotation().Yaw, 0.f).Vector();
	const FVector V2 = GetVelocity().GetSafeNormal2D();
	if (!V2.IsNearlyZero() && FVector::DotProduct(V2, Fwd) > 0.3f) Fwd = (Fwd * 0.6f + V2 * 0.4f).GetSafeNormal();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorParkour), false, this);
	if (Car) Q.AddIgnoredActor(Car);
	// 1) something in front at knee..head height
	FHitResult Wall; bool bWall = false;
	static const float Hs[] = { 22.f, 45.f, 75.f, 105.f, 140.f, 180.f };
	for (float Hh : Hs)
	{
		const FVector S(Loc.X, Loc.Y, Feet + Hh);
		FHitResult H;
		if (W->SweepSingleByChannel(H, S, S + Fwd * (R + ParkourReach), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(6.f), Q) && !H.bStartPenetrating && FMath::Abs(H.ImpactNormal.Z) < 0.45f && FVector::DotProduct(-H.ImpactNormal.GetSafeNormal2D(), Fwd) > 0.45f)
		{
			if (!bWall || H.Distance < Wall.Distance) Wall = H;
			bWall = true;
		}
	}
	if (!bWall) { LastParkour = TEXT("none:nothing"); return false; }
	const FVector In = -Wall.ImpactNormal.GetSafeNormal2D();
	Fwd = (Fwd + In).GetSafeNormal2D();
	// 2) top of the obstacle
	// several probes just behind the contact, highest wins (thin rails / fence tops are only a few cm deep)
	FVector Edge = FVector(Wall.ImpactPoint.X, Wall.ImpactPoint.Y, Feet) + Fwd * 10.f;
	FHitResult Top; bool bTop = false;
	for (float Off : { 2.f, 6.f, 12.f, 22.f })
	{
		const FVector E = FVector(Wall.ImpactPoint.X, Wall.ImpactPoint.Y, Feet) + Fwd * Off;
		FHitResult T;
		if (W->SweepSingleByChannel(T, E + FVector(0.f, 0.f, MantleMaxHeight + 40.f), E + FVector(0.f, 0.f, 8.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(4.f), Q) && !T.bStartPenetrating && T.ImpactNormal.Z > 0.5f)
			if (!bTop || T.ImpactPoint.Z > Top.ImpactPoint.Z + 1.f) { Top = T; bTop = true; Edge = E; }
	}
	if (!bTop) { LastParkour = TEXT("none:no_top"); return false; }
	const float TopZ = Top.ImpactPoint.Z;
	const float H = TopZ - Feet;
	if (H < 18.f) { LastParkour = TEXT("none:low"); return false; }
	if (H > MantleMaxHeight) { LastParkour = TEXT("none:high"); return false; }
	// 3) how deep is it: scan forward along the top
	float Depth = 0.f; bool bFarSide = false; float FarGround = Feet;
	for (float D = 20.f; D <= 200.f; D += 15.f)
	{
		const FVector P = Edge + Fwd * D;
		FHitResult T;
		const bool b = W->LineTraceSingleByChannel(T, P + FVector(0.f, 0.f, H + 30.f), P - FVector(0.f, 0.f, 60.f), ECC_Visibility, Q);
		if (!b || T.ImpactPoint.Z < TopZ - 25.f) { bFarSide = true; Depth = D; FarGround = b ? T.ImpactPoint.Z : Feet; break; }
	}
	const FCollisionShape Cap = FCollisionShape::MakeCapsule(R - 2.f, HH - 2.f);
	auto Free = [&](const FVector& P) { return !W->OverlapBlockingTestByChannel(P, FQuat::Identity, ECC_Pawn, Cap, Q); };
	// clearance over the obstacle (head room for both moves)
	const FVector Over = FVector(Edge.X, Edge.Y, TopZ + HH + 4.f) + Fwd * FMath::Min(Depth > 0.f ? Depth * 0.5f : R, 60.f);
	if (bFarSide && Depth <= VaultMaxDepth && H <= VaultMaxHeight && FarGround > Feet - 120.f)
	{
		// VAULT: over and down on the far side
		const FVector Land = FVector(Edge.X, Edge.Y, FarGround + HH + 2.f) + Fwd * (Depth + R + 22.f);
		FHitResult G; FVector LandP = Land;
		if (W->LineTraceSingleByChannel(G, Land + FVector(0.f, 0.f, 60.f), Land - FVector(0.f, 0.f, 200.f), ECC_Visibility, Q)) LandP.Z = G.ImpactPoint.Z + HH + 2.f;
		if (Free(LandP))
		{
			PkFrom = Loc; PkTo = LandP;
			PkMid = FVector(Over.X, Over.Y, FMath::Max(TopZ + HH * 0.55f + 10.f, Loc.Z + 8.f));
			bPkVault = true;
			PkDur = FMath::Clamp(0.38f + H / 500.f + Depth / 700.f, 0.42f, 0.75f);
			LastParkour = TEXT("vault");
		}
		else if (H > 45.f && Free(Over)) { PkFrom = Loc; PkTo = Over; bPkVault = false; LastParkour = TEXT("mantle"); PkDur = 0.32f + H / 330.f; }
		else { LastParkour = TEXT("none:blocked"); return false; }
	}
	else
	{
		if (H < 45.f) { LastParkour = TEXT("none:step"); return false; } // plain jump handles curbs
		FVector Up = FVector(Edge.X, Edge.Y, TopZ + HH + 3.f) + Fwd * (R + 6.f);
		if (!Free(Up)) { Up += Fwd * 18.f; if (!Free(Up)) { LastParkour = TEXT("none:blocked"); return false; } }
		PkFrom = Loc; PkTo = Up; bPkVault = false;
		PkDur = FMath::Clamp(0.3f + H / 330.f, 0.38f, 0.95f);
		LastParkour = bInAir ? TEXT("air_mantle") : TEXT("mantle");
	}
	PkDir = Fwd;
	PkHeight = H;
	PkSpeed = FMath::Max(GetVelocity().Size2D(), bSprinting ? 420.f : 280.f);
	PkT = 0.f; PkSt = 1; ++ParkourCount;
	if (Hands) Hands->Interrupt(TEXT("parkour"));
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->SetMovementMode(MOVE_Flying);
	UE_LOG(LogTemp, Display, TEXT("DVOR_PARKOUR %s h=%.0f depth=%.0f from=%s to=%s obstacle=%s"), *LastParkour, H, Depth, *PkFrom.ToString(), *PkTo.ToString(), *GetNameSafe(Wall.GetActor()));
	return true;
}

void ADvorCharacter::TickParkour(float Dt)
{
	PkT += Dt / FMath::Max(PkDur, 0.05f);
	const float A = FMath::Clamp(PkT, 0.f, 1.f);
	FVector P;
	if (bPkVault)
	{
		// quadratic bezier over the obstacle, slightly front-loaded
		const float S = FMath::InterpEaseOut(0.f, 1.f, A, 1.6f);
		P = FMath::Lerp(FMath::Lerp(PkFrom, PkMid, S), FMath::Lerp(PkMid, PkTo, S), S);
	}
	else
	{
		// mantle: pull up (most of the time), then roll forward onto the ledge
		const FVector Hang(PkFrom.X, PkFrom.Y, PkTo.Z + 4.f);
		if (A < 0.68f) P = FMath::Lerp(PkFrom, Hang, FMath::InterpEaseInOut(0.f, 1.f, A / 0.68f, 2.f));
		else P = FMath::Lerp(Hang, PkTo, FMath::InterpEaseOut(0.f, 1.f, (A - 0.68f) / 0.32f, 2.f));
	}
	SetActorLocation(P, false, nullptr, ETeleportType::TeleportPhysics);
	// first-person feel: eye dips and rolls a little, hands out of the way
	const float Dip = FMath::Sin(A * PI) * (bPkVault ? 14.f : 9.f);
	const float Roll = FMath::Sin(A * PI) * (bPkVault ? 4.f : 1.5f);
	Camera->SetRelativeLocationAndRotation(FVector(0.f, 0.f, EyeHeight - Dip), FRotator(bPkVault ? -Dip * 0.25f : Dip * 0.35f, 0.f, Roll));
	if (PkT >= 1.f)
	{
		PkSt = 0; PkCool = 0.25f;
		Camera->SetRelativeLocationAndRotation(FVector(0.f, 0.f, EyeHeight), FRotator::ZeroRotator);
		GetCharacterMovement()->SetMovementMode(MOVE_Falling);
		GetCharacterMovement()->Velocity = bPkVault ? PkDir * PkSpeed * 0.8f : PkDir * 60.f;
	}
}

void ADvorCharacter::KickPressed(const FInputActionValue&)
{
 // Stage 35: this legacy action sits on F; with the melee kit F is the knife takedown (the kick is Q there)
 if(MeleeKit&&(MeleeKit->IsArmed()||MeleeKit->IsFinishing()))return;
 if(Scenes&&Scenes->Owns())return;
 StartKick();
}
void ADvorCharacter::KickProps(float) {}

void ADvorCharacter::MeleeAttack(bool Heavy){BeginStrike(Heavy?1:0);}
void ADvorCharacter::StartKick(){BeginStrike(2);}
void ADvorCharacter::CancelStrike()
{
 StrikeTime=-1;CombatCool=0;CombatImpactT=0;QueuedStrike=-1;KickAnimT=0;
 if(KickView)KickView->SetVisibility(false);
 if(Hands)Hands->PunchT=-1;
}
void ADvorCharacter::BeginStrike(int32 Kind)
{
 if(Prologue&&Prologue->Peaceful())return;
 if(CombatHealth<=0||IsInCar()||IsLying()||IsInSeat()||IsParkouring()||ReloadT>0)return;
 if(Kind==2&&GetCharacterMovement()->IsFalling())return;
 if(StrikeTime>=0||CombatCool>0){
  // Only the end of recovery accepts a new input. No unlimited click queue.
  if(CombatCool<.23f){QueuedStrike=Kind;QueueTime=.28f;}return;
 }
 const auto T=DvorMelee::Timing(Kind);if(CombatStamina<T.Cost)return;
 if(ComboGrace<=0)Combo=0;
 ++Combo;ComboGrace=1.15f;CombatHold=2.5f;StaminaDelay=.65f;
 CombatStamina-=T.Cost;StrikeKind=Kind;StrikeTime=0;CombatCool=T.Duration;
 bCombatKick=Kind==2;CombatHeavy=Kind==1;bStrikeLanded=false;bCombatBlocking=false;
 QueuedStrike=-1;LastMeleeTarget.Empty();KickAnimT=Kind==2?T.Duration:0;
 if(Hands){Hands->Interrupt(TEXT("melee"));Hands->SetGuard(false);Hands->PlayPunch(Kind==1);Hands->bLeftPunch=Combo%2==1;if(Kind==2)Hands->PunchT=-1;}
 // A camera-relative leg keeps its open thigh edge below the screen at steep aim angles.
 // Ground contacts still use the separate body-space low-kick trajectory in SweepStrike.
 if(Kind==2){++KickAttempts;bLowKick=Camera->GetComponentRotation().Pitch<-25.f;if(KickView){KickView->SetRelativeLocation(FVector(27,0,bLowKick?-156.f:-120.f));KickView->PlayAnimation(BodyKick,false);KickView->SetPlayRate(0);KickView->SetPosition(0,false);KickView->SetVisibility(true);}}
 if(MeleeSwing)UGameplayStatics::PlaySoundAtLocation(this,MeleeSwing,Camera->GetComponentLocation(),.28f,Kind==2?.8f:(Kind==1?.9f:1.12f));
 ApplySpeed();
 UE_LOG(LogTemp,Display,TEXT("DVOR_STRIKE begin kind=%d combo=%d"),Kind,Combo);
}
void ADvorCharacter::SweepStrike(float Previous,float Current)
{
 if(bStrikeLanded)return;
 const auto T=DvorMelee::Timing(StrikeKind);
 if(Current<T.ActiveStart||Previous>T.ActiveEnd)return;
 const float From=FMath::Max(Previous,T.ActiveStart),To=FMath::Min(Current,T.ActiveEnd);
 const int32 Steps=FMath::Max(1,FMath::CeilToInt((To-From)/.008f));
 const FTransform View=Camera->GetComponentTransform();
 FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorMeleeSweep),false,this);Q.bReturnPhysicalMaterial=true;
 for(int32 I=0;I<=Steps&&!bStrikeLanded;++I){
  const float Time=FMath::Lerp(From,To,float(I)/Steps);
  FVector LocalTip=DvorMelee::Tip(StrikeKind,Combo,Time);
  // Small contact allowance, rather than a ray reaching several metres past the hand.
  LocalTip.X+=StrikeKind==2?16.f:25.f;
  FVector Start=View.TransformPosition(FVector(12,0,StrikeKind==2?-38.f:-10.f));
  FVector End=View.TransformPosition(LocalTip);FHitResult H;
  if(StrikeKind==2){
   FVector Foot=DvorMelee::Foot(bLowKick,Time);Foot.X+=12;if(!bLowKick)Foot.Z+=32;
   const FTransform Body(GetActorRotation(),GetActorLocation()-FVector(0,0,88));
   Start=Body.TransformPosition(FVector(12,0,Foot.Z));End=Body.TransformPosition(Foot);
  }
  if(GetWorld()->SweepSingleByChannel(H,Start,End,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(StrikeKind==2?19.f:13.f),Q))ResolveStrike(H);
  else
  {
   // Stage 36: a kick or a punch also lands on what lies around - a dead body jerks, a severed head flies like a ball.
   FCollisionObjectQueryParams OQ;OQ.AddObjectTypesToQuery(ECC_PhysicsBody);FHitResult L;
   const FVector LowEnd=StrikeKind==2?End-FVector(0,0,26.f):End;
   if(GetWorld()->SweepSingleByObjectType(L,Start,LowEnd,FQuat::Identity,OQ,FCollisionShape::MakeSphere(StrikeKind==2?24.f:14.f),Q))
   {
    const FVector Dir=StrikeKind==2?GetActorForwardVector():Camera->GetForwardVector();bool Landed=false;
    if(auto* Gb=Cast<ADvorGib>(L.GetActor())){Gb->Hit(L.ImpactPoint,Dir*(StrikeKind==2?760.f:380.f)+FVector(0,0,StrikeKind==2?330.f:140.f),false);++GibKicks;Landed=true;}
    else if(auto* Pd=Cast<ADvorPedestrian>(L.GetActor()))Landed=Pd->CorpseHit(L,Dir+FVector(0,0,.35f),StrikeKind==2?30.f:16.f,StrikeKind==2?3:0);
    if(Landed){bStrikeLanded=true;ImpactFeedback=.7f;++MeleeHits;if(StrikeKind==2)++KickHits;LastMeleeTarget=L.GetActor()->GetActorNameOrLabel();
     if(MeleeFlesh)UGameplayStatics::PlaySoundAtLocation(this,MeleeFlesh,L.ImpactPoint,.6f,FMath::FRandRange(.85f,1.f));}
   }
  }
 }
}
void ADvorCharacter::ResolveStrike(const FHitResult& H)
{
 AActor* Target=H.GetActor();UPrimitiveComponent* C=H.GetComponent();if(!Target||!C)return;
 bStrikeLanded=true;LastMeleeTarget=Target->GetActorNameOrLabel();ImpactFeedback=1.f;HitMarkerTime=.15f;
 const auto T=DvorMelee::Timing(StrikeKind);
 const FVector Dir=StrikeKind==2?GetActorForwardVector():Camera->GetForwardVector();
 const float Damage=(T.Damage+(StrikeKind==0&&Combo%3==0?7.f:0.f))*MeleeDamageMul();
 const float Force=StrikeKind==2?11500.f:(StrikeKind==1?6500.f:3200.f);
 UGameplayStatics::ApplyPointDamage(Target,Damage,Dir,H,Controller,this,nullptr);
 // Stage 35: a kicked fighter flies into the wall / over the railing / down the stairwell (DvorEnemy::Kicked).
 if(StrikeKind==2)if(auto* KE=Cast<ADvorEnemy>(Target))if(!KE->IsDown())KE->Kicked(GetActorForwardVector());
 const bool Flesh=Target->IsA<ADvorPedestrian>();
 if(Flesh){++MeleeHits;if(StrikeKind==2)++KickHits;}
 else ++WorldHits;
 if(auto* K=Cast<ADvorKnockable>(Target)){
  const float Speed=FMath::Clamp(Force/FMath::Max(K->GetMass(),3.f),20.f,650.f);
  if(K->Push(Dir*Speed+FVector(0,0,Speed*.18f),FVector(0,StrikeKind==2?110:45,0),GetWorld()->GetTimeSeconds(),0)){if(StrikeKind==2)++KickCount;}
 }else if(C->IsSimulatingPhysics(H.BoneName)){
  const float Impulse=FMath::Min(Force,C->GetMass()*(StrikeKind==2?600.f:(StrikeKind==1?400.f:250.f)));
  C->AddImpulseAtLocation((Dir+FVector(0,0,.12f))*Impulse,H.ImpactPoint,H.BoneName);if(StrikeKind==2)++KickCount;
 }else if(auto* D=Cast<ADvorDoor>(Target)){
  if(StrikeKind==2&&!D->IsOpen())D->Toggle();
 }else if(auto* Ped=Cast<ADvorPedestrian>(Target)){
  if(!Ped->IsA<ADvorEnemy>())Ped->Knockdown(Dir*220+FVector(0,0,60));
 }else if(auto* Static=Cast<UStaticMeshComponent>(C)){
  if(auto* Setup=ADvorWorldSetup::Get(this))if(auto* Loose=Setup->MobilizeProp(Static)){
   const float Speed=FMath::Clamp(Force/FMath::Max(Loose->GetMass(),3.f),20.f,650.f);
   if(Loose->Push(Dir*Speed+FVector(0,0,Speed*.18f),FVector(0,95,0),GetWorld()->GetTimeSeconds(),0)&&StrikeKind==2)++KickCount;
  }
 }
 if(auto* Sound=Flesh?MeleeFlesh.Get():MeleeHard.Get())UGameplayStatics::PlaySoundAtLocation(this,Sound,H.ImpactPoint,StrikeKind==2?.75f:.55f,FMath::FRandRange(.93f,1.08f));
 UE_LOG(LogTemp,Display,TEXT("DVOR_STRIKE contact kind=%d t=%.3f target=%s damage=%.0f physics=%d"),StrikeKind,StrikeTime,*LastMeleeTarget,Damage,C->IsSimulatingPhysics());
}
void ADvorCharacter::ReceiveCombatImpulse(const FVector& Impulse,float StunSeconds)
{
 if(IsInCar()||IsLying()||CombatHealth<=0)return;
 LaunchCharacter(Impulse,true,true);CombatStun=FMath::Max(CombatStun,StunSeconds);ImpactFeedback=1.6f;
}
void ADvorCharacter::BeginGrab(ADvorEnemy* Enemy)
{
 if(Grabber.IsValid()||!Enemy||CombatHealth<=0)return;
 Grabber=Enemy;GrabEscapeInputs=0;GetCharacterMovement()->StopMovementImmediately();
 ShowLegend(3.5f);ApplySpeed();   // stage 37: the HUD shows the key to mash
}
void ADvorCharacter::ReleaseGrab(ADvorEnemy* Enemy)
{if(Grabber.Get()==Enemy){Grabber.Reset();HintTime=0;ApplySpeed();}}
static TAutoConsoleVariable<int32> CVarDvorHeroGod(TEXT("dvor.hero.god"),0,TEXT("1: the hero takes no damage and no Гармония from blows (report frames, experiments)."));
void ADvorCharacter::ReceiveMeleeDamage(float Amount,AActor* Attacker,bool bParryable)
{
 if(CombatHealth<=0||IsLying())return;
 if(Attacker&&CVarDvorHeroGod.GetValueOnGameThread()>0)return;
 FVector To=Attacker?(Attacker->GetActorLocation()-GetActorLocation()).GetSafeNormal2D():FVector::ZeroVector;
 // Stage 35: guard raised just before the blow = parry: no damage, the attacker reels and is open for the knife.
 if(bParryable&&IsParryWindow()&&Attacker&&FVector::DotProduct(Camera->GetForwardVector().GetSafeNormal2D(),To)>.2f)
 {
  ResolveParry(Cast<ADvorEnemy>(Attacker),To);
  return;
 }
 bool Blocked=bCombatBlocking&&CombatStamina>=12&&FVector::DotProduct(Camera->GetForwardVector().GetSafeNormal2D(),To)>.35f;
 if(Blocked){Amount*=.15f;CombatStamina=FMath::Max(0.f,CombatStamina-16);++Blocks;}
 Amount*=DamageTakenMul();
 if(MeleeKit&&MeleeKit->IsFinishing())Amount*=.35f;   // stage 35: busy with the knife, but not helpless
 // Stage 35: every furry touch carries a little «Гармония»; the doctor's syringe a lot. A block keeps most of it out.
 if(const ADvorEnemy* Furry=Cast<ADvorEnemy>(Attacker))AddGarmonia((Furry->IsDoctor()?14.f:4.f)*(Blocked?.25f:1.f));
 CombatHealth=FMath::Max(0.f,CombatHealth-Amount);ImpactFeedback=Blocked?.55f:1.3f;StaminaDelay=.8f;CombatHold=3;
 // Stage 35: a blow knocks the cigarette out, but a bottle at the lips is finished (beer is the cure - it must work in a brawl)
 if(Hands&&Hands->IsBusy()&&Hands->GetActName()!=TEXT("beer"))Hands->Interrupt(TEXT("hit"));
 if(CombatHealth<=0){CancelStrike();CombatDeadT=3.f;GetCharacterMovement()->StopMovementImmediately();}
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT player damage=%.1f hp=%.1f block=%d"),Amount,CombatHealth,Blocked);
}
void ADvorCharacter::TickCombat(float Dt)
{
 if(Prologue&&Prologue->Peaceful())return;
 APlayerController* PC=Cast<APlayerController>(Controller);if(!PC)return;
 if(!(MeleeKit&&MeleeKit->IsArmed())&&TickProps(Dt))return;
 CombatStun=FMath::Max(0.f,CombatStun-Dt);
 TickVice(Dt);
 if(Grabber.IsValid())AddGarmonia(7.f*Dt);   // a hug pumps it in
 if(Grabber.IsValid()){
  if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton)||PC->WasInputKeyJustPressed(EKeys::Q))++GrabEscapeInputs;
  if(GrabEscapeInputs>=3){auto* E=Grabber.Get();Grabber.Reset();E->BreakHold();++GrabsEscaped;HintTime=0;}
 }
 ImpactFeedback=FMath::FInterpTo(ImpactFeedback,0.f,Dt,14.f);HitMarkerTime=FMath::Max(0.f,HitMarkerTime-Dt);
 CombatHold=FMath::Max(0.f,CombatHold-Dt);ComboGrace=FMath::Max(0.f,ComboGrace-Dt);
 if(CombatHealth<=0){
  bCombatBlocking=false;if(Hands)Hands->SetGuard(false);CombatDeadT-=Dt;
  if(CombatDeadT<=0){
   FVector Rs(900,-5010,770);float RsYaw=0.f;const bool Moved=Prologue&&Prologue->OnHeroRespawn(Rs,RsYaw);   // stage 36: the chapter decides where he comes to
   SetActorLocation(Rs,false,nullptr,ETeleportType::TeleportPhysics);if(Moved)if(auto* RPC=Cast<APlayerController>(Controller))RPC->SetControlRotation(FRotator(0.f,RsYaw,0.f));
   CombatHealth=100;CombatStamina=100;CancelStrike();CombatCool=1;
   if(bFurryFail){bFurryFail=false;Garmonia=35.f;}BuzzT=RageT=HangoverT=0.f;BuzzStack=0;if(KawaiiT>0.f)KawaiiT=.01f;}
  return;
 }
 const bool Active=!IsInCar()&&!IsInSeat()&&!IsLying()&&!IsParkouring();
 if(!Active){CancelStrike();CombatHold=0;}
 // Stage 35: right mouse = guard timer for both fists and weapons (press = shove + parry window, hold = block).
 {
  const bool Guard=Active&&!bWeaponEquipped&&PC->IsInputKeyDown(EKeys::RightMouseButton)&&(!Hands||!Hands->IsBusy());
  GuardHeldT=Guard?(GuardHeldT<0.f?0.f:GuardHeldT+Dt):-1.f;
  ShoveFatigue=FMath::Max(0.f,ShoveFatigue-Dt*1.25f);
  if(GuardHeldT==0.f)TryParryNow();
 }
 // Stage 30: chair leg / knife. Fists stay on 3 (or when the kit is empty).
 // Stage 35: 4 = the rifle (the melee kit goes away); 1 / 2 with a kit put the rifle on the back
 if(bHasWeapon&&PC->WasInputKeyJustPressed(EKeys::Four)&&StrikeTime<0&&Active)
 {
  if(MeleeKit)MeleeKit->Equip(EDvorKitWeapon::None);
  bWeaponEquipped=true;if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("weapon"));
 }
 if(MeleeKit&&MeleeKit->HasAny()&&StrikeTime<0&&(PC->WasInputKeyJustPressed(EKeys::One)||PC->WasInputKeyJustPressed(EKeys::Two)||PC->WasInputKeyJustPressed(EKeys::Three)))
 {
  const bool Kit1=PC->WasInputKeyJustPressed(EKeys::One)&&MeleeKit->HasLeg(),Kit2=PC->WasInputKeyJustPressed(EKeys::Two)&&MeleeKit->HasKnife();
  if(Kit1||Kit2||PC->WasInputKeyJustPressed(EKeys::Three)){bWeaponEquipped=false;ReloadT=0;}
 }
 if(MeleeKit&&MeleeKit->HasAny()&&!MeleeKit->IsArmed()&&StrikeTime<0){
  if(PC->WasInputKeyJustPressed(EKeys::One))MeleeKit->Equip(EDvorKitWeapon::ChairLeg);
  if(PC->WasInputKeyJustPressed(EKeys::Two))MeleeKit->Equip(EDvorKitWeapon::Knife);
 }
 if(MeleeKit&&(MeleeKit->IsArmed()||MeleeKit->IsAttacking())){
  // Stage 35: the kick (Q) works with a weapon in hand; the weapon stays up while the leg does the work.
  if(PC->WasInputKeyJustPressed(EKeys::Q)&&Active&&!MeleeKit->IsAttacking()&&StrikeTime<0&&CombatCool<=0)BeginStrike(2);
  if(StrikeTime>=0&&MeleeKit->IsFinishing())CancelStrike();   // no stray kick into the takedown victim
  if(StrikeTime>=0&&StrikeKind==2){
   const float Prev=StrikeTime;StrikeTime+=Dt;const auto T=DvorMelee::Timing(2);
   SweepStrike(Prev,StrikeTime);CombatCool=FMath::Max(0.f,T.Duration-StrikeTime);KickAnimT=CombatCool;
   if(StrikeTime>=T.Duration){StrikeTime=-1;KickAnimT=0;if(KickView)KickView->SetVisibility(false);}
  }else{if(StrikeTime>=0)CancelStrike();CombatCool=FMath::Max(0.f,CombatCool-Dt);}
  bCombatBlocking=GuardHeldT>=0.f&&CombatStamina>2&&(!MeleeKit->IsAttacking()||MeleeKit->IsShoving());if(Hands)Hands->SetGuard(false);CombatHold=1.f;
  // Stage 35: the weapon is lowered while smoking / drinking; any attack input drops the act and brings it back up.
  const bool HandsBusy=Hands&&Hands->IsBusy();
  if(HandsBusy&&(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton)||PC->WasInputKeyJustPressed(EKeys::RightMouseButton)||PC->WasInputKeyJustPressed(EKeys::Q)||PC->WasInputKeyJustPressed(EKeys::F)))Hands->Interrupt(TEXT("melee"));
  MeleeKit->TickKit(Dt,PC,Active&&!HandsBusy);
  StaminaDelay=FMath::Max(0.f,StaminaDelay-Dt);if(StaminaDelay<=0)CombatStamina=FMath::Min(100.f,CombatStamina+Dt*24.f);
  ApplySpeed();return;
 }
 if(MeleeKit)MeleeKit->TickKit(Dt,PC,false);
 if(StrikeTime>=0){
  const float Prev=StrikeTime;StrikeTime+=Dt;const auto T=DvorMelee::Timing(StrikeKind);
  SweepStrike(Prev,StrikeTime);CombatCool=FMath::Max(0.f,T.Duration-StrikeTime);
  KickAnimT=StrikeKind==2?CombatCool:0;
  if(StrikeTime>=T.Duration){StrikeTime=-1;ApplySpeed();}
 }else CombatCool=FMath::Max(0.f,CombatCool-Dt);
 if(QueueTime>0)QueueTime-=Dt;else QueuedStrike=-1;
 if(QueuedStrike>=0&&StrikeTime<0&&CombatCool<=0){const int32 K=QueuedStrike;QueuedStrike=-1;BeginStrike(K);}
 if(GuardHeldT==0.f&&StrikeTime<0)DoShove();   // stage 35: fists shove too
 bCombatBlocking=Active&&!bWeaponEquipped&&StrikeTime<0&&CombatStamina>2&&(!Hands||!Hands->IsBusy())&&PC->IsInputKeyDown(EKeys::RightMouseButton);
 if(bCombatBlocking)CombatHold=1;
 if(Hands)Hands->SetGuard(bCombatBlocking);
 StaminaDelay=FMath::Max(0.f,StaminaDelay-Dt);
 if(StaminaDelay<=0&&StrikeTime<0&&!bCombatBlocking)CombatStamina=FMath::Min(100.f,CombatStamina+Dt*24.f);
 if(PC->WasInputKeyJustPressed(EKeys::One)){bWeaponEquipped=false;ReloadT=0;}
 if(PC->WasInputKeyJustPressed(EKeys::Two)&&bHasWeapon&&StrikeTime<0&&!(MeleeKit&&MeleeKit->HasAny())){bWeaponEquipped=true;if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("weapon"));}
 if(PC->WasInputKeyJustPressed(EKeys::Q))StartKick();
 if(bWeaponEquipped){
  if(PC->IsInputKeyDown(EKeys::LeftMouseButton))FireWeapon();
  if(PC->WasInputKeyJustPressed(EKeys::R)&&ReloadT<=0&&CombatCool<=0&&Ammo<30&&ReserveAmmo>0&&Active&&(!Hands||!Hands->IsBusy()))ReloadT=2.1f;
 }else{
  if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))MeleeAttack(false);
  if(PC->WasInputKeyJustPressed(EKeys::R))MeleeAttack(true);
 }
 ApplySpeed();
}

AActor* ADvorCharacter::FindWeaponPickup() const
{
 for(TActorIterator<AActor> It(GetWorld());It;++It){
  if(!It->ActorHasTag(TEXT("DvorWeaponPickup"))||It->IsHidden())continue;
  const FVector D=It->GetActorLocation()-Camera->GetComponentLocation();
  if(D.Size()<200&&FVector::DotProduct(D.GetSafeNormal(),Camera->GetForwardVector())>.85f){
   FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(WeaponPickup),true,this);Q.AddIgnoredActor(*It);
   if(!GetWorld()->LineTraceSingleByChannel(H,Camera->GetComponentLocation(),It->GetActorLocation(),ECC_Visibility,Q))return *It;
  }
 }return nullptr;
}
bool ADvorCharacter::PickupWeapon()
{
 if(AActor* A=FindWeaponPickup()){A->Destroy();bHasWeapon=true;bWeaponEquipped=true;LastInteract=TEXT("weapon");ShowLegend(6.f);return true;}return false;
}
float ADvorCharacter::CurrentSpreadDeg() const
{
 // half-angle of the cone, degrees: stance + heat of the burst + movement + airborne, then the beer state
 const float Move=FMath::Clamp(GetVelocity().Size2D()/600.f,0.f,1.f);
 const bool Air=GetCharacterMovement()->IsFalling();
 const float S=(bAds?.08f:.9f)+GunBloom*(bAds?.18f:.6f)+Move*(bAds?.3f:1.f)+(Air?1.6f:0.f)-(bSliding&&!bAds?.25f:0.f);
 return FMath::Max(.05f,S)*SpreadMul();
}

void ADvorCharacter::GiveRifle(int32 Rounds,int32 Reserve)
{
 bHasWeapon=true;bWeaponEquipped=true;Ammo=FMath::Clamp(Rounds,0,30);ReserveAmmo=FMath::Max(0,Reserve);ReloadT=0;
 if(MeleeKit)MeleeKit->Equip(EDvorKitWeapon::None);
 if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("weapon"));
}

void ADvorCharacter::FireWeapon()
{
 if(Prologue&&Prologue->Peaceful())return;
 if(!bHasWeapon||!bWeaponEquipped||ShotCool>0||ReloadT>0||CombatCool>0||IsInCar()||IsLying()||IsInSeat()||IsParkouring()||(Hands&&Hands->IsBusy()))return;
 // out of a sprint the rifle needs a moment to come up; pulling the trigger ends the sprint
 if(bSprinting&&GetVelocity().Size2D()>450.f){bSprinting=false;ApplySpeed();}
 if(SinceSprintT<.19f)return;
 if(Ammo<=0)
 {
  // dry: the bolt clicks and the magazine goes out by itself
  ShotCool=.3f;if(ReserveAmmo>0)ReloadT=2.1f;else ShowHint(TEXT("Патроны кончились."),1.5f);
  if(MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,MeleeHard,Camera->GetComponentLocation(),.25f,2.2f);
  return;
 }
 --Ammo;++ShotsFired;ShotCool=.105f;Recoil=1.f;GunFlash=1.f;
 const FVector S=Camera->GetComponentLocation(),Fwd=Camera->GetForwardVector();
 const FVector Dir=FMath::VRandCone(Fwd,FMath::DegreesToRadians(CurrentSpreadDeg()));
 const FVector Muzzle=WeaponView?WeaponView->GetComponentTransform().TransformPosition(FVector(52.f,0.f,5.f)):S+Fwd*90.f;
 FCollisionQueryParams Q(SCENE_QUERY_STAT(Weapon),true,this);FHitResult H;
 FVector End=S+Dir*15000.f;
 const bool bWorldHit=GetWorld()->LineTraceSingleByChannel(H,S,End,ECC_Visibility,Q);
 if(bWorldHit)End=H.ImpactPoint;
 {
  // Stage 36: the round goes through dead bodies and loose parts on its way (they jerk, bleed, come apart) and flies on.
  TArray<FHitResult> Loose;FCollisionObjectQueryParams OQ;OQ.AddObjectTypesToQuery(ECC_PhysicsBody);
  if(GetWorld()->LineTraceMultiByObjectType(Loose,S,End,OQ,Q))
  {
   TArray<AActor*,TInlineAllocator<4>> Seen;
   for(const FHitResult& Lh:Loose)
   {
    AActor* A=Lh.GetActor();if(!A||Seen.Contains(A))continue;
    if(auto* Pd=Cast<ADvorPedestrian>(A)){if(!Pd->CorpseHit(Lh,Dir,34.f,1))continue;++CorpseShots;HitMarkerTime=.1f;}
    else if(auto* Gb=Cast<ADvorGib>(A)){Gb->Hit(Lh.ImpactPoint,Dir*(Gb->bChunk?520.f:300.f)+FVector(0,0,90.f));++GibShots;}
    else continue;
    Seen.Add(A);if(Seen.Num()>=3)break;
   }
  }
 }
 if(bWorldHit)
 {
  if(auto* E=Cast<ADvorEnemy>(H.GetActor()))
  {
   // the capsule is 180 cm tall: the top 38 cm is the head
   const bool Head=H.ImpactPoint.Z>E->GetActorLocation().Z+52.f;
   const bool WasUp=!E->IsDown();
   // 34 up to 20 m, falling to 24 at 46 m; the head multiplies it
   const float Body=FMath::GetMappedRangeValueClamped(FVector2D(2000.f,4600.f),FVector2D(34.f,24.f),float(H.Distance));
   FDvorDismember::PendingKind=1;
   UGameplayStatics::ApplyPointDamage(E,Body*(Head?2.65f:1.f),Dir,H,Controller,this,nullptr);
   ++GunHits;HitMarkerTime=.15f;if(Head){++Headshots;HeadMarkerTime=.25f;}
   if(WasUp&&E->IsDown()){++GunKills;KillMarkerTime=.4f;if(MeleeHard)UGameplayStatics::PlaySound2D(this,MeleeHard,.3f,1.5f);}
  }
  else BulletImpact(H,Dir);
 }
 SpawnTracer(Muzzle,End);
 if(auto* PC=Cast<APlayerController>(Controller))
 {
  // real recoil: the view climbs and wanders with the burst; 60% of the climb returns when the trigger rests
  const float First=GunBloom<.05f?1.3f:1.f;   // the first round of a burst kicks hardest
  const float Up=(bAds?.40f:.60f)*(1.f+.35f*FMath::Min(GunBloom,2.5f))*First,Side=FMath::FRandRange(-.30f,.30f)*(bAds?.6f:1.f);
  FRotator R=PC->GetControlRotation();const float P0=FRotator::NormalizeAxis(R.Pitch),P1=FMath::Clamp(P0+Up,-85.f,85.f);
  R.Pitch=P1;R.Yaw+=Side;PC->SetControlRotation(R);GunRecoilLeft+=(P1-P0)*.6f;
 }
 GunBloom=FMath::Min(3.f,GunBloom+.36f);
 GunPunch+=bAds?.42f:.6f;GunShake=FMath::Min(1.f,GunShake+.13f);
 // brass out of the port
 for(int32 I=0;I<CasingState.Num();++I)if(CasingState[I].Age<0.f)
 {
  FCasing& Cs=CasingState[I];const FTransform Cam=Camera->GetComponentTransform();
  Cs.P=WeaponView?WeaponView->GetComponentTransform().TransformPosition(FVector(14.f,5.f,7.f)):S;
  Cs.V=GetVelocity()+Cam.TransformVectorNoScale(FVector(FMath::FRandRange(-70.f,-10.f),FMath::FRandRange(150.f,230.f),FMath::FRandRange(120.f,200.f)));
  Cs.Spin=FMath::VRand()*FMath::FRandRange(600.f,1400.f);Cs.Q=Cam.GetRotation();Cs.Age=0.f;Cs.bBounced=false;
  Cs.FloorZ=GetActorLocation().Z-GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+1.f;++CasingsOut;break;
 }
 if(GunSound)UGameplayStatics::PlaySoundAtLocation(this,GunSound,GetActorLocation(),.65f,FMath::FRandRange(.96f,1.04f));
 UE_LOG(LogTemp,Display,TEXT("DVOR_WEAPON shot ammo=%d target=%s spread=%.2f ads=%d"),Ammo,*GetNameSafe(H.GetActor()),CurrentSpreadDeg(),bAds?1:0);
}

void ADvorCharacter::SpawnTracer(const FVector& From,const FVector& To)
{
 for(int32 I=0;I<TracerState.Num();++I)if(TracerState[I].Age<0.f)
 {
  FTracer& T=TracerState[I];T.From=From;T.To=To;T.Age=0.f;T.Life=FMath::Clamp(FVector::Dist(From,To)/26000.f,.035f,.16f);return;
 }
}

void ADvorCharacter::BulletImpact(const FHitResult& H,const FVector& Dir)
{
 UPrimitiveComponent* C=H.GetComponent();
 if(auto* K=Cast<ADvorKnockable>(H.GetActor()))K->Push(Dir*140.f,FVector(0,40,0),GetWorld()->GetTimeSeconds(),.1f);
 else if(C&&C->IsSimulatingPhysics(H.BoneName))C->AddImpulseAtLocation(Dir*FMath::Min(2600.f,C->GetMass()*220.f),H.ImpactPoint,H.BoneName);
 // a dark chipped mark (the splat mask with soot colours), gone after a minute
 if(!(C&&C->Mobility==EComponentMobility::Movable))
 if(auto* M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/FX/Blood/MI_Blood_Splat1.MI_Blood_Splat1")))
 {
  const FVector N=H.ImpactNormal.IsNearlyZero()?FVector(-Dir):FVector(H.ImpactNormal);FRotator R=(-N).Rotation();R.Roll=FMath::FRandRange(-180.f,180.f);
  const float Sz=FMath::FRandRange(4.5f,7.5f);
  if(UDecalComponent* D=UGameplayStatics::SpawnDecalAtLocation(this,M,FVector(5.f,Sz,Sz),H.ImpactPoint,R,60.f))
  {
   D->SetFadeOut(50.f,10.f,false);D->SetFadeScreenSize(.0008f);
   if(auto* Mi=D->CreateDynamicMaterialInstance()){Mi->SetVectorParameterValue(TEXT("Fresh"),FLinearColor(.012f,.011f,.010f));Mi->SetVectorParameterValue(TEXT("Dark"),FLinearColor(.004f,.004f,.004f));Mi->SetScalarParameterValue(TEXT("OpacityMul"),.95f);}
   ++BulletMarks;
  }
 }
 if(ImpactLight){ImpactLight->SetWorldLocation(H.ImpactPoint+H.ImpactNormal*6.f);ImpactLightT=.06f;}
 if(MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,MeleeHard,H.ImpactPoint,.22f,FMath::FRandRange(1.7f,2.3f));
}

void ADvorCharacter::TickPresentation(float Dt)
{
 ShotCool=FMath::Max(0.f,ShotCool-Dt);Recoil=FMath::FInterpTo(Recoil,0,Dt,15);
 if(ReloadT>0){ReloadT-=Dt;if(ReloadT<=0){int32 N=FMath::Min(30-Ammo,ReserveAmmo);Ammo+=N;ReserveAmmo-=N;}}
 const bool Active=!IsLying()&&!IsInCar()&&!IsInSeat()&&!IsParkouring()&&CombatHealth>0;
 {
  // Stage 37: the body is in the first-person frame. The awakening poses it itself; the kick has its own leg, the slide
  // drops the camera into the chest - for these two the owner does not see the body (its shadow stays).
  // Stage 38: tied to the chair he sees his own body with the ropes on it (the story poses it).
  const bool OpeningBody=(Opening&&Opening->Owns())||(Prologue&&Prologue->OwnsBody());
  GetMesh()->SetVisibility(OpeningBody||(Active&&!(Prologue&&Prologue->HideBody())&&!(Scenes&&Scenes->HideBody())));
  GetMesh()->SetOwnerNoSee(!OpeningBody&&(bSliding||SlideDrop>1.f||(StrikeTime>=0&&StrikeKind==2)));
  TickBodyView(Dt);
 }
 if(KickView){const bool ShowKick=Active&&StrikeTime>=0&&StrikeKind==2;KickView->SetVisibility(ShowKick);if(ShowKick)KickView->SetPosition(StrikeTime,false);}
 Camera->ClearAdditiveOffset();if(Active)Camera->AddAdditiveOffset(FTransform(FRotator(-ImpactFeedback*.7f,0,ImpactFeedback*.3f),FVector(-ImpactFeedback*1.3f,0,0)),0.f);
 {
  // Stage 37: steps. Every step is heard; the camera dips at the footfall and sways from foot to foot - heavy in the
  // peaceful chapter (a tired man walking), light once the fight is on.
  const float StepSpeed=GetVelocity().Size2D();
  const bool Walking=Active&&!bSliding&&StepSpeed>40.f&&GetCharacterMovement()->IsMovingOnGround();
  const bool Calm=IsCalm();
  StepW=FMath::FInterpTo(StepW,Walking?1.f:0.f,Dt,Walking?5.f:8.f);
  if(Walking)
  {
   const float Stride=StepSpeed>290.f?(Calm?92.f:120.f):76.f;   // cm per step
   const int32 Before=FMath::FloorToInt(StepPhase);
   StepPhase+=StepSpeed*Dt/Stride;
   if(FMath::FloorToInt(StepPhase)!=Before)
   {
    ++StepsTaken;
    const FVector Feet=GetActorLocation()-FVector(0,0,GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
    // which floor: the shop is tile; inside the house the flat is its own level (linoleum), the rest is the concrete stairwell
    int32 Floor=2;
    if(Shopping&&Shopping->bInside)Floor=3;
    else if(Feet.Y<-4498.f)
    {
     Floor=1;
     FHitResult Under;FCollisionQueryParams StepQuery(SCENE_QUERY_STAT(DvorStep),false,this);
     if(GetWorld()->LineTraceSingleByChannel(Under,Feet+FVector(0.f,0.f,30.f),Feet-FVector(0.f,0.f,60.f),ECC_Visibility,StepQuery))
      if(const AActor* Ground=Under.GetActor())if(const ULevel* GroundLevel=Ground->GetLevel())if(GroundLevel->GetOutermost()->GetName().Contains(TEXT("L_Flat")))Floor=0;
    }
    LastStepFloor=Floor;
    if(StepSounds.Num()==20)if(USoundBase* StepSound=StepSounds[Floor*5+FMath::RandRange(0,4)])
    {
     static const float FloorGain[4]={.55f,.6f,.42f,.5f};
     UGameplayStatics::PlaySoundAtLocation(this,StepSound,Feet,FloorGain[Floor]*(Calm?1.f:.9f)*(StepSpeed>290.f?1.25f:1.f),FMath::FRandRange(.95f,1.05f));
    }
   }
  }
  if(Active&&StepW>.01f)
  {
   const float Ph=StepPhase*PI,Amp=(Calm?1.f:.4f)*StepW*(StepSpeed>290.f?1.35f:1.f);
   Camera->AddAdditiveOffset(FTransform(FRotator(.5f*Amp*FMath::Abs(FMath::Cos(Ph)),0.f,.75f*Amp*FMath::Sin(Ph)),FVector(0.f,1.5f*Amp*FMath::Sin(Ph),-2.7f*Amp*FMath::Abs(FMath::Cos(Ph)))),0.f);
  }
  // just out of bed: the floor is not quite still yet
  if(Active&&Opening&&Opening->SwayDeg()>.01f)
  {
   const float Tm=GetWorld()->GetTimeSeconds(),Deg=Opening->SwayDeg();
   Camera->AddAdditiveOffset(FTransform(FRotator(Deg*.5f*FMath::Sin(Tm*.9f),Deg*.6f*FMath::Sin(Tm*.63f+1.f),Deg*FMath::Sin(Tm*.77f+2.f))),0.f);
  }
 }
 if(Active&&MeleeKit)Camera->AddAdditiveOffset(FTransform(MeleeKit->KickRot,MeleeKit->KickLoc),0.f);
 if(Active&&(BuzzT>0.f||HangoverT>0.f||RageT>0.f))
 {
  // Stage 35: the floor is not quite level after a bottle (stronger with every bottle in a row, heavy in a hangover)
  const float Tm=GetWorld()->GetTimeSeconds();
  const float A=FMath::Clamp(.55f*FMath::Min(BuzzT,3.f)/3.f*(1.f+.45f*FMath::Max(0,BuzzStack-1))+(HangoverT>0.f?1.1f*FMath::Min(HangoverT,2.f)/2.f:0.f),0.f,2.2f);
  Camera->AddAdditiveOffset(FTransform(FRotator(A*.6f*FMath::Sin(Tm*1.31f+.4f),A*.5f*FMath::Sin(Tm*.83f),A*1.4f*FMath::Sin(Tm*1.07f+1.2f))),0.f);
 }
 if(Prologue){FRotator SR;FVector SL;if(Prologue->GetCameraOffset(SR,SL))Camera->AddAdditiveOffset(FTransform(SR,SL),0.f);}
 if(auto* A=Cast<UDvorBlendAnim>(GetMesh()->GetAnimInstance())){float Speed=GetVelocity().Size2D();A->PlayClip(Speed>290?BodyRun:(Speed>10?BodyWalk:BodyIdle),true,Speed>10?FMath::Clamp(Speed/(Speed>290?440.f:170.f),.65f,1.5f):1.f,.2f);}
 bool Show=Active&&bWeaponEquipped&&StrikeTime<0&&(!Hands||!Hands->IsBusy());
 // ---- stage 35 gunplay presentation ----
 APlayerController* GunPC=Cast<APlayerController>(Controller);
 HeadMarkerTime=FMath::Max(0.f,HeadMarkerTime-Dt);GunFlash=FMath::Max(0.f,GunFlash-Dt*16.f);
 if(ShotCool<=0.f)GunBloom=FMath::Max(0.f,GunBloom-Dt*3.2f);   // the burst heats the spread, it cools only when the trigger rests
 if(GunRecoilLeft>0.f&&ShotCool<=0.f&&GunPC)
 {
  // the muzzle settles back after the burst
  const float D=FMath::Min(GunRecoilLeft,Dt*(4.f+9.f*GunRecoilLeft));
  FRotator R=GunPC->GetControlRotation();R.Pitch=FRotator::NormalizeAxis(R.Pitch)-D;GunPC->SetControlRotation(R);GunRecoilLeft-=D;
 }
 if(!Show)GunRecoilLeft=0.f;
 bAds=Show&&ReloadT<=0&&GunPC&&GunPC->IsInputKeyDown(EKeys::RightMouseButton);
 AdsW=FMath::FInterpTo(AdsW,bAds?1.f:0.f,Dt,bAds?13.f:10.f);
 if(!IsInCar())Camera->SetFieldOfView(FMath::Lerp(90.f+FovWide,66.f,FMath::InterpEaseInOut(0.f,1.f,AdsW,2.f))-(MeleeKit?MeleeKit->FovZoom:0.f));
 KillMarkerTime=FMath::Max(0.f,KillMarkerTime-Dt);
 GunPunch=FMath::FInterpTo(GunPunch,0.f,Dt,11.f);GunShake=FMath::Max(0.f,GunShake-Dt*1.7f);
 if(Active)
 {
  // the punch of each shot, a little shake squared, and the lean into a strafe
  const float Tm=GetWorld()->GetTimeSeconds()*37.f,E2=GunShake*GunShake;
  Camera->AddAdditiveOffset(FTransform(FRotator(GunPunch+(FMath::Sin(Tm*1.7f+2.f)+FMath::Sin(Tm*3.1f))*.7f*E2,(FMath::Sin(Tm*1.3f)+FMath::Sin(Tm*2.7f))*.7f*E2,StrafeRoll+FMath::Sin(Tm*2.1f+1.f)*1.1f*E2)),0.f);
 }
 SprintCarryW=FMath::FInterpTo(SprintCarryW,(Show&&bSprinting&&GetVelocity().Size2D()>450.f&&!bSliding)?1.f:0.f,Dt,10.f);
 for(int32 I=0;I<CasingState.Num()&&I<Casings.Num();++I)
 {
  FCasing& Cs=CasingState[I];UStaticMeshComponent* C=Casings[I];
  if(Cs.Age<0.f){if(C->IsVisible())C->SetVisibility(false);continue;}
  Cs.Age+=Dt;Cs.V.Z-=980.f*Dt;Cs.P+=Cs.V*Dt;
  Cs.Q=(FQuat(Cs.Spin.GetSafeNormal(),FMath::DegreesToRadians(Cs.Spin.Size()*Dt))*Cs.Q).GetNormalized();
  if(Cs.P.Z<Cs.FloorZ)
  {
   Cs.P.Z=Cs.FloorZ;
   if(!Cs.bBounced){Cs.bBounced=true;Cs.V=FVector(Cs.V.X*.45f,Cs.V.Y*.45f,-Cs.V.Z*.32f);Cs.Spin*=.5f;if(MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,MeleeHard,Cs.P,.07f,FMath::FRandRange(3.2f,4.f));}
   else{Cs.V=FVector::ZeroVector;Cs.Spin=FVector::ZeroVector;}
  }
  if(Cs.Age>3.f){Cs.Age=-1.f;C->SetVisibility(false);continue;}
  C->SetWorldTransform(FTransform(Cs.Q,Cs.P,FVector(.011f,.011f,.03f)));C->SetVisibility(true);
 }
 {
  // the rifle trails the look, bobs with the step, sits still at the eye when aimed
  const float H=FMath::Min(Dt,1.f/30.f);
  const FVector2D Target(FMath::Clamp(-GunLook.X*.7f,-5.f,5.f),FMath::Clamp(GunLook.Y*.7f,-4.f,4.f));GunLook=FVector2D::ZeroVector;
  const float K=150.f,Cc=2.f*FMath::Sqrt(K)*.62f;
  GunSwayV+=(K*(Target-GunSway)-Cc*GunSwayV)*H;GunSway+=GunSwayV*H;
  const float Speed=GetVelocity().Size2D();
  GunBob+=H*(Speed/100.f)*1.7f;
 }
 const FVector HipL(40,13,-18),AdsL(30,0,-12.7f);   // aimed: the rear sight sits just under the view axis
 const bool bGunAnim=CVarGunAnim.GetValueOnGameThread()>0;
 // stage 41: the rifle comes up into the view when it is taken (it used to appear in place)
 if(Show&&!bGunWasShown)GunEquipT=0.f;
 bGunWasShown=Show;GunEquipT=FMath::Min(1.f,GunEquipT+Dt/.32f);
 const float EquipUp=bGunAnim?FMath::InterpEaseOut(0.f,1.f,GunEquipT,2.4f):1.f;
 const float RelP=ReloadT>0?1.f-FMath::Clamp(ReloadT/2.1f,0.f,1.f):-1.f;   // 0..1 through the reload
 const float Lower=(ReloadT>0&&!bGunAnim?FMath::Sin(PI*FMath::Clamp(ReloadT/2.1f,0.f,1.f)):0.f);   // the old reload: a dip below the frame
 // stage 41, the reload as a motion: the rifle is held tilted for the whole of it (muzzle up and to the left, rolled),
 // kicks when the magazine comes out, when the new one goes in and when the bolt is racked and let go
 auto GunSm=[](float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X);};
 auto GunJolt=[](float P,float At,float W){const float B=(P-At)/W;return (B>=0.f&&B<1.f)?FMath::Sin(PI*B)*(1.f-B):0.f;};
 const float Work=(bGunAnim&&RelP>=0.f)?GunSm(RelP/.12f)*GunSm((1.f-RelP)/.16f):0.f;
 GunReloadWork=Work;
 const float JOut=Work>0.f?GunJolt(RelP,.215f,.10f):0.f,JIn=Work>0.f?GunJolt(RelP,.635f,.10f):0.f,JRack=Work>0.f?GunJolt(RelP,.775f,.07f):0.f,JFree=Work>0.f?GunJolt(RelP,.835f,.08f):0.f;
 // (the rifle is lifted a little, so the fore-end and the left hand on it are inside the frame: the first layout kept it
 // low and the hand worked below the edge - nothing to see for a second; while the hand is away the rifle sags a little)
 const float Sag=Work>0.f?FMath::Sin(PI*FMath::Clamp((RelP-.24f)/.36f,0.f,1.f)):0.f;
 const FVector RelL=FVector(-3.f,-2.f,2.f)*Work+FVector(-.6f*JIn-2.4f*JRack+1.2f*JFree,0.f,-1.8f*JOut+1.5f*JIn-1.3f*Sag);
 const FRotator RelR(18.f*Work-4.f*JOut+3.5f*JIn+2.5f*JRack-2.f*Sag,-8.f*Work,-28.f*Work+3.f*Sag);
 const float SwayK=1.f-.75f*AdsW,BobK=FMath::Clamp(GetVelocity().Size2D()/430.f,0.f,1.2f)*(1.f-.8f*AdsW);
 // on a sprint the rifle is carried low and across the body
 const FVector GunL=FMath::Lerp(HipL,AdsL,AdsW)+FVector(-Recoil*(4.f-2.2f*AdsW),GunSway.X*.22f*SwayK+FMath::Sin(GunBob)*.55f*BobK,-Lower*18.f-GunSway.Y*.18f*SwayK-FMath::Abs(FMath::Cos(GunBob))*.5f*BobK)+FVector(-5.f,-4.f,-7.f)*SprintCarryW
  +RelL+FVector(-6.f,3.f,-26.f)*(1.f-EquipUp);
 const FRotator GunR(Recoil*(4.f-2.5f*AdsW)-Lower*20.f+GunSway.Y*SwayK-16.f*SprintCarryW+RelR.Pitch-42.f*(1.f-EquipUp),GunSway.X*SwayK-28.f*SprintCarryW+RelR.Yaw+10.f*(1.f-EquipUp),GunSway.X*.5f*SwayK+10.f*SprintCarryW+RelR.Roll);
 if(Hands)
 {
  Hands->SetWeaponPose(Show,Recoil,ReloadT>0&&!bGunAnim,GunL-HipL-FVector(-Recoil*4.f,0,-Lower*18.f));
  // stage 41: while the rifle is being raised or reloaded the hands hold it exactly - the right one on the grip of the
  // turned rifle, the left one on the fore-end or on its own way: down to the magazine, away below the frame for the
  // new one, back, over the top to the bolt handle, back to the fore-end (points in the rifle's own space, cm)
  const FQuat GQ=FQuat(GunR);
  const FVector GripR=GunL+GQ.RotateVector(FVector(-16.f,2.f,-8.f));
  FVector LeftCam=GunL+GQ.RotateVector(FVector(16.f,0.f,-5.f));float LeftRoll=0.f,LeftCurl=.65f;
  if(Work>0.f)
  {
   struct FRelKey{float P;bool bCam;FVector V;};
   static const FRelKey K[]={{0.f,false,FVector(16,0,-5)},{.11f,false,FVector(7,-1,-15)},{.22f,false,FVector(9,-2,-24)},{.33f,true,FVector(24,-10,-46)},
    {.50f,true,FVector(22,-8,-48)},{.59f,false,FVector(9,-2,-24)},{.65f,false,FVector(7,-1,-15)},{.74f,false,FVector(10,4,9)},{.80f,false,FVector(3,4,9)},
    {.85f,false,FVector(10,4,9)},{1.f,false,FVector(16,0,-5)}};
   const int32 N=UE_ARRAY_COUNT(K);
   auto At=[&](int32 I)->FVector{I=FMath::Clamp(I,0,N-1);return K[I].bCam?K[I].V:GunL+GQ.RotateVector(K[I].V);};
   auto Tan=[&](int32 J)->FVector{return (J<=0||J>=N-1)?FVector::ZeroVector:(At(J+1)-At(J-1))/FMath::Max(1e-4f,K[J+1].P-K[J-1].P);};
   int32 I=0;while(I<N-2&&RelP>K[I+1].P)++I;
   const float D=FMath::Max(1e-4f,K[I+1].P-K[I].P),U=FMath::Clamp((RelP-K[I].P)/D,0.f,1.f),U2=U*U,U3=U2*U;
   LeftCam=(2.f*U3-3.f*U2+1.f)*At(I)+(U3-2.f*U2+U)*D*Tan(I)+(-2.f*U3+3.f*U2)*At(I+1)+(U3-U2)*D*Tan(I+1);
   LeftRoll=PI*GunSm((RelP-.67f)/.06f)*GunSm((.93f-RelP)/.07f);                       // the palm turned over the top of the rifle for the bolt
   LeftCurl=FMath::Lerp(.65f,.95f,GunSm((RelP-.08f)/.05f)*GunSm((.68f-RelP)/.04f));   // closed around the magazine
  }
  Hands->SetWeaponHands(Show?FMath::Max(Work,1.f-EquipUp):0.f,GripR,LeftCam,GQ,LeftRoll,LeftCurl);
 }
 if(WeaponView){WeaponView->SetVisibility(Show);WeaponView->SetRelativeLocationAndRotation(GunL,GunR);}
 const FVector MuzzleW=WeaponView?WeaponView->GetComponentTransform().TransformPosition(FVector(52.f,0.f,5.f)):Camera->GetComponentLocation();
 if(MuzzleLight){MuzzleLight->SetWorldLocation(MuzzleW);MuzzleLight->SetIntensity(Show?3800.f*GunFlash*GunFlash:0.f);}
 if(MuzzleFlash)
 {
  const bool F=Show&&GunFlash>.45f;MuzzleFlash->SetVisibility(F);
  if(F)MuzzleFlash->SetWorldTransform(FTransform(FQuat(Camera->GetForwardVector(),FMath::FRandRange(0.f,6.28f))*Camera->GetComponentQuat(),MuzzleW+Camera->GetForwardVector()*7.f,FVector(.22f,.07f,.07f)*FMath::FRandRange(.8f,1.25f)*(1.f-.35f*AdsW)));
 }
 if(ImpactLight){ImpactLightT=FMath::Max(0.f,ImpactLightT-Dt);ImpactLight->SetIntensity(ImpactLightT>0.f?900.f:0.f);}
 for(int32 I=0;I<TracerState.Num()&&I<Tracers.Num();++I)
 {
  FTracer& T=TracerState[I];UStaticMeshComponent* C=Tracers[I];
  if(T.Age<0.f){if(C->IsVisible())C->SetVisibility(false);continue;}
  T.Age+=Dt;
  const float Dist=FVector::Dist(T.From,T.To);
  if(T.Age>=T.Life||Dist<120.f){T.Age=-1.f;C->SetVisibility(false);continue;}
  // a hot streak running along the path (not a laser line)
  const float A=T.Age/T.Life,Len=FMath::Min(Dist*.5f,700.f);
  const FVector D=(T.To-T.From)/Dist;
  const float Head=FMath::Min(Dist,A*Dist+Len),Tail=FMath::Max(60.f,Head-Len);
  if(Head<=Tail){C->SetVisibility(false);continue;}
  C->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(D).ToQuat(),T.From+D*((Head+Tail)*.5f),FVector(.014f,.014f,(Head-Tail)/100.f)));
  C->SetVisibility(true);
 }
}


int32 ADvorCharacter::DoShove()
{
 // Stage 35: L4D shove - a short wide cone in front; spamming it tires (fatigue) and the push gets weak.
 if(!Camera)return 0;
 const bool Weak=CombatStamina<10.f||ShoveFatigue>=4.f;
 CombatStamina=FMath::Max(0.f,CombatStamina-(Weak?4.f:12.f));StaminaDelay=.6f;ShoveFatigue+=1.f;++Shoves;
 const FVector Eye=Camera->GetComponentLocation(),Fwd=Camera->GetForwardVector().GetSafeNormal2D();
 int32 N=0;
 if(Grabber.IsValid()){auto* E=Grabber.Get();Grabber.Reset();E->BreakHold();++GrabsEscaped;HintTime=0;E->Shove(Fwd,true);++N;}
 for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
 {
  ADvorEnemy* E=*It;if(!E||E->IsDown()||E->IsHidden())continue;
  const FVector To=E->GetActorLocation()-Eye;const float D=To.Size2D();
  if(D>175.f||FMath::Abs(To.Z)>140.f||FVector::DotProduct(To.GetSafeNormal2D(),Fwd)<.3f)continue;
  E->Shove((To.GetSafeNormal2D()*.6f+Fwd*.4f).GetSafeNormal(),!Weak);++N;
 }
 ShoveHits+=N;
 if(N>0)if(auto* S=MeleeFlesh?MeleeFlesh.Get():MeleeHard.Get())UGameplayStatics::PlaySoundAtLocation(this,S,Eye+Fwd*80,.45f,.7f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT shove hit=%d weak=%d fatigue=%.1f stamina=%.0f"),N,Weak?1:0,ShoveFatigue,CombatStamina);
 return N;
}

bool ADvorCharacter::TryParryNow()
{
 if(!Camera)return false;
 const FVector Fwd=Camera->GetForwardVector().GetSafeNormal2D();
 ADvorEnemy* Best=nullptr;float BestT=ParryWindow+.001f;
 for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
 {
  ADvorEnemy* E=*It;if(!E||E->IsDown()||E->IsHidden())continue;
  const float T=E->TimeToContact();if(T<0.f||T>ParryWindow)continue;
  const FVector To=E->GetActorLocation()-GetActorLocation();
  if(To.Size2D()>E->AttackRange+90.f||FMath::Abs(To.Z)>125.f||FVector::DotProduct(Fwd,To.GetSafeNormal2D())<.2f)continue;
  if(T<BestT){BestT=T;Best=E;}
 }
 if(!Best)return false;
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT parry_press contact_in=%.3f"),BestT);
 ResolveParry(Best,(Best->GetActorLocation()-GetActorLocation()).GetSafeNormal2D());
 return true;
}

void ADvorCharacter::ResolveParry(ADvorEnemy* E,const FVector& To)
{
 ++Parries;++Blocks;ImpactFeedback=.45f;StaminaDelay=.3f;CombatStamina=FMath::Min(100.f,CombatStamina+8.f);
 if(E)E->Parried(-To);
 if(MeleeKit)MeleeKit->OnParry(E);
 if(MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,MeleeHard,Camera->GetComponentLocation()+Camera->GetForwardVector()*60,.9f,MeleeKit&&MeleeKit->IsArmed()?.8f:1.25f);
 ParryMarkT=1.1f;   // stage 37: a shield picture flashes, the F key cap asks for the finisher
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT parry by=%s guard=%.3f"),*GetNameSafe(E),GuardHeldT);
}

// ---------------------------------------------------------------- stage 35: beer and «Гармония»
void ADvorCharacter::AddGarmonia(float Amount)
{
 if(CombatHealth<=0.f||Amount==0.f)return;
 if(Amount>0.f&&Amount<50.f&&CVarDvorHeroGod.GetValueOnGameThread()>0)return;   // small doses only: dvor.garmonia 100 still tests the fail
 const float Before=Garmonia;
 Garmonia=FMath::Clamp(Garmonia+Amount,0.f,100.f);
 if(Amount>0.f)GarmoniaFlash=FMath::Max(GarmoniaFlash,FMath::Clamp(Amount/14.f,.25f,1.f));
 if(Amount>=3.f&&int32(Before/25.f)!=int32(Garmonia/25.f))UE_LOG(LogTemp,Display,TEXT("DVOR_VICE garmonia=%.0f"),Garmonia);
 if(Garmonia>=100.f&&Before<100.f)
 {
  // "Поздравляем": the hero is one of them now - a short fluffy blackout, then back with a clearer head
  bFurryFail=true;++FurryFails;CombatHealth=0.f;CancelStrike();CombatDeadT=4.2f;GetCharacterMovement()->StopMovementImmediately();
  if(Hands)Hands->Interrupt(TEXT("furry"));
  UE_LOG(LogTemp,Display,TEXT("DVOR_VICE furry_fail count=%d"),FurryFails);
 }
}

void ADvorCharacter::OnBeerDrunk(int32 Brand)
{
 const float Cure=Brand==1?20.f:(Brand==2?0.f:45.f);
 const float Before=Garmonia;
 Garmonia=FMath::Max(0.f,Garmonia-Cure);
 BuzzT=20.f;BuzzStack=BuzzStackT>0.f?BuzzStack+1:1;BuzzStackT=60.f;
 // Stage 37: no numbers on the screen - the paw bar itself shows how much «Гармония» the bottle took off; words only
 // for what the bars cannot say
 FString Note;
 if(Brand==2)
 {
  // the furries' own brew: no cure - the world turns into theirs for a while, and they take the hero for one of their own
  StartKawaii(22.f);AddGarmonia(10.f);
  Note=TEXT("«НЯ!»  Мир, дружба, блёстки. Пушистые считают тебя своим — пока не ударишь.");
 }
 if(Brand==1&&HangoverT<=0.f){RageT=FMath::Max(RageT,8.f);++Rages;Note=TEXT("Пивной угар!");}
 if(BuzzStack>=3&&HangoverT<=0.f){RageT=FMath::Max(RageT,15.f);HangoverT=-1.f;++Rages;BuzzStack=0;Note=TEXT("Три подряд. Пивной угар! Потом будет плохо.");}
 if(!Note.IsEmpty())ShowHint(Note,3.2f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_VICE beer brand=%d garmonia=%.0f->%.0f buzz=%.0f stack=%d rage=%.0f"),Brand,Before,Garmonia,BuzzT,BuzzStack,RageT);
}

void ADvorCharacter::TickVice(float Dt)
{
 GarmoniaFlash=FMath::Max(0.f,GarmoniaFlash-Dt*1.6f);
 BuzzT=FMath::Max(0.f,BuzzT-Dt);
 if(BuzzStackT>0.f){BuzzStackT-=Dt;if(BuzzStackT<=0.f)BuzzStack=0;}
 if(BeerHealLeft>0.f&&CombatHealth>0.f){const float H=FMath::Min(BeerHealLeft,Dt*35.f/12.f);BeerHealLeft-=H;CombatHealth=FMath::Min(100.f,CombatHealth+H);}
 if(RageT>0.f)
 {
  RageT-=Dt;
  // HangoverT == -1 marks a three-in-a-row rage: the bill comes when it ends
  if(RageT<=0.f){RageT=0.f;if(HangoverT<0.f){HangoverT=15.f;ShowHint(TEXT("Похмелье. Руки ватные, пол качается."),3.f);}}
 }
 else if(HangoverT>0.f)HangoverT=FMath::Max(0.f,HangoverT-Dt);
 if(auto* PC=Cast<APlayerController>(Controller))if(PC->WasInputKeyJustPressed(EKeys::V)&&!IsInCar()&&Hands)Hands->CycleBeer();
 // --- the pink world of «НЯ!» ---
 if(KawaiiT>0.f)
 {
  KawaiiT-=Dt;
  Garmonia=FMath::Min(99.f,Garmonia+1.f*Dt);   // it is their brew: the meter creeps while the world is pink (never the last point)
  if(KawaiiT<=0.f)
  {
   KawaiiT=0.f;KawaiiEndT=.9f;FDvorGore::SetKawaii(false);
   if(auto* S=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/Kawaii/S_KawaiiEnd.S_KawaiiEnd")))UGameplayStatics::PlaySound2D(this,S,.7f);
   ShowHint(TEXT("Отпустило. Тьфу. Больше никогда… ну, может, ещё разок."),3.2f);
   UE_LOG(LogTemp,Display,TEXT("DVOR_VICE kawaii end garmonia=%.0f"),Garmonia);
  }
 }
 KawaiiW=FMath::FInterpTo(KawaiiW,KawaiiT>0.f?1.f:0.f,Dt,KawaiiT>0.f?16.f:3.f);   // snaps in, melts out
 if(ScreenFilter)ScreenFilter->SetOverlay(KawaiiW);
 {
  // Stage 36: the repaint tells characters, the hero's arms and his weapon apart by custom stencil (1 / 2 / 3).
  const bool Want=KawaiiW>.01f;
  KawaiiMarkT-=Dt;
  if(Want!=bKawaiiMarked||(Want&&KawaiiMarkT<=0.f))
  {
   bKawaiiMarked=Want;KawaiiMarkT=.4f;
   auto Mark=[Want](UPrimitiveComponent* C,int32 V){if(!C||C->bRenderCustomDepth==Want)return;C->SetRenderCustomDepth(Want);if(Want)C->SetCustomDepthStencilValue(V);};
   for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It){Mark(Cast<UPrimitiveComponent>(It->GetBodyComp()),1);for(const auto& S:It->Stumps)Mark(S.Get(),1);}
   for(TActorIterator<ADvorGib> It(GetWorld());It;++It)Mark(It->Mesh,1);
   if(Hands)Mark(Cast<UPrimitiveComponent>(Hands->GetArmsMesh()),2);
   if(MeleeKit){Mark(MeleeKit->GetWeaponMesh(EDvorKitWeapon::ChairLeg),3);Mark(MeleeKit->GetWeaponMesh(EDvorKitWeapon::Knife),3);}
   Mark(WeaponView.Get(),3);
  }
 }
 if(KawaiiAudio&&KawaiiEndT>=0.f)
 {
  // the tune runs out of air: pitch and level slide down, then silence
  KawaiiEndT-=Dt;const float K=FMath::Max(0.f,KawaiiEndT/.9f);
  KawaiiAudio->SetPitchMultiplier(FMath::Max(.3f,K));KawaiiAudio->SetVolumeMultiplier(.8f*K);
  if(KawaiiEndT<=0.f){KawaiiAudio->Stop();KawaiiEndT=-1.f;}
 }
}

void ADvorCharacter::OnEnemySlip(ADvorEnemy* E)
{
 if(++EnemySlips==1)ShowHint(TEXT("Кровь скользкая: кто бежит по луже — падает. Заманивай их в лужи."),4.5f);
}

void ADvorCharacter::StartKawaii(float Seconds)
{
 KawaiiT=Seconds;KawaiiEndT=-1.f;++KawaiiTrips;FDvorGore::SetKawaii(true);
 if(Grabber.IsValid()){auto* E=Grabber.Get();Grabber.Reset();E->BreakHold();HintTime=0;}
 if(auto* S=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/Kawaii/S_KawaiiStart.S_KawaiiStart")))UGameplayStatics::PlaySound2D(this,S,.8f);
 if(!KawaiiAudio)if(auto* L=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/Kawaii/S_KawaiiLoop.S_KawaiiLoop")))
  KawaiiAudio=UGameplayStatics::SpawnSound2D(this,L,.8f,1.f,0.f,nullptr,false,false);
 if(KawaiiAudio){KawaiiAudio->SetPitchMultiplier(1.f);KawaiiAudio->SetVolumeMultiplier(.8f);KawaiiAudio->Stop();KawaiiAudio->Play(0.f);}
 UE_LOG(LogTemp,Display,TEXT("DVOR_VICE kawaii start seconds=%.0f trips=%d"),Seconds,KawaiiTrips);
}

// ---------------------------------------------------------------- stage 35: movement feel
void ADvorCharacter::EndSlide()
{
 if(!bSliding)return;
 bSliding=false;SlideCool=.4f;
 GetCharacterMovement()->MaxAcceleration=4200.f;GetCharacterMovement()->BrakingDecelerationWalking=3800.f;GetCharacterMovement()->GroundFriction=9.f;
 ApplySpeed();
}

void ADvorCharacter::TickMoveFeel(float Dt)
{
 APlayerController* PC=Cast<APlayerController>(Controller);
 auto* Mv=GetCharacterMovement();
 const float Speed=GetVelocity().Size2D();
 const bool Ground=Mv->IsMovingOnGround();
 const bool Free=PC&&CombatHealth>0&&!IsLying()&&!IsInCar()&&!IsInSeat()&&!IsParkouring()&&!(Prologue&&(Prologue->Peaceful()||Prologue->MoveLocked()))&&!(MeleeKit&&MeleeKit->IsFinishing());
 const bool Running=bSprinting&&Speed>450.f&&Ground;
 {
  // Stage 37: in the peaceful chapter the hero starts and stops softly, and his jog runs out of breath in a few seconds
  const bool Calm=IsCalm();
  if(!bSliding){Mv->MaxAcceleration=Calm?1500.f:4200.f;Mv->BrakingDecelerationWalking=Calm?1700.f:3800.f;Mv->GroundFriction=Calm?6.f:9.f;}
  if(Calm)
  {
   const bool Jogging=bSprinting&&Speed>250.f&&Ground;
   JogT=FMath::Clamp(JogT+(Jogging?Dt:-Dt*.7f),0.f,9.f);
   if(!bWinded&&JogT>=6.5f)
   {
    bWinded=true;++WindedCount;
    if(USoundBase* Breath=DvorAudio::Load(TEXT("S37_Exhale")))UGameplayStatics::PlaySound2D(this,Breath,.55f,1.08f);
   }
   else if(bWinded&&JogT<=2.5f)bWinded=false;
  }
  else{JogT=0.f;bWinded=false;}
 }
 SinceSprintT=Running?0.f:SinceSprintT+Dt;
 SprintRunT=Running?SprintRunT+Dt:0.f;
 SlideCool=FMath::Max(0.f,SlideCool-Dt);
 if(!bSlideHint&&SprintRunT>1.2f&&Free){bSlideHint=true;ShowKeys(KeysSlide,3.5f);}
 // stage 37c: after a while on foot in the yard the game shows how to run (once; never if the player already did)
 if(bSprinting&&Speed>120.f)bTaughtRun=true;
 else if(!bTaughtRun&&PC&&CombatHealth>0&&!IsLying()&&!IsInCar()&&!IsInSeat()&&!(Prologue&&Prologue->MoveLocked())&&LastStepFloor==2&&Speed>120.f)
 {OutWalkT+=Dt;if(OutWalkT>3.5f){bTaughtRun=true;ShowKeys(KeysRun,5.f);}}
 // ---- slide ----
 if(!bSliding&&Free&&Running&&Speed>480.f&&SlideCool<=0.f&&PC->WasInputKeyJustPressed(EKeys::LeftControl)&&CombatStamina>=8.f)
 {
  bSliding=true;SlideT=0.f;++Slides;SlideHit.Reset();
  SlideDir=GetVelocity().GetSafeNormal2D();SlideSpeed=FMath::Clamp(Speed*1.3f,860.f,1100.f);
  CombatStamina=FMath::Max(0.f,CombatStamina-10.f);StaminaDelay=.5f;
  Mv->MaxAcceleration=0.f;Mv->BrakingDecelerationWalking=0.f;Mv->GroundFriction=0.f;Mv->MaxWalkSpeed=1200.f;
  if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("slide"));
  if(MeleeSwing)UGameplayStatics::PlaySoundAtLocation(this,MeleeSwing,GetActorLocation(),.5f,.55f);
  ImpactFeedback=FMath::Max(ImpactFeedback,.5f);
  UE_LOG(LogTemp,Display,TEXT("DVOR_MOVE slide start speed=%.0f -> %.0f"),Speed,SlideSpeed);
 }
 if(bSliding)
 {
  SlideT+=Dt;
  SlideSpeed=FMath::Max(0.f,SlideSpeed*FMath::Exp(-.75f*Dt)-(120.f+320.f*SlideT)*Dt);
  // Stage 36: blood is slippery for the hero too - the slide loses almost nothing while it runs over a big mark
  const bool Wet=FDvorGore::IsSlippery(GetWorld(),GetActorLocation()-FVector(0,0,GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
  if(Wet){SlideSpeed+=(260.f+320.f*SlideT)*Dt;if(!bOnBloodSlide)++BloodSlides;}
  bOnBloodSlide=Wet;
  // steer a little toward where the hero looks
  if(PC){const FVector Want=FRotator(0,PC->GetControlRotation().Yaw,0).Vector();const float A=FMath::FindDeltaAngleDegrees(SlideDir.Rotation().Yaw,Want.Rotation().Yaw);
   SlideDir=FRotator(0,SlideDir.Rotation().Yaw+FMath::Clamp(A,-80.f*Dt,80.f*Dt),0).Vector();}
  const float Vz=Mv->Velocity.Z;Mv->Velocity=SlideDir*SlideSpeed;Mv->Velocity.Z=Vz;
  // tackle: everybody in the way goes flying (the kick rules decide: wall, railing, floor)
  for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
  {
   ADvorEnemy* E=*It;if(!E||E->IsDown()||E->IsHidden()||SlideHit.Contains(E))continue;
   const FVector To=E->GetActorLocation()-GetActorLocation();
   if(To.Size2D()>105.f||FMath::Abs(To.Z)>110.f||FVector::DotProduct(To.GetSafeNormal2D(),SlideDir)<.25f||SlideSpeed<420.f)continue;
   SlideHit.Add(E);++SlideTackles;
   FHitResult H;H.ImpactPoint=H.Location=E->GetActorLocation()-FVector(0,0,45);H.ImpactNormal=-SlideDir;
   UGameplayStatics::ApplyPointDamage(E,18.f,SlideDir,H,Controller,this,nullptr);
   if(!E->IsDown())E->Kicked(SlideDir);
   SlideSpeed*=.82f;ImpactFeedback=1.2f;HitMarkerTime=.15f;
   if(MeleeFlesh)UGameplayStatics::PlaySoundAtLocation(this,MeleeFlesh,E->GetActorLocation(),.8f,.85f);
  }
  const bool Again=SlideT>.28f&&PC&&PC->WasInputKeyJustPressed(EKeys::LeftControl);
  const bool Jumped=PC&&PC->WasInputKeyJustPressed(EKeys::SpaceBar);
  if(SlideSpeed<360.f||SlideT>1.25f||Again||Jumped||!Free||(!Ground&&SlideT>.2f&&Mv->Velocity.Z<-400.f))
  {
   UE_LOG(LogTemp,Display,TEXT("DVOR_MOVE slide end t=%.2f speed=%.0f tackles=%d"),SlideT,SlideSpeed,SlideHit.Num());
   EndSlide();
  }
 }
 // ---- camera: drop in a slide, wide view on the run, roll into a strafe ----
 const float DropWant=bSliding?46.f:0.f;
 if(SlideDrop>.05f||DropWant>0.f)
 {
  SlideDrop=FMath::FInterpTo(SlideDrop,DropWant,Dt,bSliding?16.f:11.f);
  if(!IsParkouring()&&!IsLying()&&!IsInSeat()&&!IsInCar())
   Camera->SetRelativeLocationAndRotation(FVector(0.f,0.f,EyeHeight-SlideDrop),FRotator(0.f,0.f,bSliding?-3.5f*FMath::Min(1.f,SlideDrop/46.f):0.f));
  if(SlideDrop<=.05f&&!bSliding)SlideDrop=0.f;
 }
 FovWide=FMath::FInterpTo(FovWide,bSliding?8.f:(Running?4.5f:0.f),Dt,7.f);
 float Strafe=0.f;
 if(PC&&Free&&!bSliding)Strafe=(PC->IsInputKeyDown(EKeys::D)?1.f:0.f)-(PC->IsInputKeyDown(EKeys::A)?1.f:0.f);
 StrafeRoll=FMath::FInterpTo(StrafeRoll,Strafe*1.3f*FMath::Clamp(Speed/400.f,0.f,1.f),Dt,9.f);
}
