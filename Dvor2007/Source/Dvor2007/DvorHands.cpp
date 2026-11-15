#include "DvorHands.h"
#include "DvorMeleeKit.h"
#include "DvorMelee.h"
#include "DvorFistPose.h"
#include "DvorPropMotion.h"
#include "DvorCharacter.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "TwoBoneIK.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<float> CVarThumbOpp(TEXT("dvor.hands.thumbopp"), 1.f, TEXT("Thumb opposition scale (0 = the old side-out thumb)."));
// Stage 37c: the resting hand of a smoke can be tuned without a rebuild (read when a cigarette is taken out)
static TAutoConsoleVariable<FString> HandsSmokeHold(TEXT("dvor.smoke.hold"), TEXT(""), TEXT("Resting hand with a cigarette: x y z px py pz - the filter in camera space (cm) and where the palm faces. Empty = built in."));
static TAutoConsoleVariable<FString> HandsSmokeCurl(TEXT("dvor.smoke.curl"), TEXT(""), TEXT("Finger curls with a cigarette: index_middle ring_pinky thumb (0..1). Empty = built in."));
// Stage 37d: the lit end has to read as lit at night, or nobody can tell which way round the cigarette is held.
static TAutoConsoleVariable<float> HandsSmokeEmber(TEXT("dvor.smoke.ember"), 20.f, TEXT("Glow of the lit end of the cigarette between drags (self-illumination of the ember)."));
static TAutoConsoleVariable<float> HandsSmokeEmberDrag(TEXT("dvor.smoke.emberdrag"), 60.f, TEXT("Extra glow of the lit end at the height of a drag."));

namespace
{
	enum EAnchor { A_Hand = 0, A_Filter = 1, A_BottleMouth = 2, A_Flame = 3, A_Grip = 4 };
	// Stage 35: the view-model mouth sits just above the bottom edge of the frame (FOV 90, 16:9: the edge is at Z = -0.56 X),
	// 21 cm out (near plane 5 cm). It used to float 27 cm out in the middle of the view.
	const FVector Lips(21.f, 1.5f, -10.5f);
	const FVector MouthPuff(22.f, 1.5f, -11.5f);
	const FVector DrinkAt(13.f, 0.5f, -8.5f);    // bottle mouth at the lips: below the frame, the body rises into view
	// where the elbows hang in camera space: hand frames are derived from the forearm line so the wrist does not break
	const FVector ElbowR(6.f, 33.f, -46.f);
	// Right hand frame: thumb side (pinky -> index) = palm x fingers. Fingers are projected off the fixed axis.
	FVector ThumbSideOf(const FVector& Palm, const FVector& Fingers)
	{
		const FVector N = Palm.GetSafeNormal();
		return FVector::CrossProduct(N, (Fingers - N * (Fingers | N)).GetSafeNormal());
	}
	FVector PalmOf(const FVector& ThumbSide, const FVector& Fingers)
	{
		const FVector A = ThumbSide.GetSafeNormal();
		return FVector::CrossProduct((Fingers - A * (Fingers | A)).GetSafeNormal(), A);
	}
	const float CigFilterOut = 2.2f, CigTipOut = 6.2f; // from the finger grip point along the palm normal
	const float LighterGrip = 1.2f, BottleBodyOff = -3.0f; // fist sits 4.5 cm below the top of the body
	// smoke timeline (s)
	// stage 15: a 2 s "pack" phase is prepended (pack in the left hand, a cigarette slides out, right fingers take it)
	// and the cigarette is flicked away at the end instead of vanishing.
	const float SP = 2.0f;
	const float S_PackOut = 0.75f, S_CigSlide0 = 0.85f, S_CigSlide1 = 1.35f, S_Take0 = 1.35f, S_Take1 = 1.65f, S_PackAway = 2.25f;
	const float S_LighterOn = 1.0f + SP, S_FlameOn = 2.0f + SP, S_Lit = 2.9f + SP, S_FlameOff = 3.8f + SP, S_LighterOff = 4.4f + SP, S_EarlyOk = 4.2f + SP;
	const float S_FlickWind = 12.7f, S_Release = 12.92f, S_End = 13.8f;
	const float S_Drag[2][2] = { { 2.9f + SP, 4.2f + SP }, { 7.3f + SP, 8.6f + SP } };
	const float S_Exhale[2][2] = { { 4.6f + SP, 6.2f + SP }, { 9.0f + SP, 10.6f + SP } };
	const float PackW = 5.6f, PackD = 2.2f, PackH = 8.6f;
	const FLinearColor ExhaleTint(0.70f, 0.70f, 0.71f), SideTint(0.56f, 0.60f, 0.68f);
	// beer timeline (s)
	const float B_SipDone = 1.9f, B_End = 4.0f;   // stage 35: the effect lands with the first gulp (the bottle is at the lips from 1.5 s)
	float Smooth(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X * (3.f - 2.f * X); }
	bool In(float T, const float W[2]) { return T >= W[0] && T < W[1]; }
}

UDvorHandsComponent::UDvorHandsComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
	for (int32 s = 0; s < 2; ++s) { AnchorOff[s] = FVector::ZeroVector; HandFrameLocal[s] = FQuat::Identity; }
}

ADvorCharacter* UDvorHandsComponent::Char() const { return Cast<ADvorCharacter>(GetOwner()); }

UStaticMeshComponent* UDvorHandsComponent::MakePart(UStaticMesh* Mesh, UMaterialInterface* Mat)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner());
	C->SetStaticMesh(Mesh);
	if (Mat) C->SetMaterial(0, Mat);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetGenerateOverlapEvents(false);
	C->SetCastShadow(false);
	C->bReceivesDecals = false;
	C->SetupAttachment(this);
	C->RegisterComponent();
	C->SetVisibility(false);
	Parts.Add(C);
	return C;
}

