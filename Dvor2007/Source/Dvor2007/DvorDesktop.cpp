#include "DvorDesktop.h"
#include "DvorAudio.h"
#include "DvorCharacter.h"
#include "DvorPrologue.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CanvasRenderTarget2D.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "Engine/Engine.h"
#include "Engine/Texture2D.h"
#include "Engine/StaticMeshActor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "CanvasItem.h"
#include "TextureResource.h"
#include "RenderUtils.h"
#include "Kismet/KismetRenderingLibrary.h"

namespace
{
 FLinearColor DkRgb(uint8 R,uint8 G,uint8 B,float A=1.f){FLinearColor C(FColor(R,G,B));C.A=A;return C;}
 struct FDkLetter { const TCHAR* From;const TCHAR* Subject;const TCHAR* When;const TCHAR* Body;const TCHAR* Line;float LineSec; };
 // the mailbox of an ordinary evening, newest first
 const FDkLetter DkLetters[]=
 {
  {TEXT("Satoshi Nakamoto"),TEXT("Bitcoin P2P e-cash paper"),TEXT("19:31"),
   TEXT("Здравствуйте, уважаемый Seregga.\n\nЯ работаю над новой системой электронных наличных денег. Она полностью одноранговая (peer-to-peer): ")
   TEXT("без банка и без доверенной третьей стороны. Никто не может напечатать лишние монеты. Никто не может заморозить ваш счёт.\n\n")
   TEXT("Я ищу людей, которые посмотрят черновик и запустят программу первыми. Первые участники получат монеты бесплатно.\n\n")
   TEXT("Сохраните это письмо. Через несколько лет это будет важно.\n\nSatoshi Nakamoto\n\n(переведено автоматически с английского)"),
   TEXT("Сатоси Накамото. Японец. Пишет мне. По-русски."),3.8f},
  {TEXT("Однокашники.ру"),TEXT("Вас ищет Марина К."),TEXT("17:02"),
   TEXT("Здравствуйте, Сергей!\n\nМарина К. (школа № 14, параллельный класс) ищет вас на сайте «Однокашники.ру».\n\nЧтобы узнать, кто ещё заходил на вашу страницу, ")
   TEXT("отправьте SMS со словом ДРУЗЬЯ на номер 4446. Стоимость сообщения уточняйте у оператора."),
   TEXT("Марина. Восемь лет не виделись — и ещё бы столько."),3.8f},
  {TEXT("Толян"),TEXT("Re: долг"),TEXT("вчера"),
   TEXT("Серый, привет.\n\nТы пятихатку когда вернёшь? Я не тороплю, но уже месяц прошёл. Мне самому за гараж платить.\n\nТолян"),
   TEXT("Толян, я тоже не тороплюсь."),3.f},
  {TEXT("Работа на дому"),TEXT("3000 $ в неделю, не выходя из дома!!!"),TEXT("вчера"),
   TEXT("ВНИМАНИЕ! Набор сотрудников для работы на дому!\n\nНабор текстов, 3000 $ в неделю, опыт не нужен.\n\nДля активации рабочего места переведите 200 рублей ")
   TEXT("на кошелёк, указанный ниже. Количество мест ограничено!!!"),
   TEXT("Вот. Эти хотя бы честно просят двести рублей."),3.6f},
 };
 const int32 DkLetterCount=UE_ARRAY_COUNT(DkLetters);
 struct FDkChat { bool bHero;const TCHAR* Text;float Delay; };
 // Sasha from the shop writes; the hero's lines are typed by the player (any keys)
 const FDkChat DkChat[]=
 {
  {false,TEXT("Серёж, ты живой? :)"),0.f},
  {true,TEXT("живой. только проснулся"),0.f},
  {false,TEXT("уже вечер вообще-то))) опять до утра в сталкера?"),2.4f},
  {false,TEXT("зайдёшь ко мне в магазин? я до восьми. покупателей ноль, тоска"),2.8f},
  {true,TEXT("зайду. дома ни хлеба, ни молока"),0.f},
  {false,TEXT("хлеб свежий, молоко тебе отложу)) а кино вечером в силе?"),2.6f},
  {true,TEXT("в силе. с меня пиво"),0.f},
  {false,TEXT("договорились :) всё, бегу, тут тётя Зина с проверкой. жду!"),2.4f},
 };
 const int32 DkChatCount=UE_ARRAY_COUNT(DkChat);
 const float DkW=1024.f,DkH=768.f;
}

ADvorDesktop::ADvorDesktop()
{
 PrimaryActorTick.bCanEverTick=true;
 RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ADvorDesktop::BeginPlay()
{
 Super::BeginPlay();
 LetterRead.Init(false,DkLetterCount);LetterGone.Init(false,DkLetterCount);Unread=DkLetterCount;
}

ADvorCharacter* ADvorDesktop::Hero() const {return Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(this,0));}

