#pragma once
#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "DvorHUD.generated.h"

class UTexture2D;

/**
 * Stage 37: the HUD is pictures only - no words and no numbers.
 *  - bottom left: a heart with ten segments (health), a thin line under it (stamina, only while it is spent),
 *    a paw with a thin bar («Гармония»);
 *  - bottom right: beer bottles in the colours of their brands, vice signs with a ring for the time left,
 *    ammunition as ticks (30 in two rows) and magazines;
 *  - middle: the key cap of the action with its pictogram and a ring for hold progress (E, F for the finisher, C ...);
 *  - the legend of keys (pictures) for a few seconds after a change, or while Tab is held;
 *  - captivity: a swinging pendulum on a coloured arc with the A and D key caps;
 *  - the awakening: eyelids; screen blood: small sprays along the edges only.
 * Words stay where they are speech or a title: subtitles, title cards, the shop counter panel, the hero's short thoughts.
 * The objective at the top is drawn by `dvor.hud.objective`: 0 text always, 1 text for a few seconds then a pictogram,
 * 2 pictogram and a direction mark, 3 nothing.
 */
UCLASS()
class DVOR2007_API ADvorHUD : public AHUD
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
	/** Automation: what the last frame drew. MainText counts words/numbers of the status HUD (must stay 0). */
	static int32 LastIcons;
	static int32 LastMainText;
	static int32 LastSpeechText;
	/** Automation: the closest any blood drop came to the middle of the frame (1 = the border of the clean zone). */
	static float MinSplatCenter;
protected:
	UPROPERTY(Transient) TObjectPtr<UTexture2D> Atlas;
	int32 Icons = 0, MainText = 0, SpeechText = 0;
	float KawaiiMax = 0.f, LegendW = 0.f;
	void Icon(int32 Id, float CX, float CY, float Size, const FLinearColor& Tint, float RotationDeg = 0.f);
	void Arc(float CX, float CY, float Radius, float Thick, float FromDeg, float ToDeg, const FLinearColor& Col);
	void Ring(float CX, float CY, float Radius, float Thick, float Frac, const FLinearColor& Col, const FLinearColor& Back);
	void KeyPrompt(float CX, float CY, float Size, int32 Key, int32 Pic, float RingFrac, const FLinearColor& RingCol, float Alpha);
	void Words(const FString& S, const FLinearColor& Col, float X, float Y, class UFont* Font, float Scale, bool bSpeech);
	void WordsCentered(const FString& S, float Y, float Scale, const FLinearColor& Col, bool bSpeech);
};
