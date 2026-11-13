#include "DvorBloodFX.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/DecalComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"
#include "DvorGore.h"
#include "DvorPedestrian.h"
#include "Components/MeshComponent.h"

int32 ADvorBloodFX::DecalCount = 0;
int32 ADvorBloodFX::BurstCount = 0;

ADvorBloodFX::ADvorBloodFX()
{
	PrimaryActorTick.bCanEverTick = true;
	Drops = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Drops"));
	RootComponent = Drops;
	Drops->SetMobility(EComponentMobility::Movable);
	Drops->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Drops->SetCastShadow(false);
	Drops->SetCanEverAffectNavigation(false);
	Drops->SetUsingAbsoluteLocation(true);
	Drops->SetUsingAbsoluteRotation(true);
	Drops->SetUsingAbsoluteScale(true);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sph(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sph.Succeeded()) Drops->SetStaticMesh(Sph.Object);
	InitialLifeSpan = 120.f;
}

static UMaterialInterface* BloodSplatMat(int32 i)
{
	static const TCHAR* P[4] = {
		TEXT("/Game/Dvor2007/FX/Blood/MI_Blood_Splat0.MI_Blood_Splat0"), TEXT("/Game/Dvor2007/FX/Blood/MI_Blood_Splat1.MI_Blood_Splat1"),
		TEXT("/Game/Dvor2007/FX/Blood/MI_Blood_Splat2.MI_Blood_Splat2"), TEXT("/Game/Dvor2007/FX/Blood/MI_Blood_Splat3.MI_Blood_Splat3") };
	return LoadObject<UMaterialInterface>(nullptr, P[i & 3]);
}

void ADvorBloodFX::Burst(const FVector& Vel, USceneComponent* PoolFollow, int32 NumDrops, AActor* IgnoreVictim)
{
	NumDrops=FMath::Clamp(NumDrops*2,20,96);
	++BurstCount;
	Rng.Initialize((int32)(GetActorLocation().X * 7.f + GetActorLocation().Y * 3.f) ^ BurstCount);
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/FX/Blood/M_DvorBloodDrop.M_DvorBloodDrop"))) Drops->SetMaterial(0, M);
	Follow = PoolFollow;
	Victim = IgnoreVictim ? IgnoreVictim : (PoolFollow ? PoolFollow->GetOwner() : nullptr);
	const FVector O = GetActorLocation();
	const FVector Fw = Vel.GetSafeNormal2D();
	for (int32 i = 0; i < NumDrops; ++i)
	{
		FDrop Dr;
		Dr.P = O + Rng.VRand() * 8.f;
		FVector Spray = Rng.VRand(); Spray.Z = FMath::Abs(Spray.Z) * 0.9f + 0.15f;
		Dr.V = Vel * Rng.FRandRange(0.45f, 0.9f) + Spray * Rng.FRandRange(70.f, 240.f) + Fw * Rng.FRandRange(30.f, 140.f);
		Dr.R = Rng.FRandRange(0.35f, 1.1f);
		Dr.bAlive = true;
		D.Add(Dr);
		Drops->AddInstance(FTransform(FQuat::Identity, Dr.P, FVector(Dr.R / 50.f)), true);
	}
	// immediate splat under the impact
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorBlood), false);
	Q.AddIgnoredActor(this);if(Victim.IsValid())Q.AddIgnoredActor(Victim.Get());
	if(auto* P=UGameplayStatics::GetPlayerPawn(this,0))Q.AddIgnoredActor(P);
	if (GetWorld()->LineTraceSingleByChannel(H, O, O - FVector(0, 0, 300), ECC_Visibility, Q)) SplatAt(this, H, Rng.FRandRange(8.f, 16.f));
	// Directed impact streaks also mark a nearby wall, not the invisible capsule of the victim.
	if (GetWorld()->LineTraceSingleByChannel(H, O, O + Vel.GetSafeNormal()*180, ECC_Visibility, Q)) SplatAt(this,H,Rng.FRandRange(12.f,35.f));
}

