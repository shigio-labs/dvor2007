from pathlib import Path
p=Path('E:/dvor2007/Dvor2007/Source/Dvor2007')
def edit(n,a,b):
 f=p/n;s=f.read_text(encoding='utf-8-sig');assert a in s,(n,a);f.write_text(s.replace(a,b),encoding='utf-8')
edit('DvorBlendAnim.h','bool Restart=false);','bool Restart=false,float Start=0.f);')
edit('DvorBlendAnim.h','bool Looping=true;','float StartSeconds=0.f;\n bool Looping=true;')
edit('DvorBlendAnim.cpp','Now.SetAccumulatedTime(0);','Now.SetAccumulatedTime(A->StartSeconds);')
edit('DvorBlendAnim.cpp','float Blend,bool Restart)','float Blend,bool Restart,float Start)')
edit('DvorBlendAnim.cpp','Requested=Clip;++Serial;BlendSeconds=Blend;','Requested=Clip;++Serial;BlendSeconds=Blend;StartSeconds=Start;')
edit('DvorEnemy.h','float Health=90.f;','''UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AttackStartTime=0.f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AttackEndTime=1.3f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AttackContactTime=.5f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") float AttackPlayRate=1.f;
 UPROPERTY(EditAnywhere, Category="Dvor|Combat") TObjectPtr<UAnimSequence> RetreatAnim;
 float Health=90.f;''')
edit('DvorEnemy.h','FVector RecoilVelocity=FVector::ZeroVector;','FVector RecoilVelocity=FVector::ZeroVector,MoveVelocity=FVector::ZeroVector;\n float AttackYaw=0;')
edit('DvorEnemy.cpp','#include "EngineUtils.h"','#include "EngineUtils.h"\n#include "Engine/DamageEvents.h"')
edit('DvorEnemy.cpp','Health=MaxHealth;HomeLoc=GetActorLocation();','Health=MaxHealth;HomeLoc=GetActorLocation();Body->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;')
edit('DvorEnemy.cpp','A->PlayClip(Anim,Loop,Rate,Anim==HitAnim?.09f:.18f,Restart);','A->PlayClip(Anim,Loop,Rate,Anim==HitAnim?.08f:.18f,Restart,Anim==AttackAnim?AttackStartTime:0.f);')
a='''   AttackT+=Dt;CombatState=TEXT("windup");
   if(AttackT<Windup*.7f)SetActorRotation(FMath::RInterpTo(GetActorRotation(),To.GetSafeNormal2D().Rotation(),Dt,5.f));
   if(!Delivered&&AttackT>=Windup){Delivered=true;if(Dist<AttackRange+20&&See&&FVector::DotProduct(GetActorForwardVector(),To.GetSafeNormal2D())>.45f){P->ReceiveMeleeDamage(AttackDamage,this);++HitsGiven;}}'''
b='''   const float Prev=AttackT;AttackT+=Dt;CombatState=AttackT<Windup?TEXT("windup"):TEXT("recover");
   MoveVelocity=FVector::ZeroVector;
   // Only the beginning of preparation tracks the player. Sidesteps can evade a committed attack.
   if(AttackT<Windup*.5f)SetActorRotation(FMath::RInterpTo(GetActorRotation(),To.GetSafeNormal2D().Rotation(),Dt,4.f));
   if(!Delivered&&AttackT>=Windup){Delivered=true;if(Dist<AttackRange+10&&See&&FVector::DotProduct(GetActorForwardVector(),To.GetSafeNormal2D())>.75f){P->ReceiveMeleeDamage(AttackDamage,this);++HitsGiven;}}'''
edit('DvorEnemy.cpp',a,b)
edit('DvorEnemy.cpp','if(!Alert){CombatState=TEXT("idle");Play(IdleAnim,true);return;}','if(!Alert){MoveVelocity=FVector::ZeroVector;CombatState=TEXT("idle");Play(IdleAnim,true);return;}')
edit('DvorEnemy.cpp','AttackDuration=Windup+.55f;float Rate=AttackAnim?AttackAnim->GetPlayLength()/AttackDuration:1.f;Play(AttackAnim,false,Rate);','''MoveVelocity=FVector::ZeroVector;float Rate=FMath::Clamp(AttackPlayRate,.75f,1.4f);
   AttackDuration=FMath::Max(.5f,(AttackEndTime-AttackStartTime)/Rate);Windup=FMath::Clamp((AttackContactTime-AttackStartTime)/Rate,.15f,AttackDuration-.15f);Play(AttackAnim,false,Rate);''')
