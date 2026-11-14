#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorDesktop.generated.h"

class UCanvasRenderTarget2D;
class UMaterialInstanceDynamic;
class UTexture2D;
class UCanvas;
class UFont;
class USoundBase;
class UAudioComponent;
class UStaticMeshComponent;
class ADvorCharacter;

/**
 * Stage 37b: the hero's computer can be used. The monitor of the flat (the screen quad tagged DvorMatrixScreen, until now
 * a still picture of a desktop) becomes a live 1024x768 desktop drawn on a canvas render target:
 *  - the mailbox: a few letters (a classmates site, a debt, "work at home") and one from a certain
 *    Satoshi Nakamoto about electronic cash without a bank - the hero takes it for one more scam and deletes it;
 *  - a messenger window pops up with its "o-oh": Sasha from the shop asks whether he will drop in. The player types
 *    the answers by hitting any keys.
 * The scene itself (sitting down, the camera, the mouse and the keys) is UDvorScenes; this actor is the screen:
 * state, drawing, hit spots, sounds. Everything is diegetic text on a screen, the HUD stays pictures only.
 */
UCLASS()
class DVOR2007_API ADvorDesktop : public AActor
{
 GENERATED_BODY()
public:
 ADvorDesktop();
 virtual void Tick(float Dt) override;
 /** Take over the monitor of the level. False when there is none. */
 bool Attach();
 bool IsReady() const { return bReady; }
 /** Where the eyes of somebody sitting at the screen are, and the field of view that fits the screen. */
 void GetView(FVector& Eye,FRotator& Rot,float& Fov) const;
 FVector GetScreenCentre() const { return Centre; }
 /** Stage 37c: the canvas of the desktop (the HUD shows it as the whole view while the hero sits at it). */
 class UTexture* Picture() const;
 void Sit(bool bOn);
 bool IsUsed() const { return bUsed; }
 // input from the scene
 void MoveCursor(float DX,float DY);
 void Click();
 void Key();
 void Enter();
 bool WantsKeys() const;
 bool WantsEnter() const;
 /** Automation: put the pointer on a named thing and click it (mail, letter0..3, delete, reply, attach, close_mail, chat, send, cs, stalker...). */
 bool ClickSpot(const FString& Name);
 // state (also read by the automation)
 bool bMailOpen=false,bSatoshiRead=false,bSatoshiDeleted=false,bChatOpen=false,bChatDone=false,bMusic=false;
 int32 Selected=-1,Unread=0,ChatShown=0,Replies=0,Clicks=0,KeysTyped=0,Draws=0,Remarks=0,IcqRings=0,Deleted=0;
 FVector2D Cursor=FVector2D(600.f,420.f);
protected:
 virtual void BeginPlay() override;
 UFUNCTION() void OnDraw(UCanvas* C,int32 W,int32 H);
private:
 struct FSpot { FName Id;FBox2D Box; };
 struct FSaid { bool bHero=false;FString Text; };
 UPROPERTY(Transient) TObjectPtr<UCanvasRenderTarget2D> RT;
 UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> MID;
 UPROPERTY(Transient) TObjectPtr<UTexture2D> Wallpaper;
 UPROPERTY(Transient) TObjectPtr<UFont> Font;
 UPROPERTY(Transient) TMap<FName,TObjectPtr<USoundBase>> KeepSounds;
 UPROPERTY(Transient) TObjectPtr<UAudioComponent> Hum;
 UPROPERTY(Transient) TObjectPtr<UAudioComponent> Music;
 TWeakObjectPtr<UStaticMeshComponent> Screen;
 TArray<FSpot> Spots;
 TArray<FSaid> Said;
 TArray<bool> LetterRead,LetterGone;
 FVector Centre=FVector::ZeroVector,Normal=FVector::ForwardVector;
 float ScreenW=34.f,ScreenH=27.f,Clock=0.f,DrawAcc=0.f,IcqIn=-1.f,ChatT=0.f,IdleKeys=0.f,AutoType=0.f,SentT=0.f,UsedT=0.f,ReadT=-1.f,Px=1.f;
 int32 ChatIdx=0;
 FString Typed;
 bool bReady=false,bUsed=false,bDirty=true,bIcqWaiting=false,bWoke=false,bDumped=false;
 ADvorCharacter* Hero() const;
 void Remark(const TCHAR* Line,float Seconds);
 USoundBase* Keep(const TCHAR* Name);
 void Beep(const TCHAR* Name,float Volume,float PitchMul=1.f);
 void OpenLetter(int32 Index);
 void DeleteSelected();
 void RingIcq();
 void Act(FName Id);
 void Spot(const TCHAR* Id,float X,float Y,float W,float H);
 // drawing
 void Rect(UCanvas* C,float X,float Y,float W,float H,const FLinearColor& Col) const;
 void Frame(UCanvas* C,float X,float Y,float W,float H,const FLinearColor& Col) const;
 float Text(UCanvas* C,const FString& S,float X,float Y,float Pix,const FLinearColor& Col,bool bBold=false,bool bShadow=false) const;
 float TextW(UCanvas* C,const FString& S,float Pix) const;
 float Wrapped(UCanvas* C,const FString& S,float X,float Y,float Width,float Pix,const FLinearColor& Col,float LineGap=1.32f) const;
 void DrawDesktop(UCanvas* C);
 void DrawMail(UCanvas* C);
 void DrawChat(UCanvas* C);
 void DrawPointer(UCanvas* C);
};