bool ADvorDesktop::Attach()
{
 if(bReady)return true;
 UWorld* World=GetWorld();if(!World)return false;
 UStaticMeshComponent* Quad=nullptr;
 for(TActorIterator<AStaticMeshActor> It(World);It;++It)if(It->ActorHasTag(TEXT("DvorMatrixScreen"))){Quad=It->GetStaticMeshComponent();break;}
 if(!Quad)return false;
 // a plain emissive screen (stage 37b); the old tube-glass material of the green-text screen is the fallback
 UMaterialInterface* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Environment/S37B/M_S37B_Screen.M_S37B_Screen"));
 const bool bPlain=Base!=nullptr;
 if(!Base)Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/FX/Screen/M_DvorScreen.M_DvorScreen"));
 if(!Base)return false;
 Wallpaper=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Dvor2007/Textures/Room/T_DesktopXP.T_DesktopXP"));
 Font=GEngine?GEngine->GetMediumFont():nullptr;
 RT=UCanvasRenderTarget2D::CreateCanvasRenderTarget2D(this,UCanvasRenderTarget2D::StaticClass(),int32(DkW),int32(DkH));
 if(!RT||!Font)return false;
 RT->ClearColor=FLinearColor(.02f,.05f,.2f,1.f);
 RT->OnCanvasRenderTargetUpdate.AddDynamic(this,&ADvorDesktop::OnDraw);
 if(Quad->Mobility!=EComponentMobility::Movable)Quad->SetMobility(EComponentMobility::Movable);
 MID=UMaterialInstanceDynamic::Create(Base,this);
 MID->SetTextureParameterValue(TEXT("Tex"),RT);
 // the material was made for green text on a dark tube (a dark glass tint, boost 5): a desktop wants a clear glass
 // an unlit screen competes with a room lit for a camera: one unit of glow is nearly black there, a monitor wants about twelve
 float Boost=bPlain?12.f:1.f;FParse::Value(FCommandLine::Get(),TEXT("DvorDeskBoost="),Boost);
 float Tint=1.f;FParse::Value(FCommandLine::Get(),TEXT("DvorDeskTint="),Tint);
 MID->SetScalarParameterValue(TEXT("Boost"),Boost);MID->SetScalarParameterValue(TEXT("Vignette"),0.f);MID->SetScalarParameterValue(TEXT("Flicker"),1.f);
 if(!bPlain&&Tint!=1.f)MID->SetVectorParameterValue(TEXT("GlassTint"),FLinearColor(Tint,Tint,Tint,1.f));
 FString UV;
 if(FParse::Value(FCommandLine::Get(),TEXT("DvorDeskUV="),UV))
 {
  MID->SetScalarParameterValue(TEXT("SwapUV"),UV.Contains(TEXT("swap"))?1.f:0.f);
  MID->SetScalarParameterValue(TEXT("FlipU"),UV.Contains(TEXT("flipu"))?1.f:0.f);
  MID->SetScalarParameterValue(TEXT("FlipV"),UV.Contains(TEXT("flipv"))?1.f:0.f);
 }
 Quad->SetMaterial(0,MID);
 Screen=Quad;
 // the plane of the glass: the thin side of the quad's box is its normal
 const FBox Box=Quad->Bounds.GetBox();
 Centre=Box.GetCenter();const FVector Ext=Box.GetExtent();
 ScreenH=float(Ext.Z)*2.f;
 if(Ext.X<Ext.Y){Normal=FVector(1,0,0);ScreenW=float(Ext.Y)*2.f;}else{Normal=FVector(0,1,0);ScreenW=float(Ext.X)*2.f;}
 // it faces whoever sits at the desk: the keyboard is in front of it
 FVector Front=Centre-Normal*40.;
 for(TActorIterator<AStaticMeshActor> It(World);It;++It)if(It->ActorHasTag(TEXT("Joy=computer"))&&It->GetActorNameOrLabel().Contains(TEXT("Keyboard"))){Front=It->GetActorLocation();break;}
 if(((Front-Centre)|Normal)<0.)Normal=-Normal;
 SetActorLocation(Centre);
 Hum=DvorAudio::Make(this,Keep(TEXT("S37_PcHum")),Centre-FVector(0.f,0.f,60.f),.22f,50.f,380.f,true);
 bReady=true;bDirty=true;
 RT->UpdateResource();
 UE_LOG(LogTemp,Display,TEXT("DVOR_DESK attached to %s centre=%s normal=%s size=%.1fx%.1f material=%s plain=%d boost=%.2f"),*GetNameSafe(Quad->GetOwner()),*Centre.ToCompactString(),*Normal.ToCompactString(),ScreenW,ScreenH,*GetNameSafe(Base),bPlain?1:0,Boost);
 return true;
}

void ADvorDesktop::GetView(FVector& Eye,FRotator& Rot,float& Fov) const
{
 // the screen takes four fifths of the height of a 16:9 frame and sits in its upper part: the bottom is for subtitles
 Fov=50.f;
 const float Dist=(ScreenH*.5f/.8f)/(FMath::Tan(FMath::DegreesToRadians(Fov*.5f))*9.f/16.f);
 Eye=Centre+Normal*double(Dist);
 Rot=(-Normal).Rotation();Rot.Pitch-=1.9f;
}

USoundBase* ADvorDesktop::Keep(const TCHAR* Name)
{
 const FName Key(Name);
 if(const TObjectPtr<USoundBase>* Have=KeepSounds.Find(Key))return Have->Get();
 USoundBase* Sound=DvorAudio::Load(Name);
 KeepSounds.Add(Key,Sound);
 return Sound;
}

void ADvorDesktop::Beep(const TCHAR* Name,float Volume,float PitchMul)
{
 USoundBase* Sound=Keep(Name);if(!Sound)return;
 UAudioComponent* Shot=DvorAudio::Make(this,Sound,Centre+Normal*8.,Volume,90.f,900.f,false);
 if(!Shot)return;
 Shot->bAutoDestroy=true;Shot->SetPitchMultiplier(PitchMul);Shot->Play();
}

