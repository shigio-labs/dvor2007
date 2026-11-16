#include "DvorLook.h"
#include "DvorExposureZone.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/BoxComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/LocalLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/SkyLight.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/Level.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"

static TAutoConsoleVariable<int32> CVarLook(TEXT("dvor.look"), 1, TEXT("Realism trial: 0 = the yard as the level is built (a clear dark night), 1 = an overcast dusk in fog (grey haze, lamp halos, a little film grade)."));

// the air
static TAutoConsoleVariable<float> CVarLookFog(TEXT("dvor.look.fog"), 0.28f, TEXT("Look 1: density of the height fog (the level has 0.026). 0.28: half of the view is fog 25 m behind where it starts, nine tenths at 85 m."));
static TAutoConsoleVariable<float> CVarLookStart(TEXT("dvor.look.start"), 500.f, TEXT("Look 1: outdoors the fog begins this far from the eye, cm: what is at hand stays clear, the haze builds up behind it."));
static TAutoConsoleVariable<float> CVarLookStartIn(TEXT("dvor.look.startin"), 2500.f, TEXT("Look 1: the same while the eye is in a room (an exposure zone of the level: flat, stairwell, shop): no haze inside, fog only in what the windows show."));
static TAutoConsoleVariable<float> CVarLookFogR(TEXT("dvor.look.fogr"), 0.162f, TEXT("Look 1: the fog's own colour, red."));
static TAutoConsoleVariable<float> CVarLookFogG(TEXT("dvor.look.fogg"), 0.160f, TEXT("Look 1: the fog's own colour, green."));
static TAutoConsoleVariable<float> CVarLookFogB(TEXT("dvor.look.fogb"), 0.170f, TEXT("Look 1: the fog's own colour, blue (a grey with a trace of cold)."));
static TAutoConsoleVariable<float> CVarLookFogLum(TEXT("dvor.look.foglum"), 0.6f, TEXT("Look 1: brightness of the fog's own colour."));
static TAutoConsoleVariable<float> CVarLookEmit(TEXT("dvor.look.emit"), 0.4f, TEXT("Look 1: the own glow of the fog near the camera, as a share of what makes the near haze as light as the far one."));
static TAutoConsoleVariable<float> CVarLookAlbedo(TEXT("dvor.look.albedo"), 0.9f, TEXT("Look 1: how much of the light that falls on it the fog gives back, 0..1. Real fog gives back nearly all of it. Keep it high: a haze darker than the walls behind it does not hide them, and the air looks clear however dense the fog is."));
static TAutoConsoleVariable<float> CVarLookVolume(TEXT("dvor.look.volume"), 1.f, TEXT("Look 1: 1 = the fog near the camera is lit by the lamps and the sky (volumetric fog), 0 = plain height fog only."));

// the light
static TAutoConsoleVariable<float> CVarLookSky(TEXT("dvor.look.sky"), 1.5f, TEXT("Look 1: intensity of the sky light (the level has 0.7): the grey light of an overcast dusk. Through Lumen it lights the near fog as well as the ground, so it also sets how light the haze is."));
static TAutoConsoleVariable<float> CVarLookSkyR(TEXT("dvor.look.skyr"), 1.0f, TEXT("Look 1: colour of the sky light, red. The sky picture of the level is a blue dawn (blue 1.7 x green); this colour cancels its blue."));
static TAutoConsoleVariable<float> CVarLookSkyG(TEXT("dvor.look.skyg"), 0.80f, TEXT("Look 1: colour of the sky light, green."));
static TAutoConsoleVariable<float> CVarLookSkyB(TEXT("dvor.look.skyb"), 0.49f, TEXT("Look 1: colour of the sky light, blue."));
static TAutoConsoleVariable<float> CVarLookSun(TEXT("dvor.look.sun"), 0.15f, TEXT("Look 1: intensity of the sun / moon (the level has 0.7): under an overcast sky there is next to no direct light."));
static TAutoConsoleVariable<float> CVarLookHalo(TEXT("dvor.look.halo"), 1.0f, TEXT("Look 1: how strongly the yard lamps light the fog around them, against what the level has (1 = as built: the fog being eleven times denser is enough to show their cones)."));
static TAutoConsoleVariable<float> CVarLookLampTemp(TEXT("dvor.look.lamptemp"), 2400.f, TEXT("Look 1: the street and entrance lamps are no colder than this (kelvin; sodium light). 0 = as built."));

