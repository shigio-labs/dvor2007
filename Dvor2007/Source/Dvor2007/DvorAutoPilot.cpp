#include "DvorAutoPilot.h"
#include "DvorLook.h"
#include "DvorModels.h"
#include "DvorTv.h"
#include "DvorCharacter.h"
#include "DvorPrologue.h"
#include "DvorMeleeKit.h"
#include "DvorShop.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundWave.h"
#include "DvorEnemy.h"
#include "DvorBlendAnim.h"
#include "Components/SkeletalMeshComponent.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/GameUserSettings.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/PlatformTime.h"
#include "RenderCore.h"
#include "RHI.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonWriter.h"
#include "Serialization/JsonSerializer.h"
#include "HAL/IConsoleManager.h"
#include "DvorDoor.h"
#include "DvorSwitch.h"
#include "DvorSeat.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Camera/CameraComponent.h"
#include "Camera/CameraActor.h"
#include "HAL/PlatformMemory.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Engine/OverlapResult.h"
#include "DvorRain.h"
#include "DvorOutbreak.h"
#include "EngineUtils.h"
#include "DvorTrafficCar.h"
#include "DvorPedestrian.h"
#include "DvorGore.h"
#include "DvorDismember.h"
#include "DvorHorde.h"
#include "DvorHands.h"
#include "DvorDrivableCar.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "UnrealClient.h"
#include "Camera/PlayerCameraManager.h"
#include "DvorWorldSetup.h"
#include "DvorKnockable.h"
#include "DvorMatrixScreen.h"
#include "DvorBloodFX.h"
#include "DvorThrownBottle.h"
#include "DvorOpening.h"
#include "DvorScenes.h"
#include "DvorDesktop.h"
#include "DvorAnimal.h"
#include "DvorYardLife.h"
#include "DvorHUD.h"
#include "DvorCaptiveRig.h"
#include "DvorStake.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

static int32 DvorShaderJobs()
{
#if WITH_EDITOR
	return GShaderCompilingManager ? GShaderCompilingManager->GetNumRemainingJobs() : 0;
#else
	return 0;
#endif
}

ADvorAutoPilot::ADvorAutoPilot()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	SetActorTickEnabled(true);
}

void ADvorAutoPilot::Log(const FString& S)
{
	UE_LOG(LogTemp, Display, TEXT("DVOR_AUTO %s"), *S);
	Lines.Add(S);
}

void ADvorAutoPilot::BeginPlay()
{
	Super::BeginPlay();
	Report = MakeShared<FJsonObject>();
	Report->SetStringField(TEXT("scenario"), Scenario);
	if (OutDir.IsEmpty()) OutDir = FPaths::ProjectSavedDir() / TEXT("DvorAuto");
	LastReal = FPlatformTime::Seconds();
	if (GEngine)
	{
		GEngine->Exec(GetWorld(), TEXT("t.MaxFPS 0"));
		GEngine->Exec(GetWorld(), TEXT("r.VSync 0"));
		GEngine->Exec(GetWorld(), TEXT("r.GPUStatsEnabled 1"));
	}
	TSharedPtr<FJsonObject> Set = MakeShared<FJsonObject>();
	if (UGameUserSettings* G = UGameUserSettings::GetGameUserSettings())
	{
		Set->SetNumberField(TEXT("overall_scalability"), G->GetOverallScalabilityLevel());
		Set->SetStringField(TEXT("screen_resolution"), G->GetScreenResolution().ToString());
	}
	auto CV = [&](const TCHAR* N) { if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(N)) Set->SetStringField(N, V->GetString()); };
	CV(TEXT("r.ScreenPercentage")); CV(TEXT("r.AntiAliasingMethod")); CV(TEXT("r.DynamicGlobalIlluminationMethod")); CV(TEXT("r.Lumen.HardwareRayTracing"));
	CV(TEXT("r.Shadow.Virtual.Enable")); CV(TEXT("r.Nanite")); CV(TEXT("sg.ShadowQuality")); CV(TEXT("sg.GlobalIlluminationQuality")); CV(TEXT("sg.PostProcessQuality"));
	CV(TEXT("r.VSync")); CV(TEXT("t.MaxFPS")); CV(TEXT("r.VolumetricFog"));
	Set->SetStringField(TEXT("rhi"), GDynamicRHI ? GDynamicRHI->GetName() : TEXT("?"));
	Set->SetStringField(TEXT("adapter"), GRHIAdapterName);
	Report->SetObjectField(TEXT("settings"), Set);
	Log(FString::Printf(TEXT("start scenario=%s adapter=%s"), *Scenario, *GRHIAdapterName));
}

ADvorCharacter* ADvorAutoPilot::Pawn() const
{
	return Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
}

ADvorDrivableCar* ADvorAutoPilot::FindCar(const FString& Label) const
{
	if (ADvorCharacter* P = Pawn()) if (P->GetCar() && Label.IsEmpty()) return P->GetCar();
	if (TestCar.IsValid() && (Label.IsEmpty() || TestCar->GetActorNameOrLabel() == Label)) return TestCar.Get();
	for (TActorIterator<ADvorDrivableCar> It(GetWorld()); It; ++It)
		if (Label.IsEmpty() || It->GetActorNameOrLabel() == Label) return *It;
	return nullptr;
}

void ADvorAutoPilot::Go(int32 NewPhase)
{
	Log(FString::Printf(TEXT("phase %d -> %d after %.1fs (shader jobs %d)"), Phase, NewPhase, PhaseT, DvorShaderJobs()));
	Phase = NewPhase; PhaseT = 0.f; Stable = 0.f; Step = 0; StepT = 0.f;
}

bool ADvorAutoPilot::Warm(float RealDt, float NeedStable, float MaxWait)
{
	Stable = (RealDt < 0.1f && DvorShaderJobs() == 0) ? Stable + RealDt : 0.f;
	return Stable >= NeedStable || PhaseT >= MaxWait;
}

void ADvorAutoPilot::Shot(const FString& Name)
{
	FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(OutDir / Name + TEXT(".png")), true, false);
	Log(TEXT("shot ") + Name);
 if(Name.Contains(TEXT("s22_kick"))&&Pawn())Log(FString::Printf(TEXT("kick_pose foot=%s hip=%s cam=%s"),*Pawn()->Camera->GetComponentTransform().InverseTransformPosition(Pawn()->GetMesh()->GetBoneLocation(TEXT("RightFoot"))).ToString(),*Pawn()->Camera->GetComponentTransform().InverseTransformPosition(Pawn()->GetMesh()->GetBoneLocation(TEXT("Hips"))).ToString(),*Pawn()->Camera->GetComponentLocation().ToString()));
}

void ADvorAutoPilot::BeginMeasure(const FString& Name)
{
	MeasureName = Name; Samples.Reset();
	Log(TEXT("measure begin ") + Name);
}

#include "ContentStreaming.h"
void ADvorAutoPilot::EndMeasure()
{
	TArray<float> Dts;
	double SG = 0, SR = 0, SH = 0, SP = 0, ST = 0;
	for (const FSample& S : Samples) { Dts.Add(S.Dt * 1000.f); SG += S.Game; SR += S.Render; SH += S.RHI; SP += S.GPU; ST += S.Dt; }
	const int32 N = Dts.Num();
	TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
	if (N > 0)
	{
		Dts.Sort();
		O->SetNumberField(TEXT("frames"), N);
		O->SetNumberField(TEXT("seconds"), ST);
		O->SetNumberField(TEXT("avg_fps"), N / ST);
		O->SetNumberField(TEXT("median_ms"), Dts[N / 2]);
		O->SetNumberField(TEXT("p95_ms"), Dts[FMath::Clamp(int32(N * 0.95f), 0, N - 1)]);
		O->SetNumberField(TEXT("p99_ms"), Dts[FMath::Clamp(int32(N * 0.99f), 0, N - 1)]);
		O->SetNumberField(TEXT("max_ms"), Dts[N - 1]);
		O->SetNumberField(TEXT("avg_game_ms"), SG / N);
		O->SetNumberField(TEXT("avg_render_ms"), SR / N);
		O->SetNumberField(TEXT("avg_rhi_ms"), SH / N);
		O->SetNumberField(TEXT("avg_gpu_ms"), SP / N);
	}
	if (ADvorCharacter* P = Pawn()) O->SetStringField(TEXT("pawn_loc"), P->GetActorLocation().ToString());
	O->SetNumberField(TEXT("shader_jobs_end"), DvorShaderJobs());
 O->SetNumberField(TEXT("process_ram_mb"), FPlatformMemory::GetStats().UsedPhysical / 1048576.0);
 const auto& Streamer=IStreamingManager::Get().GetRenderAssetStreamingManager();
 O->SetNumberField(TEXT("stream_pool_mb"),Streamer.GetPoolSize()/1048576.0);
 O->SetNumberField(TEXT("stream_required_mb"),Streamer.GetRequiredPoolSize()/1048576.0);
 O->SetNumberField(TEXT("stream_over_budget_mb"),Streamer.GetMemoryOverBudget()/1048576.0);
	for (const TPair<FString, float>& KV : Num) O->SetNumberField(KV.Key, KV.Value);
	Report->SetObjectField(MeasureName, O);
	FString J; TSharedRef<TJsonWriter<>> W = TJsonWriterFactory<>::Create(&J, 0); FJsonSerializer::Serialize(O.ToSharedRef(), W);
	Log(TEXT("measure ") + MeasureName + TEXT(" ") + J);
	MeasureName.Reset();
}

void ADvorAutoPilot::Finish()
{
	TArray<TSharedPtr<FJsonValue>> L; for (const FString& S : Lines) L.Add(MakeShared<FJsonValueString>(S));
	Report->SetArrayField(TEXT("log"), L);
	FString J; TSharedRef<TJsonWriter<>> W = TJsonWriterFactory<>::Create(&J); FJsonSerializer::Serialize(Report.ToSharedRef(), W);
	const FString File = OutDir / FString::Printf(TEXT("auto_%s.json"), *Scenario);
	FFileHelper::SaveStringToFile(J, *File, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	Log(TEXT("WRITTEN ") + File);
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->ConsoleCommand(TEXT("quit"));
	Phase = 999;
}

void ADvorAutoPilot::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double Now = FPlatformTime::Seconds();
	const float RealDt = float(Now - LastReal); LastReal = Now;
	PhaseT += RealDt; StepT += RealDt;
	if (!MeasureName.IsEmpty())
	{
		FSample S;
		S.Dt = RealDt;
		S.Game = FPlatformTime::ToMilliseconds(GGameThreadTime);
		S.Render = FPlatformTime::ToMilliseconds(GRenderThreadTime);
		S.RHI = FPlatformTime::ToMilliseconds(GRHIThreadTime);
		S.GPU = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0));
		Samples.Add(S);
	}
	if (Phase == 999) return;
	if (Scenario == TEXT("perf")) TickPerf(RealDt);
	else if (Scenario == TEXT("traffic")) TickTraffic(RealDt);
	else if (Scenario == TEXT("hands")) TickHands(RealDt);
	else if (Scenario == TEXT("interact")) TickInteract(RealDt);
	else TickFeatures(RealDt);
}

void ADvorAutoPilot::TickPerf(float RealDt)
{
	ADvorCharacter* P = Pawn();
	if (!P) return;
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	switch (Phase)
	{
	case 0: // warm-up in bed: no hitches > 100 ms and no shader jobs for 12 s (max 300 s)
		if (Warm(RealDt, 12.f, 300.f)) { Report->SetNumberField(TEXT("warm_flat_s"), PhaseT); Go(1); P->DvorTestKey(TEXT("E"), true); }
		break;
	case 1:
		if (Step == 0 && StepT > 0.1f) { P->DvorTestKey(TEXT("E"), false); Step = 1; }
		if (PhaseT > 8.f) { Shot(TEXT("perf_flat")); Go(2); }
		break;
	case 2: // let the screenshot settle, then measure the flat
		if (PhaseT > 3.f) { BeginMeasure(TEXT("flat")); Go(3); }
		break;
	case 3:
		if (PhaseT > MeasureSeconds)
		{
			EndMeasure();
			// Measurement-only relocation to the courtyard (the walk itself is verified separately on foot).
			P->SetActorLocation(FVector(555.f, -4178.f, 100.f), false, nullptr, ETeleportType::TeleportPhysics);
			if (PC) PC->SetControlRotation(FRotator(-4.f, 95.f, 0.f));
			Go(4);
		}
		break;
	case 4:
		if (Warm(RealDt, 10.f, 240.f)) { Report->SetNumberField(TEXT("warm_yard_s"), PhaseT); Shot(TEXT("perf_yard")); Go(5); }
		break;
	case 5:
		if (PhaseT > 3.f) { BeginMeasure(TEXT("yard")); Go(6); }
		break;
	case 6:
		if (PhaseT > MeasureSeconds) { EndMeasure(); Finish(); }
		break;
	}
}

void ADvorAutoPilot::HoldW(bool b)
{
	if (b == bHoldW) return;
	if (ADvorCharacter* P = Pawn()) P->DvorTestKey(TEXT("W"), b);
	bHoldW = b;
}

void ADvorAutoPilot::NextWp() { ++Wi; StepT = 0.f; Best = 1e9f; BestT = 0.f; Step = 0; }

void ADvorAutoPilot::BuildRoute()
{
	auto W = [&](const TCHAR* Op, float A = 0, float B = 0, float C = 0, const TCHAR* S = TEXT("")) { FWp X; X.Op = Op; X.A = A; X.B = B; X.C = C; X.S = S; Wps.Add(X); };
	W(TEXT("warm")); W(TEXT("shot"), 0.3f, 0, 0, TEXT("r01_wake_lying")); W(TEXT("prompt"), 0, 0, 0, TEXT("lying"));
	W(TEXT("key")); W(TEXT("wait_stand")); W(TEXT("look"), -50.f, 0.f); W(TEXT("shot"), 0.8f, 0, 0, TEXT("r02_room_standing"));
	W(TEXT("rain"), 0, 0, 0, TEXT("in_room"));
	// stage8: main room + kitchen camera points (kitchen through the hall doorway x=800 and the corridor)
	W(TEXT("face"), 560, -4500, -8); W(TEXT("shot"), 0.8f, 0, 0, TEXT("r02a_room_main"));
	W(TEXT("goto"), 680, -4870); W(TEXT("goto"), 702, -4985);
	W(TEXT("goto"), 775, -4973); W(TEXT("goto"), 860, -4973); W(TEXT("goto"), 1080, -4975); W(TEXT("goto"), 1060, -4850); W(TEXT("goto"), 1010, -4760);
	W(TEXT("rain"), 0, 0, 0, TEXT("in_kitchen"));
	W(TEXT("face"), 1140, -4700, -14); W(TEXT("shot"), 0.9f, 0, 0, TEXT("r02b_kitchen_run"));
	W(TEXT("face"), 1000, -4540, -16); W(TEXT("shot"), 0.9f, 0, 0, TEXT("r02c_kitchen_table_window"));
	W(TEXT("face"), 840, -4860, -10); W(TEXT("shot"), 0.9f, 0, 0, TEXT("r02d_kitchen_fridge_buffet"));
	W(TEXT("goto"), 1060, -4850); W(TEXT("goto"), 1080, -4975); W(TEXT("goto"), 860, -4973); W(TEXT("goto"), 775, -4973); W(TEXT("goto"), 702, -4985);
	W(TEXT("goto"), 560, -5045);
	W(TEXT("face"), 560, -5108, -5); W(TEXT("prompt"), 0, 0, 0, TEXT("apt_door")); W(TEXT("key")); W(TEXT("sleep"), 1.3f); W(TEXT("doors"), 0, 0, 0, TEXT("apt"));
	W(TEXT("goto"), 560, -5180); W(TEXT("face"), 705, -5520, -28); W(TEXT("shot"), 0.9f, 0, 0, TEXT("r06_stair_top_N680")); W(TEXT("goto"), 705, -5200);
	W(TEXT("goto"), 705, -5535); W(TEXT("goto"), 495, -5545); W(TEXT("goto"), 495, -5185); W(TEXT("goto"), 705, -5185); W(TEXT("goto"), 705, -5535);
	W(TEXT("goto"), 495, -5545); W(TEXT("goto"), 495, -5185); W(TEXT("goto"), 600, -5080); W(TEXT("goto"), 520, -4640);
	W(TEXT("face"), 600, -5150, 14); W(TEXT("shot"), 0.9f, 0, 0, TEXT("r07_lobby_stair_bottom"));
	W(TEXT("face"), 520, -4508, -3); W(TEXT("prompt"), 0, 0, 0, TEXT("entrance")); W(TEXT("key")); W(TEXT("sleep"), 1.5f); W(TEXT("doors"), 0, 0, 0, TEXT("entrance"));
	W(TEXT("goto"), 520, -4410); W(TEXT("goto"), 560, -4150); W(TEXT("look"), 80, -2); W(TEXT("sleep"), 1.0f); W(TEXT("rain"), 0, 0, 0, TEXT("outside"));
	W(TEXT("shot"), 0.8f, 0, 0, TEXT("r03_courtyard_exit"));
	W(TEXT("face"), 520, -4500, 9); W(TEXT("shot"), 0.9f, 0, 0, TEXT("r08_front_entrance"));
	// compacted courtyard loop (new faces: Block_B x=7300, Block_C y=4800)
	// Stage 6 compact yard: island (playground) -> drive along Block C -> drive along Block B -> back to the entrance
	W(TEXT("goto"), 640, -3780); W(TEXT("goto"), 700, -3300); W(TEXT("goto"), 700, -2500); W(TEXT("look"), 90, -4); W(TEXT("shot"), 0.8f, 0, 0, TEXT("r04a_island_playground"));
	W(TEXT("goto"), 700, -1550); W(TEXT("goto"), 250, -1550); W(TEXT("goto"), 250, -900); W(TEXT("look"), 0, -2); W(TEXT("shot"), 0.8f, 0, 0, TEXT("r04_yard_north"));
	W(TEXT("goto"), 2000, -900); W(TEXT("face"), 2000, 0, 7); W(TEXT("shot"), 0.9f, 0, 0, TEXT("r04b_blockC_entrance"));
	W(TEXT("goto"), 3550, -900); W(TEXT("goto"), 3550, -3700); W(TEXT("look"), 160, -2); W(TEXT("shot"), 0.8f, 0, 0, TEXT("r05_yard_east_back"));
	W(TEXT("goto"), 700, -3900); W(TEXT("goto"), 560, -4150); W(TEXT("end"));
}

void ADvorAutoPilot::TickFeatures(float RealDt)
{
	ADvorCharacter* P = Pawn();
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!P || !PC) return;
	if (Wps.Num() == 0) { BuildRoute(); RouteObj = MakeShared<FJsonObject>(); }
	if (Wi >= Wps.Num()) return;
	const FWp& X = Wps[Wi];
	const FVector L = P->GetActorLocation();
	auto RecRoute = [&](const FString& Status)
	{
		TArray<TSharedPtr<FJsonValue>> Arr = Report->HasField(TEXT("route")) ? Report->GetArrayField(TEXT("route")) : TArray<TSharedPtr<FJsonValue>>();
		Arr.Add(MakeShared<FJsonValueString>(FString::Printf(TEXT("%.0f,%.0f %s t=%.1f at %.0f,%.0f,%.0f"), X.A, X.B, *Status, StepT, L.X, L.Y, L.Z)));
		Report->SetArrayField(TEXT("route"), Arr);
	};
	if (X.Op == TEXT("warm")) { if (Warm(RealDt, 10.f, 300.f)) { Report->SetNumberField(TEXT("warm_s"), PhaseT); NextWp(); } return; }
	if (X.Op == TEXT("shot")) { if (StepT >= X.A) { Shot(X.S); NextWp(); } return; }
	if (X.Op == TEXT("prompt")) { Report->SetStringField(TEXT("prompt_") + X.S, P->GetPromptString()); Log(TEXT("prompt ") + X.S + TEXT(" = ") + P->GetPromptString()); NextWp(); return; }
	if (X.Op == TEXT("key"))
	{
		if (Step == 0) { P->DvorTestKey(TEXT("E"), true); Step = 1; return; }
		P->DvorTestKey(TEXT("E"), false); NextWp(); return;
	}
	if (X.Op == TEXT("wait_stand"))
	{
		if (!P->IsLying()) { Report->SetNumberField(TEXT("getup_s"), StepT); Log(FString::Printf(TEXT("stood up after %.2fs"), StepT)); NextWp(); }
		else if (StepT > 10.f) { Log(TEXT("ERROR still lying after 10 s")); Report->SetBoolField(TEXT("getup_failed"), true); NextWp(); }
		return;
	}
	if (X.Op == TEXT("look")) { PC->SetControlRotation(FRotator(X.B, X.A, 0.f)); NextWp(); return; }
	if (X.Op == TEXT("sleep")) { if (StepT >= X.A) NextWp(); return; }
	if (X.Op == TEXT("face"))
	{
		const FVector D(X.A - L.X, X.B - L.Y, 0.f);
		PC->SetControlRotation(FRotator(X.C, D.Rotation().Yaw, 0.f));
		if (StepT > 0.4f) NextWp();
		return;
	}
	if (X.Op == TEXT("doors"))
	{
		TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
		for (TActorIterator<ADvorDoor> It(GetWorld()); It; ++It)
			O->SetStringField(It->GetActorNameOrLabel(), FString::Printf(TEXT("open=%d angle=%.1f"), It->IsOpen() ? 1 : 0, It->GetCurrentAngle()));
		Report->SetObjectField(TEXT("doors_") + X.S, O); NextWp(); return;
	}
	if (X.Op == TEXT("rain"))
	{
		TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
		for (TActorIterator<ADvorRain> It(GetWorld()); It; ++It)
		{
			O->SetNumberField(TEXT("active"), It->GetActiveDropCount());
			O->SetNumberField(TEXT("in_flat"), It->CountLiveDropsInBox(FVector(410, -4920, 680), FVector(790, -4500, 945)));
			O->SetNumberField(TEXT("in_hall"), It->CountLiveDropsInBox(FVector(400, -5116, 680), FVector(800, -4936, 945)));
			O->SetNumberField(TEXT("in_kitchen"), It->CountLiveDropsInBox(FVector(806, -4904, 680), FVector(1164, -4500, 945)));
			O->SetNumberField(TEXT("in_corridor"), It->CountLiveDropsInBox(FVector(800, -5132, 680), FVector(1164, -4920, 945)));
			O->SetNumberField(TEXT("splashes"), It->GetSplashCount());
			O->SetNumberField(TEXT("in_stair"), It->CountLiveDropsInBox(FVector(400, -5600, 0), FVector(800, -5116, 945)));
			O->SetNumberField(TEXT("in_lobby"), It->CountLiveDropsInBox(FVector(400, -5116, 0), FVector(800, -4516, 380)));
			O->SetNumberField(TEXT("under_canopy"), It->CountLiveDropsInBox(FVector(390, -4500, 0), FVector(610, -4360, 278)));
			O->SetNumberField(TEXT("outside_front"), It->CountLiveDropsInBox(FVector(-500, -4480, 0), FVector(1700, -2500, 1500)));
		}
		FString J; TSharedRef<TJsonWriter<>> Wr = TJsonWriterFactory<>::Create(&J, 0); FJsonSerializer::Serialize(O.ToSharedRef(), Wr);
		Log(TEXT("rain ") + X.S + TEXT(" ") + J);
		Report->SetObjectField(TEXT("rain_") + X.S, O); NextWp(); return;
	}
	if (X.Op == TEXT("goto"))
	{
		const FVector D(X.A - L.X, X.B - L.Y, 0.f);
		const float Dist = D.Size();
		if (Dist < 30.f) { HoldW(false); RecRoute(TEXT("ok")); NextWp(); return; }
		if (Dist < Best - 5.f) { Best = Dist; BestT = StepT; }
		if (StepT - BestT > 4.f)
		{
			HoldW(false); ++Stuck; RecRoute(TEXT("STUCK"));
			Log(FString::Printf(TEXT("STUCK before %.0f,%.0f at %s -> flagged relocation (test only)"), X.A, X.B, *L.ToString()));
			P->SetActorLocation(FVector(X.A, X.B, L.Z + 20.f), false, nullptr, ETeleportType::TeleportPhysics);
			NextWp(); return;
		}
		PC->SetControlRotation(FRotator(0.f, D.Rotation().Yaw, 0.f));
		HoldW(true);
		return;
	}
	if (X.Op == TEXT("end"))
	{
		HoldW(false);
		Report->SetNumberField(TEXT("stuck_count"), Stuck);
		Report->SetStringField(TEXT("final_pos"), L.ToString());
		Finish();
	}
}

