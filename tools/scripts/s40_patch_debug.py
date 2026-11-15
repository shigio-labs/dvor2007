# Stage 40: the test stage (dvor.anim.duel / .do / .hit), the moves line of dvor.anim.report and the autotest keys.
import io

SRC = 'E:\\dvor2007\\Dvor2007\\Source\\Dvor2007\\'


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


def load(name):
    return io.open(SRC + name, encoding='utf-8').read()


def save(name, s):
    io.open(SRC + name, 'w', encoding='utf-8', newline='').write(s)


s = load('DvorDebug.cpp')
s = sub(s, '''#include "DvorBlendAnim.h"
''', '''#include "DvorBlendAnim.h"
#include "DvorDismember.h"
''')
s = sub(s, '''		UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM summary n=%d slide=%.1f body=%.0f ratio=%.1f | steady n=%d slide=%.1f body=%.0f ratio=%.1f"), N, N ? Slide / N : 0.f, N ? Body / N : 0.f, Body > 1.f ? 100.f * Slide / Body : 0.f,
			NS, NS ? St / NS : 0.f, NS ? StBody / NS : 0.f, StBody > 1.f ? 100.f * St / StBody : 0.f);
''', '''		UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM summary n=%d slide=%.1f body=%.0f ratio=%.1f | steady n=%d slide=%.1f body=%.0f ratio=%.1f"), N, N ? Slide / N : 0.f, N ? Body / N : 0.f, Body > 1.f ? 100.f * Slide / Body : 0.f,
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
			if (bReset) { E->MoveStrikes = E->MoveReacts = E->MoveDeaths = E->PawGapN = 0; E->PawGapSum = 0.f; }
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_MOVES summary strikes=%d reacts=%d deaths=%d blows=%d pawgap=%.1f corpses=%d fall=%.0f hips=%.0f"), Strikes, Reacts, Deaths, Blows, Blows ? Gap / Blows : -1.f, Corpses, Fall, Hip);
''')
s += '''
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
			const FVector At = O + F * Dist + R * Gap * (i - (Keys.Num() - 1) * .5f);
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
'''
save('DvorDebug.cpp', s)

s = load('DvorAutoPilot.cpp')
s = sub(s, '''        else if(K==TEXT("enemy_clear")){''', '''        else if(K==TEXT("moves_strikes")||K==TEXT("moves_reacts")||K==TEXT("moves_deaths")||K==TEXT("moves_pawgap")||K==TEXT("moves_sets")||K==TEXT("moves_fall")||K==TEXT("moves_hips")||K==TEXT("moves_blows")){
          // stage 40: use of the recorded move library (Arg: only the furries with this tag, e.g. DvorDuel)
          int32 St=0,Re=0,De=0,Sets=0,GapN=0;float Gap=0,Fall=0,Hip=-1000.f;
          for(TActorIterator<ADvorEnemy> It(W);It;++It){
            if(!Arg.IsEmpty()&&!It->ActorHasTag(FName(*Arg)))continue;
            St+=It->MoveStrikes;Re+=It->MoveReacts;De+=It->MoveDeaths;if(It->Moves)++Sets;Gap+=It->PawGapSum;GapN+=It->PawGapN;
            if(It->IsDown()){Fall=FMath::Max(Fall,It->MaxFallSpeed);Hip=FMath::Max(Hip,It->CorpseHipHeight());}
          }
          const float N=K==TEXT("moves_strikes")?St:(K==TEXT("moves_reacts")?Re:(K==TEXT("moves_deaths")?De:(K==TEXT("moves_sets")?Sets:(K==TEXT("moves_fall")?Fall:(K==TEXT("moves_hips")?Hip:(K==TEXT("moves_blows")?GapN:(GapN?Gap/GapN:-1.f)))))));
          b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f (strikes %d, reacts %d, deaths %d, blows %d, paw gap %.1f)"),*K,N,X.A,X.B,St,Re,De,GapN,GapN?Gap/GapN:-1.f);
        }
        else if(K==TEXT("enemy_clear")){''')
save('DvorAutoPilot.cpp', s)
print('debug ok')
