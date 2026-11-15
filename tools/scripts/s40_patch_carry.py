# Stage 40: a furry that runs into its blow cannot stop at once - the blow is fitted to the distance it will have when it
# has slowed down, and a paw may go only a hand's breadth into the hero (in the real fight the hook from close up went
# right through him).
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


B = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
s = io.open(B + 'DvorEnemy.cpp', encoding='utf-8').read()
s = sub(s, ''' const float Dist0=float(FVector::Dist2D(ActionTarget,ActionFrom));''',
        ''' // the distance the blow is fitted to: where the body will be once it has braked out of its run (2400 cm/s2)
 const float Dist0=float(FVector::Dist2D(ActionTarget,ActionFrom))-FMath::Min(30.f,float(MoveVelocity.SizeSquared2D())/4800.f);''')
s = sub(s, '''  if(Moves->Strikes[I].Reach+HeroRadius-6.f<=Dist+30.f)Fit.Add(I);''', '''  if(Moves->Strikes[I].Reach+HeroRadius-6.f<=Dist+12.f)Fit.Add(I);''')
io.open(B + 'DvorEnemy.cpp', 'w', encoding='utf-8', newline='').write(s)
print('carry ok')
