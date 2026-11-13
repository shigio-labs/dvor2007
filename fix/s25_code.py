from pathlib import Path
S=Path(r'E:\dvor2007\Dvor2007\Source\Dvor2007')
def edit(name,old,new):
 p=S/name;t=p.read_text(encoding='utf-8-sig');assert old in t,(name,old[:90]);p.write_text(t.replace(old,new,1),encoding='utf-8')

edit('DvorKnockable.h','\tvoid Reveal();','''
 virtual void Tick(float Dt) override;
 bool CanCarry() const;
 void SetHeld(AActor* Holder);
 void Throw(AActor* Thrower,const FVector& Velocity);
 void Impact(const FHitResult& Hit,const FVector& Velocity);
 bool IsBroken() const {return bBroken;}
 bool IsHeld() const {return Holder.IsValid();}
 int32 ImpactHits=0;
 TWeakObjectPtr<AActor> Holder,ThrowOwner;
 float FlightTime=0.f,Integrity=100.f;
 FVector PreviousVelocity=FVector::ZeroVector;
 UFUNCTION() void OnBodyHit(UPrimitiveComponent* Comp,AActor* Other,UPrimitiveComponent* OtherComp,FVector Impulse,const FHitResult& Hit);
 void Reveal();''')
edit('DvorKnockable.cpp','#include "GameFramework/Pawn.h"','''#include "GameFramework/Pawn.h"
#include "DvorCharacter.h"
#include "DvorEnemy.h"
#include "DvorDrivableCar.h"
#include "Kismet/GameplayStatics.h"''')
edit('DvorKnockable.cpp','PrimaryActorTick.bCanEverTick = false;','PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.TickGroup=TG_PrePhysics;')
edit('DvorKnockable.cpp','Body->BodyInstance.bStartAwake = false;','Body->BodyInstance.bUseCCD=true; Body->SetNotifyRigidBodyCollision(true);\n\tBody->BodyInstance.bStartAwake = false;')
edit('DvorKnockable.cpp','\tMass = MassKg;','''
 const FString Kind=OrigLabel.ToLower();
 bBreakable=bBreakable||Kind.Contains(TEXT("bottle"))||Kind.Contains(TEXT("crate"))||Kind.Contains(TEXT("chair"))||Kind.Contains(TEXT("cup"))||Kind.Contains(TEXT("jar"))||Kind.Contains(TEXT("carton"));
 Integrity=Kind.Contains(TEXT("bottle"))||Kind.Contains(TEXT("cup"))||Kind.Contains(TEXT("jar"))?20.f:100.f;
 Mass = MassKg;''')
edit('DvorKnockable.cpp','Body->OnComponentWake.AddDynamic(this, &ADvorKnockable::OnBodyWake);','Body->OnComponentWake.AddDynamic(this, &ADvorKnockable::OnBodyWake);\n Body->OnComponentHit.AddDynamic(this,&ADvorKnockable::OnBodyHit);')
edit('DvorKnockable.cpp','\tif(bBreakable&&!bBroken&&DeltaV.Size2D()>320.f){BreakApart(DeltaV);return true;}','\t// Launch impulses do not break props: fracture is evaluated at actual contact.\n FlightTime=FMath::Max(FlightTime,2.f);')
edit('DvorCharacter.h','\tvoid BeginGrab(class ADvorEnemy* Enemy);','''
 UPROPERTY(Transient) TObjectPtr<class UPhysicsHandleComponent> PropHandle;
 UPROPERTY(Transient) TObjectPtr<class ADvorKnockable> HeldProp;
 UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> KnifeView;
 TWeakObjectPtr<class ADvorEnemy> FinisherTarget;
 float PropSwing=-1.f,FinisherTime=-1.f;
 bool PropContact=false,FinisherContact=false;
 int32 PropsPicked=0,PropsThrown=0,PropStrikes=0,Finishers=0;
 bool PickupProp();void ReleaseProp(bool Throw=false);bool TickProps(float Dt);
 void BeginGrab(class ADvorEnemy* Enemy);''')
edit('DvorCharacter.cpp','#include "DvorCharacter.h"','#include "DvorCharacter.h"\n#include "PhysicsEngine/PhysicsHandleComponent.h"')
edit('DvorCharacter.cpp','PrimaryActorTick.bCanEverTick = true;','''PrimaryActorTick.bCanEverTick = true;
 PropHandle=CreateDefaultSubobject<UPhysicsHandleComponent>(TEXT("PropHandle"));
 PropHandle->LinearStiffness=2800;PropHandle->LinearDamping=160;PropHandle->AngularStiffness=2200;PropHandle->AngularDamping=140;''')
edit('DvorCharacter.cpp','\tCar = C;','\tReleaseProp(false);\n\tCar = C;')
edit('DvorCharacter.cpp','W/S - газ/тормоз, A/D - руль, Space - ручник, мышь - камера вокруг, колесо - ближе/дальше, средняя кнопка - назад, E - выйти','W/S — газ/тормоз, A/D — руль, V — вид из салона / сзади, Space — ручник, E — выйти')
edit('DvorCharacter.cpp','\tCarT += Dt;','\tif(auto* PC=Cast<APlayerController>(Controller))if(PC->WasInputKeyJustPressed(EKeys::V)&&Car)Car->ToggleView();\n\tCarT += Dt;')
edit('DvorCharacter.cpp','ShowHint(TEXT("Вырваться: бей ЛКМ / Q / R"),1.8f);','ShowHint(TEXT("Захват: Q / ЛКМ — вырваться, R — нож"),3.5f);')
edit('DvorCharacter.cpp',' APlayerController* PC=Cast<APlayerController>(Controller);if(!PC)return;\n CombatStun=', ' APlayerController* PC=Cast<APlayerController>(Controller);if(!PC)return;\n if(TickProps(Dt))return;\n CombatStun=')
edit('DvorCharacter.cpp','if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton)||PC->WasInputKeyJustPressed(EKeys::Q)||PC->WasInputKeyJustPressed(EKeys::R))','if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton)||PC->WasInputKeyJustPressed(EKeys::Q))')
edit('DvorCharacter.cpp','\tif (Seat) Seat->Release(this);','\tReleaseProp(false);\n\tif (Seat) Seat->Release(this);')
print('Stage25 prop/character edits applied')
