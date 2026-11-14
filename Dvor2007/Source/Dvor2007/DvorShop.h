#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DvorDoor.h"
#include "DvorShop.generated.h"

class ADvorCharacter;
class ADvorShopItem;
class UBoxComponent;
class USkeletalMeshComponent;
class UAnimSequence;
class UTextRenderComponent;
class UAudioComponent;
class USoundWave;

/** Shopping belongs to the player, so leaving the shop never loses a paid purchase. Prices are integer kopeks. */
UCLASS()
class DVOR2007_API UDvorShoppingComponent : public UActorComponent
{
 GENERATED_BODY()
public:
 UDvorShoppingComponent();
 virtual void TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fn) override;
 UPROPERTY(BlueprintReadOnly,Category="Shop") int32 Wallet=20000;
 UPROPERTY(BlueprintReadOnly,Category="Shop") TMap<FName,int32> Inventory;
 UPROPERTY(Transient) TArray<TObjectPtr<ADvorShopItem>> Basket;
 int32 Receipts=0,ItemsBought=0,Visits=0; bool bInside=false,bVisited=false,bReturnedHome=false,bCheckout=false;
 FString LastReceipt; float ReceiptTime=0;
 int32 Total() const;
 FString Add(ADvorShopItem* Item);
 void RemoveLast();
 FString Pay();
 static FString Price(int32 Kopeks);
};

/** Small, visible product group. Only the selection box answers the interaction trace. */
UCLASS()
class DVOR2007_API ADvorShopItem : public AActor
{
 GENERATED_BODY()
public:
 ADvorShopItem();
 UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Selection;
 UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Display;
 UPROPERTY(EditAnywhere,Category="Shop") FName ProductId=TEXT("beer");
 UPROPERTY(EditAnywhere,Category="Shop") FString ProductName=TEXT("Пиво «Дворовое», 0,5 л");
 UPROPERTY(EditAnywhere,Category="Shop") int32 PriceKopeks=4000;
 UPROPERTY(EditAnywhere,Category="Shop") int32 Stock=12;
 UPROPERTY(EditAnywhere,Category="Shop") TArray<TObjectPtr<class UStaticMesh>> CheckoutMeshes;
 UPROPERTY(EditAnywhere,Category="Shop") TObjectPtr<class UMaterialInterface> CheckoutMaterial;
 UPROPERTY(EditAnywhere,Category="Shop") float CheckoutHeight=23.f;
 FString GetPrompt() const;
};

/** Cashier, scanner, display and transaction: one validated payment after the scanning animation. */
UCLASS()
class DVOR2007_API ADvorShopTill : public AActor
{
 GENERATED_BODY()
public:
 ADvorShopTill();
 virtual void BeginPlay() override;
 virtual void EndPlay(const EEndPlayReason::Type Reason) override;
 virtual void Tick(float Dt) override;
 UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> Scene;
 UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Selection;
 UPROPERTY(VisibleAnywhere) TObjectPtr<USkeletalMeshComponent> Cashier;
 UPROPERTY(VisibleAnywhere) TObjectPtr<UTextRenderComponent> CustomerDisplay;
 UPROPERTY(EditAnywhere,Category="Shop") TObjectPtr<UAnimSequence> Idle;
 UPROPERTY(EditAnywhere,Category="Shop") TObjectPtr<UAnimSequence> Scan;
 UPROPERTY(EditAnywhere,Category="Shop") TObjectPtr<UAnimSequence> Greeting;
 /** Upright body clip under the checkout hand IK (the stage 29 scan clip bends her over the counter). */
 UPROPERTY(EditAnywhere,Category="Shop") TObjectPtr<UAnimSequence> ScanBody;
 UPROPERTY(EditAnywhere,Category="Shop") TObjectPtr<class USoundBase> ScannerSound;
 /** Authored first greeting: the supplied recording owns the gesture and facial timeline. */
 UPROPERTY(VisibleAnywhere) TObjectPtr<UAudioComponent> SashaVoice;
 UPROPERTY(EditAnywhere,Category="Shop|Voice") TObjectPtr<USoundWave> HelloVoice;
 UPROPERTY(EditAnywhere,Category="Shop|Voice") TObjectPtr<UAnimSequence> HelloBody;
 float StartVoicedGreeting();
 bool IsVoicing() const { return bVoicing; }
 float GetGreetingTime() const { return VoiceTime; }
 int32 GreetingPlays=0,GreetingFinishes=0;
 float MaxMouthOpen=0.f;
 FString GetPrompt(const ADvorCharacter* P) const;
 FString Interact(ADvorCharacter* P);
 bool IsScanning() const {return ScanLeft>0;}
private:
 TWeakObjectPtr<ADvorCharacter> Customer;
 UPROPERTY() TObjectPtr<USceneComponent> ScanProduct;
 UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> PreviewParts;
 void ShowProduct(const ADvorShopItem* Item);
 void ClearProducts();
 void PlayCashier(UAnimSequence* Clip,bool Loop=true,float Rate=1.f,bool Restart=false);
 void UpdateGreeting(float Dt);
 void UpdateVoice(float Dt);
 UFUNCTION() void GreetingPlayback(const USoundWave* Wave,const float Percent);
 UFUNCTION() void GreetingFinished();
 bool bVoicing=false,bVoicePose=false,bAudioClock=false;
 float VoiceTime=0.f,VoiceDuration=5.407354f,AudioTime=0.f,VoiceRelease=0.f;
 /** Stage 30: two-bone IK for Sasha's arms against the stage 30 counter + old register (till space, cm).
  *  Idle: hands rest on the counter. Checkout: take the item from the counter edge, look at the tag,
  *  ring the price on the register keys with the right hand, put the item in the bag on the left. */
 void UpdateCashierHands(float Dt,float T,bool bScanning);
 float HandAlphaL=0.f,HandAlphaR=0.f,LookBlend=0.f;int32 KeyClick=-1;FVector LookAt=FVector::ZeroVector;
 float ScanLeft=0,ScanTotal=0,ScanPeriod=0;
 float GreetingLeft=0,PreviewHeight=23.f;
 int32 GreetedVisit=-1,ConversationIndex=0;
 int32 PreviewIndex=-1,BeepIndex=-1;
};

/** Aluminium frame follows the glass leaf.
 *  Stage 37b: the entrance of the supermarket is a pair of automatic sliding doors. A leaf does not turn on its hinge any
 *  more - it slides along the wall, away from the middle of the doorway, when somebody stands within reach on either
 *  side, and closes a moment after they are gone. E does nothing on it (it is not an interaction target). */
UCLASS()
class DVOR2007_API ADvorShopDoor : public ADvorDoor
{
 GENERATED_BODY()
public:
 ADvorShopDoor();
 virtual void OnConstruction(const FTransform& T) override;
 virtual void Tick(float Dt) override;
 UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UStaticMeshComponent>> Frame;
 /** How far a leaf travels (cm), how close a visitor must be to the middle of the doorway, how long it waits before closing. */
 UPROPERTY(EditAnywhere,Category="Dvor") float SlideTravel=150.f;
 UPROPERTY(EditAnywhere,Category="Dvor") float SenseRadius=260.f;
 UPROPERTY(EditAnywhere,Category="Dvor") float HoldOpen=1.3f;
 UPROPERTY(EditAnywhere,Category="Dvor") bool bAutomatic=true;
 float GetSlide() const { return Slide; }
 int32 Cycles=0;
protected:
 virtual void BeginPlay() override;
private:
 float Slide=0.f,OpenFor=0.f,Speed=0.f;
 bool bWanted=false,bSounded=false;
};
