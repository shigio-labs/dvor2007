from pathlib import Path
p=Path(r'E:\dvor2007\Dvor2007\Source\Dvor2007')
f=p/'DvorCharacter.cpp';s=f.read_text(encoding='utf-8-sig');s=s.replace('#include "DvorHands.h"','#include "DvorHands.h"\n#include "DvorEnemy.h"');s=s.replace('Super::Tick(DeltaSeconds);','Super::Tick(DeltaSeconds);\n\tTickCombat(DeltaSeconds);');s=s.replace('void ADvorCharacter::Move(const FInputActionValue& V)\n{','void ADvorCharacter::Move(const FInputActionValue& V)\n{\n\tif(CombatHealth<=0)return;');s+='''

void ADvorCharacter::MeleeAttack(bool Heavy)
{
 if(CombatHealth<=0||CombatCool>0||IsInCar()||IsLying())return;
 const float Cost=Heavy?24.f:10.f;if(CombatStamina<Cost)return;
 CombatStamina-=Cost;CombatHeavy=Heavy;CombatCool=Heavy?.85f:.46f;CombatImpactT=Heavy?.3f:.16f;
 bCombatBlocking=false;if(Hands){Hands->SetGuard(false);Hands->PlayPunch(Heavy);}++Combo;
}
void ADvorCharacter::ReceiveMeleeDamage(float Amount,AActor* Attacker)
{
 if(CombatHealth<=0||IsLying())return;
 FVector To=Attacker?(Attacker->GetActorLocation()-GetActorLocation()).GetSafeNormal2D():FVector::ZeroVector;
 if(bCombatBlocking&&CombatStamina>=12&&FVector::DotProduct(Camera->GetForwardVector().GetSafeNormal2D(),To)>.35f){Amount*=.15f;CombatStamina=FMath::Max(0.f,CombatStamina-16);++Blocks;}
 CombatHealth=FMath::Max(0.f,CombatHealth-Amount);
 if(Hands&&Hands->IsBusy())Hands->Interrupt(TEXT("hit"));
 if(CombatHealth<=0){CombatDeadT=3.f;GetCharacterMovement()->StopMovementImmediately();}
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT player damage=%.1f hp=%.1f block=%d"),Amount,CombatHealth,bCombatBlocking);
}
void ADvorCharacter::TickCombat(float Dt)
{
 APlayerController* PC=Cast<APlayerController>(Controller);if(!PC)return;
 if(CombatHealth<=0){
   bCombatBlocking=false;if(Hands)Hands->SetGuard(false);CombatDeadT-=Dt;
   if(CombatDeadT<=0){SetActorLocation(FVector(900,-5010,770),false,nullptr,ETeleportType::TeleportPhysics);CombatHealth=100;CombatStamina=100;CombatImpactT=0;CombatCool=1;}
   return;
 }
 CombatCool=FMath::Max(0.f,CombatCool-Dt);
 bCombatBlocking=!IsInCar()&&!IsLying()&&CombatCool<=0&&CombatStamina>2&&PC->IsInputKeyDown(EKeys::RightMouseButton);
 if(Hands)Hands->SetGuard(bCombatBlocking);
 CombatStamina=FMath::Clamp(CombatStamina+Dt*(bCombatBlocking?-3.f:17.f),0.f,100.f);
 if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))MeleeAttack(false);
 if(PC->WasInputKeyJustPressed(EKeys::R))MeleeAttack(true);
 if(CombatImpactT>0){CombatImpactT-=Dt;if(CombatImpactT<=0){
   const FVector Start=Camera->GetComponentLocation()-FVector(0,0,15),End=Start+Camera->GetForwardVector()*165;
   FCollisionQueryParams Q(SCENE_QUERY_STAT(Melee),false,this);FHitResult H;
   if(GetWorld()->SweepSingleByChannel(H,Start,End,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(27),Q)){
     if(ADvorEnemy* E=Cast<ADvorEnemy>(H.GetActor())){UGameplayStatics::ApplyDamage(E,CombatHeavy?36.f:(Combo%3==0?27.f:20.f),Controller,this,nullptr);++MeleeHits;}
   }
 }}
}
''';f.write_text(s,encoding='utf-8')
f=p/'DvorHands.cpp';s=f.read_text(encoding='utf-8-sig').replace('FVector(27, 6, -8)','FVector(30, 18, -24)');old='if (T < K[i + 1].T) return Blend(K[i].P, K[i + 1].P, Smooth((T - K[i].T) / FMath::Max(0.001f, K[i + 1].T - K[i].T)));';new='''if (T < K[i + 1].T) {
            const float U=(T-K[i].T)/FMath::Max(.001f,K[i+1].T-K[i].T);
            FPose P=Blend(K[i].P,K[i+1].P,Smooth(U));
            // A small elbow-led arc; exact cigarette/lighter contact poses stay unchanged.
            if(FVector::Dist(K[i].P.Pos,K[i+1].P.Pos)>10)P.Pos+=FVector(0,1.2f,2.8f)*FMath::Square(FMath::Sin(PI*U));
            return P;
        }''';assert old in s;s=s.replace(old,new)