void UDvorHandsComponent::BeginPlay()
{
	Super::BeginPlay();
 AddTickPrerequisiteActor(GetOwner());
	SipsLeft = SipsPerBottle;
	UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UStaticMesh* Cub = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	auto MI = [](const TCHAR* N) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Dvor2007/Materials/Instances/%s.%s"), N, N)); };
	UMaterialInterface* Paper = MI(TEXT("MI_Col_CigPaper"));
	UMaterialInterface* Pack = MI(TEXT("MI_Col_CigPack"));
	UMaterialInterface* Chrome = MI(TEXT("MI_Col_Chrome"));
	UMaterialInterface* Label = MI(TEXT("MI_Sign_Groc_Beer"));
	UMaterialInterface* Glass = MI(TEXT("MI_Glass_BottleNeck"));
	auto Mid = [this](UMaterialInterface* Base) -> UMaterialInstanceDynamic* { if (!Base) return nullptr; UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, this); Mids.Add(M); return M; };

	UMaterialInstanceDynamic* FilterM = Mid(Paper); if (FilterM) FilterM->SetVectorParameterValue(TEXT("Tint"), FLinearColor(0.72f, 0.42f, 0.16f));
	EmberMid = Mid(Paper);
	if (EmberMid)
	{
		// Stage 37d: the master material multiplies its EmissiveMask path by the weather collection's WindowGlow (about 0.1 in
		// the evening), so the ember never glowed. SelfIllum (base colour x SelfIllum) does not depend on it.
		// A dark coal colour: the night exposure is high, a bright base colour washes out to white under the ember's own light.
		EmberMid->SetVectorParameterValue(TEXT("Tint"), FLinearColor(0.25f, 0.065f, 0.006f));
		EmberMid->SetScalarParameterValue(TEXT("EmissiveMask"), 0.f);
	}
	FlameMid = Mid(Paper);
	if (FlameMid)
	{
		FlameMid->SetVectorParameterValue(TEXT("Tint"), FLinearColor(1.f, 0.8f, 0.4f));
		FlameMid->SetVectorParameterValue(TEXT("EmissiveColor"), FLinearColor(1.f, 0.62f, 0.22f));
		FlameMid->SetScalarParameterValue(TEXT("EmissiveMask"), 1.f);
		FlameMid->SetScalarParameterValue(TEXT("EmissiveStrength"), 22.f);
	}
	UMaterialInstanceDynamic* LighterM = Mid(Pack); if (LighterM) LighterM->SetVectorParameterValue(TEXT("Tint"), FLinearColor(0.05f, 0.16f, 0.45f));

	CigPaper = MakePart(Cyl, Paper);
	CigFilter = MakePart(Cyl, FilterM);
	if(auto* CM=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Dvor2007/Weapons/SM_Cigarette.SM_Cigarette")))DetailedCig=MakePart(CM,nullptr);
	Ember = MakePart(Sph, EmberMid);
	Lighter = MakePart(Cub, LighterM);
	LighterCap = MakePart(Cub, Chrome);
	Flame = MakePart(Sph, FlameMid);
	PackBox = MakePart(Cub, Pack);
	PackTip1 = MakePart(Cyl, FilterM);
	PackTip2 = MakePart(Cyl, FilterM);
	// the flicked butt lives in world space and is not one of the held props
	auto MakeLoose = [this](UStaticMesh* Mesh, UMaterialInterface* Mat) {
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner());
		C->SetStaticMesh(Mesh);
		if (Mat) C->SetMaterial(0, Mat);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->SetCastShadow(false);
		C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
		C->SetupAttachment(this);
		C->RegisterComponent();
		C->SetVisibility(false);
		return C;
	};
	ButtEmberMid = Mid(Paper);
	if (ButtEmberMid)
	{
		ButtEmberMid->SetVectorParameterValue(TEXT("Tint"), FLinearColor(0.25f, 0.065f, 0.006f));
		ButtEmberMid->SetScalarParameterValue(TEXT("EmissiveMask"), 0.f);
	}
	ButtPaper = MakeLoose(Cyl, Paper);
	ButtFilter = MakeLoose(Cyl, FilterM);
	ButtEmber = MakeLoose(Sph, ButtEmberMid);
	// Stage 35: brand look - a wrap texture on the body, tinted glass above it (falls back to the old generic bottle).
	BeerLabelMid = Mid(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/Props/Beer/M_DvorBeerLabel.M_DvorBeerLabel")));
	BeerGlassMid = Mid(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/Props/Beer/M_DvorBeerGlass.M_DvorBeerGlass")));
	{
		const TCHAR* Names[3] = { TEXT("Volga"), TEXT("Nine"), TEXT("Nya") };
		for (int32 i = 0; i < 3; ++i) BeerLabels[i] = LoadObject<UTexture>(nullptr, *FString::Printf(TEXT("/Game/Dvor2007/Props/Beer/T_BeerLabel_%s.T_BeerLabel_%s"), Names[i], Names[i]));
	}
	BotBody = MakePart(Cyl, BeerLabelMid ? static_cast<UMaterialInterface*>(BeerLabelMid.Get()) : Label);
	BotShoulder = MakePart(Sph, BeerGlassMid ? static_cast<UMaterialInterface*>(BeerGlassMid.Get()) : Glass);
	BotNeck = MakePart(Cyl, BeerGlassMid ? static_cast<UMaterialInterface*>(BeerGlassMid.Get()) : Glass);
	ApplyBeerLook(0);
	BotCap = MakePart(Cyl, Chrome);

	auto MakeLight = [this](float Radius) {
		UPointLightComponent* L = NewObject<UPointLightComponent>(GetOwner());
		L->SetupAttachment(this);
		L->SetIntensityUnits(ELightUnits::Lumens);
		L->SetIntensity(0.f);
		L->SetAttenuationRadius(Radius);
		L->SetCastShadows(false);
		L->SetLightColor(FLinearColor(1.f, 0.55f, 0.2f));
		L->RegisterComponent();
		L->SetVisibility(false);
		return L;
	};
	FlameLight = MakeLight(220.f);
	EmberLight = MakeLight(70.f);

	// stage 15: camera-facing smoke sprites (Kenney "Smoke Particles", CC0) instead of grey spheres; spheres stay as fallback
	UMaterialInterface* SmokeM = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/ThirdParty/Smoke/M_DvorSmokePuff.M_DvorSmokePuff"));
	UStaticMesh* PlaneM = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	for (const TCHAR* T : { TEXT("whitePuff00"), TEXT("whitePuff06"), TEXT("whitePuff12"), TEXT("whitePuff18") })
	{
		if (UTexture* Tx = LoadObject<UTexture>(nullptr, *FString::Printf(TEXT("/Game/Dvor2007/ThirdParty/Smoke/Textures/%s.%s"), T, T))) SmokeTex.Add(Tx);
	}
	bSpriteSmoke = SmokeM && PlaneM && SmokeTex.Num() > 0;
	UE_LOG(LogTemp, Display, TEXT("DVOR_HANDS smoke sprites=%d textures=%d"), bSpriteSmoke ? 1 : 0, SmokeTex.Num());
	for (int32 i = 0; i < 64; ++i)
	{
		FPuff P;
		P.C = NewObject<UStaticMeshComponent>(GetOwner());
		P.C->SetStaticMesh(bSpriteSmoke ? PlaneM : Sph);
		P.M = Mid(bSpriteSmoke ? SmokeM : Glass);
		if (P.M && bSpriteSmoke)
		{
			P.M->SetTextureParameterValue(TEXT("Tex"), SmokeTex[i % SmokeTex.Num()]);
			P.M->SetVectorParameterValue(TEXT("Tint"), ExhaleTint);
			P.M->SetScalarParameterValue(TEXT("Opacity"), 0.f);
			P.C->SetMaterial(0, P.M);
		}
		else if (P.M)
		{
			P.M->SetVectorParameterValue(TEXT("Tint"), FLinearColor(0.52f, 0.52f, 0.54f));
			P.M->SetScalarParameterValue(TEXT("Roughness"), 1.f);
			P.M->SetScalarParameterValue(TEXT("Specular"), 0.f);
			P.M->SetScalarParameterValue(TEXT("Opacity"), 0.f);
			P.C->SetMaterial(0, P.M);
		}
		P.C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		P.C->SetCastShadow(false);
		P.C->SetUsingAbsoluteLocation(true); P.C->SetUsingAbsoluteRotation(true); P.C->SetUsingAbsoluteScale(true);
		P.C->SetupAttachment(this);
		P.C->RegisterComponent();
		P.C->SetVisibility(false);
		Puffs.Add(P);
	}

	InitRig();
	BuildTimelines();
}

void UDvorHandsComponent::InitRig()
{
	// stage 30c: MetaHuman male arms (UE 5.8 MetaHuman body, helper joints merged into the main bones, own skin atlas
	// with nails/knuckle wrinkles/palm creases + sweater sleeves). Fallbacks: MakeHuman male arms (stage 15), then Manny.
	// stage 30b note: SKM_MH_Male_FP (own UV + Meshy retexture) gave no visible gain - the MakeHuman hand shape is the limit.
	USkeletalMesh* SK = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Dvor2007/ThirdParty/Hands/MetaHuman/SKM_MH_ArmsFP.SKM_MH_ArmsFP"));
	bMetaArms = SK != nullptr;
	if (!SK) SK = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Dvor2007/ThirdParty/Hands/MH_Male/SKM_MH_Male.SKM_MH_Male"));
	bMaleArms = SK != nullptr;
	if (!SK) SK = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	if (!SK) { UE_LOG(LogTemp, Warning, TEXT("DVOR_HANDS no arms mesh")); return; }
	UE_LOG(LogTemp, Display, TEXT("DVOR_HANDS arms=%s meta=%d"), *SK->GetName(), bMetaArms ? 1 : 0);
	Arms = NewObject<UPoseableMeshComponent>(GetOwner());
	Arms->SetupAttachment(this);
	Arms->SetSkinnedAssetAndUpdate(SK);
	Arms->SetCastShadow(false);
	Arms->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Arms->bReceivesDecals = false;
	Arms->SetBoundsScale(4.f);
	Arms->RegisterComponent();
	for (int32 m = 0; m < Arms->GetNumMaterials() && !bMaleArms; ++m)
	{
		if (UMaterialInstanceDynamic* D = Arms->CreateDynamicMaterialInstance(m))
		{
			D->SetVectorParameterValue(TEXT("Paint Tint"), FLinearColor(0.035f, 0.032f, 0.03f));
			Mids.Add(D);
		}
	}
	if (bMetaArms)
		if (UMaterialInstanceDynamic* D = Arms->CreateDynamicMaterialInstance(0))
		{
			D->SetVectorParameterValue(TEXT("SkinTint"), FLinearColor(.84f, .74f, .69f));   // stage 36: a living, slightly tanned tone
			Mids.Add(D);
		}
	const FReferenceSkeleton& RS = SK->GetRefSkeleton();
	const int32 N = RS.GetNum();
	RefLocal = RS.GetRefBonePose();
	Parent.SetNum(N);
	for (int32 i = 0; i < N; ++i) Parent[i] = RS.GetParentIndex(i);
	auto B = [&](const TCHAR* Name) { return RS.FindBoneIndex(FName(Name)); };

	TArray<FTransform> CS; CS.SetNum(N);
	for (int32 i = 0; i < N; ++i) CS[i] = Parent[i] >= 0 ? RefLocal[i] * CS[Parent[i]] : RefLocal[i];
	const int32 Head = B(TEXT("head")), HandR = B(TEXT("hand_r"));
	if (Head < 0 || HandR < 0) { UE_LOG(LogTemp, Warning, TEXT("DVOR_HANDS missing bones")); return; }
	// Manny faces +Y in mesh space; pick yaw so that hand_r ends on camera +Y.
	const FVector HeadP = CS[Head].GetLocation();
	const bool bFacesPlusY = CS[HandR].GetLocation().X < HeadP.X;
	const FRotator MeshRot(0.f, bFacesPlusY ? -90.f : 90.f, 0.f);
	const FVector Eye = HeadP + FVector(0.f, bFacesPlusY ? 9.f : -9.f, 9.f);
	MeshRel = FTransform(MeshRot, -MeshRot.RotateVector(Eye) + FVector(4.f, 0.f, 0.f)); // shoulders ~8 cm behind the eye
	RefCam.SetNum(N);
	for (int32 i = 0; i < N; ++i) RefCam[i] = CS[i] * MeshRel;
	Arms->SetRelativeTransform(MeshRel);

	for (const TCHAR* H : { TEXT("neck_01"), TEXT("thigh_l"), TEXT("thigh_r") }) { const int32 I = B(H); if (I >= 0) Hide.Add(I); }
	for (int32 s = 0; s < 2; ++s)
	{
		const TCHAR* Sx = s == 0 ? TEXT("_r") : TEXT("_l");
		auto BS = [&](const TCHAR* Base) { return B(*(FString(Base) + Sx)); };
		BClav[s] = BS(TEXT("clavicle")); BUpper[s] = BS(TEXT("upperarm")); BLower[s] = BS(TEXT("lowerarm")); BHand[s] = BS(TEXT("hand"));
		BIdx1[s] = BS(TEXT("index_01")); BIdx2[s] = BS(TEXT("index_02")); BIdx3[s] = BS(TEXT("index_03"));
		BMid1[s] = BS(TEXT("middle_01")); BMid2[s] = BS(TEXT("middle_02")); BMid3[s] = BS(TEXT("middle_03"));
		BPinky1[s] = BS(TEXT("pinky_01")); BPinky2[s] = BS(TEXT("pinky_02")); BRing2[s] = BS(TEXT("ring_02")); BThumb3[s] = BS(TEXT("thumb_03"));
		const int32 Need[] = { BClav[s], BUpper[s], BLower[s], BHand[s], BIdx1[s], BIdx2[s], BIdx3[s], BMid1[s], BMid2[s], BMid3[s], BPinky1[s], BPinky2[s], BRing2[s], BThumb3[s] };
		for (int32 I : Need) if (I < 0) { UE_LOG(LogTemp, Warning, TEXT("DVOR_HANDS missing arm bone side %d"), s); return; }
		auto P = [&](int32 I) { return RefCam[I].GetLocation(); };
		const FVector Fdir = (P(BMid1[s]) - P(BHand[s])).GetSafeNormal();
		const FVector Across = (P(BIdx1[s]) - P(BPinky1[s])).GetSafeNormal();
		FVector Nrm = FVector::CrossProduct(Fdir, Across).GetSafeNormal();
		const float Score = ((P(BIdx3[s]) - P(BIdx1[s])) | Nrm) + ((P(BMid3[s]) - P(BMid1[s])) | Nrm);
		if (Score < 0.f) Nrm = -Nrm;
		const FTransform& HandRef = RefCam[BHand[s]];
		PalmLocal[s] = HandRef.InverseTransformVectorNoScale(Nrm);
		ThumbSideLocal[s] = HandRef.InverseTransformVectorNoScale(Across);
		HandFrameLocal[s] = FRotationMatrix::MakeFromZX(PalmLocal[s], ThumbSideLocal[s]).ToQuat();
		ShoulderCam[s] = P(BUpper[s]);
		ArmLen[s] = float(FVector::Dist(P(BUpper[s]), P(BLower[s])) + FVector::Dist(P(BLower[s]), P(BHand[s])));
		UE_LOG(LogTemp, Display, TEXT("DVOR_HANDS side=%d shoulder=%s hand=%s palmScore=%.2f palmCam=%s"), s, *ShoulderCam[s].ToString(), *P(BHand[s]).ToString(), Score, *Nrm.ToString());
		// finger curl axes
		struct FDef { const TCHAR* Name; float Deg; int32 Group; };
		const FDef Defs[] = {
			{ TEXT("index_01"), 70, 0 }, { TEXT("index_02"), 85, 0 }, { TEXT("index_03"), 55, 0 },
			{ TEXT("middle_01"), 70, 0 }, { TEXT("middle_02"), 85, 0 }, { TEXT("middle_03"), 55, 0 },
			{ TEXT("ring_01"), 72, 1 }, { TEXT("ring_02"), 88, 1 }, { TEXT("ring_03"), 55, 1 },
			{ TEXT("pinky_01"), 75, 1 }, { TEXT("pinky_02"), 88, 1 }, { TEXT("pinky_03"), 55, 1 },
			{ TEXT("thumb_01"), 20, 2 }, { TEXT("thumb_02"), 44, 2 }, { TEXT("thumb_03"), 50, 2 } };
		for (const FDef& D : Defs)
		{
			const int32 I = BS(D.Name); if (I < 0) continue;
			int32 Child = -1;
			{	// next joint of the same finger by name (index_01 -> index_02); rigs with helper joints list other children first
				const FString Nm(D.Name); const int32 Num = FCString::Atoi(*Nm.Right(1));
				if (Num > 0 && Num < 3) Child = BS(*(Nm.LeftChop(1) + FString::FromInt(Num + 1)));
			}
			if (Child < 0 && FString(D.Name).Right(1) != TEXT("3")) for (int32 c = I + 1; c < N; ++c) if (Parent[c] == I) { Child = c; break; }
			const FVector Dir = Child >= 0 ? (P(Child) - P(I)).GetSafeNormal() : (P(I) - P(Parent[I])).GetSafeNormal();
			FVector Ax = FVector::CrossProduct(Dir, Nrm).GetSafeNormal();
			if (Ax.IsNearlyZero()) continue;
			FVector AL = RefCam[I].InverseTransformVectorNoScale(Ax);
			const FVector DL = RefCam[I].InverseTransformVectorNoScale(Dir), NL = RefCam[I].InverseTransformVectorNoScale(Nrm);
			if ((FQuat(AL, 0.3f).RotateVector(DL) | NL) < (DL | NL)) AL = -AL;
			// Natural cascade: the index stays a bit straighter, the pinky curls the most; each finger drifts on its own phase.
			const FString FN(D.Name);
			const float Mul = FN.StartsWith(TEXT("index")) ? 0.9f : FN.StartsWith(TEXT("middle")) ? 1.0f : FN.StartsWith(TEXT("ring")) ? 1.05f : FN.StartsWith(TEXT("pinky")) ? 1.1f : 1.0f;
			const float Om = FN.StartsWith(TEXT("index")) ? 19.f : FN.StartsWith(TEXT("middle")) ? 17.f : FN.StartsWith(TEXT("ring")) ? 15.5f : FN.StartsWith(TEXT("pinky")) ? 14.f : 16.f;
			Fingers[s].Add({ I, D.Deg, D.Group, AL, Mul, float(Fingers[s].Num()) * 1.37f + s * 0.6f, Om });
			if (D.Group != 2)
			{
				// phalanx lengths for the wrap: the segment before this joint and the one it moves
				const int32 Num = FCString::Atoi(*FN.Right(1));
				const int32 Prev = Num > 1 ? BS(*(FN.LeftChop(1) + FString::FromInt(Num - 1))) : -1;
				FFinger& Fg = Fingers[s].Last();
				Fg.LenThis = Child >= 0 ? float(FVector::Dist(P(Child), P(I))) : 2.3f;
				Fg.LenPrev = Prev >= 0 ? float(FVector::Dist(P(I), P(Prev))) : 4.2f;   // first joint: the palm touches the handle ~2 cm behind it
			}
			if (FN == TEXT("thumb_01"))
			{
				// Stage 36 opposition: the thumb swings around the line of the hand in front of the palm (to wrap a handle / a fist)
				FVector Oa = RefCam[I].InverseTransformVectorNoScale(Fdir);
				if ((FQuat(Oa, 0.3f).RotateVector(DL) | NL) < (DL | NL)) Oa = -Oa;
				Fingers[s].Last().OppAxisLocal = Oa;
			}
		}
	}
	TwistFrac.Init(-1.f, N);
	for (int32 s = 0; s < 2; ++s)
	{
		const FVector HandL = RefLocal[BHand[s]].GetLocation();
		for (int32 c = 0; c < N; ++c)
		{
			if (Parent[c] != BLower[s] || c == BHand[s] || !RS.GetBoneName(c).ToString().Contains(TEXT("twist"))) continue;
			TwistFrac[c] = FMath::Clamp((RefLocal[c].GetLocation() | HandL) / FMath::Max(1e-4f, HandL.SizeSquared()), 0.15f, 0.95f);
		}
	}
	CamPose = RefCam;
	bRig = true;
	CalibrateBottle();
	Arms->SetVisibility(false);
}

UDvorHandsComponent::FPose UDvorHandsComponent::MakePose(const FVector& Pos, FVector ThumbSide, FVector Palm, float IM, float RP, float T, uint8 Auto) const
{
	FPose P; P.Pos = Pos;
	P.Rot = (Auto == 1 ? FRotationMatrix::MakeFromXZ(ThumbSide.GetSafeNormal(), Palm.GetSafeNormal()) : FRotationMatrix::MakeFromZX(Palm.GetSafeNormal(), ThumbSide.GetSafeNormal())).ToQuat();
	P.CurlIM = IM; P.CurlRP = RP; P.CurlT = T; P.Auto = Auto;
	return P;
}

UDvorHandsComponent::FPose UDvorHandsComponent::MakeGrip(const FVector& Pos, const FVector& Handle, float Radius, float ObliqueDeg, float ThumbCurl) const
{
	// Pos = a point on the handle axis in the middle of the fist; the palm comes from the forearm when the frame is solved
	FPose P = MakePose(Pos, Handle, FVector(0, -1, 0), .9f, .95f, ThumbCurl, 1);
	P.Wrap = Radius; P.WrapW = 1.f; P.Oblique = ObliqueDeg;
	return P;
}

void UDvorHandsComponent::BuildTimelines()
{
	// Stage 37c: the two fingers that do not hold the cigarette are only half curled and the thumb is loose (a relaxed hand, not a fist)
	float cIM = 0.18f, cRP = 0.5f, cT = 0.3f;   // cigarette between index/middle
	{ TArray<FString> Num; if (HandsSmokeCurl.GetValueOnGameThread().ParseIntoArray(Num, TEXT(" "), true) == 3) { cIM = FCString::Atof(*Num[0]); cRP = FCString::Atof(*Num[1]); cT = FCString::Atof(*Num[2]); } }
	const float fIM = 0.80f, fRP = 0.85f, fT = 0.60f;   // fist (lighter)
	const float bIM = BotCurl, bRP = BotCurl, bT = 0.45f;   // calibrated in CalibrateBottle()   // bottle grip
	const FPose RLow = MakePose(FVector(24, 24, -66), FVector(0, -0.3f, 1), FVector(-0.3f, -1, 0), cIM, cRP, cT);
	// Stage 35. At rest the hand hangs relaxed at the lower right, palm down: the lit end points up, ember and smoke in view.
	// Stage 37c: between drags the hand stays in the picture - further out and higher, the forearm rising from the lower right
	// corner (it hung at the very bottom edge of the frame, where only the knuckles showed: "a fist with a cigarette").
	FVector HoldPos(41, 16, -8), HoldPalm(-0.30f, -0.30f, -0.90f);   // lit end up and a little toward the middle of the view
	{ TArray<FString> Num; if (HandsSmokeHold.GetValueOnGameThread().ParseIntoArray(Num, TEXT(" "), true) == 6) {
		HoldPos = FVector(FCString::Atof(*Num[0]), FCString::Atof(*Num[1]), FCString::Atof(*Num[2])); HoldPalm = FVector(FCString::Atof(*Num[3]), FCString::Atof(*Num[4]), FCString::Atof(*Num[5])); } }
	const FPose RHold = MakePose(HoldPos, ThumbSideOf(HoldPalm, HoldPos - ElbowR), HoldPalm, cIM, cRP, cT, bMetaArms ? 2 : 0);
	// At the lips: palm to the face, the fingers continue the forearm, the cigarette points forward and a little up.
	const FVector MouthPalm(-.97f, .10f, -.20f);
	const FPose RMouth = MakePose(Lips, ThumbSideOf(MouthPalm, Lips - ElbowR), MouthPalm, cIM, cRP, cT, bMetaArms ? 2 : 0);
	const FVector Tip = Lips - MouthPalm.GetSafeNormal() * (CigFilterOut + CigTipOut);
	LowL = MakePose(FVector(22, -24, -64), FVector(0, 0, 1), FVector(0.2f, 1, 0), fIM, fRP, fT);
	// Stage 35: the lighter comes in from the lower left, leaning toward the cigarette, so the flame and the fist stay in view
	// beside the right hand (upright under the tip it was hidden behind the fingers).
	const FVector LUp(-0.10f, 0.55f, 0.83f), LPalm(0.29f, 0.81f, -0.50f);
	const FVector FlameAt = Tip + FVector(0.5f, -0.9f, -0.7f);
	const FPose LNear = MakePose(FlameAt + FVector(1.5f, -6.f, -6.f), LUp, LPalm, fIM, fRP, fT);
	const FPose LLight = MakePose(FlameAt, LUp, LPalm, fIM, fRP, fT);
	// pack phase: the left fist holds the pack upright in front of the chest (anchor = point 6 cm above the grip, i.e. just above the pack top)
	const FVector PUp = FVector(0.15f, 0.25f, 1.f).GetSafeNormal();
	const FPose LPack = MakePose(FVector(32, -2, -10), PUp, FVector(0.25f, 1, 0.1f), 0.45f, 0.5f, 0.30f);
	const FPose LPush = MakePose(FVector(32, -2, -9), PUp, FVector(0.25f, 1, 0.1f), 0.45f, 0.5f, 0.10f);   // thumb pushes the cigarette up
	const FVector FilterOut = LPack.Pos + PUp * 1.8f;
	const FPose RReach = MakePose(FilterOut + FVector(-2, 6, 4), FVector(0.15f, -0.35f, 1), FVector(-0.55f, -0.83f, 0.1f), 0.02f, 0.55f, 0.15f);
	const FPose RTake = MakePose(FilterOut, FVector(0.15f, -0.35f, 1), FVector(-0.55f, -0.83f, 0.1f), cIM, cRP, cT);
	const FPose RWind = MakePose(FVector(29, 14, -15), FVector(0.1f, -0.4f, 1), FVector(-0.4f, -0.9f, 0.1f), cIM, cRP, 0.75f);
	const FPose RFlick = MakePose(FVector(42, 19, -12), FVector(0.2f, -0.3f, 1), FVector(-0.3f, -0.95f, 0), 0.f, 0.45f, 0.15f);
	SmokeR = { {0.f, RLow}, {0.6f, RLow}, {1.15f, RReach}, {S_Take0, RTake}, {1.75f, RTake}, {0.9f + SP, RHold}, {1.6f + SP, RMouth}, {4.2f + SP, RMouth}, {5.0f + SP, RHold}, {6.6f + SP, RHold},
		{7.3f + SP, RMouth}, {8.6f + SP, RMouth}, {9.4f + SP, RHold}, {12.4f, RHold}, {S_FlickWind, RWind}, {S_Release + 0.08f, RFlick}, {S_End, RLow} };
	SmokeL = { {0.f, LowL}, {S_PackOut, LPack}, {1.0f, LPack}, {1.2f, LPush}, {1.6f, LPack}, {S_PackAway, LowL}, {1.2f + SP, LowL}, {2.0f + SP, LNear}, {2.4f + SP, LLight}, {3.7f + SP, LLight}, {S_LighterOff, LowL} };
	LowR = RLow;
	// Stage 35: the pose position is the bottle mouth, the axis runs base -> mouth; the palm follows the forearm.
	auto BeerPose = [&](const FVector& MouthPos, const FVector& Axis)
	{
		const FVector A = Axis.GetSafeNormal();
		const FVector Fist = MouthPos - A * (BottleBodyOff + 18.2f);
		return MakePose(MouthPos, A, PalmOf(A, Fist - ElbowR), bIM, bRP, bT, bMetaArms ? 1 : 0);
	};
	const FPose BLow = BeerPose(FVector(26, 22, -46), FVector(0.1f, 0, 1));
	const FPose BHold = BeerPose(FVector(36, 15, -8), FVector(0.05f, -0.1f, 1));
	// Drinking: the bottle lies 20-28 deg below the view axis, neck to the lips; the head tilt (HeadTilt) adds the rest.
	const FPose BDrink = BeerPose(DrinkAt, FVector(-0.94f, 0, -0.34f));
	const FPose BDrink2 = BeerPose(DrinkAt, FVector(-0.88f, 0, -0.47f));
	BeerR = { {0.f, BLow}, {0.8f, BHold}, {1.5f, BDrink}, {2.6f, BDrink2}, {3.2f, BHold}, {B_End, BLow} };
	BeerL = { {0.f, LowL}, {B_End, LowL} };
}

UDvorHandsComponent::FPose UDvorHandsComponent::Blend(const FPose& A, const FPose& B, float W)
{
	FPose P;
	P.Pos = FMath::Lerp(A.Pos, B.Pos, W);
	P.Rot = FQuat::Slerp(A.Rot, B.Rot, W).GetNormalized();
	P.CurlIM = FMath::Lerp(A.CurlIM, B.CurlIM, W); P.CurlRP = FMath::Lerp(A.CurlRP, B.CurlRP, W); P.CurlT = FMath::Lerp(A.CurlT, B.CurlT, W);
	P.Auto = W > .5f ? B.Auto : A.Auto;
	P.WrapW = FMath::Lerp(A.WrapW, B.WrapW, W);
	P.Wrap = (A.WrapW > 0.f && B.WrapW > 0.f) ? FMath::Lerp(A.Wrap, B.Wrap, W) : (B.WrapW > 0.f ? B.Wrap : A.Wrap);
	P.Oblique = W > .5f ? B.Oblique : A.Oblique;
	return P;
}

UDvorHandsComponent::FPose UDvorHandsComponent::Sample(const TArray<FKey>& K, float T) const
{
	if (K.Num() == 0) return FPose();
	if (T <= K[0].T) return K[0].P;
	for (int32 i = 0; i + 1 < K.Num(); ++i)
	{
		if (T < K[i + 1].T) {
            const float U=(T-K[i].T)/FMath::Max(.001f,K[i+1].T-K[i].T);
            FPose P=Blend(K[i].P,K[i+1].P,Smooth(U));
            // A small elbow-led arc; exact cigarette/lighter contact poses stay unchanged.
            if(FVector::Dist(K[i].P.Pos,K[i+1].P.Pos)>10)P.Pos+=FVector(0,1.2f,2.8f)*FMath::Square(FMath::Sin(PI*U));
            return P;
        }
	}
	return K.Last().P;
}

void UDvorHandsComponent::FK(const TArray<FTransform>& Loc, TArray<FTransform>& Out) const
{
	Out.SetNum(Loc.Num());
	for (int32 i = 0; i < Loc.Num(); ++i) Out[i] = Parent[i] >= 0 ? Loc[i] * Out[Parent[i]] : Loc[i] * MeshRel;
}

void UDvorHandsComponent::PlaceArm(bool bRight, const FVector& HandPos, const FQuat& HandRot, const FPose& P, TArray<FTransform>& Loc)
{
	const int32 s = bRight ? 0 : 1;
	FTransform Root = CamPose[BUpper[s]], Joint = CamPose[BLower[s]], End = CamPose[BHand[s]];
	const FVector Sh = Root.GetLocation();
	const FVector RestPole(6.f, bRight ? 30.f : -30.f, -38.f);
	const FVector FloorPole(-18.f, bRight ? 25.f : -25.f, -6.f);
	const FVector Pole = (Sh + HandPos) * 0.5f + (bStoryPose ? FMath::Lerp(RestPole, FloorPole, StoryLean) : RestPole);
	AnimationCore::SolveTwoBoneIK(Root, Joint, End, Pole, HandPos, false, 1.0, 1.0);
	End.SetRotation(HandRot);
	Loc[BUpper[s]] = Root.GetRelativeTransform(CamPose[BClav[s]]);
	Loc[BLower[s]] = Joint.GetRelativeTransform(Root);
	Loc[BHand[s]] = End.GetRelativeTransform(Joint);
	// forearm twist: give the twist bones part of the hand roll around the forearm axis (less candy-wrapping)
	{
		const FVector Ax = Loc[BHand[s]].GetLocation().GetSafeNormal();
		const FQuat Delta = Loc[BHand[s]].GetRotation() * RefLocal[BHand[s]].GetRotation().Inverse();
		FQuat Swing, Twist; Delta.ToSwingTwist(Ax, Swing, Twist);
		for (int32 c = BLower[s] + 1; c < Loc.Num(); ++c)
		{
			if (Parent[c] == BLower[s] && c != BHand[s]) Loc[c].SetRotation(FQuat::Slerp(FQuat::Identity, Twist, TwistFrac.IsValidIndex(c) && TwistFrac[c] >= 0.f ? TwistFrac[c] : 0.5f) * RefLocal[c].GetRotation());
		}
	}
	const float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	const bool FreeFist = IsFreeFist(bRight);
	for (int32 i = 0; i < Fingers[s].Num(); ++i)
	{
		const FFinger& F = Fingers[s][i];
		// curl from the finger's spring (SolveFrame), falling back to the pose value before the first solve
		const float C = FCurl[s].IsValidIndex(i) ? FCurl[s][i] : (F.Group == 0 ? P.CurlIM : (F.Group == 1 ? P.CurlRP : P.CurlT));
		// Relaxed hands are never perfectly still: a slow per-finger drift, smaller when the hand grips.
		const float Relax = 1.f - FMath::Clamp(C, 0.f, 1.f);
		const float Live = (0.012f + 0.03f * Relax) * FMath::Sin(Now * (0.9f + 0.13f * F.Group) + F.Phase);
		const float Cc = FMath::Clamp(C * (F.Group == 2 ? 1.f : F.Mul) + Live, -0.05f, 1.3f);
		FQuat Fq = RefLocal[F.Bone].GetRotation() * FQuat(F.AxisLocal, FMath::DegreesToRadians(F.MaxDeg * Cc));
		if (bMetaArms && !F.OppAxisLocal.IsNearlyZero())
			Fq = Fq * FQuat(F.OppAxisLocal, FMath::DegreesToRadians(50.f * FMath::Clamp(C, 0.f, 1.f) * CVarThumbOpp.GetValueOnGameThread()));
		Loc[F.Bone].SetRotation(Fq);
	}
	if (FreeFist && !bMetaArms)
	{
		// Use an authored closed fist (captured on the MakeHuman bone frames); procedural bottle/smoking curls remain independent.
		for (const auto& F : DvorFistBones) { if (F.Name[FCString::Strlen(F.Name) - 1] != (bRight ? TEXT('r') : TEXT('l'))) continue; const int32 Index = Arms->GetBoneIndex(F.Name); if (Index >= 0) Loc[Index].SetRotation(FQuat::Slerp(Loc[Index].GetRotation(), F.Rotation, CombatPoseWeight)); }
	}
}

bool UDvorHandsComponent::IsFreeFist(bool bRight) const
{
	// The closed fist is for the free guard hand only: a hand holding the chair leg / knife wraps the handle
	// with the procedural curls instead of digging the fingers into the palm.
	const ADvorCharacter* KitOwner = Cast<ADvorCharacter>(GetOwner());
	const bool KitGrip = bRight && KitOwner && KitOwner->MeleeKit && KitOwner->MeleeKit->IsArmed();
	return Act == 0 && !bStoryPose && !bWeaponPose && CombatPoseWeight > .01f && !KitGrip;
}

float UDvorHandsComponent::SwayWeight(const FPose& R) const
{
	// Contacts fixed to the face (cigarette filter on the lips, bottle mouth) and hands glued to the melee kit grip do not trail.
	if (bKitGripFrame) return 0.f;
	float W = 1.f;
	if (Act == 1) W = FMath::Clamp((FVector::Dist(R.Pos, Lips) - 6.f) / 12.f, 0.f, 1.f);
	else if (Act == 2) W = FMath::Clamp((FVector::Dist(R.Pos, DrinkAt) - 6.f) / 12.f, 0.f, 1.f);
	return bStoryPose ? W * 0.5f : W;
}

void UDvorHandsComponent::UpdateSway(float Dt)
{
	const FQuat Q = GetComponentQuat();
	FVector Target(0.f, 0.f, 0.16f * FMath::Sin(Clock * 1.7f));   // slow breathing
	if (bHavePrevCam && Dt > 1e-4f)
	{
		// where the current view direction lies in the previous camera frame: +Y turned right, +Z turned up
		const FVector F = PrevCamQ.UnrotateVector(Q.GetForwardVector());
		const float YawRate = FMath::Atan2(F.Y, F.X) / Dt, PitchRate = FMath::Atan2(F.Z, F.X) / Dt;
		Target += FVector(0.f, -YawRate * 0.55f, -PitchRate * 0.45f).GetClampedToMaxSize(2.6f);
	}
	PrevCamQ = Q; bHavePrevCam = true;
	const float Om = 11.f, H = FMath::Min(Dt, 1.f / 30.f);
	SwayVel += (Om * Om * (Target - SwayOff) - 2.f * Om * SwayVel) * H;
	SwayOff += SwayVel * H;
}

FVector UDvorHandsComponent::AnchorPoint(bool bRight, int32 Anchor, const TArray<FTransform>& Cam) const
{
	const int32 s = bRight ? 0 : 1;
	auto P = [&](int32 I) { return Cam[I].GetLocation(); };
	const FQuat HR = Cam[BHand[s]].GetRotation();
	const FVector N = HR.RotateVector(PalmLocal[s]).GetSafeNormal();
	const FVector Up = HR.RotateVector(ThumbSideLocal[s]).GetSafeNormal();
	switch (Anchor)
	{
	case A_Filter:
	{
		const FVector G = FMath::Lerp((P(BIdx2[s]) + P(BMid2[s])) * 0.5f, (P(BIdx3[s]) + P(BMid3[s])) * 0.5f, 0.3f);
		return G + N * CigFilterOut;
	}
	case A_BottleMouth:
	{
		const FVector F = ((P(BIdx1[s]) + P(BPinky1[s])) * 0.5f + (P(BIdx2[s]) + P(BPinky2[s])) * 0.5f) * 0.5f + N * BotGrip;
		return F + Up * (BottleBodyOff + 18.2f);
	}
	case A_Flame:
	{
		const FVector F = ((P(BIdx1[s]) + P(BPinky1[s])) * 0.5f + (P(BIdx2[s]) + P(BPinky2[s])) * 0.5f) * 0.5f + N * LighterGrip;
		return F + Up * 6.0f;
	}
	case A_Grip:
	{
		// the axis of a handle in the closed fist: it touches the middle of the first phalanges from the palm side
		const FVector Mid = ((P(BIdx1[s]) + P(BPinky1[s])) * 0.5f + (P(BIdx2[s]) + P(BPinky2[s])) * 0.5f) * 0.5f;
		const FVector D1 = ((P(BIdx2[s]) - P(BIdx1[s])).GetSafeNormal() + (P(BPinky2[s]) - P(BPinky1[s])).GetSafeNormal()).GetSafeNormal();
		const FVector Np = (s == 0 ? FVector::CrossProduct(D1, Up) : FVector::CrossProduct(Up, D1)).GetSafeNormal();
		return Mid + Np * GripRho[s];
	}
	default: return P(BHand[s]);
	}
}

float UDvorHandsComponent::WristBend(bool bRight) const
{
	const int32 s = bRight ? 0 : 1;
	if (!bRig) return 0.f;
	const FVector Fore = (CamPose[BHand[s]].GetLocation() - CamPose[BLower[s]].GetLocation()).GetSafeNormal();
	const FVector Fing = (CamPose[BMid1[s]].GetLocation() - CamPose[BHand[s]].GetLocation()).GetSafeNormal();
	return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(Fore | Fing), -1.f, 1.f)));
}

