#include "DvorOutbreak.h"
#include "DvorModels.h"
#include "DvorAudio.h"
#include "DvorCharacter.h"
#include "DvorEnemy.h"
#include "DvorHorde.h"
#include "DvorPedestrian.h"
#include "DvorPrologue.h"
#include "Animation/AnimSequence.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/PointLight.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/SpotLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NavAreas/NavArea_Null.h"
#include "NavModifierComponent.h"

static TAutoConsoleVariable<float> CVarOutbreakFire(TEXT("dvor.outbreak.fire"), 1.f, TEXT("Outbreak: brightness of the fires' light (1 = as tuned)."));
static TAutoConsoleVariable<float> CVarOutbreakHaze(TEXT("dvor.outbreak.haze"), .5f, TEXT("Outbreak: how much the fires light the fog round them (0 = not at all)."));
static TAutoConsoleVariable<float> CVarOutbreakPace(TEXT("dvor.outbreak.pace"), 1.f, TEXT("Outbreak: speed of the chases on the road (1 = as tuned: the runner 470-540 cm/s; the furry after him closes on its own)."));
static TAutoConsoleVariable<int32> CVarOutbreakShadows(TEXT("dvor.outbreak.shadows"), 1, TEXT("Outbreak: 0 = no shadows from its lights, 1 = the burning car casts shadows (as tuned; measured at about 7% of the frame rate in the yard), 2 = one floodlight of the cordon too (not measured)."));
static TAutoConsoleVariable<float> CVarOutbreakFloods(TEXT("dvor.outbreak.floods"), 1.f, TEXT("Outbreak: brightness of the cordon's floodlights (1 = as tuned, 0 = off)."));
static TAutoConsoleVariable<int32> CVarOutbreakScenes(TEXT("dvor.outbreak.scenes"), 1, TEXT("Outbreak: 1 = neighbours run and get caught in front of the hero, 0 = the set only."));

namespace
{
	const TCHAR* GCube = TEXT("/Engine/BasicShapes/Cube.Cube");
	const TCHAR* GCyl = TEXT("/Engine/BasicShapes/Cylinder.Cylinder");
	const TCHAR* GSph = TEXT("/Engine/BasicShapes/Sphere.Sphere");
	const TCHAR* GCone = TEXT("/Engine/BasicShapes/Cone.Cone");
	const TCHAR* GPlane = TEXT("/Engine/BasicShapes/Plane.Plane");
	const TCHAR* GBox = TEXT("/Game/Dvor2007/ThirdParty/Wave2/Props/CardboardBox/cardboard_box_01_1k/StaticMeshes/cardboard_box_01_1k.cardboard_box_01_1k");
	const TCHAR* GNiva = TEXT("/Game/Dvor2007/ThirdParty/Meshy/Cars/niva2121/SM_niva2121.SM_niva2121");
	const TCHAR* GZaz = TEXT("/Game/Dvor2007/ThirdParty/Meshy/Cars/zaz968/SM_zaz968.SM_zaz968");
	const TCHAR* GUaz = TEXT("/Game/Dvor2007/ThirdParty/Cars/Uaz469/Uaz469/StaticMeshes/Uaz469.Uaz469");
	const TCHAR* GStripe = TEXT("/Game/Dvor2007/Materials/Master/M_Dvor_Barrier.M_Dvor_Barrier");
	// the run moved onto the neighbours' rigs covers this much ground a second without the feet sliding (s42_human_run.py)
	const float GRunGroundMechanic = 604.0f, GRunGroundNeighbour = 465.0f;
	const FName GTag(TEXT("DvorOutbreak"));
	const FLinearColor GPink(1.f, .36f, .62f), GMilk(1.f, .86f, .92f), GHot(1.f, .16f, .48f);
	const int32 GFlamesPerFire = 4, GPuffsPerFire = 16, GPinkPuffs = 28;

	float Hash01(float X) { return FMath::Frac(FMath::Sin(X * 127.1f) * 43758.5453f); }
}

UDvorOutbreak::UDvorOutbreak()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

ADvorCharacter* UDvorOutbreak::Hero() const { return Cast<ADvorCharacter>(GetOwner()); }

void UDvorOutbreak::EndPlay(const EEndPlayReason::Type Reason)
{
	for (auto& A : Made) if (A.IsValid()) A->Destroy();
	Made.Reset();
	FDvorModels::SetFlag(TEXT("outbreak"), false);   // stage 43: the table's cordon props go with the set
	Super::EndPlay(Reason);
}

void UDvorOutbreak::Say(const FString& Text)
{
	if (UDvorPrologue* S = Owner.Get()) S->Announce(Text);
}

bool UDvorOutbreak::FloorAt(FVector& InOut) const
{
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorOutbreakFloor), false, GetOwner());
	if (!GetWorld()->LineTraceSingleByChannel(H, InOut + FVector(0, 0, 160), InOut - FVector(0, 0, 300), ECC_WorldStatic, Q)) return false;
	if (H.ImpactNormal.Z < .85f) return false;
	InOut = H.ImpactPoint;
	return true;
}

AStaticMeshActor* UDvorOutbreak::Prop(const TCHAR* Mesh, const FTransform& Xf, bool bCollide, UMaterialInterface* Mat, const FLinearColor* Tint, float Glow)
{
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, Mesh);
	if (!M) { UE_LOG(LogTemp, Warning, TEXT("DVOR_OUTBREAK missing mesh %s"), Mesh); return nullptr; }
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AStaticMeshActor* A = GetWorld()->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), Xf, SP);
	if (!A) return nullptr;
	UStaticMeshComponent* C = A->GetStaticMeshComponent();
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(M);
	A->SetActorScale3D(Xf.GetScale3D());
	A->Tags.Add(GTag);
	if (bCollide) { C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics); C->SetCollisionResponseToAllChannels(ECR_Block); }
	else C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	if (Mat)
		if (UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(Mat, A))
		{
			if (Tint) { D->SetVectorParameterValue(TEXT("Tint"), *Tint); }
			if (Glow > 0.f && Tint) { D->SetVectorParameterValue(TEXT("EmissiveColor"), *Tint); D->SetScalarParameterValue(TEXT("EmissiveMask"), 1.f); D->SetScalarParameterValue(TEXT("EmissiveStrength"), Glow); D->SetScalarParameterValue(TEXT("SelfIllum"), Glow); }
			for (int32 i = 0; i < C->GetNumMaterials(); ++i) C->SetMaterial(i, D);
		}
	Made.Add(A);
	return A;
}