void ADvorBloodFX::Spurt(const FVector& Vel, int32 NumDrops, AActor* IgnoreVictim)
{
	bLight = true;
	++BurstCount;
	NumDrops = FMath::Clamp(NumDrops, 2, 24);
	Rng.Initialize((int32)(GetActorLocation().X * 5.f + GetActorLocation().Z * 11.f) ^ (BurstCount * 7919));
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/FX/Blood/M_DvorBloodDrop.M_DvorBloodDrop"))) Drops->SetMaterial(0, M);
	Victim = IgnoreVictim;
	const FVector O = GetActorLocation();
	const float Sp = Vel.Size();
	for (int32 i = 0; i < NumDrops; ++i)
	{
		FDrop Dr;
		Dr.P = O + Rng.VRand() * 1.5f;
		Dr.V = Vel * Rng.FRandRange(.65f, 1.15f) + Rng.VRand() * Sp * .2f;
		Dr.R = Rng.FRandRange(0.3f, 0.85f);
		Dr.bAlive = true;
		D.Add(Dr);
		Drops->AddInstance(FTransform(FQuat::Identity, Dr.P, FVector(Dr.R / 50.f)), true);
	}
}

UDecalComponent* ADvorBloodFX::SplatAt(UObject* Ctx, const FHitResult& H, float Size, bool bFresh, bool bMayCover)
{
	UWorld* W = Ctx ? Ctx->GetWorld() : nullptr;
	if (!W) return nullptr;
	UPrimitiveComponent* Pc = H.GetComponent();
	// Stage 35: a splat on a body (enemy / pedestrian capsule) is a stain on the fur that follows the skin, not a decal box
	// that would swim over the animated mesh.
	if (ADvorPedestrian* Ped = Cast<ADvorPedestrian>(H.GetActor()))
	{
		if (UMeshComponent* B = Cast<UMeshComponent>(Ped->GetBodyComp())) FDvorGore::AddBlood(B, H.ImpactPoint, FMath::Clamp(Size * .3f, 3.f, 10.f), .02f);
		return nullptr;
	}
	const bool bMovable = Pc && Pc->Mobility == EComponentMobility::Movable;
	if (!bMovable && !FDvorGore::AdmitDecal(W, H.ImpactPoint, Size, bMayCover)) return nullptr;
	static int32 Pick = 0;
	UMaterialInterface* M = BloodSplatMat(Pick++);
	if (!M) return nullptr;
	const FVector N = H.ImpactNormal.IsNearlyZero() ? FVector::UpVector : H.ImpactNormal;
	// decal projects along its -X: point X into the surface, random roll
	FRotator R = (-N).Rotation();
	R.Roll = FMath::FRandRange(-180.f, 180.f);
	const FVector Sz(8.f, Size * 0.5f, Size * 0.5f);   // stage 35: thin projection box (less smear on perpendicular surfaces)
	UDecalComponent* Dc = nullptr;
	// Stage 35: blood never dries away (lifespan 0 = forever). Movable surfaces carry their stains with them.
	if (bMovable)
		Dc = UGameplayStatics::SpawnDecalAttached(M, Sz, Pc, NAME_None, H.ImpactPoint, R, EAttachLocation::KeepWorldPosition, 0.f);
	else
		Dc = UGameplayStatics::SpawnDecalAtLocation(W, M, Sz, H.ImpactPoint, R, 0.f);
	if (Dc)
	{
		Dc->SetFadeScreenSize(0.0012f);
		if (UMaterialInstanceDynamic* Mi = Dc->CreateDynamicMaterialInstance())
		{
			// Fresh is a colour parameter in this material, not a scalar switch.
			const float Red = bFresh ? FMath::FRandRange(.075f,.12f) : .05f;
			if (FDvorGore::IsKawaii())
			{
				// stage 35: the pink world bleeds strawberry syrup
				Mi->SetVectorParameterValue(TEXT("Fresh"), FLinearColor(1.f, FMath::FRandRange(.16f,.3f), FMath::FRandRange(.45f,.62f)));
				Mi->SetVectorParameterValue(TEXT("Dark"), FLinearColor(.55f,.07f,.3f));
			}
			else
			{
			Mi->SetVectorParameterValue(TEXT("Fresh"), FLinearColor(Red,.002f,.0012f));
			Mi->SetVectorParameterValue(TEXT("Dark"), FLinearColor(.018f,.0006f,.0004f));
			}
			Mi->SetScalarParameterValue(TEXT("OpacityMul"), .92f);
		}
		++DecalCount;
		if (!bMovable) FDvorGore::RegisterDecal(W, Dc, H.ImpactPoint, Size);
	}
	return Dc;
}

