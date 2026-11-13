from pathlib import Path
f=Path(r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorAutoPilot.cpp');s=f.read_text(encoding='utf-8-sig').replace('#include "DvorCharacter.h"','#include "DvorCharacter.h"\n#include "DvorEnemy.h"')
pos=s.index('\n\tif (X.Op == TEXT("expect"))',s.index('void ADvorAutoPilot::TickInteract'))
s=s[:pos]+'''
    if(X.Op==TEXT("enemy_place")){
      ADvorEnemy* E=Cast<ADvorEnemy>(DvorFindLabel(W,X.S));
      if(E)E->SetActorLocation(FVector(X.A,X.B,X.C),false,nullptr,ETeleportType::TeleportPhysics);
      else HRecord(Id+TEXT("enemy_place"),false,TEXT("enemy missing"));NextWp();return;
    }
'''+s[pos:]
s=s.replace('else D = TEXT("unknown expect ") + K;','''else if(K==TEXT("health")||K==TEXT("stamina")||K==TEXT("melee_hits")||K==TEXT("blocks")){
            const float N=K==TEXT("health")?P->CombatHealth:(K==TEXT("stamina")?P->CombatStamina:(K==TEXT("blocks")?P->Blocks:P->MeleeHits));
            D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f"),*K,N,X.A,X.B);b=N>=X.A&&N<=X.B;
        }
        else if(K==TEXT("enemy_health")||K==TEXT("enemy_down")||K==TEXT("enemy_hits")){
            ADvorEnemy* E=Cast<ADvorEnemy>(DvorFindLabel(W,Arg));
            float N=!E?-1:(K==TEXT("enemy_health")?E->Health:(K==TEXT("enemy_down")?(E->IsDown()?1:0):E->HitsGiven));
            D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f"),*K,N,X.A,X.B);b=E&&N>=X.A&&N<=X.B;
        }
        else D = TEXT("unknown expect ") + K;''');f.write_text(s,encoding='utf-8')