AStaticMeshActor* UDvorOutbreak::FindCar(const TCHAR* MeshName, const FVector* Near) const
{
	// the parked cars of the yard are found by the name of their model (labels are an editor thing); with a point given,
	// the one nearest to it
	AStaticMeshActor* Best = nullptr;
	float BestD = 1e12f;
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		const UStaticMeshComponent* C = It->GetStaticMeshComponent();
		// stage 43: a car that got a better model is still found by the name of the model the level gave it
		if (!C || !C->GetStaticMesh() || FDvorModels::NameOf(C) != MeshName || It->IsHidden() || !C->IsVisible() || It->ActorHasTag(GTag)) continue;
		const float D = Near ? float(FVector::DistSquared2D(It->GetActorLocation(), *Near)) : 0.f;
		if (D < BestD) { BestD = D; Best = *It; }
		if (!Near) break;
	}
	return Best;
}

void UDvorOutbreak::BlockNav(AActor* A, const FVector& Extent)
{
	// the navigation mesh of the level is fixed, only modifiers change at run time: a "no walking" box around a new thing
	if (!A) return;
	UNavModifierComponent* N = NewObject<UNavModifierComponent>(A);
	N->SetAreaClass(UNavArea_Null::StaticClass());
	N->FailsafeExtent = Extent;
	N->RegisterComponent();
	++NavBlocks;
}

void UDvorOutbreak::AddBlink(const FVector& At, float Phase, float Peak, const FLinearColor& Colour, float Rate, float LampSize)
{
	APointLight* L = GetWorld()->SpawnActor<APointLight>(At, FRotator::ZeroRotator);
	if (!L) return;
	L->Tags.Add(GTag); Made.Add(L);
	UPointLightComponent* C = L->PointLightComponent;
	C->SetMobility(EComponentMobility::Movable);
	C->SetIntensityUnits(ELightUnits::Candelas);
	C->SetIntensity(0.f);
	C->SetAttenuationRadius(380.f);
	C->SetLightColor(Colour);
	C->SetCastShadows(false);
	C->SetVolumetricScatteringIntensity(.4f);
	// the lamp itself: a small glowing bead that is there only while the light is on
	UMaterialInterface* Col = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper"));
	AActor* Lamp = Prop(GSph, FTransform(FRotator::ZeroRotator, At, FVector(LampSize)), false, Col, &Colour, 14.f);
	FBlink B;
	B.Light = C; B.Lamp = Lamp; B.Phase = Phase; B.Peak = Peak; B.Rate = Rate;
	Blinks.Add(B);
}

void UDvorOutbreak::AddFire(const FVector& At, float Size, bool bShadow)
{
	FFire F;
	F.At = At; F.Size = Size; F.Seed = FireList.Num() * 3.7f + 1.3f;
	F.FirstFlame = FireList.Num() * GFlamesPerFire; F.NumFlames = GFlamesPerFire;
	F.FirstPuff = FireList.Num() * GPuffsPerFire; F.NumPuffs = GPuffsPerFire;
	if (APointLight* L = GetWorld()->SpawnActor<APointLight>(At + FVector(0, 0, 70.f * Size), FRotator::ZeroRotator))
	{
		L->Tags.Add(GTag); Made.Add(L);
		UPointLightComponent* C = L->PointLightComponent;
		C->SetMobility(EComponentMobility::Movable);
		C->SetIntensityUnits(ELightUnits::Candelas);
		F.Base = 260.f * Size;
		C->SetIntensity(F.Base);
		C->SetAttenuationRadius(1700.f * FMath::Sqrt(Size));
		C->SetSourceRadius(40.f * Size);
		C->SetLightColor(FLinearColor(1.f, .43f, .12f));
		C->SetCastShadows(bShadow);
		F.bShadow = bShadow;
		C->SetVolumetricScatteringIntensity(CVarOutbreakHaze.GetValueOnGameThread());
		F.Light = C;
	}
	if (Holder)
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, TEXT("/Game/Dvor2007/Audio/S42/S42_Fire.S42_Fire")))
			F.Audio = DvorAudio::Make(Holder, S, At, .55f * Size, 250.f, 2600.f);
	if (Fires == 0) FirstFire = At;
	FireList.Add(F);
	++Fires;
}

void UDvorOutbreak::AddBlanket(const FVector& Want, float Yaw, bool bBalloon)
{
	FVector At = Want;
	if (!FloorAt(At)) return;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorOutbreakRoom), false, GetOwner());
	if (GetWorld()->OverlapAnyTestByChannel(At + FVector(0, 0, 60), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeBox(FVector(70, 40, 30)), Q)) return;
	UMaterialInterface* Col = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper"));
	const FRotator R(0, Yaw, 0);
	const FTransform Base(R, At);
	// somebody lies under a pink blanket: the cloth spread on the ground, the body, shoulders, the head, two feet
	Prop(GCyl, FTransform(R, Base.TransformPosition(FVector(-4, 0, 1.5f)), FVector(2.3f, 1.08f, .03f)), false, Col, &GPink);
	Prop(GSph, FTransform(R, Base.TransformPosition(FVector(-8, 0, 12)), FVector(1.62f, .56f, .27f)), false, Col, &GPink);
	Prop(GSph, FTransform(R, Base.TransformPosition(FVector(40, 0, 14)), FVector(.56f, .70f, .32f)), false, Col, &GPink);
	Prop(GSph, FTransform(R, Base.TransformPosition(FVector(79, 0, 13)), FVector(.27f, .25f, .25f)), false, Col, &GPink);
	Prop(GSph, FTransform(R, Base.TransformPosition(FVector(-88, 10, 12)), FVector(.13f, .12f, .27f)), false, Col, &GPink);
	Prop(GSph, FTransform(R, Base.TransformPosition(FVector(-88, -11, 12)), FVector(.13f, .12f, .25f)), false, Col, &GPink);
	// a care tag
	Prop(GCube, FTransform(R + FRotator(0, 12, 0), Base.TransformPosition(FVector(30, 34, 27)), FVector(.12f, .08f, .004f)), false, Col, &GMilk, .25f);
	if (bBalloon)
	{
		const FVector Top = Base.TransformPosition(FVector(40, -10, 172));
		Prop(GCyl, FTransform(FRotator::ZeroRotator, Base.TransformPosition(FVector(40, -10, 95)), FVector(.006f, .006f, 1.4f)), false, Col, &GMilk);
		if (AStaticMeshActor* B = Prop(GSph, FTransform(FRotator::ZeroRotator, Top, FVector(.34f, .34f, .4f)), false, Col, &GHot, .3f)) { BalloonActors.Add(B); BalloonHome.Add(Top); }
	}
	if (Blankets == 0) FirstBlanket = At;
	++Blankets;
}

