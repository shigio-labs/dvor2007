#include "DvorHUD.h"
#include "EngineUtils.h"
#include "DvorEnemy.h"
#include "DvorHands.h"
#include "DvorCharacter.h"
#include "DvorShop.h"
#include "DvorPrologue.h"
#include "DvorMeleeKit.h"
#include "DvorScreenFilter.h"
#include "Engine/Texture2D.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"

#include "CanvasItem.h"
#include "CanvasTypes.h"

namespace
{
 // Irregular filled blob made of triangles (Canvas has no alpha for the blood decal masks, so draw geometry instead).
 void DvorBlob(UCanvas* C,const FVector2D& Ctr,float R,FRandomStream& Rs,const FLinearColor& Col,float Rough=1.f,float Stretch=1.f)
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
 void DvorHeart(UCanvas* C,const FVector2D& Ctr,float S,const FLinearColor& Col)
 {
  if(S<1.f||Col.A<=.003f)return;
  const int32 N=22;TArray<FCanvasUVTri> Tris;Tris.Reserve(N);
  auto Pt=[&](float A){const float Sn=FMath::Sin(A);return Ctr+FVector2D(16.f*Sn*Sn*Sn,-(13.f*FMath::Cos(A)-5.f*FMath::Cos(2*A)-2.f*FMath::Cos(3*A)-FMath::Cos(4*A)))*(S/16.f);};
  FVector2D Prev=Pt(0.f);
  for(int32 I=1;I<=N;++I){const FVector2D P=Pt(2.f*PI*I/N);FCanvasUVTri T;T.V0_Pos=Ctr;T.V1_Pos=Prev;T.V2_Pos=P;T.V0_Color=T.V1_Color=T.V2_Color=Col;Tris.Add(T);Prev=P;}
  FCanvasTriangleItem Item(Tris,GWhiteTexture);Item.BlendMode=SE_BLEND_Translucent;C->DrawItem(Item);
 }
 void DvorDrawSplat(UCanvas* C,const FVector2D& Pos01,float Size01,int32 Seed,float Age,float Strength)
 {
  const float H=C->ClipY,W=C->ClipX;
  // Pops in over 60 ms, holds, then dries/fades from 1.6 s.
  const float In=FMath::Clamp(Age/.06f,0.f,1.f),Out=1.f-FMath::Clamp((Age-1.6f)/2.4f,0.f,1.f);
  const float A=FMath::Clamp(Strength,0.f,1.f)*In*Out;if(A<=.005f)return;
  FRandomStream Rs(Seed);
  const FVector2D Ctr(Pos01.X*W,Pos01.Y*H);const float R=Size01*H*(.85f+.15f*In);
  const FLinearColor Dark(.16f,.004f,.004f,.55f*A),Main(.38f,.012f,.01f,.80f*A),Wet(.55f,.05f,.04f,.35f*A);
  DvorBlob(C,Ctr,R*1.07f,Rs,Dark,1.15f);
  DvorBlob(C,Ctr,R,Rs,Main,1.f);
  DvorBlob(C,Ctr+FVector2D(-R*.18f,-R*.2f),R*.42f,Rs,Wet,.6f);
  // Spray around the main mark.
  const int32 Drops=Rs.RandRange(9,16);
  for(int32 I=0;I<Drops;++I)
  {
   const float Ang=Rs.FRandRange(0.f,6.28f),Dist=R*Rs.FRandRange(1.05f,2.3f),Dr=R*Rs.FRandRange(.025f,.11f)*(1.25f-Dist/(R*2.6f));
   DvorBlob(C,Ctr+FVector2D(FMath::Cos(Ang),FMath::Sin(Ang))*Dist,Dr,Rs,Main,.5f,Rs.FRandRange(.7f,1.3f));
  }
  // Runs: thin drips sliding down while it is fresh.
  const int32 Runs=Rs.RandRange(1,3);
  for(int32 I=0;I<Runs;++I)
  {
   const float X=Ctr.X+R*Rs.FRandRange(-.6f,.6f),Len=R*Rs.FRandRange(.5f,1.6f)*FMath::Clamp(Age/1.8f,0.f,1.f),Wd=R*Rs.FRandRange(.05f,.09f);
   if(Len<2.f)continue;
   const float Y0=Ctr.Y+R*.55f;
   TArray<FCanvasUVTri> Tris;FCanvasUVTri T;T.V0_Color=T.V1_Color=T.V2_Color=Main;
   T.V0_Pos=FVector2D(X-Wd,Y0);T.V1_Pos=FVector2D(X+Wd,Y0);T.V2_Pos=FVector2D(X+Wd*.6f,Y0+Len);Tris.Add(T);
   T.V0_Pos=FVector2D(X-Wd,Y0);T.V1_Pos=FVector2D(X+Wd*.6f,Y0+Len);T.V2_Pos=FVector2D(X-Wd*.6f,Y0+Len);Tris.Add(T);
   FCanvasTriangleItem Item(Tris,GWhiteTexture);Item.BlendMode=SE_BLEND_Translucent;C->DrawItem(Item);
   DvorBlob(C,FVector2D(X,Y0+Len),Wd*1.5f,Rs,Main,.3f);
  }
 }
}


