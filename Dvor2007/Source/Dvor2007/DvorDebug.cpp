// Stage 35: debug / review console commands (not gameplay).
#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "DvorCharacter.h"
#include "DvorEnemy.h"
#include "DvorHorde.h"
#include "DvorLoco.h"
#include "DvorBlendAnim.h"
#include "DvorDismember.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/WorldSettings.h"
#include "Kismet/GameplayStatics.h"

// dvor.yard.dump <file>: every small static mesh near the ground with the surface it stands on (label, mesh, material).
// Used to review what is standing on the yard drives.
static FAutoConsoleCommandWithWorldAndArgs GYardDump(TEXT("dvor.yard.dump"), TEXT("dvor.yard.dump <file.tsv> [maxZ]: list small props near the ground and the surface under them."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		if (!W || Args.Num() < 1) return;
		const float MaxZ = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 260.f;
		FString Out = TEXT("label\tclass\tmesh\tx\ty\tz\tex\tey\tez\tmobility\thidden\tunder_label\tunder_mesh\tunder_mat\tunder_z\tlevel\n");
		int32 N = 0;
		for (TActorIterator<AActor> It(W); It; ++It)
		{
			AActor* A = *It;
			TInlineComponentArray<UStaticMeshComponent*> Comps(A);
			for (UStaticMeshComponent* C : Comps)
			{
				if (!C || !C->GetStaticMesh() || C->IsA<UInstancedStaticMeshComponent>() || !C->IsRegistered()) continue;
				const FBoxSphereBounds B = C->Bounds;
				if (B.BoxExtent.GetMax() > 420.f || B.Origin.Z - B.BoxExtent.Z > MaxZ || B.Origin.Z + B.BoxExtent.Z < -120.f) continue;
				FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorYardDump), false, A);
				FHitResult H;
				const FVector Top(B.Origin.X, B.Origin.Y, B.Origin.Z + B.BoxExtent.Z + 5.f);
				FString UL, UM, UMat; float UZ = -99999.f;
				if (W->LineTraceSingleByChannel(H, Top, Top - FVector(0, 0, B.BoxExtent.Z * 2.f + 400.f), ECC_Visibility, Q))
				{
					UL = H.GetActor() ? H.GetActor()->GetActorNameOrLabel() : TEXT("-");
					if (const UStaticMeshComponent* SC = Cast<UStaticMeshComponent>(H.GetComponent())) { UM = GetNameSafe(SC->GetStaticMesh()); UMat = GetNameSafe(SC->GetMaterial(0)); }
					else if (H.GetComponent()) { UM = H.GetComponent()->GetClass()->GetName(); UMat = GetNameSafe(H.GetComponent()->GetMaterial(0)); }
					UZ = H.ImpactPoint.Z;
				}
				Out += FString::Printf(TEXT("%s\t%s\t%s\t%.0f\t%.0f\t%.0f\t%.0f\t%.0f\t%.0f\t%d\t%d\t%s\t%s\t%s\t%.0f\t%s\n"),
					*A->GetActorNameOrLabel(), *A->GetClass()->GetName(), *GetNameSafe(C->GetStaticMesh()), B.Origin.X, B.Origin.Y, B.Origin.Z,
					B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z, int32(C->Mobility.GetValue()), (A->IsHidden() || !C->IsVisible()) ? 1 : 0,
					*UL, *UM, *UMat, UZ, A->GetLevel() ? *A->GetLevel()->GetOuter()->GetName() : TEXT("-"));
				++N;
			}
		}
		const bool bOk = FFileHelper::SaveStringToFile(Out, *Args[0], FFileHelper::EEncodingOptions::ForceUTF8);
		UE_LOG(LogTemp, Display, TEXT("DVOR_DEBUG yard dump rows=%d saved=%d %s"), N, bOk ? 1 : 0, *Args[0]);
	}));

static FAutoConsoleCommandWithWorldAndArgs GGiveRifle(TEXT("dvor.give.akm"), TEXT("dvor.give.akm [rounds] [reserve]: give and equip the AKM (test)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* C = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!C) return;
		C->GiveRifle(Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 30, Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 90);
		UE_LOG(LogTemp, Display, TEXT("DVOR_WEAPON give akm ammo=%d reserve=%d"), C->Ammo, C->ReserveAmmo);
	}));

