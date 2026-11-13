# Stage 35: HUD for «Гармония» and beer - a pink bar over the health, three brand slots, buzz / rage / hangover line,
# a pink edge when the vaccine is winning, an orange one in the rage, and the "fluffy" fail text.
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)
p = SRC + 'DvorHUD.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """        DrawRect(FLinearColor(0,0,0,.55f),24,Canvas->ClipY-110,184,39);
        DrawRect(FLinearColor(.55f,.12f,.09f,1),28,Canvas->ClipY-105,176*P->CombatHealth/100,12);
        DrawRect(FLinearColor(.58f,.49f,.28f,1),28,Canvas->ClipY-86,176*P->CombatStamina/100,7);""",
"""        // Stage 35: edge glow - pink when «Гармония» is winning (or just went up), orange in the beer rage, grey in a hangover.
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
            static const FLinearColor Col[3]={FLinearColor(.25f,.62f,.3f,1),FLinearColor(.78f,.16f,.12f,1),FLinearColor(.86f,.68f,.12f,1)};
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
        }""")
s = sub(s, """        if(P->CombatHealth<=0)DrawCentered(this,Canvas,TEXT("Ты потерял сознание…"),Canvas->ClipY*.45f,S,FLinearColor(.7f,.12f,.08f,1));""",
"""        if(P->CombatHealth<=0&&P->bFurryFail)
        {
            // the vaccine won: everything goes soft and pink for a moment
            DrawRect(FLinearColor(1.f,.45f,.78f,.55f),0,0,Canvas->ClipX,Canvas->ClipY);
            DrawCentered(this,Canvas,TEXT("Гармония победила."),Canvas->ClipY*.42f,S*1.25f,FLinearColor(1,1,1,1));
            DrawCentered(this,Canvas,TEXT("Ты теперь добрый, пушистый и счастливый. Почти."),Canvas->ClipY*.49f,S,FLinearColor(1,.95f,.98f,1));
        }
        else if(P->CombatHealth<=0)DrawCentered(this,Canvas,TEXT("Ты потерял сознание…"),Canvas->ClipY*.45f,S,FLinearColor(.7f,.12f,.08f,1));""")
if '#include "DvorHands.h"' not in s:
    i = s.index('#include "DvorHUD.h"\n') + len('#include "DvorHUD.h"\n')
    s = s[:i] + '#include "DvorHands.h"\n' + s[i:]
open(p, 'w', encoding='utf-8').write(s)

# autopilot: vice checks + test commands
p = SRC + 'DvorAutoPilot.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """		else if(K.StartsWith(TEXT("combat_"))){""", """		else if(K.StartsWith(TEXT("vice_"))){
   // stage 35: beer and «Гармония»
   float N=-1.f;auto* Hd=P->Hands.Get();
   if(K==TEXT("vice_garmonia"))N=P->Garmonia;else if(K==TEXT("vice_buzz"))N=P->BuzzT;else if(K==TEXT("vice_rage"))N=P->RageT;
   else if(K==TEXT("vice_hangover"))N=P->HangoverT;else if(K==TEXT("vice_beer"))N=Hd?Hd->BeerTotal():-1;
   else if(K==TEXT("vice_beer_brand"))N=Hd?Hd->Beer[FMath::Clamp(FCString::Atoi(*Arg),0,2)]:-1;else if(K==TEXT("vice_sel"))N=Hd?Hd->SelBeer:-1;
   else if(K==TEXT("vice_drunk"))N=Hd?Hd->BottlesDrunk:-1;else if(K==TEXT("vice_furry_fails"))N=P->FurryFails;else if(K==TEXT("vice_health"))N=P->CombatHealth;
   else if(K==TEXT("vice_head_tilt"))N=Hd?Hd->HeadTilt:-1;
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f"),*K,N,X.A,X.B);
  }
		else if(K.StartsWith(TEXT("combat_"))){""")
open(p, 'w', encoding='utf-8').write(s)

# test console commands: give beer, set Гармония
p = SRC + 'DvorGore.cpp'; s = open(p, encoding='utf-8').read()
s += """
static FAutoConsoleCommandWithWorldAndArgs GViceBeer(TEXT("dvor.beer"), TEXT("dvor.beer <brand 0..2> [count]: give beer bottles (test)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* C = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!C || !C->Hands || Args.Num() < 1) return;
		const int32 Fit = C->Hands->AddBeer(FCString::Atoi(*Args[0]), Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 1);
		UE_LOG(LogTemp, Display, TEXT("DVOR_VICE give brand=%s fit=%d total=%d"), *Args[0], Fit, C->Hands->BeerTotal());
	}));
static FAutoConsoleCommandWithWorldAndArgs GViceGarmonia(TEXT("dvor.garmonia"), TEXT("dvor.garmonia <delta>: add to the Гармония meter (test)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* C = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!C || Args.Num() < 1) return;
		C->AddGarmonia(FCString::Atof(*Args[0]));
		UE_LOG(LogTemp, Display, TEXT("DVOR_VICE garmonia now %.0f"), C->Garmonia);
	}));
"""
open(p, 'w', encoding='utf-8').write(s)
print('hud ok')
