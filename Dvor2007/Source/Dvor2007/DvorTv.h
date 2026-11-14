#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorTv.generated.h"

class UCanvasRenderTarget2D;
class UMaterialInstanceDynamic;
class UCanvas;
class UFont;
class AStaticMeshActor;

/**
 * Stage 37c: the television set of the flat shows a picture. Until now switching it on only started the sound of a
 * football match and a flickering light, and the dark glass reflected that light as a pale blot.
 * The level holds a slightly bulging sheet in front of the tube's glass (a static mesh actor tagged DvorTvScreen, hidden
 * while the set is off). This actor draws a football broadcast on a canvas render target and shows it there: the pitch
 * seen from the stand with the camera following the ball, two teams, the score in the corner, scan lines, and the
 * warm-up of the tube when it is switched on. Everything is drawn by code - no video, nobody's footage.
 */
UCLASS()
class DVOR2007_API ADvorTvSet : public AActor
{
 GENERATED_BODY()
public:
 ADvorTvSet();
 virtual void Tick(float Dt) override;
 /** Find the picture sheet of the level. False when there is none (the set then only sounds, as before). */
 bool Attach();
 bool IsReady() const { return bReady; }
 void SetOn(bool bInOn);
 bool IsOn() const { return bOn; }
 /** The colour of the picture right now (for the light the screen throws into the room). */
 FLinearColor Glow() const { return GlowNow; }
 // automation
 int32 Draws=0,Goals=0;
 float OnSeconds=0.f;
protected:
 UFUNCTION() void OnDraw(UCanvas* C,int32 W,int32 H);
private:
 struct FMan { FVector2D At=FVector2D::ZeroVector,Home=FVector2D::ZeroVector;float Phase=0.f; };
 UPROPERTY(Transient) TObjectPtr<UCanvasRenderTarget2D> RT;
 UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> MID;
 UPROPERTY(Transient) TObjectPtr<UFont> Font;
 TWeakObjectPtr<AStaticMeshActor> Sheet;
 TArray<FMan> Men[2];
 FVector2D Ball=FVector2D(52.5,34.),BallVel=FVector2D::ZeroVector,BallTo=FVector2D(52.5,34.);
 FLinearColor GlowNow=FLinearColor::Black;
 float Clock=0.f,DrawAcc=0.f,Warm=0.f,CamX=52.5f,KickIn=0.f,Minute=63.f,Replay=0.f;
 int32 Holder=0,Score[2]={0,2};
 bool bReady=false,bOn=false;
 void Play(float Dt);
 void Rect(UCanvas* C,float X,float Y,float W,float H,const FLinearColor& Col) const;
 void Line(UCanvas* C,float X0,float Y0,float X1,float Y1,const FLinearColor& Col,float Thick) const;
 void Words(UCanvas* C,const FString& S,float X,float Y,float Scale,const FLinearColor& Col) const;
};