// the wet ground
static TAutoConsoleVariable<float> CVarLookMirror(TEXT("dvor.look.mirror"), 0.4f, TEXT("Look 1: how strongly puddles and wet ground mirror the fog at a low angle (Lumen reflections do not see the fog, so without this a puddle is a black hole in a grey evening). 0 = off."));

// the picture
static TAutoConsoleVariable<float> CVarLookBloom(TEXT("dvor.look.bloom"), 0.6f, TEXT("Look 1: bloom of the global post-process volume (the level has 0.3)."));
static TAutoConsoleVariable<float> CVarLookContrast(TEXT("dvor.look.contrast"), 1.03f, TEXT("Look 1: contrast of the picture (the level has 0.96): fog flattens it, this keeps the dark things dark."));
static TAutoConsoleVariable<float> CVarLookEv(TEXT("dvor.look.ev"), 0.f, TEXT("Look 1: brightness of the whole picture outdoors, in stops, on top of what the level has (rooms have their own exposure zones)."));

int32 FDvorLook::Applied = -1;
int32 FDvorLook::Lamps = 0;
float FDvorLook::Indoor = 0.f;

namespace
{
	struct FLamp { TWeakObjectPtr<ULocalLightComponent> C; float Vol = 0.f, Temp = 6500.f; bool bStreet = false; };
	struct FState
	{
		TWeakObjectPtr<UWorld> World;
		TWeakObjectPtr<UExponentialHeightFogComponent> Fog;
		TWeakObjectPtr<USkyLightComponent> Sky;
		TWeakObjectPtr<UDirectionalLightComponent> Sun;
		TWeakObjectPtr<APostProcessVolume> PP;
		TWeakObjectPtr<UMaterialParameterCollection> Weather;
		// the numbers the level was built with
		float FogDensity = 0.f, FogMaxOpacity = 0.f, FogStart = 0.f, FogScatter = 0.f, FogExtinction = 0.f, FogVolDist = 0.f, FogNear = 0.f;
		FLinearColor FogLum = FLinearColor::Black, FogEmit = FLinearColor::Black;
		FColor FogAlbedo = FColor::White;
		bool bFogVol = false;
		float SkyI = 0.f; FLinearColor SkyC = FLinearColor::White;
		float SunI = 0.f;
		FPostProcessSettings PPSaved;
		TArray<FLamp> Lamps;
		TArray<TWeakObjectPtr<ADvorExposureZone>> Rooms;
		int32 Ticks = 0;
		float Sig = -1.f, LastTime = -1.f;
		bool bFound = false;
	} GLook;

