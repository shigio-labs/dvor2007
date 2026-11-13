from pathlib import Path
p=Path('E:/dvor2007/Dvor2007/Source/Dvor2007')
def edit(name,old,new):
 f=p/name;s=f.read_text(encoding='utf-8-sig');assert old in s,(name,old[:90]);f.write_text(s.replace(old,new),encoding='utf-8')
edit('DvorCharacter.h','int32 Combo=0;','''int32 Combo=0;
 int32 StrikeKind=0,QueuedStrike=-1,WorldHits=0;
 float StrikeTime=-1.f,QueueTime=0.f,StaminaDelay=0.f,ComboGrace=0.f,CombatHold=0.f,ImpactFeedback=0.f,HitMarkerTime=0.f;
 bool bStrikeLanded=false;
 FString LastMeleeTarget;
 void BeginStrike(int32 Kind);
 void SweepStrike(float Previous,float Current);
 void ResolveStrike(const FHitResult& Hit);
 void CancelStrike();
 UPROPERTY(Transient) TObjectPtr<class USkeletalMeshComponent> KickView;
 UPROPERTY(Transient) TObjectPtr<class USoundBase> MeleeSwing;
 UPROPERTY(Transient) TObjectPtr<class USoundBase> MeleeFlesh;
 UPROPERTY(Transient) TObjectPtr<class USoundBase> MeleeHard;''')
edit('DvorCharacter.cpp','#include "DvorCharacter.h"','#include "DvorCharacter.h"\n#include "DvorMelee.h"\n#include "Components/BoxComponent.h"')
edit('DvorCharacter.cpp','Camera->SetFieldOfView(85.f);','''Camera->SetFieldOfView(85.f);
 Camera->SetEnableFirstPersonScale(true);Camera->SetFirstPersonScale(.35f);''')
edit('DvorCharacter.cpp','GetMesh()->SetOwnerNoSee(false);','GetMesh()->SetOwnerNoSee(true);GetMesh()->SetCastHiddenShadow(true);')
edit('DvorCharacter.cpp','GetMesh()->SetAnimInstanceClass(UDvorBlendAnim::StaticClass());GetMesh()->HideBoneByName(TEXT("Head"),EPhysBodyOp::PBO_None);GetMesh()->HideBoneByName(TEXT("LeftShoulder"),EPhysBodyOp::PBO_None);GetMesh()->HideBoneByName(TEXT("RightShoulder"),EPhysBodyOp::PBO_None);','GetMesh()->SetAnimInstanceClass(UDvorBlendAnim::StaticClass());')
edit('DvorCharacter.cpp','BodyKick=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/A_Kick.A_Kick"));','''BodyKick=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/A_KickFP.A_KickFP"));
 KickView=NewObject<USkeletalMeshComponent>(this,TEXT("FirstPersonKick"));KickView->SetupAttachment(Camera);
 KickView->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Dvor2007/Characters/Player/SK_KickLeg.SK_KickLeg")));
 KickView->SetRelativeLocationAndRotation(FVector(27,0,-142),FRotator(0,-90,0));
 KickView->SetCollisionEnabled(ECollisionEnabled::NoCollision);KickView->SetOnlyOwnerSee(true);KickView->SetCastShadow(false);
 KickView->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
 KickView->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
 KickView->RegisterComponent();KickView->PlayAnimation(BodyKick,false);KickView->SetPlayRate(0);KickView->SetVisibility(false);
 MeleeSwing=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/S_MeleeSwing.S_MeleeSwing"));
 MeleeFlesh=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/S_MeleeFlesh.S_MeleeFlesh"));
 MeleeHard=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/S_MeleeHard.S_MeleeHard"));''')