// ---------------------------------------------------------------- stage 39: animation review
// dvor.anim.parade <speed> [face offset] [length] [depth] [width] [species,species]: one furry of every species (or of the
// listed ones: the line is then made anew) runs a rectangle circuit in
// front of the hero at a fixed speed: the near lane crosses his view from left to right at Depth, the far lane comes back
// at Depth + Width (face offset 0 runs forward, 90 steps sideways, 180 backs away). Called again it only changes the speed
// and the offset of the same line. No fighting meanwhile; the foot-slide meters start from zero.
static FAutoConsoleCommandWithWorldAndArgs GAnimParade(TEXT("dvor.anim.parade"), TEXT("dvor.anim.parade <speed cm/s> [face offset deg] [length cm] [depth cm] [width cm]: every species runs a circuit across the view (animation review)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* P = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!P) return;
		const float Speed = Args.Num() > 0 ? FCString::Atof(*Args[0]) : 330.f, Face = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 0.f;
		const float Len = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 1400.f, Depth = Args.Num() > 3 ? FCString::Atof(*Args[3]) : 310.f;
		const float Width = Args.Num() > 4 ? FCString::Atof(*Args[4]) : 280.f;
		TArray<FString> Only;
		if (Args.Num() > 5) Args[5].ParseIntoArray(Only, TEXT(","));
		TArray<ADvorEnemy*> Line;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It) if (It->ActorHasTag(TEXT("DvorParade")) && !It->IsDown()) Line.Add(*It);
		if (Only.Num() > 0) { for (ADvorEnemy* E : Line) E->Destroy(); Line.Reset(); }
		const bool bNew = Line.Num() == 0;
		if (bNew)
		{
			UDvorHordeDirector* H = P->FindComponentByClass<UDvorHordeDirector>();
			if (!H) { UE_LOG(LogTemp, Warning, TEXT("DVOR_ANIM parade: no horde director on the hero")); return; }
			if (H->IsActive()) H->End(true);
			static const TCHAR* Keys[] = { TEXT("fox"), TEXT("hare"), TEXT("hyena"), TEXT("raccoon"), TEXT("cat"), TEXT("skunk"), TEXT("bear") };
			for (const TCHAR* K : Keys)
			{
				if (Only.Num() > 0 && !Only.Contains(K)) continue;
				const FVector At = P->GetActorLocation() + FVector(0, 0, 400.f + 200.f * Line.Num());
				if (ADvorEnemy* E = H->SpawnNow(K, &At)) { E->Tags.AddUnique(TEXT("DvorParade")); E->Tags.AddUnique(FName(*FString::Printf(TEXT("Parade_%s"), K))); Line.Add(E); }
			}
		}
		const FRotator Yaw(0.f, P->GetControlRotation().Yaw, 0.f);
		const FVector F = Yaw.Vector(), R = FRotationMatrix(Yaw).GetScaledAxis(EAxis::Y), O = P->GetActorLocation();
		TArray<FVector> Track;
		Track.Add(O + F * Depth - R * Len * .5f);
		Track.Add(O + F * Depth + R * Len * .5f);
		Track.Add(O + F * (Depth + Width) + R * Len * .5f);
		Track.Add(O + F * (Depth + Width) - R * Len * .5f);
		const float Around = 2.f * (Len + Width);
		for (int32 i = 0; i < Line.Num(); ++i)
		{
			if (bNew)
			{
				// spread along the circuit: find the side this one starts on
				float D = Around * i / FMath::Max(1, Line.Num());
				int32 Side = 0;
				for (; Side < 4; ++Side)
				{
					const float L = FVector::Dist(Track[Side], Track[(Side + 1) % 4]);
					if (D <= L) break;
					D -= L;
				}
				Side = FMath::Min(Side, 3);
				const FVector Dir = (Track[(Side + 1) % 4] - Track[Side]).GetSafeNormal();
				Line[i]->RelocateForTest(Track[Side] + Dir * D);
				Line[i]->SetActorRotation(Dir.Rotation());
				Line[i]->Drive(Track, Side + 1, Speed, Face);
			}
			else Line[i]->Drive(Track, Line[i]->GetDriveIndex(), Speed, Face);
			Line[i]->ResetSlide();
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM parade n=%d speed=%.0f face=%.0f len=%.0f depth=%.0f width=%.0f new=%d"), Line.Num(), Speed, Face, Len, Depth, Width, bNew ? 1 : 0);
	}));

