from pathlib import Path
p=Path(r'E:\dvor2007\Dvor2007\Source\Dvor2007');f=p/'DvorKnockable.h';s=f.read_text(encoding='utf-8-sig').replace('bool bRevealed = false;','bool bRevealed = false;\n\tbool bBreakable = false, bBroken = false;\n\tvoid BreakApart(const FVector& Velocity);');f.write_text(s,encoding='utf-8');f=p/'DvorKnockable.cpp';s=f.read_text(encoding='utf-8-sig').replace('#include "Engine/StaticMesh.h"','#include "Engine/StaticMesh.h"\n#include "Engine/StaticMeshActor.h"');s=s.replace('Source = Src;','Source = Src;\n\tbBreakable=Src->GetOwner()&&Src->GetOwner()->ActorHasTag(TEXT("Breakable"));');s=s.replace('Body->WakeAllRigidBodies();','if(bBreakable&&!bBroken&&DeltaV.Size2D()>320.f){BreakApart(DeltaV);return true;}\n\tBody->WakeAllRigidBodies();');s+='''
void ADvorKnockable::BreakApart(const FVector& Velocity)
{
 bBroken=true;Mesh->SetVisibility(false);Body->SetSimulatePhysics(false);Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 UStaticMesh* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
 const FVector Ext=Body->GetScaledBoxExtent();
 for(int32 I=0;I<7;++I){
   FVector Off(FMath::FRandRange(-Ext.X*.8f,Ext.X*.8f),FMath::FRandRange(-Ext.Y*.7f,Ext.Y*.7f),FMath::FRandRange(-Ext.Z*.5f,Ext.Z*.5f));
   AStaticMeshActor* Piece=GetWorld()->SpawnActor<AStaticMeshActor>(GetActorLocation()+GetActorQuat().RotateVector(Off),GetActorRotation());
   if(!Piece)continue;auto* C=Piece->GetStaticMeshComponent();C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Cube);
   C->SetMaterial(0,Mesh->GetMaterial(0));C->SetWorldScale3D(FVector(FMath::Clamp(Ext.X*.006f,.18f,.7f),.055f,.065f));
   C->SetCollisionProfileName(TEXT("PhysicsActor"));C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);C->SetMassOverrideInKg(NAME_None,FMath::Clamp(Mass/7,1.f,15.f));C->SetSimulatePhysics(true);
   C->AddImpulse(Velocity*FMath::FRandRange(.45f,.85f)+FVector(0,0,FMath::FRandRange(80,190)),NAME_None,true);
   C->AddAngularImpulseInDegrees(FVector(FMath::FRandRange(-150,150),FMath::FRandRange(-150,150),70),NAME_None,true);Piece->SetLifeSpan(45);
 }
 UE_LOG(LogTemp,Display,TEXT("DVOR_BREAK %s speed=%.0f"),*OrigLabel,Velocity.Size2D());SetLifeSpan(46);
}
''';f.write_text(s,encoding='utf-8')
