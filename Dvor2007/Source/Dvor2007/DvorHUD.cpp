#include "DvorHUD.h"
#include "DvorTitle.h"
#include "EngineUtils.h"
#include "DvorEnemy.h"
#include "DvorHands.h"
#include "DvorCharacter.h"
#include "DvorShop.h"
#include "DvorPrologue.h"
#include "DvorMeleeKit.h"
#include "DvorScreenFilter.h"
#include "DvorOpening.h"
#include "DvorScenes.h"
#include "DvorHudAtlas.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Engine/Texture2D.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"

#include "CanvasItem.h"
#include "TextureResource.h"
#include "CanvasTypes.h"

int32 ADvorHUD::LastIcons=0;
int32 ADvorHUD::LastMainText=0;
int32 ADvorHUD::LastSpeechText=0;
float ADvorHUD::MinSplatCenter=10.f;

static TAutoConsoleVariable<int32> CVarDvorHudObjective(TEXT("dvor.hud.objective"),1,
 TEXT("The objective at the top of the screen. 0: text always; 1: text for a few seconds after it changes (and on Tab), then a pictogram; 2: pictogram and a direction mark, never text; 3: nothing."));

namespace
{
 // Irregular filled blob made of triangles (Canvas has no alpha for the blood decal masks, so draw geometry instead).
 void HudBlob(UCanvas* C,const FVector2D& Ctr,float R,FRandomStream& Rs,const FLinearColor& Col,float Rough=1.f,float Stretch=1.f)
 {
  if(R<.6f||Col.A<=.003f)return;
  const int32 N=FMath::Clamp(int32(R*.55f)+10,10,40);
  const float P0=Rs.FRandRange(0.f,6.28f),P1=Rs.FRandRange(0.f,6.28f),P2=Rs.FRandRange(0.f,6.28f);
  auto Rad=[&](float A){return R*(1.f+Rough*(.17f*FMath::Sin(3.f*A+P0)+.10f*FMath::Sin(5.f*A+P1)+.07f*FMath::Sin(11.f*A+P2)));};
  TArray<FCanvasUVTri> Tris;Tris.Reserve(N);
  FVector2D Prev=Ctr+FVector2D(Rad(0.f),0.f)*FVector2D(1.f,Stretch);
  for(int32 I=1;I<=N;++I)
  {
   const float A=2.f*PI*I/N;const FVector2D Pt=Ctr+FVector2D(FMath::Cos(A),FMath::Sin(A)*Stretch)*Rad(A);
   FCanvasUVTri T;T.V0_Pos=Ctr;T.V1_Pos=Prev;T.V2_Pos=Pt;T.V0_Color=T.V1_Color=T.V2_Color=Col;Tris.Add(T);Prev=Pt;
  }
  FCanvasTriangleItem Item(Tris,GWhiteTexture);Item.BlendMode=SE_BLEND_Translucent;C->DrawItem(Item);
 }
 // Stage 35: a filled heart (triangle fan over the classic heart curve), S = half width in pixels.
 void HudHeart(UCanvas* C,const FVector2D& Ctr,float S,const FLinearColor& Col)
 {
  if(S<1.f||Col.A<=.003f)return;
  const int32 N=22;TArray<FCanvasUVTri> Tris;Tris.Reserve(N);
  auto Pt=[&](float A){const float Sn=FMath::Sin(A);return Ctr+FVector2D(16.f*Sn*Sn*Sn,-(13.f*FMath::Cos(A)-5.f*FMath::Cos(2*A)-2.f*FMath::Cos(3*A)-FMath::Cos(4*A)))*(S/16.f);};
  FVector2D Prev=Pt(0.f);
  for(int32 I=1;I<=N;++I){const FVector2D P=Pt(2.f*PI*I/N);FCanvasUVTri T;T.V0_Pos=Ctr;T.V1_Pos=Prev;T.V2_Pos=P;T.V0_Color=T.V1_Color=T.V2_Color=Col;Tris.Add(T);Prev=P;}
  FCanvasTriangleItem Item(Tris,GWhiteTexture);Item.BlendMode=SE_BLEND_Translucent;C->DrawItem(Item);
 }
 constexpr float HudCleanX=.36f,HudCleanY=.36f;   // half-axes of the part of the frame blood never enters (shares of the frame)
 /** Stage 37: a spray of small drops near an edge. Every drop is pushed out of the clean middle of the frame; the spray pops in
  *  over 60 ms, holds, and dries away by 2.4 s. Returns the closest a drop came to the middle (1 = the border of the clean zone). */
 float HudSplat(UCanvas* C,const FVector2D& Pos01,float Size01,int32 Seed,float Age,float Strength)
 {
  const float H=C->ClipY,W=C->ClipX;
  const float In=FMath::Clamp(Age/.06f,0.f,1.f),Out=1.f-FMath::Clamp((Age-1.4f)/1.f,0.f,1.f);
  const float A=FMath::Clamp(.45f+.55f*Strength,0.f,1.f)*In*Out;if(A<=.005f)return 10.f;
  FRandomStream Rs(Seed);
  const FVector2D Mid(W*.5f,H*.5f),Ctr(Pos01.X*W,Pos01.Y*H);const float R=Size01*H;
  FVector2D Away=(Ctr-Mid);Away.Normalize();
  const FLinearColor Dark(.16f,.004f,.004f,.6f*A),Main(.40f,.012f,.01f,.85f*A),Wet(.6f,.06f,.05f,.4f*A);
  float Closest=10.f;
  auto Place=[&](FVector2D P)
  {
   // keep out of the clean ellipse in the middle of the frame
   const FVector2D D((P.X-Mid.X)/(W*HudCleanX),(P.Y-Mid.Y)/(H*HudCleanY));
   const float K=float(D.Size());
   if(K<1.03f){const FVector2D Dir=K>1e-3f?D/K:FVector2D(1.f,0.f);P=Mid+FVector2D(Dir.X*W*HudCleanX,Dir.Y*H*HudCleanY)*1.03f;Closest=FMath::Min(Closest,1.03f);}
   else Closest=FMath::Min(Closest,K);
   return P;
  };
  const int32 Drops=Rs.RandRange(7,12);
  for(int32 I=0;I<Drops;++I)
  {
   // the spray flies outward: drops gather toward the edge, a few stay behind
   const float Ang=Rs.FRandRange(0.f,6.28f),Dist=R*Rs.FRandRange(.1f,1.5f),Dr=R*Rs.FRandRange(.07f,.2f)*(1.15f-.4f*Dist/(R*1.5f));
   const FVector2D P=Place(Ctr+FVector2D(FMath::Cos(Ang),FMath::Sin(Ang))*Dist+Away*R*Rs.FRandRange(0.f,.7f));
   HudBlob(C,P,Dr*1.12f,Rs,Dark,.9f,Rs.FRandRange(.8f,1.25f));
   HudBlob(C,P,Dr,Rs,Main,.7f,Rs.FRandRange(.8f,1.25f));
   if(Dr>R*.14f)
   {
    HudBlob(C,P+FVector2D(-Dr*.25f,-Dr*.28f),Dr*.35f,Rs,Wet,.4f);
    // a thin run sliding down from a big drop while it is fresh
    const float Len=R*Rs.FRandRange(.35f,.9f)*FMath::Clamp(Age/1.2f,0.f,1.f),Wd=Dr*.28f;
    if(Len>2.f&&Place(P+FVector2D(0.f,Len))==P+FVector2D(0.f,Len))
    {
     TArray<FCanvasUVTri> Tris;FCanvasUVTri T;T.V0_Color=T.V1_Color=T.V2_Color=Main;
     T.V0_Pos=P+FVector2D(-Wd,0.f);T.V1_Pos=P+FVector2D(Wd,0.f);T.V2_Pos=P+FVector2D(Wd*.5f,Len);Tris.Add(T);
     T.V0_Pos=P+FVector2D(-Wd,0.f);T.V1_Pos=P+FVector2D(Wd*.5f,Len);T.V2_Pos=P+FVector2D(-Wd*.5f,Len);Tris.Add(T);
     FCanvasTriangleItem Item(Tris,GWhiteTexture);Item.BlendMode=SE_BLEND_Translucent;C->DrawItem(Item);
    }
   }
  }
  const int32 Specks=Rs.RandRange(5,9);
  for(int32 I=0;I<Specks;++I)
  {
   const float Ang=Rs.FRandRange(0.f,6.28f),Dist=R*Rs.FRandRange(.6f,2.1f);
   HudBlob(C,Place(Ctr+FVector2D(FMath::Cos(Ang),FMath::Sin(Ang))*Dist),R*Rs.FRandRange(.025f,.06f),Rs,Main,.3f);
  }
  return Closest;
 }
 /** A soft coloured glow along the edges of the frame (stacked strips). */
 void HudEdge(AHUD* H,UCanvas* C,const FLinearColor& Col,float A)
 {
  if(A<=.01f)return;
  const float W=C->ClipX,Ht=C->ClipY;
  for(int32 I=0;I<7;++I)
  {
   const float T=Ht*.022f*(7-I),Al=A*.11f*(I+1)/7.f;FLinearColor K=Col;K.A=Al;
   H->DrawRect(K,0,0,W,T);H->DrawRect(K,0,Ht-T,W,T);H->DrawRect(K,0,T,T*1.3f,Ht-2*T);H->DrawRect(K,W-T*1.3f,T,T*1.3f,Ht-2*T);
  }
 }
 /** Stage 37: an eyelid. The edge hangs lower toward the corners of the eye (an almond-shaped opening), with a soft rim. */
 void HudLid(UCanvas* C,bool bTop,float Edge,float Sag,float Soft)
 {
  const float W=C->ClipX,Ht=C->ClipY;const int32 N=24;
  auto EdgeAt=[&](float X01,float Extra){const float S=2.f*X01-1.f;const float Y=Edge+(bTop?1.f:-1.f)*(Sag*S*S+Extra);return FMath::Clamp(Y,0.f,Ht);};
  for(int32 Band=0;Band<5;++Band)
  {
   // band 0 is the solid lid, the others are the soft rim below it
   const float A=Band==0?1.f:FMath::Square(1.f-Band/5.f)*.85f;
   const float E0=Band==0?0.f:Soft*(Band-1)/4.f,E1=Soft*Band/4.f;
   TArray<FCanvasUVTri> Tris;Tris.Reserve(N*2);
   const FLinearColor Col(0.f,0.f,0.f,A);
   for(int32 I=0;I<N;++I)
   {
    const float X0=float(I)/N,X1=float(I+1)/N;
    const float A0=Band==0?(bTop?0.f:Ht):EdgeAt(X0,E0),A1=Band==0?(bTop?0.f:Ht):EdgeAt(X1,E0);
    const float B0=EdgeAt(X0,Band==0?0.f:E1),B1=EdgeAt(X1,Band==0?0.f:E1);
    FCanvasUVTri T;T.V0_Color=T.V1_Color=T.V2_Color=Col;
    T.V0_Pos=FVector2D(X0*W,A0);T.V1_Pos=FVector2D(X1*W,A1);T.V2_Pos=FVector2D(X1*W,B1);Tris.Add(T);
    T.V0_Pos=FVector2D(X0*W,A0);T.V1_Pos=FVector2D(X1*W,B1);T.V2_Pos=FVector2D(X0*W,B0);Tris.Add(T);
   }
   FCanvasTriangleItem Item(Tris,GWhiteTexture);Item.BlendMode=SE_BLEND_Translucent;C->DrawItem(Item);
  }
 }
}