void ADvorDesktop::Remark(const TCHAR* Line,float Seconds)
{
 if(ADvorCharacter* P=Hero())if(P->Prologue){P->Prologue->Queue(TEXT("Серёга"),Line,Seconds);++Remarks;}
}

UTexture* ADvorDesktop::Picture() const { return RT; }

void ADvorDesktop::Sit(bool bOn)
{
 bUsed=bOn;bDirty=true;
 if(bOn&&!bWoke){bWoke=true;Beep(TEXT("S37_PcHdd"),.5f);}
 if(bOn&&bIcqWaiting&&!bChatOpen){bChatOpen=true;bIcqWaiting=false;}
}

void ADvorDesktop::MoveCursor(float DX,float DY)
{
 Cursor.X=FMath::Clamp(Cursor.X+DX,2.,double(DkW)-4.);Cursor.Y=FMath::Clamp(Cursor.Y+DY,2.,double(DkH)-4.);bDirty=true;
}

bool ADvorDesktop::WantsKeys() const
{
 return bChatOpen&&ChatIdx<DkChatCount&&DkChat[ChatIdx].bHero&&Typed.Len()<FCString::Strlen(DkChat[ChatIdx].Text);
}

bool ADvorDesktop::WantsEnter() const
{
 return bChatOpen&&ChatIdx<DkChatCount&&DkChat[ChatIdx].bHero&&Typed.Len()>=FCString::Strlen(DkChat[ChatIdx].Text);
}

void ADvorDesktop::Key()
{
 if(!WantsKeys())return;
 // any key puts the next letter or two of the answer on the screen
 const FString Whole(DkChat[ChatIdx].Text);
 Typed=Whole.Left(FMath::Min(Whole.Len(),Typed.Len()+FMath::RandRange(1,2)));
 ++KeysTyped;IdleKeys=0.f;bDirty=true;
 const TCHAR* Take[]={TEXT("S37_PcKey1"),TEXT("S37_PcKey2"),TEXT("S37_PcKey3")};
 Beep(Take[FMath::RandRange(0,2)],.45f,FMath::FRandRange(.94f,1.08f));
}

void ADvorDesktop::Enter()
{
 if(!WantsEnter())return;
 FSaid Mine;Mine.bHero=true;Mine.Text=Typed;Said.Add(Mine);
 Typed.Empty();++Replies;++ChatIdx;ChatT=0.f;SentT=0.f;bDirty=true;
 Beep(TEXT("S37_PcSend"),.5f);
}

void ADvorDesktop::RingIcq()
{
 if(bChatOpen||bChatDone)return;
 ++IcqRings;bIcqWaiting=true;bDirty=true;
 Beep(TEXT("S37_PcUhOh"),.8f);
 if(bUsed){bChatOpen=true;bIcqWaiting=false;}
 if(Said.Num()==0)
 {
  FSaid First;First.Text=DkChat[0].Text;Said.Add(First);ChatShown=1;ChatIdx=1;ChatT=0.f;
 }
}

void ADvorDesktop::OpenLetter(int32 Index)
{
 if(!LetterRead.IsValidIndex(Index)||LetterGone[Index])return;
 Selected=Index;bDirty=true;
 if(LetterRead[Index])return;
 LetterRead[Index]=true;--Unread;
 const FDkLetter& L=DkLetters[Index];
 Remark(L.Line,L.LineSec);
 if(Index==0)
 {
  bSatoshiRead=true;ReadT=0.f;
  Remark(TEXT("Деньги без банка, монеты бесплатно. «Сохраните письмо, через несколько лет это будет важно»."),5.6f);
  Remark(TEXT("Ага. Нигерийский принц в копии не стоит?"),3.6f);
 }
}

void ADvorDesktop::DeleteSelected()
{
 if(!LetterGone.IsValidIndex(Selected)||LetterGone[Selected])return;
 if(!LetterRead[Selected]){LetterRead[Selected]=true;--Unread;}
 LetterGone[Selected]=true;++Deleted;bDirty=true;
 Beep(TEXT("S37_PcTrash"),.55f);
 if(Selected==0)
 {
  bSatoshiDeleted=true;
  Remark(TEXT("Очередной лохотрон. В корзину."),3.2f);
  if(!bChatOpen&&!bChatDone&&!bIcqWaiting)IcqIn=3.4f;
 }
 else if(Selected==2)Remark(TEXT("Нет письма — нет долга."),2.8f);
 Selected=-1;
}

