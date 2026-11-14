#include "DvorTv.h"
#include "Engine/CanvasRenderTarget2D.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "Engine/Engine.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "EngineUtils.h"
#include "CanvasItem.h"
#include "TextureResource.h"
#include "RenderUtils.h"

namespace
{
 const float TvW=512.f,TvH=384.f;
 // the pitch seen from the stand: metres along (X, 0..105) and across (Y, 0 = the near touch line .. 68) to the picture
 const float TvFar=38.f,TvScale=920.f,TvHor=36.f,TvRise=12084.f;
 float TvSm(float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X);}
 FVector2D TvAt(float X,float Y,float CamX,float Up=0.f)
 {
  const float D=Y+TvFar;
  return FVector2D(TvW*.5f+(X-CamX)*TvScale/D,TvHor+TvRise/D-Up*TvScale/D);
 }
 float TvPix(float Y){return TvScale/(Y+TvFar);}          // pixels in a metre at that depth
 float TvHash(int32 N){N=(N<<13)^N;return 1.f-float((N*(N*N*15731+789221)+1376312589)&0x7fffffff)/1073741824.f;}
}

ADvorTvSet::ADvorTvSet()
{
 PrimaryActorTick.bCanEverTick=true;
 RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

bool ADvorTvSet::Attach()
{
 if(bReady)return true;
 UWorld* World=GetWorld();if(!World)return false;
 AStaticMeshActor* Found=nullptr;
 for(TActorIterator<AStaticMeshActor> It(World);It;++It)if(It->ActorHasTag(TEXT("DvorTvScreen"))){Found=*It;break;}
 if(!Found)return false;
 UMaterialInterface* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Environment/S37C/M_S37C_TvScreen.M_S37C_TvScreen"));
 Font=GEngine?GEngine->GetMediumFont():nullptr;
 RT=UCanvasRenderTarget2D::CreateCanvasRenderTarget2D(this,UCanvasRenderTarget2D::StaticClass(),int32(TvW),int32(TvH));
 if(!Base||!RT||!Font)return false;
 RT->ClearColor=FLinearColor(.01f,.012f,.015f,1.f);
 RT->OnCanvasRenderTargetUpdate.AddDynamic(this,&ADvorTvSet::OnDraw);
 MID=UMaterialInstanceDynamic::Create(Base,this);
 MID->SetTextureParameterValue(TEXT("Tex"),RT);
 float Boost=9.f;FParse::Value(FCommandLine::Get(),TEXT("DvorTvBoost="),Boost);
 MID->SetScalarParameterValue(TEXT("Boost"),Boost);
 UStaticMeshComponent* Mesh=Found->GetStaticMeshComponent();
 if(Mesh->Mobility!=EComponentMobility::Movable)Mesh->SetMobility(EComponentMobility::Movable);
 Mesh->SetMaterial(0,MID);Mesh->SetCastShadow(false);
 Found->SetActorHiddenInGame(true);
 Sheet=Found;SetActorLocation(Found->GetActorLocation());
 // two sevens: "ours" in white play to the right, the guests in blue to the left
 const FVector2D Homes[7]={FVector2D(7.,34.),FVector2D(24.,17.),FVector2D(24.,51.),FVector2D(40.,34.),FVector2D(54.,13.),FVector2D(54.,55.),FVector2D(66.,34.)};
 for(int32 Team=0;Team<2;++Team)
 {
  Men[Team].Reset();
  for(int32 I=0;I<7;++I)
  {
   FMan Man;Man.Home=Team==0?Homes[I]:FVector2D(105.-Homes[I].X,68.-Homes[I].Y);Man.At=Man.Home;Man.Phase=float(I)*1.7f+float(Team)*.9f;
   Men[Team].Add(Man);
  }
 }
 Holder=1;Ball=Men[1][3].At;BallTo=Ball;KickIn=1.f;
 bReady=true;
 UE_LOG(LogTemp,Display,TEXT("DVOR_TV attached to %s at %s boost=%.1f"),*Found->GetActorNameOrLabel(),*Found->GetActorLocation().ToCompactString(),Boost);
 return true;
}

void ADvorTvSet::SetOn(bool bInOn)
{
 if(!bReady)return;
 bOn=bInOn;
 if(bOn)Warm=0.f;
 if(AStaticMeshActor* S=Sheet.Get())S->SetActorHiddenInGame(!bOn);
 if(bOn&&RT)RT->UpdateResource();
}

void ADvorTvSet::Play(float Dt)
{
 // the ball: flies to where it was sent, then somebody takes it and sends it on
 const FVector2D Path=BallTo-Ball;
 const float Left=float(Path.Size());
 if(Left>.4f){const float Step=FMath::Min(Left,float(BallVel.Size())*Dt);Ball+=Path/double(Left)*double(Step);}
 else
 {
  KickIn-=Dt;
  if(KickIn<=0.f)
  {
   // whoever is nearest plays it: usually the side that has it
   int32 Team=Holder,Who=3;double Best=1e9;
   for(int32 T=0;T<2;++T)for(int32 I=1;I<Men[T].Num();++I)
   {
    const double D=FVector2D::Distance(Men[T][I].At,Ball)*(T==Holder?1.:1.6);
    if(D<Best){Best=D;Team=T;Who=I;}
   }
   Holder=Team;
   const float Goal=Team==0?105.f:0.f;
   const bool Shot=FMath::Abs(float(Ball.X)-Goal)<24.f&&FMath::FRand()<.5f;
   if(Shot)
   {
    BallTo=FVector2D(double(Goal),34.+double(FMath::FRandRange(-5.5f,5.5f)));BallVel=FVector2D(27.,0.);
    // the guests score now and then; ours never do
    if(Team==1&&FMath::FRand()<.32f&&Score[1]<5){++Score[1];++Goals;Replay=2.4f;}
   }
   else
   {
    int32 To=FMath::RandRange(1,Men[Team].Num()-1);if(To==Who)To=1+(To%(Men[Team].Num()-1));
    const FVector2D Lead(Team==0?6.:-6.,double(FMath::FRandRange(-4.f,4.f)));
    BallTo=Men[Team][To].At+Lead;BallVel=FVector2D(double(FMath::FRandRange(15.f,23.f)),0.);
   }
   BallTo.X=FMath::Clamp(BallTo.X,1.,104.);BallTo.Y=FMath::Clamp(BallTo.Y,2.,66.);
   KickIn=FMath::FRandRange(.5f,1.5f);
  }
 }
 if(float(Ball.X)<1.5f||float(Ball.X)>103.5f){Ball=FVector2D(52.5,34.);BallTo=Ball;Holder=float(Ball.X)<50.f?0:1;KickIn=1.6f;}
 // the players: their places shift with the ball, the nearest of each side goes for it
 for(int32 T=0;T<2;++T)
 {
  int32 Chaser=1;double Best=1e9;
  for(int32 I=1;I<Men[T].Num();++I){const double D=FVector2D::Distance(Men[T][I].At,Ball);if(D<Best){Best=D;Chaser=I;}}
  for(int32 I=0;I<Men[T].Num();++I)
  {
   FMan& Man=Men[T][I];
   FVector2D Want=Man.Home+(Ball-FVector2D(52.5,34.))*(I==0?.06:.42)+FVector2D(double(FMath::Sin(Clock*.7f+Man.Phase))*2.5,double(FMath::Cos(Clock*.5f+Man.Phase*1.3f))*2.);
   if(I==Chaser)Want=Ball+FVector2D(T==0?-1.:1.,0.);
   const FVector2D Go=Want-Man.At;const double Far=Go.Size();
   const double Speed=I==Chaser?7.2:4.6;
   if(Far>.05)Man.At+=Go/Far*FMath::Min(Far,Speed*double(Dt));
  }
 }
 CamX=FMath::FInterpTo(CamX,FMath::Clamp(float(Ball.X),22.f,83.f),Dt,1.6f);
 Minute+=Dt/60.f;
 Replay=FMath::Max(0.f,Replay-Dt);
}

void ADvorTvSet::Tick(float Dt)
{
 Super::Tick(Dt);
 if(!bReady||!bOn){GlowNow=FLinearColor::Black;return;}
 Clock+=Dt;OnSeconds+=Dt;
 Warm=FMath::Min(1.f,Warm+Dt/.75f);
 Play(Dt);
 const float Flick=.9f+.1f*FMath::Sin(Clock*23.f)*FMath::Sin(Clock*7.1f);
 GlowNow=FLinearColor(.5f,.82f,.56f)*(TvSm(Warm)*Flick);
 DrawAcc+=Dt;
 if(DrawAcc>=1.f/25.f&&RT){DrawAcc=0.f;RT->UpdateResource();}
}

void ADvorTvSet::Rect(UCanvas* C,float X,float Y,float W,float H,const FLinearColor& Col) const
{
 FCanvasTileItem Tile(FVector2D(X,Y),FVector2D(W,H),Col);
 Tile.BlendMode=Col.A<.999f?SE_BLEND_Translucent:SE_BLEND_Opaque;C->DrawItem(Tile);
}

void ADvorTvSet::Line(UCanvas* C,float X0,float Y0,float X1,float Y1,const FLinearColor& Col,float Thick) const
{
 FCanvasLineItem Item(FVector2D(X0,Y0),FVector2D(X1,Y1));Item.SetColor(Col);Item.LineThickness=Thick;Item.BlendMode=SE_BLEND_Translucent;C->DrawItem(Item);
}

void ADvorTvSet::Words(UCanvas* C,const FString& S,float X,float Y,float Scale,const FLinearColor& Col) const
{
 FCanvasTextItem Shade(FVector2D(X+1.f,Y+1.f),FText::FromString(S),Font,FLinearColor(0.f,0.f,0.f,.8f));Shade.Scale=FVector2D(Scale,Scale);Shade.BlendMode=SE_BLEND_Translucent;C->DrawItem(Shade);
 FCanvasTextItem Item(FVector2D(X,Y),FText::FromString(S),Font,Col);Item.Scale=FVector2D(Scale,Scale);Item.BlendMode=SE_BLEND_Translucent;C->DrawItem(Item);
}

void ADvorTvSet::OnDraw(UCanvas* C,int32 W,int32 H)
{
 if(!C||!Font)return;
 ++Draws;
 const FLinearColor White(.92f,.93f,.9f,1.f);
 // ---- the stand behind the far line: a dark mass of people, boards along the grass
 Rect(C,0.f,0.f,TvW,152.f,FLinearColor(.03f,.035f,.05f,1.f));
 const int32 Shift=int32(CamX*9.f);
 for(int32 I=0;I<420;++I)
 {
  const float Hx=TvHash(I*7+1),Hy=TvHash(I*13+5),Hc=TvHash(I*29+11);
  const float X=FMath::Fmod((Hx*.5f+.5f)*900.f-float(Shift)*.6f+9000.f,TvW+40.f)-20.f,Y=8.f+(Hy*.5f+.5f)*122.f;
  const float Lit=.12f+.1f*(Hc*.5f+.5f)+(TvHash(I+int32(Clock*3.f)*31)>.93f?.25f:0.f);
  Rect(C,X,Y,3.f,3.f,FLinearColor(Lit*(.8f+.4f*Hc),Lit*.85f,Lit*(.9f-.3f*Hc),1.f));
 }
 for(int32 I=-1;I<9;++I)
 {
  const float X=float(I)*72.f-FMath::Fmod(CamX*TvPix(68.f),72.f);
  const int32 K=(I+int32(CamX*TvPix(68.f)/72.f))&3;
  const FLinearColor Board=K==0?FLinearColor(.65f,.08f,.08f,1.f):(K==1?FLinearColor(.85f,.8f,.15f,1.f):(K==2?FLinearColor(.1f,.25f,.6f,1.f):FLinearColor(.8f,.82f,.8f,1.f)));
  Rect(C,X,138.f,70.f,13.f,Board);
  Rect(C,X+10.f,143.f,50.f,3.f,FLinearColor(0.f,0.f,0.f,.45f));
 }
 // ---- the grass in mown stripes
 const float Near=TvAt(0.f,0.f,CamX).Y,FarY=TvAt(0.f,68.f,CamX).Y;
 Rect(C,0.f,FarY,TvW,TvH-FarY,FLinearColor(.045f,.2f,.06f,1.f));
 for(int32 Band=0;Band<20;Band+=2)
 {
  const float X0=float(Band)*5.25f,X1=X0+5.25f;
  const FVector2D A=TvAt(X0,68.f,CamX),B=TvAt(X1,68.f,CamX),Cn=TvAt(X1,-6.f,CamX),D=TvAt(X0,-6.f,CamX);
  if(FMath::Max(B.X,Cn.X)<0.f||FMath::Min(A.X,D.X)>TvW)continue;
  FCanvasTriangleItem T1(A,B,Cn,GWhiteTexture);T1.SetColor(FLinearColor(.07f,.27f,.085f,1.f));C->DrawItem(T1);
  FCanvasTriangleItem T2(A,Cn,D,GWhiteTexture);T2.SetColor(FLinearColor(.07f,.27f,.085f,1.f));C->DrawItem(T2);
 }
 // ---- the markings
 auto Mark=[&](float X0,float Y0,float X1,float Y1){const FVector2D A=TvAt(X0,Y0,CamX),B=TvAt(X1,Y1,CamX);Line(C,float(A.X),float(A.Y),float(B.X),float(B.Y),FLinearColor(.86f,.9f,.86f,.9f),1.6f);};
 Mark(0.f,68.f,105.f,68.f);Mark(0.f,0.f,105.f,0.f);Mark(0.f,0.f,0.f,68.f);Mark(105.f,0.f,105.f,68.f);Mark(52.5f,0.f,52.5f,68.f);
 for(int32 I=0;I<24;++I)
 {
  const float A0=2.f*PI*float(I)/24.f,A1=2.f*PI*float(I+1)/24.f;
  Mark(52.5f+9.15f*FMath::Cos(A0),34.f+9.15f*FMath::Sin(A0),52.5f+9.15f*FMath::Cos(A1),34.f+9.15f*FMath::Sin(A1));
 }
 for(int32 Side=0;Side<2;++Side)
 {
  const float G=Side==0?0.f:105.f,In=Side==0?1.f:-1.f;
  Mark(G,13.84f,G+In*16.5f,13.84f);Mark(G+In*16.5f,13.84f,G+In*16.5f,54.16f);Mark(G,54.16f,G+In*16.5f,54.16f);
  Mark(G,24.84f,G+In*5.5f,24.84f);Mark(G+In*5.5f,24.84f,G+In*5.5f,43.16f);Mark(G,43.16f,G+In*5.5f,43.16f);
  // the goal: two posts and the bar
  const FVector2D P0=TvAt(G,30.34f,CamX),P1=TvAt(G,37.66f,CamX),Q0=TvAt(G,30.34f,CamX,2.44f),Q1=TvAt(G,37.66f,CamX,2.44f);
  Line(C,float(P0.X),float(P0.Y),float(Q0.X),float(Q0.Y),White,2.f);Line(C,float(P1.X),float(P1.Y),float(Q1.X),float(Q1.Y),White,2.f);Line(C,float(Q0.X),float(Q0.Y),float(Q1.X),float(Q1.Y),White,2.f);
 }
 // ---- the players, far ones first
 struct FDrawn { float Depth;int32 Team,Index; };
 TArray<FDrawn> Order;
 for(int32 T=0;T<2;++T)for(int32 I=0;I<Men[T].Num();++I)Order.Add({float(Men[T][I].At.Y),T,I});
 Order.Sort([](const FDrawn& A,const FDrawn& B){return A.Depth>B.Depth;});
 for(const FDrawn& It:Order)
 {
  const FMan& Man=Men[It.Team][It.Index];
  const FVector2D Foot=TvAt(float(Man.At.X),float(Man.At.Y),CamX);
  if(Foot.X<-12.f||Foot.X>TvW+12.f)continue;
  const float M=TvPix(float(Man.At.Y)),Tall=1.8f*M,Wide=FMath::Max(2.5f,.62f*M);
  const float Stride=FMath::Sin(Clock*11.f+Man.Phase)*Wide*.45f;
  Rect(C,float(Foot.X)-Wide*.9f,float(Foot.Y)-1.f,Wide*1.8f,2.f,FLinearColor(0.f,0.f,0.f,.35f));
  const FLinearColor Shirt=It.Index==0?FLinearColor(.85f,.75f,.1f,1.f):(It.Team==0?FLinearColor(.9f,.9f,.88f,1.f):FLinearColor(.1f,.22f,.72f,1.f));
  const FLinearColor Shorts=It.Team==0?FLinearColor(.5f,.06f,.06f,1.f):FLinearColor(.06f,.07f,.2f,1.f);
  Rect(C,float(Foot.X)-Wide*.32f+Stride,float(Foot.Y)-Tall*.42f,Wide*.3f,Tall*.42f,FLinearColor(.75f,.6f,.5f,1.f));
  Rect(C,float(Foot.X)+Wide*.02f-Stride,float(Foot.Y)-Tall*.42f,Wide*.3f,Tall*.42f,FLinearColor(.75f,.6f,.5f,1.f));
  Rect(C,float(Foot.X)-Wide*.5f,float(Foot.Y)-Tall*.58f,Wide,Tall*.2f,Shorts);
  Rect(C,float(Foot.X)-Wide*.5f,float(Foot.Y)-Tall*.9f,Wide,Tall*.34f,Shirt);
  Rect(C,float(Foot.X)-Wide*.28f,float(Foot.Y)-Tall*1.02f,Wide*.56f,Tall*.14f,FLinearColor(.78f,.62f,.5f,1.f));
 }
 // ---- the ball: it rises a little in flight
 {
  const float Fly=float(FVector2D::Distance(Ball,BallTo));
  const float Up=FMath::Min(1.6f,Fly*.06f)*FMath::Abs(FMath::Sin(Clock*5.f));
  const FVector2D Shade=TvAt(float(Ball.X),float(Ball.Y),CamX),At=TvAt(float(Ball.X),float(Ball.Y),CamX,Up+.15f);
  const float R=FMath::Max(2.f,.24f*TvPix(float(Ball.Y)));
  Rect(C,float(Shade.X)-R,float(Shade.Y)-1.f,R*2.f,2.f,FLinearColor(0.f,0.f,0.f,.4f));
  Rect(C,float(At.X)-R,float(At.Y)-R*2.f,R*2.f,R*2.f,White);
 }
 // ---- what the channel puts over the picture
 Rect(C,14.f,12.f,206.f,25.f,FLinearColor(.02f,.03f,.08f,.82f));
 Rect(C,14.f,12.f,4.f,25.f,FLinearColor(.85f,.12f,.1f,1.f));
 Words(C,FString::Printf(TEXT("НАШИ  %d : %d  ГОСТИ"),Score[0],Score[1]),24.f,15.f,1.15f,White);
 Rect(C,226.f,12.f,46.f,25.f,FLinearColor(.75f,.74f,.7f,.9f));
 Words(C,FString::Printf(TEXT("%d'"),FMath::Min(90,int32(Minute))),236.f,15.f,1.15f,FLinearColor(.05f,.05f,.08f,1.f));
 if(FMath::Fmod(Clock,1.4f)<1.f)Rect(C,TvW-104.f,19.f,9.f,9.f,FLinearColor(.9f,.1f,.08f,1.f));
 Words(C,TEXT("ЭФИР"),TvW-90.f,14.f,1.05f,White);
 if(Replay>0.f)
 {
  const float A=FMath::Min(1.f,Replay/.3f);
  Rect(C,TvW*.5f-96.f,TvH-66.f,192.f,34.f,FLinearColor(.75f,.1f,.08f,.85f*A));
  Words(C,TEXT("ГОЛ!  ГОСТИ"),TvW*.5f-70.f,TvH-60.f,1.5f,FLinearColor(1.f,1.f,1.f,A));
 }
 // ---- the tube: lines, a slow dark bar, and the picture opening from a bright line when it is switched on
 for(int32 Y=0;Y<int32(TvH);Y+=3)Rect(C,0.f,float(Y),TvW,1.f,FLinearColor(0.f,0.f,0.f,.22f));
 const float Bar=FMath::Fmod(Clock*46.f,TvH+90.f)-90.f;
 Rect(C,0.f,Bar,TvW,90.f,FLinearColor(0.f,0.f,0.f,.07f));
 if(Warm<1.f)
 {
  const float Open=TvSm(FMath::Clamp((Warm-.15f)/.6f,0.f,1.f)),Half=TvH*.5f*Open;
  Rect(C,0.f,0.f,TvW,TvH*.5f-Half,FLinearColor::Black);Rect(C,0.f,TvH*.5f+Half,TvW,TvH*.5f-Half,FLinearColor::Black);
  Rect(C,0.f,TvH*.5f-FMath::Max(1.5f,Half),TvW,FMath::Max(3.f,Half*2.f),FLinearColor(1.f,1.f,1.f,(1.f-Open)*.9f));
 }
}