void ADvorHUD::Words(const FString& S,const FLinearColor& Col,float X,float Y,UFont* Font,float Scale,bool bSpeech)
{
 if(S.IsEmpty())return;
 DrawText(S,Col,X,Y,Font,Scale);
 if(bSpeech)++SpeechText;else ++MainText;
}
void ADvorHUD::WordsCentered(const FString& S,float Y,float Scale,const FLinearColor& Col,bool bSpeech)
{
 if(S.IsEmpty()||!GEngine)return;
 UFont* F=GEngine->GetMediumFont();
 float W=0,Hh=0;
 GetTextSize(S,W,Hh,F,Scale);
 const float X=(Canvas->ClipX-W)*0.5f;
 DrawText(S,FLinearColor(0,0,0,0.75f*Col.A),X+2,Y+2,F,Scale);
 DrawText(S,Col,X,Y,F,Scale);
 if(bSpeech)++SpeechText;else ++MainText;
}

void ADvorHUD::Icon(int32 Id,float CX,float CY,float Size,const FLinearColor& Tint,float RotationDeg)
{
 if(!Atlas||Id<0||Id>=DvorHud::IconCount||Tint.A<=.003f||Size<1.f)return;
 const DvorHud::FCell& Cell=DvorHud::Cells[Id];
 const float W=Size*Cell.Wide;
 DrawTexture(Atlas,CX-W*.5f,CY-Size*.5f,W,Size,float(Cell.Col)/DvorHud::AtlasCols,float(Cell.Row)/DvorHud::AtlasRows,float(Cell.Wide)/DvorHud::AtlasCols,1.f/DvorHud::AtlasRows,
  Tint,BLEND_Translucent,1.f,false,RotationDeg,FVector2D(.5f,.5f));
 ++Icons;
}

// Angles in degrees, clockwise from 12 o'clock.
void ADvorHUD::Arc(float CX,float CY,float Radius,float Thick,float FromDeg,float ToDeg,const FLinearColor& Col)
{
 if(Col.A<=.003f||FMath::IsNearlyEqual(FromDeg,ToDeg)||Radius<=0.f)return;
 const int32 N=FMath::Clamp(FMath::CeilToInt(FMath::Abs(ToDeg-FromDeg)/6.f),2,72);
 const float R0=FMath::Max(0.f,Radius-Thick*.5f),R1=Radius+Thick*.5f;
 TArray<FCanvasUVTri> Tris;Tris.Reserve(N*2);
 auto Pt=[&](float Deg,float R){const float A=FMath::DegreesToRadians(Deg);return FVector2D(CX+R*FMath::Sin(A),CY-R*FMath::Cos(A));};
 FVector2D P0=Pt(FromDeg,R0),P1=Pt(FromDeg,R1);
 for(int32 I=1;I<=N;++I)
 {
  const float Deg=FMath::Lerp(FromDeg,ToDeg,float(I)/N);const FVector2D Q0=Pt(Deg,R0),Q1=Pt(Deg,R1);
  FCanvasUVTri T;T.V0_Color=T.V1_Color=T.V2_Color=Col;
  T.V0_Pos=P0;T.V1_Pos=P1;T.V2_Pos=Q1;Tris.Add(T);
  T.V0_Pos=P0;T.V1_Pos=Q1;T.V2_Pos=Q0;Tris.Add(T);
  P0=Q0;P1=Q1;
 }
 FCanvasTriangleItem Item(Tris,GWhiteTexture);Item.BlendMode=SE_BLEND_Translucent;Canvas->DrawItem(Item);
}
void ADvorHUD::Ring(float CX,float CY,float Radius,float Thick,float Frac,const FLinearColor& Col,const FLinearColor& Back)
{
 Arc(CX,CY,Radius,Thick+2.f,0.f,360.f,Back);
 Arc(CX,CY,Radius,Thick,0.f,360.f*FMath::Clamp(Frac,0.f,1.f),Col);
}