void UDvorOutbreak::AddLitter(const FVector& Around, int32 Count, float Radius)
{
	for (int32 i = 0; i < Count; ++i)
	{
		const float A = Hash01(Around.X * .013f + i * 1.7f) * 2.f * PI, D = (.25f + .75f * Hash01(Around.Y * .017f + i * 2.9f)) * Radius;
		FVector At = Around + FVector(FMath::Cos(A) * D, FMath::Sin(A) * D, 0.f);
		if (!FloorAt(At)) continue;
		const float S = .45f + .5f * Hash01(i * 5.1f + Around.X);
		const FRotator R(Hash01(i * 3.3f) > .6f ? 90.f : 0.f, Hash01(i * 7.7f) * 360.f, 0.f);
		if (Prop(GBox, FTransform(R, At + FVector(0, 0, R.Pitch > 1.f ? 26.f * S : 0.f), FVector(S)), false)) ++Litter;
	}
}

void UDvorOutbreak::BuildBurningCar()
{
	// one of the parked cars of the row burns - the one across the road from the hero's entrance, so the fire is the first
	// thing he sees. Nothing is moved, so the navigation mesh stays true.
	const FVector Want(-67, -3481, 0);
	AStaticMeshActor* Car = FindCar(TEXT("SM_moskvich2141"), &Want);
	if (!Car) Car = FindCar(TEXT("SM_gaz24_volga"), &Want);
	if (!Car) { UE_LOG(LogTemp, Warning, TEXT("DVOR_OUTBREAK no car to burn")); return; }
	UMaterialInterface* Col = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper"));
	const FLinearColor Soot(.012f, .011f, .010f);
	if (UStaticMeshComponent* C = Car->GetStaticMeshComponent())
		if (UMaterialInstanceDynamic* D = Col ? UMaterialInstanceDynamic::Create(Col, Car) : nullptr)
		{
			// burnt out: every part of the body goes to soot
			D->SetVectorParameterValue(TEXT("Tint"), Soot);
			for (int32 i = 0; i < C->GetNumMaterials(); ++i) C->SetMaterial(i, D);
		}
	const FTransform T = Car->GetActorTransform();
	AddFire(T.TransformPosition(FVector(20, 0, 88)), 1.25f, true);     // the cabin
	AddFire(T.TransformPosition(FVector(-150, 10, 74)), .8f, false);   // one end
	AddLitter(T.GetLocation() + FVector(0, -250, 0), 3, 160.f);
	++Wrecks;
}

void UDvorOutbreak::BuildAlarmCar()
{
	AStaticMeshActor* Car = FindCar(TEXT("SM_passat_b3style"));
	if (!Car) return;
	const FTransform T = Car->GetActorTransform();
	// the alarm: all four corners blink, the siren is the recording of the opening
	const FLinearColor Amber(1.f, .55f, .08f);
	for (float X : { -222.f, 222.f }) for (float Y : { -80.f, 80.f }) AddBlink(T.TransformPosition(FVector(X, Y, 60)), 0.f, 6.f, Amber);
	if (Holder)
		if (USoundBase* S = DvorAudio::Load(TEXT("S37_CarAlarm")))
			if (UAudioComponent* A = DvorAudio::Make(Holder, S, T.GetLocation() + FVector(0, 0, 80), .34f, 300.f, 3000.f)) { ++Alarms; (void)A; }
}

void UDvorOutbreak::BuildPileUp()
{
	// two cars have met head-on in the road right before the entrance; one of them smoulders
	FVector A(760, -3930, 0), B(1140, -3880, 0);
	if (!FloorAt(A) || !FloorAt(B)) return;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorOutbreakPile), false, GetOwner());
	const FRotator Ra(-1.5f, 14.f, 2.f), Rb(1.f, 197.f, -3.f);
	if (GetWorld()->OverlapAnyTestByChannel(A + FVector(0, 0, 90), Ra.Quaternion(), ECC_Pawn, FCollisionShape::MakeBox(FVector(180, 90, 60)), Q)
		|| GetWorld()->OverlapAnyTestByChannel(B + FVector(0, 0, 90), Rb.Quaternion(), ECC_Pawn, FCollisionShape::MakeBox(FVector(180, 80, 60)), Q))
	{
		UE_LOG(LogTemp, Warning, TEXT("DVOR_OUTBREAK no room for the pile-up"));
		return;
	}
	// stage 43: the two wrecks take the downloaded models when the table has them
	AStaticMeshActor* Ca = Prop(*FDvorModels::Alias(TEXT("wreck_a"), GNiva), FTransform(Ra, A, FVector::OneVector), true);
	AStaticMeshActor* Cb = Prop(*FDvorModels::Alias(TEXT("wreck_b"), GZaz), FTransform(Rb, B, FVector::OneVector), true);
	if (Ca) { BlockNav(Ca, FVector(215, 125, 120)); ++Wrecks; }
	if (Cb) { BlockNav(Cb, FVector(215, 115, 120)); ++Wrecks; }
	const FLinearColor Amber(1.f, .55f, .08f);
	if (Ca) { const FTransform T = Ca->GetActorTransform(); for (float Y : { -80.f, 80.f }) AddBlink(T.TransformPosition(FVector(-186, Y, 78)), .5f, 5.f, Amber); }
	if (Cb) { const FTransform T = Cb->GetActorTransform(); AddFire(T.TransformPosition(FVector(120, 0, 70)), .6f, false); }
	AddLitter((A + B) * .5f + FVector(0, -150, 0), 4, 230.f);
}