void UDvorHandsComponent::SolveFrame(const FPose& R, const FPose& L, int32 AnchorR, int32 AnchorL)
{
	if (!bRig) return;
	TArray<FTransform> Base = RefLocal;
	for (int32 I : Hide) Base[I].SetScale3D(FVector(0.001f));
	// A floor pickup leans the shoulders forward; extending only the forearms cannot reach the ground.
	if (bStoryPose)
	{
		for (int32 S = 0; S < 2; ++S)
		{
			const int32 I = BClav[S];
			// Imported rigs may carry a scale on the root. Convert centimetres
			// to the parent's local units before changing a local bone offset.
			Base[I].AddToTranslation(RefCam[Parent[I]].InverseTransformVector(FVector(12, 0, 14) * StoryLean));
		}
	}
	// overlapping motion: trail camera turns, breathe, and let each finger settle on its spring
	const float SW = SwayWeight(R);
	FPose R2 = R, L2 = L;
	R2.Pos += SwayOff * SW; L2.Pos += SwayOff * SW;
	const bool bSnap = LastSolveClock < 0.f || Clock - LastSolveClock > 0.25f;   // arms were hidden: start settled
	LastSolveClock = Clock;
	const float H = FMath::Min(TickDt, 1.f / 30.f);
	for (int32 s = 0; s < 2; ++s)
	{
		const FPose& P = s == 0 ? R2 : L2;
		const bool Fist = bMetaArms && IsFreeFist(s == 0);
		FCurl[s].SetNum(Fingers[s].Num()); FCurlV[s].SetNum(Fingers[s].Num());
		for (int32 i = 0; i < Fingers[s].Num(); ++i)
		{
			const FFinger& F = Fingers[s][i];
			float T = F.Group == 0 ? P.CurlIM : (F.Group == 1 ? P.CurlRP : P.CurlT);
			if (P.WrapW > 0.f && F.Group != 2 && F.LenThis > 0.f)
			{
				// every phalanx tangent to the handle (radius + half a finger): the joint turns by the two half-segments it joins
				const float Rho = P.Wrap + .8f;
				const float Deg = FMath::RadiansToDegrees(FMath::Atan(F.LenPrev * .5f / Rho) + FMath::Atan(F.LenThis * .5f / Rho));
				T = FMath::Lerp(T, Deg / FMath::Max(1.f, F.MaxDeg * F.Mul), P.WrapW);
			}
			// MetaHuman arms: the authored fist (DvorFistPose.h) was captured on the MakeHuman bone frames, so their guard fist is procedural.
			if (Fist && F.Group != 2) T = FMath::Lerp(T, F.Group == 0 ? 1.15f : 1.22f, CombatPoseWeight);
			if (bSnap) { FCurl[s][i] = T; FCurlV[s][i] = 0.f; continue; }
			FCurlV[s][i] += (F.Om * F.Om * (T - FCurl[s][i]) - 2.f * 0.78f * F.Om * FCurlV[s][i]) * H;
			FCurl[s][i] += FCurlV[s][i] * H;
		}
	}
	const FPose* Poses[2] = { &R2, &L2 };
	const int32 Anch[2] = { AnchorR, AnchorL };
	FQuat HRot[2]; FVector HPos[2];
	for (int32 s = 0; s < 2; ++s)
	{
		HRot[s] = Poses[s]->Rot * HandFrameLocal[s].Inverse();
		HPos[s] = Poses[s]->Pos - HRot[s].RotateVector(AnchorOff[s]);
	}
	TArray<FTransform> Loc;
	const int32 Passes = (R2.Auto || L2.Auto) ? 5 : 3;
	GripRho[0] = R2.Wrap + .8f; GripRho[1] = L2.Wrap + .8f;
	for (int32 Pass = 0; Pass < Passes; ++Pass)
	{
		Loc = Base;
		FK(Loc, CamPose);
		PlaceArm(true, HPos[0], HRot[0], R2, Loc);
		PlaceArm(false, HPos[1], HRot[1], L2, Loc);
		FK(Loc, CamPose);
		for (int32 s = 0; s < 2; ++s)
		{
			const FVector Hand = CamPose[BHand[s]].GetLocation();
			const FVector A = AnchorPoint(s == 0, Anch[s], CamPose);
			AnchorOff[s] = HRot[s].Inverse().RotateVector(A - Hand);
			if (Pass >= Passes - 1) continue;
			if (Poses[s]->Auto)
			{
				// Stage 36: the fingers leave the wrist along the real forearm of the arm just solved (no broken wrist)
				const FVector Fo = (Hand - CamPose[BLower[s]].GetLocation()).GetSafeNormal();
				FVector Ts = Poses[s]->Rot.GetAxisX(), Pm = Poses[s]->Rot.GetAxisZ();
				if (Poses[s]->Auto == 1)
				{
					// Ts holds the handle axis H. The palm plane contains H and the forearm; in it the fingers lie Oblique degrees
					// off the perpendicular of H toward its tip (hammer ~20, sabre ~50), on the forearm's side.
					const FVector Hax = Ts;
					const FVector Pp = (Fo - Hax * (Fo | Hax)).GetSafeNormal();
					if (!Pp.IsNearlyZero())
					{
						float Sn, Cs; FMath::SinCos(&Sn, &Cs, FMath::DegreesToRadians(Poses[s]->Oblique));
						FVector Fd = Pp * Cs + Hax * Sn;
						Ts = Hax * Cs - Pp * Sn;
						// a swing may carry the handle to where no wrist could follow: the fist then slips round the handle rather
						// than fold back on the forearm (bend held under ~75 deg)
						const float Cb = float(Fd | Fo);
						if (Cb < .26f) { Fd = (Fd + Fo * (.26f - Cb) * 1.7f).GetSafeNormal(); Ts = (Ts - Fd * (Ts | Fd)).GetSafeNormal(); }
						Pm = s == 0 ? FVector::CrossProduct(Fd, Ts) : FVector::CrossProduct(Ts, Fd);
					}
				}
				else
				{
					const FVector Fp = (Fo - Pm * (Fo | Pm)).GetSafeNormal();
					if (!Fp.IsNearlyZero()) Ts = s == 0 ? FVector::CrossProduct(Pm, Fp) : FVector::CrossProduct(Fp, Pm);
				}
				HRot[s] = FRotationMatrix::MakeFromZX(Pm, Ts).ToQuat() * HandFrameLocal[s].Inverse();
				HPos[s] = Poses[s]->Pos - HRot[s].RotateVector(AnchorOff[s]);
			}
			else HPos[s] += Poses[s]->Pos - A;
		}
	}
	for (int32 s = 0; s < 2; ++s) MaxWristBend[s] = FMath::Max(MaxWristBend[s], WristBend(s == 0));
	if (bStoryPose) StoryHandTargetError = FVector::Dist(R2.Pos, CamPose[BHand[0]].GetLocation());
	if (Arms && Arms->BoneSpaceTransforms.Num() == Loc.Num())
	{
		Arms->BoneSpaceTransforms = Loc;
		Arms->MarkRefreshTransformDirty();
	}
}