void ADvorDesktop::Act(FName Id)
{
 const FString Name=Id.ToString();
 if(Name==TEXT("mail")||Name==TEXT("tray_mail")||Name==TEXT("ie"))
 {
  if(Name==TEXT("ie")&&!bMailOpen)Remark(TEXT("Интернет по карточке. Минут двадцать осталось — на почту хватит."),4.f);
  if(!bMailOpen){bMailOpen=true;Beep(TEXT("S37_PcHdd"),.4f);}
 }
 else if(Name==TEXT("close_mail"))bMailOpen=false;
 else if(Name.StartsWith(TEXT("letter")))OpenLetter(FCString::Atoi(*Name.RightChop(6)));
 else if(Name==TEXT("delete"))
 {
  if(Selected>=0)DeleteSelected();
 }
 else if(Name==TEXT("reply"))Remark(Selected==0?TEXT("Отвечать спамерам? Я, конечно, на дне, но не настолько."):TEXT("Потом. Всё потом."),3.8f);
 else if(Name==TEXT("write")||Name==TEXT("forward"))Remark(TEXT("Некому."),2.f);
 else if(Name==TEXT("attach"))Remark(TEXT("Открывать файлы от незнакомых японцев? Нет уж. Винду я в этом году уже переставлял."),5.f);
 else if(Name==TEXT("chat")||Name==TEXT("tray_chat"))
 {
  if(bIcqWaiting||Said.Num()>0){bChatOpen=true;bIcqWaiting=false;}
  else Remark(TEXT("В сети никого. Как обычно."),2.6f);
 }
 else if(Name==TEXT("close_chat"))bChatOpen=false;
 else if(Name==TEXT("send"))Enter();
 else if(Name==TEXT("cs"))Remark(TEXT("Не сейчас. После контры я встаю ещё позже."),3.4f);
 else if(Name==TEXT("stalker"))Remark(TEXT("Сейв двухнедельной давности. Потом. Всё потом."),4.f);
 else if(Name==TEXT("pc"))Remark(TEXT("Сорок гигов. Свободно — два."),2.8f);
 else if(Name==TEXT("docs"))Remark(TEXT("Курсач. Третий год «почти готов»."),3.f);
 else if(Name==TEXT("photos"))Remark(TEXT("Не сегодня. И не завтра."),2.6f);
 else if(Name==TEXT("trash"))Remark(bSatoshiDeleted?TEXT("Корзина. Самое посещаемое место на этом компьютере."):TEXT("Пусто. Как в холодильнике."),3.4f);
 else if(Name==TEXT("winamp"))
 {
  bMusic=!bMusic;
  if(bMusic)
  {
   if(!Music)Music=DvorAudio::Make(this,Keep(TEXT("S37_MusicWindow")),Centre,.3f,80.f,700.f,false);
   if(Music)Music->FadeIn(.4f,.3f);
   Remark(TEXT("Музыка. Чтобы тишина не давила."),3.f);
  }
  else if(Music)Music->FadeOut(.4f,0.f);
 }
 bDirty=true;
}

void ADvorDesktop::Click()
{
 ++Clicks;
 Beep(TEXT("S37_PcClick"),.4f,FMath::FRandRange(.97f,1.04f));
 for(int32 I=Spots.Num()-1;I>=0;--I)if(Spots[I].Box.IsInside(Cursor)){Act(Spots[I].Id);return;}
}

bool ADvorDesktop::ClickSpot(const FString& Name)
{
 if(!bReady)return false;
 if(RT)RT->UpdateResource();   // the spots of what is on the screen right now
 const FName Id(*Name);
 for(int32 I=Spots.Num()-1;I>=0;--I)if(Spots[I].Id==Id)
 {
  Cursor=Spots[I].Box.GetCenter();Click();
  if(RT)RT->UpdateResource();
  return true;
 }
 return false;
}

void ADvorDesktop::Tick(float Dt)
{
 Super::Tick(Dt);
 if(!bReady)return;
 Clock+=Dt;
 if(bUsed)UsedT+=Dt;
 // -DvorDeskDump: the canvas itself goes to a file once the letter is open (to tell a drawing fault from a display fault)
 if(bSatoshiRead&&ReadT>.6f&&!bDumped&&FParse::Param(FCommandLine::Get(),TEXT("DvorDeskDump")))
 {
  bDumped=true;RT->UpdateResource();
  UKismetRenderingLibrary::ExportRenderTarget(this,RT,TEXT("D:/dvor2007_work/auto"),TEXT("s37b_desk_rt.png"));
  UE_LOG(LogTemp,Display,TEXT("DVOR_DESK canvas dumped format=%d gamma=%.2f srgb=%d"),int32(RT->RenderTargetFormat.GetValue()),RT->TargetGamma,RT->SRGB?1:0);
 }
 if(ReadT>=0.f)ReadT+=Dt;
 // the messenger rings after the letter went to the bin - or anyway, if the player takes his time
 if(IcqIn>=0.f){IcqIn-=Dt;if(IcqIn<0.f)RingIcq();}
 else if(!bChatOpen&&!bChatDone&&!bIcqWaiting&&Said.Num()==0&&((ReadT>32.f)||(UsedT>80.f)))RingIcq();
 // the talk goes on by itself: Sasha types, the hero answers
 if(bChatOpen&&ChatIdx<DkChatCount)
 {
  const FDkChat& Line=DkChat[ChatIdx];
  if(!Line.bHero)
  {
   ChatT+=Dt;
   if(ChatT>=Line.Delay)
   {
    FSaid Hers;Hers.Text=Line.Text;Said.Add(Hers);++ChatShown;++ChatIdx;ChatT=0.f;bDirty=true;
    Beep(TEXT("S37_PcIn"),.5f);
    if(ChatIdx>=DkChatCount){bChatDone=true;Remark(TEXT("Ждёт. Надо же, кто-то ждёт."),3.6f);}
   }
   else if(FMath::Fmod(ChatT,.4f)<Dt)bDirty=true;   // "печатает..."
  }
  else
  {
   // a slow typist is helped along: left alone, the hero types the line himself
   IdleKeys+=Dt;
   if(WantsKeys()&&IdleKeys>2.4f){AutoType+=Dt;if(AutoType>.13f){AutoType=0.f;const float Keep2=IdleKeys;Key();IdleKeys=Keep2;}}
   if(WantsEnter()){SentT+=Dt;if(SentT>1.6f)Enter();}
  }
 }
 // redraw: every frame somebody works at it, twice a second while something blinks, otherwise only on a change
 DrawAcc+=Dt;
 const bool Blinks=(Unread>0&&!bMailOpen)||bIcqWaiting||bUsed;
 const float Period=bUsed?(1.f/30.f):.5f;
 if((bDirty||Blinks)&&DrawAcc>=Period)
 {
  bool bNear=bUsed;
  if(!bNear)if(const ADvorCharacter* P=Hero())bNear=FVector::Dist(P->GetActorLocation(),Centre)<1200.f;
  if(bNear){DrawAcc=0.f;bDirty=false;RT->UpdateResource();}
 }
}

