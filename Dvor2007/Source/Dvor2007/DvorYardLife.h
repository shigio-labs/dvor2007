#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorYardLife.generated.h"

class UAudioComponent;
class USoundBase;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;
class ULightComponent;
class ADvorTrafficCar;
class ADvorPedestrian;
class ADvorAnimal;

/**
 * Stage 37: the life of a yard with no people in it. Spawned by the story; everything it drives is placed in the levels
 * and found by tags (labels S37_*), so the yard is dressed in the editor and only animated here:
 *  - S37Snd points (Snd=name or a|b|c, Vol, Inner, Fall, Every=min-max, First, Window=1, Lpf=0): TV and football behind
 *    windows, a quarrel, talk on a staircase, music from a car, a transformer hum, a far dog, a far train. Sounds of the yard
 *    are muffled while the hero is indoors; sounds of people stop when the peaceful chapter is over;
 *  - a rain bed (inside / outside) when the level has rain;
 *  - TV flicker in windows (materials *WinTV*), a street lamp with a bad contact (S37Flicker);
 *  - animals: crows fly off in groups (S37Crow, Grp); cats and the dog on the chain are ADvorAnimal (stage 37b: skeletons,
 *    a real gait, they can be stroked) spawned in place of the static models tagged S37Cat (Idx, Near -> S37CatFlee) / S37Dog;
 *  - people only far away: a smoker on a balcony (S37Smoker: ember), a figure that walks off and vanishes in an entrance
 *    (S37Figure points), cars passing by (S37Drive points, Path=A|B);
 *  - traces: laundry sways (S37Sway);
 *  - the balcony scene: a car alarm goes off (S37AlarmCar), somebody yells from a window (S37AlarmYell), it stops.
 */
UCLASS()
class DVOR2007_API ADvorYardLife : public AActor
{
 GENERATED_BODY()
public:
 ADvorYardLife();
 virtual void Tick(float Dt) override;
 void StartAlarm(float Delay);
 // metrics for the automation
 int32 SoundPoints=0,OneShots=0,CatsFled=0,CrowsFlown=0,DogBarks=0,AlarmsDone=0,CarsSpawned=0,CarsDone=0,FiguresSpawned=0,FiguresDone=0,TvWindows=0,LampDrops=0;
 /** 0 idle, 1 armed, 2 blaring, 3 somebody yelled, 4 yelled again, 5 chirped and went quiet. */
 int32 AlarmState=0;
 int32 CountLoops() const;
 int32 CountVisible(FName Tag) const;
 /** Stage 37b: living animals in sight (cats / the dog), how many times one was stroked, how far the cats have walked. */
 int32 CountCats() const;
 int32 CountDogs() const;
 int32 Pets=0;
 float CatWalked=0.f,CatLegTurn=0.f,AnimalLook=0.f;
 ADvorAnimal* FindAnimal(const FString& Label) const;
 /** The car alarm of the balcony scene blares this long (a real six-tone siren: a wail, then a yelp). */
 float AlarmSeconds=17.f;
 bool IsCalm() const { return bCalm; }
 bool IsHeroInside() const { return bInside; }
private:
 struct FVoice
 {
  TWeakObjectPtr<UAudioComponent> Audio;TArray<USoundBase*> Sounds;FVector At=FVector::ZeroVector;
  float Vol=1.f,Inner=200.f,Fall=2000.f,EveryMin=0.f,EveryMax=0.f,Next=0.f,Gain=0.f,Cut=20000.f;
  bool bLoop=true,bHuman=false,bOutdoor=true,bLpf=true;FString Name;
 };
 struct FCrow { TWeakObjectPtr<AActor> Bird;int32 Grp=0;FVector Home=FVector::ZeroVector,Vel=FVector::ZeroVector;FRotator HomeRot=FRotator::ZeroRotator;float FlyT=-1.f,Delay=0.f,HopT=0.f; };
 struct FCat { TWeakObjectPtr<AActor> Cat;TWeakObjectPtr<ADvorAnimal> Live;int32 Idx=0;float Near=0.f;bool bFlee=false,bTried=false; };
 struct FGlow { TWeakObjectPtr<UMaterialInstanceDynamic> Mid;FName Scalar,Vector;float Base=0.f,Phase=0.f;FLinearColor BaseColor=FLinearColor::White; };
 struct FSway { TWeakObjectPtr<AActor> Cloth;FVector Home=FVector::ZeroVector,Pivot=FVector::ZeroVector,Axis=FVector::ForwardVector;FQuat HomeQ=FQuat::Identity;float Phase=0.f; };
 struct FDrive { TWeakObjectPtr<ADvorTrafficCar> Car;TWeakObjectPtr<UAudioComponent> Sound;float Length=0.f; };
 TArray<FVoice> Voices;TArray<FCrow> Crows;TArray<FCat> Cats;TArray<FGlow> Glows;TArray<FSway> Sways;TArray<FDrive> Drives;
 TArray<TPair<int32,FVector>> FigurePts,PathA,PathB;
 TMap<int32,FVector> FleePts;
 TSet<TWeakObjectPtr<AActor>> Seen;
 UPROPERTY(Transient) TArray<TObjectPtr<USoundBase>> KeepSounds;
 UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> KeepMids;
 UPROPERTY(Transient) TObjectPtr<UAudioComponent> RainOut;
 UPROPERTY(Transient) TObjectPtr<UAudioComponent> RainIn;
 UPROPERTY(Transient) TObjectPtr<UAudioComponent> AlarmAudio;
 UPROPERTY(Transient) TObjectPtr<UAudioComponent> LampAudio;
 UPROPERTY(Transient) TObjectPtr<UPointLightComponent> AlarmLights[2];
 UPROPERTY(Transient) TObjectPtr<UPointLightComponent> EmberLight;
 UPROPERTY(Transient) TObjectPtr<UPointLightComponent> DogBulb;
 UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Ember;
 UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> EmberMid;
 TWeakObjectPtr<AActor> Dog,Smoker,AlarmCar,Figure;
 TWeakObjectPtr<ADvorAnimal> DogLive;
 bool bDogTried=false;
 TWeakObjectPtr<ULightComponent> Lamp;
 FVector DogHome=FVector::ZeroVector,AlarmYellAt=FVector::ZeroVector,LampAt=FVector::ZeroVector;
 FRotator DogRot=FRotator::ZeroRotator;
 float Clock=0.f,ScanT=0.f,BarkT=1.f,JerkT=0.f,DogYaw=0.f,AlarmT=0.f,LampBase=0.f,LampNext=4.f,LampBad=0.f,CrowIdleT=12.f,DriveAT=-1.f,RainGainOut=0.f,RainGainIn=0.f;
 int32 Scans=0;
 bool bCalm=true,bInside=true,bRain=false,bRainChecked=false,bDogHome=false,bDriveA=false,bDriveB=false,bFigure=false,bWasCalm=true,bYell=false;
 void Scan();
 void AddVoice(AActor* Point);
 USoundBase* Keep(const FString& Name);
 UAudioComponent* OneShot(const TCHAR* Name,const FVector& At,float Volume,float Inner,float Fall,float Pitch=1.f);
 void TickVoices(float Dt,const FVector& Hero);
 void TickLights(float Dt);
 void TickAnimals(float Dt,const FVector& Hero,float HeroSpeed);
 void TickFar(float Dt,const FVector& Hero);
 void TickAlarm(float Dt);
 void StartDrive(const TArray<TPair<int32,FVector>>& Pts,float Speed);
 void EndCalm();
};