static void SetCyl(UStaticMeshComponent* C, const FVector& Center, const FVector& Axis, float Dia, float Len)
{
	if (!C) return;
	C->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromZ(Axis).ToQuat(), Center, FVector(Dia / 100.f, Dia / 100.f, Len / 100.f)));
}

void UDvorHandsComponent::UpdateProps()
{
	const bool bSmoke = Act == 1, bBeer = Act == 2;
	auto Vis = [](UStaticMeshComponent* C, bool b) { if (C && C->IsVisible() != b) C->SetVisibility(b); };
	const TArray<FTransform>& Cam = CamPose;
	auto P = [&](int32 I) { return Cam[I].GetLocation(); };
	// right hand: cigarette
	{
		const int32 s = 0;
		const FQuat HR = Cam[BHand[s]].GetRotation();
		const FVector N = HR.RotateVector(PalmLocal[s]).GetSafeNormal();
		const bool bCig = bSmoke && !bCigGone && !(bAway && ActT < S_Take0);
		Vis(CigPaper, bCig); Vis(CigFilter, bCig); Vis(Ember, bCig && bLit);
		Vis(DetailedCig,bCig);if(DetailedCig){Vis(CigPaper,false);Vis(CigFilter,false);}
		if (bCig)
		{
			FVector Fl, Ax; CigFrame(Fl, Ax);
			const float Lp = FMath::Max(0.6f, (CigTipOut - 0.2f) * (1.f - CigBurn));   // the paper burns down
			SetCyl(CigFilter, Fl - Ax * 1.2f, Ax, 0.82f, 2.4f);
			SetCyl(CigPaper, Fl - Ax * (2.4f + Lp * 0.5f), Ax, 0.8f, Lp);
			// Stage 37d: the model has its filter at -Z and the burning end at +Z, and Ax points from the tip to the mouth end:
			// it stood the wrong way round (the hero smoked the filter side out). Its +Z now looks away from the mouth.
			if(DetailedCig){const float Sc=(2.4f+Lp)/8.4f;DetailedCig->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromZ(-Ax).ToQuat(),Fl-Ax*((2.4f+Lp)*.5f+.7715f*Sc),FVector(1,1,Sc)));}
			if (Ember) Ember->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromZ(Ax).ToQuat(), Fl - Ax * (2.4f + Lp - 0.05f), FVector(0.0084f, 0.0084f, 0.006f)));
			// stage 37d: EmberHeat rests at 0.25 between drags and goes to 1 on a drag
			if (EmberMid) EmberMid->SetScalarParameterValue(TEXT("SelfIllum"),
				HandsSmokeEmber.GetValueOnGameThread() * FMath::Min(1.f, EmberHeat * 4.f) + HandsSmokeEmberDrag.GetValueOnGameThread() * FMath::Max(0.f, EmberHeat - 0.25f) / 0.75f);
			if (EmberLight)
			{
				EmberLight->SetVisibility(bLit);
				EmberLight->SetRelativeLocation(Fl - Ax * (2.4f + Lp + 1.0f));
				EmberLight->SetIntensity(bLit ? 1.5f + 7.f * EmberHeat : 0.f);
			}
		}
		else if (EmberLight && EmberLight->IsVisible()) EmberLight->SetVisibility(false);
		// pack (left hand, first 2.25 s)
		const bool bPk = bSmoke && ActT < S_PackAway;
		Vis(PackBox, bPk); Vis(PackTip1, bPk); Vis(PackTip2, bPk);
		if (bPk)
		{
			FVector Top, PU, Cen, PN; PackFrame(Top, PU, Cen, PN);
			const FQuat Q = FRotationMatrix::MakeFromZX(PU, PN).ToQuat();
			PackBox->SetRelativeTransform(FTransform(Q, Cen, FVector(PackD / 100.f, PackW / 100.f, PackH / 100.f)));
			const FVector Across = FVector::CrossProduct(PU, PN).GetSafeNormal();
			SetCyl(PackTip1, Top - PU * 0.35f + Across * 1.3f, PU, 0.8f, 1.0f);
			SetCyl(PackTip2, Top - PU * 0.35f - Across * 0.1f, PU, 0.8f, 1.0f);
		}
		// bottle
		const FVector Up = HR.RotateVector(ThumbSideLocal[s]).GetSafeNormal();
		const FVector F = ((P(BIdx1[s]) + P(BPinky1[s])) * 0.5f + (P(BIdx2[s]) + P(BPinky2[s])) * 0.5f) * 0.5f + N * BotGrip;
		const FVector Body = F + Up * BottleBodyOff;
		Vis(BotBody, bBeer); Vis(BotShoulder, bBeer); Vis(BotNeck, bBeer); Vis(BotCap, bBeer);
		if (bBeer)
		{
			SetCyl(BotBody, Body, Up, 6.6f, 15.f);
			if (BotShoulder) BotShoulder->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromZ(Up).ToQuat(), Body + Up * 8.0f, FVector(0.066f, 0.066f, 0.05f)));
			SetCyl(BotNeck, Body + Up * 14.0f, Up, 2.6f, 7.f);
			SetCyl(BotCap, Body + Up * 17.85f, Up, 2.9f, 0.7f);
		}
	}
	// left hand: lighter
	{
		const int32 s = 1;
		const FQuat HR = Cam[BHand[s]].GetRotation();
		const FVector N = HR.RotateVector(PalmLocal[s]).GetSafeNormal();
		const FVector Up = HR.RotateVector(ThumbSideLocal[s]).GetSafeNormal();
		const FVector F = ((P(BIdx1[s]) + P(BPinky1[s])) * 0.5f + (P(BIdx2[s]) + P(BPinky2[s])) * 0.5f) * 0.5f + N * LighterGrip;
		const bool bL = bSmoke && !bAway && ActT >= S_LighterOn && ActT < S_LighterOff;
		Vis(Lighter, bL); Vis(LighterCap, bL); Vis(Flame, bL && bFlame);
		if (bL)
		{
			const FQuat Q = FRotationMatrix::MakeFromZX(Up, N).ToQuat();
			Lighter->SetRelativeTransform(FTransform(Q, F, FVector(0.013f, 0.024f, 0.07f)));
			LighterCap->SetRelativeTransform(FTransform(Q, F + Up * 4.1f, FVector(0.0135f, 0.0245f, 0.012f)));
			const float Fl = 1.f + 0.12f * FMath::Sin(Clock * 37.f) + 0.08f * FMath::Sin(Clock * 23.f);
			Flame->SetRelativeTransform(FTransform(Q, F + Up * 6.0f, FVector(0.007f, 0.007f, 0.018f * Fl)));
		}
		if (FlameLight)
		{
			const bool bOn = bL && bFlame;
			if (FlameLight->IsVisible() != bOn) FlameLight->SetVisibility(bOn);
			if (bOn) { FlameLight->SetRelativeLocation(F + Up * 7.0f); FlameLight->SetIntensity(28.f * (0.85f + 0.15f * FMath::Sin(Clock * 31.f))); }
		}
	}
}

