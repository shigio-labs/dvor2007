# Stage 40: the throw and the slam count as uses of the library and can be asked for on the test stage.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


B = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
s = io.open(B + 'DvorEnemy.h', encoding='utf-8').read()
s = sub(s, ''' int32 MoveStrikes=0,MoveReacts=0,MoveDeaths=0;FName LastMove;''', ''' int32 MoveStrikes=0,MoveReacts=0,MoveDeaths=0,MoveSpecials=0;FName LastMove;''')
io.open(B + 'DvorEnemy.h', 'w', encoding='utf-8', newline='').write(s)

s = io.open(B + 'DvorEnemy.cpp', encoding='utf-8').read()
s = sub(s, ''' if(M){BeginMove(*M,ContactT,ActionLength);if(New==EAction::Melee)++MoveStrikes;}''', ''' if(M){BeginMove(*M,ContactT,ActionLength);if(New==EAction::Melee)++MoveStrikes;else ++MoveSpecials;}''')
s = sub(s, ''' BreakHold();StaggerT=0.f;CoolT=0.f;
 StartAction(EAction::Melee,AttackAnim,AttackStartTime,AttackEndTime,AttackContactTime,AttackPlayRate);
 return true;''', ''' BreakHold();StaggerT=0.f;CoolT=0.f;
 if(Name==TEXT("throw")&&SpecialAnim){StartAction(EAction::Throw,SpecialAnim,SpecialStart,SpecialEnd,SpecialContact,SpecialRate);return true;}
 if(Name==TEXT("slam")&&SpecialAnim){StartAction(EAction::Slam,SpecialAnim,SpecialStart,SpecialEnd,SpecialContact,SpecialRate);return true;}
 StartAction(EAction::Melee,AttackAnim,AttackStartTime,AttackEndTime,AttackContactTime,AttackPlayRate);
 return true;''')
io.open(B + 'DvorEnemy.cpp', 'w', encoding='utf-8', newline='').write(s)

s = io.open(B + 'DvorAutoPilot.cpp', encoding='utf-8').read()
s = sub(s, '''K==TEXT("moves_hips")||K==TEXT("moves_blows")){''', '''K==TEXT("moves_hips")||K==TEXT("moves_blows")||K==TEXT("moves_specials")){''')
s = sub(s, '''          int32 St=0,Re=0,De=0,Sets=0,GapN=0;float Gap=0,Fall=0,Hip=-1000.f;''', '''          int32 St=0,Re=0,De=0,Sets=0,GapN=0,Spc=0;float Gap=0,Fall=0,Hip=-1000.f;''')
s = sub(s, '''            St+=It->MoveStrikes;Re+=It->MoveReacts;De+=It->MoveDeaths;if(It->Moves)++Sets;''', '''            St+=It->MoveStrikes;Re+=It->MoveReacts;De+=It->MoveDeaths;Spc+=It->MoveSpecials;if(It->Moves)++Sets;''')
s = sub(s, '''(K==TEXT("moves_blows")?GapN:(GapN?Gap/GapN:-1.f)))))));''', '''(K==TEXT("moves_blows")?GapN:(K==TEXT("moves_specials")?Spc:(GapN?Gap/GapN:-1.f))))))));''')
io.open(B + 'DvorAutoPilot.cpp', 'w', encoding='utf-8', newline='').write(s)

s = io.open(B + 'DvorDebug.cpp', encoding='utf-8').read()
s = sub(s, '''			if (bReset) { E->MoveStrikes = E->MoveReacts = E->MoveDeaths = E->PawGapN = 0; E->PawGapSum = 0.f; }''',
        '''			if (bReset) { E->MoveStrikes = E->MoveReacts = E->MoveDeaths = E->MoveSpecials = E->PawGapN = 0; E->PawGapSum = 0.f; }''')
io.open(B + 'DvorDebug.cpp', 'w', encoding='utf-8', newline='').write(s)
print('specials ok')