static FString DvorJson(const TSharedPtr<FJsonObject>& O)
{
	FString J; TSharedRef<TJsonWriter<>> W = TJsonWriterFactory<>::Create(&J, 0); FJsonSerializer::Serialize(O.ToSharedRef(), W); return J;
}

/** Traffic + pedestrian checks: observe, car stops for the player and resumes, player vs pedestrian and car-side collision. Teleports are test-only. */
void ADvorAutoPilot::TickTraffic(float RealDt)
{
	ADvorCharacter* P = Pawn();
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!P || !PC) return;
	TArray<ADvorTrafficCar*> Cars; for (TActorIterator<ADvorTrafficCar> It(GetWorld()); It; ++It) Cars.Add(*It);
	TArray<ADvorPedestrian*> Peds; for (TActorIterator<ADvorPedestrian> It(GetWorld()); It; ++It) Peds.Add(*It);
	const FVector L = P->GetActorLocation();
	auto Snap = [&](const FString& Key)
	{
		TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
		for (ADvorTrafficCar* C : Cars)
			O->SetStringField(C->GetActorNameOrLabel(), FString::Printf(TEXT("pos=%.0f,%.0f,%.0f yaw=%.0f speed=%.0f travelled=%.0f wheel_turns=%.2f expected_turns=%.2f spin_sign=%.0f block=%s stopped_s=%.1f"),
				C->GetActorLocation().X, C->GetActorLocation().Y, C->GetActorLocation().Z, C->GetActorRotation().Yaw, C->GetSpeed(), C->GetTravelled(), C->GetWheelTurns(),
				C->GetTravelled() / (2.f * PI * C->GetWheelRadius()), C->GetSpinSign(), *C->GetBlockReason(), C->GetStoppedSeconds()));
		for (ADvorPedestrian* D : Peds)
			O->SetStringField(D->GetActorNameOrLabel(), FString::Printf(TEXT("pos=%.0f,%.0f,%.0f state=%s walk_anim=%d travelled=%.0f stuck=%d"),
				D->GetActorLocation().X, D->GetActorLocation().Y, D->GetActorLocation().Z, *D->GetState(), D->IsWalkingAnim() ? 1 : 0, D->GetTravelled(), D->GetStuckCount()));
		O->SetStringField(TEXT("player"), L.ToString());
		Report->SetObjectField(Key, O);
		Log(Key + TEXT(" ") + DvorJson(O));
	};
	auto Face = [&](const FVector& W) { const FVector D = W - PC->PlayerCameraManager->GetCameraLocation(); PC->SetControlRotation(D.Rotation()); };
	auto Tp = [&](const FVector& W) { P->SetActorLocation(W, false, nullptr, ETeleportType::TeleportPhysics); };
	const FVector Safe(1000.f, -1500.f, 120.f);
	if (Cars.Num() == 0)   // Stage 6: courtyard traffic removed by design -> only pedestrians are observed
	{
		if (Step == 0) { Tp(FVector(700.f, -2000.f, 120.f)); Step = 1; return; }
		if (Peds.Num() > 0) Face(Peds[0]->GetActorLocation() + FVector(0, 0, 120));
		if (Step == 1 && PhaseT > 8.f) { Shot(TEXT("traffic_none_peds")); Step = 2; }
		if (Step == 2 && PhaseT > 11.f) { Report->SetBoolField(TEXT("traffic_removed_by_design"), true); Report->SetNumberField(TEXT("ped_count"), Peds.Num()); Snap(TEXT("peds_only")); Finish(); }
		return;
	}
	// Continuous car-car gap monitor (0 = boxes overlap).
	if (Phase >= 3 && Cars.Num() > 1)
	{
		float Gap = 1e9f;
		for (int32 i = 0; i < Cars.Num(); ++i)
			for (int32 k = 0; k < Cars.Num(); ++k)
			{
				if (i == k) continue;
				TArray<FVector> Fp; Cars[i]->GetFootprint(Fp);
				for (const FVector& V : Fp) Gap = FMath::Min(Gap, Cars[k]->DistanceToBox(V));
			}
		if (!Num.Contains(TEXT("car_gap_min"))) Num.Add(TEXT("car_gap_min"), Gap);
		if (Gap < Num[TEXT("car_gap_min")]) { Num[TEXT("car_gap_min")] = Gap; Report->SetStringField(TEXT("car_gap_min_at"), FString::Printf(TEXT("phase %d t=%.1f"), Phase, PhaseT)); }
		Report->SetNumberField(TEXT("car_gap_min"), Num[TEXT("car_gap_min")]);
	}
	switch (Phase)
	{
	case 0: if (Warm(RealDt, 10.f, 300.f)) { Report->SetNumberField(TEXT("warm_s"), PhaseT); Report->SetNumberField(TEXT("cars"), Cars.Num()); Report->SetNumberField(TEXT("peds"), Peds.Num()); Go(1); } return;
	case 1: if (Step == 0) { P->DvorTestKey(TEXT("E"), true); Step = 1; } else { P->DvorTestKey(TEXT("E"), false); Go(2); } return;
	case 2:
		if (!P->IsLying()) { Tp(Safe); Snap(TEXT("t0")); Go(3); }
		else if (PhaseT > 10.f) { Log(TEXT("ERROR still lying")); Finish(); }
		return;
	case 3: // observe 24 s from the inner yard
		if (Cars.Num() > 0 && PhaseT < 9.f) Face(Cars[0]->GetActorLocation() + FVector(0, 0, 60));
		if (Peds.Num() > 0 && PhaseT >= 9.f && PhaseT < 16.f) Face(Peds[0]->GetActorLocation() + FVector(0, 0, 120));
		if (Peds.Num() > 1 && PhaseT >= 16.f) Face(Peds[1]->GetActorLocation() + FVector(0, 0, 120));
		if (Step == 0 && PhaseT > 6.f) { Shot(TEXT("traffic_car")); Step = 1; }
		if (Step == 1 && PhaseT > 13.f) { Shot(TEXT("traffic_ped0")); Step = 2; }
		if (Step == 2 && PhaseT > 20.f) { Shot(TEXT("traffic_ped1")); Step = 3; }
		if (PhaseT > 24.f) { Snap(TEXT("observe_24s")); Go(Cars.Num() > 0 ? 4 : 6); }
		return;
	case 4: // stand in front of car 0
	{
		ADvorTrafficCar* C = Cars[0];
		if (Step == 0) { Tp(C->GetPointAhead(1100.f) + FVector(0, 0, 110.f)); Num.Add(TEXT("stop_min_dist"), 1e9f); Step = 1; return; }
		Face(C->GetActorLocation() + FVector(0, 0, 60));
		Num[TEXT("stop_min_dist")] = FMath::Min(Num[TEXT("stop_min_dist")], C->DistanceToBox(L));
		if (Step == 1 && PhaseT > 5.f) { Shot(TEXT("car_stopped_for_player")); Step = 2; }
		if (PhaseT > 9.f)
		{
			TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
			O->SetNumberField(TEXT("min_dist_to_box"), Num[TEXT("stop_min_dist")]);
			O->SetNumberField(TEXT("speed_at_9s"), C->GetSpeed());
			O->SetStringField(TEXT("block_reason"), C->GetBlockReason());
			O->SetNumberField(TEXT("stopped_s"), C->GetStoppedSeconds());
			Report->SetObjectField(TEXT("stop_test"), O);
			Log(TEXT("stop_test ") + DvorJson(O));
			Tp(Safe);
			Go(5);
		}
		return;
	}
	case 5:
		if (PhaseT > 6.f)
		{
			Report->GetObjectField(TEXT("stop_test"))->SetNumberField(TEXT("resumed_speed_6s"), Cars[0]->GetSpeed());
			Log(FString::Printf(TEXT("resume speed %.0f"), Cars[0]->GetSpeed()));
			Go(6);
		}
		return;
	case 6: // walk into pedestrian 0
	{
		if (Peds.Num() == 0) { Go(7); return; }
		ADvorPedestrian* D = Peds[0];
		if (Step == 0) { Tp(D->GetActorLocation() + D->GetActorForwardVector() * 260.f + FVector(0, 0, 10.f)); Num.Add(TEXT("ped_min"), 1e9f); Step = 1; return; }
		Face(D->GetActorLocation() + FVector(0, 0, 100));
		if (PhaseT > 0.5f) HoldW(true);
		Num[TEXT("ped_min")] = FMath::Min(Num[TEXT("ped_min")], FVector::Dist2D(L, D->GetActorLocation()));
		if (PhaseT > 4.5f)
		{
			HoldW(false);
			TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
			O->SetNumberField(TEXT("min_center_dist"), Num[TEXT("ped_min")]);
			O->SetStringField(TEXT("ped_state"), D->GetState());
			O->SetStringField(TEXT("ped"), D->GetActorNameOrLabel());
			Report->SetObjectField(TEXT("ped_collision"), O);
			Log(TEXT("ped_collision ") + DvorJson(O));
			Tp(Safe);
			Go(7);
		}
		return;
	}
	case 7: // walk into the side of a car
	{
		if (Cars.Num() == 0) { Go(8); return; }
		ADvorTrafficCar* C = Cars.Last();
		if (Step == 0) { Tp(C->GetActorLocation() + C->GetActorRightVector() * 330.f + FVector(0, 0, 110.f)); Num.Add(TEXT("side_min"), 1e9f); Step = 1; return; }
		Face(C->GetActorLocation() + FVector(0, 0, 60));
		if (PhaseT > 0.3f) HoldW(true);
		Num[TEXT("side_min")] = FMath::Min(Num[TEXT("side_min")], C->DistanceToBox(L));
		if (PhaseT > 3.5f)
		{
			HoldW(false);
			TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
			O->SetNumberField(TEXT("min_dist_to_box"), Num[TEXT("side_min")]);
			O->SetStringField(TEXT("car"), C->GetActorNameOrLabel());
			Report->SetObjectField(TEXT("car_side_collision"), O);
			Log(TEXT("car_side_collision ") + DvorJson(O));
			Tp(Safe);
			Go(8);
		}
		return;
	}
	case 8:
		if (PhaseT > 2.f) { Snap(TEXT("pre_queue")); Go(Cars.Num() > 1 ? 9 : 11); }
		return;
	case 9: // queue: block car 0 for 40 s, the next car must stop behind it without overlap
	{
		ADvorTrafficCar* C = Cars[0];
		if (Step == 0) { Tp(C->GetPointAhead(1100.f) + FVector(0, 0, 110.f)); Step = 1; return; }
		Face(C->GetActorLocation() + FVector(0, 0, 60));
		if (Step == 1 && PhaseT > 38.f) { Shot(TEXT("car_queue")); Step = 2; }
		if (PhaseT > 40.f)
		{
			TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
			int32 ByCar = 0;
			for (ADvorTrafficCar* K : Cars)
			{
				O->SetStringField(K->GetActorNameOrLabel(), FString::Printf(TEXT("speed=%.0f block=%s stopped_s=%.1f"), K->GetSpeed(), *K->GetBlockReason(), K->GetStoppedSeconds()));
				if (K->GetBlockReason() == TEXT("car")) ++ByCar;
			}
			O->SetNumberField(TEXT("cars_waiting_behind_car"), ByCar);
			O->SetNumberField(TEXT("car_gap_min_so_far"), Num.Contains(TEXT("car_gap_min")) ? Num[TEXT("car_gap_min")] : -1.f);
			Report->SetObjectField(TEXT("queue_test"), O);
			Log(TEXT("queue_test ") + DvorJson(O));
			Tp(Safe);
			Go(10);
		}
		return;
	}
	case 10:
		if (PhaseT > 10.f)
		{
			TSharedPtr<FJsonObject> O = Report->GetObjectField(TEXT("queue_test"));
			FString S; for (ADvorTrafficCar* K : Cars) S += FString::Printf(TEXT("%s=%.0f "), *K->GetActorNameOrLabel(), K->GetSpeed());
			O->SetStringField(TEXT("speeds_10s_after_release"), S);
			Log(TEXT("released ") + S);
			Go(11);
		}
		return;
	case 11:
		if (PhaseT > 1.f) { Snap(TEXT("final")); Finish(); }
		return;
	default: return;
	}
}

// ---------------------------------------------------------------------------------------------
// hands: C = smoke, B = beer. Simulated key events go through PlayerController::InputKey -> Enhanced Input.
void ADvorAutoPilot::BuildHands()
{
	auto W = [&](const TCHAR* Op, const TCHAR* S = TEXT(""), float A = 0, const TCHAR* X = TEXT("")) { FWp P; P.Op = Op; P.S = S; P.A = A; P.X = X; Wps.Add(P); };
	W(TEXT("warm"));
	W(TEXT("tap"), TEXT("C"), 0, TEXT("blocked_lying")); W(TEXT("tap"), TEXT("B"), 0, TEXT("blocked_lying"));
	W(TEXT("check"), TEXT("arms_hidden"));
	W(TEXT("press"), TEXT("E")); W(TEXT("sleep"), TEXT(""), 0.5f);
	W(TEXT("tap"), TEXT("C"), 0, TEXT("blocked_lying"));  // during stand-up animation
	W(TEXT("tap"), TEXT("B"), 0, TEXT("blocked_lying"));
	W(TEXT("wait_stand")); W(TEXT("move_yard")); W(TEXT("sleep"), TEXT(""), 4.f);
	W(TEXT("check"), TEXT("speed_base"));
	// 1) full smoking cycle
	W(TEXT("tap"), TEXT("C"), 0, TEXT("start"));
	W(TEXT("check"), TEXT("hand_offscreen"));      // first frames: hand still below the frame
	W(TEXT("tap"), TEXT("B"), 0, TEXT("busy"));
	// stage 15: +2 s pack phase at the start (pack, pull, take) and a flick at the end
	W(TEXT("until"), TEXT(""), 1.0f); W(TEXT("tap"), TEXT("C"), 0, TEXT("ignored"));  // too early to finish
	W(TEXT("check"), TEXT("pack_visible")); W(TEXT("shot"), TEXT("hands_smoke_pack"));
	W(TEXT("until"), TEXT(""), 1.5f); W(TEXT("shot"), TEXT("hands_smoke_pull"));
	W(TEXT("until"), TEXT(""), 4.7f); W(TEXT("check"), TEXT("flame_on")); W(TEXT("shot"), TEXT("hands_smoke_light"));
	W(TEXT("until"), TEXT(""), 5.6f); W(TEXT("check"), TEXT("lit")); W(TEXT("check"), TEXT("cig_onscreen")); W(TEXT("shot"), TEXT("hands_smoke_drag1"));
	W(TEXT("until"), TEXT(""), 7.8f); W(TEXT("check"), TEXT("flame_off")); W(TEXT("check"), TEXT("fingers_onscreen")); W(TEXT("check"), TEXT("wrist_info")); W(TEXT("shot"), TEXT("hands_smoke_hold"));
	W(TEXT("until"), TEXT(""), 9.9f); W(TEXT("shot"), TEXT("hands_smoke_drag2"));
	W(TEXT("until"), TEXT(""), 11.6f); W(TEXT("shot"), TEXT("hands_smoke_exhale"));
	W(TEXT("until"), TEXT(""), 13.0f); W(TEXT("check"), TEXT("butt")); W(TEXT("shot"), TEXT("hands_smoke_flick"));
	W(TEXT("wait_idle"), TEXT("full"), 16.f);
	W(TEXT("check"), TEXT("arms_hidden")); W(TEXT("check"), TEXT("props_hidden")); W(TEXT("metrics"), TEXT("smoke_full"));
	W(TEXT("check"), TEXT("smokes"), 1);
	W(TEXT("sleep"), TEXT(""), 1.5f); W(TEXT("check"), TEXT("butt_rest"));
	// spam during cooldown
	W(TEXT("tap"), TEXT("C"), 0, TEXT("cooldown")); W(TEXT("tap"), TEXT("C"), 0, TEXT("cooldown")); W(TEXT("tap"), TEXT("C"), 0, TEXT("cooldown"));
	W(TEXT("check"), TEXT("act_none"));
	W(TEXT("sleep"), TEXT(""), 4.3f);
	// 2) early finish with C after the first drag
	W(TEXT("tap"), TEXT("C"), 0, TEXT("start"));
	W(TEXT("until"), TEXT(""), 7.0f); W(TEXT("tap"), TEXT("C"), 0, TEXT("finish_early"));
	W(TEXT("wait_idle"), TEXT("early"), 2.f); W(TEXT("check"), TEXT("smokes"), 2); W(TEXT("check"), TEXT("props_hidden"));
	W(TEXT("sleep"), TEXT(""), 4.3f);
	// 3) sprint interrupt while lighting
	W(TEXT("tap"), TEXT("C"), 0, TEXT("start"));
	W(TEXT("until"), TEXT(""), 4.3f); W(TEXT("press"), TEXT("LeftShift"));
	W(TEXT("wait_idle"), TEXT("sprint_interrupt"), 1.0f); W(TEXT("check"), TEXT("interrupt"), 0, TEXT("sprint"));
	W(TEXT("check"), TEXT("flame_off")); W(TEXT("check"), TEXT("props_hidden")); W(TEXT("check"), TEXT("smokes"), 2);
	W(TEXT("release"), TEXT("LeftShift")); W(TEXT("sleep"), TEXT(""), 4.3f);
	// 4) beer: blocked while smoking was tested above; now a full sip
	W(TEXT("tap"), TEXT("B"), 0, TEXT("start"));
	W(TEXT("tap"), TEXT("C"), 0, TEXT("busy"));
	W(TEXT("until"), TEXT(""), 1.0f); W(TEXT("tap"), TEXT("B"), 0, TEXT("ignored")); W(TEXT("check"), TEXT("bottle_onscreen")); W(TEXT("shot"), TEXT("hands_beer_hold"));
	W(TEXT("until"), TEXT(""), 2.0f); W(TEXT("shot"), TEXT("hands_beer_sip"));
	W(TEXT("wait_idle"), TEXT("beer1"), 6.f); W(TEXT("metrics"), TEXT("beer_full"));
	W(TEXT("check"), TEXT("sips"), 3); W(TEXT("check"), TEXT("speed_bonus")); W(TEXT("check"), TEXT("status_on"));
	W(TEXT("shot"), TEXT("hands_beer_status"));
	W(TEXT("press"), TEXT("LeftShift")); W(TEXT("sleep"), TEXT(""), 0.3f); W(TEXT("check"), TEXT("sprint_bonus")); W(TEXT("release"), TEXT("LeftShift")); W(TEXT("sleep"), TEXT(""), 0.3f);
	W(TEXT("check"), TEXT("speed_bonus"));
	// 5) jump interrupt before the sip completes: no sip, timer not refreshed
	W(TEXT("sleep"), TEXT(""), 1.2f); W(TEXT("save_beer"));
	W(TEXT("tap"), TEXT("B"), 0, TEXT("start"));
	W(TEXT("until"), TEXT(""), 1.2f); W(TEXT("tap"), TEXT("SpaceBar"), 0, TEXT(""));
	W(TEXT("wait_idle"), TEXT("jump_interrupt"), 1.0f); W(TEXT("check"), TEXT("interrupt"), 0, TEXT("jump"));
	W(TEXT("check"), TEXT("sips"), 3); W(TEXT("check"), TEXT("beer_not_refreshed"));
	W(TEXT("sleep"), TEXT(""), 2.0f);
	// 6) second sip refreshes the timer but does not stack the multiplier
	W(TEXT("tap"), TEXT("B"), 0, TEXT("start")); W(TEXT("wait_idle"), TEXT("beer2"), 6.f);
	W(TEXT("check"), TEXT("sips"), 2); W(TEXT("check"), TEXT("beer_refreshed")); W(TEXT("check"), TEXT("speed_bonus"));
	W(TEXT("sleep"), TEXT(""), 1.2f); W(TEXT("tap"), TEXT("B"), 0, TEXT("start")); W(TEXT("wait_idle"), TEXT("beer3"), 6.f);
	W(TEXT("sleep"), TEXT(""), 1.2f); W(TEXT("tap"), TEXT("B"), 0, TEXT("start")); W(TEXT("wait_idle"), TEXT("beer4"), 6.f);
	W(TEXT("check"), TEXT("sips"), 0); W(TEXT("check"), TEXT("speed_bonus"));
	W(TEXT("sleep"), TEXT(""), 1.2f); W(TEXT("tap"), TEXT("B"), 0, TEXT("empty"));
	// 7) expiry -> speed back to base
	W(TEXT("wait_beer0"), TEXT(""), 50.f);
	W(TEXT("check"), TEXT("speed_base")); W(TEXT("check"), TEXT("status_off"));
	W(TEXT("press"), TEXT("LeftShift")); W(TEXT("sleep"), TEXT(""), 0.3f); W(TEXT("check"), TEXT("sprint_base")); W(TEXT("release"), TEXT("LeftShift"));
	W(TEXT("end"));
}

