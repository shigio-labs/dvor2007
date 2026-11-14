#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DvorScenes.generated.h"

class ADvorCharacter;
class ADvorDesktop;
class ADvorAnimal;
class ADvorDoor;

/**
 * Stage 37b: short scenes that take the hero over for a moment (the author's requests after playing stage 37):
 *  - Transit: E on the street door of the stairwell never swings a leaf - the screen goes black with the loading mark and
 *    the hero is on the other side, as after a change of location (both ways; doors tagged DvorTransit or named Door_Entrance);
 *  - Desk: E on the computer - the view leans in to the monitor, the mouse moves the pointer of the desktop, the left
 *    button clicks, any keys type an answer in the messenger, Enter sends it, E gets up (see ADvorDesktop);
 *  - Pet: E on a cat or on the dog - the view leans to the animal and the hero's own hand strokes it for as long as E
 *    is held (a few seconds at least); the animal answers with its whole body (see ADvorAnimal).
 * While a scene runs it owns the camera and the input; the body is not drawn (the view leaves the capsule).
 */
UCLASS()
class DVOR2007_API UDvorScenes : public UActorComponent
{
 GENERATED_BODY()
public:
 UDvorScenes();
 enum EScene : uint8 { None=0, Transit=1, Desk=2, Pet=3 };
 uint8 Scene=None;
 bool Owns() const { return Scene!=None; }
 bool HideBody() const { return Scene==Desk||Scene==Pet; }
 /** The scene reads the mouse itself (the control rotation is its pointer). */
 bool ReadsLook() const { return Scene==Desk||Scene==Pet; }
 /** E on what is in the view: starts a scene when the thing is one of ours. */
 bool TryBegin(AActor* Focused);
 /** E while a scene runs. */
 void OnInteract();
 void TickScene(float Dt);
 /** Every frame, scene or not: finds the computer when its level is in, fades the black out. */
 void TickAlways(float Dt);
 static bool IsTransitDoor(const AActor* Door);
 bool BeginTransit(ADvorDoor* Door);
 bool BeginDesk();
 bool BeginPet(ADvorAnimal* Animal);
 // for the HUD: the black of a transit and its loading mark, the prompt of the scene and a second, smaller one
 float Fade=0.f;
 bool bSpinner=false;
 int32 PromptKey=-1,PromptIcon=-1,CornerKey=-1,CornerIcon=-1;
 /** Stage 37c: at the computer the monitor becomes the whole view (0..1; the HUD shows the canvas of the desktop itself). */
 float DeskFull=0.f;
 class UTexture* DeskPicture() const;
 /** Stage 37c, automation: how far the wrist is from where the stroke wants it (cm), the longest reach from the shoulder. */
 float StrokeGap=0.f,StrokeFar=0.f;
 int32 Scratches=0;
 // counters for the automation
 int32 Transits=0,DeskSessions=0,PetsDone=0;
 float SceneT=0.f,PetSeconds=0.f,LastTransitMove=0.f;
 FString LastResult;
 TWeakObjectPtr<ADvorDesktop> DeskActor;
private:
 ADvorCharacter* Ch() const;
 void TakeCamera();
 void GiveCameraBack(const FRotator& View);
 void EndScene();
 void TickTransit(float Dt);
 void TickDesk(float Dt);
 void TickPet(float Dt);
 FRotator ReadLook();
 TWeakObjectPtr<ADvorAnimal> Animal;
 TWeakObjectPtr<ADvorDoor> Door;
 FVector FromLoc=FVector::ZeroVector,TransitTo=FVector::ZeroVector,DoorAt=FVector::ZeroVector;
 FQuat FromRot=FQuat::Identity;
 FRotator BaseRot=FRotator::ZeroRotator,OutRot=FRotator::ZeroRotator;
 float FromFov=90.f,TransitYaw=0.f,LookYaw=0.f,LookPitch=0.f,LeaveT=-1.f,AttachT=0.f,HandW=0.f;
 // stage 37c: where the eyes settle for a stroke (follows the animal slowly), and a soft light for the scene
 FVector PetEye=FVector::ZeroVector,PetAim=FVector::ZeroVector;
 bool bPetView=false;
 UPROPERTY(Transient) TObjectPtr<class UPointLightComponent> PetFill;
 int32 Step=0;
 bool bHadYaw=true,bCatLine=false,bDogLine=false,bWalkerLine=false;
};