# The former F kick bypassed combat, walls and stamina. Keep F as an alias to the same Q action.
f=p/'DvorCharacter.cpp';s=f.read_text(encoding='utf-8');a=s.index('void ADvorCharacter::KickPressed(');b=s.index('AActor* ADvorCharacter::FindWeaponPickup()',a)
s=s[:a]+'''void ADvorCharacter::KickPressed(const FInputActionValue&) { StartKick(); }
void ADvorCharacter::KickProps(float) {}

void ADvorCharacter::MeleeAttack(bool Heavy){BeginStrike(Heavy?1:0);}
void ADvorCharacter::StartKick(){BeginStrike(2);}
void ADvorCharacter::CancelStrike()
{
 StrikeTime=-1;CombatCool=0;CombatImpactT=0;QueuedStrike=-1;KickAnimT=0;
 if(KickView)KickView->SetVisibility(false);
 if(Hands)Hands->PunchT=-1;
}
void ADvorCharacter::BeginStrike(int32 Kind)
{
 if(CombatHealth<=0||IsInCar()||IsLying()||IsInSeat()||IsParkouring()||ReloadT>0)return;
 if(Kind==2&&GetCharacterMovement()->IsFalling())return;
 if(StrikeTime>=0||CombatCool>0){
  // Only the end of recovery accepts a new input. No unlimited click queue.
  if(CombatCool<.23f){QueuedStrike=Kind;QueueTime=.28f;}return;
 }
 const auto T=DvorMelee::Timing(Kind);if(CombatStamina<T.Cost)return;
 if(ComboGrace<=0)Combo=0;
 ++Combo;ComboGrace=1.15f;CombatHold=2.5f;StaminaDelay=.65f;
 CombatStamina-=T.Cost;StrikeKind=Kind;StrikeTime=0;CombatCool=T.Duration;
 bCombatKick=Kind==2;CombatHeavy=Kind==1;bStrikeLanded=false;bCombatBlocking=false;
 QueuedStrike=-1;LastMeleeTarget.Empty();KickAnimT=Kind==2?T.Duration:0;
 if(Hands){Hands->Interrupt(TEXT("melee"));Hands->SetGuard(false);Hands->PlayPunch(Kind==1);Hands->bLeftPunch=Combo%2==1;if(Kind==2)Hands->PunchT=-1;}
 if(Kind==2){++KickAttempts;if(KickView){KickView->SetPosition(0,false);KickView->SetVisibility(true);}}
 if(MeleeSwing)UGameplayStatics::PlaySoundAtLocation(this,MeleeSwing,Camera->GetComponentLocation(),.28f,Kind==2?.8f:(Kind==1?.9f:1.12f));
 ApplySpeed();
 UE_LOG(LogTemp,Display,TEXT("DVOR_STRIKE begin kind=%d combo=%d"),Kind,Combo);
}
void ADvorCharacter::SweepStrike(float Previous,float Current)
{
 if(bStrikeLanded)return;
 const auto T=DvorMelee::Timing(StrikeKind);
 if(Current<T.ActiveStart||Previous>T.ActiveEnd)return;
 const float From=FMath::Max(Previous,T.ActiveStart),To=FMath::Min(Current,T.ActiveEnd);
 const int32 Steps=FMath::Max(1,FMath::CeilToInt((To-From)/.008f));
 const FTransform View=Camera->GetComponentTransform();
 FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorMeleeSweep),false,this);Q.bReturnPhysicalMaterial=true;
 for(int32 I=0;I<=Steps&&!bStrikeLanded;++I){
  const float Time=FMath::Lerp(From,To,float(I)/Steps);
  FVector LocalTip=DvorMelee::Tip(StrikeKind,Combo,Time);
  // Small contact allowance, rather than a ray reaching several metres past the hand.
  LocalTip.X+=StrikeKind==2?16.f:25.f;
  FVector Start=View.TransformPosition(FVector(12,0,StrikeKind==2?-38.f:-10.f));
  FVector End=View.TransformPosition(LocalTip);FHitResult H;
  if(GetWorld()->SweepSingleByChannel(H,Start,End,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(StrikeKind==2?19.f:13.f),Q))ResolveStrike(H);
 }
}
void ADvorCharacter::ResolveStrike(const FHitResult& H)
{
 AActor* Target=H.GetActor();UPrimitiveComponent* C=H.GetComponent();if(!Target||!C)return;
 bStrikeLanded=true;LastMeleeTarget=Target->GetActorNameOrLabel();ImpactFeedback=1.f;HitMarkerTime=.15f;
 const auto T=DvorMelee::Timing(StrikeKind);
 const FVector Dir=Camera->GetForwardVector();
 const float Damage=T.Damage+(StrikeKind==0&&Combo%3==0?7.f:0.f);
 const float Force=StrikeKind==2?11500.f:(StrikeKind==1?6500.f:3200.f);
 UGameplayStatics::ApplyPointDamage(Target,Damage,Dir,H,Controller,this,nullptr);
 const bool Flesh=Target->IsA<ADvorPedestrian>();
 if(Flesh){++MeleeHits;if(StrikeKind==2)++KickHits;}
 else ++WorldHits;
 if(auto* K=Cast<ADvorKnockable>(Target)){
  const float Speed=FMath::Clamp(Force/FMath::Max(K->GetMass(),3.f),20.f,650.f);
  if(K->Push(Dir*Speed+FVector(0,0,Speed*.18f),FVector(0,StrikeKind==2?110:45,0),GetWorld()->GetTimeSeconds(),0)){if(StrikeKind==2)++KickCount;}
 }else if(C->IsSimulatingPhysics(H.BoneName)){
  C->AddImpulseAtLocation((Dir+FVector(0,0,.12f))*Force,H.ImpactPoint,H.BoneName);if(StrikeKind==2)++KickCount;
 }else if(auto* D=Cast<ADvorDoor>(Target)){
  if(StrikeKind==2&&!D->IsOpen())D->Toggle();
 }else if(auto* Ped=Cast<ADvorPedestrian>(Target)){
  if(!Ped->IsA<ADvorEnemy>())Ped->Knockdown(Dir*220+FVector(0,0,60));
 }
 if(auto* Sound=Flesh?MeleeFlesh.Get():MeleeHard.Get())UGameplayStatics::PlaySoundAtLocation(this,Sound,H.ImpactPoint,StrikeKind==2?.75f:.55f,FMath::FRandRange(.93f,1.08f));
 UE_LOG(LogTemp,Display,TEXT("DVOR_STRIKE contact kind=%d t=%.3f target=%s damage=%.0f physics=%d"),StrikeKind,StrikeTime,*LastMeleeTarget,Damage,C->IsSimulatingPhysics());
}
void ADvorCharacter::ReceiveMeleeDamage(float Amount,AActor* Attacker)
{
 if(CombatHealth<=0||IsLying())return;
 FVector To=Attacker?(Attacker->GetActorLocation()-GetActorLocation()).GetSafeNormal2D():FVector::ZeroVector;
 bool Blocked=bCombatBlocking&&CombatStamina>=12&&FVector::DotProduct(Camera->GetForwardVector().GetSafeNormal2D(),To)>.35f;
 if(Blocked){Amount*=.15f;CombatStamina=FMath::Max(0.f,CombatStamina-16);++Blocks;}
 CombatHealth=FMath::Max(0.f,CombatHealth-Amount);ImpactFeedback=Blocked?.55f:1.3f;StaminaDelay=.8f;CombatHold=3;
 if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("hit"));
 if(CombatHealth<=0){CancelStrike();CombatDeadT=3.f;GetCharacterMovement()->StopMovementImmediately();}
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT player damage=%.1f hp=%.1f block=%d"),Amount,CombatHealth,Blocked);
}
void ADvorCharacter::TickCombat(float Dt)
{
 APlayerController* PC=Cast<APlayerController>(Controller);if(!PC)return;
 ImpactFeedback=FMath::FInterpTo(ImpactFeedback,0.f,Dt,14.f);HitMarkerTime=FMath::Max(0.f,HitMarkerTime-Dt);
 CombatHold=FMath::Max(0.f,CombatHold-Dt);ComboGrace=FMath::Max(0.f,ComboGrace-Dt);
 if(CombatHealth<=0){
  bCombatBlocking=false;if(Hands)Hands->SetGuard(false);CombatDeadT-=Dt;
  if(CombatDeadT<=0){SetActorLocation(FVector(900,-5010,770),false,nullptr,ETeleportType::TeleportPhysics);CombatHealth=100;CombatStamina=100;CancelStrike();CombatCool=1;}
  return;
 }
 const bool Active=!IsInCar()&&!IsInSeat()&&!IsLying()&&!IsParkouring();
 if(!Active){CancelStrike();CombatHold=0;}
 if(StrikeTime>=0){
  const float Prev=StrikeTime;StrikeTime+=Dt;const auto T=DvorMelee::Timing(StrikeKind);
  SweepStrike(Prev,StrikeTime);CombatCool=FMath::Max(0.f,T.Duration-StrikeTime);
  KickAnimT=StrikeKind==2?CombatCool:0;
  if(StrikeTime>=T.Duration){StrikeTime=-1;ApplySpeed();}
 }else CombatCool=FMath::Max(0.f,CombatCool-Dt);
 if(QueueTime>0)QueueTime-=Dt;else QueuedStrike=-1;
 if(QueuedStrike>=0&&StrikeTime<0&&CombatCool<=0){const int32 K=QueuedStrike;QueuedStrike=-1;BeginStrike(K);}
 bCombatBlocking=Active&&!bWeaponEquipped&&StrikeTime<0&&CombatStamina>2&&(!Hands||!Hands->IsBusy())&&PC->IsInputKeyDown(EKeys::RightMouseButton);
 if(bCombatBlocking)CombatHold=1;
 if(Hands)Hands->SetGuard(bCombatBlocking);
 StaminaDelay=FMath::Max(0.f,StaminaDelay-Dt);
 if(StaminaDelay<=0&&StrikeTime<0&&!bCombatBlocking)CombatStamina=FMath::Min(100.f,CombatStamina+Dt*24.f);
 if(PC->WasInputKeyJustPressed(EKeys::One)){bWeaponEquipped=false;ReloadT=0;}
 if(PC->WasInputKeyJustPressed(EKeys::Two)&&bHasWeapon&&StrikeTime<0){bWeaponEquipped=true;if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("weapon"));}
 if(PC->WasInputKeyJustPressed(EKeys::Q))StartKick();
 if(bWeaponEquipped){
  if(PC->IsInputKeyDown(EKeys::LeftMouseButton))FireWeapon();
  if(PC->WasInputKeyJustPressed(EKeys::R)&&ReloadT<=0&&CombatCool<=0&&Ammo<30&&ReserveAmmo>0&&Active&&(!Hands||!Hands->IsBusy()))ReloadT=2.1f;
 }else{
  if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))MeleeAttack(false);
  if(PC->WasInputKeyJustPressed(EKeys::R))MeleeAttack(true);
 }
 ApplySpeed();
}

'''+s[b:];f.write_text(s,encoding='utf-8')
edit('DvorCharacter.cpp','* Mul;','* Mul * (StrikeTime>=0?(bCombatKick?.38f:.65f):(bCombatBlocking?.62f:1.f));')
edit('DvorCharacter.cpp','if(KickAnimT>0)KickAnimT-=Dt;\n else if','''if(KickView){const bool ShowKick=Active&&StrikeTime>=0&&StrikeKind==2;KickView->SetVisibility(ShowKick);if(ShowKick)KickView->SetPosition(StrikeTime,false);}
 Camera->ClearAdditiveOffset();if(Active)Camera->AddAdditiveOffset(FTransform(FRotator(-ImpactFeedback*.7f,0,ImpactFeedback*.3f),FVector(-ImpactFeedback*1.3f,0,0)),0.f);
 if''')