void UDvorHandsComponent::SpawnPuff(const FVector& WorldPos, const FVector& Vel, float Size0, float Size1, float Alpha, float Life, const FLinearColor& Tint)
{
	FPuff* Best = nullptr;
	for (FPuff& P : Puffs) { if (P.Age >= P.Life) { Best = &P; break; } if (!Best || P.Age / FMath::Max(P.Life, 0.01f) > Best->Age / FMath::Max(Best->Life, 0.01f)) Best = &P; }
	if (!Best || !Best->C) return;
	Best->P = WorldPos; Best->V = Vel; Best->Age = 0.f; Best->Life = Life; Best->S0 = Size0; Best->S1 = Size1; Best->A = Alpha;
	Best->Spin = FMath::FRandRange(0.f, 6.28f); Best->SpinV = FMath::FRandRange(-0.7f, 0.7f);
	if (Best->M && bSpriteSmoke) Best->M->SetVectorParameterValue(TEXT("Tint"), Tint);
	Best->C->SetVisibility(true);
	Metric.FindOrAdd(TEXT("puffs_spawned")) += 1.f;
}

void UDvorHandsComponent::TickPuffs(float Dt)
{
	for (FPuff& P : Puffs)
	{
		if (!P.C || P.Age >= P.Life) continue;
		P.Age += Dt;
		if (P.Age >= P.Life) { P.C->SetVisibility(false); continue; }
		const float K = P.Age / P.Life;
		P.V *= FMath::Max(0.f, 1.f - 1.4f * Dt);
		P.V.Z += 6.f * Dt;
		P.V += FVector(FMath::Sin(Clock * 1.7f + P.Spin * 3.f), FMath::Cos(Clock * 1.3f + P.S0), 0.f) * (5.f * Dt);   // slow curl / drift
		P.P += P.V * Dt;
		const float S = FMath::Lerp(P.S0, P.S1, K*(2-K)) / 100.f;
		if (bSpriteSmoke)
		{
			P.Spin += P.SpinV * Dt;
			const FVector Dir = (GetComponentLocation() - P.P).GetSafeNormal();
			P.C->SetWorldLocationAndRotation(P.P, FQuat(Dir, P.Spin) * FRotationMatrix::MakeFromZ(Dir).ToQuat());
		}
		else P.C->SetWorldLocationAndRotation(P.P, FRotator::ZeroRotator);
		P.C->SetWorldScale3D(FVector(S));
		if (P.M) P.M->SetScalarParameterValue(TEXT("Opacity"), P.A * FMath::Min(1.f, K * 6.f) * (1.f - K));
	}
}

void UDvorHandsComponent::Hint(const FString& S, float Sec)
{
	if (ADvorCharacter* C = Char()) C->ShowHint(S, Sec);
}

