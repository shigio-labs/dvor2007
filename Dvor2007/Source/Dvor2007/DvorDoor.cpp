#include "DvorDoor.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

ADvorDoor::ADvorDoor()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Hinge = CreateDefaultSubobject<USceneComponent>(TEXT("Hinge"));
	Hinge->SetupAttachment(Root);
	Leaf = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Leaf"));
	Leaf->SetupAttachment(Hinge);
	Handle = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Handle"));
	Handle->SetupAttachment(Hinge);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded()) { Leaf->SetStaticMesh(Cube.Object); Handle->SetStaticMesh(Cube.Object); }
	Leaf->SetCollisionProfileName(TEXT("BlockAll"));
	Handle->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Leaf->SetMobility(EComponentMobility::Movable);
	Handle->SetMobility(EComponentMobility::Movable);
	Hinge->SetMobility(EComponentMobility::Movable);
}

void ADvorDoor::ApplyLayout()
{
	Leaf->SetRelativeLocation(FVector(0.f, LeafSize.Y * 0.5f, LeafSize.Z * 0.5f));
	Leaf->SetRelativeScale3D(LeafSize / 100.f);
	Handle->SetRelativeLocation(FVector(-(LeafSize.X * 0.5f + 3.f), LeafSize.Y - 9.f, 100.f));
	Handle->SetRelativeScale3D(FVector(0.05f, 0.12f, 0.03f));
	if (LeafMaterial) Leaf->SetMaterial(0, LeafMaterial);
	if (HandleMaterial) Handle->SetMaterial(0, HandleMaterial);
	Hinge->SetRelativeRotation(FRotator(0.f, Current, 0.f));
}

void ADvorDoor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Current = bStartOpen ? OpenAngle : 0.f;
	bOpen = bStartOpen;
	ApplyLayout();
}

void ADvorDoor::BeginPlay()
{
	Super::BeginPlay();
	bOpen = bStartOpen;
	Current = bStartOpen ? OpenAngle : 0.f;
	ApplyLayout();
}

void ADvorDoor::Toggle()
{
	bOpen = !bOpen;
}

void ADvorDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Target = bOpen ? OpenAngle : 0.f;
	if (!FMath::IsNearlyEqual(Current, Target, 0.01f))
	{
		const float Step = OpenSpeedDeg * DeltaSeconds;
		Current = (Target > Current) ? FMath::Min(Current + Step, Target) : FMath::Max(Current - Step, Target);
		Hinge->SetRelativeRotation(FRotator(0.f, Current, 0.f));
	}
}