void UDvorOutbreak::BuildCordon()
{
	// «Гармония» has closed the way out of the yard: barriers across the road, a car, two floodlights that shine down the
	// road into the fog, a loudspeaker, balloons. The fighters of that side come out of the light.
	UMaterialInterface* Col = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper"));
	const float X = 1640.f;
	FVector Mid(X, -3900, 0);
	if (!FloorAt(Mid)) return;
	CordonAt = Mid;
	const FLinearColor White(.9f, .9f, .9f), Iron(.045f, .045f, .05f);
	// the barrier: trestles and two striped rails in pink and white, across the road from kerb to kerb. One floor for all
	// of it (a post that looked for its own floor found the rail before it, and the barrier climbed like stairs).
	UMaterialInterface* Stripe = LoadObject<UMaterialInterface>(nullptr, GStripe);
	const float Y0 = -4126.f, Span = 114.f;
	for (int32 i = 0; i < 5; ++i)
	{
		const FVector P(X, Y0 + i * Span, Mid.Z);
		if (Prop(GCube, FTransform(FRotator::ZeroRotator, P + FVector(0, 0, 50), FVector(.05f, .05f, 1.f)), true, Stripe ? Stripe : Col, Stripe ? nullptr : &White)) ++Barriers;
		Prop(GCube, FTransform(FRotator::ZeroRotator, P + FVector(0, 0, 2), FVector(.62f, .06f, .04f)), false, Col, &Iron);
		if (i < 4)
		{
			Prop(GCube, FTransform(FRotator::ZeroRotator, P + FVector(0, Span * .5f, 88), FVector(.035f, Span / 100.f, .15f)), true, Stripe ? Stripe : Col, Stripe ? nullptr : &GHot);
			Prop(GCube, FTransform(FRotator::ZeroRotator, P + FVector(0, Span * .5f, 50), FVector(.035f, Span / 100.f, .15f)), true, Stripe ? Stripe : Col, Stripe ? nullptr : &White);
		}
	}
	if (AStaticMeshActor* Wall = Prop(GCube, FTransform(FRotator::ZeroRotator, Mid + FVector(0, 0, 60), FVector(.3f, 4.9f, 1.2f)), false))
	{
		// what the fighters' path-finding sees of it
		Wall->SetActorHiddenInGame(true);
		BlockNav(Wall, FVector(60, 260, 120));
	}
	// the car of the brigade behind the barrier, nose to the yard
	FVector CarAt(X + 330.f, -3960, 0);
	if (FloorAt(CarAt))
	{
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorOutbreakCordon), false, GetOwner());
		if (!GetWorld()->OverlapAnyTestByChannel(CarAt + FVector(0, 0, 110), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeBox(FVector(200, 95, 80)), Q))
			if (AStaticMeshActor* Car = Prop(GUaz, FTransform(FRotator(0, 180, 0), CarAt, FVector::OneVector), true))
			{
				BlockNav(Car, FVector(230, 120, 120));
				// the horn of the loudspeaker on the roof and a pink beacon that flashes beside it
				Prop(GCone, FTransform(FRotator(90, 180, 0), CarAt + FVector(-70, 30, 208), FVector(.34f, .34f, .42f)), false, Col, &Iron);
				Prop(GCyl, FTransform(FRotator::ZeroRotator, CarAt + FVector(-20, -30, 199), FVector(.12f, .12f, .05f)), false, Col, &Iron);
				AddBlink(CarAt + FVector(-20, -30, 210), 0.f, 30.f, GHot, 1.7f, .13f);
				++Wrecks;
			}
	}
	// two floodlights on masts
	for (float Y : { -4105.f, -3695.f })
	{
		FVector P(X + 60.f, Y, 0);
		if (!FloorAt(P)) continue;
		float LampZ = 345.f;
		if (FDvorModels::HasAlias(TEXT("flood")))
		{
			// stage 43: a real builders' floodlight on a tripod instead of the mast of cylinders; the light sits in its lamp head
			const float K = FDvorModels::AliasScale(TEXT("flood"), 1.f);
			if (AStaticMeshActor* F = Prop(*FDvorModels::Alias(TEXT("flood"), GCyl), FTransform(FRotator(0, 180.f + FDvorModels::AliasYaw(TEXT("flood"), 0.f), 0), P, FVector(K)), true))
				LampZ = float(F->GetStaticMeshComponent()->Bounds.GetBox().Max.Z - P.Z) * .93f;
		}
		else
		{
		// a tripod mast of dark iron, the lamp head on top
		Prop(GCyl, FTransform(FRotator::ZeroRotator, P + FVector(0, 0, 165), FVector(.045f, .045f, 3.3f)), false, Col, &Iron);
		for (int32 Leg = 0; Leg < 3; ++Leg)
		{
			const FVector Out = FRotator(0, Leg * 120.f + 30.f, 0).Vector();
			Prop(GCyl, FTransform(FRotationMatrix::MakeFromZ(FVector(0, 0, 95) - Out * 52.f).Rotator(), P + Out * 26.f + FVector(0, 0, 47), FVector(.03f, .03f, 1.08f)), false, Col, &Iron);
		}
		Prop(GCube, FTransform(FRotator(-12, 180, 0), P + FVector(0, 0, 340), FVector(.14f, .46f, .30f)), false, Col, &Iron);
		Prop(GCube, FTransform(FRotator(-12, 180, 0), P + FVector(-8, 0, 340), FVector(.02f, .40f, .24f)), false, Col, &GMilk, 9.f);
		}
		if (ASpotLight* L = GetWorld()->SpawnActor<ASpotLight>(P + FVector(-20, 0, LampZ), FRotator(LampZ < 300.f ? -3.f : -9.f, 180.f + (Y < -3900.f ? -7.f : 7.f), 0)))
		{
			L->Tags.Add(GTag); Made.Add(L);
			if (USpotLightComponent* C = L->SpotLightComponent)
			{
				C->SetMobility(EComponentMobility::Movable);
				C->SetIntensityUnits(ELightUnits::Candelas);
				C->SetIntensity(900.f);
				C->SetAttenuationRadius(4200.f);
				C->SetInnerConeAngle(12.f); C->SetOuterConeAngle(26.f);
				C->SetLightColor(FLinearColor(1.f, .80f, .88f));
				C->SetCastShadows(false);             // dvor.outbreak.shadows 2: one of the two throws the shadows of whoever walks in its beam
				Floods.Add(C); FloodShadow.Add(Y < -3900.f);
				C->SetVolumetricScatteringIntensity(1.f);
				++Floodlights;
			}
		}
	}
	// a bunch of balloons at each end of the barrier
	const FVector Bl[4] = { FVector(-6, -230, 205), FVector(-6, -205, 232), FVector(-6, 210, 214), FVector(-6, 236, 190) };
	for (int32 i = 0; i < 4; ++i)
	{
		const FVector Top = Mid + Bl[i];
		Prop(GCyl, FTransform(FRotator::ZeroRotator, Mid + FVector(Bl[i].X, Bl[i].Y, (110.f + Bl[i].Z - 17.f) * .5f), FVector(.006f, .006f, (Bl[i].Z - 17.f - 110.f) / 100.f)), false, Col, &GMilk);
		if (AStaticMeshActor* B = Prop(GSph, FTransform(FRotator::ZeroRotator, Top, FVector(.34f, .34f, .4f)), false, Col, (i % 2) ? &GMilk : &GHot, .3f)) { BalloonActors.Add(B); BalloonHome.Add(Top); }
	}
	if (Holder)
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, TEXT("/Game/Dvor2007/Audio/S42/S42_Siren.S42_Siren")))
			DvorAudio::Make(Holder, S, Mid + FVector(300, 0, 200), .22f, 500.f, 5200.f);
}