void ADvorBloodFX::Tick(float Dt)
{
	Super::Tick(Dt);
	T += Dt;
	UWorld* W = GetWorld();
	const float Sdt = FMath::Min(Dt, 0.05f);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorBloodDrop), false);
	Q.AddIgnoredActor(this);
	if(Victim.IsValid())Q.AddIgnoredActor(Victim.Get());
	if(auto* P=UGameplayStatics::GetPlayerPawn(this,0))Q.AddIgnoredActor(P);
	if (USceneComponent* F = Follow.Get()) if (F->GetOwner()) Q.AddIgnoredActor(F->GetOwner());
	bool bAny = false;
	for (int32 i = 0; i < D.Num(); ++i)
	{
		FDrop& Dr = D[i];
		if (!Dr.bAlive) continue;
		bAny = true;
		const FVector NP = Dr.P + Dr.V * Sdt;
		FHitResult H;
		if (W->LineTraceSingleByChannel(H, Dr.P, NP, ECC_Visibility, Q))
		{
			Dr.bAlive = false;
			if (GroundSplats < 24 && (i % 2 == 0)) { SplatAt(this, H, Rng.FRandRange(3.f, 12.f) * Dr.R); ++GroundSplats; }
			Drops->UpdateInstanceTransform(i, FTransform(FQuat::Identity, Dr.P, FVector(0.0001f)), true, false, true);
			continue;
		}
		Dr.P = NP;
		Dr.V.Z -= 980.f * Sdt;
		Dr.V *= (1.f - 0.6f * Sdt);
		if (T > 4.f) Dr.bAlive = false;
		const FVector Sc = Dr.bAlive ? FVector(Dr.R / 50.f, Dr.R / 50.f, Dr.R / 50.f * 1.4f) : FVector(0.0001f);
		Drops->UpdateInstanceTransform(i, FTransform(Dr.V.Rotation().Quaternion(), Dr.P, Sc), true, false, true);
	}
	Drops->MarkRenderStateDirty();
	// pool under the victim once it lies still-ish
	if (Follow.IsValid() && !Pool.IsValid() && T > 1.6f)
	{
		FVector At = GetActorLocation();
		if (USceneComponent* F = Follow.Get())
			At = Cast<USkeletalMeshComponent>(F) ? Cast<USkeletalMeshComponent>(F)->GetSocketLocation(TEXT("Hips")) : F->GetComponentLocation();
		FHitResult H;
		if (W->LineTraceSingleByChannel(H, At + FVector(0, 0, 40), At - FVector(0, 0, 250), ECC_Visibility, Q))
		{
			if (UDecalComponent* P = SplatAt(this, H, 105.f, false, false)) Pool = P;
			if (UDecalComponent* P = Pool.Get()) if (UMaterialInstanceDynamic* Mi = P->CreateDynamicMaterialInstance()) Mi->SetScalarParameterValue(TEXT("Coverage"), 0.2f);
		}
		else Pool = nullptr;
	}
	if (UDecalComponent* P = Pool.Get())
	{
		if (UMaterialInstanceDynamic* Mi = Cast<UMaterialInstanceDynamic>(P->GetDecalMaterial()))
			Mi->SetScalarParameterValue(TEXT("Coverage"), FMath::Clamp(0.2f + (T - 1.6f) / 9.f, 0.2f, 1.f));
	}
	if (!bAny && bLight) { SetActorTickEnabled(false); SetLifeSpan(.5f); return; }
	if (!bAny && T > 12.f) SetActorTickEnabled(false);
}
