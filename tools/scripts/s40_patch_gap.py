# Stage 40: the paw gap is the closest the paw came to the hero over the last moments of the wind-up (a hook sweeps across:
# at the very frame of the blow it may already be past him); a paw may go 30 cm into him again (from his eyes it lands).
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


B = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
s = io.open(B + 'DvorEnemy.h', encoding='utf-8').read()
s = sub(s, ''' float StepLeft=0.f,StepGone=0.f;int32 LastStrike=-1;''', ''' float StepLeft=0.f,StepGone=0.f,GapMin=1e9f;int32 LastStrike=-1;''')
io.open(B + 'DvorEnemy.h', 'w', encoding='utf-8', newline='').write(s)
s = io.open(B + 'DvorEnemy.cpp', encoding='utf-8').read()
s = sub(s, '''  if(Moves->Strikes[I].Reach+HeroRadius-6.f<=Dist+12.f)Fit.Add(I);''', '''  if(Moves->Strikes[I].Reach+HeroRadius-6.f<=Dist+30.f)Fit.Add(I);''')
s = sub(s, ''' StepGone=0.f;StepLeft=M&&New==EAction::Melee?''', ''' GapMin=1e9f;StepGone=0.f;StepLeft=M&&New==EAction::Melee?''')
s = sub(s, '''  if(!bActionHit&&ActionT>=ContactT)
  {
   bActionHit=true;LastPawGap=PawGap();if(LastPawGap>=0.f){PawGapSum+=LastPawGap;++PawGapN;}''',
        '''  if(!bActionHit&&ActionT>=ContactT-.12f){const float G=PawGap();if(G>=0.f)GapMin=FMath::Min(GapMin,G);}
  if(!bActionHit&&ActionT>=ContactT)
  {
   // how near the paw came to his body over the last moments before the blow
   bActionHit=true;LastPawGap=GapMin<1e8f?GapMin:-1.f;if(LastPawGap>=0.f){PawGapSum+=LastPawGap;++PawGapN;}''')
io.open(B + 'DvorEnemy.cpp', 'w', encoding='utf-8', newline='').write(s)
print('gap ok')