s=s.replace('if (Act == 0 || !bRig) return;','''if (Act == 0 || !bRig) {
        if(bRig && Arms) {
            if(PunchT>=0||bGuard){
                Arms->SetVisibility(true);
                float Extension=0;
                if(PunchT>=0){PunchT+=DeltaTime;const float Duration=bHeavyPunch?.75f:.42f;Extension=FMath::Sin(PI*FMath::Clamp(PunchT/Duration,0.f,1.f));if(PunchT>=Duration)PunchT=-1;}
                const FVector RP=FVector(25,15,-14)+FVector(33,-14,7)*Extension;
                FPose PR=MakePose(RP,FVector(0,0,1),FVector(0,-1,0),.95f,.95f,.75f);
                FPose PL=MakePose(FVector(23,-14,-13),FVector(0,0,1),FVector(0,1,0),.95f,.95f,.75f);
                SolveFrame(PR,PL,A_Hand,A_Hand);
            } else Arms->SetVisibility(false);
        }
        return;
    }''')
s+='''
void UDvorHandsComponent::PlayPunch(bool Heavy)
{
 if(Act!=0)EndAction(false);bHeavyPunch=Heavy;PunchT=0;
}
''';f.write_text(s,encoding='utf-8')
f=p/'DvorHUD.cpp';s=f.read_text(encoding='utf-8-sig');s=s.replace('const FString St = P->GetStatusString();','''if(!P->IsLying()) {
        DrawRect(FLinearColor(0,0,0,.55f),24,Canvas->ClipY-110,184,39);
        DrawRect(FLinearColor(.55f,.12f,.09f,1),28,Canvas->ClipY-105,176*P->CombatHealth/100,12);
        DrawRect(FLinearColor(.58f,.49f,.28f,1),28,Canvas->ClipY-86,176*P->CombatStamina/100,7);
        DrawText(TEXT("ЛКМ — удар  |  ПКМ — блок  |  R — сильный удар"),FLinearColor(.8f,.78f,.7f,.85f),24,Canvas->ClipY-65,GEngine->GetSmallFont(),.9f);
        if(P->CombatHealth<=0)DrawCentered(this,Canvas,TEXT("Ты потерял сознание…"),Canvas->ClipY*.45f,S,FLinearColor(.7f,.12f,.08f,1));
    }
    const FString St = P->GetStatusString();''');f.write_text(s,encoding='utf-8')
f=p/'DvorDrivableCar.cpp';s=f.read_text(encoding='utf-8-sig');start=s.index('\t\t\t\tif (bComicHits)');end=s.index('\n\t\t\t\t++PedHits;',start);s=s[:start]+'''                const FVector Side=FVector::CrossProduct(FVector::UpVector,Dir);
                const float Head=FMath::Abs(FVector::DotProduct(Vel.GetSafeNormal2D(),Away));
                const FVector D2=(Dir+Side*(1.f-Head)*.25f).GetSafeNormal();
                const FVector Imp=(D2*FMath::Min(Sp*.65f,1000.f)+FVector(0,0,FMath::Min(50.f+Sp*.09f,220.f)))*PedImpulseScale;
                const FVector Spin=Side*FMath::Clamp(Sp*.14f,70.f,180.f);
                P->KnockdownSpin(Imp,Spin);OnPedHit(P,Imp,Hit,Sp);'''+s[end:];f.write_text(s,encoding='utf-8')
f=p/'DvorEnemy.cpp';s=f.read_text().replace('SetActorRotation(To.Rotation())','SetActorRotation(To.GetSafeNormal2D().Rotation())');f.write_text(s)
print('Patched character, hands, HUD, car and enemy')