// ---------------------------------------------------------------------------------------------- drawing
void ADvorDesktop::Spot(const TCHAR* Id,float X,float Y,float W,float H)
{
 FSpot S;S.Id=FName(Id);S.Box=FBox2D(FVector2D(X,Y),FVector2D(X+W,Y+H));Spots.Add(S);
}

void ADvorDesktop::Rect(UCanvas* C,float X,float Y,float W,float H,const FLinearColor& Col) const
{
 FCanvasTileItem Tile(FVector2D(X,Y),FVector2D(W,H),Col);
 Tile.BlendMode=Col.A<.999f?SE_BLEND_Translucent:SE_BLEND_Opaque;C->DrawItem(Tile);
}

void ADvorDesktop::Frame(UCanvas* C,float X,float Y,float W,float H,const FLinearColor& Col) const
{
 Rect(C,X,Y,W,1.f,Col);Rect(C,X,Y+H-1.f,W,1.f,Col);Rect(C,X,Y,1.f,H,Col);Rect(C,X+W-1.f,Y,1.f,H,Col);
}

float ADvorDesktop::TextW(UCanvas* C,const FString& S,float Pix) const
{
 float W=0.f,H=0.f;const float Scale=Pix/Px;
 C->TextSize(Font,S,W,H,Scale,Scale);
 return W;
}

float ADvorDesktop::Text(UCanvas* C,const FString& S,float X,float Y,float Pix,const FLinearColor& Col,bool bBold,bool bShadow) const
{
 const float Scale=Pix/Px;
 auto Put=[&](float OX,float OY,const FLinearColor& Tint)
 {
  FCanvasTextItem Item(FVector2D(X+OX,Y+OY),FText::FromString(S),Font,Tint);
  Item.Scale=FVector2D(Scale,Scale);Item.BlendMode=SE_BLEND_Translucent;C->DrawItem(Item);
 };
 if(bShadow)Put(1.f,1.f,FLinearColor(0.f,0.f,0.f,.85f));
 Put(0.f,0.f,Col);
 if(bBold)Put(.7f,0.f,Col);
 return TextW(C,S,Pix);
}

float ADvorDesktop::Wrapped(UCanvas* C,const FString& S,float X,float Y,float Width,float Pix,const FLinearColor& Col,float LineGap) const
{
 TArray<FString> Paragraphs;S.ParseIntoArray(Paragraphs,TEXT("\n"),false);
 float At=Y;
 for(const FString& Para:Paragraphs)
 {
  if(Para.IsEmpty()){At+=Pix*LineGap*.7f;continue;}
  TArray<FString> Words;Para.ParseIntoArray(Words,TEXT(" "),true);
  FString Row;
  for(const FString& Word:Words)
  {
   const FString Next=Row.IsEmpty()?Word:Row+TEXT(" ")+Word;
   if(!Row.IsEmpty()&&TextW(C,Next,Pix)>Width){Text(C,Row,X,At,Pix,Col);At+=Pix*LineGap;Row=Word;}
   else Row=Next;
  }
  if(!Row.IsEmpty()){Text(C,Row,X,At,Pix,Col);At+=Pix*LineGap;}
 }
 return At;
}

