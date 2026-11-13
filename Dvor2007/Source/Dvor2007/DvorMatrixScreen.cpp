#include "DvorMatrixScreen.h"
#include "Components/StaticMeshComponent.h"
#include "Components/RectLightComponent.h"
#include "Engine/CanvasRenderTarget2D.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"
#include "CanvasItem.h"

ADvorMatrixScreen::ADvorMatrixScreen()
{
	PrimaryActorTick.bCanEverTick = true;
	Screen = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Screen"));
	RootComponent = Screen;
	Screen->SetMobility(EComponentMobility::Movable);
	Screen->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Screen->SetCastShadow(false);
	Screen->SetCanEverAffectNavigation(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	if (Plane.Succeeded()) Screen->SetStaticMesh(Plane.Object);
	Pages = { TEXT("Wake up, Seregga...") }; // stage 16z: typed once, then a blinking cursor (bTypeOnce). Add pages + bTypeOnce=false for the old film loop.
	Rng.Initialize(2007);
}

void ADvorMatrixScreen::BeginPlay()
{
	Super::BeginPlay();
	// The apartment desktop now uses its authored mesh/UVs. Keep the legacy controller invisible.
	if(LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Materials/S21/M_DesktopXP.M_DesktopXP"))){Screen->SetVisibility(false);SetActorTickEnabled(false);return;}
	Font = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/DroidSansMono.DroidSansMono"));
	if (!Font && GEngine) Font = GEngine->GetLargeFont();
	RT = UCanvasRenderTarget2D::CreateCanvasRenderTarget2D(this, UCanvasRenderTarget2D::StaticClass(), 640, 480);
	if (RT)
	{
		RT->ClearColor = FLinearColor(0.f, 0.006f, 0.f, 1.f);
		RT->OnCanvasRenderTargetUpdate.AddDynamic(this, &ADvorMatrixScreen::OnDraw);
	}
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/FX/Screen/M_DvorScreen.M_DvorScreen")))
	{
		MID = UMaterialInstanceDynamic::Create(M, this);
		if (RT) MID->SetTextureParameterValue(TEXT("Tex"), RT);
		float B = Brightness; FParse::Value(FCommandLine::Get(), TEXT("DvorScreenBoost="), B);
		MID->SetScalarParameterValue(TEXT("Boost"), B);
		Screen->SetMaterial(0, MID);
	}
	// test/tuning overrides: -DvorScreenUV=swap,flipu,flipv
	FString UV;
	if (MID && FParse::Value(FCommandLine::Get(), TEXT("DvorScreenUV="), UV))
	{
		MID->SetScalarParameterValue(TEXT("SwapUV"), UV.Contains(TEXT("swap")) ? 1.f : 0.f);
		MID->SetScalarParameterValue(TEXT("FlipU"), UV.Contains(TEXT("flipu")) ? 1.f : 0.f);
		MID->SetScalarParameterValue(TEXT("FlipV"), UV.Contains(TEXT("flipv")) ? 1.f : 0.f);
	}
	if (RT) RT->UpdateResource();
}

void ADvorMatrixScreen::PlaceOn(UPrimitiveComponent* Monitor, const FVector& Toward, URectLightComponent* Light)
{
	if (!Monitor) return;
	FVector O, E; Monitor->Bounds.GetBox().GetCenterAndExtents(O, E);
	// front axis: the monitor's own horizontal axis closest to the direction towards the viewer
	const FTransform X = Monitor->GetComponentTransform();
	FVector Dir = (Toward - O).GetSafeNormal2D();
	if (Dir.IsNearlyZero()) Dir = -FVector::YAxisVector;
	FVector Best = Dir; float BestD = -2.f;
	for (const FVector& A : { X.GetUnitAxis(EAxis::X), -X.GetUnitAxis(EAxis::X), X.GetUnitAxis(EAxis::Y), -X.GetUnitAxis(EAxis::Y) })
	{
		const FVector A2 = A.GetSafeNormal2D();
		const float D = FVector::DotProduct(A2, Dir);
		if (D > BestD) { BestD = D; Best = A2; }
	}
	const FVector Front = Best;
	const FVector Side = FVector::CrossProduct(FVector::UpVector, Front).GetSafeNormal();
	const float HalfW = FMath::Abs(FVector::DotProduct(E, Side.GetAbs())), HalfD = FMath::Abs(FVector::DotProduct(E, Front.GetAbs()));
	// CRT glass sits in the upper part of the case: aim a little above the bounds centre
	const FVector Aim = O + FVector(0.f, 0.f, E.Z * 0.12f);
	FHitResult H;
	FVector Face = Aim + Front * HalfD;
	if (Monitor->LineTraceComponent(H, Aim + Front * (HalfD + 40.f), Aim, FCollisionQueryParams(SCENE_QUERY_STAT(DvorScreen), true))) Face = H.ImpactPoint;
	float SF = SizeFrac; { FString S; if (FParse::Value(FCommandLine::Get(), TEXT("DvorScreenOfs="), S)) { TArray<FString> P; S.ParseIntoArray(P, TEXT(",")); if (P.Num() >= 3) SF = FCString::Atof(*P[2]); } }
	const float W = FMath::Clamp(HalfW * 2.f * SF, 12.f, 60.f);
	const float Hh = W * 0.75f;
	// engine plane: 100x100 in XY, normal +Z
	// stage 16y: local X = viewer-right, local Y = down, so the render target reads upright (the old X=up mapping showed it rotated 90 deg)
	const FRotator R = FRotationMatrix::MakeFromZY(Front, -FVector::UpVector).Rotator();
	const FVector Right = FVector::CrossProduct(Front, FVector::UpVector).GetSafeNormal();
	FVector Ofs(OffsetRight, OffsetUp, SizeFrac);
	{
		FString S; if (FParse::Value(FCommandLine::Get(), TEXT("DvorScreenOfs="), S)) { TArray<FString> P; S.ParseIntoArray(P, TEXT(",")); if (P.Num() >= 2) { Ofs.X = FCString::Atof(*P[0]); Ofs.Y = FCString::Atof(*P[1]); } if (P.Num() >= 3) Ofs.Z = FCString::Atof(*P[2]); }
	}
	SetActorLocationAndRotation(Face + Front * 0.6f + Right * Ofs.X + FVector::UpVector * Ofs.Y, R);
	SetActorScale3D(FVector(W / 100.f, Hh / 100.f, 1.f));
	Glow = Light;
	if (Light)
	{
		GlowBase = Light->Intensity;
		Light->SetLightColor(FLinearColor(0.50f, 0.65f, 1.f));
	}
	bPlaced = true;
	UE_LOG(LogTemp, Display, TEXT("DVOR_SCREEN placed on %s at %s front=%s size=%.0fx%.0f light=%s"), *GetNameSafe(Monitor->GetOwner()), *GetActorLocation().ToString(), *Front.ToString(), W, Hh, Light ? *Light->GetOwner()->GetName() : TEXT("none"));
}

void ADvorMatrixScreen::Tick(float Dt)
{
	Super::Tick(Dt);
	Time += Dt;
	// stage 16z: wait until the player actually looks at the CRT (or ~6 s nearby), type the text ONCE, then leave it with a blinking cursor.
	APawn* Pw0 = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!bStarted)
	{
		bool bSeen = false, bNear0 = !Pw0;
		if (Pw0)
		{
			bNear0 = FVector::Dist(Pw0->GetActorLocation(), GetActorLocation()) < ActiveDistance;
			if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
			{
				FVector CL; FRotator CR; PC->GetPlayerViewPoint(CL, CR);
				const FVector To = GetActorLocation() - CL;
				bSeen = To.Size() < 600.f && FVector::DotProduct(CR.Vector(), To.GetSafeNormal()) > 0.8f;
			}
		}
		if (bNear0) NearT += Dt;
		if (bSeen || NearT > 6.f || FParse::Param(FCommandLine::Get(), TEXT("DvorScreenNow"))) { bStarted = true; NextChar = bSeen ? 0.6f : 0.f; PageT = 0.f; }
	}
	const bool bLast = Page == Pages.Num() - 1;
	PageT += Dt;
	if (!bStarted) {}
	else if (Phase == 0)
	{
		const FString& P = Pages[Page];
		if (bLast && !bTypeOnce) { if (Typed < P.Len()) { TotalTyped += P.Len() - Typed; Typed = P.Len(); bDirty = true; } Phase = 1; PageT = 0.f; }
		else
		{
			NextChar -= Dt;
			while (NextChar <= 0.f && Typed < P.Len())
			{
				++Typed; ++TotalTyped; bDirty = true;
				const TCHAR Ch = P[Typed - 1];
				NextChar += (1.f / FMath::Max(CharsPerSecond, 1.f)) * Rng.FRandRange(0.55f, 1.6f) + ((Ch == TEXT(',') || Ch == TEXT('.')) ? 0.22f : 0.f);
			}
			if (Typed >= P.Len()) { Phase = 1; PageT = 0.f; }
		}
	}
	else if (bTypeOnce && bLast) {} // done: text stays, cursor blinks
	else if (Phase == 1 && PageT > (bLast ? 4.5f : 2.6f)) { Phase = 2; PageT = 0.f; Typed = 0; bDirty = true; }
	else if (Phase == 2 && PageT > (bLast ? 3.5f : 0.7f)) { Phase = 0; PageT = 0.f; NextChar = 0.6f; Page = (Page + 1) % Pages.Num(); }
	Shown = Pages[Page].Left(Typed);
	const bool bTyping = bStarted && Phase == 0 && Typed > 0;   // solid while typing, blinks when idle
	const bool bC = bTyping || FMath::Fmod(Time, 1.06f) < 0.53f;
	if (bC != bCursor) { bCursor = bC; bDirty = true; }

	// redraw at UpdateHz, only when somebody can see it
	DrawAcc += Dt;
	APawn* Pw = Pw0;
	const bool bNear = !Pw || FVector::Dist(Pw->GetActorLocation(), GetActorLocation()) < ActiveDistance;
	if (RT && bNear && bDirty && DrawAcc >= 1.f / FMath::Max(UpdateHz, 1.f)) { DrawAcc = 0.f; bDirty = false; RT->FastUpdateResource(); }
	const float Fl = 0.96f + 0.04f * FMath::Sin(Time * 61.f) * FMath::Sin(Time * 7.3f);
	if (MID) MID->SetScalarParameterValue(TEXT("Flicker"), Fl);
	if (URectLightComponent* L = Glow.Get())
	{
		const float Amount = Shown.Len() / 24.f;
		L->SetIntensity(GlowBase * (0.55f + 0.45f * FMath::Clamp(Amount, 0.f, 1.f)) * Fl);
	}
}

void ADvorMatrixScreen::OnDraw(UCanvas* C, int32 W, int32 H)
{
	if (!C) return;
	++Draws;
	UFont* F = Font ? Font.Get() : (GEngine ? GEngine->GetMediumFont() : nullptr);
	if (TextScale <= 0.f && F)
	{
		float LW = 1.f;
		for (const FString& P : Pages) { float TW = 0.f, TH = 0.f; C->TextSize(F, P + TEXT("_"), TW, TH, 1.f, 1.f); LW = FMath::Max(LW, TW); }
		TextScale = FMath::Clamp(W * 0.86f / LW, 0.5f, 6.f);
		UE_LOG(LogTemp, Display, TEXT("DVOR_SCREEN font=%s fit scale=%.2f longest=%.0fpx rt=%dx%d"), *GetNameSafe(F), TextScale, LW, W, H);
	}
	const float Sc = TextScale > 0.f ? TextScale : 1.55f;
	if (FParse::Param(FCommandLine::Get(), TEXT("DvorScreenTest")))
	{
		// orientation test card: red top-left, blue bottom-right, white bar along the top
		FCanvasTileItem A(FVector2D(0, 0), FVector2D(W * 0.25f, H * 0.25f), FLinearColor::Red); C->DrawItem(A);
		FCanvasTileItem B(FVector2D(W * 0.75f, H * 0.75f), FVector2D(W * 0.25f, H * 0.25f), FLinearColor::Blue); C->DrawItem(B);
		FCanvasTileItem T(FVector2D(W * 0.3f, 0), FVector2D(W * 0.4f, H * 0.06f), FLinearColor::White); C->DrawItem(T);
	}
	const float X0 = W * 0.075f, Y0 = H * 0.11f;
	if (F)
	{
		const FLinearColor Green(0.30f, 1.f, 0.42f, 1.f);
		// soft phosphor bleed, then the crisp line
		for (const FVector2D& Off : { FVector2D(-1.5f, 0.f), FVector2D(1.5f, 0.f), FVector2D(0.f, 1.5f) })
		{
			FCanvasTextItem G(FVector2D(X0, Y0) + Off, FText::FromString(Shown), F, FLinearColor(0.1f, 0.6f, 0.2f, 0.22f));
			G.Scale = FVector2D(Sc, Sc); G.BlendMode = SE_BLEND_Translucent; C->DrawItem(G);
		}
		FCanvasTextItem T(FVector2D(X0, Y0), FText::FromString(Shown), F, Green);
		T.Scale = FVector2D(Sc, Sc); T.BlendMode = SE_BLEND_Translucent; C->DrawItem(T);
		if (bCursor)
		{
			float TW = 0.f, TH = 0.f;
			C->TextSize(F, Shown, TW, TH, Sc, Sc);
			float MW = 0.f, MH = 0.f;
			C->TextSize(F, TEXT("M"), MW, MH, Sc, Sc);
			FCanvasTileItem Cur(FVector2D(X0 + TW + 2.f, Y0 + MH * 0.08f), FVector2D(MW * 0.8f, MH * 0.86f), Green);
			Cur.BlendMode = SE_BLEND_Translucent; C->DrawItem(Cur);
		}
	}
	// scanlines
	for (int32 y = 0; y < H; y += 4)
	{
		FCanvasTileItem L(FVector2D(0.f, (float)y), FVector2D((float)W, 1.f), FLinearColor(0.f, 0.f, 0.f, 0.22f));
		L.BlendMode = SE_BLEND_Translucent; C->DrawItem(L);
	}
}