// dvor.anim.report [reset]: the foot-slide meter of every moving furry, and the mean.
static FAutoConsoleCommandWithWorldAndArgs GAnimReport(TEXT("dvor.anim.report"), TEXT("dvor.anim.report [reset]: foot slide of every moving enemy (cm/s over the ground while a foot stands), then optionally zero the meters."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		if (!W) return;
		const bool bReset = Args.Num() > 0 && Args[0] == TEXT("reset");
		float Slide = 0.f, Body = 0.f, St = 0.f, StBody = 0.f; int32 N = 0, NS = 0;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It)
		{
			ADvorEnemy* E = *It;
			if (!E->IsDown() && E->PlantTime > .3f)
			{
				const USkeletalMeshComponent* M = Cast<USkeletalMeshComponent>(E->GetBodyComp());
				const UDvorBlendAnim* A = M ? Cast<UDvorBlendAnim>(M->GetAnimInstance()) : nullptr;
				const float S = E->GetSlide(), V = E->GetSlideSpeed();
				if (E->SteadyPlant > .3f) { St += E->GetSteadySlide(); StBody += E->GetSteadySpeed(); ++NS; }
				UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM %s species=%s body=%.0f slide=%.1f ratio=%.1f planted=%.1f steady=%.1f at %.0f (%.1fs) gait=%.2f rate=%.2f stride=%.2f natural=%.0f layer=%.2f trim=%.2f locks=%d breaks=%d frenzy=%.2f vel=%.0f state=%s"),
					*E->GetActorNameOrLabel(), *FDvorLoco::SpeciesOf(M), V, S, V > 1.f ? 100.f * S / V : 0.f, E->PlantTime, E->GetSteadySlide(), E->GetSteadySpeed(), E->SteadyPlant,
					A ? A->LocoGait : 0.f, A ? A->LocoRate : 0.f, A ? A->LocoStride : 0.f, A ? A->LocoNatural : 0.f, A ? A->LocoWeight : 0.f, A ? A->LocoTrim : 1.f, A ? A->LocoLocks : 0, A ? A->LocoBreaks : 0, E->Frenzy, A ? float(A->LocoVel.Size()) : 0.f, *E->CombatState);
				Slide += S; Body += V; ++N;
			}
			if (bReset) E->ResetSlide();
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM summary n=%d slide=%.1f body=%.0f ratio=%.1f | steady n=%d slide=%.1f body=%.0f ratio=%.1f"), N, N ? Slide / N : 0.f, N ? Body / N : 0.f, Body > 1.f ? 100.f * Slide / Body : 0.f,
			NS, NS ? St / NS : 0.f, NS ? StBody / NS : 0.f, StBody > 1.f ? 100.f * St / StBody : 0.f);
		// stage 40: how the move library was used
		int32 Strikes = 0, Reacts = 0, Deaths = 0, Blows = 0, Corpses = 0; float Gap = 0.f, Fall = 0.f, Hip = 0.f;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It)
		{
			ADvorEnemy* E = *It;
			Strikes += E->MoveStrikes; Reacts += E->MoveReacts; Deaths += E->MoveDeaths; Gap += E->PawGapSum; Blows += E->PawGapN;
			if (E->IsDown()) { ++Corpses; Fall = FMath::Max(Fall, E->MaxFallSpeed); Hip = FMath::Max(Hip, E->CorpseHipHeight()); }
			if (E->MoveStrikes + E->MoveReacts + E->MoveDeaths + E->PawGapN > 0)
				UE_LOG(LogTemp, Display, TEXT("DVOR_MOVES %s strikes=%d reacts=%d deaths=%d blows=%d pawgap=%.1f last=%s lastgap=%.1f down=%d fall=%.0f hips=%.0f state=%s"), *E->GetActorNameOrLabel(),
					E->MoveStrikes, E->MoveReacts, E->MoveDeaths, E->PawGapN, E->PawGapN ? E->PawGapSum / E->PawGapN : -1.f, *E->LastMove.ToString(), E->LastPawGap, E->IsDown() ? 1 : 0, E->MaxFallSpeed, E->CorpseHipHeight(), *E->CombatState);
			if (bReset) { E->MoveStrikes = E->MoveReacts = E->MoveDeaths = E->MoveSpecials = E->PawGapN = 0; E->PawGapSum = 0.f; }
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_MOVES summary strikes=%d reacts=%d deaths=%d blows=%d pawgap=%.1f corpses=%d fall=%.0f hips=%.0f"), Strikes, Reacts, Deaths, Blows, Blows ? Gap / Blows : -1.f, Corpses, Fall, Hip);
	}));