void UDvorOutbreak::BuildVan()
{
	// the «каблучок» of the parked row is the delivery van of «Гармония-Фарм»: its crates lie spilled on the road side
	AStaticMeshActor* Van = FindCar(TEXT("SM_izh2715_kabluk"));
	if (!Van) { UE_LOG(LogTemp, Warning, TEXT("DVOR_OUTBREAK no delivery van in the yard")); return; }
	const FTransform T = Van->GetActorTransform();
	// which side is the road: the one nearer to the hero's house (the road runs between the row and the house)
	FVector Side = T.GetUnitAxis(EAxis::Y);
	if (Side.Y > 0.f) Side = -Side;
	FVector At = T.GetLocation() + Side * 165.f;
	if (!FloorAt(At)) return;
	VanSpot = At; VanYaw = Side.Rotation().Yaw + 90.f; bVan = true;
	UMaterialInterface* Col = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper"));
	// a pink band on the van, hazard lights, steam is left to the rain
	const FLinearColor Amber(1.f, .55f, .08f);
	for (float X : { -204.f, 204.f }) AddBlink(T.TransformPosition(FVector(X, Side.Y < 0.f ? -78.f : 78.f, 66)), .25f, 5.f, Amber);
	AddLitter(At + Side * 120.f, 4, 200.f);
	AddBlanket(At + T.GetUnitAxis(EAxis::X) * 250.f + Side * 40.f, T.Rotator().Yaw + 20.f, true);   // the driver "rests" by the wheel
	(void)Col;
}

void UDvorOutbreak::Build(UDvorPrologue* Story, UDvorHordeDirector* Horde)
{
	if (bBuilt) return;
	bBuilt = true;
	FDvorModels::SetFlag(TEXT("outbreak"), true);   // stage 43: the props of the table that belong to this set (concrete blocks, cones, the generator)
	Owner = Story; Director = Horde;
	UWorld* W = GetWorld();
	if (!W) return;
	// one actor holds the sounds and the three clouds of instances (flames, smoke, the pink of a "vaccination")
	FActorSpawnParameters SP;
	Holder = W->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, SP);
	if (Holder)
	{
		USceneComponent* Root = NewObject<USceneComponent>(Holder, TEXT("Root"));
		Holder->SetRootComponent(Root); Root->RegisterComponent();
		Holder->Tags.Add(GTag); Made.Add(Holder);
		auto MakeCloud = [&](const TCHAR* Mesh, const TCHAR* Mat, int32 Floats) -> UInstancedStaticMeshComponent*
		{
			UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(Holder);
			C->SetupAttachment(Root);
			C->SetMobility(EComponentMobility::Movable);
			if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, Mesh)) C->SetStaticMesh(M);
			if (UMaterialInterface* Mi = LoadObject<UMaterialInterface>(nullptr, Mat)) C->SetMaterial(0, Mi);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCastShadow(false);
			C->bAffectDistanceFieldLighting = false;
			C->SetVisibleInRayTracing(false);
			C->SetNumCustomDataFloats(Floats);
			C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
			C->RegisterComponent();
			return C;
		};
		Flames = MakeCloud(GPlane, TEXT("/Game/Dvor2007/Materials/Master/M_Dvor_Flame.M_Dvor_Flame"), 5);
		Smoke = MakeCloud(GSph, TEXT("/Game/Dvor2007/Materials/Master/M_Dvor_Smoke.M_Dvor_Smoke"), 4);
		Pink = MakeCloud(GSph, TEXT("/Game/Dvor2007/Materials/Master/M_Dvor_Smoke.M_Dvor_Smoke"), 4);
		if (Pink)
			if (UMaterialInterface* Mi = Pink->GetMaterial(0))
				if (UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(Mi, Holder)) { D->SetScalarParameterValue(TEXT("Glow"), .7f); Pink->SetMaterial(0, D); }
	}
	BuildBurningCar();
	BuildAlarmCar();
	BuildPileUp();
	BuildCordon();
	BuildVan();
	// the "resting": along the road the hero takes, and one right at the entrance
	const FVector Rest[6] = { FVector(330, -4085, 0), FVector(-470, -3690, 0), FVector(-930, -4070, 0), FVector(-2060, -3690, 0), FVector(150, -3690, 0), FVector(-2700, -3700, 0) };
	const float RestYaw[6] = { 20.f, 95.f, -30.f, 160.f, 70.f, 10.f };
	for (int32 i = 0; i < 6; ++i) AddBlanket(Rest[i], RestYaw[i], i % 2 == 0);
	AddLitter(FVector(250, -4000, 0), 3, 170.f);
	AddLitter(FVector(-800, -3850, 0), 4, 260.f);
	// the instances of the clouds
	if (Flames)
	{
		FlameXf.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), FireList.Num() * GFlamesPerFire);
		if (FlameXf.Num() > 0) Flames->AddInstances(FlameXf, false, true);
	}
	if (Smoke)
	{
		const int32 N = FireList.Num() * GPuffsPerFire;
		SmokeXf.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), N);
		SmokeVel.Init(FVector::ZeroVector, N); SmokeAge.Init(0.f, N); SmokeLife.Init(1.f, N); SmokeFire.Init(0, N);
		for (int32 i = 0; i < N; ++i) { SmokeFire[i] = i / GPuffsPerFire; SmokeLife[i] = 5.f + 3.f * Hash01(i * 1.9f); SmokeAge[i] = SmokeLife[i] * Hash01(i * 4.3f); }
		if (N > 0) Smoke->AddInstances(SmokeXf, false, true);
	}
	if (Pink)
	{
		PinkPuffs.SetNum(GPinkPuffs);
		PinkXf.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), GPinkPuffs);
		Pink->AddInstances(PinkXf, false, true);
	}
	// people die in front of the player: the first neighbour comes running down the road toward the entrance
	if (CVarOutbreakScenes.GetValueOnGameThread() != 0)
	{
		TArray<FVector> Path;
		// along the far side of the road: the car with the alarm stands on the near one
		Path.Add(FVector(-1250, -3800, 96)); Path.Add(FVector(-500, -3790, 96)); Path.Add(FVector(120, -3800, 96)); Path.Add(FVector(330, -3990, 96));
		// ... and turns to the hero's own door: help is two steps away
		Path.Add(FVector(440, -4190, 96));
		StartChase(Path, TEXT("fox"), 400.f, 1.1f, TEXT("Гражданин из сорок второй привит. Поздравляем! Следующий."),
			TEXT("/Game/Dvor2007/Prologue29/SK_MechanicB.SK_MechanicB"), TEXT("/Game/Dvor2007/Prologue29/A_MechanicB_Walk.A_MechanicB_Walk"),
			TEXT("/Game/Dvor2007/Anim/Lib/human_MechanicB/MF_Unarmed_Jog_Fwd.MF_Unarmed_Jog_Fwd"), GRunGroundMechanic, 540.f, 665.f);
	}
	SetComponentTickEnabled(true);
	UE_LOG(LogTemp, Display, TEXT("DVOR_OUTBREAK built fires=%d wrecks=%d blankets=%d barriers=%d floodlights=%d alarms=%d litter=%d navblocks=%d van=%d made=%d"),
		Fires, Wrecks, Blankets, Barriers, Floodlights, Alarms, Litter, NavBlocks, bVan ? 1 : 0, Made.Num());
}

