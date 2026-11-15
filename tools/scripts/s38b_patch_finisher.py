# Stage 38b, source patch (run once): the knife finisher opens only on an enemy that has lost most of its health.
# The author after playing: "я бы добавил добивание ножом только когда у него уже нету большой части хп. А то сразу не так
# интересно". F was offered on a furry at half health OR hit within the last 0.9 s OR stunned (any strong hit, shove, kick,
# parry) OR standing with its side or back to the hero - in a brawl that is nearly always, so every fight was "one tap, F".
# Now: only when its health is at or under dvor.kit.finishhp of the full one (0.4). One thing is kept: a furry that has not
# noticed the hero at all can still be taken from behind.
# Also: dvor.kit.weaken [share] for the tests, FrontEnemy() / FrontEnemyHealth() for the autopilot.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorMeleeKit.h', [
    (' ADvorEnemy* FindFinisherTarget() const;\n',
     ' ADvorEnemy* FindFinisherTarget() const;\n'
     ' /** Stage 38b: the living, free enemy in front of the hero (the finisher\'s cone), whatever its health; and its health\n'
     '  *  as a share of the full one (-1: nobody there). */\n'
     ' ADvorEnemy* FrontEnemy(float Reach=180.f) const;\n'
     ' float FrontEnemyHealth() const;\n'),
    (' /** Stage 37 HUD: 0 = nothing to finish, 1 = F finishes, 2 = the enemy is open (stunned), 3 = he does not see the hero. */\n',
     ' /** Stage 37 HUD: 0 = nothing to finish, 1 = F finishes, 2 = the enemy is open (stunned), 3 = he does not see the hero.\n'
     '  *  Stage 38b: 1 and 2 only on an enemy with little health left (dvor.kit.finishhp); 3 = he has not noticed the hero at all. */\n'),
])
sub('DvorMeleeKit.cpp', [
    ('static TAutoConsoleVariable<FString> CVarKitRest(',
     'static TAutoConsoleVariable<float> CVarKitFinishHp(TEXT("dvor.kit.finishhp"), .4f, TEXT("The knife finisher (F) opens when the enemy has this share of its health left, or less."));\n'
     'static TAutoConsoleVariable<FString> CVarKitRest('),
    ('  const float* Hit=RecentHit.Find(E);\n'
     '  const bool Weak=E->Health<=E->MaxHealth*.5f||(Hit&&Time-*Hit<.9f)||E->IsStunned()||E->IsUnawareOf(C->GetActorLocation());\n'
     '  if(!Weak||E->IsHeld())continue;\n',
     '  // stage 38b: the finisher ends a fight with a furry, it does not start one. It used to open after any hit (0.9 s), any\n'
     '  // stun and from the side; now only when most of the health is gone. A furry that has not noticed the hero at all can\n'
     '  // still be taken from behind.\n'
     '  const bool Weak=E->Health<=E->MaxHealth*FMath::Clamp(CVarKitFinishHp.GetValueOnGameThread(),.05f,1.f);\n'
     '  const bool Unseen=!E->IsAlerted();\n'
     '  if(!(Weak||Unseen)||E->IsHeld())continue;\n'),
    ('ADvorEnemy* UDvorMeleeKit::FindFinisherTarget() const\n',
     'ADvorEnemy* UDvorMeleeKit::FrontEnemy(float Reach) const\n'
     '{\n'
     ' const ADvorCharacter* C=Owner();if(!C||!C->Camera)return nullptr;\n'
     ' const FVector Eye=C->Camera->GetComponentLocation(),Fwd=C->Camera->GetForwardVector().GetSafeNormal2D();\n'
     ' ADvorEnemy* Best=nullptr;float BestD=Reach;\n'
     ' for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)\n'
     ' {\n'
     '  ADvorEnemy* E=*It;if(!E||E->IsDown()||E->IsHidden()||E->IsHeld())continue;\n'
     '  const FVector To=E->GetActorLocation()-Eye;const float D=To.Size2D();\n'
     '  if(D>BestD||FMath::Abs(To.Z)>170.f)continue;\n'
     '  if(FVector::DotProduct(To.GetSafeNormal2D(),Fwd)<.55f)continue;\n'
     '  Best=E;BestD=D;\n'
     ' }\n'
     ' return Best;\n'
     '}\n'
     'float UDvorMeleeKit::FrontEnemyHealth() const\n'
     '{\n'
     ' const ADvorEnemy* E=FrontEnemy();return E&&E->MaxHealth>0.f?E->Health/E->MaxHealth:-1.f;\n'
     '}\n'
     '\n'
     'ADvorEnemy* UDvorMeleeKit::FindFinisherTarget() const\n'),
    ('  const ADvorCharacter* C=Owner();\n'
     '  if(E->IsStunned())return 2;\n'
     '  if(C&&E->IsUnawareOf(C->GetActorLocation()))return 3;\n'
     '  return 1;\n',
     '  if(!E->IsAlerted())return 3;\n'
     '  if(E->IsStunned())return 2;\n'
     '  return 1;\n'),
])
# the console command goes to the end of the file
import io
p = 'E:/dvor2007/Dvor2007/Source/Dvor2007/DvorMeleeKit.cpp'
raw = open(p, 'rb').read()
assert b'dvor.kit.weaken' not in raw
nl = b'\r\n' if b'\r\n' in raw else b'\n'
add = '''
// Stage 38b (tests): leaves the enemy in front of the hero with a share of its health, so the finisher can be tried on a
// weak one without a fight before it.
static FAutoConsoleCommandWithWorldAndArgs GKitWeaken(TEXT("dvor.kit.weaken"), TEXT("dvor.kit.weaken [share 0..1]: leave the enemy in front of the hero with this share of its health (default 0.3)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* C = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!C || !C->MeleeKit) return;
		const float Share = FMath::Clamp(Args.Num() > 0 ? FCString::Atof(*Args[0]) : .3f, .01f, 1.f);
		if (ADvorEnemy* E = C->MeleeKit->FrontEnemy(260.f))
		{
			E->Health = FMath::Max(1.f, E->MaxHealth * Share);
			UE_LOG(LogTemp, Display, TEXT("DVOR_KIT weaken %s health=%.0f of %.0f"), *E->GetName(), E->Health, E->MaxHealth);
		}
		else UE_LOG(LogTemp, Display, TEXT("DVOR_KIT weaken: nobody in front"));
	}));
'''.replace('\n', nl.decode())
open(p, 'wb').write(raw.rstrip(b'\r\n') + nl + add.encode('utf-8'))
print('appended dvor.kit.weaken')