f=p/'DvorEnemy.cpp';s=f.read_text(encoding='utf-8');a=s.index(' FVector MoveDir=To.GetSafeNormal2D();');b=s.index('\n}\nfloat ADvorEnemy::TakeDamage',a)
s=s[:a]+''' FVector Forward=To.GetSafeNormal2D(),Side(-Forward.Y,Forward.X,0),MoveDir=Forward;
 int32 Busy=0;
 FVector Separate=FVector::ZeroVector;
 for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It){
  if(*It==this||It->IsDown())continue;
  if(It->AttackT>=0&&FVector::Dist2D(It->GetActorLocation(),P->GetActorLocation())<350)++Busy;
  FVector Away=GetActorLocation()-It->GetActorLocation();const float D=Away.Size2D();
  if(D<145&&D>1)Separate+=Away.GetSafeNormal2D()*(1-D/145.f)*2.4f;
 }
 const bool Waiting=Busy>=2||CoolT>0;
 float Speed=WalkSpeed;
 if(Waiting&&Dist<210){MoveDir=-Forward*.7f+Side*((Seed%2)?.4f:-.4f);Speed=85;}
 else if(Waiting&&Dist<310){MoveDir=Side*((Seed%2)?.6f:-.6f);Speed=65;}
 else if(Dist<AttackRange&&See){MoveDir=FVector::ZeroVector;Speed=0;}
 else if(Dist<600)MoveDir=Forward+Side*((Seed%2)?.25f:-.25f);
 MoveDir=(MoveDir+Separate).GetClampedToMaxSize(1.f);
 CombatState=Waiting?TEXT("recover"):TEXT("approach");
 MoveVelocity=FMath::VInterpTo(MoveVelocity,MoveDir*Speed,Dt,7.f);
 FHitResult Hit;const FVector Before=GetActorLocation();
 SetActorLocation(Before+MoveVelocity*Dt,true,&Hit);
 if(Hit.bBlockingHit){FVector Slide=FVector::VectorPlaneProject(MoveVelocity,Hit.Normal);SetActorLocation(GetActorLocation()+Slide*Dt,true);}
 GroundT-=Dt;if(GroundT<=0){TraceGround(GetActorLocation());GroundT=.15f;}
 FVector Loc=GetActorLocation();Loc.Z=FMath::FInterpTo(Loc.Z,GroundZ,Dt,12);SetActorLocation(Loc,false);
 SetActorRotation(FMath::RInterpTo(GetActorRotation(),Forward.Rotation(),Dt,6));
 const float Actual=FVector::Dist2D(Before,Loc)/FMath::Max(Dt,.001f);
 if(Actual<12)Play(IdleAnim,true);
 else{
  const bool Back=FVector::DotProduct(MoveVelocity,Forward)<-15;
  Play(Back&&RetreatAnim?RetreatAnim.Get():WalkAnim.Get(),true,FMath::Clamp(Actual/FMath::Max(1.f,AnimWalkSpeed),.35f,1.35f)*(Back&&!RetreatAnim?-1.f:1.f));
 }
'''+s[b:];f.write_text(s,encoding='utf-8')
edit('DvorEnemy.cpp','else{AttackT=-1;CoolT=1.05f;StaggerT=Damage>=30?.65f:.45f;Playing=nullptr;Play(HitAnim,false,HitAnim?HitAnim->GetPlayLength()/(StaggerT+.2f):1.f);RecoilVelocity=MoveDir*(Damage>=30?180.f:85.f);}','''else{AttackT=-1;MoveVelocity=FVector::ZeroVector;CoolT=1.1f;StaggerT=Damage>=30?.82f:.65f;Playing=nullptr;Play(HitAnim,false,1.f);RecoilVelocity=MoveDir*(Damage>=30?240.f:110.f);}''')
edit('DvorEnemy.cpp','if(StaggerT>0){CombatState=TEXT("stagger");SetActorLocation(GetActorLocation()+RecoilVelocity*Dt,true);RecoilVelocity*=FMath::Exp(-7.f*Dt);return;}','''if(StaggerT>0){CombatState=TEXT("stagger");SetActorLocation(GetActorLocation()+RecoilVelocity*Dt,true);RecoilVelocity*=FMath::Exp(-6.f*Dt);TraceGround(GetActorLocation());FVector L=GetActorLocation();L.Z=FMath::FInterpTo(L.Z,GroundZ,Dt,12);SetActorLocation(L,false);return;}''')
# Hit sparks are a restrained HUD confirmation; damage and impulse still come from the real scene hit.
edit('DvorHUD.cpp','DrawRect(FLinearColor(1, 1, 1, 0.55f), cx - 2, cy - 2, 4, 4);','''DrawRect(FLinearColor(1, 1, 1, 0.55f), cx - 2, cy - 2, 4, 4);
  if(P->HitMarkerTime>0){const FLinearColor C(.85f,.72f,.52f,P->HitMarkerTime/.15f);for(int I=-1;I<=1;I+=2)for(int J=-1;J<=1;J+=2)DrawLine(cx+I*6,cy+J*6,cx+I*11,cy+J*11,C,1.4f);}''')
# At runtime the component hit is authoritative, even for props not registered by the world auto-list.
edit('DvorWorldSetup.cpp','if (!bHit) return false;','if (!bHit && bOutdoor) return false;')
print('S23_ENEMIES_WRITTEN')