void UDvorOutbreak::StartChase(const TArray<FVector>& Path, const FString& Species, float HunterLag, float Delay, const FString& Line, const TCHAR* BodyPath, const TCHAR* WalkPath, const TCHAR* RunPath, float RunGround, float RunSpeed, float HuntSpeed)
{
	if (Path.Num() < 2) return;
	FChase C;
	C.Path = Path; C.Species = Species; C.Line = Line; C.Delay = Delay; C.RunSpeed = RunSpeed; C.HuntSpeed = HuntSpeed;
	C.T = -HunterLag;      // kept until the start: how far behind the hunter begins, cm
	UWorld* W = GetWorld();
	// a neighbour of the evening as the pattern (mesh, walk, how fast that walk covers ground), a new one in his place
	ADvorPedestrian* Pattern = nullptr;
	USkeletalMesh* Body = LoadObject<USkeletalMesh>(nullptr, BodyPath);
	for (TActorIterator<ADvorPedestrian> It(W); It; ++It)
		if (!It->IsA<ADvorEnemy>() && It->BodyMesh && It->BodyMesh == Body) { Pattern = *It; break; }
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (Pattern) SP.Template = Pattern;
	SP.bDeferConstruction = true;
	ADvorPedestrian* V = W->SpawnActor<ADvorPedestrian>(Pattern ? Pattern->GetClass() : ADvorPedestrian::StaticClass(), FTransform(FRotator::ZeroRotator, Path[0]), SP);
	if (!V) return;
	if (Body) V->BodyMesh = Body;
	// he runs: the run moved onto his rig (it covers RunGround cm/s without the feet sliding); the old walk if it is missing
	UAnimSequence* Run = RunGround > 1.f ? LoadObject<UAnimSequence>(nullptr, RunPath) : nullptr;
	if (Run) { V->WalkAnim = Run; V->AnimWalkSpeed = RunGround; }
	else if (UAnimSequence* Wk = LoadObject<UAnimSequence>(nullptr, WalkPath)) V->WalkAnim = Wk;
	V->PatrolPoints = Path;
	V->bLoop = false;
	V->WalkSpeed = 0.f;          // stands until its moment
	V->PauseMin = 0.f; V->PauseMax = 0.f;
	V->bPersistentCorpse = true;
	V->Tags.AddUnique(GTag);
	V->Tags.Remove(TEXT("S29Civilian")); V->Tags.Remove(TEXT("S29Owned"));
	V->FinishSpawning(FTransform(FRotator::ZeroRotator, Path[0]));
	V->SetActorHiddenInGame(true); V->SetActorEnableCollision(false); V->SetActorTickEnabled(false);
	Made.Add(V);
	C.Victim = V;
	Chases.Add(C);
}

void UDvorOutbreak::PinkBurst(const FVector& At, float Size)
{
	int32 Free = 0;
	for (int32 n = 0; n < 9; ++n)
	{
		for (; Free < PinkPuffs.Num() && PinkPuffs[Free].Age < PinkPuffs[Free].Life; ++Free) {}
		if (Free >= PinkPuffs.Num()) break;
		FPuff& P = PinkPuffs[Free];
		const float A = n * 2.4f, R = 22.f * Size * (.4f + Hash01(n * 3.1f + At.X));
		P.At = At + FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, 40.f + 22.f * n * Size * .5f);
		P.Age = 0.f; P.Life = 1.6f + .9f * Hash01(n * 1.3f); P.Size = Size * (.7f + .6f * Hash01(n * 2.2f));
	}
	if (Holder)
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, TEXT("/Game/Dvor2007/Audio/S42/S42_Puff.S42_Puff")))
			if (UAudioComponent* A = DvorAudio::Make(Holder, S, At, .8f, 300.f, 2400.f)) A->bAutoDestroy = true;
}