void ADvorAutoPilot::HRecord(const FString& Name, bool bPass, const FString& Detail)
{
	bPass ? ++HPass : ++HFail;
	Log(FString::Printf(TEXT("hands check %s %s %s"), bPass ? TEXT("PASS") : TEXT("FAIL"), *Name, *Detail));
	HChecks.Add(MakeShared<FJsonValueString>(FString::Printf(TEXT("%s %s %s"), bPass ? TEXT("PASS") : TEXT("FAIL"), *Name, *Detail)));
}

bool ADvorAutoPilot::HCheck(const FString& Name, float A, FString& D)
{
	ADvorCharacter* P = Pawn();
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	UDvorHandsComponent* H = P ? P->Hands.Get() : nullptr;
	if (!H || !PC) { D = TEXT("no hands"); return false; }
	const float Spd = P->GetCharacterMovement()->MaxWalkSpeed;
	auto OnScreen = [&](const FVector& W) -> bool {
		FVector2D S; int32 VX = 0, VY = 0; PC->GetViewportSize(VX, VY);
		const bool bOk = PC->ProjectWorldLocationToScreen(W, S, false);
		D = FString::Printf(TEXT("screen=%.0f,%.0f vp=%dx%d proj=%d"), S.X, S.Y, VX, VY, bOk ? 1 : 0);
		return bOk && S.X >= 0 && S.Y >= 0 && S.X <= VX && S.Y <= VY;
	};
	if (Name == TEXT("arms_hidden")) { D = FString::Printf(TEXT("visible=%d"), H->IsArmsVisible() ? 1 : 0); return !H->IsArmsVisible(); }
	if (Name == TEXT("props_hidden")) { D = FString::Printf(TEXT("any=%d"), H->AnyPropVisible() ? 1 : 0); return !H->AnyPropVisible() && !H->IsArmsVisible(); }
	if (Name == TEXT("act_none")) { D = H->GetActName(); return !H->IsBusy(); }
	if (Name == TEXT("hand_offscreen")) { const bool b = OnScreen(H->GetBoneWorld(TEXT("hand_r"))); D += FString::Printf(TEXT(" t=%.2f"), H->GetActTime()); return !b; }
	if (Name == TEXT("hand_onscreen")) return OnScreen(H->GetBoneWorld(TEXT("hand_r")));
	if (Name == TEXT("fingers_onscreen")) { const bool a = OnScreen(H->GetBoneWorld(TEXT("index_02_r"))); const FString D1 = D; const bool b = OnScreen(H->GetBoneWorld(TEXT("middle_02_r"))); D = TEXT("index_02 ") + D1 + TEXT(" middle_02 ") + D; return a && b; }
	if (Name == TEXT("wrist_info")) { const bool b = OnScreen(H->GetBoneWorld(TEXT("hand_r"))); D = FString::Printf(TEXT("(info only, wrist on screen=%d) "), b ? 1 : 0) + D; return true; }
	if (Name == TEXT("cig_onscreen")) return OnScreen(H->CigTipWorld());
	if (Name == TEXT("pack_visible")) { D = FString::Printf(TEXT("props=%d phase=%s male=%d"), H->AnyPropVisible() ? 1 : 0, *H->GetPhaseName(), H->IsMaleArms() ? 1 : 0); return H->AnyPropVisible() && H->GetPhaseName() == TEXT("pull"); }
	if (Name == TEXT("butt")) { D = FString::Printf(TEXT("active=%d"), H->IsButtActive() ? 1 : 0); return H->IsButtActive(); }
	if (Name == TEXT("butt_rest")) { D = FString::Printf(TEXT("active=%d rest=%d"), H->IsButtActive() ? 1 : 0, H->IsButtResting() ? 1 : 0); return H->IsButtResting(); }
	if (Name == TEXT("bottle_onscreen")) return OnScreen(H->BottleMouthWorld());
	if (Name == TEXT("flame_on")) { D = FString::Printf(TEXT("flame=%d"), H->IsFlameOn() ? 1 : 0); return H->IsFlameOn(); }
	if (Name == TEXT("flame_off")) { D = FString::Printf(TEXT("flame=%d"), H->IsFlameOn() ? 1 : 0); return !H->IsFlameOn(); }
	if (Name == TEXT("lit")) { D = FString::Printf(TEXT("lit=%d"), H->IsLit() ? 1 : 0); return H->IsLit(); }
	if (Name == TEXT("smokes")) { D = FString::Printf(TEXT("completed=%d want=%d"), H->SmokesCompleted, int32(A)); return H->SmokesCompleted == int32(A); }
	if (Name == TEXT("sips")) { D = FString::Printf(TEXT("left=%d want=%d completed=%d"), H->GetSipsLeft(), int32(A), H->SipsCompleted); return H->GetSipsLeft() == int32(A); }
	if (Name == TEXT("interrupt")) { D = TEXT("last=") + H->LastInterrupt; return false; }
	if (Name == TEXT("speed_base")) { D = FString::Printf(TEXT("max=%.1f"), Spd); return FMath::IsNearlyEqual(Spd, P->WalkSpeed, 0.5f); }
	if (Name == TEXT("speed_bonus")) { D = FString::Printf(TEXT("max=%.1f want=%.1f mul=%.2f"), Spd, P->WalkSpeed * H->BeerSpeedMul, H->GetSpeedMul()); return FMath::IsNearlyEqual(Spd, P->WalkSpeed * H->BeerSpeedMul, 0.5f); }
	if (Name == TEXT("sprint_bonus")) { D = FString::Printf(TEXT("max=%.1f"), Spd); return FMath::IsNearlyEqual(Spd, P->SprintSpeed * H->BeerSpeedMul, 0.5f); }
	if (Name == TEXT("sprint_base")) { D = FString::Printf(TEXT("max=%.1f"), Spd); return FMath::IsNearlyEqual(Spd, P->SprintSpeed, 0.5f); }
	if (Name == TEXT("status_on")) { D = P->GetStatusString(); return !D.IsEmpty(); }
	if (Name == TEXT("status_off")) { D = P->GetStatusString(); return D.IsEmpty(); }
	if (Name == TEXT("beer_refreshed")) { D = FString::Printf(TEXT("left=%.1f"), H->GetBeerTimeLeft()); return H->GetBeerTimeLeft() > H->BeerDuration - 4.f; }
	if (Name == TEXT("beer_not_refreshed")) { D = FString::Printf(TEXT("left=%.1f saved=%.1f"), H->GetBeerTimeLeft(), HSavedBeer); return H->GetBeerTimeLeft() < HSavedBeer - 0.5f && H->GetBeerTimeLeft() > 0.f; }
	D = TEXT("unknown check"); return false;
}

void ADvorAutoPilot::TickHands(float RealDt)
{
	ADvorCharacter* P = Pawn();
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!P || !PC || !P->Hands) return;
	UDvorHandsComponent* H = P->Hands;
	if (Wps.Num() == 0) BuildHands();
	// timeline logger
	const FString Ph = H->GetActName() + TEXT(":") + H->GetPhaseName();
	if (Ph != HLastPhase)
	{
		HTimeline.Add(MakeShared<FJsonValueString>(FString::Printf(TEXT("%s at act_t=%.2f (wall %.1f)"), *Ph, H->GetActTime(), PhaseT)));
		HLastPhase = Ph;
	}
	if (Wi >= Wps.Num()) return;
	const FWp& X = Wps[Wi];
	if (X.Op == TEXT("warm")) { if (Warm(RealDt, 10.f, 300.f)) { Report->SetNumberField(TEXT("warm_s"), PhaseT); NextWp(); } return; }
	if (X.Op == TEXT("tap"))
	{
		if (Step == 0) { P->LastHandsResult = TEXT("<none>"); P->DvorTestKey(FName(*X.S), true); Step = 1; return; }
		if (Step == 1) { P->DvorTestKey(FName(*X.S), false); Step = 2; return; }
		if (Step < 4) { ++Step; return; }
		if (!X.X.IsEmpty()) HRecord(TEXT("tap_") + X.S, P->LastHandsResult == X.X, FString::Printf(TEXT("got=%s want=%s act=%s t=%.2f"), *P->LastHandsResult, *X.X, *H->GetActName(), H->GetActTime()));
		NextWp(); return;
	}
	if (X.Op == TEXT("press")) { P->DvorTestKey(FName(*X.S), true); NextWp(); return; }
	if (X.Op == TEXT("release")) { P->DvorTestKey(FName(*X.S), false); NextWp(); return; }
	if (X.Op == TEXT("sleep")) { if (StepT >= X.A) NextWp(); return; }
	if (X.Op == TEXT("until")) { if (!H->IsBusy() || H->GetActTime() >= X.A) { if (!H->IsBusy()) Log(TEXT("WARN until: action not running")); NextWp(); } return; }
	if (X.Op == TEXT("shot")) { Shot(X.S); NextWp(); return; }
	if (X.Op == TEXT("check"))
	{
		FString D; bool b = HCheck(X.S, X.A, D);
		if (X.S == TEXT("interrupt")) b = H->LastInterrupt == X.X;
		HRecord(X.S + (X.A != 0 ? FString::Printf(TEXT("_%d"), int32(X.A)) : FString()), b, D);
		NextWp(); return;
	}
	if (X.Op == TEXT("wait_stand"))
	{
		if (!P->IsLying()) { Log(FString::Printf(TEXT("stood up after %.2fs"), StepT)); NextWp(); }
		else if (StepT > 10.f) { HRecord(TEXT("stand"), false, TEXT("still lying")); NextWp(); }
		return;
	}
	if (X.Op == TEXT("move_yard"))
	{
		// test-only relocation to the courtyard (daylight, the route test covers walking there)
		P->SetActorLocation(FVector(560.f, -4150.f, 100.f), false, nullptr, ETeleportType::TeleportPhysics);
		PC->SetControlRotation(FRotator(-2.f, 80.f, 0.f));
		NextWp(); return;
	}
	if (X.Op == TEXT("wait_idle"))
	{
		if (!H->IsBusy())
		{
			Report->SetNumberField(TEXT("dur_") + X.S, StepT);
			Log(FString::Printf(TEXT("hands idle after %.2fs (%s)"), StepT, *X.S));
			NextWp();
		}
		else if (StepT > X.A) { HRecord(TEXT("idle_") + X.S, false, FString::Printf(TEXT("still %s t=%.2f"), *H->GetActName(), H->GetActTime())); NextWp(); }
		return;
	}
	if (X.Op == TEXT("metrics"))
	{
		TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
		for (const TPair<FString, float>& KV : H->Metric) O->SetNumberField(KV.Key, KV.Value);
		Report->SetObjectField(TEXT("metrics_") + X.S, O);
		Log(TEXT("metrics ") + X.S + TEXT(" ") + DvorJson(O));
		NextWp(); return;
	}
	if (X.Op == TEXT("save_beer")) { HSavedBeer = H->GetBeerTimeLeft(); NextWp(); return; }
	if (X.Op == TEXT("wait_beer0"))
	{
		if (H->GetBeerTimeLeft() <= 0.f) { Log(FString::Printf(TEXT("beer effect expired after %.1fs wait"), StepT)); NextWp(); }
		else if (StepT > X.A) { HRecord(TEXT("beer_expiry"), false, FString::Printf(TEXT("left=%.1f"), H->GetBeerTimeLeft())); NextWp(); }
		return;
	}
	if (X.Op == TEXT("end"))
	{
		Report->SetArrayField(TEXT("checks"), HChecks);
		Report->SetArrayField(TEXT("timeline"), HTimeline);
		Report->SetNumberField(TEXT("pass"), HPass);
		Report->SetNumberField(TEXT("fail"), HFail);
		Log(FString::Printf(TEXT("hands summary pass=%d fail=%d"), HPass, HFail));
		Finish();
	}
}

// ---------------------------------------------------------------- stage 9: interact scenario (switches, doors, seats, hands while seated)
static AActor* DvorFindLabel(UWorld* W, const FString& L)
{
	for (TActorIterator<AActor> It(W); It; ++It) if (It->GetActorNameOrLabel() == L) return *It;
	return nullptr;
}

void ADvorAutoPilot::BuildInteract()
{
	FString Path = TEXT("D:/dvor2007_work/scripts/interact_steps.txt");
	FParse::Value(FCommandLine::Get(), TEXT("DvorSteps="), Path);
	TArray<FString> Ls;
	Report->SetStringField(TEXT("steps_file"), Path);
	if (!FFileHelper::LoadFileToStringArray(Ls, *Path)) { Log(TEXT("ERROR no steps file ") + Path); FWp E; E.Op = TEXT("end"); Wps.Add(E); return; }
	for (FString L : Ls)
	{
		L.TrimStartAndEndInline();
		if (L.IsEmpty() || L.StartsWith(TEXT("#"))) continue;
		TArray<FString> F; L.ParseIntoArray(F, TEXT(";"), false);
		FWp X; X.Op = F[0].TrimStartAndEnd();
		if (F.IsValidIndex(1)) X.S = F[1].TrimStartAndEnd();
		if (F.IsValidIndex(2)) X.A = FCString::Atof(*F[2]);
		if (F.IsValidIndex(3)) X.B = FCString::Atof(*F[3]);
		if (F.IsValidIndex(4)) X.C = FCString::Atof(*F[4]);
		if (F.IsValidIndex(5)) X.X = F[5].TrimStartAndEnd();
		Wps.Add(X);
	}
	if (Wps.Num() == 0 || Wps.Last().Op != TEXT("end")) { FWp E; E.Op = TEXT("end"); Wps.Add(E); }
	Log(FString::Printf(TEXT("interact steps=%d from %s"), Wps.Num(), *Path));
}