FString UDvorHandsComponent::RequestSmoke()
{
	ADvorCharacter* C = Char();
	if (!bRig || !C) return TEXT("ignored");
	if (C->IsLying()) { Hint(TEXT("Сначала встань.")); return TEXT("blocked_lying"); }
	if (Act == 1)
	{
		if (!bAway && ActT >= S_EarlyOk)
		{
			SmokesCompleted++;
			if (bLit && !bCigGone) { LaunchButt(); bCigGone = true; }   // flick the cigarette away
			StartAway(0.7f); Metric.Add(TEXT("finished_early_at"), ActT); return TEXT("finish_early");
		}
		return TEXT("ignored");
	}
	if (Act != 0) { Hint(TEXT("Руки заняты.")); return TEXT("busy"); }
	if (Cooldown > 0.f) return TEXT("cooldown");
	if (C->IsSprinting() || C->GetCharacterMovement()->IsFalling()) { Hint(TEXT("Не на бегу.")); return TEXT("moving"); }
	BuildTimelines();   // stage 37c: the poses may have been tuned from the console
	Act = 1; ActT = 0.f; ActLen = S_End; bAway = false; bLit = false; bFlame = false; EmberHeat = 0.f; PuffClock = 0.f; CigBurn = 0.f; bCigGone = false;
	Metric.Reset(); LastInterrupt.Reset();
	for (int32 s = 0; s < 2; ++s) AnchorOff[s] = FVector::ZeroVector;
	return TEXT("start");
}

FString UDvorHandsComponent::RequestBeer()
{
	ADvorCharacter* C = Char();
	if (!bRig || !C) return TEXT("ignored");
	if (C->IsLying()) { Hint(TEXT("Сначала встань.")); return TEXT("blocked_lying"); }
	if (Act == 2) return TEXT("ignored");
	if (Act != 0) { Hint(TEXT("Руки заняты.")); return TEXT("busy"); }
	if (Cooldown > 0.f) return TEXT("cooldown");
	if (BeerTotal() <= 0) { Hint(TEXT("Пиво кончилось.")); return TEXT("empty"); }
	if (C->IsSprinting() || C->GetCharacterMovement()->IsFalling()) { Hint(TEXT("Не на бегу.")); return TEXT("moving"); }
	DrinkingBrand = SelBeer;
	for (int32 i = 0; i < 3 && Beer[DrinkingBrand] <= 0; ++i) DrinkingBrand = (DrinkingBrand + 1) % 3;
	SelBeer = DrinkingBrand;
	ApplyBeerLook(DrinkingBrand);
	Act = 2; ActT = 0.f; ActLen = B_End; bAway = false; bSipGiven = false;
	Metric.Reset(); LastInterrupt.Reset();
	for (int32 s = 0; s < 2; ++s) AnchorOff[s] = FVector::ZeroVector;
	return TEXT("start");
}

void UDvorHandsComponent::StartAway(float Dur)
{
	AwayFromR = CurR; AwayFromL = CurL;
	bAway = true; AwayT = 0.f; AwayLen = Dur; bFlame = false;
}

void UDvorHandsComponent::Interrupt(const FString& Reason)
{
	if (Act == 0 || bAway) return;
	LastInterrupt = Reason;
	Metric.Add(TEXT("interrupted_at"), ActT);
	StartAway(0.35f);
}

void UDvorHandsComponent::EndAction(bool bCompleted)
{
	if (Act == 1) { Cooldown = SmokeCooldown; if (bCompleted) SmokesCompleted++; }
	if (Act == 2) { Cooldown = BeerCooldown; if (BeerTotal() <= 0) Hint(TEXT("Пиво кончилось. Ищи ещё.")); }
	Act = 0; bAway = false; bLit = false; bFlame = false; EmberHeat = 0.f; bCigGone = false;
	if (Arms) Arms->SetVisibility(false);
	UpdateProps();
	if (FlameLight) FlameLight->SetVisibility(false);
	if (EmberLight) EmberLight->SetVisibility(false);
}

void UDvorHandsComponent::TickEvents(float Prev, float Now)
{
	auto Cross = [&](float T) { return Prev < T && Now >= T; };
	if (Act == 1)
	{
		if (Cross(S_FlameOn)) bFlame = true;
		if (Cross(S_Lit)) bLit = true;
		if (Cross(S_FlameOff)) bFlame = false;
		if (Cross(S_Release) && !bCigGone) { if (bLit) LaunchButt(); bCigGone = true; }
		const bool bDrag = bLit && !bCigGone && (In(Now, S_Drag[0]) || In(Now, S_Drag[1]));
		if (bLit && !bCigGone) CigBurn = FMath::Min(0.62f, CigBurn + (Now - Prev) * (bDrag ? 0.075f : 0.012f));
		EmberHeat = FMath::FInterpTo(EmberHeat, bLit ? (bDrag ? 1.f : 0.25f) : 0.f, Now - Prev, 4.f);
		PuffClock += Now - Prev;
		const FTransform W = CamToWorld();
		if (In(Now, S_Exhale[0]) || In(Now, S_Exhale[1]))
		{
			if (PuffClock > 0.09f)
			{
				PuffClock = 0.f;
				const FVector V = W.TransformVectorNoScale(FVector(48.f, FMath::FRandRange(-8.f, 8.f), FMath::FRandRange(-6.f, 4.f)));
				SpawnPuff(W.TransformPosition(MouthPuff), V, 1.8f, bSpriteSmoke ? 27.f : 28.f, bSpriteSmoke ? 0.12f : 0.16f, 3.2f, ExhaleTint);
			}
		}
		else if (bLit && !bDrag && !bCigGone && PuffClock > 0.16f)
		{
			PuffClock = 0.f;
			FVector Fl, Ax; CigFrame(Fl, Ax);
			const float Lp = FMath::Max(0.6f, (CigTipOut - 0.2f) * (1.f - CigBurn));
			SpawnPuff(W.TransformPosition(Fl - Ax * (2.4f + Lp)), FVector(FMath::FRandRange(-2.f, 2.f), FMath::FRandRange(-2.f, 2.f), 19.f), .6f, bSpriteSmoke ? 7.f : 9.f, bSpriteSmoke ? 0.10f : 0.10f, 2.8f, SideTint);
		}
	}
	else if (Act == 2)
	{
		if (Cross(B_SipDone) && !bSipGiven)
		{
			bSipGiven = true;
			Beer[DrinkingBrand] = FMath::Max(0, Beer[DrinkingBrand] - 1);
			SipsLeft = BeerTotal();
			BeerTimeLeft = BeerDuration; // refresh, never stacks
			SipsCompleted++; BottlesDrunk++;
			if (ADvorCharacter* Ch = Char()) Ch->OnBeerDrunk(DrinkingBrand);
			if (Beer[SelBeer] <= 0) for (int32 i = 0; i < 3 && Beer[SelBeer] <= 0; ++i) SelBeer = (SelBeer + 1) % 3;
			Metric.Add(TEXT("sip_given_at"), Now);
		}
	}
}

void UDvorHandsComponent::SetStoryPose(const FVector& R,const FQuat& RQ,const FVector& L,const FQuat& LQ,float RCurl,float LCurl,float Weight,float Lean)
{
 bStoryPose=true;StoryR=R;StoryRQ=RQ;StoryL=L;StoryLQ=LQ;
 StoryRCurl=RCurl;StoryLCurl=LCurl;StoryWeight=FMath::Clamp(Weight,0.f,1.f);StoryLean=FMath::Clamp(Lean,0.f,1.f);
}

void UDvorHandsComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Clock += DeltaTime;
	TickDt = DeltaTime;
	UpdateSway(DeltaTime);
	bKitGripFrame = false;
	if (Cooldown > 0.f) Cooldown = FMath::Max(0.f, Cooldown - DeltaTime);
	if (BeerTimeLeft > 0.f) BeerTimeLeft = FMath::Max(0.f, BeerTimeLeft - DeltaTime);
	TickPuffs(DeltaTime);
	TickButt(DeltaTime);
	{
		// Stage 35: the head goes back with the bottle - the view pitches up for the sip and comes back after it.
		const float Want = (Act == 2 && !bAway) ? 17.f * Smooth((ActT - 1.05f) / 0.55f) * (1.f - Smooth((ActT - 2.65f) / 0.55f)) : 0.f;
		HeadTilt = FMath::FInterpTo(HeadTilt, Want, DeltaTime, 9.f);
		const float D = HeadTilt - HeadTiltApplied;
		if (FMath::Abs(D) > 1e-3f)
			if (ADvorCharacter* Ch = Char())
				if (APlayerController* PC = Cast<APlayerController>(Ch->GetController()))
				{
					FRotator R = PC->GetControlRotation();
					const float P0 = FRotator::NormalizeAxis(R.Pitch), P1 = FMath::Clamp(P0 + D, -80.f, 80.f);
					R.Pitch = P1; PC->SetControlRotation(R);
					HeadTiltApplied += P1 - P0;   // what really went in (pitch limits), so the return takes out exactly that
				}
	}
	if(bStoryPose&&bRig&&Arms)
	{
	 Arms->SetVisibility(StoryWeight>.001f);
	 FPose R=MakePose(StoryR,StoryRQ.RotateVector(FVector(1,0,0)),StoryRQ.RotateVector(FVector(0,-1,0)),StoryRCurl,StoryRCurl,StoryRCurl);
	 FPose L=MakePose(StoryL,StoryLQ.RotateVector(FVector(1,0,0)),StoryLQ.RotateVector(FVector(0,1,0)),StoryLCurl,StoryLCurl,StoryLCurl);
	 SolveFrame(Blend(LowR,R,StoryWeight),Blend(LowL,L,StoryWeight),A_Hand,A_Hand);
	 return;
	}
	if (Act == 0 || !bRig) {
        if(bRig && Arms) {
            ADvorCharacter* Owner=Char();
            const bool Active=Owner&&!Owner->IsLying()&&!Owner->IsInCar()&&!Owner->IsInSeat()&&!Owner->IsParkouring()&&Owner->CombatHealth>0;
            const bool Punch=Active&&Owner->StrikeTime>=0&&Owner->StrikeKind!=2;
            PunchT=Punch?Owner->StrikeTime:-1;
            const bool Knife=Active&&Owner->FinisherTime>=0;
            // Stage 30: chair leg / knife kit drives the right hand onto the weapon grip.
            FVector GripR,GripL;FQuat GripRR=FQuat::Identity,GripLR=FQuat::Identity;
            const bool Grip=Active&&Owner->MeleeKit&&Owner->MeleeKit->GetGrip(GripR,GripRR,GripL,GripLR);
            CombatPoseWeight=FMath::FInterpTo(CombatPoseWeight,Active&&(Grip||Knife||Punch||bGuard||bWeaponPose||Owner->CombatHold>0)?1.f:0.f,DeltaTime,(Punch||Knife||Grip)?25.f:9.f);
            if(CombatPoseWeight>.015f){
                Arms->SetVisibility(true);
                const float Breath=FMath::Sin(Clock*2.1f)*.22f;
                FVector RP(29,15,-16+Breath),LP(29,-15,-16-Breath);
                if(bGuard){RP=FVector(24,10,-6+Breath);LP=FVector(24,-10,-5-Breath);}
                if(Punch){
                    const FVector Tip=DvorMelee::Tip(Owner->StrikeKind,Owner->Combo,Owner->StrikeTime);
                    if(Owner->Combo%2)LP=Tip;else RP=Tip;
                    // Opposite hand stays up while the striking shoulder rotates through the punch.
                    const float Turn=FMath::Sin(PI*FMath::Clamp(Owner->StrikeTime/DvorMelee::Timing(Owner->StrikeKind).Duration,0.f,1.f));
                    if(Owner->Combo%2)RP+=FVector(-3,2,2)*Turn;else LP+=FVector(-3,-2,2)*Turn;
                }
                if(bWeaponPose){RP=FVector(24-WeaponRecoil*3,15,-26)+WeaponOffset;LP=bReloadPose?FVector(35,-8,-35):FVector(56-WeaponRecoil*2,13,-23)+WeaponOffset;}
                if(bWeaponPose&&WHandW>.001f){RP=FMath::Lerp(RP,WHandR,WHandW);LP=FMath::Lerp(LP,WHandL,WHandW);}   // stage 41: on the raised / reloaded rifle exactly
                if(Knife){RP=DvorPropMotion::KnifeHand(Owner->FinisherTime);LP=FVector(40,-13,-8);}
                FPose PR=MakePose(RP,FVector(0,0,1),FVector(0,-1,0),1.12f,1.12f,1.f,bMetaArms?2:0);
                FPose PL=MakePose(LP,FVector(0,0,1),FVector(0,1,0),1.12f,1.12f,1.f,bMetaArms?2:0);
                if(Punch){const float Turn=FMath::Clamp(((Owner->Combo%2?LP:RP).X-29.f)/36.f,0.f,1.f);if(Owner->Combo%2)PL.Rot=FQuat(FVector::ForwardVector,FMath::DegreesToRadians(-50.f*Turn))*PL.Rot;else PR.Rot=FQuat(FVector::ForwardVector,FMath::DegreesToRadians(50.f*Turn))*PR.Rot;}
                if(bWeaponPose)
                {
                    // stage 41: the hands turn with the rifle; on the reload the left one closes around the magazine and goes palm-down over the bolt
                    const bool Exact=WHandW>.001f;
                    const FQuat Q=Exact?FQuat::Slerp(FQuat::Identity,WHandQ,WHandW):FQuat::Identity;
                    const float A=Exact?WHandRoll:0.f,Cl=Exact?WHandCurl:.65f,Ca=FMath::Cos(A),Sa=FMath::Sin(A);
                    PR=MakePose(RP,Q.RotateVector(FVector(0,0,1)),Q.RotateVector(FVector(0,-1,0)),.65f,.80f,.5f);
                    PL=MakePose(LP,Q.RotateVector(FVector(0,Ca,Sa)),Q.RotateVector(FVector(0,-Sa,Ca)),Cl,Cl+.05f,.45f);
                }
                int32 AncR=A_Hand,AncL=A_Hand;
                if(Grip&&bMetaArms){
                    // Stage 36: the handle lies obliquely across the palm, the fingers wrap it joint by joint, the thumb closes over.
                    const bool KnifeHeld=Owner->MeleeKit->GetWeapon()==EDvorKitWeapon::Knife;
                    const float Rad=KnifeHeld?1.35f:2.1f,Obl=KnifeHeld?48.f:22.f;
                    const FVector Hx=GripRR.RotateVector(FVector(1,0,0));
                    PR=MakeGrip(GripR,Hx,Rad,Obl);AncR=A_Grip;
                    if(GripLR.Equals(FQuat::Identity))PL=MakePose(GripL,FVector(.2f,.3f,1),FVector(-.1f,.9f,-.42f),.6f,.78f,.55f,2);   // the free hand: a loose half-fist, palm inward
                    else if(Owner->MeleeKit->IsFinishing())PL=MakePose(GripL,GripLR.RotateVector(FVector(1,0,0)),GripLR.RotateVector(FVector(0,1,0)),1.18f,1.18f,1.f);
                    else if(!Owner->MeleeKit->IsLeftOnShaft())PL=MakePose(GripL,GripLR.RotateVector(FVector(1,0,0)),GripLR.RotateVector(FVector(0,1,0)),.2f,.26f,.15f,2);   // open palm pushing beside the knife
                    else{PL=MakeGrip(GripL,GripLR.RotateVector(FVector(1,0,0)),Rad,Obl);AncL=A_Grip;}
                }
                else if(Grip){
                    PR=MakePose(GripR,GripRR.RotateVector(FVector(1,0,0)),GripRR.RotateVector(FVector(0,-1,0)),.84f,.9f,.62f);
                    PL=GripLR.Equals(FQuat::Identity)?MakePose(GripL,FVector(.25f,.2f,1),FVector(.35f,1,.1f),1.25f,1.25f,1.3f)
                      :MakePose(GripL,GripLR.RotateVector(FVector(1,0,0)),GripLR.RotateVector(FVector(0,1,0)),1.18f,1.18f,1.25f);
                }
                PR=Blend(LowR,PR,CombatPoseWeight);PL=Blend(LowL,PL,CombatPoseWeight);
                bKitGripFrame=Grip||Knife;   // hands glued to the weapon / finisher path do not trail the camera
                SolveFrame(PR,PL,AncR,AncL);
            } else Arms->SetVisibility(false);
        }
        return;
    }
	ADvorCharacter* C = Char();
	if (C && C->IsLying()) { EndAction(false); return; }
	if (C && C->GetCharacterMovement()->IsFalling()) { FallT += DeltaTime; if (FallT > 0.15f) Interrupt(TEXT("fall")); } else FallT = 0.f;
	if (Arms && !Arms->IsVisible()) Arms->SetVisibility(true);

	const int32 AR = Act == 1 ? A_Filter : A_BottleMouth;
	const int32 AL = A_Flame;
	if (bAway)
	{
		AwayT += DeltaTime;
		const float W = Smooth(AwayT / FMath::Max(0.05f, AwayLen));
		const FPose LR = Act == 1 ? LowR : BeerR[0].P;
		CurR = Blend(AwayFromR, LR, W); CurL = Blend(AwayFromL, LowL, W);
		SolveFrame(CurR, CurL, AR, AL);
		EmberHeat = FMath::FInterpTo(EmberHeat, bLit ? 0.25f : 0.f, DeltaTime, 4.f);
		UpdateProps();
		if (AwayT >= AwayLen) EndAction(false);
		return;
	}
	const float Prev = ActT;
	ActT += DeltaTime;
	CurR = Sample(Act == 1 ? SmokeR : BeerR, ActT);
	CurL = Sample(Act == 1 ? SmokeL : BeerL, ActT);
	SolveFrame(CurR, CurL, AR, AL);
	TickEvents(Prev, ActT);
	UpdateProps();

	// --- metrics for the autotest (camera space, cm) ---
	auto MaxM = [&](const TCHAR* K, float V) { float& R = Metric.FindOrAdd(K, -1e9f); R = FMath::Max(R, V); };
	auto MinM = [&](const TCHAR* K, float V) { float& R = Metric.FindOrAdd(K, 1e9f); R = FMath::Min(R, V); };
	// wrist bend of the acting hand: angle between the forearm and the line wrist -> middle knuckle (a broken wrist reads > 60)
	auto WristBend = [&]()
	{
		const FVector Fore = (CamPose[BHand[0]].GetLocation() - CamPose[BLower[0]].GetLocation()).GetSafeNormal();
		const FVector Fing = (CamPose[BMid1[0]].GetLocation() - CamPose[BHand[0]].GetLocation()).GetSafeNormal();
		return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(Fore | Fing), -1.f, 1.f)));
	};
	const int32 Check[] = { BHand[0], BHand[1], BIdx3[0], BMid3[0], BIdx3[1], BLower[0], BLower[1], BThumb3[0], BThumb3[1] };
	for (int32 I : Check) MinM(TEXT("min_bone_cam_dist"), CamPose[I].GetLocation().Size());
	if (Act == 1)
	{
		const FVector Filter = AnchorPoint(true, A_Filter, CamPose);
		const FVector N = CamPose[BHand[0]].GetRotation().RotateVector(PalmLocal[0]).GetSafeNormal();
		const FVector Tip = Filter - N * (CigFilterOut + CigTipOut);
		if (In(ActT, S_Drag[0]) || In(ActT, S_Drag[1])) { if (ActT > S_Drag[0][0] + 0.15f) MaxM(TEXT("drag_filter_to_lips_max"), FVector::Dist(Filter, Lips)); MinM(TEXT("drag_tip_x_min"), Tip.X); MaxM(TEXT("drag_wrist_bend_max"), WristBend()); MinM(TEXT("drag_cig_forward_min"), float((-N).X)); }
		if (In(ActT, S_Exhale[0]) || In(ActT, S_Exhale[1])) { MaxM(TEXT("hold_wrist_bend_max"), WristBend()); MinM(TEXT("hold_cig_up_min"), float((-N).Z)); }
		if (ActT > 2.5f + SP && ActT < 3.7f + SP) { MaxM(TEXT("light_flame_to_tip_max"), FVector::Dist(AnchorPoint(false, A_Flame, CamPose), Tip)); MinM(TEXT("light_flame_to_tip_min"), FVector::Dist(AnchorPoint(false, A_Flame, CamPose), Tip)); }
		MinM(TEXT("cig_filter_x_min"), Filter.X);
	}
	else
	{
		const FVector Mouth = AnchorPoint(true, A_BottleMouth, CamPose);
		if (ActT > 1.6f && ActT < 2.6f) { MaxM(TEXT("sip_bottle_to_lips_max"), FVector::Dist(Mouth, DrinkAt)); MaxM(TEXT("sip_wrist_bend_max"), WristBend()); MaxM(TEXT("sip_head_tilt_max"), HeadTilt); }
		if (ActT > 0.85f && ActT < 3.1f)
		{
			const FQuat HR = CamPose[BHand[0]].GetRotation();
			const FVector N = HR.RotateVector(PalmLocal[0]).GetSafeNormal(), Up = HR.RotateVector(ThumbSideLocal[0]).GetSafeNormal();
			auto P = [&](int32 I) { return CamPose[I].GetLocation(); };
			const FVector Body = ((P(BIdx1[0]) + P(BPinky1[0])) * 0.5f + (P(BIdx2[0]) + P(BPinky2[0])) * 0.5f) * 0.5f + N * BotGrip + Up * BottleBodyOff;
			const int32 Tips[] = { BIdx3[0], BMid3[0], BRing2[0], BThumb3[0], BIdx2[0], BMid2[0] };
			for (int32 I : Tips)
			{
				const FVector D = P(I) - Body; const FVector Radial = D - Up * (D | Up);
				MinM(TEXT("finger_to_bottle_surface_min"), Radial.Size() - 3.3f);
				MinM(*(TEXT("fb_") + Arms->GetBoneName(I).ToString()), Radial.Size() - 3.3f);
				MaxM(TEXT("finger_to_bottle_surface_max"), Radial.Size() - 3.3f);
			}
		}
	}
	if (ActT >= ActLen) EndAction(true);
}

FString UDvorHandsComponent::GetActName() const { return Act == 1 ? TEXT("smoke") : (Act == 2 ? TEXT("beer") : TEXT("none")); }

FString UDvorHandsComponent::GetPhaseName() const
{
	if (Act == 0) return TEXT("idle");
	if (bAway) return TEXT("away");
	const float T = ActT;
	if (Act == 1)
	{
		if (T < S_PackOut) return TEXT("pack");
		if (T < S_Take1) return TEXT("pull");
		if (T < 0.9f + SP) return TEXT("take");
		if (T < 1.6f + SP) return TEXT("raise");
		if (T < 4.2f + SP) return TEXT("light_drag");
		if (T < 5.0f + SP) return TEXT("lower");
		if (T < 6.6f + SP) return TEXT("hold");
		if (T < 7.3f + SP) return TEXT("raise");
		if (T < 8.6f + SP) return TEXT("drag");
		if (T < 9.4f + SP) return TEXT("lower");
		if (T < S_FlickWind) return TEXT("hold");
		if (T < S_Release + 0.08f) return TEXT("flick");
		return TEXT("putaway");
	}
	if (T < 0.8f) return TEXT("take");
	if (T < 1.5f) return TEXT("raise");
	if (T < 2.6f) return TEXT("sip");
	if (T < 3.2f) return TEXT("lower");
	return TEXT("putaway");
}

FString UDvorHandsComponent::GetStatusLine() const
{
	return FString();   // stage 35: the beer / Гармония state is drawn by the HUD (bars and bottle slots)
}

const TCHAR* UDvorHandsComponent::BeerName(int32 Brand)
{
	return Brand == 1 ? TEXT("Девятка крепкое") : (Brand == 2 ? TEXT("НЯ! клубничный эль") : TEXT("Волжское светлое"));
}
const TCHAR* UDvorHandsComponent::BeerShort(int32 Brand)
{
	return Brand == 1 ? TEXT("9") : (Brand == 2 ? TEXT("Н") : TEXT("В"));
}
int32 UDvorHandsComponent::AddBeer(int32 Brand, int32 Count)
{
	Brand = FMath::Clamp(Brand, 0, 2);
	const int32 Fit = FMath::Clamp(Count, 0, MaxBeer - BeerTotal());
	Beer[Brand] += Fit; SipsLeft = BeerTotal();
	if (Fit > 0 && Beer[SelBeer] <= 0) SelBeer = Brand;
	if (Fit < Count) Hint(TEXT("Больше трёх бутылок не унести."), 2.f);
	if (Fit > 0) if (ADvorCharacter* Owner = Char()) Owner->ShowKeys(ADvorCharacter::KeysBeer, 5.f);   // stage 37c: the key of the bottle, when there is a bottle
	return Fit;
}
void UDvorHandsComponent::CycleBeer()
{
	if (BeerTotal() <= 0 || Act == 2) return;
	for (int32 i = 0; i < 3; ++i) { SelBeer = (SelBeer + 1) % 3; if (Beer[SelBeer] > 0) break; }
	Hint(FString::Printf(TEXT("Пиво: «%s»"), BeerName(SelBeer)), 1.6f);
}
void UDvorHandsComponent::ApplyBeerLook(int32 Brand)
{
	Brand = FMath::Clamp(Brand, 0, 2);
	static const FLinearColor GlassOf[3] = { FLinearColor(0.012f, 0.085f, 0.026f), FLinearColor(0.085f, 0.03f, 0.008f), FLinearColor(0.78f, 0.2f, 0.44f) };
	if (BeerLabelMid && BeerLabels[Brand]) BeerLabelMid->SetTextureParameterValue(TEXT("Label"), BeerLabels[Brand]);
	if (BeerGlassMid) BeerGlassMid->SetVectorParameterValue(TEXT("Glass"), GlassOf[Brand]);
}