void UDvorOutbreak::TickFires(float Dt)
{
	const ADvorCharacter* P = Hero();
	const FVector Eye = P ? P->GetActorLocation() : FVector::ZeroVector;
	const float Gain = FMath::Max(0.f, CVarOutbreakFire.GetValueOnGameThread());
	// switches that can be turned while the game runs: shadows, the floodlights, how much the fires light the fog
	const int32 Sh = FMath::Clamp(CVarOutbreakShadows.GetValueOnGameThread(), 0, 2);
	const float Fd = FMath::Max(0.f, CVarOutbreakFloods.GetValueOnGameThread()), Hz = FMath::Max(0.f, CVarOutbreakHaze.GetValueOnGameThread());
	if (Sh != ShadowsNow || Fd != FloodsNow || Hz != HazeNow)
	{
		ShadowsNow = Sh; FloodsNow = Fd; HazeNow = Hz;
		for (FFire& F : FireList)
			if (UPointLightComponent* L = F.Light.Get()) { L->SetCastShadows(F.bShadow && Sh != 0); L->SetVolumetricScatteringIntensity(Hz); }
		for (int32 i = 0; i < Floods.Num(); ++i)
			if (ULocalLightComponent* L = Floods[i].Get()) { L->SetCastShadows(FloodShadow[i] && Sh >= 2); L->SetIntensity(900.f * Fd); }
	}
	NearestFire = 1e9f; FireLight = 0.f;
	for (int32 f = 0; f < FireList.Num(); ++f)
	{
		FFire& F = FireList[f];
		// the light breathes and flickers like a flame does: two slow waves and a fast one
		const float Fl = .72f + .16f * FMath::Sin(Clock * 7.3f + F.Seed) + .09f * FMath::Sin(Clock * 17.9f + F.Seed * 2.f) + .07f * FMath::Sin(Clock * 31.f + F.Seed * 5.f);
		if (UPointLightComponent* L = F.Light.Get()) { L->SetIntensity(F.Base * Fl * Gain); FireLight = FMath::Max(FireLight, F.Base * Fl * Gain); }
		NearestFire = FMath::Min(NearestFire, float(FVector::Dist2D(Eye, F.At)));
		// the flames: crossed upright sheets that the material paints (it needs each sheet's height and a seed)
		for (int32 k = 0; k < F.NumFlames && FlameXf.IsValidIndex(F.FirstFlame + k); ++k)
		{
			const float H = (k == F.NumFlames - 1 ? 150.f : 210.f) * F.Size * (.92f + .08f * FMath::Sin(Clock * 3.1f + k)), Wd = (k == F.NumFlames - 1 ? 190.f : 130.f) * F.Size;
			const FVector Base = F.At + FVector((k == 3) ? 0.f : 18.f * F.Size * FMath::Cos(k * 2.1f), (k == 3) ? 0.f : 18.f * F.Size * FMath::Sin(k * 2.1f), H * .5f - 12.f);
			// the engine's plane lies flat (X, Y): stood up on its edge, X runs up
			FlameXf[F.FirstFlame + k] = FTransform(FRotator(90.f, k * 60.f, 0.f), Base, FVector(H / 100.f, Wd / 100.f, 1.f));
			if (Flames)
			{
				// what the material reads: the height of the sheet, a seed, and where its middle is
				const int32 Ix = F.FirstFlame + k;
				Flames->SetCustomDataValue(Ix, 0, H, false); Flames->SetCustomDataValue(Ix, 1, F.Seed + k * 1.7f, false);
				Flames->SetCustomDataValue(Ix, 2, Base.X, false); Flames->SetCustomDataValue(Ix, 3, Base.Y, false); Flames->SetCustomDataValue(Ix, 4, Base.Z, false);
			}
		}
	}
	if (Flames && FlameXf.Num() > 0) Flames->BatchUpdateInstancesTransforms(0, FlameXf, true, true, true);
	// the smoke: each puff is born over its fire, climbs, leans with the wind, swells and thins
	const FVector Wind(34.f, -20.f, 0.f);
	for (int32 i = 0; i < SmokeXf.Num(); ++i)
	{
		const FFire& F = FireList[SmokeFire[i]];
		SmokeAge[i] += Dt;
		if (SmokeAge[i] >= SmokeLife[i]) { SmokeAge[i] = 0.f; SmokeLife[i] = 5.f + 3.f * Hash01(i * 1.9f + Clock); }
		const float A = SmokeAge[i] / SmokeLife[i], T = SmokeAge[i];
		const FVector At = F.At + FVector(0, 0, 120.f * F.Size) + FVector(Wind.X * T + 26.f * FMath::Sin(T * 1.3f + i), Wind.Y * T + 22.f * FMath::Cos(T * 1.1f + i * 2.f), (150.f - 9.f * T) * T);
		const float S = (.7f + 2.4f * A) * F.Size, Alpha = FMath::Clamp(A * 5.f, 0.f, 1.f) * FMath::Pow(1.f - A, .8f) * .5f;
		SmokeXf[i] = FTransform(FQuat::Identity, At, FVector(S));
		if (Smoke)
		{
			// what the material reads: how solid, then the colour - lit from below by its fire while young
			const float Hot = FMath::Square(1.f - FMath::Clamp(A * 3.f, 0.f, 1.f));
			Smoke->SetCustomDataValue(i, 0, Alpha, false);
			Smoke->SetCustomDataValue(i, 1, .03f + .22f * Hot, false);
			Smoke->SetCustomDataValue(i, 2, .03f + .07f * Hot, false);
			Smoke->SetCustomDataValue(i, 3, .03f + .01f * Hot, false);
		}
	}
	if (Smoke && SmokeXf.Num() > 0) Smoke->BatchUpdateInstancesTransforms(0, SmokeXf, true, true, true);
	// the pink of a vaccination
	for (int32 i = 0; i < PinkPuffs.Num(); ++i)
	{
		FPuff& Pf = PinkPuffs[i];
		if (Pf.Age < Pf.Life)
		{
			Pf.Age += Dt;
			const float A = FMath::Clamp(Pf.Age / Pf.Life, 0.f, 1.f);
			PinkXf[i] = FTransform(FQuat::Identity, Pf.At + FVector(0, 0, 70.f * A), FVector((.35f + 1.5f * A) * Pf.Size));
			if (Pink) { Pink->SetCustomDataValue(i, 0, FMath::Clamp(A * 8.f, 0.f, 1.f) * (1.f - A) * .85f, false); Pink->SetCustomDataValue(i, 1, 1.f, false); Pink->SetCustomDataValue(i, 2, .30f, false); Pink->SetCustomDataValue(i, 3, .58f, false); }
		}
		else PinkXf[i] = FTransform(FQuat::Identity, Pf.At, FVector::ZeroVector);
	}
	if (Pink && PinkXf.Num() > 0) Pink->BatchUpdateInstancesTransforms(0, PinkXf, true, true, true);
	// alarms and hazard lights: on for half a second, off for half
	for (FBlink& B : Blinks)
	{
		const bool bOn = FMath::Frac(Clock * B.Rate + B.Phase) < .5f;
		if (UPointLightComponent* L = B.Light.Get()) L->SetIntensity(bOn ? B.Peak : 0.f);
		if (AActor* Lamp = B.Lamp.Get()) Lamp->SetActorHiddenInGame(!bOn);
	}
	for (int32 i = 0; i < BalloonActors.Num(); ++i)
		if (AActor* B = BalloonActors[i].Get()) B->SetActorLocation(BalloonHome[i] + FVector(3.f * FMath::Sin(Clock * .9f + i * 2.1f), 2.f * FMath::Cos(Clock * .7f + i), 2.5f * FMath::Sin(Clock * 1.3f + i * 1.7f)));
}