// dvor.time <scale>: slow the world down (review frames of fast motion). The autotest's own waits stay in real time.
// (The engine's "slomo" is a cheat-manager command and does not reach a game run from the step files.)
static FAutoConsoleCommandWithWorldAndArgs GTimeScale(TEXT("dvor.time"), TEXT("dvor.time <scale 0.02..4>: time dilation of the world (1 = normal)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		if (!W || !W->GetWorldSettings()) return;
		const float S = FMath::Clamp(Args.Num() > 0 ? FCString::Atof(*Args[0]) : 1.f, .02f, 4.f);
		W->GetWorldSettings()->SetTimeDilation(S);
		UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM time scale %.2f"), S);
	}));

// ---------------------------------------------------------------- stage 40: strikes, reactions and deaths on a test stage
// dvor.anim.duel <species[,species...]|off> [distance] [spacing]: furries of the listed kinds stand in a row in front of the
// hero, facing him, and do nothing by themselves. Called again it clears the stage first (fresh bodies for a death).
static FAutoConsoleCommandWithWorldAndArgs GAnimDuel(TEXT("dvor.anim.duel"), TEXT("dvor.anim.duel <species,species|off> [distance cm] [spacing cm]: put furries on a test stage in front of the hero (they only do what dvor.anim.do / dvor.anim.hit tell them)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* P = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!P) return;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It) if (It->ActorHasTag(TEXT("DvorDuel"))) It->Destroy();
		if (Args.Num() == 0 || Args[0] == TEXT("off")) return;
		TArray<FString> Keys;
		Args[0].ParseIntoArray(Keys, TEXT(","));
		const float Dist = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 150.f, Gap = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 150.f;
		UDvorHordeDirector* H = P->FindComponentByClass<UDvorHordeDirector>();
		if (!H) { UE_LOG(LogTemp, Warning, TEXT("DVOR_MOVES duel: no horde director on the hero")); return; }
		if (H->IsActive()) H->End(true);
		const FRotator Yaw(0.f, P->GetControlRotation().Yaw, 0.f);
		const FVector F = Yaw.Vector(), R = FRotationMatrix(Yaw).GetScaledAxis(EAxis::Y), O = P->GetActorLocation();
		int32 Made = 0;
		for (int32 i = 0; i < Keys.Num(); ++i)
		{
			// on an arc round the hero: everyone at the same distance from him
			const float Ang = (i - (Keys.Num() - 1) * .5f) * Gap / FMath::Max(60.f, Dist);
			const FVector At = O + (F * FMath::Cos(Ang) + R * FMath::Sin(Ang)) * Dist;
			const FVector Sky = O + FVector(0, 0, 400.f + 200.f * i);
			if (ADvorEnemy* E = H->SpawnNow(Keys[i], &Sky))
			{
				E->Tags.AddUnique(TEXT("DvorDuel"));
				E->Tags.AddUnique(FName(*FString::Printf(TEXT("Duel_%s"), *Keys[i])));
				E->RelocateForTest(At);
				E->SetActorRotation(FRotator(0.f, (O - At).Rotation().Yaw, 0.f));
				E->SetStage(true);
				++Made;
			}
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_MOVES duel n=%d of %d dist=%.0f gap=%.0f"), Made, Keys.Num(), Dist, Gap);
	}));