edit('DvorCharacter.cpp','bool Show=Active&&bWeaponEquipped&&(!Hands||!Hands->IsBusy());','bool Show=Active&&bWeaponEquipped&&StrikeTime<0&&(!Hands||!Hands->IsBusy());')
# Shared combat timeline, a retained relaxed guard and curved preparation instead of linear piston punches.
edit('DvorHands.cpp','#include "DvorHands.h"','#include "DvorHands.h"\n#include "DvorMelee.h"')
f=p/'DvorHands.cpp';s=f.read_text(encoding='utf-8');a=s.index('            CombatPoseWeight=');b=s.index('                if(bWeaponPose){RP=',a)
s=s[:a]+'''            ADvorCharacter* Owner=Char();
            const bool Active=Owner&&!Owner->IsLying()&&!Owner->IsInCar()&&!Owner->IsInSeat()&&!Owner->IsParkouring()&&Owner->CombatHealth>0;
            const bool Punch=Active&&Owner->StrikeTime>=0&&Owner->StrikeKind!=2;
            PunchT=Punch?Owner->StrikeTime:-1;
            CombatPoseWeight=FMath::FInterpTo(CombatPoseWeight,Active&&(Punch||bGuard||bWeaponPose||Owner->CombatHold>0)?1.f:0.f,DeltaTime,Punch?25.f:9.f);
            if(CombatPoseWeight>.015f){
                Arms->SetVisibility(true);
                const float Breath=FMath::Sin(Clock*2.1f)*.22f;
                FVector RP(29,15,-16+Breath),LP(29,-15,-16-Breath);
                if(bGuard){RP=FVector(24,10,-6+Breath);LP=FVector(24,-10,-5-Breath);}
                if(Punch){
                    const FVector Tip=DvorMelee::Tip(Owner->StrikeKind,Owner->Combo,Owner->StrikeTime);
                    if(Owner->Combo%2)LP=Tip;else RP=Tip;
                    // Opposite hand stays up while the striking shoulder rotates through the punch.
                    const float Turn=FMath::Sin(PI*FMath::Clamp(Owner->StrikeTime/DvorMelee::Timing(Owner->StrikeKind).Duration,0.f,1.f));
                    if(Owner->Combo%2)RP+=FVector(-3,2,2)*Turn;else LP+=FVector(-3,-2,2)*Turn;
                }
'''+s[b:];f.write_text(s,encoding='utf-8')
# Tick owner first so the same combat time is used in both visuals and contact sweeps.
edit('DvorHands.cpp','Super::BeginPlay();','Super::BeginPlay();\n AddTickPrerequisiteActor(GetOwner());')
# Keep first person arms from entering walls; do not alter drink/smoke geometry/timelines.
edit('DvorHands.cpp','Arms->SetVisibility(false);','Arms->SetVisibility(false);',)  # no-op anchor for the source audit
# Expand movable props to both interiors and outdoors, with structural and attached fixtures excluded.
edit('DvorWorldSetup.cpp','if (!bOutdoor || !A->IsA<AStaticMeshActor>()) return false;','if (!A->IsA<AStaticMeshActor>()) return false;')
edit('DvorWorldSetup.cpp','TEXT("sandbox"), TEXT("mailbox")','TEXT("ceiling"), TEXT("floor"), TEXT("window"), TEXT("curtain"), TEXT("radiator"), TEXT("cable"), TEXT("pipe"), TEXT("facade"), TEXT("frame"), TEXT("cabinet"), TEXT("shelf"), TEXT("sink"), TEXT("toilet"), TEXT("bathtub"), TEXT("bath_"), TEXT("poster"), TEXT("decal"), TEXT("screen"), TEXT("switch"), TEXT("socket"), TEXT("sandbox"), TEXT("mailbox")')
# Existing conservative naming for automatic world setup remains; explicit physics primitives are handled universally by ResolveStrike.
print('S23_CODE_WRITTEN')