void ADvorAutoPilot::TickInteract(float RealDt)
{
	ADvorCharacter* P = Pawn();
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!P || !PC || !P->Hands) return;
	UDvorHandsComponent* H = P->Hands;
	if (Wps.Num() == 0) BuildInteract();
	if (Wi >= Wps.Num()) return;
	const FWp& X = Wps[Wi];
	UWorld* W = GetWorld();
	const FVector L = P->GetActorLocation();
	const FVector Cam = P->Camera->GetComponentLocation();
	const FString Id = FString::Printf(TEXT("%03d_"), Wi);
	if(X.Op==TEXT("story_jump")){if(P->Prologue)P->Prologue->DebugJump(X.S);NextWp();return;}
	// stage 37: the new opening
	if(X.Op==TEXT("wait_s37")){
	 // wait until the awakening reaches a phase: A = phase number (UDvorOpening::EPhase), B > 0 = exactly that phase, C = timeout, s,
	 // X = a key to keep held meanwhile (pressed again four times a second: a hold must survive the window losing focus)
	 const int32 Reached=P->Opening?int32(P->Opening->Phase):0;
	 const bool bDone=X.B>0.f?Reached==int32(X.A):Reached>=int32(X.A);
	 const bool bLate=StepT>(X.C>0?X.C:40.f);
	 if(!X.X.IsEmpty())
	 {
	  if(bDone||bLate)P->DvorTestKey(FName(*X.X),false);
	  else if(Step==0||StepT-Num.FindRef(TEXT("s37_hold_at"))>.25f){P->DvorTestKey(FName(*X.X),true);Num.Add(TEXT("s37_hold_at"),StepT);Step=1;}
	 }
	 if(bDone){HRecord(Id+TEXT("wait_s37_")+X.S,true,FString::Printf(TEXT("phase=%d waited=%.2f"),Reached,StepT));NextWp();}
	 else if(bLate){HRecord(Id+TEXT("wait_s37_")+X.S,false,FString::Printf(TEXT("timeout at phase=%d"),Reached));NextWp();}
	 return;
	}
	// stage 38: wait for a moment of the new scenes. S = what: "lines" (A lines of the talk said), "needle" (the doctor is on
	// his way), "bound" (A = 1 tied / 0 free); C = timeout, s
	if(X.Op==TEXT("wait_s38")){
	 auto* S=P->Prologue.Get();const UDvorCaptiveRig* Tie=S?S->Rig.Get():nullptr;
	 bool bDone=false;FString Got;
	 if(X.S==TEXT("lines")){bDone=S&&S->LinesShown>=int32(X.A);Got=FString::Printf(TEXT("lines=%d"),S?S->LinesShown:-1);}
	 else if(X.S==TEXT("needle")){bDone=S&&S->IsNeedle();Got=FString::Printf(TEXT("needle=%d t=%.1f"),bDone?1:0,S?S->GetSceneTime():-1.f);}
	 else if(X.S==TEXT("bound")){bDone=(Tie&&Tie->IsBound())==(X.A>.5f);Got=FString::Printf(TEXT("bound=%d"),Tie&&Tie->IsBound()?1:0);}
	 else if(X.S==TEXT("raccoon")){bDone=S&&S->GetRaccoonT()>=X.A;Got=FString::Printf(TEXT("raccoon_t=%.2f"),S?S->GetRaccoonT():-1.f);}   // stage 38b: the doctor's clock
	 else if(X.S==TEXT("stake")){const UDvorStake* St=S?S->Stake.Get():nullptr;bDone=St&&int32(St->Phase)>=int32(X.A);Got=FString::Printf(TEXT("phase=%d"),St?int32(St->Phase):-1);}   // A = phase of UDvorStake
	 if(bDone||StepT>(X.C>0?X.C:60.f)){HRecord(Id+TEXT("wait_s38_")+X.S,bDone,FString::Printf(TEXT("%s waited=%.2f"),*Got,StepT));NextWp();}
	 return;
	}
	if(X.Op==TEXT("s37_blood")){
	 // blood on the screen as a close hit makes it: A = strength, B = sprays
	 if(P->MeleeKit){P->MeleeKit->ScreenBlood=FMath::Max(P->MeleeKit->ScreenBlood,X.A);P->MeleeKit->AddScreenSplat(X.A,FMath::Max(1,int32(X.B)));}
	 NextWp();return;
	}
	if(X.Op==TEXT("s37_reset")){ADvorHUD::MinSplatCenter=10.f;if(P->MeleeKit)P->MeleeKit->SplatMaxAge=0.f;NextWp();return;}
	// stage 37b: the computer - click a named thing on its screen (S), type an answer (A = key presses), press Enter
	if(X.Op==TEXT("desk_click")){ADvorDesktop* Pc=P->Scenes?P->Scenes->DeskActor.Get():nullptr;const bool Done=Pc&&Pc->ClickSpot(X.S);HRecord(Id+TEXT("desk_click_")+X.S,Done,Done?TEXT("clicked"):TEXT("no such thing on the screen"));NextWp();return;}
	if(X.Op==TEXT("desk_type")){ADvorDesktop* Pc=P->Scenes?P->Scenes->DeskActor.Get():nullptr;
	 // one key press every 0.07 s until the answer is whole, then Enter
	 if(!Pc||StepT>20.f){HRecord(Id+TEXT("desk_type"),false,TEXT("no answer was asked for"));NextWp();return;}
	 if(Pc->WantsEnter()){P->DvorTestKey(TEXT("Enter"),true);P->DvorTestKey(TEXT("Enter"),false);HRecord(Id+TEXT("desk_type"),true,FString::Printf(TEXT("keys=%d replies=%d"),Pc->KeysTyped,Pc->Replies+1));NextWp();return;}
	 if(Pc->WantsKeys()&&StepT-Num.FindRef(TEXT("desk_key_at"))>.07f){static const TCHAR* const Letters[]={TEXT("A"),TEXT("S"),TEXT("D"),TEXT("F"),TEXT("J"),TEXT("K"),TEXT("L"),TEXT("E")};
	  const FName Letter(Letters[Step%8]);P->DvorTestKey(Letter,true);P->DvorTestKey(Letter,false);++Step;Num.Add(TEXT("desk_key_at"),StepT);}
	 return;}
	// stage 37b: wait until no scene holds the hero (C = timeout, s)
	if(X.Op==TEXT("wait_scene")){const bool Free=!P->Scenes||!P->Scenes->Owns();if(Free||StepT>(X.C>0?X.C:15.f)){HRecord(Id+TEXT("wait_scene_")+X.S,Free,FString::Printf(TEXT("waited=%.2f"),StepT));NextWp();}return;}
	if(X.Op==TEXT("rock_until_breakout")){
	 auto* S=P->Prologue.Get();
	 const bool Done=S&&S->Stage==EDvorPrologue::Breakout;
	 if(Done||StepT>10.f){
	  P->DvorTestKey(TEXT("A"),false);P->DvorTestKey(TEXT("D"),false);
	  HRecord(Id+TEXT("rock_keys"),Done,FString::Printf(TEXT("A/D pulses=%d seconds=%.2f"),(Step+1)/2,StepT));NextWp();return;
	 }
	 // Real input at a fixed rhythm; do not alter the pendulum or story state.
	 const int32 Pulse=Step/2;const bool Right=(Pulse%2==0)==(X.S==TEXT("D"));
	 if(Step%2){P->DvorTestKey(Right?TEXT("D"):TEXT("A"),false);++Step;}
	 else if(StepT>=Pulse*.685f){P->DvorTestKey(Right?TEXT("D"):TEXT("A"),true);++Step;}
	 return;
	}
	if(X.Op==TEXT("wait_story")){
	 auto* S=P->Prologue.Get();
	 if(S&&int32(S->Stage)==int32(X.A)&&S->GetSceneTime()>=X.B){HRecord(Id+TEXT("wait_story"),true,FString::Printf(TEXT("stage=%d t=%.3f"),int32(S->Stage),S->GetSceneTime()));NextWp();}
	 else if(StepT>(X.C>0?X.C:35.f)){HRecord(Id+TEXT("wait_story"),false,TEXT("story stage/time timeout"));NextWp();}
	 return;
	}
	if (X.Op == TEXT("warm")) { if (Warm(RealDt, 10.f, 300.f)) { Report->SetNumberField(TEXT("warm_s"), PhaseT); NextWp(); } return; }
	if (X.Op == TEXT("sleep")) { if (StepT >= X.A) NextWp(); return; }
	if (X.Op == TEXT("shot")) { if (StepT >= X.A) { Shot(X.S); NextWp(); } return; }
	if (X.Op == TEXT("log")) { Log(FString::Printf(TEXT("note %s pos=%s cam=%s focus=%s prompt=%s seat=%s ray=%s"), *X.S, *L.ToString(), *Cam.ToString(), *P->GetFocusedName(), *P->GetPromptString(), *P->GetSeatName(), *P->FocusHit)); NextWp(); return; }
	if (X.Op == TEXT("cmd")) { if (GEngine) GEngine->Exec(GetWorld(), *X.S); Log(TEXT("cmd ") + X.S); NextWp(); return; }
	if (X.Op == TEXT("stream"))
	{
		// texture streaming pool: budget, what the visible scene would need without a limit, and the overflow (the red on-screen warning)
		const IRenderAssetStreamingManager& M = IStreamingManager::Get().GetTextureStreamingManager();
		const double MB = 1048576.0;
		const FString D = FString::Printf(TEXT("pool=%.0f required=%.0f over=%.0f maxever=%.0f"), M.GetPoolSize() / MB, M.GetRequiredPoolSize() / MB, M.GetMemoryOverBudget() / MB, M.GetMaxEverRequired() / MB);
		Report->SetStringField(TEXT("stream_") + X.S, D);
		Log(TEXT("stream ") + X.S + TEXT(" ") + D);
		NextWp(); return;
	}
	if (X.Op == TEXT("tap"))
	{
		if (Step == 0) { P->LastHandsResult = TEXT("<none>"); P->LastInteract = TEXT("<none>"); P->DvorTestKey(FName(*X.S), true); Step = 1; return; }
		if (Step == 1) { P->DvorTestKey(FName(*X.S), false); Step = 2; return; }
		if (Step < 4) { ++Step; return; }
		if (!X.X.IsEmpty())
		{
			const FString Got = X.S == TEXT("E") ? P->LastInteract : P->LastHandsResult;
			HRecord(Id + TEXT("tap_") + X.S, Got == X.X, FString::Printf(TEXT("got=%s want=%s seat=%s"), *Got, *X.X, *P->GetSeatName()));
		}
		NextWp(); return;
	}
	if (X.Op == TEXT("metrics"))
	{
		TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
		if (P->Hands) for (const TPair<FString, float>& KV : P->Hands->Metric) O->SetNumberField(KV.Key, KV.Value);
		Report->SetObjectField(TEXT("metrics_") + X.S, O);
		Log(TEXT("metrics ") + X.S + TEXT(" ") + DvorJson(O));
		NextWp(); return;
	}
	if (X.Op == TEXT("parry_auto"))
	{
		// stage 35: press the right mouse button when a committed blow is 0.04..0.14 s from contact (inside the parry window),
		// hold it 0.35 s, release; repeat until B parries were made or A seconds passed.
		static float PressAt = -1.f;
		if (Step == 0)
		{
			if (P->Parries >= int32(X.B) || StepT > X.A) { HRecord(Id + TEXT("parry_auto"), P->Parries >= int32(X.B), FString::Printf(TEXT("parries=%d want=%d t=%.1f"), P->Parries, int32(X.B), StepT)); NextWp(); return; }
			for (TActorIterator<ADvorEnemy> It(GetWorld()); It; ++It)
			{
				const float T = It->TimeToContact();
				if (T >= .04f && T <= .14f && FVector::Dist2D(It->GetActorLocation(), P->GetActorLocation()) < 280.f)
				{ P->DvorTestKey(TEXT("RightMouseButton"), true); PressAt = StepT; Step = 1; Log(FString::Printf(TEXT("parry_auto press %s contact_in=%.3f"), *It->GetName(), T)); break; }
			}
			return;
		}
		if (StepT - PressAt >= .35f) { P->DvorTestKey(TEXT("RightMouseButton"), false); Step = 0; }
		return;
	}
	if (X.Op == TEXT("press")) { P->DvorTestKey(FName(*X.S), true); NextWp(); return; }
	if (X.Op == TEXT("release")) { P->DvorTestKey(FName(*X.S), false); NextWp(); return; }
	if (X.Op == TEXT("spam")) { if (Step < int32(X.A) * 2) { P->DvorTestKey(FName(*X.S), (Step % 2) == 0); ++Step; return; } P->DvorTestKey(FName(*X.S), false); NextWp(); return; }
	if (X.Op == TEXT("mouse")) { P->DvorTestMouse(X.A, X.B); NextWp(); return; }
	if (X.Op == TEXT("wheel")) { P->DvorTestWheel(X.A); NextWp(); return; }
	if (X.Op == TEXT("look")) { PC->SetControlRotation(FRotator(X.B, X.A, 0.f)); NextWp(); return; }
	// stage 38: turn the look to a point of the world (A, B, C = X, Y, Z)
	if (X.Op == TEXT("look_at")) { PC->SetControlRotation((FVector(X.A, X.B, X.C) - P->Camera->GetComponentLocation()).Rotation()); NextWp(); return; }
	if (X.Op == TEXT("wait_stand"))
	{
		if (!P->IsLying()) { Report->SetNumberField(TEXT("getup_s"), StepT); Log(FString::Printf(TEXT("stood up after %.2fs"), StepT)); NextWp(); }
		else if (StepT > 10.f) { HRecord(Id + TEXT("getup"), false, TEXT("still lying")); NextWp(); }
		return;
	}
	if (X.Op == TEXT("tp"))
	{
		// test-only relocation; floor found by a downward trace from the hint height (S)
		const float Zh = X.S.IsEmpty() ? L.Z : FCString::Atof(*X.S);
		float Z = Zh;
		FHitResult Hit; FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorTp), false, P);
		if (W->LineTraceSingleByChannel(Hit, FVector(X.A, X.B, Zh), FVector(X.A, X.B, Zh - 500.f), ECC_Visibility, Q))
			Z = Hit.ImpactPoint.Z + P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f;
		const bool bOk = P->TeleportTo(FVector(X.A, X.B, Z), FRotator(0.f, X.C, 0.f));
		P->GetCharacterMovement()->StopMovementImmediately();
		PC->SetControlRotation(FRotator(0.f, X.C, 0.f));
		Log(FString::Printf(TEXT("tp %.0f,%.0f,%.0f ok=%d -> %s"), X.A, X.B, Z, bOk ? 1 : 0, *P->GetActorLocation().ToString()));
		if (!bOk) HRecord(Id + TEXT("tp"), false, TEXT("teleport rejected"));
		NextWp(); return;
	}
	// stage 37b: put a walking cat on the ground at A,B facing C degrees / send it to A,B (C > 0: at a trot)
	if (X.Op == TEXT("beast_place") || X.Op == TEXT("beast_walk"))
	{
		ADvorYardLife* Life = P->Prologue ? P->Prologue->YardLife.Get() : nullptr;
		ADvorAnimal* Beast = Life ? Life->FindAnimal(X.S) : nullptr;
		FHitResult Ground; FCollisionQueryParams GroundQuery(SCENE_QUERY_STAT(DvorBeast), false, P); if (Beast) GroundQuery.AddIgnoredActor(Beast);
		const FVector From(X.A, X.B, L.Z + 60.f);
		const bool bGround = Beast && W->LineTraceSingleByChannel(Ground, From, From - FVector(0.f, 0.f, 400.f), ECC_Visibility, GroundQuery);
		if (bGround) { if (X.Op == TEXT("beast_place")) Beast->DebugPlace(Ground.ImpactPoint, X.C); else Beast->DebugWalk(Ground.ImpactPoint, X.C > 0.f); }
		HRecord(Id + X.Op + TEXT("_") + X.S, bGround, bGround ? Ground.ImpactPoint.ToCompactString() : FString(TEXT("no animal or no ground there")));
		NextWp(); return;
	}
	// stage 37b: aim at a living animal wherever it is now (S = part of its label: Hood, Bench, Tyre, Roof, Dog; C = height above its feet)
	if (X.Op == TEXT("aimb"))
	{
		ADvorYardLife* Life = P->Prologue ? P->Prologue->YardLife.Get() : nullptr;
		ADvorAnimal* Beast = Life ? Life->FindAnimal(X.S) : nullptr;
		if (!Beast) { HRecord(Id + TEXT("aimb_") + X.S, false, TEXT("no such animal")); NextWp(); return; }
		PC->SetControlRotation((Beast->GetActorLocation() + FVector(0.f, 0.f, X.C > 0.f ? X.C : 18.f) - Cam).Rotation());
		if (StepT > (X.A > 0.f ? X.A : .3f)) NextWp();
		return;
	}
	if (X.Op == TEXT("aim") || X.Op == TEXT("aimp"))
	{
		FVector T(X.A, X.B, X.C);
		if (X.Op == TEXT("aim"))
		{
			AActor* A = DvorFindLabel(W, X.S);
			if (!A) { HRecord(Id + TEXT("aim_") + X.S, false, TEXT("actor not found")); NextWp(); return; }
			FVector O, E; A->GetActorBounds(true, O, E); T = O + FVector(X.A, X.B, X.C);
		}
		PC->SetControlRotation((T - Cam).Rotation());
		if (StepT > 0.3f) NextWp();
		return;
	}
	if (X.Op == TEXT("aim_corpse") || X.Op == TEXT("aim_gib"))
	{
		// stage 36: aim at the nearest dead body (S = bone, default Spine01; A = 1: only bodies that still have a head) / severed part
		FVector T = Cam + PC->GetControlRotation().Vector() * 100.f; float NearD2 = BIG_NUMBER; bool bFound = false;
		if (X.Op == TEXT("aim_corpse"))
		{
			for (TActorIterator<ADvorEnemy> It(W); It; ++It)
			{
				USkeletalMeshComponent* B = It->IsDown() ? Cast<USkeletalMeshComponent>(It->GetBodyComp()) : nullptr;
				if (!B || (X.A > .5f && (It->SeveredMask & 1u))) continue;
				const FVector At = B->GetBoneLocation(X.S.IsEmpty() ? FName(TEXT("Spine01")) : FName(*X.S));
				// a body behind furniture cannot be shot: bodies in plain sight first
				FHitResult Los; FCollisionQueryParams Qv(SCENE_QUERY_STAT(DvorAimCorpse), false, P);
				const float D = FVector::DistSquared(At, Cam) + (W->LineTraceSingleByChannel(Los, Cam, At, ECC_Visibility, Qv) ? 1e12f : 0.f);
				if (D < NearD2) { NearD2 = D; T = At; bFound = true; }
			}
		}
		else
		{
			for (TActorIterator<ADvorGib> It(W); It; ++It)
			{
				if (It->bChunk) continue;
				const FVector At = It->Mesh->Bounds.Origin;
				const float D = FVector::DistSquared(At, Cam);
				if (D < NearD2) { NearD2 = D; T = At; bFound = true; }
			}
		}
		PC->SetControlRotation((T - Cam).Rotation());
		if (StepT > 0.3f) { if (!bFound) HRecord(Id + X.Op, false, TEXT("nothing to aim at")); NextWp(); }
		return;
	}

 if(X.Op==TEXT("measure_start")){BeginMeasure(X.S);NextWp();return;}
 if(X.Op==TEXT("overview")||X.Op==TEXT("observe_car")){
  FVector Pos(X.A,X.B,X.C);FRotator Rot(-90,0,0);
  if(X.Op==TEXT("observe_car"))if(auto* C=FindCar(TEXT(""))){Pos=C->GetActorTransform().TransformPosition(Pos);Rot=(C->GetActorLocation()+FVector(0,0,35)-Pos).Rotation();}
  auto* A=W->SpawnActor<ACameraActor>(Pos,Rot);A->GetCameraComponent()->SetFieldOfView(74);
  // stage 35: optional exposure bias in S (EV) - review shots of the dark yard
  if(X.Op==TEXT("overview")&&!X.S.IsEmpty()){auto& PS=A->GetCameraComponent()->PostProcessSettings;PS.bOverride_AutoExposureBias=true;PS.AutoExposureBias=FCString::Atof(*X.S);A->GetCameraComponent()->PostProcessBlendWeight=1.f;}
  PC->SetViewTarget(A);NextWp();return;
 }
 if(X.Op==TEXT("worldcam")){
  // stage 38 (report frames): a camera at a point of the world looking at another point. S = exposure bias (EV, optional),
  // A, B, C = where it stands, X = "TX TY TZ [FOV]" = what it looks at
  // stage 38b: X = "@Tag [FOV]" looks at the first actor with that tag; A, B, C are then the offset of the camera from it
  TArray<FString> T;X.X.ParseIntoArrayWS(T);
  FVector Pos(X.A,X.B,X.C);
  FVector At=T.Num()>2?FVector(FCString::Atof(*T[0]),FCString::Atof(*T[1]),FCString::Atof(*T[2])):P->GetActorLocation();
  float CamFov=T.Num()>3?FCString::Atof(*T[3]):60.f;
  if(T.Num()>0&&T[0].StartsWith(TEXT("@")))
  {
   const FName Tag(*T[0].RightChop(1));
   for(TActorIterator<AActor> It(W);It;++It)if(It->ActorHasTag(Tag)){At=It->GetActorLocation();break;}
   Pos=At+FVector(X.A,X.B,X.C);CamFov=T.Num()>1?FCString::Atof(*T[1]):60.f;
  }
  auto* A=W->SpawnActor<ACameraActor>(Pos,(At-Pos).Rotation());
  A->GetCameraComponent()->SetFieldOfView(CamFov);A->GetCameraComponent()->bConstrainAspectRatio=false;
  if(!X.S.IsEmpty()){auto& PS=A->GetCameraComponent()->PostProcessSettings;PS.bOverride_AutoExposureBias=true;PS.AutoExposureBias=FCString::Atof(*X.S);A->GetCameraComponent()->PostProcessBlendWeight=1.f;}
  PC->SetViewTarget(A);NextWp();return;
 }
 if(X.Op==TEXT("handcam")){
  // stage 36: the hero's hands seen from outside. A = yaw, B = pitch (deg, around a point in front of his camera), C = distance (cm)
  const FTransform Cv=P->Camera->GetComponentTransform();
  const FVector Focus=Cv.TransformPosition(FVector(32,3,-14));
  const FVector Away=(Cv.GetRotation()*FRotator(X.B,X.A,0).Quaternion()).GetForwardVector();
  const FVector Pos=Focus-Away*(X.C>1.f?X.C:55.f);
  auto* A=W->SpawnActor<ACameraActor>(Pos,(Focus-Pos).Rotation());A->GetCameraComponent()->SetFieldOfView(60);A->GetCameraComponent()->bConstrainAspectRatio=false;
  PC->SetViewTarget(A);NextWp();return;
 }
 if(X.Op==TEXT("gorecam")){
  // stage 36 (report frames): a camera over the middle of the bodies and severed parts around the hero.
  // S = exposure bias (EV, optional), A = height over the hero's floor (cm), B = FOV, C = gather radius (cm), X = "pitch yaw" (default: straight down)
  const FVector Feet=P->GetActorLocation()-FVector(0,0,P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
  const float R=X.C>1.f?X.C:700.f;FVector Sum=FVector::ZeroVector;int32 N=0;
  for(TActorIterator<ADvorEnemy> It(W);It;++It)if(It->IsDown())if(auto* B=Cast<USkeletalMeshComponent>(It->GetBodyComp())){const FVector At=B->GetBoneLocation(TEXT("Spine01"));if(FVector::Dist(At,Feet)<R){Sum+=At*2.f;N+=2;}}
  for(TActorIterator<ADvorGib> It(W);It;++It)if(!It->bChunk&&FVector::Dist(It->GetActorLocation(),Feet)<R){Sum+=It->GetActorLocation();++N;}
  FVector Mid=N?Sum/float(N):Feet;Mid.Z=Feet.Z;
  float Pitch=-90.f,Yaw=0.f;
  if(!X.X.IsEmpty()){TArray<FString> PY;X.X.ParseIntoArrayWS(PY);if(PY.Num()>0)Pitch=FCString::Atof(*PY[0]);if(PY.Num()>1)Yaw=FCString::Atof(*PY[1]);}
  const float CamH=X.A>1.f?X.A:235.f;
  FVector Pos=Mid+FVector(0,0,CamH);FRotator Rot(-90.f,Yaw,0.f);
  if(Pitch>-88.f)
  {
   // oblique: back off along the view; the first yaw with a clear line to the middle wins (walls of a small room)
   const float Back=CamH/FMath::Tan(FMath::DegreesToRadians(-Pitch));
   for(int32 I=0;I<8;++I)
   {
    const FVector Try=Mid+FVector(0,0,CamH)-FRotator(0.f,Yaw+45.f*I,0.f).Vector()*Back;
    FHitResult CamHit;FCollisionQueryParams CamQ(SCENE_QUERY_STAT(DvorGoreCam),false,P);
    if(!W->LineTraceSingleByChannel(CamHit,Mid+FVector(0,0,45),Try,ECC_Visibility,CamQ)){Pos=Try;Rot=(Mid+FVector(0,0,20)-Try).Rotation();break;}
   }
  }
  auto* GoreCam=W->SpawnActor<ACameraActor>(Pos,Rot);GoreCam->GetCameraComponent()->SetFieldOfView(X.B>1.f?X.B:100.f);GoreCam->GetCameraComponent()->bConstrainAspectRatio=false;
  if(!X.S.IsEmpty()){auto& PS=GoreCam->GetCameraComponent()->PostProcessSettings;PS.bOverride_AutoExposureBias=true;PS.AutoExposureBias=FCString::Atof(*X.S);GoreCam->GetCameraComponent()->PostProcessBlendWeight=1.f;}
  PC->SetViewTarget(GoreCam);
  Log(FString::Printf(TEXT("gorecam n=%d mid=%s pos=%s rot=%s"),N,*Mid.ToString(),*Pos.ToString(),*Rot.ToString()));
  NextWp();return;
 }
 if(X.Op==TEXT("wait_slip")){
  // stage 36 (report frames): watch the nearest living furry until one of them slips in blood, then hold on that one. A = timeout (s)
  ADvorEnemy* Slipping=nullptr;ADvorEnemy* Near=nullptr;float NearD2=BIG_NUMBER,SlipD2=BIG_NUMBER;
  const FVector Eye=P->Camera->GetComponentLocation();
  for(TActorIterator<ADvorEnemy> It(W);It;++It)
  {
   if(It->IsDown()||It->IsHidden())continue;
   const float D2=FVector::DistSquared(It->GetActorLocation(),Eye);
   if(It->SlipCool>4.15f&&D2<SlipD2){SlipD2=D2;Slipping=*It;}   // SlipCool starts at 5 s: the first moments of the slip
   if(D2<NearD2){NearD2=D2;Near=*It;}
  }
  if(ADvorEnemy* SlipTarget=Slipping?Slipping:Near)PC->SetControlRotation((SlipTarget->GetActorLocation()-FVector(0,0,15)-Eye).Rotation());
  if(Slipping||StepT>(X.A>0.f?X.A:20.f)){if(!Slipping)Log(TEXT("WARN wait_slip: timeout"));else Log(FString::Printf(TEXT("wait_slip caught %s dist=%.0f"),*Slipping->GetName(),FMath::Sqrt(SlipD2)));NextWp();}
  return;
 }
 if(X.Op==TEXT("view_player")){PC->SetViewTarget(P->IsInCar()?static_cast<AActor*>(FindCar(TEXT(""))):P);NextWp();return;}
 if(X.Op==TEXT("measure_stop")){EndMeasure();NextWp();return;}
 if(X.Op==TEXT("walk_to")||X.Op==TEXT("walk_trigger")){
  const FVector Goal(X.A,X.B,L.Z);const float Dist=FVector::Dist2D(L,Goal);
  const bool Reached=X.Op==TEXT("walk_trigger")?(P->Prologue&&P->Prologue->InputLocked()&&Dist<100.f):Dist<24.f;
  if(Step==0){IFrom=L;Num.Add(TEXT("route_cm"),0);Step=1;}
  Num.FindOrAdd(TEXT("route_cm"))+=FVector::Dist2D(L,IFrom);IFrom=L;
  PC->SetControlRotation((Goal-L).Rotation());P->DvorTestKey(TEXT("W"),true);
  if(Reached||StepT>(X.C>0?X.C:30)){
   P->DvorTestKey(TEXT("W"),false);
   if(!Reached){FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(RouteAudit),false,P);W->SweepSingleByChannel(Hit,L,L+(Goal-L).GetSafeNormal2D()*150,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(34,86),Query);Log(FString::Printf(TEXT("route blocker %s label=%s component=%s at=%s pos=%s"),*GetNameSafe(Hit.GetActor()),Hit.GetActor()?*Hit.GetActor()->GetActorNameOrLabel():TEXT("-"),*GetNameSafe(Hit.GetComponent()),*Hit.ImpactPoint.ToString(),*L.ToString()));}
   HRecord(Id+TEXT("route_")+X.S,Reached,FString::Printf(TEXT("distance_m=%.2f seconds=%.2f remaining_cm=%.1f walk_speed=%.0f"),Num[TEXT("route_cm")]/100,StepT,Dist,P->GetCharacterMovement()->MaxWalkSpeed));
   NextWp();
  }return;
 }
 if(X.Op==TEXT("prop_spawn")){
  auto* A=W->SpawnActor<AStaticMeshActor>(FVector(X.A,X.B,X.C),FRotator::ZeroRotator);auto* C=A->GetStaticMeshComponent();
  C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));C->SetWorldScale3D(FVector(.25f));C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
  if(X.X==TEXT("break"))A->Tags.Add(TEXT("Breakable"));
  auto* K=W->SpawnActorDeferred<ADvorKnockable>(ADvorKnockable::StaticClass(),ADvorKnockable::SpawnXf(C));K->SetupFrom(C,X.X==TEXT("heavy")?30.f:8.f);
  UGameplayStatics::FinishSpawningActor(K,ADvorKnockable::SpawnXf(C));K->SetActorLabel(X.S);K->Activate();NextWp();return;
 }
 if(X.Op==TEXT("s25_check")){
  auto* C=FindCar(TEXT(""));bool Pass=false;FString Detail;
  if(X.S==TEXT("held")){Pass=P->HeldProp!=nullptr;Detail=FString::Printf(TEXT("held=%s picked=%d"),*GetNameSafe(P->HeldProp),P->PropsPicked);}
  if(X.S==TEXT("thrown")){Pass=P->PropsThrown>=X.A;Detail=FString::FromInt(P->PropsThrown);}
  if(X.S==TEXT("prop_hits")){int N=0;for(TActorIterator<ADvorKnockable> It(W);It;++It)N+=It->ImpactHits;Pass=N>=X.A;Detail=FString::FromInt(N);}
  if(X.S==TEXT("finisher")){Pass=P->Finishers>=X.A;Detail=FString::FromInt(P->Finishers);}
  if(X.S==TEXT("knife_visible")){auto* K=P->KnifeView.Get();Pass=K&&K->IsVisible()&&K->GetStaticMesh()&&P->FinisherTime>=0; if(K)Detail=FString::Printf(TEXT("time=%.3f mesh=%s visible=%d hidden=%d relative=%s bounds=%s"),P->FinisherTime,*GetNameSafe(K->GetStaticMesh()),K->IsVisible(),K->bHiddenInGame,*K->GetRelativeTransform().ToString(),*K->Bounds.ToString());}
  if(C){
   if(X.S==TEXT("car_attacked")){Pass=C->EnemyHits>=X.A;Detail=FString::Printf(TEXT("hits=%d hp=%.1f door=%.1f torn=%d"),C->EnemyHits,C->Health,C->DoorHealth,C->bDoorTorn);}
   if(X.S==TEXT("door_torn")){Pass=C->bDoorTorn;Detail=FString::FromInt(C->bDoorTorn);}
   if(X.S==TEXT("smoking")){Pass=C->Health<120&&C->EngineSmoke.Num()>0&&C->EngineSmoke[0]->IsVisible();Detail=FString::SanitizeFloat(C->Health);}
   if(X.S==TEXT("cockpit")){Pass=C->IsFirstPerson()==(X.A>0);Detail=FString::FromInt(C->IsFirstPerson());}
   if(X.S==TEXT("driver")){
    Pass=C->DriverVisual&&C->DriverVisual->IsVisible()&&C->DriverVisual->GetSkinnedAsset();
    if(Pass){const FVector Head=C->GetActorTransform().InverseTransformPosition(C->DriverVisual->GetSocketLocation(TEXT("head")));
     Detail=FString::Printf(TEXT("head=%s hips=%s driver_transform=%s"),*Head.ToString(),*C->DriverVisual->GetSocketLocation(TEXT("hips")).ToString(),*C->DriverVisual->GetRelativeTransform().ToString());Pass=Head.Z<85&&Head.Z>20;
    }
   }
   if(X.S==TEXT("prop_strikes")){Pass=P->PropStrikes>=X.A;Detail=FString::FromInt(P->PropStrikes);}
   if(X.S==TEXT("car_blood")){Pass=C->BloodMarks>=X.A;Detail=FString::FromInt(C->BloodMarks);}
  }
  HRecord(Id+X.S,Pass,Detail);NextWp();return;
 }
 if(X.Op==TEXT("test_grab")){if(auto* E=Cast<ADvorEnemy>(DvorFindLabel(W,X.S)))P->BeginGrab(E);NextWp();return;}
 if(X.Op==TEXT("test_car_hit")){if(auto* C=FindCar(TEXT("")))C->ReceiveImpact(X.A,C->GetDriverDoorWorld(),FVector::ZeroVector,P);NextWp();return;}
 if (X.Op == TEXT("reserve"))
	{
		ADvorSeat* S = Cast<ADvorSeat>(DvorFindLabel(W, X.S));
		if (S) S->bReserved = X.A != 0.f; else HRecord(Id + TEXT("reserve_") + X.S, false, TEXT("seat not found"));
		NextWp(); return;
	}
	if (X.Op == TEXT("walk"))
	{
		if (Step == 0) { IFrom = L; P->DvorTestKey(TEXT("W"), true); Step = 1; return; }
		if (StepT < X.A) return;
		P->DvorTestKey(TEXT("W"), false);
		const float Moved = FVector::Dist2D(L, IFrom);
		HRecord(Id + TEXT("walk"), Moved >= X.B, FString::Printf(TEXT("moved=%.0f want>=%.0f"), Moved, X.B));
		if(Moved<X.B){
		 FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(WalkAudit),false,P);
		 const FVector End=L+PC->GetControlRotation().Vector().GetSafeNormal2D()*120.f;
		 W->SweepSingleByChannel(Hit,L,End,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(34,86),Query);
		 Log(FString::Printf(TEXT("walk blocker %s component=%s at=%s hit=%s"),*GetNameSafe(Hit.GetActor()),*GetNameSafe(Hit.GetComponent()),*L.ToString(),*Hit.ImpactPoint.ToString()));
		}
		NextWp(); return;
	}
	if (X.Op == TEXT("wait"))
	{
		bool b = false;
		if (X.S == TEXT("seated")) b = P->IsSeated();
		else if (X.S == TEXT("free")) b = !P->IsInSeat();
		else if (X.S == TEXT("idle")) b = !H->IsBusy();
		else if (X.S == TEXT("driving")) b = P->IsDriving();
		else if (X.S == TEXT("afoot")) b = !P->IsInCar();
		else if (X.S == TEXT("car_stop")) { ADvorDrivableCar* Cr = FindCar(FString()); b = Cr && Cr->GetSpeedKmh() < 1.f; }
		else if (X.S == TEXT("parkour_idle")) b = !P->IsParkouring() && !P->GetCharacterMovement()->IsFalling();
		if (b) { Log(FString::Printf(TEXT("wait %s done after %.2fs"), *X.S, StepT)); NextWp(); }
		else if (StepT > X.A) { HRecord(Id + TEXT("wait_") + X.S, false, FString::Printf(TEXT("timeout %.1fs act=%s seat=%s"), X.A, *H->GetActName(), *P->GetSeatName())); NextWp(); }
		return;
	}
	if (X.Op == TEXT("car_place"))
	{
		// test-only: car_place;<label|empty>;x;y;yaw  (ground found by a trace)
		ADvorDrivableCar* Cr = FindCar(X.S);
		if (!Cr) { HRecord(Id + TEXT("car_place"), false, TEXT("no ADvorDrivableCar in the level")); NextWp(); return; }
		TestCar = Cr;
		Cr->TestPlace(FVector(X.A, X.B, Cr->GetActorLocation().Z), X.C);
		Log(FString::Printf(TEXT("car_place %s -> %s yaw=%.1f"), *Cr->GetActorNameOrLabel(), *Cr->GetActorLocation().ToString(), Cr->GetYaw()));
		NextWp(); return;
	}
	if (X.Op == TEXT("car_near"))
	{
		// test-only: put the player at the driver door, looking at the car (then "tap;E;;;;car_enter" uses the real E path)
		ADvorDrivableCar* Cr = FindCar(X.S);
		if (!Cr) { HRecord(Id + TEXT("car_near"), false, TEXT("no ADvorDrivableCar in the level")); NextWp(); return; }
		TestCar = Cr;
		FVector D = Cr->GetDriverDoorWorld() + Cr->GetActorRightVector() * X.A;
		D.Z += P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.f;
		const FRotator R = FVector(Cr->GetActorLocation() - D).GetSafeNormal2D().Rotation();
		const bool bOk = P->TeleportTo(D, FRotator(0.f, R.Yaw, 0.f));
		P->GetCharacterMovement()->StopMovementImmediately();
		PC->SetControlRotation(FRotator(-12.f, R.Yaw, 0.f));
		Log(FString::Printf(TEXT("car_near %s ok=%d at %s"), *Cr->GetActorNameOrLabel(), bOk ? 1 : 0, *P->GetActorLocation().ToString()));
		if (!bOk) HRecord(Id + TEXT("car_near"), false, TEXT("teleport rejected"));
		NextWp(); return;
	}
	if (X.Op == TEXT("car_mark"))
	{
		ADvorDrivableCar* Cr = FindCar(X.S);
		if (Cr) { CarMarkLoc = Cr->GetActorLocation(); CarMarkYaw = Cr->GetYaw(); CarMarkPedHits = Cr->GetPedHits(); CarMarkWallHits = Cr->GetWallHits(); }
		NextWp(); return;
	}
	if (X.Op == TEXT("ped_spawn"))
	{
		// test-only: idle pedestrian X.A cm in front of the car (X.B = sideways offset)
		ADvorDrivableCar* Cr = FindCar(X.S);
		if (!Cr) { HRecord(Id + TEXT("ped_spawn"), false, TEXT("no car")); NextWp(); return; }
		const FVector At = Cr->GetActorLocation() + Cr->GetActorForwardVector() * X.A + Cr->GetActorRightVector() * X.B + FVector(0.f, 0.f, 60.f);
		FActorSpawnParameters Sp; Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ADvorPedestrian* Pd = W->SpawnActor<ADvorPedestrian>(ADvorPedestrian::StaticClass(), At, FRotator(0.f, Cr->GetYaw() + 90.f, 0.f), Sp);
		Log(FString::Printf(TEXT("ped_spawn %s at %s"), Pd ? *Pd->GetName() : TEXT("FAILED"), *At.ToString()));
		if (!Pd) HRecord(Id + TEXT("ped_spawn"), false, TEXT("spawn failed"));
		NextWp(); return;
	}
	if (X.Op == TEXT("car_log"))
	{
		ADvorDrivableCar* Cr = FindCar(FString());
		const FVector CamL = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
		if (Cr) Log(FString::Printf(TEXT("car %s loc=%s yaw=%.1f v=%.1fkmh fwd=%.0f slip=%.0f steer=%.1f pitch=%.2f roll=%.2f wheel_turns=%.2f ped_hits=%d wall_hits=%d last=%s cam=%s driving=%d"),
			*X.S, *Cr->GetActorLocation().ToString(), Cr->GetYaw(), Cr->GetSpeedKmh(), Cr->GetForwardSpeed(), Cr->GetSlipSpeed(), Cr->GetSteerDeg(), Cr->GetBodyPitch(), Cr->GetBodyRoll(),
			Cr->GetWheelTurns(), Cr->GetPedHits(), Cr->GetWallHits(), *Cr->GetLastHit(), *CamL.ToString(), P->IsDriving() ? 1 : 0));
		else Log(TEXT("car_log: no car"));
		NextWp(); return;
	}
	if (X.Op == TEXT("switches"))
	{
		TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
		for (TActorIterator<ADvorSwitch> It(W); It; ++It)
			O->SetStringField(It->GetActorNameOrLabel(), FString::Printf(TEXT("on=%d lights=%d/%d room=%s"), It->IsOn() ? 1 : 0, It->CountVisibleLights(), It->CountLights(), *It->RoomName));
		Report->SetObjectField(TEXT("switches_") + X.S, O); Log(TEXT("switches ") + X.S + TEXT(" ") + DvorJson(O)); NextWp(); return;
	}
    if(X.Op==TEXT("pose_log")){
      if(P->KickView)Log(FString::Printf(TEXT("pose t=%.3f low=%d leg=%d mesh=%s anim=%s foot=%s bounds=%s hidden=%d ownerNoSee=%d"),P->StrikeTime,P->bLowKick,P->KickView->IsVisible(),*GetNameSafe(P->KickView->GetSkeletalMeshAsset()),*GetNameSafe(P->BodyKick),*P->KickView->GetSocketLocation(TEXT("RightFoot")).ToString(),*P->KickView->Bounds.Origin.ToString(),P->KickView->bHiddenInGame,P->KickView->bOwnerNoSee));
      NextWp();return;
    }
    if(X.Op==TEXT("test_prop")){
      auto* A=W->SpawnActor<AStaticMeshActor>(FVector(X.A,X.B,X.C),FRotator::ZeroRotator);
      if(A){
        A->SetActorLabel(X.S);A->Tags.Add(FName(*X.S));
        auto* C=A->GetStaticMeshComponent();C->SetMobility(EComponentMobility::Movable);
        C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
        C->SetWorldScale3D(X.X==TEXT("wall")?FVector(2,.1f,2):FVector(.35f));
        C->SetCollisionProfileName(TEXT("PhysicsActor"));
        if(X.X!=TEXT("wall")){C->SetMassOverrideInKg(NAME_None,8.f);C->SetSimulatePhysics(true);}
        A->Tags.Add(FName(*FString::Printf(TEXT("TestOrigin=%f,%f,%f"),X.A,X.B,X.C)));
      }NextWp();return;
    }
    if(X.Op==TEXT("test_remove")){if(auto* A=DvorFindLabel(W,X.S))A->Destroy();NextWp();return;}
    if(X.Op==TEXT("enemy_place")){
      ADvorEnemy* E=Cast<ADvorEnemy>(DvorFindLabel(W,X.S));
      if(E)E->RelocateForTest(FVector(X.A,X.B,X.C));
      else HRecord(Id+TEXT("enemy_place"),false,TEXT("enemy missing"));NextWp();return;
    }
    if(X.Op==TEXT("enemy_log")){
      for(TActorIterator<ADvorEnemy> It(W);It;++It)if(X.S.IsEmpty()||It->GetActorNameOrLabel()==X.S)
        Log(FString::Printf(TEXT("enemy %s state=%s pos=%s speed=%.1f rate=%.2f hipMax=%.1f switches=%d paths=%d special=%d throws=%d calls=%d dodge=%d buff=%.1f hp=%.0f hits=%d"),*It->GetActorNameOrLabel(),*It->CombatState,*It->GetActorLocation().ToString(),It->ActualSpeed,It->AnimationRate,It->MaxMeshOffset,It->LocomotionChanges,It->PathQueries,It->Specials,It->Projectiles,It->Calls,It->Dodges,It->BuffRemaining,It->Health,It->HitsGiven));
      NextWp();return;
    }
    if(X.Op==TEXT("wait_near")){
      // stage 39 (review clips): wait until the actor tagged S is within C cm of the point A,B (20 s at most)
      bool bNear=false;const FName WantTag(*X.S);
      for(TActorIterator<AActor> It(W);It;++It)if(It->ActorHasTag(WantTag)){bNear=FVector::Dist2D(It->GetActorLocation(),FVector(X.A,X.B,0))<=FMath::Max(10.f,X.C);break;}
      if(bNear||StepT>20.f)NextWp();return;
    }
    if(X.Op==TEXT("wait_blow")){
      // stage 40 (review frames): wait until the blow of a furry tagged S is A seconds away or has landed (4 s at most)
      bool bNow=false,bAny=false;const FName WantTag(*X.S);
      for(TActorIterator<ADvorEnemy> It(W);It;++It)if(It->ActorHasTag(WantTag)){bAny=true;const float T=It->TimeToContact();if(T<0.f||T<=X.A){bNow=true;break;}}
      if(bNow||!bAny||StepT>4.f)NextWp();return;
    }
    if(X.Op==TEXT("enemy_alert")){
      if(auto* E=Cast<ADvorEnemy>(DvorFindLabel(W,X.S)))E->AlertAt(P->GetActorLocation());NextWp();return;
    }

	if (X.Op == TEXT("expect"))
	{
		FString K, Arg;
		if (!X.S.Split(TEXT(":"), &K, &Arg)) { K = X.S; Arg.Empty(); }
		const bool bWant = X.X == TEXT("1");
		bool b = false; FString D;
		if(K.StartsWith(TEXT("sasha_"))){
   ADvorShopTill* Till=nullptr;for(TActorIterator<ADvorShopTill> It(W);It;++It){Till=*It;break;}
   float N=-1.f;
   if(Till){
    if(K==TEXT("sasha_plays"))N=Till->GreetingPlays;
    else if(K==TEXT("sasha_finishes"))N=Till->GreetingFinishes;
    else if(K==TEXT("sasha_audio"))N=Till->SashaVoice&&Till->SashaVoice->IsPlaying();
    else if(K==TEXT("sasha_time"))N=Till->GetGreetingTime();
    else if(K==TEXT("sasha_mouth_max"))N=Till->MaxMouthOpen;
    else if(K==TEXT("sasha_mouth"))N=Till->Cashier->GetMorphTarget(TEXT("SpeechOpen"));
    else if(K==TEXT("sasha_duration"))N=Till->HelloVoice?Till->HelloVoice->GetDuration():-1.f;
   }
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.4f expected %.4f..%.4f"),*K,N,X.A,X.B);
  }
		else if(K.StartsWith(TEXT("gun_"))){
   // stage 35 gunplay
   float N=-1.f;
   if(K==TEXT("gun_shots"))N=P->ShotsFired;else if(K==TEXT("gun_hits"))N=P->GunHits;else if(K==TEXT("gun_headshots"))N=P->Headshots;
   else if(K==TEXT("gun_kills"))N=P->GunKills;else if(K==TEXT("gun_spread"))N=P->CurrentSpreadDeg();else if(K==TEXT("gun_ads"))N=P->AdsW;
   else if(K==TEXT("gun_bloom"))N=P->GunBloom;else if(K==TEXT("gun_ammo"))N=P->Ammo;else if(K==TEXT("gun_reserve"))N=P->ReserveAmmo;
   else if(K==TEXT("gun_marks"))N=P->BulletMarks;else if(K==TEXT("gun_equipped"))N=P->bWeaponEquipped?1:0;else if(K==TEXT("gun_reload"))N=P->ReloadT;
   else if(K==TEXT("gun_models"))N=FDvorModels::Applied;else if(K==TEXT("gun_models_placed"))N=FDvorModels::Placed;else if(K==TEXT("gun_models_hidden"))N=FDvorModels::Hidden;else if(K==TEXT("gun_models_remeshed"))N=FDvorModels::Remeshed;else if(K==TEXT("gun_models_missing"))N=FDvorModels::Missing;   // stage 43
   else if(K==TEXT("gun_look"))N=FDvorLook::Applied;else if(K==TEXT("gun_look_lamps"))N=FDvorLook::Lamps;   // realism trial
   else if(K==TEXT("gun_look_fog"))N=FDvorLook::FogDensityNow()*1000.f;else if(K==TEXT("gun_look_sky"))N=FDvorLook::SkyIntensityNow()*100.f;
   else if(K==TEXT("gun_look_start"))N=FDvorLook::FogStartNow();else if(K==TEXT("gun_look_indoor"))N=FDvorLook::Indoor*100.f;
   else if(K.StartsWith(TEXT("gun_rain_"))){for(TActorIterator<ADvorRain> It(GetWorld());It;++It){   // rain pass
     if(K==TEXT("gun_rain_lens"))N=It->LensWet*100.f;else if(K==TEXT("gun_rain_sky"))N=It->bSkyOpen?1:0;else if(K==TEXT("gun_rain_drops"))N=It->GetActiveDropCount();break;}}
   else if(K==TEXT("gun_equip_t"))N=P->GunEquipT;else if(K==TEXT("gun_reload_work"))N=P->GunReloadWork;   // stage 41
   else if(K==TEXT("gun_view_z"))N=P->WeaponView?P->WeaponView->GetRelativeLocation().Z:-999.f;else if(K==TEXT("gun_view_roll"))N=P->WeaponView?P->WeaponView->GetRelativeRotation().Roll:-999.f;
   else if(K==TEXT("gun_fov"))N=P->Camera?P->Camera->FieldOfView:-1;
   else if(K==TEXT("gun_casings"))N=P->CasingsOut;else if(K==TEXT("gun_punch"))N=P->GunPunch;
   else if(K==TEXT("gun_slides"))N=P->Slides;else if(K==TEXT("gun_tackles"))N=P->SlideTackles;else if(K==TEXT("gun_sliding"))N=P->IsSliding()?1:0;
   else if(K==TEXT("gun_speed"))N=P->GetVelocity().Size2D();else if(K==TEXT("gun_fovwide"))N=P->FovWide;
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f"),*K,N,X.A,X.B);
  }
		else if(K.StartsWith(TEXT("vice_"))){
   // stage 35: beer and «Гармония»
   float N=-1.f;auto* Hd=P->Hands.Get();
   if(K==TEXT("vice_garmonia"))N=P->Garmonia;else if(K==TEXT("vice_buzz"))N=P->BuzzT;else if(K==TEXT("vice_rage"))N=P->RageT;
   else if(K==TEXT("vice_hangover"))N=P->HangoverT;else if(K==TEXT("vice_beer"))N=Hd?Hd->BeerTotal():-1;
   else if(K==TEXT("vice_beer_brand"))N=Hd?Hd->Beer[FMath::Clamp(FCString::Atoi(*Arg),0,2)]:-1;else if(K==TEXT("vice_sel"))N=Hd?Hd->SelBeer:-1;
   else if(K==TEXT("vice_drunk"))N=Hd?Hd->BottlesDrunk:-1;else if(K==TEXT("vice_furry_fails"))N=P->FurryFails;else if(K==TEXT("vice_health"))N=P->CombatHealth;
   else if(K==TEXT("vice_head_tilt"))N=Hd?Hd->GetHeadTilt():-1;
   else if(K==TEXT("vice_kawaii"))N=P->KawaiiT;else if(K==TEXT("vice_kawaii_w"))N=P->KawaiiW;else if(K==TEXT("vice_kawaii_trips"))N=P->KawaiiTrips;
   else if(K==TEXT("vice_friends")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)if(It->IsKawaiiFriend())++N;}
   else if(K==TEXT("vice_provoked")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)if(!It->IsDown()&&It->bKawaiiProvoked)++N;}
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f"),*K,N,X.A,X.B);
  }
		else if(K.StartsWith(TEXT("combat_"))){
   // stage 35: defence / kicks / combo counters
   float N=-1.f;
   if(K==TEXT("combat_parries"))N=P->Parries;else if(K==TEXT("combat_shoves"))N=P->Shoves;else if(K==TEXT("combat_shove_hits"))N=P->ShoveHits;
   else if(K==TEXT("combat_wall_slams"))N=P->WallSlams;else if(K==TEXT("combat_kicked_over"))N=P->KickedOver;else if(K==TEXT("combat_kick_hits"))N=P->KickHits;
   else if(K==TEXT("combat_spins"))N=P->MeleeKit?P->MeleeKit->ComboSpins:-1;else if(K==TEXT("combat_blocks"))N=P->Blocks;
   else if(K==TEXT("combat_stabs"))N=P->MeleeKit?P->MeleeKit->Stabs:-1;else if(K==TEXT("combat_takedowns"))N=P->MeleeKit?P->MeleeKit->Takedowns:-1;
   else if(K==TEXT("combat_finishers"))N=P->MeleeKit?P->MeleeKit->Finishers:-1;else if(K==TEXT("combat_kills"))N=P->MeleeKit?P->MeleeKit->Kills:-1;
   else if(K==TEXT("combat_held")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)if(It->IsHeld())++N;}
   else if(K==TEXT("combat_max_flinch")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)N=FMath::Max(N,It->MaxFlinch);}
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f kit=%s"),*K,N,X.A,X.B,P->MeleeKit?*P->MeleeKit->LastEvent:TEXT("-"));
  }
		else if(K.StartsWith(TEXT("kitvis_"))){
   // stage 41: the picture of the hero's swings - how many were shown by the new keys, and for the last finished swing
   // the seconds the weapon was out of the frame and the share of the frame's width it covered during the hit window
   float N=-1.f;const UDvorMeleeKit* Kit=P->MeleeKit;
   if(K==TEXT("kitvis_swings"))N=Kit?Kit->VisMoves:-1;else if(K==TEXT("kitvis_out"))N=Kit?Kit->LastSwingOut:-1;
   else if(K==TEXT("kitvis_seen"))N=Kit?Kit->LastSwingSeen:-1;else if(K==TEXT("kitvis_running"))N=Kit&&Kit->IsVisRunning()?1:0;
   else if(K==TEXT("kitvis_hits"))N=Kit?Kit->Hits:-1;
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.3f expected %.3f..%.3f kit=%s"),*K,N,X.A,X.B,Kit?*Kit->LastEvent:TEXT("-"));
  }
		else if(K.StartsWith(TEXT("gore_"))){
   // stage 35: persistent corpses / blood
   float N=-1.f;UMeshComponent* Wm=nullptr;
   if(P->MeleeKit)Wm=P->MeleeKit->GetWeaponMesh(Arg==TEXT("knife")?EDvorKitWeapon::Knife:EDvorKitWeapon::ChairLeg);
   if(K==TEXT("gore_corpses"))N=FDvorGore::NumCorpses();
   else if(K==TEXT("gore_frozen"))N=FDvorGore::NumFrozen();
   else if(K==TEXT("gore_decals"))N=FDvorGore::NumDecals();
   else if(K==TEXT("gore_merged"))N=FDvorGore::NumMerged();
   else if(K==TEXT("gore_culled"))N=FDvorGore::NumCulledDecals()+FDvorGore::NumCulledCorpses();
   else if(K==TEXT("gore_blood_meshes"))N=FDvorGore::NumBloodMeshes();
   else if(K==TEXT("gore_weapon_blood"))N=FDvorGore::GetBloodAmount(Wm);
   else if(K==TEXT("gore_weapon_spots"))N=FDvorGore::GetBloodSpots(Wm);
   else if(K==TEXT("gore_hand_spots"))N=P->Hands?FDvorGore::GetBloodSpots(P->Hands->GetArmsMesh()):-1.f;
   else if(K==TEXT("gore_ticking_corpses")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)if(It->IsDown()&&It->IsActorTickEnabled())++N;}
   else if(K==TEXT("gore_down_enemies")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)if(It->IsDown())++N;}
   // stage 36: dismemberment
   else if(K==TEXT("gore_gibs"))N=FDvorGore::NumGibs();
   else if(K==TEXT("gore_gibs_resting"))N=FDvorGore::NumGibsResting();
   else if(K==TEXT("gore_sever_stretch"))N=FDvorDismember::MaxStretch(W);
   else if(K==TEXT("gore_severed"))N=FDvorDismember::NumSevered;
   else if(K==TEXT("gore_exploded"))N=FDvorDismember::NumExploded;
   else if(K==TEXT("gore_parts"))N=FDvorDismember::NumPartsSpawned;
   else if(K==TEXT("gore_chunks"))N=FDvorDismember::NumChunksSpawned;
   else if(K==TEXT("gore_corpse_shots"))N=P->CorpseShots;
   else if(K==TEXT("gore_gib_shots"))N=P->GibShots;
   else if(K==TEXT("gore_gib_kicks"))N=P->GibKicks;
   else if(K==TEXT("gore_corpse_swings"))N=P->MeleeKit?P->MeleeKit->CorpseHits:-1;
   else if(K==TEXT("gore_corpse_hits")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)N+=It->CorpseHits;}
   else if(K==TEXT("gore_stumps")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)for(const auto& S:It->Stumps)if(S)++N;}
   else if(K==TEXT("gore_slips"))N=P->EnemySlips;
   else if(K==TEXT("gore_blood_slides"))N=P->BloodSlides;
   else if(K==TEXT("gore_slippery"))N=FDvorGore::IsSlippery(W,P->GetActorLocation()-FVector(0,0,P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()))?1:0;
   else if(K==TEXT("gore_cut_bodies")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)if(It->SeveredMask)++N;}
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.3f expected %.3f..%.3f | %s"),*K,N,X.A,X.B,*FDvorGore::Stats(W));
  }
		else if(K.StartsWith(TEXT("hands_"))){
   // stage 36: wrists of the first-person arms
   float N=-1.f;auto* Hd=P->Hands.Get();
   if(Hd){if(K==TEXT("hands_wrist_r"))N=Hd->WristBend(true);else if(K==TEXT("hands_wrist_l"))N=Hd->WristBend(false);
    else if(K==TEXT("hands_wrist_max_r"))N=Hd->MaxWristBend[0];else if(K==TEXT("hands_wrist_max_l"))N=Hd->MaxWristBend[1];
    else if(K==TEXT("hands_visible"))N=Hd->IsArmsVisible()?1:0;}
   if(X.S.EndsWith(TEXT(":reset"))&&Hd){Hd->MaxWristBend[0]=Hd->MaxWristBend[1]=0.f;}
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f"),*K,N,X.A,X.B);
  }
		else if(K.StartsWith(TEXT("outbreak_"))){
   // stage 42: the outbreak in the yard
   float N=-1.f;auto* S=P->Prologue.Get();UDvorOutbreak* O=S?S->Outbreak.Get():nullptr;
   if(K==TEXT("outbreak_built"))N=O&&O->IsBuilt()?1:0;else if(!O)N=-1.f;
   else if(K==TEXT("outbreak_fires"))N=O->Fires;else if(K==TEXT("outbreak_wrecks"))N=O->Wrecks;else if(K==TEXT("outbreak_blankets"))N=O->Blankets;
   else if(K==TEXT("outbreak_barriers"))N=O->Barriers;else if(K==TEXT("outbreak_floodlights"))N=O->Floodlights;else if(K==TEXT("outbreak_alarms"))N=O->Alarms;
   else if(K==TEXT("outbreak_litter"))N=O->Litter;else if(K==TEXT("outbreak_navblocks"))N=O->NavBlocks;else if(K==TEXT("outbreak_scenes"))N=O->ScenesStarted;
   else if(K==TEXT("outbreak_victims"))N=O->VictimsSpawned;else if(K==TEXT("outbreak_caught"))N=O->VictimsCaught;else if(K==TEXT("outbreak_converted"))N=O->Converted;
   else if(K==TEXT("outbreak_saved"))N=O->Saved;else if(K==TEXT("outbreak_firelight"))N=O->FireLight;else if(K==TEXT("outbreak_fire_dist"))N=O->NearestFire;
   else if(K==TEXT("outbreak_cordon_dist"))N=O->CordonDist;else if(K==TEXT("outbreak_van"))N=S&&S->bStandIsVan?1:0;
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f"),*K,N,X.A,X.B);
  }
		else if(K.StartsWith(TEXT("horde_"))){
   // stage 36: the yard horde and the tasting table
   float N=-1.f;auto* S=P->Prologue.Get();UDvorHordeDirector* Hd=S?S->Horde.Get():nullptr;
   if(K==TEXT("horde_spawned"))N=Hd?Hd->Spawned:-1;else if(K==TEXT("horde_alive"))N=Hd?Hd->Alive():-1;else if(K==TEXT("horde_killed"))N=Hd?Hd->Killed:-1;
   else if(K==TEXT("horde_waves"))N=Hd?Hd->Waves:-1;else if(K==TEXT("horde_max_alive"))N=Hd?Hd->MaxAlive:-1;else if(K==TEXT("horde_panics"))N=Hd?Hd->Panics:-1;
   else if(K==TEXT("horde_active"))N=Hd&&Hd->IsActive()?1:0;else if(K==TEXT("horde_spawn_dist"))N=Hd?Hd->LastSpawnDist:-1;else if(K==TEXT("horde_fails"))N=Hd?Hd->SpawnFails:-1;
   else if(K==TEXT("horde_goal"))N=S?S->GoalDistance:-1;else if(K==TEXT("horde_stand_left"))N=S?S->StandLeft():-1;else if(K==TEXT("horde_stand_taken"))N=S?S->StandTaken:-1;
   else if(K==TEXT("horde_stand_dist"))N=S?FVector::Dist2D(P->GetActorLocation(),S->GetStandLocation()):-1;else if(K==TEXT("horde_announcements"))N=S?S->Announcements:-1;
   else if(K==TEXT("horde_high"))N=Hd?Hd->HighSpawns:-1;else if(K==TEXT("horde_probe_high"))N=Hd?Hd->ProbeHigh:-1;else if(K==TEXT("horde_probe_ok"))N=Hd?Hd->ProbeOk:-1;
   else if(K==TEXT("horde_probe_dz"))N=Hd?Hd->ProbeMaxDz:-1;else if(K==TEXT("horde_unreachable"))N=Hd?Hd->Unreachable:-1;
   else if(K==TEXT("horde_deaths"))N=S?S->YardDeaths:-1;else if(K==TEXT("horde_door_dist"))N=FVector::Dist2D(P->GetActorLocation(),FVector(470,-4400,0));
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f phase=%s"),*K,N,X.A,X.B,Hd?*Hd->PhaseName():TEXT("-"));
  }
		else if(K.StartsWith(TEXT("s37c_"))){
   // stage 37c: the television picture, the monitor as the whole view, keys taught one at a time, the reach, the stroking hand
   float N=-1.f;const UDvorScenes* Sc=P->Scenes.Get();auto* S=P->Prologue.Get();ADvorTvSet* Tv=S?S->TvSet.Get():nullptr;
   ADvorYardLife* Yard=S?S->YardLife.Get():nullptr;ADvorAnimal* Beast=Yard&&!X.X.IsEmpty()?Yard->FindAnimal(X.X):nullptr;
   if(K==TEXT("s37c_tv_on"))N=Tv&&Tv->IsOn()?1:0;else if(K==TEXT("s37c_tv_draws"))N=Tv?Tv->Draws:-1;else if(K==TEXT("s37c_tv_ready"))N=Tv&&Tv->IsReady()?1:0;
   else if(K==TEXT("s37c_desk_full"))N=Sc?Sc->DeskFull:-1;else if(K==TEXT("s37c_keys_part"))N=P->LegendT>0.f?P->LegendPart:-1;
   else if(K==TEXT("s37c_reach"))N=P->LastReach;else if(K==TEXT("s37c_focus_dist"))N=P->FocusDist;
   else if(K==TEXT("s37c_stroke_gap"))N=Sc?Sc->StrokeGap:-1;else if(K==TEXT("s37c_stroke_far"))N=Sc?Sc->StrokeFar:-1;else if(K==TEXT("s37c_path"))N=Beast&&Beast->HasStrokePath()?1:0;
   else if(K==TEXT("s37c_scratches"))N=Sc?Sc->Scratches:-1;else if(K==TEXT("s37c_cig_way"))N=P->Hands?P->Hands->CigWay():-2;
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f"),*K,N,X.A,X.B);
  }
		else if(K.StartsWith(TEXT("s38_"))){
   // stage 38: the tied hero (body, ropes, the chair facing the captors), the talk of the captors, the stake on the stairs
   float N=-1.f;auto* S=P->Prologue.Get();const UDvorCaptiveRig* Tie=S?S->Rig.Get():nullptr;
   auto Lash=[](const FString& Name)->int32{return Name==TEXT("wrists")?0:(Name==TEXT("thighs")?1:(Name==TEXT("belly")?2:(Name==TEXT("chest")?3:(Name==TEXT("shin_l")?4:(Name==TEXT("shin_r")?5:-1)))));};
   if(K==TEXT("s38_bound"))N=Tie&&Tie->IsBound()?1:0;else if(K==TEXT("s38_lashings"))N=Tie?Tie->Lashings:-1;else if(K==TEXT("s38_rope_cm"))N=Tie?Tie->RopeLength:-1;
   else if(K==TEXT("s38_wrist_gap"))N=Tie?Tie->WristGap:-1;else if(K==TEXT("s38_rope_err"))N=Tie?Tie->MaxWristRopeError:-1;else if(K==TEXT("s38_loose"))N=Tie?Tie->LooseCoils:-1;
   else if(K==TEXT("s38_seen"))N=Tie?(Arg==TEXT("body")?Tie->BodySeenSeconds:(Lash(Arg)>=0?Tie->SeenSeconds[Lash(Arg)]:-1.f)):-1;
   else if(K==TEXT("s38_inview"))N=Tie&&Lash(Arg)>=0&&Tie->InView(Lash(Arg))?1:0;
   else if(K==TEXT("s38_chair_error"))N=S?S->ChairFacingError:-1;
   else if(K==TEXT("s38_chair_front")){N=-1;if(S&&Tie){const FVector Front=FRotator(0,S->GetChairYaw(),0).RotateVector(FVector(0,1,0));N=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(Front|Tie->Front()),-1.f,1.f)));}}
   else if(K==TEXT("s38_lines"))N=S?S->LinesShown:-1;else if(K==TEXT("s38_script"))N=S?S->ScriptLines:-1;else if(K==TEXT("s38_needle"))N=S&&S->IsNeedle()?1:0;
   else if(K==TEXT("s38_body_visible"))N=(P->GetMesh()->IsVisible()&&!P->GetMesh()->bOwnerNoSee)?1:0;
   else if(K==TEXT("s38_pitch"))N=FRotator::NormalizeAxis(P->Camera->GetComponentRotation().Pitch);
   else if(K==TEXT("s38_syringe_grip"))N=S?S->SyringeGrip:-1;else if(K==TEXT("s38_syringe_off"))N=S?S->SyringeOffPaw:-1;
   else if(K==TEXT("s38_needle_neck"))N=S?S->NeedleNeck:-1;else if(K==TEXT("s38_needle_aim"))N=S?S->NeedleAim:-1;
   else if(K==TEXT("s38_raccoon_t"))N=S?S->GetRaccoonT():-1;
   else if(K==TEXT("s38_fin_prompt"))N=P->MeleeKit?P->MeleeKit->FinisherPrompt():-1;
   else if(K==TEXT("s38_fin_hp"))N=P->MeleeKit?P->MeleeKit->FrontEnemyHealth():-1;
   else if(K==TEXT("s38_sheet_cm")||K==TEXT("s38_sheet_off"))
   {
    FVector At;
    if(S&&S->SheetPoint(At))
    {
     const FVector To=At-P->Camera->GetComponentLocation();
     if(K==TEXT("s38_sheet_cm"))N=To.Size();
     else N=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(To.GetSafeNormal()|FRotator(0,S->GetChairFacing(),0).Vector()),-1.f,1.f)));
    }
   }
   else if(K.StartsWith(TEXT("s38_stake_")))
   {
    const UDvorStake* St=S?S->Stake.Get():nullptr;
    if(K==TEXT("s38_stake_phase"))N=St?St->Phase:-1;else if(K==TEXT("s38_stake_hit"))N=St&&St->bHit?1:0;else if(K==TEXT("s38_stake_leg_left"))N=St&&St->bLegLeft?1:0;
    else if(K==TEXT("s38_stake_victim_down"))N=St&&St->bVictimDown?1:0;else if(K==TEXT("s38_stake_tip_error"))N=St?St->TipError:-1;
    else if(K==TEXT("s38_stake_flight"))N=St?St->FlightSeconds:-1;else if(K==TEXT("s38_stake_leap"))N=St?St->LeapCm:-1;else if(K==TEXT("s38_stake_drop"))N=St?St->DropCm:-1;
    else if(K==TEXT("s38_stake_tugs"))N=St?St->Tugs:-1;else if(K==TEXT("s38_stake_bursts"))N=St?St->BloodBursts:-1;else if(K==TEXT("s38_stake_leg_gap"))N=St?St->LegHeadGap():-1;
    else if(K==TEXT("s38_stake_victim"))N=St&&St->Victim.IsValid()?(St->Victim->IsDown()?2:1):0;
    else if(K==TEXT("s38_stake_owns"))N=St&&St->Owns()?1:0;else if(K==TEXT("s38_stake_peek"))N=St?St->PeekSeconds:-1;
   }
   else if(K==TEXT("s38_knife"))N=P->MeleeKit&&P->MeleeKit->GetWeapon()==EDvorKitWeapon::Knife?1:0;
   else if(K==TEXT("s38_has_knife"))N=P->MeleeKit&&P->MeleeKit->HasKnife()?1:0;
   else if(K==TEXT("s38_prompt_key"))N=P->PromptKey;else if(K==TEXT("s38_prompt_icon"))N=P->PromptIcon;
   else if(K==TEXT("s38_z"))N=P->GetActorLocation().Z;else if(K==TEXT("s38_y"))N=P->GetActorLocation().Y;
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s%s%s=%.2f expected %.2f..%.2f"),*K,Arg.IsEmpty()?TEXT(""):TEXT(":"),*Arg,N,X.A,X.B);
  }
		else if(K.StartsWith(TEXT("s37b_"))){
   // stage 37b: the scenes (street door, computer, stroking), the living animals, the sliding doors of the shop
   float N=-1.f;const UDvorScenes* Sc=P->Scenes.Get();ADvorDesktop* Pc=Sc?Sc->DeskActor.Get():nullptr;auto* S=P->Prologue.Get();ADvorYardLife* Yard=S?S->YardLife.Get():nullptr;
   ADvorAnimal* Beast=Yard&&!X.X.IsEmpty()?Yard->FindAnimal(X.X):nullptr;
   if(K==TEXT("s37b_scene"))N=Sc?Sc->Scene:-1;else if(K==TEXT("s37b_transits"))N=Sc?Sc->Transits:-1;else if(K==TEXT("s37b_fade"))N=Sc?Sc->Fade:-1;
   else if(K==TEXT("s37b_spinner"))N=Sc&&Sc->bSpinner?1:0;else if(K==TEXT("s37b_transit_move"))N=Sc?Sc->LastTransitMove:-1;
   else if(K==TEXT("s37b_desk_ready"))N=Pc&&Pc->IsReady()?1:0;else if(K==TEXT("s37b_desk_sessions"))N=Sc?Sc->DeskSessions:-1;else if(K==TEXT("s37b_desk_used"))N=Pc&&Pc->IsUsed()?1:0;
   else if(K==TEXT("s37b_mail_open"))N=Pc&&Pc->bMailOpen?1:0;else if(K==TEXT("s37b_unread"))N=Pc?Pc->Unread:-1;else if(K==TEXT("s37b_satoshi_read"))N=Pc&&Pc->bSatoshiRead?1:0;
   else if(K==TEXT("s37b_satoshi_deleted"))N=Pc&&Pc->bSatoshiDeleted?1:0;else if(K==TEXT("s37b_chat_open"))N=Pc&&Pc->bChatOpen?1:0;else if(K==TEXT("s37b_chat_done"))N=Pc&&Pc->bChatDone?1:0;
   else if(K==TEXT("s37b_chat_lines"))N=Pc?Pc->ChatShown:-1;else if(K==TEXT("s37b_replies"))N=Pc?Pc->Replies:-1;else if(K==TEXT("s37b_keys"))N=Pc?Pc->KeysTyped:-1;
   else if(K==TEXT("s37b_icq"))N=Pc?Pc->IcqRings:-1;else if(K==TEXT("s37b_remarks"))N=Pc?Pc->Remarks:-1;else if(K==TEXT("s37b_draws"))N=Pc?Pc->Draws:-1;else if(K==TEXT("s37b_clicks"))N=Pc?Pc->Clicks:-1;
   else if(K==TEXT("s37b_wants_keys"))N=Pc&&Pc->WantsKeys()?1:0;
   else if(K==TEXT("s37b_pets"))N=Yard?Yard->Pets:-1;else if(K==TEXT("s37b_pets_done"))N=Sc?Sc->PetsDone:-1;else if(K==TEXT("s37b_pet_seconds"))N=Sc?Sc->PetSeconds:-1;
   else if(K==TEXT("s37b_cats"))N=Yard?Yard->CountCats():-1;else if(K==TEXT("s37b_dogs"))N=Yard?Yard->CountDogs():-1;else if(K==TEXT("s37b_cat_walked"))N=Yard?Yard->CatWalked:-1;
   else if(K==TEXT("s37b_leg_turn"))N=Yard?Yard->CatLegTurn:-1;else if(K==TEXT("s37b_look"))N=Yard?Yard->AnimalLook:-1;
   else if(K==TEXT("s37b_can_pet"))N=Beast&&Beast->CanPet(P->GetActorLocation(),float(P->GetVelocity().Size2D()))?1:0;else if(K==TEXT("s37b_friend"))N=Beast&&Beast->bFriend?1:0;
   else if(K==TEXT("s37b_petting"))N=Beast&&Beast->bPetting?1:0;else if(K==TEXT("s37b_mode"))N=Beast?Beast->Mode:-1;else if(K==TEXT("s37b_barks"))N=Beast?Beast->Barks:-1;
   else if(K==TEXT("s37b_beast_dist"))N=Beast?float(FVector::Dist2D(Beast->GetActorLocation(),P->GetActorLocation())):-1;
   else if(K==TEXT("s37b_step_floor"))N=P->LastStepFloor;
   else if(K==TEXT("s37b_shop_door")){N=0;for(TActorIterator<ADvorShopDoor> It(W);It;++It)N=FMath::Max(N,It->GetSlide());}
   else if(K==TEXT("s37b_shop_cycles")){N=0;for(TActorIterator<ADvorShopDoor> It(W);It;++It)N+=It->Cycles;}
   else if(K==TEXT("s37b_shop_actors")){N=0;const FName WantTag(*X.X);for(TActorIterator<AActor> It(W);It;++It)if(It->ActorHasTag(WantTag)&&!It->IsHidden())++N;}
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.3f expected %.3f..%.3f"),*K,N,X.A,X.B);
  }
		else if(K.StartsWith(TEXT("s37_"))){
   // stage 37: the awakening, the pace, the yard without people, the picture HUD, blood at the edges of the frame
   float N=-1.f;const UDvorOpening* Wake=P->Opening.Get();auto* S=P->Prologue.Get();ADvorYardLife* Yard=S?S->YardLife.Get():nullptr;
   if(K==TEXT("s37_phase"))N=Wake?Wake->Phase:-1;else if(K==TEXT("s37_eye"))N=Wake?Wake->EyeOpen:-1;else if(K==TEXT("s37_blur"))N=Wake?Wake->Blur:-1;
   else if(K==TEXT("s37_ring"))N=P->PromptRing;else if(K==TEXT("s37_prompt_key"))N=P->PromptKey;else if(K==TEXT("s37_prompt_icon"))N=P->PromptIcon;
   else if(K==TEXT("s37_body_view"))N=Wake?Wake->BodyInView:-1;else if(K==TEXT("s37_hands_view"))N=Wake?Wake->HandsInView:-1;
   else if(K==TEXT("s37_wake_seconds"))N=Wake?Wake->WakeSeconds:-1;else if(K==TEXT("s37_phone"))N=Wake?Wake->PhoneHandled:-1;else if(K==TEXT("s37_holds"))N=Wake?Wake->Holds:-1;
   else if(K==TEXT("s37_max_blur"))N=Wake?Wake->MaxBlur:-1;else if(K==TEXT("s37_speed_mul"))N=Wake?Wake->SpeedMul():-1;
   else if(K==TEXT("s37_body_visible"))N=(P->GetMesh()->IsVisible()&&!P->GetMesh()->bOwnerNoSee)?1:0;
   else if(K==TEXT("s37_body_down"))N=P->bBodyInView?1:0;
   else if(K==TEXT("s37_max_walk"))N=P->GetCharacterMovement()->MaxWalkSpeed;else if(K==TEXT("s37_speed"))N=P->GetVelocity().Size2D();
   else if(K==TEXT("s37_calm"))N=P->IsCalm()?1:0;else if(K==TEXT("s37_steps"))N=P->StepsTaken;else if(K==TEXT("s37_winded"))N=P->WindedCount;
   else if(K==TEXT("s37_residents")){N=0;for(TActorIterator<AActor> It(W);It;++It)if(It->ActorHasTag(TEXT("S29Owned"))&&!It->ActorHasTag(TEXT("S29Encounter"))&&!It->ActorHasTag(TEXT("S29WindowResident"))&&(It->IsA<ASkeletalMeshActor>()||It->ActorHasTag(TEXT("S29Civilian")))&&!It->IsHidden())++N;}
   else if(K==TEXT("s37_hidden_residents"))N=S?S->HiddenResidents:-1;
   else if(K==TEXT("s37_joys"))N=S?S->JoysFound:-1;else if(K==TEXT("s37_smoked"))N=S&&S->bSmoked?1:0;else if(K==TEXT("s37_balcony"))N=S&&S->IsOnBalcony()?1:0;
   else if(K==TEXT("s37_goal_icon"))N=S?S->GoalIcon:-1;
   else if(K==TEXT("s37_voices"))N=Yard?Yard->SoundPoints:-1;else if(K==TEXT("s37_loops"))N=Yard?Yard->CountLoops():-1;else if(K==TEXT("s37_oneshots"))N=Yard?Yard->OneShots:-1;
   else if(K==TEXT("s37_cats"))N=Yard?Yard->CountCats():-1;else if(K==TEXT("s37_crows"))N=Yard?Yard->CountVisible(TEXT("S37Crow")):-1;
   else if(K==TEXT("s37_cats_fled"))N=Yard?Yard->CatsFled:-1;else if(K==TEXT("s37_crows_flown"))N=Yard?Yard->CrowsFlown:-1;else if(K==TEXT("s37_dog_barks"))N=Yard?Yard->DogBarks:-1;
   else if(K==TEXT("s37_alarm"))N=Yard?Yard->AlarmState:-1;else if(K==TEXT("s37_alarms_done"))N=Yard?Yard->AlarmsDone:-1;
   else if(K==TEXT("s37_cars"))N=Yard?Yard->CarsSpawned:-1;else if(K==TEXT("s37_cars_done"))N=Yard?Yard->CarsDone:-1;
   else if(K==TEXT("s37_figures"))N=Yard?Yard->FiguresSpawned:-1;else if(K==TEXT("s37_figures_done"))N=Yard?Yard->FiguresDone:-1;
   else if(K==TEXT("s37_tv_windows"))N=Yard?Yard->TvWindows:-1;else if(K==TEXT("s37_lamp_drops"))N=Yard?Yard->LampDrops:-1;else if(K==TEXT("s37_inside"))N=Yard&&Yard->IsHeroInside()?1:0;
   else if(K==TEXT("s37_hud_icons"))N=ADvorHUD::LastIcons;else if(K==TEXT("s37_hud_text"))N=ADvorHUD::LastMainText;else if(K==TEXT("s37_hud_speech"))N=ADvorHUD::LastSpeechText;
   else if(K==TEXT("s37_blood_center"))N=ADvorHUD::MinSplatCenter;else if(K==TEXT("s37_blood_age"))N=P->MeleeKit?P->MeleeKit->SplatMaxAge:-1;
   else if(K==TEXT("s37_blood_now"))N=P->MeleeKit?P->MeleeKit->Splats.Num():-1;
   else if(K==TEXT("s37_blood_size")){N=0;if(P->MeleeKit)for(const auto& Spray:P->MeleeKit->Splats)N=FMath::Max(N,Spray.Size);}
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.3f expected %.3f..%.3f"),*K,N,X.A,X.B);
  }
		else if(K.StartsWith(TEXT("story_"))){
   auto* S=P->Prologue.Get();float N=-1;
   if(S){if(K==TEXT("story_stage"))N=int32(S->Stage);else if(K==TEXT("story_appointment"))N=S->bAppointment;else if(K==TEXT("story_encounters"))N=S->EncounterCount;else if(K==TEXT("story_ended"))N=S->bEnded;else if(K==TEXT("story_locked"))N=S->InputLocked();else if(K==TEXT("story_enemies")){N=0;for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)if(!It->IsHidden())++N;}
    else if(K==TEXT("story_drift"))N=S->CaptorDrift;
    else if(K==TEXT("story_floor_error"))N=S->ChairFloorError;
    else if(K==TEXT("story_chair_travel"))N=S->ChairTravel;
    else if(K==TEXT("story_pickup_error"))N=S->PickupHandError;
    else if(K==TEXT("story_eye_min"))N=S->LowestFallEye;
    else if(K==TEXT("story_pickups"))N=S->AutoLegPickups;
    else if(K==TEXT("story_vaccine"))N=S->HasVaccineProps();
    else if(K==TEXT("story_leg"))N=P->MeleeKit&&P->MeleeKit->HasLeg();
    else if(K==TEXT("story_armed"))N=P->MeleeKit&&P->MeleeKit->GetWeapon()==EDvorKitWeapon::ChairLeg;
    else if(K==TEXT("story_down"))N=S->FightDown;
    else if(K==TEXT("story_tries"))N=S->CaptiveTries;
    else if(K==TEXT("story_time"))N=S->GetSceneTime();
    else if(K==TEXT("story_health"))N=P->CombatHealth;
   }
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.3f expected %.3f..%.3f"),*K,N,X.A,X.B);
  }
		else if (K == TEXT("focus")) { D = P->GetFocusedName(); b = X.X.IsEmpty() ? D.IsEmpty() : D.Contains(X.X); }
		else if (K == TEXT("prompt")) { D = P->GetPromptString(); b = X.X.IsEmpty() ? D.IsEmpty() : D.Contains(X.X); }
		else if (K == TEXT("last")) { D = P->LastInteract; b = D == X.X; }
  else if(K.StartsWith(TEXT("shop_"))){
   auto* S=P->Shopping.Get();int32 N=-1;
   if(S){
    if(K==TEXT("shop_balance"))N=S->Wallet;
    else if(K==TEXT("shop_basket"))N=S->Basket.Num();
    else if(K==TEXT("shop_total"))N=S->Total();
    else if(K==TEXT("shop_receipts"))N=S->Receipts;
    else if(K==TEXT("shop_inventory"))N=S->Inventory.FindRef(FName(*Arg));
    else if(K==TEXT("shop_inside"))N=S->bInside?1:0;
    else if(K==TEXT("shop_locked"))N=S->bCheckout?1:0;
    else if(K==TEXT("shop_home"))N=S->bReturnedHome?1:0;
   }
   D=FString::Printf(TEXT("%s:%s=%d expected %.0f..%.0f"),*K,*Arg,N,X.A,X.B);b=N>=X.A&&N<=X.B;
  }
		else if (K == TEXT("hands")) { D = P->LastHandsResult; b = D == X.X; }
		else if (K == TEXT("seated")) { D = FString::Printf(TEXT("seated=%d in=%d seat=%s"), P->IsSeated() ? 1 : 0, P->IsInSeat() ? 1 : 0, *P->GetSeatName()); b = bWant ? P->IsSeated() : !P->IsInSeat(); }
		else if (K == TEXT("seat_name")) { D = P->GetSeatName(); b = D == X.X; }
		else if (K == TEXT("sw"))
		{
			ADvorSwitch* S = Cast<ADvorSwitch>(DvorFindLabel(W, Arg));
			if (!S) D = TEXT("switch not found");
			else
			{
				D = FString::Printf(TEXT("on=%d lights=%d/%d"), S->IsOn() ? 1 : 0, S->CountVisibleLights(), S->CountLights());
				b = S->IsOn() == bWant && S->CountLights() > 0 && (bWant ? S->CountVisibleLights() == S->CountLights() : S->CountVisibleLights() == 0);
			}
		}
		else if (K == TEXT("door"))
		{
			ADvorDoor* Dr = Cast<ADvorDoor>(DvorFindLabel(W, Arg));
			if (!Dr) D = TEXT("door not found"); else { D = FString::Printf(TEXT("open=%d angle=%.1f"), Dr->IsOpen() ? 1 : 0, Dr->GetCurrentAngle()); b = Dr->IsOpen() == bWant; }
		}
		else if (K == TEXT("door_angle"))
		{
			ADvorDoor* Dr = Cast<ADvorDoor>(DvorFindLabel(W, Arg));
			if (!Dr) D = TEXT("door not found"); else { D = FString::Printf(TEXT("angle=%.1f want>=%.1f"), FMath::Abs(Dr->GetCurrentAngle()), X.A); b = FMath::Abs(Dr->GetCurrentAngle()) >= X.A; }
		}
		else if (K == TEXT("occupied"))
		{
			ADvorSeat* S = Cast<ADvorSeat>(DvorFindLabel(W, Arg));
			if (!S) D = TEXT("seat not found"); else { D = FString::Printf(TEXT("occupied=%d reserved=%d"), S->IsOccupied() ? 1 : 0, S->bReserved ? 1 : 0); b = S->IsOccupied() == bWant; }
		}
		else if (K == TEXT("busy")) { D = H->GetActName(); b = H->IsBusy() == bWant; }
		else if (K == TEXT("beer_on")) { D = FString::Printf(TEXT("left=%.1f"), H->GetBeerTimeLeft()); b = H->GetBeerTimeLeft() > 0.f; }
		else if (K == TEXT("pos_kept")) { const float Dd = FVector::Dist2D(L, P->GetSeatStandLoc()); D = FString::Printf(TEXT("drift=%.1f"), Dd); b = Dd < 5.f; }
		else if (K == TEXT("cam_seat"))
		{
			ADvorSeat* S = P->GetSeat();
			if (!S) D = TEXT("no seat");
			else
			{
				const FVector Tgt = P->GetSeatCamTarget();
				const float Dd = FVector::Dist(Cam, Tgt);
				D = FString::Printf(TEXT("cam=%s target=%s eye=%s d=%.1f pulled=%.1f standing_eye_z=%.0f"), *Cam.ToString(), *Tgt.ToString(), *S->GetEyeWorld().ToString(), Dd, FVector::Dist(Tgt, S->GetEyeWorld()), L.Z + P->EyeHeight);
				b = Dd < 3.f && Cam.Z < L.Z + P->EyeHeight - 15.f;
			}
		}
		else if (K == TEXT("cam_clear"))
		{
			FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorCam), false, P);
			if (AActor* S = P->GetSeat()) Q.AddIgnoredActor(S);
			FHitResult Hit;
			const bool bHit = W->SweepSingleByChannel(Hit, Cam, Cam + FVector(0, 0, 0.1f), FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(X.A > 0 ? X.A : 8.f), Q);
			D = bHit ? FString::Printf(TEXT("overlaps %s"), Hit.GetActor() ? *Hit.GetActor()->GetActorNameOrLabel() : TEXT("?")) : TEXT("clear");
			b = !bHit;
		}
		else if (K == TEXT("capsule_clear"))
		{
			FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorCap), false, P);
			const UCapsuleComponent* C = P->GetCapsuleComponent();
			TArray<FOverlapResult> Ov;
			W->OverlapMultiByChannel(Ov, L, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(C->GetScaledCapsuleRadius() - 2.f, C->GetScaledCapsuleHalfHeight() - 4.f), Q);
			int32 N = 0; for (const FOverlapResult& R : Ov) if (R.bBlockingHit) { ++N; D += (R.GetActor() ? R.GetActor()->GetActorNameOrLabel() : TEXT("?")) + TEXT(" "); }
			b = N == 0; if (b) D = TEXT("clear");
		}
		else if (K == TEXT("walking")) { D = FString::Printf(TEXT("mode=%d"), int32(P->GetCharacterMovement()->MovementMode)); b = P->GetCharacterMovement()->MovementMode == MOVE_Walking; }
		else if (K == TEXT("consistent"))
		{
			int32 Mine = 0; for (TActorIterator<ADvorSeat> It(W); It; ++It) if (It->Occupant == P) ++Mine;
			D = FString::Printf(TEXT("in=%d seated=%d claimed=%d mode=%d"), P->IsInSeat() ? 1 : 0, P->IsSeated() ? 1 : 0, Mine, int32(P->GetCharacterMovement()->MovementMode));
			b = P->IsInSeat() ? (Mine == 1) : (Mine == 0 && P->GetCharacterMovement()->MovementMode == MOVE_Walking);
		}
		else if (K == TEXT("lying")) { D = FString::Printf(TEXT("lying=%d"), P->IsLying() ? 1 : 0); b = P->IsLying() == bWant; }
		else if (K == TEXT("seat_look"))
		{
			// seat_look;;min;max;;pitch|yaw : relative seated look within [A,B]
			const FRotator SL = P->GetSeatLook();
			const float V = X.X == TEXT("yaw") ? SL.Yaw : SL.Pitch;
			D = FString::Printf(TEXT("pitch=%.2f yaw=%.2f"), SL.Pitch, SL.Yaw); b = V >= X.A && V <= X.B;
		}
		else if (K == TEXT("seat_facing"))
		{
			// camera forward yaw vs seat facing within A degrees
			ADvorSeat* S = P->GetSeat();
			const float CY = P->Camera->GetComponentRotation().Yaw;
			const float Dy = S ? FMath::Abs(FMath::FindDeltaAngleDegrees(CY, S->GetSitFacingYaw())) : 999.f;
			D = FString::Printf(TEXT("cam_yaw=%.1f facing=%.1f d=%.1f"), CY, S ? S->GetSitFacingYaw() : 0.f, Dy); b = Dy <= (X.A > 0.f ? X.A : 3.f);
		}
		else if (K == TEXT("driving")) { D = FString::Printf(TEXT("driving=%d in_car=%d hidden=%d"), P->IsDriving() ? 1 : 0, P->IsInCar() ? 1 : 0, P->IsHidden() ? 1 : 0); b = bWant ? (P->IsDriving() && P->IsHidden()) : (!P->IsInCar() && !P->IsHidden()); }
		else if (K == TEXT("view_car")) { AActor* VT = PC->GetViewTarget(); D = VT ? VT->GetName() : TEXT("none"); b = (Cast<ADvorDrivableCar>(VT) != nullptr) == bWant; }
		else if (K == TEXT("car_moved")) { ADvorDrivableCar* Cr = FindCar(Arg); const float Dd = Cr ? FVector::Dist2D(Cr->GetActorLocation(), CarMarkLoc) : -1.f; D = FString::Printf(TEXT("moved=%.0f want>=%.0f"), Dd, X.A); b = Dd >= X.A; }
		else if (K == TEXT("car_still")) { ADvorDrivableCar* Cr = FindCar(Arg); const float Dd = Cr ? FVector::Dist2D(Cr->GetActorLocation(), CarMarkLoc) : 1e9f; D = FString::Printf(TEXT("moved=%.1f want<=%.1f"), Dd, X.A); b = Dd <= X.A; }
		else if (K == TEXT("car_turned")) { ADvorDrivableCar* Cr = FindCar(Arg); const float Dy = Cr ? FMath::FindDeltaAngleDegrees(CarMarkYaw, Cr->GetYaw()) : 0.f; D = FString::Printf(TEXT("dyaw=%.1f want %s%.0f"), Dy, X.X == TEXT("left") ? TEXT("<=-") : TEXT(">="), X.A); b = X.X == TEXT("left") ? Dy <= -X.A : (X.X == TEXT("right") ? Dy >= X.A : FMath::Abs(Dy) >= X.A); }
		else if (K == TEXT("car_speed")) { ADvorDrivableCar* Cr = FindCar(Arg); const float V = Cr ? Cr->GetSpeedKmh() : -1.f; D = FString::Printf(TEXT("kmh=%.1f fwd=%.0f"), V, Cr ? Cr->GetForwardSpeed() : 0.f); b = X.X == TEXT("max") ? (V >= 0.f && V <= X.A) : (X.X == TEXT("reverse") ? (Cr && Cr->GetForwardSpeed() < -X.A) : V >= X.A); }
		else if (K == TEXT("car_slip")) { ADvorDrivableCar* Cr = FindCar(Arg); const float V = Cr ? Cr->GetSlipSpeed() : 0.f; D = FString::Printf(TEXT("slip=%.0f"), V); b = V >= X.A; }
		else if (K == TEXT("car_wheels")) { ADvorDrivableCar* Cr = FindCar(Arg); const float V = Cr ? Cr->GetWheelTurns() : 0.f; D = FString::Printf(TEXT("turns=%.2f steer=%.1f"), V, Cr ? Cr->GetSteerDeg() : 0.f); b = FMath::Abs(V) >= X.A; }
		else if (K == TEXT("car_tilt")) { ADvorDrivableCar* Cr = FindCar(Arg); D = Cr ? FString::Printf(TEXT("pitch=%.2f roll=%.2f"), Cr->GetBodyPitch(), Cr->GetBodyRoll()) : TEXT("no car"); b = Cr && FMath::Max(FMath::Abs(Cr->GetBodyPitch()), FMath::Abs(Cr->GetBodyRoll())) >= X.A; }
		else if (K == TEXT("car_wall_hits")) { ADvorDrivableCar* Cr = FindCar(Arg); const int32 N = Cr ? Cr->GetWallHits() - CarMarkWallHits : 0; D = FString::Printf(TEXT("wall_hits=%d last=%s"), N, Cr ? *Cr->GetLastHit() : TEXT("")); b = N >= int32(X.A); }
		else if (K == TEXT("ped_down"))
		{
			int32 N = 0; FString Who;
			for (TActorIterator<ADvorPedestrian> It(W); It; ++It) if (It->IsDown()) { ++N; Who += It->GetName() + (It->IsRagdoll() ? TEXT("(ragdoll) ") : TEXT("(tumble) ")); }
			ADvorDrivableCar* Cr = FindCar(Arg);
			D = FString::Printf(TEXT("down=%d car_ped_hits=%d %s"), N, Cr ? Cr->GetPedHits() - CarMarkPedHits : -1, *Who); b = N >= int32(X.A);
		}
		else if (K == TEXT("car_cam"))
		{
			// chase camera yaw relative to the car nose within [A, B] (deg, -180..180); X = "abs": |yaw| within [A, B]
			ADvorDrivableCar* Cr = FindCar(Arg);
			const float CamRelY = Cr ? Cr->GetCamRelYaw() : 0.f, CamP = Cr ? Cr->GetCamPitch() : 0.f;
			D = FString::Printf(TEXT("rel_yaw=%.1f pitch=%.1f lookback=%d"), CamRelY, CamP, Cr && Cr->IsLookBack() ? 1 : 0);
			b = Cr && (X.X == TEXT("abs") ? (FMath::Abs(CamRelY) >= X.A && FMath::Abs(CamRelY) <= X.B) : (CamRelY >= X.A && CamRelY <= X.B));
		}
		else if (K == TEXT("car_pitch"))
		{
			ADvorDrivableCar* Cr = FindCar(Arg);
			const float CamP = Cr ? Cr->GetCamPitch() : 0.f;
			D = FString::Printf(TEXT("pitch=%.1f want %.1f..%.1f"), CamP, X.A, X.B); b = Cr && CamP >= X.A && CamP <= X.B;
		}
		else if (K == TEXT("car_arm"))
		{
			ADvorDrivableCar* Cr = FindCar(Arg);
			const float ArmT = Cr ? Cr->GetArmTarget() : 0.f, ArmC = Cr ? Cr->GetArmCurrent() : 0.f;
			D = FString::Printf(TEXT("arm_target=%.0f arm_now=%.0f want %.0f..%.0f"), ArmT, ArmC, X.A, X.B); b = Cr && ArmT >= X.A && ArmT <= X.B && FMath::Abs(ArmC - ArmT) < 40.f;
		}
		else if (K == TEXT("cam_dist"))
		{
			// player camera distance from the pawn: > A in third person, < A in first person (X = "far"/"near")
			const FVector CamL = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : Cam;
			ADvorDrivableCar* Cr = FindCar(Arg);
			const FVector Ref = (Cr && P->IsInCar()) ? Cr->GetActorLocation() : Cam;
			const float Dd = FVector::Dist(CamL, Ref);
			D = FString::Printf(TEXT("cam=%s ref=%s d=%.0f"), *CamL.ToString(), *Ref.ToString(), Dd); b = X.X == TEXT("near") ? Dd <= X.A : Dd >= X.A;
		}
		// ---- stage 16
		else if (K == TEXT("parkour")) { D = FString::Printf(TEXT("last=%s count=%d active=%d"), *P->LastParkour, P->ParkourCount, P->IsParkouring() ? 1 : 0); b = P->ParkourCount >= int32(X.A) && (X.X.IsEmpty() || P->LastParkour.StartsWith(X.X)); }
		else if (K == TEXT("pos_x") || K == TEXT("pos_y") || K == TEXT("pos_z"))
		{
			const float V = K == TEXT("pos_x") ? L.X : (K == TEXT("pos_y") ? L.Y : L.Z);
			D = FString::Printf(TEXT("pos=%s want %.0f..%.0f"), *L.ToString(), X.A, X.B); b = V >= X.A && V <= X.B;
		}
		else if (K == TEXT("car_x") || K == TEXT("car_y") || K == TEXT("car_z"))
		{
			ADvorDrivableCar* Cr = FindCar(Arg);
			const FVector CL = Cr ? Cr->GetActorLocation() : FVector(1e9f);
			const float V = K == TEXT("car_x") ? CL.X : (K == TEXT("car_y") ? CL.Y : CL.Z);
			D = FString::Printf(TEXT("car=%s want %.0f..%.0f stepups=%d last=%s"), *CL.ToString(), X.A, X.B, Cr ? Cr->GetStepUps() : -1, Cr ? *Cr->GetLastHit() : TEXT("")); b = Cr && V >= X.A && V <= X.B;
		}
		else if (K == TEXT("car_stepups")) { ADvorDrivableCar* Cr = FindCar(Arg); D = FString::Printf(TEXT("stepups=%d"), Cr ? Cr->GetStepUps() : -1); b = Cr && Cr->GetStepUps() >= int32(X.A); }
		else if (K == TEXT("car_knocks")) { ADvorDrivableCar* Cr = FindCar(Arg); D = FString::Printf(TEXT("knocks=%d last=%s"), Cr ? Cr->GetKnockHits() : -1, Cr ? *Cr->GetLastHit() : TEXT("")); b = Cr && Cr->GetKnockHits() >= int32(X.A); }
		else if (K == TEXT("knockables") || K == TEXT("knocked") || K == TEXT("leaf_nocol"))
		{
			ADvorWorldSetup* WS = ADvorWorldSetup::Get(P);
			const int32 N = !WS ? -1 : (K == TEXT("knockables") ? WS->NumKnockables : (K == TEXT("knocked") ? WS->CountKnocked() : WS->NumLeafNoCol));
			D = FString::Printf(TEXT("%s=%d want>=%.0f"), *K, N, X.A); b = N >= int32(X.A);
			if (WS && !Arg.IsEmpty()) { ADvorKnockable* Kn = WS->FindKnockable(Arg); D += Kn ? FString::Printf(TEXT(" %s moved=%.0f hits=%d mass=%.0f"), *Kn->GetOrigLabel(), Kn->GetDisplacement(), Kn->GetHits(), Kn->GetMass()) : TEXT(" (not knockable)"); if (!Kn) b = false; else if (K == TEXT("knocked")) b = Kn->GetDisplacement() > X.A; }
		}
		else if (K == TEXT("car_slowmo")) { ADvorDrivableCar* Cr = FindCar(Arg); D = FString::Printf(TEXT("slowmo=%d active=%d dilation=%.2f"), Cr ? Cr->GetSlowMoCount() : -1, Cr && Cr->IsSlowMo() ? 1 : 0, UGameplayStatics::GetGlobalTimeDilation(P)); b = Cr && Cr->GetSlowMoCount() >= int32(X.A); }
		else if (K == TEXT("kicks")) { D = FString::Printf(TEXT("kicks=%d"), P->KickCount); b = P->KickCount >= int32(X.A); }
		else if (K == TEXT("blood")) { D = FString::Printf(TEXT("decals=%d bursts=%d"), ADvorBloodFX::GetDecalCount(), ADvorBloodFX::GetBurstCount()); b = ADvorBloodFX::GetDecalCount() >= int32(X.A) && ADvorBloodFX::GetBurstCount() >= 1; }
		else if (K == TEXT("dilation")) { const float Dl = UGameplayStatics::GetGlobalTimeDilation(P); D = FString::Printf(TEXT("dilation=%.2f want %.2f..%.2f"), Dl, X.A, X.B); b = Dl >= X.A && Dl <= X.B; }
		else if (K == TEXT("screen"))
		{
			ADvorWorldSetup* WS = ADvorWorldSetup::Get(P);
			ADvorMatrixScreen* Sc = WS ? WS->Screen.Get() : nullptr;
			D = Sc ? FString::Printf(TEXT("placed=%d typed=%d page=%d shown=\"%s\" at=%s"), Sc->IsPlaced() ? 1 : 0, Sc->GetTypedChars(), Sc->GetPage(), *Sc->GetShownText(), *Sc->GetActorLocation().ToString()) : TEXT("no screen");
			b = Sc && Sc->IsPlaced() && Sc->GetTypedChars() >= int32(X.A);
		}
		else if (K == TEXT("absent")) { AActor* A = DvorFindLabel(W, Arg); D = A ? FString::Printf(TEXT("present hidden=%d"), A->IsHidden() ? 1 : 0) : TEXT("absent"); b = A == nullptr; }
		else if (K == TEXT("nocol"))
		{
			AActor* A = DvorFindLabel(W, Arg);
			int32 NC = 0, NAll = 0;
			if (A) { TInlineComponentArray<UPrimitiveComponent*> Pr(A); for (UPrimitiveComponent* C : Pr) { ++NAll; if (C->GetCollisionEnabled() == ECollisionEnabled::NoCollision) ++NC; } }
			D = A ? FString::Printf(TEXT("nocollision %d/%d"), NC, NAll) : TEXT("actor not found"); b = A && NAll > 0 && NC == NAll;
		}
        else if(K==TEXT("kick_hits")||K==TEXT("shots")||K==TEXT("ammo")||K==TEXT("weapon")){
            const float N=K==TEXT("kick_hits")?P->KickHits:(K==TEXT("shots")?P->ShotsFired:(K==TEXT("ammo")?P->Ammo:(P->bHasWeapon?1:0)));
            D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f"),*K,N,X.A,X.B);b=N>=X.A&&N<=X.B;
        }
		else if(K==TEXT("health")||K==TEXT("stamina")||K==TEXT("melee_hits")||K==TEXT("blocks")){
            const float N=K==TEXT("health")?P->CombatHealth:(K==TEXT("stamina")?P->CombatStamina:(K==TEXT("blocks")?P->Blocks:P->MeleeHits));
            D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f"),*K,N,X.A,X.B);b=N>=X.A&&N<=X.B;
        }
        else if(K==TEXT("enemy_health")||K==TEXT("enemy_down")||K==TEXT("enemy_hits")){
            ADvorEnemy* E=Cast<ADvorEnemy>(DvorFindLabel(W,Arg));
            float N=!E?-1:(K==TEXT("enemy_health")?E->Health:(K==TEXT("enemy_down")?(E->IsDown()?1:0):E->HitsGiven));
            D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f"),*K,N,X.A,X.B);b=E&&N>=X.A&&N<=X.B;
        }
        else if(K==TEXT("anim_steady")||K==TEXT("anim_steady_ratio")){
          // stage 39: foot slide while the body goes straight at an even pace
          float Slide=0,Body=0;int32 Cnt=0;
          for(TActorIterator<ADvorEnemy> It(W);It;++It){
            if(It->IsDown()||(Arg==TEXT("parade")&&!It->ActorHasTag(TEXT("DvorParade")))||It->SteadyPlant<=.5f)continue;
            Slide+=It->GetSteadySlide();Body+=It->GetSteadySpeed();++Cnt;
          }
          const float N=K==TEXT("anim_steady")?(Cnt?Slide/Cnt:-1.f):(Body>1.f?100.f*Slide/Body:-1.f);
          b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f (enemies %d, body %.0f cm/s, slide %.1f cm/s)"),*K,N,X.A,X.B,Cnt,Cnt?Body/Cnt:0.f,Cnt?Slide/Cnt:0.f);
        }
        else if(K==TEXT("anim_slide")||K==TEXT("anim_ratio")||K==TEXT("anim_n")||K==TEXT("anim_sets")){
          // stage 39: the foot-slide meter over every furry that has been moving (Arg "parade": the review line only)
          float Slide=0,Body=0;int32 Cnt=0,Sets=0;
          for(TActorIterator<ADvorEnemy> It(W);It;++It){
            if(It->IsDown()||(Arg==TEXT("parade")&&!It->ActorHasTag(TEXT("DvorParade"))))continue;
            if(It->Loco)++Sets;
            if(It->PlantTime>.5f){Slide+=It->GetSlide();Body+=It->GetSlideSpeed();++Cnt;}
          }
          const float N=K==TEXT("anim_n")?Cnt:(K==TEXT("anim_sets")?Sets:(K==TEXT("anim_slide")?(Cnt?Slide/Cnt:-1.f):(Body>1.f?100.f*Slide/Body:-1.f)));
          b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f (enemies %d, body %.0f cm/s, slide %.1f cm/s)"),*K,N,X.A,X.B,Cnt,Cnt?Body/Cnt:0.f,Cnt?Slide/Cnt:0.f);
        }
        else if(K==TEXT("anim_sprint")){
          // stage 40: mean share of the sprint loop in the moving furries (Arg "parade": the review line only)
          float Sum=0;int32 Cnt=0;
          for(TActorIterator<ADvorEnemy> It(W);It;++It){
            if(It->IsDown()||(Arg==TEXT("parade")&&!It->ActorHasTag(TEXT("DvorParade"))))continue;
            const USkeletalMeshComponent* M=Cast<USkeletalMeshComponent>(It->GetBodyComp());
            if(const UDvorBlendAnim* A=M?Cast<UDvorBlendAnim>(M->GetAnimInstance()):nullptr){Sum+=A->LocoSprint;++Cnt;}
          }
          const float N=Cnt?Sum/Cnt:-1.f;
          b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f (enemies %d)"),*K,N,X.A,X.B,Cnt);
        }
        else if(K==TEXT("moves_strikes")||K==TEXT("moves_reacts")||K==TEXT("moves_deaths")||K==TEXT("moves_pawgap")||K==TEXT("moves_sets")||K==TEXT("moves_fall")||K==TEXT("moves_hips")||K==TEXT("moves_blows")||K==TEXT("moves_specials")){
          // stage 40: use of the recorded move library (Arg: only the furries with this tag, e.g. DvorDuel)
          int32 St=0,Re=0,De=0,Sets=0,GapN=0,Spc=0;float Gap=0,Fall=0,Hip=-1000.f;
          for(TActorIterator<ADvorEnemy> It(W);It;++It){
            if(!Arg.IsEmpty()&&!It->ActorHasTag(FName(*Arg)))continue;
            St+=It->MoveStrikes;Re+=It->MoveReacts;De+=It->MoveDeaths;Spc+=It->MoveSpecials;if(It->Moves)++Sets;Gap+=It->PawGapSum;GapN+=It->PawGapN;
            if(It->IsDown()){Fall=FMath::Max(Fall,It->MaxFallSpeed);Hip=FMath::Max(Hip,It->CorpseHipHeight());}
          }
          const float N=K==TEXT("moves_strikes")?St:(K==TEXT("moves_reacts")?Re:(K==TEXT("moves_deaths")?De:(K==TEXT("moves_sets")?Sets:(K==TEXT("moves_fall")?Fall:(K==TEXT("moves_hips")?Hip:(K==TEXT("moves_blows")?GapN:(K==TEXT("moves_specials")?Spc:(GapN?Gap/GapN:-1.f))))))));
          b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f (strikes %d, reacts %d, deaths %d, blows %d, paw gap %.1f)"),*K,N,X.A,X.B,St,Re,De,GapN,GapN?Gap/GapN:-1.f);
        }
        else if(K==TEXT("enemy_clear")){
          b=true;
          for(TActorIterator<ADvorEnemy> It(W);It;++It){
            FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemySpawnClear),false,*It);TArray<FOverlapResult> Ov;
            W->OverlapMultiByChannel(Ov,It->GetActorLocation(),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(32,86),Q);
            for(const auto& R:Ov)if(R.bBlockingHit){b=false;D+=It->GetActorNameOrLabel()+TEXT(":")+GetNameSafe(R.GetActor())+TEXT(" ");}
          }if(b)D=TEXT("all enemy capsules clear");
        }
        else if(K==TEXT("role_special")||K==TEXT("role_throws")||K==TEXT("role_calls")||K==TEXT("role_dodges")||K==TEXT("role_buff")||K==TEXT("enemy_hip")||K==TEXT("enemy_switches")||K==TEXT("enemy_distance")||K==TEXT("enemy_alerted")||K==TEXT("enemy_paths")||K==TEXT("enemy_travel")){
          auto* E=Cast<ADvorEnemy>(DvorFindLabel(W,Arg));float N=-1;
          if(E){
            if(K==TEXT("role_special"))N=E->Specials;else if(K==TEXT("role_throws"))N=E->Projectiles;else if(K==TEXT("role_calls"))N=E->Calls;
            else if(K==TEXT("role_dodges"))N=E->Dodges;else if(K==TEXT("role_buff"))N=E->BuffRemaining;
            else if(K==TEXT("enemy_hip"))N=E->MaxMeshOffset;else if(K==TEXT("enemy_switches"))N=E->LocomotionChanges;
            else if(K==TEXT("enemy_distance"))N=FVector::Dist2D(E->GetActorLocation(),P->GetActorLocation());
            else if(K==TEXT("enemy_paths"))N=E->PathQueries;else if(K==TEXT("enemy_travel"))N=E->GetTravelled();else N=E->IsAlerted()?1:0;
          }b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f"),*K,N,X.A,X.B);
        }
        else if(K==TEXT("bottle_broken")||K==TEXT("bottle_hits")||K==TEXT("grabbed")||K==TEXT("grab_escape")){
          float N=K==TEXT("bottle_broken")?ADvorThrownBottle::Shattered:(K==TEXT("bottle_hits")?ADvorThrownBottle::PlayerHits:(K==TEXT("grab_escape")?P->GrabsEscaped:(P->Grabber.IsValid()?1:0)));
          b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.0f"),*K,N);
        }
        else if(K==TEXT("fp_hidden")){b=P->GetMesh()->bOwnerNoSee;D=FString::Printf(TEXT("ownerNoSee=%d"),b);}
        else if(K==TEXT("fp_leg")){const float N=P->KickView&&P->KickView->IsVisible()?1.f:0.f;b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("legVisible=%.0f"),N);}
        else if(K==TEXT("world_hits")||K==TEXT("strike_combo")||K==TEXT("enemy_taken")){
          auto* E=Cast<ADvorEnemy>(DvorFindLabel(W,Arg));float N=K==TEXT("world_hits")?P->WorldHits:(K==TEXT("strike_combo")?P->Combo:(E?E->HitsTaken:-1));b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.0f"),*K,N);
        }
        else if(K==TEXT("prop_moved")){
          auto* A=DvorFindLabel(W,Arg);float Dist=-1;
          if(A)for(FName Tag:A->Tags){FString S=Tag.ToString();if(S.RemoveFromStart(TEXT("TestOrigin="))){TArray<FString> V;S.ParseIntoArray(V,TEXT(","));if(V.Num()==3)Dist=FVector::Dist(A->GetActorLocation(),FVector(FCString::Atof(*V[0]),FCString::Atof(*V[1]),FCString::Atof(*V[2])));}}
          b=Dist>=X.A&&Dist<=X.B;D=FString::Printf(TEXT("displacement=%.1f cm"),Dist);
        }
        else if(K==TEXT("furry_roster")){
          TSet<FString> Meshes;bool Valid=true;int Count=0;
          for(TActorIterator<ADvorEnemy> It(W);It;++It){++Count;const FString Path=GetPathNameSafe(It->BodyMesh);Valid&=Path.Contains(TEXT("/Furries/"));Meshes.Add(Path);Valid&=It->AttackAnim&&It->HitAnim&&It->WalkAnim;}
          b=Valid&&Count==9&&Meshes.Num()==9;D=FString::Printf(TEXT("enemies=%d uniqueMeshes=%d valid=%d"),Count,Meshes.Num(),Valid);
        }
        else D = TEXT("unknown expect ") + K;
		HRecord(Id + X.S + (X.X.IsEmpty() ? FString() : TEXT("=") + X.X), b, D);
		NextWp(); return;
	}
	if (X.Op == TEXT("end"))
	{
		for (const TCHAR* K : { TEXT("W"), TEXT("S"), TEXT("A"), TEXT("D"), TEXT("SpaceBar") }) P->DvorTestKey(K, false);
		Report->SetArrayField(TEXT("checks"), HChecks);
		Report->SetNumberField(TEXT("pass"), HPass);
		Report->SetNumberField(TEXT("fail"), HFail);
		Log(FString::Printf(TEXT("interact summary pass=%d fail=%d"), HPass, HFail));
		Finish();
		return;
	}
	HRecord(Id + TEXT("unknown_op_") + X.Op, false, TEXT("")); NextWp();
}