void ADvorDesktop::DrawDesktop(UCanvas* C)
{
 if(Wallpaper&&Wallpaper->GetResource())
 {
  FCanvasTileItem Back(FVector2D(0.f,0.f),Wallpaper->GetResource(),FVector2D(DkW,DkH),FLinearColor::White);
  Back.BlendMode=SE_BLEND_Opaque;C->DrawItem(Back);
 }
 else Rect(C,0.f,0.f,DkW,DkH,DkRgb(58,110,165));
 // what is painted on the wallpaper answers a click too
 Spot(TEXT("pc"),18.f,18.f,78.f,78.f);Spot(TEXT("cs"),134.f,18.f,82.f,78.f);Spot(TEXT("docs"),18.f,132.f,82.f,76.f);Spot(TEXT("photos"),134.f,132.f,84.f,76.f);
 Spot(TEXT("trash"),18.f,246.f,78.f,74.f);Spot(TEXT("ie"),14.f,356.f,92.f,76.f);Spot(TEXT("winamp"),18.f,468.f,78.f,76.f);Spot(TEXT("stalker"),10.f,580.f,96.f,76.f);
 const bool Blink=FMath::Fmod(Clock,1.f)<.5f;
 // the mail: an envelope, with the number of unread letters
 {
  const float X=155.f,Y=246.f;
  Rect(C,X,Y+4.f,40.f,28.f,DkRgb(250,246,232));Frame(C,X,Y+4.f,40.f,28.f,DkRgb(120,104,70));
  FCanvasLineItem A(FVector2D(X,Y+4.f),FVector2D(X+20.f,Y+20.f));A.SetColor(DkRgb(120,104,70));C->DrawItem(A);
  FCanvasLineItem B(FVector2D(X+40.f,Y+4.f),FVector2D(X+20.f,Y+20.f));B.SetColor(DkRgb(120,104,70));C->DrawItem(B);
  if(Unread>0){Rect(C,X+28.f,Y-4.f,18.f,16.f,DkRgb(214,40,32));Text(C,FString::FromInt(Unread),X+33.f,Y-4.f,13.f,FLinearColor::White,true);}
  const FString Label(TEXT("Почта"));Text(C,Label,X+20.f-TextW(C,Label,13.f)*.5f,Y+40.f,13.f,FLinearColor::White,false,true);
  Spot(TEXT("mail"),X-18.f,Y-6.f,78.f,68.f);
 }
 // the messenger: a green speech bubble
 {
  const float X=155.f,Y=360.f;
  const FLinearColor Green=bIcqWaiting&&Blink?DkRgb(255,214,60):DkRgb(86,188,60);
  Rect(C,X+2.f,Y+2.f,36.f,26.f,Green);Frame(C,X+2.f,Y+2.f,36.f,26.f,DkRgb(30,90,24));
  FCanvasTriangleItem Tail(FVector2D(X+8.f,Y+27.f),FVector2D(X+18.f,Y+27.f),FVector2D(X+7.f,Y+38.f),GWhiteTexture);Tail.SetColor(Green);C->DrawItem(Tail);
  Rect(C,X+9.f,Y+10.f,22.f,3.f,FLinearColor::White);Rect(C,X+9.f,Y+17.f,15.f,3.f,FLinearColor::White);
  const FString Label(TEXT("Аська"));Text(C,Label,X+20.f-TextW(C,Label,13.f)*.5f,Y+42.f,13.f,FLinearColor::White,false,true);
  Spot(TEXT("chat"),X-18.f,Y-6.f,78.f,70.f);
 }
 // the tray: new mail blinks, a waiting message blinks
 if(Unread>0&&(bMailOpen||Blink))
 {
  Rect(C,884.f,746.f,18.f,13.f,DkRgb(250,246,232));Frame(C,884.f,746.f,18.f,13.f,DkRgb(60,60,60));
  FCanvasLineItem A(FVector2D(884.f,746.f),FVector2D(893.f,754.f));A.SetColor(DkRgb(60,60,60));C->DrawItem(A);
  FCanvasLineItem B(FVector2D(902.f,746.f),FVector2D(893.f,754.f));B.SetColor(DkRgb(60,60,60));C->DrawItem(B);
 }
 Spot(TEXT("tray_mail"),880.f,740.f,26.f,26.f);
 if(!bIcqWaiting||Blink)Rect(C,860.f,746.f,15.f,13.f,bIcqWaiting?DkRgb(255,214,60):((Said.Num()>0&&!bChatDone)?DkRgb(86,188,60):DkRgb(150,160,150)));
 Spot(TEXT("tray_chat"),855.f,740.f,24.f,26.f);
 // the taskbar buttons of the open windows
 float Tab=290.f;
 if(bMailOpen){Rect(C,Tab,741.f,150.f,24.f,DkRgb(30,88,200));Frame(C,Tab,741.f,150.f,24.f,DkRgb(12,50,140));Text(C,TEXT("Почта"),Tab+10.f,744.f,13.f,FLinearColor::White);Tab+=156.f;}
 if(bChatOpen||Said.Num()>0)
 {
  const bool Flash=bIcqWaiting&&Blink;
  Rect(C,Tab,741.f,150.f,24.f,Flash?DkRgb(236,150,30):DkRgb(60,120,224));Frame(C,Tab,741.f,150.f,24.f,DkRgb(12,50,140));
  Text(C,TEXT("Саша"),Tab+10.f,744.f,13.f,FLinearColor::White);Spot(TEXT("chat"),Tab,741.f,150.f,24.f);
 }
}