// dvor.anim.do [move]: every furry of the stage strikes now (a move of its species by name, "chop", or the next of its list).
static FAutoConsoleCommandWithWorldAndArgs GAnimDo(TEXT("dvor.anim.do"), TEXT("dvor.anim.do [jab|cross|hook|scratch|straight|lefthook|charged|chop]: the furries of the test stage strike now."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		if (!W) return;
		int32 Done = 0;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It)
			if (It->ActorHasTag(TEXT("DvorDuel")) && It->ForceStrike(Args.Num() > 0 ? Args[0] : FString())) ++Done;
		UE_LOG(LogTemp, Display, TEXT("DVOR_MOVES do %s n=%d"), Args.Num() > 0 ? *Args[0] : TEXT("next"), Done);
	}));

// dvor.anim.hit <damage> [front|back|left|right] [height] [kind]: a blow to every furry of the stage, coming from that side
// of it (front pushes it back). Height in cm above its middle (60 is the head). Kind: 0 blunt, 1 bullet, 2 blade, 3 heavy.
static FAutoConsoleCommandWithWorldAndArgs GAnimHit(TEXT("dvor.anim.hit"), TEXT("dvor.anim.hit <damage> [front|back|left|right] [height cm] [kind 0..3]: hit the furries of the test stage."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* P = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!P) return;
		const float Damage = Args.Num() > 0 ? FCString::Atof(*Args[0]) : 20.f;
		const FString From = Args.Num() > 1 ? Args[1] : FString(TEXT("front"));
		const float Height = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 20.f;
		const int32 Kind = Args.Num() > 3 ? FCString::Atoi(*Args[3]) : 0;
		int32 Done = 0;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It)
		{
			ADvorEnemy* E = *It;
			if (!E->ActorHasTag(TEXT("DvorDuel")) || E->IsDown()) continue;
			const FVector Fw = E->GetActorForwardVector(), Rt = E->GetActorRightVector();
			const FVector Push = From == TEXT("back") ? Fw : (From == TEXT("left") ? Rt : (From == TEXT("right") ? -Rt : -Fw));
			FHitResult Hit;
			Hit.ImpactPoint = E->GetActorLocation() + FVector(0, 0, Height) - Push * 25.f;
			Hit.Location = Hit.ImpactPoint;
			Hit.ImpactNormal = -Push;
			FDvorDismember::PendingKind = Kind;
			UGameplayStatics::ApplyPointDamage(E, Damage, Push, Hit, P->GetController(), P, nullptr);
			++Done;
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_MOVES hit damage=%.0f from=%s height=%.0f kind=%d n=%d"), Damage, *From, Height, Kind, Done);
	}));

// dvor.hero.health [value]: set the hero's health (test stage: he has to outlast a row of blows).
static FAutoConsoleCommandWithWorldAndArgs GHeroHealth(TEXT("dvor.hero.health"), TEXT("dvor.hero.health [value 1..100]: set the hero's health (test)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* P = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!P) return;
		P->CombatHealth = FMath::Clamp(Args.Num() > 0 ? FCString::Atof(*Args[0]) : 100.f, 1.f, 100.f);
		UE_LOG(LogTemp, Display, TEXT("DVOR_COMBAT hero health=%.0f"), P->CombatHealth);
	}));

// dvor.anim.slip: the furries of the test stage lose their feet as on a pool of blood (to look at that reaction).
static FAutoConsoleCommandWithWorldAndArgs GAnimSlip(TEXT("dvor.anim.slip"), TEXT("dvor.anim.slip: the furries of the test stage slip as on blood."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		if (!W) return;
		int32 Done = 0;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It)
			if (It->ActorHasTag(TEXT("DvorDuel")) && !It->IsDown()) { It->SlipCool = 0.f; It->Slip(); ++Done; }
		UE_LOG(LogTemp, Display, TEXT("DVOR_MOVES slip n=%d"), Done);
	}));
