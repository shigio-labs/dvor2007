# Stage 40 test tools: the step op wait_blow (waits for the moment a furry's blow lands) and the switch dvor.anim.sprint
# (0 = the charge runs on the stretched run loop as in stage 39, for comparison).
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


B = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
s = io.open(B + 'DvorAutoPilot.cpp', encoding='utf-8').read()
s = sub(s, '''    if(X.Op==TEXT("enemy_alert")){''', '''    if(X.Op==TEXT("wait_blow")){
      // stage 40 (review frames): wait until the blow of a furry tagged S is A seconds away or has landed (4 s at most)
      bool bNow=false,bAny=false;const FName WantTag(*X.S);
      for(TActorIterator<ADvorEnemy> It(W);It;++It)if(It->ActorHasTag(WantTag)){bAny=true;const float T=It->TimeToContact();if(T<0.f||T<=X.A){bNow=true;break;}}
      if(bNow||!bAny||StepT>4.f)NextWp();return;
    }
    if(X.Op==TEXT("enemy_alert")){''')
io.open(B + 'DvorAutoPilot.cpp', 'w', encoding='utf-8', newline='').write(s)

s = io.open(B + 'DvorBlendAnim.h', encoding='utf-8').read()
s = sub(s, ''' float LocoSprint=0.f;
''', ''' float LocoSprint=0.f;
 /** Test: no sprint loop, the charge runs on the stretched run as in stage 39 (dvor.anim.sprint 0). */
 bool bLocoNoSprint=false;
''')
io.open(B + 'DvorBlendAnim.h', 'w', encoding='utf-8', newline='').write(s)

s = io.open(B + 'DvorBlendAnim.cpp', encoding='utf-8').read()
s = sub(s, ''' FVector2D Dir=FVector2D(0.f,1.f);bool bFresh=true;''', ''' FVector2D Dir=FVector2D(0.f,1.f);bool bFresh=true,bNoSprint=false;''')
s = sub(s, '''  if(Set->bSprint&&Set->Sprint.Speed>Sj+20.f)G2=''', '''  if(Set->bSprint&&!bNoSprint&&Set->Sprint.Speed>Sj+20.f)G2=''')
s = sub(s, '''Loco.Ground[1]=A->LocoGround[1];Loco.Seed=A->LocoSeed;''', '''Loco.Ground[1]=A->LocoGround[1];Loco.Seed=A->LocoSeed;Loco.bNoSprint=A->bLocoNoSprint;''')
io.open(B + 'DvorBlendAnim.cpp', 'w', encoding='utf-8', newline='').write(s)

s = io.open(B + 'DvorEnemy.cpp', encoding='utf-8').read()
s = sub(s, '''static TAutoConsoleVariable<float> CVarDeathSpring(''', '''static TAutoConsoleVariable<int32> CVarAnimSprint(TEXT("dvor.anim.sprint"), 1,
 TEXT("1: faster than its run the body sprints (stage 40). 0: the stretched run loop of stage 39 (for comparison)."));
static TAutoConsoleVariable<float> CVarDeathSpring(''')
s = sub(s, ''' A->DriveLocomotion(Mesh,.22f);
 A->LocoTilt=LeanTilt;''', ''' A->DriveLocomotion(Mesh,.22f);
 A->LocoTilt=LeanTilt;A->bLocoNoSprint=CVarAnimSprint.GetValueOnGameThread()==0;''')
io.open(B + 'DvorEnemy.cpp', 'w', encoding='utf-8', newline='').write(s)
print('tools ok')