void UDvorOutbreak::TickChases(float Dt)
{
	ADvorCharacter* P = Hero();
	UDvorHordeDirector* H = Director.Get();
	if (!P) return;
	for (FChase& C : Chases)
	{
		ADvorPedestrian* V = C.Victim.Get();
		if (!V) continue;
		if (C.State == 0)
		{
			C.Delay -= Dt;
			if (C.Delay > 0.f) continue;
			// off he goes, running for his life
			C.State = 4; C.DownT = 0.f; C.bStarted = true; ++ScenesStarted; ++VictimsSpawned;
			V->SetActorHiddenInGame(false); V->SetActorEnableCollision(true); V->SetActorTickEnabled(true);
			V->WalkSpeed = FMath::Max(100.f, C.RunSpeed * CVarOutbreakPace.GetValueOnGameThread());
			V->StartFlee();
		}
		else if (C.State == 4)
		{
			// a pedestrian may stand for a moment before the first step: the hunter appears once he really runs
			C.DownT += Dt;
			if (!V->IsWalkingAnim() && C.DownT < 2.6f) continue;
			const float Lag = -C.T;
			C.T = 0.f; C.State = 1; C.DownT = -1.f;
			const FVector Back = (C.Path[0] - C.Path[1]).GetSafeNormal2D();
			// behind where he is now (a long frame may have carried him some way already), on the line of his first stretch
			const FVector From = FVector(V->GetActorLocation().X, V->GetActorLocation().Y, C.Path[0].Z) + Back * Lag;
			if (H)
				if (ADvorEnemy* E = H->SpawnNow(C.Species, &From))
				{
					TArray<FVector> Track = C.Path;
					Track.Add(C.Path.Last() + (C.Path.Last() - C.Path[C.Path.Num() - 2]).GetSafeNormal2D() * 120.f);
					E->Drive(Track, 0, FMath::Max(100.f, C.HuntSpeed * CVarOutbreakPace.GetValueOnGameThread()), 0.f);
					E->Tags.AddUnique(GTag);
					C.Hunter = E;
				}
			UE_LOG(LogTemp, Display, TEXT("DVOR_OUTBREAK chase start victim=%s at %s hunter=%s at %s hero at %s"), *V->GetName(), *V->GetActorLocation().ToCompactString(),
				*GetNameSafe(C.Hunter.Get()), C.Hunter.IsValid() ? *C.Hunter->GetActorLocation().ToCompactString() : TEXT("-"), *P->GetActorLocation().ToCompactString());
		}
		else if (C.State == 1)
		{
			C.T += Dt;
			ADvorEnemy* E = C.Hunter.Get();
			const bool bHunterGone = !E || E->IsDown();
			const float Gap = E ? FVector::Dist2D(E->GetActorLocation(), V->GetActorLocation()) : 1e9f;
			const bool bEnd = FVector::Dist2D(V->GetActorLocation(), C.Path.Last()) < 90.f;
			// the hunter closes on him: fast while far behind, easing as it comes within reach, so the catch is a touch
			if (!bHunterGone) E->SetDriveSpeed(V->WalkSpeed + FMath::Clamp((Gap - 90.f) * 1.4f, 60.f, 300.f));
			if (!bHunterGone && (Gap < 125.f || (bEnd && Gap < 520.f) || (C.T > 16.f && Gap < 900.f)))
			{
				// caught: a hug from behind, the pink of the vaccine, down he goes
				const FVector Push = (V->GetActorLocation() - E->GetActorLocation()).GetSafeNormal2D();
				V->Knockdown(Push * 260.f + FVector(0, 0, 120.f));
				PinkBurst(V->GetActorLocation(), 1.f);
				E->StopDrive();
				E->AlertAt(P->GetActorLocation(), true);
				C.State = 2; C.DownT = 0.f; ++VictimsCaught;
				if (!C.Line.IsEmpty()) Say(C.Line);
				UE_LOG(LogTemp, Display, TEXT("DVOR_OUTBREAK caught %s at %s after %.1f s"), *V->GetName(), *V->GetActorLocation().ToCompactString(), C.T);
			}
			else if (bHunterGone)
			{
				// the hero took the hunter down first: the neighbour gets away (he stops at the end of his run and waits it out)
				if (!C.bSaved) { C.bSaved = true; ++Saved; Say(TEXT("Гражданин, вы сорвали прививку. Это будет записано.")); }
				if (bEnd || C.T > 20.f) { C.State = 3; V->WalkSpeed = 0.f; UE_LOG(LogTemp, Display, TEXT("DVOR_OUTBREAK victim %s got away"), *V->GetName()); }
			}
			else if (C.T > 22.f)
			{
				// the hunter lost him somewhere: the run is over, he stands
				C.State = 3; V->WalkSpeed = 0.f;
			}
		}
		else if (C.State == 2)
		{
			C.DownT += Dt;
			if (C.DownT > 6.5f)
			{
				// and up gets one of them where the neighbour lay
				const USceneComponent* B = V->GetBodyComp();
				FVector At = B ? B->GetComponentLocation() : V->GetActorLocation();
				At.Z = V->GetActorLocation().Z;
				PinkBurst(At, 1.5f);
				V->SetActorHiddenInGame(true); V->SetActorEnableCollision(false); V->SetActorTickEnabled(false);
				if (H)
				{
					FVector Spot = At; Spot.Z = P->GetActorLocation().Z;
					FVector Fl = At;
					if (FloorAt(Fl)) Spot.Z = Fl.Z + 92.f;
					if (ADvorEnemy* N = H->SpawnNow(TEXT("hare"), &Spot)) { N->Tags.AddUnique(GTag); ++Converted; }
				}
				C.State = 3;
				UE_LOG(LogTemp, Display, TEXT("DVOR_OUTBREAK converted at %s total=%d"), *At.ToCompactString(), Converted);
			}
		}
	}
	// the second pair comes to meet the hero half-way down the road
	if (!bSecondScene && CVarOutbreakScenes.GetValueOnGameThread() != 0 && P->GetActorLocation().X < -650.f && P->GetActorLocation().Y > -4200.f)
	{
		bSecondScene = true;
		TArray<FVector> Path;
		Path.Add(FVector(-2620, -3900, 96)); Path.Add(FVector(-2000, -3850, 96)); Path.Add(FVector(-1400, -3830, 96));
		StartChase(Path, TEXT("hare"), 400.f, .1f, TEXT("Гражданка из шестнадцатой, не бегите: вам вредно. Вот так. Умница."),
			TEXT("/Game/Dvor2007/Prologue29/SK_NeighbourB.SK_NeighbourB"), TEXT("/Game/Dvor2007/Prologue29/A_NeighbourB_Walk.A_NeighbourB_Walk"),
			TEXT("/Game/Dvor2007/Anim/Lib/human_NeighbourB/MF_Unarmed_Jog_Fwd.MF_Unarmed_Jog_Fwd"), GRunGroundNeighbour, 470.f, 600.f);
	}
}

void UDvorOutbreak::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn)
{
	Super::TickComponent(Dt, Type, Fn);
	if (!bBuilt) return;
	Clock += Dt;
	TickFires(Dt);
	TickChases(Dt);
	// the loudspeaker notices where the hero is
	const ADvorCharacter* P = Hero();
	UDvorPrologue* S = Owner.Get();
	if (!P || !S) return;
	const FVector L = P->GetActorLocation();
	CordonDist = CordonAt.IsZero() ? 1e9f : float(FVector::Dist2D(L, CordonAt));
	SaidT -= Dt;
	if (SaidT > 0.f || S->HasDialogue()) return;
	if (!bSaidCordon && CordonDist < 900.f) { bSaidCordon = true; SaidT = 8.f; Say(TEXT("Выход из двора временно закрыт на заботу. Вернитесь в объятия.")); }
	else if (!bSaidFire && Fires > 0 && FVector::Dist2D(L, FirstFire) < 800.f) { bSaidFire = true; SaidT = 8.f; Say(TEXT("Просьба не греться у автомобиля. Он казённый.")); }
	else if (!bSaidBlanket && Blankets > 0 && FVector::Dist2D(L, FirstBlanket) < 330.f) { bSaidBlanket = true; SaidT = 8.f; Say(TEXT("Отдыхающих не будить. Они проснутся добрее.")); }
}