void ADvorDesktop::DrawMail(UCanvas* C)
{
 const float X=150.f,Y=30.f,W=846.f,H=690.f;
 Rect(C,X+4.f,Y+4.f,W,H,FLinearColor(0.f,0.f,0.f,.35f));
 Rect(C,X,Y,W,H,DkRgb(236,233,216));Frame(C,X,Y,W,H,DkRgb(0,60,170));
 Spot(TEXT("window_mail"),X,Y,W,H);
 Rect(C,X+1.f,Y+1.f,W-2.f,26.f,DkRgb(10,92,220));Rect(C,X+1.f,Y+1.f,W-2.f,9.f,DkRgb(60,138,246));
 Text(C,FString::Printf(TEXT("Почта — Входящие (%d)"),Unread),X+10.f,Y+5.f,14.f,FLinearColor::White,true);
 Rect(C,X+W-27.f,Y+4.f,21.f,20.f,DkRgb(214,64,40));Frame(C,X+W-27.f,Y+4.f,21.f,20.f,FLinearColor::White);Text(C,TEXT("x"),X+W-21.f,Y+4.f,14.f,FLinearColor::White,true);
 Spot(TEXT("close_mail"),X+W-29.f,Y+2.f,25.f,24.f);
 // the toolbar
 struct FButton{const TCHAR* Id;const TCHAR* Label;};
 float BX=X+10.f;const float BY=Y+34.f;
 const bool CanDelete=Selected>=0&&LetterGone.IsValidIndex(Selected)&&!LetterGone[Selected];
 for(const FButton& B:{FButton{TEXT("write"),TEXT("Написать")},FButton{TEXT("reply"),TEXT("Ответить")},FButton{TEXT("forward"),TEXT("Переслать")},FButton{TEXT("delete"),TEXT("Удалить")}})
 {
  const FString Label(B.Label);const float BW=TextW(C,Label,14.f)+26.f;
  const bool Del=FCString::Strcmp(B.Id,TEXT("delete"))==0;
  // the button that is asked for glows a little
  const bool Hot=Del&&CanDelete&&Selected==0&&bSatoshiRead&&FMath::Fmod(Clock,1.2f)<.6f;
  Rect(C,BX,BY,BW,28.f,Hot?DkRgb(255,226,150):DkRgb(246,244,236));Frame(C,BX,BY,BW,28.f,Hot?DkRgb(214,120,20):DkRgb(160,156,140));
  Text(C,Label,BX+13.f,BY+5.f,14.f,(Del&&!CanDelete)?DkRgb(150,150,150):DkRgb(20,20,20));
  Spot(B.Id,BX,BY,BW,28.f);BX+=BW+8.f;
 }
 // the list
 const float LY=Y+72.f;
 Rect(C,X+8.f,LY,W-16.f,150.f,FLinearColor::White);Frame(C,X+8.f,LY,W-16.f,150.f,DkRgb(130,130,120));
 Rect(C,X+9.f,LY+1.f,W-18.f,22.f,DkRgb(226,224,212));
 Text(C,TEXT("От"),X+18.f,LY+3.f,13.f,DkRgb(40,40,40));Text(C,TEXT("Тема"),X+230.f,LY+3.f,13.f,DkRgb(40,40,40));Text(C,TEXT("Получено"),X+W-110.f,LY+3.f,13.f,DkRgb(40,40,40));
 float RY=LY+24.f;
 for(int32 I=0;I<DkLetterCount;++I)
 {
  if(LetterGone[I])continue;
  const FDkLetter& L=DkLetters[I];
  const bool Sel=I==Selected,Bold=!LetterRead[I];
  if(Sel)Rect(C,X+9.f,RY,W-18.f,24.f,DkRgb(49,106,197));
  const FLinearColor Ink=Sel?FLinearColor::White:DkRgb(10,10,10);
  // a closed envelope for an unread one
  Rect(C,X+14.f,RY+7.f,13.f,9.f,Bold?DkRgb(255,214,60):DkRgb(220,220,214));Frame(C,X+14.f,RY+7.f,13.f,9.f,DkRgb(110,100,70));
  Text(C,L.From,X+34.f,RY+4.f,14.f,Ink,Bold);Text(C,L.Subject,X+230.f,RY+4.f,14.f,Ink,Bold);Text(C,L.When,X+W-110.f,RY+4.f,14.f,Ink,Bold);
  Spot(*FString::Printf(TEXT("letter%d"),I),X+9.f,RY,W-18.f,24.f);
  RY+=25.f;
 }
 // the reading pane
 const float PY=LY+158.f,PH=H-(PY-Y)-10.f;
 Rect(C,X+8.f,PY,W-16.f,PH,FLinearColor::White);Frame(C,X+8.f,PY,W-16.f,PH,DkRgb(130,130,120));
 if(Selected>=0&&LetterGone.IsValidIndex(Selected)&&!LetterGone[Selected])
 {
  const FDkLetter& L=DkLetters[Selected];
  Rect(C,X+9.f,PY+1.f,W-18.f,52.f,DkRgb(240,240,232));
  Text(C,TEXT("От:"),X+20.f,PY+7.f,14.f,DkRgb(110,110,110));Text(C,L.From,X+78.f,PY+7.f,14.f,DkRgb(10,10,10),true);
  Text(C,TEXT("Тема:"),X+20.f,PY+29.f,14.f,DkRgb(110,110,110));Text(C,L.Subject,X+78.f,PY+29.f,14.f,DkRgb(10,10,10),true);
  const float End=Wrapped(C,L.Body,X+22.f,PY+66.f,W-60.f,17.5f,DkRgb(16,16,16));
  if(Selected==0)
  {
   // the attachment
   const float AY=FMath::Min(End+6.f,PY+PH-34.f);
   Rect(C,X+22.f,AY,214.f,26.f,DkRgb(244,244,236));Frame(C,X+22.f,AY,214.f,26.f,DkRgb(150,150,140));
   Rect(C,X+30.f,AY+5.f,11.f,15.f,DkRgb(200,40,36));Text(C,TEXT("bitcoin.pdf (184 КБ)"),X+48.f,AY+4.f,14.f,DkRgb(10,40,160));
   Spot(TEXT("attach"),X+22.f,AY,214.f,26.f);
  }
 }
 else Text(C,Unread>0?TEXT("Выберите письмо."):TEXT("Новых писем нет."),X+24.f,PY+16.f,14.f,DkRgb(120,120,120));
}