/** The key cap in the middle, a ring around it (hold progress / time window), the pictogram of the action to its right. */
void ADvorHUD::KeyPrompt(float CX,float CY,float Size,int32 Key,int32 Pic,float RingFrac,const FLinearColor& RingCol,float Alpha)
{
 if(Alpha<=.01f)return;
 const bool Wide=Key>=0&&Key<DvorHud::IconCount&&DvorHud::Cells[Key].Wide>1;
 const float RingR=Size*(Wide?1.22f:.76f);
 if(Key>=0)
 {
  Arc(CX,CY,RingR*.5f,RingR,0.f,360.f,FLinearColor(0.f,0.f,0.f,.36f*Alpha));   // a dark plate: the cap reads on any background
  if(RingFrac>=0.f){FLinearColor Rc=RingCol;Rc.A*=Alpha;Ring(CX,CY,RingR,Size*.09f,RingFrac,Rc,FLinearColor(0.f,0.f,0.f,.5f*Alpha));}
  Icon(Key,CX,CY,Size,FLinearColor(1.f,1.f,1.f,Alpha));
 }
 if(Pic>=0)
 {
  const float PX=Key>=0?CX+RingR+Size*.52f:CX,PS=Size*(Key>=0?.62f:.8f);
  Arc(PX,CY,PS*.36f,PS*.72f,0.f,360.f,FLinearColor(0.f,0.f,0.f,.4f*Alpha));
  Icon(Pic,PX,CY,PS,FLinearColor(.97f,.93f,.84f,.96f*Alpha));
 }
}

void ADvorHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas) return;
	ADvorCharacter* P = Cast<ADvorCharacter>(GetOwningPawn());
	if (!P) return;
 if(!Atlas)Atlas=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Dvor2007/UI/T_DvorHudAtlas.T_DvorHudAtlas"));
 Icons=MainText=SpeechText=0;
 struct FFrameEnd{ADvorHUD* Hud;~FFrameEnd(){ADvorHUD::LastIcons=Hud->Icons;ADvorHUD::LastMainText=Hud->MainText;ADvorHUD::LastSpeechText=Hud->SpeechText;}} FrameEnd{this};
 const float SW=Canvas->ClipX,SH=Canvas->ClipY,U=FMath::Clamp(SH/900.f,.75f,1.7f);
 const float Tm=GetWorld()?GetWorld()->GetTimeSeconds():0.f,Dt=GetWorld()?GetWorld()->GetDeltaSeconds():0.f;
 UFont* MedFont=GEngine->GetMediumFont();UFont* SmallFont=GEngine->GetSmallFont();
	const auto* Story=P->Prologue.Get();
	const bool Peace=Story&&Story->Enabled;
 const UDvorOpening* Open=P->Opening.Get();
 const bool Waking=Open&&Open->Owns();
 APlayerController* PC=GetOwningPlayerController();
 const bool TabDown=PC&&PC->IsInputKeyDown(EKeys::Tab);
 // stage 37b: the street door of the stairwell - black with the loading mark, as a change of location
 const UDvorScenes* Scn=P->Scenes.Get();
 if(Scn&&Scn->Fade>=.999f)
 {
  DrawRect(FLinearColor::Black,0,0,SW,SH);
  if(Scn->bSpinner){const float Turn=FMath::Fmod(GetWorld()->GetRealTimeSeconds()*300.f,360.f);Arc(SW-72.f*U,SH-66.f*U,17.f*U,4.5f*U,Turn,Turn+250.f,FLinearColor(.62f,.62f,.58f,.9f));}
  return;
 }
	if(Peace&&Story->Black>=.999f){
  DrawRect(FLinearColor::Black,0,0,SW,SH);
  if(!Story->Title.IsEmpty()){
   WordsCentered(Story->Title,SH*.43f,2.1f*U,FLinearColor(.86f,.82f,.74f),true);
   if(!Story->SubTitle.IsEmpty())WordsCentered(Story->SubTitle,SH*.51f,1.15f*U,FLinearColor(.6f,.6f,.57f),true);
  }
  else if(Story->bEnded){WordsCentered(DvorTitle::Game(),SH*.43f,2.4f,FLinearColor(.82f,.79f,.71f),true);WordsCentered(TEXT("Конец пролога"),SH*.50f,1.45f,FLinearColor(.58f,.58f,.55f),true);}
  if(Story->LoadingIcon>0)
  {
   // loading: a turning arc instead of a word
   const float A0=FMath::Fmod(GetWorld()->GetRealTimeSeconds()*300.f,360.f);
   Arc(SW-72.f*U,SH-66.f*U,17.f*U,4.5f*U,A0,A0+250.f,FLinearColor(.62f,.62f,.58f,.9f));
  }
  return;
 }
 // ---- the objective: text, pictogram, direction mark or nothing (dvor.hud.objective) ----
 const int32 ObjMode=CVarDvorHudObjective.GetValueOnGameThread();
 if(Peace&&!Waking&&ObjMode!=3&&(!Story->Objective.IsEmpty()||Story->GoalIcon>=0))
 {
  const float TextA=Story->Objective.IsEmpty()?0.f:(ObjMode==0?1.f:(ObjMode==1?(TabDown?1.f:FMath::Clamp((6.f-Story->ObjectiveAge)/.8f,0.f,1.f)):0.f));
  if(TextA>.01f)
  {
   const float Z=FMath::Clamp(SH/900.f,.8f,1.25f);
   float W,H;GetTextSize(Story->Objective,W,H,MedFont,Z*1.3f);
   DrawRect(FLinearColor(.025f,.028f,.026f,.77f*TextA),26,28,W+30,H+24);
   DrawRect(FLinearColor(.65f,.52f,.32f,.95f*TextA),26,28,3,H+24);
   Words(Story->Objective,FLinearColor(.88f,.86f,.80f,TextA),41,40,MedFont,Z*1.3f,false);
  }
  if(TextA<.99f&&Story->GoalIcon>=0)
  {
   // the pictogram of the goal: a small plate in the corner
   const float A=1.f-TextA,Sz=48.f*U;
   DrawRect(FLinearColor(.025f,.028f,.026f,.7f*A),26,28,Sz,Sz);
   DrawRect(FLinearColor(.65f,.52f,.32f,.95f*A),26,28,3,Sz);
   Icon(Story->GoalIcon,26.f+Sz*.5f+1.5f,28.f+Sz*.5f,Sz*.68f,FLinearColor(.93f,.9f,.82f,A));
   // a counted goal: one pip per enemy, the beaten ones go dark (no numbers)
   for(int32 I=0;I<FMath::Min(Story->GoalTotal,12);++I)
   {
    const bool Done=I<Story->GoalDone;const float PX=26.f+Sz+12.f*U+I*15.f*U,PY=28.f+Sz*.5f;
    Arc(PX,PY,2.6f*U,5.2f*U,0.f,360.f,Done?FLinearColor(.25f,.24f,.22f,.8f*A):FLinearColor(.93f,.3f,.2f,.95f*A));
   }
  }
  if(ObjMode==2&&Story->bGoalAt&&P->Camera&&!P->IsInCar())
  {
   // where the goal is: a mark over the place while it is in the frame, an arrow at the edge of the frame otherwise
   const FVector Rel=P->Camera->GetComponentTransform().InverseTransformPosition(Story->GoalAt);
   const FVector Scr=Canvas->Project(Story->GoalAt);
   const float Near=FMath::Clamp((float(Rel.Size())-140.f)/220.f,0.f,1.f);
   const FLinearColor Amber(1.f,.74f,.32f,.9f*Near);
   if(Rel.X>10.f&&Scr.X>50.f&&Scr.X<SW-50.f&&Scr.Y>70.f&&Scr.Y<SH-50.f)
   {
    const float Bob=3.f*U*FMath::Sin(Tm*3.f);
    Icon(DvorHud::Chevron,Scr.X,Scr.Y-26.f*U+Bob,18.f*U,Amber,180.f);
    Icon(Story->GoalIcon,Scr.X,Scr.Y-52.f*U+Bob,26.f*U,FLinearColor(.95f,.92f,.84f,.85f*Near));
   }
   else
   {
    FVector2D Dir(Rel.Y,-Rel.Z);if(!Dir.Normalize())Dir=FVector2D(0.f,-1.f);
    const float Reach=FMath::Min((SW*.5f-54.f*U)/FMath::Max(.001f,FMath::Abs(float(Dir.X))),(SH*.5f-54.f*U)/FMath::Max(.001f,FMath::Abs(float(Dir.Y))));
    const FVector2D At=FVector2D(SW*.5f,SH*.5f)+Dir*Reach;
    Icon(DvorHud::Chevron,At.X,At.Y,24.f*U,Amber,FMath::RadiansToDegrees(FMath::Atan2(float(Dir.X),float(-Dir.Y))));
    Icon(Story->GoalIcon,At.X-Dir.X*30.f*U,At.Y-Dir.Y*30.f*U,24.f*U,FLinearColor(.95f,.92f,.84f,.8f*Near));
   }
  }
 }
	if(auto* Shop=P->Shopping.Get())if(Shop->bInside||Shop->Basket.Num()||Shop->ReceiptTime>0){
  // the counter panel of the shop: prices are what a shop is about, it stays words and numbers
  const float X=SW-335;
  DrawRect(FLinearColor(.015f,.018f,.014f,.82f),X-12,22,323,86);
  Words(TEXT("СИКСЕНОВОЧКА"),FLinearColor(.88f,.78f,.58f),X,29,MedFont,.9f,true);
  Words(TEXT("Кошелёк: ")+UDvorShoppingComponent::Price(Shop->Wallet),FLinearColor(.9f,.9f,.85f),X,54,SmallFont,1.f,true);
  Words(FString::Printf(TEXT("Корзина: %d  •  %s"),Shop->Basket.Num(),*UDvorShoppingComponent::Price(Shop->Total())),FLinearColor(.9f,.9f,.85f),X,75,SmallFont,1.f,true);
  if(Shop->Basket.Num())Words(Shop->bCheckout?TEXT("Идёт оплата. Отойти от кассы — отмена."):TEXT("X — вернуть последний товар"),FLinearColor(.82f,.8f,.7f),X,113,SmallFont,.9f,true);
  else if(Shop->Receipts>0&&!Peace)Words(TEXT("B — пиво  ·  H — перекусить при ранении"),FLinearColor(.82f,.8f,.7f),X,113,SmallFont,.9f,true);
  if(Shop->ReceiptTime>0)WordsCentered(Shop->LastReceipt,SH*.76f,.9f,FLinearColor(.87f,.88f,.75f),true);
 }
	const float S = FMath::Max(1.f, SH / 1080.f) * 1.1f;
	if (!P->IsLying() && !P->IsInCar() && !(Story&&(Story->LookLocked()||Story->CaptiveView())))
	{
		const float cx = SW * 0.5f, cy = SH * 0.5f;
		if(P->bWeaponEquipped&&P->bHasWeapon&&!(P->MeleeKit&&P->MeleeKit->IsArmed()))
		{
			// Stage 35: four ticks that open with the spread; they fade out when the rifle is at the eye
			const float A=.75f*(1.f-P->AdsW);
			if(A>.02f)
			{
				const float Gap=5.f+P->CurrentSpreadDeg()*(SW/90.f)*.9f,Len=7.f;
				const FLinearColor C(1,1,1,A);
				DrawRect(C,cx-Gap-Len,cy-1,Len,2);DrawRect(C,cx+Gap,cy-1,Len,2);DrawRect(C,cx-1,cy-Gap-Len,2,Len);DrawRect(C,cx-1,cy+Gap,2,Len);
			}
			DrawRect(FLinearColor(1,1,1,.35f+.4f*P->AdsW),cx-1,cy-1,2,2);
		}
		else DrawRect(FLinearColor(1, 1, 1, 0.55f), cx - 2, cy - 2, 4, 4);
		if(P->KillMarkerTime>0){const float A=FMath::Min(1.f,P->KillMarkerTime/.25f),G=10.f+8.f*(1.f-A);const FLinearColor C(1.f,.18f,.12f,A);for(int I=-1;I<=1;I+=2)for(int J=-1;J<=1;J+=2)DrawLine(cx+I*G,cy+J*G,cx+I*(G+12),cy+J*(G+12),C,3.f);}
		if(P->HeadMarkerTime>0){const FLinearColor C(1.f,.25f,.2f,P->HeadMarkerTime/.25f);for(int I=-1;I<=1;I+=2)for(int J=-1;J<=1;J+=2)DrawLine(cx+I*7,cy+J*7,cx+I*15,cy+J*15,C,2.2f);}
  if(P->HitMarkerTime>0){const FLinearColor C(.85f,.72f,.52f,P->HitMarkerTime/.15f);for(int I=-1;I<=1;I+=2)for(int J=-1;J<=1;J+=2)DrawLine(cx+I*6,cy+J*6,cx+I*11,cy+J*11,C,1.4f);}
  // stage 37: a parry flashes the shield, a hold asks to mash the mouse button - pictures, not words
  if(P->ParryMarkT>0.f){const float A=FMath::Clamp(P->ParryMarkT/.5f,0.f,1.f);Icon(DvorHud::Shield,cx,cy+74.f*U,(52.f+26.f*(1.f-A))*U,FLinearColor(.98f,.86f,.5f,A));}
  if(P->Grabber.IsValid())KeyPrompt(cx,SH*.6f,56.f*U*(1.f+.08f*FMath::Sin(Tm*17.f)),DvorHud::MouseL,DvorHud::Fist,FMath::Clamp(P->GrabEscapeInputs/3.f,0.f,1.f),FLinearColor(1.f,.74f,.3f,1.f),1.f);
	}
	const bool CombatHud=!(Story&&Story->Peaceful());
 const UDvorMeleeKit* KitC=P->MeleeKit.Get();
	if(!P->IsLying()&&CombatHud) {
        // Stage 35: edge glow - pink when «Гармония» is winning (or just went up), orange in the beer rage, grey in a hangover.
        {
            const float G=FMath::Clamp((P->Garmonia-45.f)/55.f,0.f,1.f)*(.75f+.25f*FMath::Sin(Tm*3.1f))+.6f*P->GarmoniaFlash;
            const float R=P->RageT>0.f?(.55f+.2f*FMath::Sin(Tm*9.f))*FMath::Min(1.f,P->RageT):0.f;
            const float Hg=P->HangoverT>0.f?.45f*FMath::Min(1.f,P->HangoverT/2.f):0.f;
            HudEdge(this,Canvas,FLinearColor(1.f,.32f,.72f,1),G);HudEdge(this,Canvas,FLinearColor(1.f,.42f,.08f,1),R);HudEdge(this,Canvas,FLinearColor(.25f,.27f,.25f,1),Hg);
        }
        if(P->KawaiiW>.02f)
        {
            // Stage 35 «НЯ!»: hearts over every furry that takes the hero for one of their own
            for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
            {
                if(!It->IsKawaiiFriend())continue;
                const FVector Head=It->GetActorLocation()+FVector(0,0,118.f+6.f*FMath::Sin(Tm*3.f+It->GetUniqueID()%7));
                const FVector Scr=Canvas->Project(Head);
                if(Scr.Z<=0.f)continue;
                const float D=FVector::Dist(Head,P->GetActorLocation());
                const float Sz=FMath::Clamp(2600.f/FMath::Max(D,120.f),5.f,22.f)*(1.f+.12f*FMath::Sin(Tm*6.f+It->GetUniqueID()%5));
                HudHeart(Canvas,FVector2D(Scr.X,Scr.Y),Sz,FLinearColor(1.f,.32f,.62f,.92f*P->KawaiiW));
                HudHeart(Canvas,FVector2D(Scr.X-Sz*.28f,Scr.Y-Sz*.3f),Sz*.28f,FLinearColor(1.f,.86f,.93f,.8f*P->KawaiiW));
            }
            // stage 37: the banner is a paw between two hearts; the ring around the paw is the time left
            KawaiiMax=P->KawaiiT>0.f?FMath::Max(KawaiiMax,P->KawaiiT):0.f;
            const float Cx=SW*.5f,Y=SH*.1f;
            Ring(Cx,Y,27.f*U,4.f*U,KawaiiMax>0.f?P->KawaiiT/KawaiiMax:0.f,FLinearColor(1.f,.5f,.78f,P->KawaiiW),FLinearColor(.2f,.04f,.12f,.5f*P->KawaiiW));
            Icon(DvorHud::Paw,Cx,Y,34.f*U*(1.f+.05f*FMath::Sin(Tm*5.f)),FLinearColor(1.f,.9f,.96f,P->KawaiiW));
            for(int32 Side=-1;Side<=1;Side+=2)HudHeart(Canvas,FVector2D(Cx+Side*(58.f*U+5.f*FMath::Sin(Tm*2.f)),Y),(12.f+2.f*FMath::Sin(Tm*5.f))*U,FLinearColor(1.f,.36f,.64f,P->KawaiiW));
        }
        {
            // ---- stage 37, bottom left: a heart with ten segments, a thin stamina line, a paw with the «Гармония» bar ----
            const float X0=26.f*U,YB=SH-26.f*U,SegW=14.f*U,SegStep=17.f*U,BarW=SegStep*9.f+SegW,BarX=X0+44.f*U;
            const float Hp=FMath::Clamp(P->CombatHealth,0.f,100.f);
            const float Beat=Hp<30.f?1.f+.14f*FMath::Abs(FMath::Sin(Tm*6.f)):1.f;
            Icon(DvorHud::Heart,X0+18.f*U,YB-60.f*U,32.f*U*Beat,FLinearColor(.88f,.16f,.12f,1.f));
            for(int32 I=0;I<10;++I)
            {
                const float Fill=FMath::Clamp(Hp/10.f-I,0.f,1.f),SX=BarX+I*SegStep;
                DrawRect(FLinearColor(0.f,0.f,0.f,.58f),SX,YB-67.f*U,SegW,13.f*U);
                if(Fill>0.f)DrawRect(FLinearColor(.82f,.15f,.11f,1.f),SX+1.5f*U,YB-65.5f*U,(SegW-3.f*U)*Fill,10.f*U);
            }
            if(P->CombatStamina<99.f)
            {
                DrawRect(FLinearColor(0.f,0.f,0.f,.5f),BarX,YB-50.f*U,BarW,3.5f*U);
                DrawRect(FLinearColor(.78f,.66f,.36f,.95f),BarX,YB-50.f*U,BarW*FMath::Clamp(P->CombatStamina/100.f,0.f,1.f),3.5f*U);
            }
            Icon(DvorHud::Paw,X0+18.f*U,YB-21.f*U,29.f*U*(1.f+.1f*P->GarmoniaFlash),FLinearColor(1.f,.42f+.3f*P->GarmoniaFlash,.76f,1.f));
            DrawRect(FLinearColor(.16f,.05f,.12f,.85f),BarX,YB-25.f*U,BarW,7.f*U);
            DrawRect(FLinearColor(.95f,.30f+.3f*P->GarmoniaFlash,.72f,1.f),BarX,YB-25.f*U,BarW*FMath::Clamp(P->Garmonia/100.f,0.f,1.f),7.f*U);
        }
        if(P->CombatHealth<=0&&P->bFurryFail)
        {
            // the vaccine won: everything goes soft and pink for a moment
            DrawRect(FLinearColor(1.f,.45f,.78f,.55f),0,0,SW,SH);
            Icon(DvorHud::Paw,SW*.5f,SH*.45f,150.f*U,FLinearColor(1.f,1.f,1.f,.95f));
            for(int32 Side=-1;Side<=1;Side+=2)HudHeart(Canvas,FVector2D(SW*.5f+Side*130.f*U,SH*.45f),(26.f+4.f*FMath::Sin(Tm*5.f))*U,FLinearColor(1.f,.9f,.95f,.9f));
        }
        else if(P->CombatHealth<=0)
        {
            DrawRect(FLinearColor(.1f,0.f,0.f,.45f),0,0,SW,SH);
            Icon(DvorHud::Skullish,SW*.5f,SH*.45f,130.f*U,FLinearColor(.78f,.13f,.09f,1.f));
        }
    }
 if(!P->IsLying()&&!P->IsInCar()&&P->Hands&&!(Story&&(Story->LookLocked()||Story->CaptiveView())))
 {
  // ---- stage 37, bottom right: beer bottles in the colours of their brands (the chosen one is bigger, with a tick under it) ----
  const float YB=SH-26.f*U,BY=YB-22.f*U,Step=25.f*U,RightX=SW-26.f*U-14.f*U;
  static const FLinearColor BrandCol[3]={FLinearColor(.4f,.76f,.42f,1.f),FLinearColor(.9f,.24f,.17f,1.f),FLinearColor(1.f,.48f,.78f,1.f)};
  const int32 Total=P->Hands->BeerTotal();
  if(Total>0||CombatHud)
  {
   int32 Slot=0;
   for(int32 Brand=0;Brand<3;++Brand)for(int32 K=0;K<P->Hands->Beer[Brand]&&Slot<UDvorHandsComponent::MaxBeer;++K,++Slot)
   {
    const float BX=RightX-(UDvorHandsComponent::MaxBeer-1-Slot)*Step;const bool Sel=P->Hands->SelBeer==Brand;
    FLinearColor C=BrandCol[Brand];if(!Sel)C*=.72f;C.A=1.f;
    Icon(DvorHud::Bottle,BX,BY-(Sel?3.f*U:0.f),(Sel?42.f:35.f)*U,C);
    if(Sel)DrawRect(FLinearColor(.95f,.92f,.8f,.9f),BX-6.f*U,YB-2.f*U,12.f*U,2.5f*U);
   }
   for(;Slot<UDvorHandsComponent::MaxBeer;++Slot)Icon(DvorHud::BottleEmpty,RightX-(UDvorHandsComponent::MaxBeer-1-Slot)*Step,BY,35.f*U,FLinearColor(.7f,.7f,.66f,.3f));
  }
  if(CombatHud)
  {
   // what the bottles did: a flame (beer rage), a swirl (hangover), bubbles (buzz); the ring is the time left
   float VX=RightX-UDvorHandsComponent::MaxBeer*Step-26.f*U;
   auto Vice=[&](int32 Id,float Left,float Whole,const FLinearColor& C)
   {
    Ring(VX,BY,19.f*U,3.5f*U,Left/FMath::Max(.1f,Whole),C,FLinearColor(0.f,0.f,0.f,.5f));Icon(Id,VX,BY,25.f*U,C);VX-=48.f*U;
   };
   if(P->RageT>0.f)Vice(DvorHud::Flame,P->RageT,15.f,FLinearColor(1.f,.52f,.14f,1.f));
   else if(P->HangoverT>0.f)Vice(DvorHud::Swirl,P->HangoverT,15.f,FLinearColor(.72f,.74f,.7f,1.f));
   if(P->BuzzT>0.f)Vice(DvorHud::Bubbles,P->BuzzT,20.f,FLinearColor(.95f,.82f,.45f,1.f));
   if(P->bWeaponEquipped&&P->bHasWeapon&&!(KitC&&KitC->IsArmed()))
   {
    // ammunition: thirty ticks in two rows, spent ones go dark; magazines in reserve to the left
    const float TW=4.f*U,TH=11.f*U,Gap=2.5f*U,RowW=15.f*(TW+Gap)-Gap,AX=SW-26.f*U-RowW,AY=BY-64.f*U;
    const bool Reload=P->ReloadT>0.f;
    for(int32 I=0;I<30;++I)
    {
     const bool Full=I<P->Ammo;
     DrawRect(Full?FLinearColor(.97f,.87f,.56f,Reload?.35f:.95f):FLinearColor(.08f,.08f,.08f,.55f),AX+(I%15)*(TW+Gap),AY+(I/15)*(TH+3.f*U),TW,TH);
    }
    const int32 Mags=FMath::Min(4,FMath::CeilToInt(P->ReserveAmmo/30.f));
    for(int32 M=0;M<Mags;++M)Icon(DvorHud::Mag,AX-17.f*U-M*19.f*U,AY+TH+1.5f*U,26.f*U,FLinearColor(.86f,.8f,.6f,.92f));
    if(Reload)Ring(AX-17.f*U,AY+TH+1.5f*U,17.f*U,3.f*U,1.f-P->ReloadT/2.1f,FLinearColor(.97f,.87f,.56f,1.f),FLinearColor(0.f,0.f,0.f,.5f));
   }
  }
 }
 // ---- stage 37c: at the computer the monitor is the whole view: its picture at full height, the dark case at the sides.
 // The view dips to black and comes up as the screen (the canvas has no alpha of its own to cross-fade with).
 if(Scn&&Scn->DeskFull>.01f)if(UTexture* Pic=Scn->DeskPicture())if(Pic->GetResource())
 {
  const float A=Scn->DeskFull;
  DrawRect(FLinearColor(0.f,0.f,0.f,FMath::Min(1.f,A*2.f)),0,0,SW,SH);
  if(A>.5f)
  {
   const float PW=FMath::Min(SW,SH*4.f/3.f),PX=(SW-PW)*.5f;
   DrawRect(FLinearColor(.012f,.012f,.014f,1.f),0,0,SW,SH);
   FCanvasTileItem Tile(FVector2D(PX,0.f),Pic->GetResource(),FVector2D(PW,SH),FLinearColor::White);
   Tile.BlendMode=SE_BLEND_Opaque;Canvas->DrawItem(Tile);
   if(PX>2.f){DrawRect(FLinearColor(.1f,.105f,.115f,1.f),PX-3.f*U,0,3.f*U,SH);DrawRect(FLinearColor(.1f,.105f,.115f,1.f),PX+PW,0,3.f*U,SH);}   // the inner edge of the case
   DrawRect(FLinearColor(0.f,0.f,0.f,FMath::Clamp(1.f-(A-.5f)*2.f,0.f,1.f)),0,0,SW,SH);
  }
 }
 if(!(Peace&&Story->HasDialogue()))WordsCentered(P->GetHintString(),SH*.86f,S*.85f,FLinearColor(0.85f,0.85f,0.82f,0.9f),true);   // the hero's short thoughts
 if(Peace&&Story->HasDialogue()){
  const float Unit=FMath::Clamp(SH/900.f,.8f,1.5f),Scale=Unit*1.8f;
  const float Width=FMath::Min(SW*.78f,1120.f*Unit),X=(SW-Width)*.5f;
  TArray<FString> Parts,Lines;Story->Line.ParseIntoArray(Parts,TEXT(" "),true);FString Row;
  for(const FString& Word:Parts){FString Next=Row.IsEmpty()?Word:Row+TEXT(" ")+Word;float W,H;GetTextSize(Next,W,H,MedFont,Scale);if(W>Width-52&&!Row.IsEmpty()){Lines.Add(Row);Row=Word;}else Row=Next;}
  if(!Row.IsEmpty())Lines.Add(Row);
  const float Height=(61+Lines.Num()*28)*Unit,Y=SH-Height-38*Unit;
  const float Alpha=FMath::Min(1.f,Story->LineAge/.18f);
  DrawRect(FLinearColor(.015f,.018f,.019f,.90f*Alpha),X,Y,Width,Height);
  DrawRect(FLinearColor(.65f,.48f,.27f,.85f*Alpha),X,Y,3,Height);
  Words(Story->Speaker,FLinearColor(.91f,.74f,.46f,Alpha),X+24,Y+12*Unit,MedFont,Scale*.78f,true);
  for(int32 I=0;I<Lines.Num();++I)Words(Lines[I],FLinearColor(.94f,.93f,.89f,Alpha),X+24,Y+(43+28*I)*Unit,MedFont,Scale,true);
 }
 // ---- screen blood (stage 37): a red rim and small sprays along the edges, never in the middle ----
 if(auto* Kit=P->MeleeKit.Get()){
  HudEdge(this,Canvas,FLinearColor(.55f,0.f,0.f,1.f),FMath::Clamp(Kit->ScreenBlood,0.f,1.f)*.55f);
  for(const auto& Sp:Kit->Splats)MinSplatCenter=FMath::Min(MinSplatCenter,HudSplat(Canvas,Sp.Pos,Sp.Size,Sp.Seed,Sp.Age,Sp.Strength));
 }
 if(Story&&Story->InCaptivity()){
  // ---- stage 37: rocking the chair is a bright pendulum: the coloured arc, the ball that swings with the chair, A and D ----
  const float Cx=SW*.5f,Py=SH*.66f,R=150.f*U,Span=52.f;
  const float Ang=FMath::Clamp(Story->GetRockAngle()/15.f,-1.15f,1.15f)*Span;
  const float Tip=FMath::Clamp(Story->RockMeter,0.f,1.f);
  if(!Story->StoryPrompt.IsEmpty())
  {
   // the arc hangs under the pivot: green in the middle (push here), amber, red tips where the chair goes over
   Arc(Cx,Py,R,15.f*U,180.f-Span-4.f,180.f+Span+4.f,FLinearColor(0.f,0.f,0.f,.55f));
   Arc(Cx,Py,R,9.f*U,180.f-Span*.34f,180.f+Span*.34f,FLinearColor(.36f,.85f,.4f,.95f));
   for(int32 Side=-1;Side<=1;Side+=2)
   {
    Arc(Cx,Py,R,9.f*U,180.f+Side*Span*.34f,180.f+Side*Span*.78f,FLinearColor(1.f,.72f,.2f,.95f));
    Arc(Cx,Py,R,9.f*U,180.f+Side*Span*.78f,180.f+Side*Span,FLinearColor(.95f,.22f,.16f,.95f));
   }
   // how far the swing already reaches (it has to reach the red)
   Arc(Cx,Py,R+13.f*U,3.5f*U,180.f-Span*Tip,180.f+Span*Tip,FLinearColor(1.f,.95f,.8f,.9f));
   // the pendulum: clockwise angles from 12 o'clock, the chair leaning right swings the ball to the right
   const float Rad=FMath::DegreesToRadians(180.f-Ang);
   const FVector2D Ball(Cx+R*FMath::Sin(Rad),Py-R*FMath::Cos(Rad));
   DrawLine(Cx,Py,Ball.X,Ball.Y,FLinearColor(.9f,.88f,.8f,.75f),2.5f*U);
   Arc(Cx,Py,3.f*U,6.f*U,0.f,360.f,FLinearColor(.9f,.88f,.8f,.9f));
   const float Glow=Story->RockPushFlash;
   Arc(Ball.X,Ball.Y,(8.f+10.f*Glow)*U,(16.f+20.f*Glow)*U,0.f,360.f,FLinearColor(1.f,.86f,.4f,.25f+.35f*Glow));
   Arc(Ball.X,Ball.Y,6.5f*U,13.f*U,0.f,360.f,FLinearColor(1.f,.97f,.9f,1.f));
   // the keys: the one to press now (the way the chair moves) lights up, brightest through the middle of the swing
   for(int32 Side=-1;Side<=1;Side+=2)
   {
    const bool Now=Story->RockCueDir==float(Side);
    const float Lit=Now?Story->RockCueGlow:0.f;
    const float KX=Cx+Side*(R+84.f*U),KY=Py+R*.72f;
    const float PushRing=Now?Lit:-1.f;
    KeyPrompt(KX,KY,(52.f+10.f*Lit)*U,Side<0?DvorHud::KeyA:DvorHud::KeyD,-1,PushRing,FLinearColor(1.f,.8f,.3f,1.f),.55f+.45f*Lit);
    Icon(DvorHud::Chevron,KX+Side*50.f*U,KY,22.f*U,FLinearColor(1.f,.84f,.4f,.35f+.65f*Lit),Side*90.f);
   }
   if(Story->RockPushFlash>.01f)HudEdge(this,Canvas,FLinearColor(1.f,.8f,.35f,1.f),.5f*Story->RockPushFlash*(.3f+.7f*Story->RockPushQuality));
  }
  if(Story->DangerMeter>0){const float A=Story->DangerMeter*(.25f+.12f*FMath::Sin(GetWorld()->GetRealTimeSeconds()*7.f));
   DrawRect(FLinearColor(.5f,0,0,A),0,0,SW,SH*.07f);DrawRect(FLinearColor(.5f,0,0,A),0,SH*.93f,SW,SH*.07f);
   // the needle is coming: a syringe that fills with the danger
   Icon(DvorHud::Syringe,SW*.5f,SH*.045f,34.f*U*(1.f+.1f*FMath::Sin(Tm*8.f)*Story->DangerMeter),FLinearColor(1.f,.86f,.84f,.35f+.6f*Story->DangerMeter));}
 }
 // ---- stage 37: the eyelids of the awakening ----
 if(Open&&Open->Running()&&Open->EyeOpen<.999f)
 {
  const float Shut=1.f-FMath::Clamp(Open->EyeOpen,0.f,1.f),Mid=SH*.52f;
  if(Shut>.985f)DrawRect(FLinearColor::Black,0,0,SW,SH);
  else
  {
   DrawRect(FLinearColor(0.f,0.f,0.f,.3f*Shut),0,0,SW,SH);
   // the corners of the lids leave the frame completely as the eyes come fully open
   const float Sag=SH*.16f*(1.f-Shut*.6f)*FMath::Min(1.f,Shut*6.f),Soft=SH*.1f*FMath::Min(1.f,Shut*8.f);
   HudLid(Canvas,true,Mid*Shut-Sag*.35f,Sag,Soft);
   HudLid(Canvas,false,SH-(SH-Mid)*Shut+Sag*.35f,Sag,Soft);
  }
 }
 // ---- stage 37: the action prompt - a key cap, what it does, a ring for the hold ----
 if(Scn&&Scn->Scene==UDvorScenes::Desk)
 {
  // at the computer the screen is the picture: the hints sit in the corners (what the hand does now; how to get up)
  if(P->PromptKey>=0)KeyPrompt(SW-120.f*U,SH*.6f,50.f*U*(1.f+.03f*FMath::Sin(Tm*4.2f)),P->PromptKey,-1,-1.f,FLinearColor::White,.92f);
  if(Scn->CornerKey>=0)KeyPrompt(84.f*U,SH*.6f,44.f*U,Scn->CornerKey,Scn->CornerIcon,-1.f,FLinearColor::White,.8f);
 }
 else if(Scn&&Scn->Scene==UDvorScenes::Pet)
 {
  if(P->PromptKey>=0)KeyPrompt(SW*.5f,SH*.86f,48.f*U,P->PromptKey,P->PromptIcon,-1.f,FLinearColor::White,.8f);
 }
 else if(!(Story&&Story->InCaptivity())&&(P->PromptKey>=0||P->PromptIcon>=0))
  KeyPrompt(SW*.5f,SH*(Waking?.68f:.61f),56.f*U*(1.f+.03f*FMath::Sin(Tm*4.2f)),P->PromptKey,P->PromptIcon,P->PromptRing,FLinearColor(1.f,.76f,.32f,1.f),1.f);
 if(KitC&&!P->IsLying())
 {
  // the finisher: F in a red ring; the ring beats fast while the enemy is open
  const int32 Fin=KitC->FinisherPrompt();
  if(Fin>0)
  {
   const float Beat=.5f+.5f*FMath::Sin(Tm*(Fin==2?15.f:5.f));
   KeyPrompt(SW*.5f,SH*.66f,(Fin==2?68.f:58.f)*U*(1.f+.05f*Beat),DvorHud::KeyF,DvorHud::Knife,Fin==2?.35f+.65f*Beat:1.f,FLinearColor(1.f,.24f,.16f,1.f),1.f);
  }
 }
 // ---- stage 37: the legend of keys - pictures, for a few seconds after a change or while Tab is held ----
 {
  const bool Want=(P->LegendT>0.f||TabDown)&&!Waking&&!(Scn&&Scn->Owns())&&!P->IsLying()&&!(Story&&(Story->LookLocked()||Story->CaptiveView()))&&P->CombatHealth>0.f;
  LegendW=FMath::FInterpTo(LegendW,Want?1.f:0.f,Dt,9.f);
  if(LegendW>.02f)
  {
   TArray<TPair<int32,int32>> Rows;
   auto Add=[&Rows](int32 Key,int32 Pic){Rows.Add(TPair<int32,int32>(Key,Pic));};
   using namespace DvorHud;
   // stage 37c: one key at a time when the game teaches it; everything on Tab
   const uint8 Part=TabDown?uint8(ADvorCharacter::KeysAll):P->LegendPart;
   if(Part==ADvorCharacter::KeysSlide){Add(KeyShift,ArrowUp);Add(KeyCtrl,Slide);}
   else if(P->IsInCar()){Add(KeyW,-1);Add(KeyS,-1);Add(KeyA,-1);Add(KeyD,DvorHud::Car);Add(KeySpace,DvorHud::Ring);Add(KeyV,Eye);Add(KeyE,Door);}
   else if(!CombatHud&&Part==ADvorCharacter::KeysMove){Add(KeyW,-1);Add(KeyA,-1);Add(KeyS,-1);Add(KeyD,Boot);}
   else if(!CombatHud&&Part==ADvorCharacter::KeysRun){Add(KeyShift,ArrowUp);}
   else if(!CombatHud&&Part==ADvorCharacter::KeysBeer){Add(KeyB,Bottle);}
   else if(!CombatHud){Add(KeyW,-1);Add(KeyA,-1);Add(KeyS,-1);Add(KeyD,Boot);Add(KeyShift,ArrowUp);Add(KeyE,Hand);Add(KeyC,Cigarette);if(P->Hands&&P->Hands->BeerTotal()>0)Add(KeyB,Bottle);}
   else if(P->HeldProp){Add(MouseL,Fist);Add(MouseR,ArrowUp);Add(KeyF,Hand);}
   else if(P->bWeaponEquipped&&P->bHasWeapon&&!(KitC&&KitC->IsArmed())){Add(MouseL,Rifle);Add(MouseR,Eye);Add(KeyR,Mag);Add(KeyQ,Boot);Add(Key1,Fist);Add(KeyB,Bottle);Add(KeyCtrl,Slide);}
   else if(KitC&&KitC->IsArmed())
   {
    const bool Blade=KitC->GetWeapon()==EDvorKitWeapon::Knife;
    Add(MouseL,Blade?int32(DvorHud::Knife):int32(Club));Add(MouseR,Shield);Add(KeyQ,Boot);
    if(KitC->HasKnife())Add(KeyF,Skullish);
    if(KitC->HasLeg())Add(Key1,Club);
    if(KitC->HasKnife())Add(Key2,DvorHud::Knife);
    if(P->bHasWeapon)Add(Key4,Rifle);
    Add(KeyB,Bottle);Add(KeyV,BottleEmpty);Add(KeyCtrl,Slide);
   }
   else{Add(MouseL,Fist);Add(KeyR,Fist);Add(MouseR,Shield);Add(KeyQ,Boot);Add(KeyF,Hand);Add(KeyB,Bottle);Add(KeyV,BottleEmpty);Add(KeyCtrl,Slide);}
   const float KS=34.f*U,PS=25.f*U,Pad=14.f*U;
   float Whole=0.f;
   for(const TPair<int32,int32>& Row:Rows)Whole+=KS*Cells[Row.Key].Wide+(Row.Value>=0?PS+5.f*U+Pad:3.f*U);
   const float Y=SH-26.f*U-118.f*U;float X=(SW-Whole)*.5f;
   DrawRect(FLinearColor(.02f,.022f,.024f,.62f*LegendW),X-14.f*U,Y-KS*.5f-9.f*U,Whole+28.f*U-Pad,KS+18.f*U);
   for(const TPair<int32,int32>& Row:Rows)
   {
    const float KW=KS*Cells[Row.Key].Wide;
    Icon(Row.Key,X+KW*.5f,Y,KS,FLinearColor(1.f,1.f,1.f,LegendW));X+=KW;
    if(Row.Value>=0){Icon(Row.Value,X+5.f*U+PS*.5f,Y,PS,FLinearColor(.95f,.91f,.82f,.95f*LegendW));X+=PS+5.f*U+Pad;}
    else X+=3.f*U;
   }
  }
 }
 if(Story&&Story->Black>0)DrawRect(FLinearColor(0,0,0,Story->Black),0,0,SW,SH);
 if(Scn&&Scn->Fade>0.f)DrawRect(FLinearColor(0,0,0,Scn->Fade),0,0,SW,SH);
 if(Story&&Story->Black>.05f&&Story->Black<.999f&&!Story->Title.IsEmpty()){
  WordsCentered(Story->Title,SH*.43f,2.1f*U,FLinearColor(.86f,.82f,.74f,Story->Black),true);
  if(!Story->SubTitle.IsEmpty())WordsCentered(Story->SubTitle,SH*.51f,1.15f*U,FLinearColor(.6f,.6f,.57f,Story->Black),true);
 }
 const float FlashA=FMath::Max(Story?Story->Flash:0.f,P->MeleeKit?P->MeleeKit->ScreenFlash:0.f);
 if(FlashA>.01f)DrawRect(FLinearColor(1,.97f,.92f,FMath::Min(1.f,FlashA)),0,0,SW,SH);
 // Stage 33: screen look overlays (camera phone date stamp, VHS on-screen display) and the look name after F7/F8.
 if(const UDvorScreenFilter* SF=P->ScreenFilter.Get()){
  float TW,TH;
  if(SF->GetMode()==UDvorScreenFilter::Phone){
   const int32 Tot=23*60+41+int32(SF->GetModeAge()/60.f);
   const FString Stamp=FString::Printf(TEXT("27.10   %02d:%02d"),(Tot/60)%24,Tot%60);
   GetTextSize(Stamp,TW,TH,MedFont,1.35f*U);
   Words(Stamp,FLinearColor(.25f,.08f,0,.6f),SW-TW-38*U+2,SH-TH-30*U+2,MedFont,1.35f*U,true);
   Words(Stamp,FLinearColor(1.f,.62f,.14f,.95f),SW-TW-38*U,SH-TH-30*U,MedFont,1.35f*U,true);
  }
  else if(SF->GetMode()==UDvorScreenFilter::VHS){
   const float Age=SF->GetModeAge();
   if(Age<5.f)Words(TEXT("PLAY"),FLinearColor(.95f,.95f,.95f,.9f),46*U,104*U,MedFont,1.6f*U,true);   // under the objective panel
   const int32 Sec=12*60+47+int32(Age);
   const FString Cnt=FString::Printf(TEXT("SP   %d:%02d:%02d"),Sec/3600,(Sec/60)%60,Sec%60);
   GetTextSize(Cnt,TW,TH,MedFont,1.35f*U);
   Words(Cnt,FLinearColor(.95f,.95f,.95f,.85f),SW-TW-46*U,SH-TH-52*U,MedFont,1.35f*U,true);
  }
  const float LA=SF->GetLabelAge();
  if(LA<2.6f){
   const float A=FMath::Clamp((2.6f-LA)/.5f,0.f,1.f);
   const FString Lbl=FString::Printf(TEXT("Фильтр: %s   (F7 / F8)"),*SF->GetModeName());
   GetTextSize(Lbl,TW,TH,MedFont,1.3f*U);
   const float X=(SW-TW)*.5f,Y=SH*.09f;
   DrawRect(FLinearColor(.02f,.022f,.024f,.78f*A),X-18,Y-10,TW+36,TH+20);
   Words(Lbl,FLinearColor(.93f,.9f,.82f,A),X,Y,MedFont,1.3f*U,true);
  }
 }
}