bool UDvorHandsComponent::IsArmsVisible() const { return Arms && Arms->IsVisible(); }
UMeshComponent* UDvorHandsComponent::GetArmsMesh() const { return Arms; }

FVector UDvorHandsComponent::GetBoneWorld(FName Bone) const
{
	if (!Arms || !bRig) return FVector::ZeroVector;
	const int32 I = Arms->GetBoneIndex(Bone);
	return CamPose.IsValidIndex(I) ? CamToWorld().TransformPosition(CamPose[I].GetLocation()) : FVector::ZeroVector;
}
FVector UDvorHandsComponent::MouthWorld() const { return CamToWorld().TransformPosition(Lips); }
FVector UDvorHandsComponent::CigFilterWorld() const { return bRig ? CamToWorld().TransformPosition(AnchorPoint(true, A_Filter, CamPose)) : FVector::ZeroVector; }
FVector UDvorHandsComponent::CigTipWorld() const
{
	if (!bRig) return FVector::ZeroVector;
	const FVector N = CamPose[BHand[0]].GetRotation().RotateVector(PalmLocal[0]).GetSafeNormal();
	return CamToWorld().TransformPosition(AnchorPoint(true, A_Filter, CamPose) - N * (CigFilterOut + CigTipOut));
}
FVector UDvorHandsComponent::FlameWorld() const { return bRig ? CamToWorld().TransformPosition(AnchorPoint(false, A_Flame, CamPose)) : FVector::ZeroVector; }
FVector UDvorHandsComponent::BottleMouthWorld() const { return bRig ? CamToWorld().TransformPosition(AnchorPoint(true, A_BottleMouth, CamPose)) : FVector::ZeroVector; }

bool UDvorHandsComponent::AnyPropVisible() const
{
	for (const TObjectPtr<UStaticMeshComponent>& C : Parts) if (C && C->IsVisible()) return true;
	return false;
}

void UDvorHandsComponent::PackFrame(FVector& Top, FVector& Up, FVector& Centre, FVector& Nrm) const
{
	const int32 s = 1;
	const TArray<FTransform>& Cam = CamPose;
	auto P = [&](int32 I) { return Cam[I].GetLocation(); };
	const FQuat HR = Cam[BHand[s]].GetRotation();
	Nrm = HR.RotateVector(PalmLocal[s]).GetSafeNormal();
	Up = HR.RotateVector(ThumbSideLocal[s]).GetSafeNormal();
	const FVector F0 = ((P(BIdx1[s]) + P(BPinky1[s])) * 0.5f + (P(BIdx2[s]) + P(BPinky2[s])) * 0.5f) * 0.5f;
	Centre = F0 + Nrm * (PackD * 0.5f + 0.4f);
	Top = Centre + Up * (PackH * 0.5f);
}

float UDvorHandsComponent::CigWay() const
{
	if (!DetailedCig || !DetailedCig->IsVisible()) return 0.f;
	FVector Fl, Ax; CigFrame(Fl, Ax);
	// the model's +Z is its burning end; Ax runs from the tip to the mouth end
	const FVector Up = DetailedCig->GetRelativeTransform().GetRotation().RotateVector(FVector::UpVector);
	return (Up | Ax) < 0. ? 1.f : -1.f;
}

void UDvorHandsComponent::CigFrame(FVector& Filter, FVector& Axis) const
{
	// hand frame: grip between index and middle finger, filter towards the palm side
	const TArray<FTransform>& Cam = CamPose;
	auto P = [&](int32 I) { return Cam[I].GetLocation(); };
	const FVector N = Cam[BHand[0]].GetRotation().RotateVector(PalmLocal[0]).GetSafeNormal();
	const FVector G = FMath::Lerp((P(BIdx2[0]) + P(BMid2[0])) * 0.5f, (P(BIdx3[0]) + P(BMid3[0])) * 0.5f, 0.3f);
	Filter = G + N * CigFilterOut; Axis = N;
	if (Act != 1 || ActT >= S_Take1) return;
	// before/while taking: the cigarette sits in the pack and slides out of its top, then blends into the fingers
	FVector Top, PU, Cen, PN; PackFrame(Top, PU, Cen, PN);
	const float Slide = Smooth((ActT - S_CigSlide0) / (S_CigSlide1 - S_CigSlide0));
	const FVector FP = Top + PU * (-1.0f + 4.5f * Slide);
	const float W = Smooth((ActT - S_Take0) / (S_Take1 - S_Take0));
	Filter = FMath::Lerp(FP, Filter, W);
	Axis = FMath::Lerp(PU, N, W).GetSafeNormal();
}

void UDvorHandsComponent::LaunchButt()
{
	if (!bRig || !ButtPaper || !ButtFilter) return;
	const FTransform W = CamToWorld();
	FVector Fl, Ax; CigFrame(Fl, Ax);
	ButtLen = 2.4f + FMath::Max(0.6f, (CigTipOut - 0.2f) * (1.f - CigBurn));
	ButtAxis = W.TransformVectorNoScale(Ax).GetSafeNormal();
	ButtP = W.TransformPosition(Fl) - ButtAxis * (ButtLen * 0.5f);
	ButtV = W.TransformVectorNoScale(FVector(470.f, 120.f, 190.f));
	if (const AActor* O = GetOwner()) ButtV += O->GetVelocity();
	ButtSpinAx = FVector::CrossProduct(ButtAxis, FVector::UpVector).GetSafeNormal();
	if (ButtSpinAx.IsNearlyZero()) ButtSpinAx = FVector::RightVector;
	bButt = true; bButtRest = false; ButtAge = 0.f; ButtPuffT = 0.f;
	Metric.Add(TEXT("butt_launched_at"), ActT);
	UE_LOG(LogTemp, Display, TEXT("DVOR_HANDS butt launched len=%.1f burn=%.2f"), ButtLen, CigBurn);
}

void UDvorHandsComponent::TickButt(float Dt)
{
	if (!bButt) return;
	ButtAge += Dt;
	if (!bButtRest)
	{
		const FVector P0 = ButtP;
		ButtV.Z -= 980.f * Dt;
		ButtV *= FMath::Max(0.f, 1.f - 0.25f * Dt);
		FVector P1 = P0 + ButtV * Dt;
		FHitResult Hit;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorButt), false, GetOwner());
		if (UWorld* World = GetWorld(); World && World->LineTraceSingleByChannel(Hit, P0, P1, ECC_Visibility, Q))
		{
			P1 = Hit.ImpactPoint + Hit.ImpactNormal * 0.45f;
			ButtV = FMath::GetReflectionVector(ButtV, Hit.ImpactNormal) * 0.28f;
			if (ButtV.Size() < 70.f || (Hit.ImpactNormal.Z > 0.7f && ButtV.Size() < 130.f))
			{
				bButtRest = true; ButtV = FVector::ZeroVector;
				ButtAxis = FVector::VectorPlaneProject(ButtAxis, Hit.ImpactNormal).GetSafeNormal();
				if (ButtAxis.IsNearlyZero()) ButtAxis = FVector::ForwardVector;
				Metric.Add(TEXT("butt_landed_after"), ButtAge);
			}
		}
		else ButtAxis = FQuat(ButtSpinAx, 14.f * Dt).RotateVector(ButtAxis).GetSafeNormal();
		ButtP = P1;
		if (ButtAge > 5.f) bButtRest = true;
	}
	const float Glow = FMath::Clamp(1.f - ButtAge / 9.f, 0.f, 1.f);
	const FVector Fl = ButtP + ButtAxis * (ButtLen * 0.5f);
	const FQuat Q = FRotationMatrix::MakeFromZ(ButtAxis).ToQuat();
	ButtFilter->SetWorldTransform(FTransform(Q, Fl - ButtAxis * 1.2f, FVector(0.0082f, 0.0082f, 0.024f)));
	ButtPaper->SetWorldTransform(FTransform(Q, Fl - ButtAxis * (2.4f + (ButtLen - 2.4f) * 0.5f), FVector(0.008f, 0.008f, (ButtLen - 2.4f) / 100.f)));
	const FVector EmberP = Fl - ButtAxis * (ButtLen - 0.05f);
	ButtEmber->SetWorldTransform(FTransform(Q, EmberP, FVector(0.0084f, 0.0084f, 0.006f)));
	if (!ButtPaper->IsVisible()) { ButtPaper->SetVisibility(true); ButtFilter->SetVisibility(true); }
	if (ButtEmber->IsVisible() != (Glow > 0.02f)) ButtEmber->SetVisibility(Glow > 0.02f);
	if (ButtEmberMid) ButtEmberMid->SetScalarParameterValue(TEXT("SelfIllum"), 0.2f + HandsSmokeEmber.GetValueOnGameThread() * Glow * (0.8f + 0.2f * FMath::Sin(Clock * 9.f)));
	ButtPuffT += Dt;
	if (Glow > 0.15f && ButtPuffT > 0.35f)
	{
		ButtPuffT = 0.f;
		SpawnPuff(EmberP, FVector(FMath::FRandRange(-3.f, 3.f), FMath::FRandRange(-3.f, 3.f), 15.f), 1.0f, bSpriteSmoke ? 9.f : 7.f, (bSpriteSmoke ? 0.16f : 0.08f) * Glow, 2.2f, SideTint);
	}
	if (ButtAge > 25.f)
	{
		bButt = false;
		ButtPaper->SetVisibility(false); ButtFilter->SetVisibility(false); ButtEmber->SetVisibility(false);
	}
}

void UDvorHandsComponent::CalibrateBottle()
{
	// Pick finger curl + palm offset so the right-hand finger joints lie just outside the 6.6 cm bottle (no penetration).
	const int32 s = 0;
	const int32 Tips[] = { BIdx3[s], BMid3[s], BRing2[s], BIdx2[s], BMid2[s] };
	float BestScore = 1e9f;
	for (float Cv = 0.30f; Cv <= 1.001f; Cv += 0.05f)
	{
		TArray<FTransform> Loc = RefLocal, Cam;
		FPose P; P.CurlIM = Cv; P.CurlRP = Cv; P.CurlT = 0.45f;
		for (const FFinger& F : Fingers[s])
		{
			const float C = F.Group == 0 ? P.CurlIM : (F.Group == 1 ? P.CurlRP : P.CurlT);
			Loc[F.Bone].SetRotation(RefLocal[F.Bone].GetRotation() * FQuat(F.AxisLocal, FMath::DegreesToRadians(F.MaxDeg * C)));
		}
		FK(Loc, Cam);
		const FQuat HR = Cam[BHand[s]].GetRotation();
		const FVector N = HR.RotateVector(PalmLocal[s]).GetSafeNormal(), Up = HR.RotateVector(ThumbSideLocal[s]).GetSafeNormal();
		auto Pt = [&](int32 I) { return Cam[I].GetLocation(); };
		const FVector F0 = ((Pt(BIdx1[s]) + Pt(BPinky1[s])) * 0.5f + (Pt(BIdx2[s]) + Pt(BPinky2[s])) * 0.5f) * 0.5f;
		for (float G = 2.5f; G <= 6.01f; G += 0.25f)
		{
			const FVector Body = F0 + N * G + Up * BottleBodyOff;
			float MinR = 1e9f, Err = 0.f;
			for (int32 I : Tips)
			{
				const FVector D = Pt(I) - Body; const float R = (D - Up * (D | Up)).Size() - 3.3f;
				MinR = FMath::Min(MinR, R); Err += FMath::Square(R - 0.9f);
			}
			const float Score = Err + (MinR < 0.4f ? 200.f * (0.4f - MinR) : 0.f);
			if (Score < BestScore) { BestScore = Score; BotCurl = Cv; BotGrip = G; BotMinR = MinR; }
		}
	}
	UE_LOG(LogTemp, Display, TEXT("DVOR_HANDS bottle calib curl=%.2f grip=%.2f minClear=%.2f score=%.2f"), BotCurl, BotGrip, BotMinR, BestScore);
	Metric.Add(TEXT("calib_bottle_min_clear"), BotMinR);
}
void UDvorHandsComponent::PlayPunch(bool Heavy)
{
 if(Act!=0)EndAction(false);bHeavyPunch=Heavy;bLeftPunch=Heavy?false:!bLeftPunch;PunchT=0;
}