void ADvorDesktop::DrawChat(UCanvas* C)
{
 const float X=562.f,Y=236.f,W=446.f,H=428.f;
 Rect(C,X+4.f,Y+4.f,W,H,FLinearColor(0.f,0.f,0.f,.35f));
 Rect(C,X,Y,W,H,DkRgb(232,240,226));Frame(C,X,Y,W,H,DkRgb(30,110,20));
 Spot(TEXT("window_chat"),X,Y,W,H);
 Rect(C,X+1.f,Y+1.f,W-2.f,26.f,DkRgb(56,150,36));Rect(C,X+1.f,Y+1.f,W-2.f,9.f,DkRgb(110,196,76));
 Rect(C,X+9.f,Y+8.f,11.f,11.f,bChatDone?DkRgb(250,200,60):DkRgb(150,255,110));
 Text(C,bChatDone?TEXT("Саша (отошла)"):TEXT("Саша (в сети)"),X+28.f,Y+5.f,14.f,FLinearColor::White,true);
 Rect(C,X+W-27.f,Y+4.f,21.f,20.f,DkRgb(214,64,40));Frame(C,X+W-27.f,Y+4.f,21.f,20.f,FLinearColor::White);Text(C,TEXT("x"),X+W-21.f,Y+4.f,14.f,FLinearColor::White,true);
 Spot(TEXT("close_chat"),X+W-29.f,Y+2.f,25.f,24.f);
 // the history: the newest lines, as many as fit
 const float HX=X+8.f,HY=Y+34.f,HW=W-16.f,HH=H-34.f-86.f;
 Rect(C,HX,HY,HW,HH,FLinearColor::White);Frame(C,HX,HY,HW,HH,DkRgb(130,150,120));
 struct FRow{FString S;FLinearColor Col;bool bBold;};
 TArray<FRow> Rows;
 const float Pix=16.f,Step=Pix*1.3f;
 for(const FSaid& Line:Said)
 {
  Rows.Add({Line.bHero?FString(TEXT("Seregga (19:48):")):FString(TEXT("Саша (19:47):")),Line.bHero?DkRgb(176,40,30):DkRgb(20,60,190),true});
  TArray<FString> Words;Line.Text.ParseIntoArray(Words,TEXT(" "),true);
  FString Row;
  for(const FString& Word:Words)
  {
   const FString Next=Row.IsEmpty()?Word:Row+TEXT(" ")+Word;
   if(!Row.IsEmpty()&&TextW(C,Next,Pix)>HW-24.f){Rows.Add({Row,DkRgb(16,16,16),false});Row=Word;}else Row=Next;
  }
  if(!Row.IsEmpty())Rows.Add({Row,DkRgb(16,16,16),false});
  Rows.Add({FString(),FLinearColor::White,false});
 }
 const bool Typing=bChatOpen&&ChatIdx<DkChatCount&&!DkChat[ChatIdx].bHero&&ChatT>.5f;
 if(Typing)Rows.Add({FString(TEXT("Саша печатает"))+FString::ChrN(1+int32(Clock*2.5f)%3,TEXT('.')),DkRgb(130,130,130),false});
 const int32 Fit=FMath::Max(1,int32((HH-12.f)/Step));
 const int32 First=FMath::Max(0,Rows.Num()-Fit);
 for(int32 I=First;I<Rows.Num();++I)if(!Rows[I].S.IsEmpty())Text(C,Rows[I].S,HX+10.f,HY+7.f+(I-First)*Step,Pix,Rows[I].Col,Rows[I].bBold);
 // the input line
 const float IY=Y+H-78.f;
 Rect(C,HX,IY,HW,40.f,FLinearColor::White);Frame(C,HX,IY,HW,40.f,WantsKeys()||WantsEnter()?DkRgb(40,150,30):DkRgb(130,150,120));
 const float TW=Text(C,Typed,HX+10.f,IY+11.f,Pix,DkRgb(16,16,16));
 if((WantsKeys()||WantsEnter())&&FMath::Fmod(Clock,1.f)<.55f)Rect(C,HX+12.f+TW,IY+9.f,2.f,20.f,DkRgb(16,16,16));
 const bool Ready=WantsEnter();
 Rect(C,X+W-118.f,Y+H-32.f,110.f,24.f,Ready?DkRgb(190,236,170):DkRgb(238,240,232));Frame(C,X+W-118.f,Y+H-32.f,110.f,24.f,Ready?DkRgb(40,150,30):DkRgb(150,156,140));
 Text(C,TEXT("Отправить"),X+W-102.f,Y+H-29.f,14.f,Ready?DkRgb(10,60,10):DkRgb(140,140,140));
 Spot(TEXT("send"),X+W-118.f,Y+H-32.f,110.f,24.f);
}

void ADvorDesktop::DrawPointer(UCanvas* C)
{
 const FVector2D P=Cursor;
 FCanvasTriangleItem Outer(P,P+FVector2D(0.f,19.f),P+FVector2D(13.f,13.f),GWhiteTexture);Outer.SetColor(FLinearColor::Black);C->DrawItem(Outer);
 FCanvasTriangleItem Inner(P+FVector2D(1.5f,3.5f),P+FVector2D(1.5f,15.5f),P+FVector2D(9.5f,11.8f),GWhiteTexture);Inner.SetColor(FLinearColor::White);C->DrawItem(Inner);
}

void ADvorDesktop::OnDraw(UCanvas* C,int32 W,int32 H)
{
 if(!C||!Font)return;
 ++Draws;
 if(Px<=1.f){float TW=0.f,TH=0.f;C->TextSize(Font,TEXT("Жg"),TW,TH,1.f,1.f);Px=FMath::Max(4.f,TH);}
 Spots.Reset();
 DrawDesktop(C);
 if(bMailOpen)DrawMail(C);
 if(bChatOpen)DrawChat(C);
 if(bUsed)DrawPointer(C);
}
