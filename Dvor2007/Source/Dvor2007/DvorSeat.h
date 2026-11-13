#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorSeat.generated.h"

class UBoxComponent;

/**
 * Static seat (stage 9, reworked stage 14): stool / chair / bench spot.
 * SitPoint (child of Root, defaults to the actor origin) = centre of the sitting surface; its forward (+ FacingYawOffset)
 * = the direction a seated person faces. The player's capsule stays where it stood (no teleport into furniture); only the
 * camera moves to GetEyeWorld() (pulled in by the character when a wall/stove is behind the eye).
 * One occupant at a time; bReserved marks a spot as taken (NPC/test).
 */
UCLASS()
class DVOR2007_API ADvorSeat : public AActor
{
	GENERATED_BODY()
public:
	ADvorSeat();
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Dvor") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Dvor") TObjectPtr<UBoxComponent> Hit;
	/** Exact sitting point/facing; move/rotate it in the editor if the furniture mesh is offset from the actor origin. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Dvor") TObjectPtr<USceneComponent> SitPoint;
	/** Camera height above the sitting surface when seated. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float EyeHeight = 74.f;
	/** Camera offset towards the back of the seat (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float BackOffset = 6.f;
	/** Max horizontal distance capsule -> seat to allow sitting. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float MaxReach = 160.f;
	/** Max look yaw left/right relative to the seat facing (deg). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float YawRange = 100.f;
	/** Look pitch limits relative to the horizon while seated (deg, negative = down). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float PitchMin = -60.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float PitchMax = 50.f;
	/** Initial pitch when sitting down (slightly towards the table). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float StartPitch = -6.f;
	/** Extra yaw added to the SitPoint forward (fix for seats placed with a rotated actor). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") float FacingYawOffset = 0.f;
	/** Optional stand-up spots relative to SitPoint (x = forward, y = right). Tried before the automatic ring. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") TArray<FVector> StandSpots;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") FString SeatKind = TEXT("stool");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dvor") bool bReserved = false;

	UFUNCTION(BlueprintCallable, Category = "Dvor") FVector GetEyeWorld() const;
	UFUNCTION(BlueprintCallable, Category = "Dvor") FVector GetSitWorld() const;
	UFUNCTION(BlueprintCallable, Category = "Dvor") float GetSitFacingYaw() const;
	UFUNCTION(BlueprintCallable, Category = "Dvor") bool IsOccupied() const { return bReserved || Occupant != nullptr; }
	bool IsFreeFor(const AActor* A) const { return !bReserved && (Occupant == nullptr || Occupant == A); }
	bool Claim(AActor* A);
	void Release(AActor* A);
	FString GetPrompt(const AActor* For) const;
	UPROPERTY(Transient) TObjectPtr<AActor> Occupant;
};