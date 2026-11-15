# Stage 39: review commands (DvorDebug.cpp) and test keys (DvorAutoPilot.cpp). Run once:  python -I s39_patch_debug.py
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:80], s.count(old))
    return s.replace(old, new)


P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorDebug.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '#include "DvorCharacter.h"\n', '#include "DvorCharacter.h"\n#include "DvorEnemy.h"\n#include "DvorHorde.h"\n#include "DvorLoco.h"\n#include "DvorBlendAnim.h"\n#include "Components/SkeletalMeshComponent.h"\n')
s += r'''
// ---------------------------------------------------------------- stage 39: animation review
// dvor.anim.parade <speed> [face offset] [lane length] [depth]: one furry of every species goes back and forth across the
// hero's view at a fixed speed (face offset 0 runs forward, 90 steps sideways, 180 backs away). Called again it only
// changes the speed and the offset of the same line. No fighting meanwhile; the foot-slide meters start from zero.
static FAutoConsoleCommandWithWorldAndArgs GAnimParade(TEXT("dvor.anim.parade"), TEXT("dvor.anim.parade <speed cm/s> [face offset deg] [lane length cm] [depth cm]: every species runs across the view (animation review)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* P = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!P) return;
		const float Speed = Args.Num() > 0 ? FCString::Atof(*Args[0]) : 330.f, Face = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 0.f;
		const float Len = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 1400.f, Depth = Args.Num() > 3 ? FCString::Atof(*Args[3]) : 420.f;
		TArray<ADvorEnemy*> Line;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It) if (It->ActorHasTag(TEXT("DvorParade")) && !It->IsDown()) Line.Add(*It);
		const bool bNew = Line.Num() == 0;
		if (bNew)
		{
			UDvorHordeDirector* H = P->FindComponentByClass<UDvorHordeDirector>();
			if (!H) { UE_LOG(LogTemp, Warning, TEXT("DVOR_ANIM parade: no horde director on the hero")); return; }
			if (H->IsActive()) H->End(true);
			static const TCHAR* Keys[] = { TEXT("fox"), TEXT("hare"), TEXT("hyena"), TEXT("raccoon"), TEXT("cat"), TEXT("skunk"), TEXT("bear") };
			for (const TCHAR* K : Keys)
			{
				const FVector At = P->GetActorLocation() + FVector(0, 0, 400.f + 200.f * Line.Num());
				if (ADvorEnemy* E = H->SpawnNow(K, &At)) { E->Tags.AddUnique(TEXT("DvorParade")); Line.Add(E); }
			}
		}
		const FRotator Yaw(0.f, P->GetControlRotation().Yaw, 0.f);
		const FVector F = Yaw.Vector(), R = FRotationMatrix(Yaw).GetScaledAxis(EAxis::Y), O = P->GetActorLocation();
		for (int32 i = 0; i < Line.Num(); ++i)
		{
			const FVector C = O + F * (Depth + i * 150.f);
			const FVector A = C - R * Len * .5f, B = C + R * Len * .5f;
			if (bNew) { Line[i]->RelocateForTest(i % 2 ? B : A); Line[i]->SetActorRotation((i % 2 ? -R : R).Rotation()); }
			Line[i]->Drive(i % 2 ? B : A, i % 2 ? A : B, Speed, Face);
			Line[i]->ResetSlide();
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM parade n=%d speed=%.0f face=%.0f len=%.0f new=%d"), Line.Num(), Speed, Face, Len, bNew ? 1 : 0);
	}));

// dvor.anim.report [reset]: the foot-slide meter of every moving furry, and the mean.
static FAutoConsoleCommandWithWorldAndArgs GAnimReport(TEXT("dvor.anim.report"), TEXT("dvor.anim.report [reset]: foot slide of every moving enemy (cm/s over the ground while a foot stands), then optionally zero the meters."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		if (!W) return;
		const bool bReset = Args.Num() > 0 && Args[0] == TEXT("reset");
		float Slide = 0.f, Body = 0.f; int32 N = 0;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It)
		{
			ADvorEnemy* E = *It;
			if (!E->IsDown() && E->PlantTime > .3f)
			{
				const USkeletalMeshComponent* M = Cast<USkeletalMeshComponent>(E->GetBodyComp());
				const UDvorBlendAnim* A = M ? Cast<UDvorBlendAnim>(M->GetAnimInstance()) : nullptr;
				const float S = E->GetSlide(), V = E->GetSlideSpeed();
				UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM %s species=%s body=%.0f slide=%.1f ratio=%.1f planted=%.1f gait=%.2f rate=%.2f stride=%.2f natural=%.0f layer=%.2f state=%s"),
					*E->GetActorNameOrLabel(), *FDvorLoco::SpeciesOf(M), V, S, V > 1.f ? 100.f * S / V : 0.f, E->PlantTime,
					A ? A->LocoGait : 0.f, A ? A->LocoRate : 0.f, A ? A->LocoStride : 0.f, A ? A->LocoNatural : 0.f, A ? A->LocoWeight : 0.f, *E->CombatState);
				Slide += S; Body += V; ++N;
			}
			if (bReset) E->ResetSlide();
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM summary n=%d slide=%.1f body=%.0f ratio=%.1f"), N, N ? Slide / N : 0.f, N ? Body / N : 0.f, Body > 1.f ? 100.f * Slide / Body : 0.f);
	}));
'''
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorAutoPilot.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''        else if(K==TEXT("enemy_clear")){''', '''        else if(K==TEXT("anim_slide")||K==TEXT("anim_ratio")||K==TEXT("anim_n")||K==TEXT("anim_sets")){
          // stage 39: the foot-slide meter over every furry that has been moving (Arg "parade": the review line only)
          float Slide=0,Body=0;int32 Num=0,Sets=0;
          for(TActorIterator<ADvorEnemy> It(W);It;++It){
            if(It->IsDown()||(Arg==TEXT("parade")&&!It->ActorHasTag(TEXT("DvorParade"))))continue;
            if(It->Loco)++Sets;
            if(It->PlantTime>.5f){Slide+=It->GetSlide();Body+=It->GetSlideSpeed();++Num;}
          }
          const float N=K==TEXT("anim_n")?Num:(K==TEXT("anim_sets")?Sets:(K==TEXT("anim_slide")?(Num?Slide/Num:-1.f):(Body>1.f?100.f*Slide/Body:-1.f)));
          b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f (enemies %d, body %.0f cm/s, slide %.1f cm/s)"),*K,N,X.A,X.B,Num,Num?Body/Num:0.f,Num?Slide/Num:0.f);
        }
        else if(K==TEXT("enemy_clear")){''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('debug + autopilot patched')