static void DrawCentered(AHUD* H, UCanvas* C, const FString& S, float Y, float Scale, const FLinearColor& Col)
{
	if (S.IsEmpty() || !GEngine) return;
	UFont* F = GEngine->GetMediumFont();
	float W = 0, Hh = 0;
	H->GetTextSize(S, W, Hh, F, Scale);
	const float X = (C->ClipX - W) * 0.5f;
	H->DrawText(S, FLinearColor(0, 0, 0, 0.75f), X + 2, Y + 2, F, Scale);
	H->DrawText(S, Col, X, Y, F, Scale);
}

void ADvorHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas) return;
	ADvorCharacter* P = Cast<ADvorCharacter>(GetOwningPawn());
	if (!P) return;
	const auto* Story=P->Prologue.Get();
	const bool Peace=Story&&Story->Enabled;
	if(Peace&&Story->Black>=.999f){
  DrawRect(FLinearColor::Black,0,0,Canvas->ClipX,Canvas->ClipY);
  const float U=FMath::Clamp(Canvas->ClipY/900.f,.8f,1.6f);
  if(!Story->Title.IsEmpty()){
   DrawCentered(this,Canvas,Story->Title,Canvas->ClipY*.43f,2.1f*U,FLinearColor(.86f,.82f,.74f));
   if(!Story->SubTitle.IsEmpty())DrawCentered(this,Canvas,Story->SubTitle,Canvas->ClipY*.51f,1.15f*U,FLinearColor(.6f,.6f,.57f));
  }
  else if(Story->bEnded){DrawCentered(this,Canvas,TEXT("ДВОР 2007"),Canvas->ClipY*.43f,2.4f,FLinearColor(.82f,.79f,.71f));DrawCentered(this,Canvas,TEXT("Конец пролога"),Canvas->ClipY*.50f,1.45f,FLinearColor(.58f,.58f,.55f));}
  if(Story->LoadingIcon>0){
   const int32 N=int32(GetWorld()->GetRealTimeSeconds()*3.f)%4;FString S=TEXT("загрузка");for(int32 I=0;I<N;++I)S+=TEXT(".");
   DrawText(S,FLinearColor(.55f,.55f,.52f,.9f),Canvas->ClipX-230*U,Canvas->ClipY-70*U,GEngine->GetMediumFont(),1.2f*U);
  }
  return;
 }
 if(Peace&&!Story->Objective.IsEmpty()){
  const float Z=FMath::Clamp(Canvas->ClipY/900.f,.8f,1.25f);
  float W,H;GetTextSize(Story->Objective,W,H,GEngine->GetMediumFont(),Z*1.3f);
  DrawRect(FLinearColor(.025f,.028f,.026f,.77f),26,28,W+30,H+24);
  DrawRect(FLinearColor(.65f,.52f,.32f,.95f),26,28,3,H+24);
  DrawText(Story->Objective,FLinearColor(.88f,.86f,.80f),41,40,GEngine->GetMediumFont(),Z*1.3f);
 }
	if(auto* Shop=P->Shopping.Get())if(Shop->bInside||Shop->Basket.Num()||Shop->ReceiptTime>0){
  const float X=Canvas->ClipX-335;
  DrawRect(FLinearColor(.015f,.018f,.014f,.82f),X-12,22,323,86);
  DrawText(TEXT("СИКСЕНОВОЧКА"),FLinearColor(.88f,.78f,.58f),X,29,GEngine->GetMediumFont(),.9f);
  DrawText(TEXT("Кошелёк: ")+UDvorShoppingComponent::Price(Shop->Wallet),FLinearColor(.9f,.9f,.85f),X,54,GEngine->GetSmallFont(),1.f);
  DrawText(FString::Printf(TEXT("Корзина: %d  •  %s"),Shop->Basket.Num(),*UDvorShoppingComponent::Price(Shop->Total())),FLinearColor(.9f,.9f,.85f),X,75,GEngine->GetSmallFont(),1.f);
  if(Shop->Basket.Num())DrawText(Shop->bCheckout?TEXT("Идёт оплата. Отойти от кассы — отмена."):TEXT("X — вернуть последний товар"),FLinearColor(.82f,.8f,.7f),X,113,GEngine->GetSmallFont(),.9f);
  else if(Shop->Receipts>0&&!Peace)DrawText(TEXT("B — пиво  ·  H — перекусить при ранении"),FLinearColor(.82f,.8f,.7f),X,113,GEngine->GetSmallFont(),.9f);
  if(Shop->ReceiptTime>0)DrawCentered(this,Canvas,Shop->LastReceipt,Canvas->ClipY*.76f,.9f,FLinearColor(.87f,.88f,.75f));
 }
	const float S = FMath::Max(1.f, Canvas->ClipY / 1080.f) * 1.1f;
	if (!P->IsLying() && !P->IsInCar() && !(Story&&(Story->LookLocked()||Story->CaptiveView())))
	{
		const float cx = Canvas->ClipX * 0.5f, cy = Canvas->ClipY * 0.5f;
		if(P->bWeaponEquipped&&P->bHasWeapon&&!(P->MeleeKit&&P->MeleeKit->IsArmed()))
		{
			// Stage 35: four ticks that open with the spread; they fade out when the rifle is at the eye
			const float A=.75f*(1.f-P->AdsW);
			if(A>.02f)
			{
				const float Gap=5.f+P->CurrentSpreadDeg()*(Canvas->ClipX/90.f)*.9f,Len=7.f;
				const FLinearColor C(1,1,1,A);
				DrawRect(C,cx-Gap-Len,cy-1,Len,2);DrawRect(C,cx+Gap,cy-1,Len,2);DrawRect(C,cx-1,cy-Gap-Len,2,Len);DrawRect(C,cx-1,cy+Gap,2,Len);
			}
			DrawRect(FLinearColor(1,1,1,.35f+.4f*P->AdsW),cx-1,cy-1,2,2);
		}
		else DrawRect(FLinearColor(1, 1, 1, 0.55f), cx - 2, cy - 2, 4, 4);
		if(P->KillMarkerTime>0){const float A=FMath::Min(1.f,P->KillMarkerTime/.25f),G=10.f+8.f*(1.f-A);const FLinearColor C(1.f,.18f,.12f,A);for(int I=-1;I<=1;I+=2)for(int J=-1;J<=1;J+=2)DrawLine(cx+I*G,cy+J*G,cx+I*(G+12),cy+J*(G+12),C,3.f);}
		if(P->HeadMarkerTime>0){const FLinearColor C(1.f,.25f,.2f,P->HeadMarkerTime/.25f);for(int I=-1;I<=1;I+=2)for(int J=-1;J<=1;J+=2)DrawLine(cx+I*7,cy+J*7,cx+I*15,cy+J*15,C,2.2f);}
  if(P->HitMarkerTime>0){const FLinearColor C(.85f,.72f,.52f,P->HitMarkerTime/.15f);for(int I=-1;I<=1;I+=2)for(int J=-1;J<=1;J+=2)DrawLine(cx+I*6,cy+J*6,cx+I*11,cy+J*11,C,1.4f);}
	}
	DrawCentered(this, Canvas, P->GetPromptString(), Canvas->ClipY * 0.58f, S, FLinearColor(0.95f, 0.93f, 0.86f, 1.f));
	if(!(Peace&&Story->HasDialogue()))DrawCentered(this, Canvas, P->GetHintString(), Canvas->ClipY * 0.86f, S * 0.85f, FLinearColor(0.85f, 0.85f, 0.82f, 0.9f));
	const bool CombatHud=!(Story&&Story->Peaceful());
	if(!P->IsLying()&&CombatHud) {
        // Stage 35: edge glow - pink when «Гармония» is winning (or just went up), orange in the beer rage, grey in a hangover.
        {
            const float Tm=GetWorld()?GetWorld()->GetTimeSeconds():0.f;
            const float G=FMath::Clamp((P->Garmonia-45.f)/55.f,0.f,1.f)*(.75f+.25f*FMath::Sin(Tm*3.1f))+.6f*P->GarmoniaFlash;
            const float R=P->RageT>0.f?(.55f+.2f*FMath::Sin(Tm*9.f))*FMath::Min(1.f,P->RageT):0.f;
            const float Hg=P->HangoverT>0.f?.45f*FMath::Min(1.f,P->HangoverT/2.f):0.f;
            auto Edge=[&](const FLinearColor& C,float A){
                if(A<=.01f)return;
                const float W=Canvas->ClipX,H=Canvas->ClipY;
                for(int32 I=0;I<7;++I){const float T=H*.022f*(7-I),Al=A*.11f*(I+1)/7.f;FLinearColor K=C;K.A=Al;
                    DrawRect(K,0,0,W,T);DrawRect(K,0,H-T,W,T);DrawRect(K,0,T,T*1.3f,H-2*T);DrawRect(K,W-T*1.3f,T,T*1.3f,H-2*T);}
            };
            Edge(FLinearColor(1.f,.32f,.72f,1),G);Edge(FLinearColor(1.f,.42f,.08f,1),R);Edge(FLinearColor(.25f,.27f,.25f,1),Hg);
        }
        if(P->KawaiiW>.02f)
        {
            // Stage 35 «НЯ!»: hearts over every furry that takes the hero for one of their own, a banner with the time left
            const float Tm=GetWorld()?GetWorld()->GetTimeSeconds():0.f;
            for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
            {
                if(!It->IsKawaiiFriend())continue;
                const FVector Head=It->GetActorLocation()+FVector(0,0,118.f+6.f*FMath::Sin(Tm*3.f+It->GetUniqueID()%7));
                const FVector Scr=Canvas->Project(Head);
                if(Scr.Z<=0.f)continue;
                const float D=FVector::Dist(Head,P->GetActorLocation());
                const float Sz=FMath::Clamp(2600.f/FMath::Max(D,120.f),5.f,22.f)*(1.f+.12f*FMath::Sin(Tm*6.f+It->GetUniqueID()%5));
                DvorHeart(Canvas,FVector2D(Scr.X,Scr.Y),Sz,FLinearColor(1.f,.32f,.62f,.92f*P->KawaiiW));
                DvorHeart(Canvas,FVector2D(Scr.X-Sz*.28f,Scr.Y-Sz*.3f),Sz*.28f,FLinearColor(1.f,.86f,.93f,.8f*P->KawaiiW));
            }
            const float Cx=Canvas->ClipX*.5f,Y=Canvas->ClipY*.085f;
            const FString Banner=P->KawaiiT>0.f?FString::Printf(TEXT("НЯ!   мир  ·  дружба  ·  гармония   %d с"),FMath::CeilToInt(P->KawaiiT)):FString(TEXT("…отпускает"));
            DrawCentered(this,Canvas,Banner,Y,S*1.1f,FLinearColor(1.f,.95f,.98f,P->KawaiiW));
            for(int32 Side=-1;Side<=1;Side+=2)DvorHeart(Canvas,FVector2D(Cx+Side*(Canvas->ClipX*.2f+8.f*FMath::Sin(Tm*2.f)),Y+14.f),13.f+2.f*FMath::Sin(Tm*5.f),FLinearColor(1.f,.36f,.64f,P->KawaiiW));
        }
        DrawRect(FLinearColor(0,0,0,.55f),24,Canvas->ClipY-126,184,55);
        // «Гармония»: fills left to right; the frame blinks when it goes up
        DrawRect(FLinearColor(.16f,.05f,.12f,1),28,Canvas->ClipY-121,176,9);
        DrawRect(FLinearColor(.95f,.30f+.3f*P->GarmoniaFlash,.72f,1),28,Canvas->ClipY-121,176*P->Garmonia/100,9);
        if(P->Garmonia>0.5f)DrawText(FString::Printf(TEXT("ГАРМОНИЯ %d%%"),FMath::RoundToInt(P->Garmonia)),FLinearColor(1.f,.72f,.9f,.95f),216,Canvas->ClipY-125,GEngine->GetSmallFont(),.85f);
        DrawRect(FLinearColor(.55f,.12f,.09f,1),28,Canvas->ClipY-105,176*P->CombatHealth/100,12);
        DrawRect(FLinearColor(.58f,.49f,.28f,1),28,Canvas->ClipY-86,176*P->CombatStamina/100,7);
        if(P->Hands&&!P->IsInCar())
        {
            // beer: three brand slots (В / 9 / Ш), the selected one framed; V switches, B drinks
            const float X0=216,Y0=Canvas->ClipY-108;
            static const FLinearColor Col[3]={FLinearColor(.25f,.62f,.3f,1),FLinearColor(.78f,.16f,.12f,1),FLinearColor(1.f,.42f,.72f,1)};
            for(int32 I=0;I<3;++I)
            {
                const float X=X0+I*46;const int32 N=P->Hands->Beer[I];const bool Sel=P->Hands->SelBeer==I&&N>0;
                DrawRect(FLinearColor(0,0,0,.55f),X,Y0,42,26);
                if(Sel){DrawRect(FLinearColor(.95f,.92f,.8f,.9f),X,Y0,42,2);DrawRect(FLinearColor(.95f,.92f,.8f,.9f),X,Y0+24,42,2);}
                FLinearColor C=Col[I];if(N<=0)C=FLinearColor(.3f,.3f,.3f,.7f);
                DrawRect(C,X+4,Y0+5,8,16);
                DrawText(FString::Printf(TEXT("%s ×%d"),UDvorHandsComponent::BeerShort(I),N),N>0?FLinearColor(.95f,.92f,.84f,1):FLinearColor(.5f,.5f,.5f,.8f),X+15,Y0+5,GEngine->GetSmallFont(),.9f);
            }
            FString Vice;
            if(P->RageT>0.f)Vice=FString::Printf(TEXT("ПИВНОЙ УГАР  %d с"),FMath::CeilToInt(P->RageT));
            else if(P->HangoverT>0.f)Vice=FString::Printf(TEXT("ПОХМЕЛЬЕ  %d с"),FMath::CeilToInt(P->HangoverT));
            else if(P->BuzzT>0.f)Vice=FString::Printf(TEXT("хмель  %d с"),FMath::CeilToInt(P->BuzzT));
            if(!Vice.IsEmpty())DrawText(Vice,P->RageT>0.f?FLinearColor(1.f,.55f,.15f,1):FLinearColor(.85f,.8f,.6f,.95f),X0+142,Y0+5,GEngine->GetSmallFont(),.9f);
            else if(P->Hands->BeerTotal()>0)DrawText(TEXT("B — выпить  ·  V — сорт"),FLinearColor(.7f,.68f,.6f,.7f),X0+142,Y0+5,GEngine->GetSmallFont(),.85f);
        }
        const FString KitHint=P->MeleeKit?P->MeleeKit->HintLine():FString();
        if(!P->IsInCar()&&P->MeleeKit&&P->MeleeKit->IsArmed())DrawText(KitHint,FLinearColor(.8f,.78f,.7f,.85f),24,Canvas->ClipY-65,GEngine->GetSmallFont(),.9f);
        else if(!P->IsInCar())DrawText(P->HeldProp?TEXT("ЛКМ — удар предметом  |  ПКМ — бросить  |  F — отпустить"):(P->bWeaponEquipped?FString::Printf(TEXT("АКМ  %d / %d   |   R — перезарядка   |   ПКМ — целиться   |   Q — пинок   |   1 — кулаки"),P->Ammo,P->ReserveAmmo):TEXT("ЛКМ — удар  |  ПКМ — блок  |  R — сильный  |  Q — пинок  |  F — поднять  |  2 — оружие")),FLinearColor(.8f,.78f,.7f,.85f),24,Canvas->ClipY-65,GEngine->GetSmallFont(),.9f);
        if(P->CombatHealth<=0&&P->bFurryFail)
        {
            // the vaccine won: everything goes soft and pink for a moment
            DrawRect(FLinearColor(1.f,.45f,.78f,.55f),0,0,Canvas->ClipX,Canvas->ClipY);
            DrawCentered(this,Canvas,TEXT("Гармония победила."),Canvas->ClipY*.42f,S*1.25f,FLinearColor(1,1,1,1));
            DrawCentered(this,Canvas,TEXT("Ты теперь добрый, пушистый и счастливый. Почти."),Canvas->ClipY*.49f,S,FLinearColor(1,.95f,.98f,1));
        }
        else if(P->CombatHealth<=0)DrawCentered(this,Canvas,TEXT("Ты потерял сознание…"),Canvas->ClipY*.45f,S,FLinearColor(.7f,.12f,.08f,1));
    }
    const FString St = P->GetStatusString();
	if (!St.IsEmpty() && GEngine)
	{
		DrawText(St, FLinearColor(0, 0, 0, 0.7f), 26.f, Canvas->ClipY * 0.94f + 2.f, GEngine->GetMediumFont(), S * 0.7f);
		DrawText(St, FLinearColor(0.86f, 0.74f, 0.45f, 0.9f), 24.f, Canvas->ClipY * 0.94f, GEngine->GetMediumFont(), S * 0.7f);
	}
 if(Peace&&Story->HasDialogue()){
  const float Unit=FMath::Clamp(Canvas->ClipY/900.f,.8f,1.5f),Scale=Unit*1.8f;
  const float Width=FMath::Min(Canvas->ClipX*.78f,1120.f*Unit),X=(Canvas->ClipX-Width)*.5f;
  TArray<FString> Words,Lines;Story->Line.ParseIntoArray(Words,TEXT(" "),true);FString Row;
  for(const FString& Word:Words){FString Next=Row.IsEmpty()?Word:Row+TEXT(" ")+Word;float W,H;GetTextSize(Next,W,H,GEngine->GetMediumFont(),Scale);if(W>Width-52&&!Row.IsEmpty()){Lines.Add(Row);Row=Word;}else Row=Next;}
  if(!Row.IsEmpty())Lines.Add(Row);
  const float Height=(61+Lines.Num()*28)*Unit,Y=Canvas->ClipY-Height-38*Unit;
  const float Alpha=FMath::Min(1.f,Story->LineAge/.18f);
  DrawRect(FLinearColor(.015f,.018f,.019f,.90f*Alpha),X,Y,Width,Height);
  DrawRect(FLinearColor(.65f,.48f,.27f,.85f*Alpha),X,Y,3,Height);
  DrawText(Story->Speaker,FLinearColor(.91f,.74f,.46f,Alpha),X+24,Y+12*Unit,GEngine->GetMediumFont(),Scale*.78f);
  for(int32 I=0;I<Lines.Num();++I)DrawText(Lines[I],FLinearColor(.94f,.93f,.89f,Alpha),X+24,Y+(43+28*I)*Unit,GEngine->GetMediumFont(),Scale);
 }
 // Stage 30: finisher prompt, screen blood, captivity meter, flashes.
 if(auto* Kit=P->MeleeKit.Get()){
  const FString Fin=Kit->PromptLine();if(!Fin.IsEmpty())DrawCentered(this,Canvas,Fin,Canvas->ClipY*.62f,S*1.05f,FLinearColor(.95f,.35f,.25f,1.f));
  if(Kit->ScreenBlood>.01f)DrawRect(FLinearColor(.30f,0.f,0.f,FMath::Clamp(Kit->ScreenBlood,0.f,1.f)*.16f),0,0,Canvas->ClipX,Canvas->ClipY);
  for(const auto& Sp:Kit->Splats)DvorDrawSplat(Canvas,Sp.Pos,Sp.Size,Sp.Seed,Sp.Age,Sp.Strength);
 }
 if(Story&&Story->InCaptivity()){
  const float W=380,X=(Canvas->ClipX-W)*.5f,Y=Canvas->ClipY*.80f;
  if(!Story->StoryPrompt.IsEmpty()){
   DrawCentered(this,Canvas,Story->StoryPrompt,Y-34,S,FLinearColor(.95f,.93f,.86f,1));
   DrawRect(FLinearColor(0,0,0,.6f),X,Y,W,12);DrawRect(FLinearColor(.85f,.62f,.3f,.95f),X+2,Y+2,(W-4)*FMath::Clamp(Story->RockMeter,0.f,1.f),8);
   // Stage 34: which key to press now (the way the chair moves), brightest through the middle of the swing.
   const FLinearColor Off(.55f,.55f,.52f,.6f),On(1.f,.8f,.38f,1.f);
   auto Cue=[&](float D){return Story->RockCueDir==D?Off+(On-Off)*Story->RockCueGlow:Off;};
   DrawText(TEXT("←  A"),Cue(-1.f),X-118,Y-12,GEngine->GetMediumFont(),1.7f);
   DrawText(TEXT("D  →"),Cue(1.f),X+W+30,Y-12,GEngine->GetMediumFont(),1.7f);
   if(Story->RockPushFlash>.01f)DrawRect(FLinearColor(1.f,.78f,.35f,.45f*Story->RockPushFlash*(.3f+.7f*Story->RockPushQuality)),X-4,Y-4,W+8,20);
  }
  if(Story->DangerMeter>0){const float A=Story->DangerMeter*(.25f+.12f*FMath::Sin(GetWorld()->GetRealTimeSeconds()*7.f));
   DrawRect(FLinearColor(.5f,0,0,A),0,0,Canvas->ClipX,Canvas->ClipY*.07f);DrawRect(FLinearColor(.5f,0,0,A),0,Canvas->ClipY*.93f,Canvas->ClipX,Canvas->ClipY*.07f);}
 }
 if(Story&&Story->Black>0)DrawRect(FLinearColor(0,0,0,Story->Black),0,0,Canvas->ClipX,Canvas->ClipY);
 if(Story&&Story->Black>.05f&&Story->Black<.999f&&!Story->Title.IsEmpty()){
  const float U=FMath::Clamp(Canvas->ClipY/900.f,.8f,1.6f);
  DrawCentered(this,Canvas,Story->Title,Canvas->ClipY*.43f,2.1f*U,FLinearColor(.86f,.82f,.74f,Story->Black));
  if(!Story->SubTitle.IsEmpty())DrawCentered(this,Canvas,Story->SubTitle,Canvas->ClipY*.51f,1.15f*U,FLinearColor(.6f,.6f,.57f,Story->Black));
 }
 const float FlashA=FMath::Max(Story?Story->Flash:0.f,P->MeleeKit?P->MeleeKit->ScreenFlash:0.f);
 if(FlashA>.01f)DrawRect(FLinearColor(1,.97f,.92f,FMath::Min(1.f,FlashA)),0,0,Canvas->ClipX,Canvas->ClipY);
 // Stage 33: screen look overlays (camera phone date stamp, VHS on-screen display) and the look name after F7/F8.
 if(const UDvorScreenFilter* SF=P->ScreenFilter.Get()){
  const float U=FMath::Clamp(Canvas->ClipY/900.f,.8f,1.6f);UFont* Fnt=GEngine->GetMediumFont();float TW,TH;
  if(SF->GetMode()==UDvorScreenFilter::Phone){
   const int32 Tot=23*60+41+int32(SF->GetModeAge()/60.f);
   const FString Stamp=FString::Printf(TEXT("27.10.2007   %02d:%02d"),(Tot/60)%24,Tot%60);
   GetTextSize(Stamp,TW,TH,Fnt,1.35f*U);
   DrawText(Stamp,FLinearColor(.25f,.08f,0,.6f),Canvas->ClipX-TW-38*U+2,Canvas->ClipY-TH-30*U+2,Fnt,1.35f*U);
   DrawText(Stamp,FLinearColor(1.f,.62f,.14f,.95f),Canvas->ClipX-TW-38*U,Canvas->ClipY-TH-30*U,Fnt,1.35f*U);
  }
  else if(SF->GetMode()==UDvorScreenFilter::VHS){
   const float Age=SF->GetModeAge();
   if(Age<5.f)DrawText(TEXT("PLAY"),FLinearColor(.95f,.95f,.95f,.9f),46*U,104*U,Fnt,1.6f*U);   // under the objective panel
   const int32 Sec=12*60+47+int32(Age);
   const FString Cnt=FString::Printf(TEXT("SP   %d:%02d:%02d"),Sec/3600,(Sec/60)%60,Sec%60);
   GetTextSize(Cnt,TW,TH,Fnt,1.35f*U);
   DrawText(Cnt,FLinearColor(.95f,.95f,.95f,.85f),Canvas->ClipX-TW-46*U,Canvas->ClipY-TH-52*U,Fnt,1.35f*U);
  }
  const float LA=SF->GetLabelAge();
  if(LA<2.6f){
   const float A=FMath::Clamp((2.6f-LA)/.5f,0.f,1.f);
   const FString Lbl=FString::Printf(TEXT("Фильтр: %s   (F7 / F8)"),*SF->GetModeName());
   GetTextSize(Lbl,TW,TH,Fnt,1.3f*U);
   const float X=(Canvas->ClipX-TW)*.5f,Y=Canvas->ClipY*.09f;
   DrawRect(FLinearColor(.02f,.022f,.024f,.78f*A),X-18,Y-10,TW+36,TH+20);
   DrawText(Lbl,FLinearColor(.93f,.9f,.82f,A),X,Y,Fnt,1.3f*U);
  }
 }
}