	void Find(UWorld* W)
	{
		GLook = FState();
		GLook.World = W;
		for (TActorIterator<AExponentialHeightFog> It(W); It; ++It)
			if (UExponentialHeightFogComponent* C = It->GetComponent())
			{
				GLook.Fog = C;
				GLook.FogDensity = C->FogDensity; GLook.FogMaxOpacity = C->FogMaxOpacity; GLook.FogStart = C->StartDistance; GLook.FogLum = C->FogInscatteringLuminance;
				GLook.bFogVol = C->bEnableVolumetricFog; GLook.FogScatter = C->VolumetricFogScatteringDistribution; GLook.FogExtinction = C->VolumetricFogExtinctionScale;
				GLook.FogVolDist = C->VolumetricFogDistance; GLook.FogAlbedo = C->VolumetricFogAlbedo; GLook.FogEmit = C->VolumetricFogEmissive; GLook.FogNear = C->VolumetricFogNearFadeInDistance;
				break;
			}
		for (TActorIterator<ASkyLight> It(W); It; ++It)
			if (USkyLightComponent* C = It->GetLightComponent())
			{
				GLook.Sky = C; GLook.SkyI = C->Intensity; GLook.SkyC = C->GetLightColor();
				break;
			}
		for (TActorIterator<ADirectionalLight> It(W); It; ++It)
			if (UDirectionalLightComponent* C = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
			{
				GLook.Sun = C; GLook.SunI = C->Intensity;
				break;
			}
		// the level's own global volume (the screen filter spawns another one at run time, into the persistent level)
		for (TActorIterator<APostProcessVolume> It(W); It; ++It)
			if (It->bUnbound && It->GetLevel() != W->PersistentLevel)
			{
				GLook.PP = *It; GLook.PPSaved = It->Settings;
				break;
			}
		// the weather collection the surface materials read; the look writes one value into it: the fog a wet surface mirrors
		GLook.Weather = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Dvor2007/Materials/Master/MPC_Dvor_Weather.MPC_Dvor_Weather"));
		GLook.bFound = GLook.Fog.IsValid();
	}

	/** The yard's lamps and the room boxes can come with a level that loads later: looked for again every two seconds. */
	bool FindLampsAndRooms(UWorld* W)
	{
		TArray<FLamp> Now;
		GLook.Rooms.Reset();
		for (TActorIterator<AActor> It(W); It; ++It)
		{
			if (ADvorExposureZone* Z = Cast<ADvorExposureZone>(*It)) { GLook.Rooms.Add(Z); continue; }
			const ULevel* L = It->GetLevel();
			if (!L || !L->GetOuter() || L->GetOuter()->GetName() != TEXT("L_Courtyard")) continue;
			TInlineComponentArray<ULocalLightComponent*> Cs(*It);
			for (ULocalLightComponent* C : Cs)
			{
				// a street or entrance lamp: a spot, or a wide point light, that takes its colour from a temperature
				FLamp N{ C, C->VolumetricScatteringIntensity, C->Temperature, C->bUseTemperature && (C->IsA<USpotLightComponent>() || C->AttenuationRadius >= 1000.f) };
				for (const FLamp& Old : GLook.Lamps) if (Old.C.Get() == C) { N = Old; break; }   // keep the built numbers of a lamp already held
				Now.Add(N);
			}
		}
		const bool bChanged = Now.Num() != GLook.Lamps.Num();
		GLook.Lamps = MoveTemp(Now);
		return bChanged;
	}

	/** The eye is in a room: inside one of the level's exposure zones (flat, stairwell, shop). */
	bool EyeInRoom(UWorld* W)
	{
		const APlayerController* PC = W->GetFirstPlayerController();
		if (!PC) return false;
		FVector Eye = FVector::ZeroVector;
		if (PC->PlayerCameraManager) Eye = PC->PlayerCameraManager->GetCameraLocation();
		else if (const APawn* Pawn = PC->GetPawn()) Eye = Pawn->GetActorLocation();
		else return false;
		for (const TWeakObjectPtr<ADvorExposureZone>& R : GLook.Rooms)
		{
			const ADvorExposureZone* Z = R.Get();
			if (!Z || !Z->Box) continue;
			const FVector P = Z->Box->GetComponentTransform().InverseTransformPosition(Eye).GetAbs();
			const FVector E = Z->Box->GetUnscaledBoxExtent();
			if (P.X <= E.X && P.Y <= E.Y && P.Z <= E.Z) return true;
		}
		return false;
	}

	/**
	 * What depends on where the eye is. Outdoors the fog begins close to the eye and the picture has the look's grade; in a
	 * room the fog begins far behind the walls and the picture is exactly the level's own (the rooms, the scene at the till
	 * among them, are not part of this trial).
	 */
	void ApplyPlace(bool On)
	{
		const float Out = On ? 1.f - FMath::SmoothStep(0.f, 1.f, FDvorLook::Indoor) : 0.f;   // 1 = outdoors with the look on
		if (UExponentialHeightFogComponent* C = GLook.Fog.Get())
		{
			const float Start = FMath::Lerp(CVarLookStartIn.GetValueOnGameThread(), CVarLookStart.GetValueOnGameThread(), Out);
			C->SetStartDistance(On ? Start : GLook.FogStart);
			C->SetVolumetricFogNearFadeInDistance(On ? Start * 0.8f : GLook.FogNear);
		}
		if (APostProcessVolume* V = GLook.PP.Get())
		{
			V->Settings = GLook.PPSaved;
			if (Out > 0.f)
			{
				// from what the level has (or the engine's default where the level sets nothing) to the look, by "Out"
				const FPostProcessSettings Def;
				const FPostProcessSettings& B = GLook.PPSaved;
				FPostProcessSettings& S = V->Settings;
				auto Mix4 = [Out](const FVector4& From, const FVector4& To) { return From + (To - From) * Out; };
				S.BloomIntensity = FMath::Lerp(B.bOverride_BloomIntensity ? B.BloomIntensity : Def.BloomIntensity, CVarLookBloom.GetValueOnGameThread(), Out);
				S.bOverride_BloomIntensity = true;
				S.VignetteIntensity = FMath::Lerp(B.bOverride_VignetteIntensity ? B.VignetteIntensity : Def.VignetteIntensity, 0.32f, Out);
				S.bOverride_VignetteIntensity = true;
				S.ColorSaturation = Mix4(B.bOverride_ColorSaturation ? B.ColorSaturation : Def.ColorSaturation, FVector4(0.9, 0.9, 0.9, 1.0));
				S.bOverride_ColorSaturation = true;
				const double Ct = CVarLookContrast.GetValueOnGameThread();
				S.ColorContrast = Mix4(B.bOverride_ColorContrast ? B.ColorContrast : Def.ColorContrast, FVector4(Ct, Ct, Ct, 1.0));
				S.bOverride_ColorContrast = true;
				// a trace of cold in the shadows, a little warmth in the lights: grey air against sodium lamps
				S.ColorGainShadows = Mix4(B.bOverride_ColorGainShadows ? B.ColorGainShadows : Def.ColorGainShadows, FVector4(0.99, 1.0, 1.02, 1.0));
				S.bOverride_ColorGainShadows = true;
				S.ColorGainHighlights = Mix4(B.bOverride_ColorGainHighlights ? B.ColorGainHighlights : Def.ColorGainHighlights, FVector4(1.04, 1.0, 0.95, 1.0));
				S.bOverride_ColorGainHighlights = true;
				S.AutoExposureBias = (B.bOverride_AutoExposureBias ? B.AutoExposureBias : Def.AutoExposureBias) + CVarLookEv.GetValueOnGameThread() * Out;
				S.bOverride_AutoExposureBias = true;
			}
		}
	}

	void Apply(int32 Mode)
	{
		const bool On = Mode > 0;
		if (UExponentialHeightFogComponent* C = GLook.Fog.Get())
		{
			const float Lum = CVarLookFogLum.GetValueOnGameThread(), Emit = CVarLookEmit.GetValueOnGameThread();
			const float Density = CVarLookFog.GetValueOnGameThread();
			const FLinearColor Col = FLinearColor(CVarLookFogR.GetValueOnGameThread(), CVarLookFogG.GetValueOnGameThread(), CVarLookFogB.GetValueOnGameThread()) * Lum;   // the grey of an overcast dusk
			const uint8 Alb = (uint8)FMath::Clamp(FMath::RoundToInt(CVarLookAlbedo.GetValueOnGameThread() * 255.f), 1, 255);
			C->SetFogDensity(On ? Density : GLook.FogDensity);
			C->SetFogInscatteringColor(On ? Col : GLook.FogLum);
			C->SetFogMaxOpacity(On ? 0.93f : GLook.FogMaxOpacity);
			C->SetVolumetricFog(On ? CVarLookVolume.GetValueOnGameThread() > 0.5f : GLook.bFogVol);
			C->SetVolumetricFogScatteringDistribution(On ? 0.55f : GLook.FogScatter);
			C->SetVolumetricFogExtinctionScale(On ? 1.f : GLook.FogExtinction);
			C->SetVolumetricFogDistance(On ? 7000.f : GLook.FogVolDist);
			C->SetVolumetricFogAlbedo(On ? FColor(Alb, Alb, Alb) : GLook.FogAlbedo);
			// the haze's own glow: a thick layer of fog that emits E per centimetre and thins the view by S per centimetre ends
			// at the brightness E / S, so E = colour x S makes the near, volumetric fog as light as the far one (the engine
			// takes the density per 1000 units and the emissive per 10000)
			C->SetVolumetricFogEmissive(On ? Col * (Density * 10.f * Emit) : GLook.FogEmit);
		}
		ApplyPlace(On);
		if (USkyLightComponent* C = GLook.Sky.Get())
		{
			// With Lumen the near fog takes the sky light and the bounced light at full strength, whatever the light's own
			// "volumetric scattering" says: the sky's intensity and colour set the haze as well as the ground.
			C->SetIntensity(On ? CVarLookSky.GetValueOnGameThread() : GLook.SkyI);
			C->SetLightColor(On ? FLinearColor(CVarLookSkyR.GetValueOnGameThread(), CVarLookSkyG.GetValueOnGameThread(), CVarLookSkyB.GetValueOnGameThread()) : GLook.SkyC);
		}
		if (UDirectionalLightComponent* C = GLook.Sun.Get()) C->SetIntensity(On ? CVarLookSun.GetValueOnGameThread() : GLook.SunI);
		const float Halo = CVarLookHalo.GetValueOnGameThread(), LampTemp = CVarLookLampTemp.GetValueOnGameThread();
		for (const FLamp& L : GLook.Lamps)
			if (ULocalLightComponent* C = L.C.Get())
			{
				C->SetVolumetricScatteringIntensity(On ? FMath::Max(L.Vol, 0.8f) * Halo : L.Vol);
				if (L.bStreet) C->SetTemperature(On && LampTemp > 0.f ? FMath::Min(L.Temp, LampTemp) : L.Temp);
			}
		if (UMaterialParameterCollection* M = GLook.Weather.Get())
			if (UWorld* W = GLook.World.Get())
			{
				// about what deep fog looks like to the eye: its own colour plus the light of the sky and the lamps in it
				// (taken a little warm: most of what a puddle of the yard mirrors is fog lit by sodium lamps, and a cold grey
				// patch in an orange evening reads as blue)
				const float Lum = (CVarLookFogR.GetValueOnGameThread() + CVarLookFogG.GetValueOnGameThread() + CVarLookFogB.GetValueOnGameThread()) / 3.f;
				const FLinearColor Fog = FLinearColor(1.08f, 1.f, 0.90f) * (Lum * CVarLookFogLum.GetValueOnGameThread() * 2.5f * FMath::Max(0.f, CVarLookMirror.GetValueOnGameThread()));
				UKismetMaterialLibrary::SetVectorParameterValue(W, M, TEXT("FogMirror"), On ? Fog : FLinearColor::Black);
			}
		FDvorLook::Applied = Mode;
		FDvorLook::Lamps = GLook.Lamps.Num();
		UE_LOG(LogTemp, Display, TEXT("DVOR_LOOK mode=%d fog=%d sky=%d sun=%d pp=%d lamps=%d rooms=%d density=%.3f start=%.0f"), Mode, GLook.Fog.IsValid() ? 1 : 0, GLook.Sky.IsValid() ? 1 : 0,
			GLook.Sun.IsValid() ? 1 : 0, GLook.PP.IsValid() ? 1 : 0, GLook.Lamps.Num(), GLook.Rooms.Num(), GLook.Fog.IsValid() ? GLook.Fog->FogDensity : -1.f, GLook.Fog.IsValid() ? GLook.Fog->StartDistance : -1.f);
	}
}

float FDvorLook::FogDensityNow() { return GLook.Fog.IsValid() ? GLook.Fog->FogDensity : -1.f; }
float FDvorLook::FogStartNow() { return GLook.Fog.IsValid() ? GLook.Fog->StartDistance : -1.f; }
float FDvorLook::SkyIntensityNow() { return GLook.Sky.IsValid() ? GLook.Sky->Intensity : -1.f; }

void FDvorLook::Tick(UWorld* W)
{
	if (!W || !W->IsGameWorld()) return;
	if (GLook.World.Get() != W || !GLook.bFound) { Find(W); if (!GLook.bFound) return; Applied = -1; }
	bool bDirty = false;
	if (GLook.Ticks++ % 8 == 0) bDirty = FindLampsAndRooms(W);
	const int32 Want = CVarLook.GetValueOnGameThread();
	// in a room the fog steps back behind the walls, over a little more than a second (at once on the first look)
	const float Now = W->GetTimeSeconds(), Target = EyeInRoom(W) ? 1.f : 0.f, Was = Indoor;
	Indoor = GLook.LastTime < 0.f ? Target : FMath::FInterpConstantTo(Indoor, Target, FMath::Clamp(Now - GLook.LastTime, 0.f, 1.f), 1.f / 1.2f);
	GLook.LastTime = Now;
	// one number for "what is asked for": the switch and every tuning value
	const float Sig = Want * 1000.f + CVarLookFog.GetValueOnGameThread() * 37.f + CVarLookFogLum.GetValueOnGameThread() * 11.f + CVarLookSky.GetValueOnGameThread() * 7.f
		+ CVarLookSun.GetValueOnGameThread() * 5.f + CVarLookHalo.GetValueOnGameThread() * 3.f + CVarLookBloom.GetValueOnGameThread() * 2.f
		+ CVarLookVolume.GetValueOnGameThread() * 13.f + CVarLookEmit.GetValueOnGameThread() * 17.f + CVarLookLampTemp.GetValueOnGameThread() * 0.001f
		+ CVarLookStart.GetValueOnGameThread() * 0.01f + CVarLookStartIn.GetValueOnGameThread() * 0.003f + CVarLookFogR.GetValueOnGameThread() * 19.f
		+ CVarLookFogG.GetValueOnGameThread() * 23.f + CVarLookFogB.GetValueOnGameThread() * 29.f + CVarLookContrast.GetValueOnGameThread() * 31.f
		+ CVarLookSkyR.GetValueOnGameThread() * 41.f + CVarLookSkyG.GetValueOnGameThread() * 43.f + CVarLookSkyB.GetValueOnGameThread() * 47.f
		+ CVarLookAlbedo.GetValueOnGameThread() * 71.f + CVarLookEv.GetValueOnGameThread() * 73.f + CVarLookMirror.GetValueOnGameThread() * 79.f;
	if (!bDirty && Applied == Want && FMath::IsNearlyEqual(Sig, GLook.Sig, 1e-4f))
	{
		if (Want > 0 && Indoor != Was) ApplyPlace(true);
		return;
	}
	if (Applied < 0 && Want == 0 && !bDirty) { Applied = 0; GLook.Sig = Sig; return; }   // the level as built: nothing to touch
	GLook.Sig = Sig;
	Apply(Want);
}
