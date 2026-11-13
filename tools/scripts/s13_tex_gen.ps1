param($dstG='D:\dvor2007_work\s13\graffiti',$dstT='D:\dvor2007_work\s13\tex')
$gen=Get-Content D:\dvor2007_work\scripts\s12_graffiti_gen.ps1 -Raw -Encoding utf8
# reuse helper functions only (everything before the first call line)
$helpers=$gen.Substring(0,$gen.IndexOf('$C=[System.Drawing.Color]'))
$dst=$dstG
Invoke-Expression ($helpers -replace '^param\(\$dst\)','')
function Claw($name,$w=512,$h=512){
  $b,$g=NewBmp $w $h
  for($k=0;$k -lt 4;$k++){ $x0=110+$k*70+$rnd.Next(-8,8); $pts=@(); for($t=0;$t -le 10;$t++){ $pts+=[System.Drawing.PointF]::new([float]($x0+$t*9+[Math]::Sin($t*0.6)*6),[float](70+$t*36)) }
    $pen=[System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(215,225,220,205),[float](9-$k*0.6)); $pen.StartCap='Triangle'; $pen.EndCap='Triangle'; $g.DrawCurve($pen,[System.Drawing.PointF[]]$pts)
    $pen2=[System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(150,45,38,32),2.5); $q=$pts|%{[System.Drawing.PointF]::new($_.X+3,$_.Y+2)}; $g.DrawCurve($pen2,[System.Drawing.PointF[]]$q) }
  $g.Dispose(); $b.Save("$dst\$name.png",[System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose() }
$C=[System.Drawing.Color]
Spray 'T_S12G_TsoiZhiv' @('ЦОЙ ЖИВ,','А ЛИФТ — НЕТ') 'Impact' $C::FromArgb(20,20,22) -4
Spray 'T_S12G_Kino' @('ТУТ НЕ ЛОВИТ') 'Arial Black' $C::FromArgb(25,25,28) 3
Spray 'T_S12G_Spartak' @('ЗЕНИТ — ЧЕМПИОН','(наконец-то)') 'Impact' $C::FromArgb(30,80,175) -6
Spray 'T_S12G_Zenit' @('СПАРТАК,','ГДЕ КУБОК?') 'Arial Black' $C::FromArgb(185,25,30) 5
Spray 'T_S12G_KiSh' @('ПРЕВЕД!') 'Impact' $C::FromArgb(30,30,30) -8 512 512
Spray 'T_S12G_Alisa' @('АФФТАР ЖЖОТ') 'Impact' $C::FromArgb(150,20,20) 2
Spray 'T_S12G_DDT' @('ЗАЧОТ') 'Arial Black' $C::FromArgb(40,40,45) -3 768 512
Marker 'T_S12G_SashaLena' @('Саша + Лена','(было)') 'Segoe Print' $C::FromArgb(170,25,35) -5 1024 512 $true
Marker 'T_S12G_Vasya' @('Вася, верни зарядку','от моторолы!') 'Segoe Script' $C::FromArgb(30,40,120) 4
Marker 'T_S12G_Svetka' @('Светка,','ответь в аське!') 'Ink Free' $C::FromArgb(25,25,25) -3 768 512
Marker 'T_S12G_Dimon' @('Димон, верни диск,','«Бумер» не твой!') 'Comic Sans MS' $C::FromArgb(20,90,40) 6
Marker 'T_S12G_Tanya' @('Кто курит в лифте —','у того хвост вырастет') 'Segoe Print' $C::FromArgb(40,40,140) -4
Marker 'T_S12G_Hoy' @('ОНИ','СЛЫШАТ') 'Impact' $C::FromArgb(30,30,30) 7 512 512
Marker 'T_S12G_Mnogotochie' @('не корми того,','кто скребётся') 'Ink Free' $C::FromArgb(35,35,40) -2
Marker 'T_S12G_Year' @('5 этаж','опять воет') 'Comic Sans MS' $C::FromArgb(110,60,20) 3 512 512
Scratch 'T_S12G_ScratchLyosha' @('тут был Лёха. И что?') 'Segoe Script' -3
Claw 'T_S12G_ScratchKino'
Spray 'T_S12G_Rayon' @('ВЕРНИТЕ ЛАМПОЧКУ!') 'Impact' $C::FromArgb(25,25,25) -2
Notice 'T_S12N_Water' 'ВНИМАНИЕ' "Уважаемые жильцы!`n`nС 1 по 21 июля горячей воды не будет: плановая опрессовка.`n`nЖЭУ № 3`n`n(ручкой: «как и в прошлом году, и в позапрошлом»)"
Notice 'T_S12N_Cat' 'ПРОПАЛА КОШКА' "Рыжая, пушистая, зовут Мурка. Пропала во вторник ночью.`n`nЭто уже третья кошка в нашем доме за месяц.`n`nКто что-то видел — 2-31-45, Нина Петровна" 600 800 @(244,240,228)
Notice 'T_S12N_Meeting' 'СОБРАНИЕ ЖИЛЬЦОВ' "В пятницу в 19:00 у 1-го подъезда.`n`nПовестка:`n1. Домофон (опять)`n2. Кто воет по ночам на 5-м этаже`n3. Царапины на двери подвала`n`nСтарший по дому" 600 800 @(232,236,240)
Notice 'T_S12N_Trash' 'СОСЕДУ ИЗ КВ. 6' "Ваши «Руки Вверх» слышно до 9-го этажа.`n`nИ хватит выставлять мусор на площадку — он к утру разодран.`n`nИмейте совесть.`nСоседи" 600 800 @(240,228,206)
Notice 'T_S12N_Repair' 'КОМПЬЮТЕРНАЯ ПОМОЩЬ' "Установка Windows XP, антивирус, интернет (ADSL), аська, диски.`n`nНедорого, быстро.`n`nСпросить Колю, кв. 12.`nПосле 18:00" 600 800 @(250,248,240)
# ---------- silhouettes (black, alpha), carpet, linoleum
$dst=$dstT
function Fill($g,$a=255){ return [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb($a,8,8,10)) }
function Sil($name,$draw,$w=512,$h=512){ $b,$g=NewBmp $w $h; & $draw $g; $g.Dispose(); $b.Save("$dst\$name.png",[System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose() }
function Torso($g,$cx,$top,$sw,$h){ $p=[System.Drawing.Drawing2D.GraphicsPath]::new(); $p.AddBezier($cx-$sw*0.35,$top,$cx-$sw*0.6,$top+10,$cx-$sw*0.55,$top+40,$cx-$sw*0.55,$top+90); $p.AddLine($cx-$sw*0.55,$top+90,$cx-$sw*0.5,$h); $p.AddLine($cx-$sw*0.5,$h,$cx+$sw*0.5,$h); $p.AddLine($cx+$sw*0.5,$h,$cx+$sw*0.55,$top+90); $p.AddBezier($cx+$sw*0.55,$top+90,$cx+$sw*0.55,$top+40,$cx+$sw*0.6,$top+10,$cx+$sw*0.35,$top); $p.CloseFigure(); $g.FillPath((Fill $g),$p) }
Sil 'T_S13_Sil_Man' { param($g) $g.FillEllipse((Fill $g),206,70,100,128); $g.FillRectangle((Fill $g),236,180,40,40); Torso $g 256 210 300 512 }
Sil 'T_S13_Sil_WomanBun' { param($g) $g.FillEllipse((Fill $g),212,90,90,116); $g.FillEllipse((Fill $g),236,50,44,44); $g.FillRectangle((Fill $g),240,190,32,36); Torso $g 256 220 250 512 }
Sil 'T_S13_Sil_Babushka' { param($g) $p=[System.Drawing.Drawing2D.GraphicsPath]::new(); $p.AddBezier(256,60,180,70,170,170,190,230); $p.AddLine(190,230,322,230); $p.AddBezier(322,230,342,170,332,70,256,60); $g.FillPath((Fill $g),$p); $g.FillPolygon((Fill $g),[System.Drawing.PointF[]]@([System.Drawing.PointF]::new(200,215),[System.Drawing.PointF]::new(312,215),[System.Drawing.PointF]::new(300,260),[System.Drawing.PointF]::new(212,260))); Torso $g 256 240 290 512 }
Sil 'T_S13_Sil_Profile' { param($g) $g.FillEllipse((Fill $g),200,80,104,126); $g.FillPolygon((Fill $g),[System.Drawing.PointF[]]@([System.Drawing.PointF]::new(300,140),[System.Drawing.PointF]::new(322,160),[System.Drawing.PointF]::new(298,172))); $g.FillRectangle((Fill $g),232,190,40,40); Torso $g 250 215 230 512; $g.FillRectangle((Fill $g),300,300,90,30); $g.FillRectangle((Fill $g),372,262,34,52) }
Sil 'T_S13_Sil_Couple' { param($g) $g.FillEllipse((Fill $g),120,110,84,108); Torso $g 162 230 200 512; $g.FillEllipse((Fill $g),300,80,96,120); Torso $g 348 215 240 512 }
Sil 'T_S13_Sil_Armchair' { param($g) $g.FillEllipse((Fill $g),218,210,76,92); $p=[System.Drawing.Drawing2D.GraphicsPath]::new(); $p.AddArc(110,260,292,180,180,180); $p.AddLine(402,350,402,512); $p.AddLine(402,512,110,512); $p.CloseFigure(); $g.FillPath((Fill $g),$p) }
Sil 'T_S13_Sil_Cat' { param($g) $g.FillEllipse((Fill $g),190,330,140,182); $g.FillEllipse((Fill $g),208,250,104,96); $g.FillPolygon((Fill $g),[System.Drawing.PointF[]]@([System.Drawing.PointF]::new(212,280),[System.Drawing.PointF]::new(216,222),[System.Drawing.PointF]::new(250,262))); $g.FillPolygon((Fill $g),[System.Drawing.PointF[]]@([System.Drawing.PointF]::new(308,280),[System.Drawing.PointF]::new(304,222),[System.Drawing.PointF]::new(270,262))); $pen=[System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(255,8,8,10),18); $pen.StartCap='Round'; $pen.EndCap='Round'; $g.DrawBezier($pen,320,490,400,500,420,430,380,380) }
Sil 'T_S13_Sil_Eared' { param($g) $g.FillEllipse((Fill $g),204,96,104,124); $g.FillPolygon((Fill $g),[System.Drawing.PointF[]]@([System.Drawing.PointF]::new(210,140),[System.Drawing.PointF]::new(196,20),[System.Drawing.PointF]::new(250,108))); $g.FillPolygon((Fill $g),[System.Drawing.PointF[]]@([System.Drawing.PointF]::new(302,140),[System.Drawing.PointF]::new(316,20),[System.Drawing.PointF]::new(262,108))); $g.FillPolygon((Fill $g),[System.Drawing.PointF[]]@([System.Drawing.PointF]::new(230,200),[System.Drawing.PointF]::new(256,232),[System.Drawing.PointF]::new(282,200))); $g.FillRectangle((Fill $g),236,200,40,40); Torso $g 256 228 270 512 }
Sil 'T_S13_Sil_Smoker' { param($g) $g.FillEllipse((Fill $g),96,40,74,92); $g.FillRectangle((Fill $g),116,120,34,30); $p=[System.Drawing.Drawing2D.GraphicsPath]::new(); $p.AddBezier(90,150,60,160,62,200,64,260); $p.AddLine(64,260,72,560); $p.AddLine(72,560,80,760); $p.AddLine(80,760,190,760); $p.AddLine(190,760,196,560); $p.AddLine(196,560,200,260); $p.AddBezier(200,260,204,200,200,160,176,150); $p.CloseFigure(); $g.FillPath((Fill $g),$p); $pen=[System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(255,8,8,10),24); $pen.StartCap='Round'; $pen.EndCap='Round'; $g.DrawLines($pen,[System.Drawing.PointF[]]@([System.Drawing.PointF]::new(186,180),[System.Drawing.PointF]::new(214,260),[System.Drawing.PointF]::new(178,120))) } 256 768
# carpet: burgundy field, medallion, borders (own procedural design)
$w=1024;$h=768; $b,$g=NewBmp $w $h
$g.Clear($C::FromArgb(255,110,18,24))
function RectF($x,$y,$ww,$hh,$c){ $g.FillRectangle(([System.Drawing.SolidBrush]::new($c)),[float]$x,[float]$y,[float]$ww,[float]$hh) }
RectF 0 0 $w $h ($C::FromArgb(255,52,22,26)); RectF 30 30 ($w-60) ($h-60) $C::FromArgb(255,170,120,60); RectF 46 46 ($w-92) ($h-92) $C::FromArgb(255,28,34,70); RectF 90 90 ($w-180) ($h-180) $C::FromArgb(255,150,24,30)
for($i=0;$i -lt 40;$i++){ $x=46+$i*($w-92)/40; $g.FillPolygon(([System.Drawing.SolidBrush]::new($C::FromArgb(255,200,160,80))),[System.Drawing.PointF[]]@([System.Drawing.PointF]::new($x,68),[System.Drawing.PointF]::new($x+11,56),[System.Drawing.PointF]::new($x+22,68),[System.Drawing.PointF]::new($x+11,80))); $g.FillPolygon(([System.Drawing.SolidBrush]::new($C::FromArgb(255,200,160,80))),[System.Drawing.PointF[]]@([System.Drawing.PointF]::new($x,$h-68),[System.Drawing.PointF]::new($x+11,$h-56),[System.Drawing.PointF]::new($x+22,$h-68),[System.Drawing.PointF]::new($x+11,$h-80))) }
for($i=0;$i -lt 30;$i++){ $y=46+$i*($h-92)/30; foreach($x in 68,($w-68)){ $g.FillEllipse(([System.Drawing.SolidBrush]::new($C::FromArgb(255,200,160,80))),[float]($x-8),[float]($y+2),16,16) } }
$cx=$w/2;$cy=$h/2
foreach($s in @(@(300,$C::FromArgb(255,28,34,70)),@(250,$C::FromArgb(255,200,150,70)),@(220,$C::FromArgb(255,120,16,22)),@(150,$C::FromArgb(255,230,200,140)),@(110,$C::FromArgb(255,28,34,70)),@(55,$C::FromArgb(255,190,40,40)))){ $r=$s[0]; $g.FillPolygon(([System.Drawing.SolidBrush]::new($s[1])),[System.Drawing.PointF[]]@([System.Drawing.PointF]::new($cx,$cy-$r*0.75),[System.Drawing.PointF]::new($cx+$r,$cy),[System.Drawing.PointF]::new($cx,$cy+$r*0.75),[System.Drawing.PointF]::new($cx-$r,$cy))) }
foreach($q in @(@(180,180),@(($w-180),180),@(180,($h-180)),@(($w-180),($h-180)))){ for($r=70;$r -gt 10;$r-=20){ $c=if(($r/20)%2 -lt 1){$C::FromArgb(255,28,34,70)}else{$C::FromArgb(255,200,150,70)}; $g.FillPolygon(([System.Drawing.SolidBrush]::new($c)),[System.Drawing.PointF[]]@([System.Drawing.PointF]::new($q[0],$q[1]-$r),[System.Drawing.PointF]::new($q[0]+$r,$q[1]),[System.Drawing.PointF]::new($q[0],$q[1]+$r),[System.Drawing.PointF]::new($q[0]-$r,$q[1]))) } }
for($i=0;$i -lt 60000;$i++){ $x=$rnd.Next(0,$w); $y=$rnd.Next(0,$h); $v=$rnd.Next(0,40); $g.FillRectangle(([System.Drawing.SolidBrush]::new($C::FromArgb(40,$v,$v,$v))),$x,$y,2,2) }
$g.Dispose(); $b.Save("$dst\T_S13_CarpetWall.png",[System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose()
# linoleum: "parquet imitation" brown planks, tileable 512
$w=512; $b,$g=NewBmp $w $w; $g.Clear($C::FromArgb(255,128,82,48))
for($r=0;$r -lt 8;$r++){ for($k=0;$k -lt 4;$k++){ $x=$k*128; $y=$r*64; $v=$rnd.Next(-22,18); RectF $x $y 128 64 ($C::FromArgb(255,[int][Math]::Max(0,128+$v),[int][Math]::Max(0,82+$v*0.7),[int][Math]::Max(0,48+$v*0.5))); $pen=[System.Drawing.Pen]::new($C::FromArgb(90,60,36,20),1)
  for($l=0;$l -lt 6;$l++){ $yy=$y+6+$l*10+$rnd.Next(-2,2); $g.DrawBezier($pen,[float]$x,[float]$yy,[float]($x+40),[float]($yy+$rnd.Next(-4,4)),[float]($x+90),[float]($yy+$rnd.Next(-4,4)),[float]($x+128),[float]$yy) }
  $g.DrawRectangle(([System.Drawing.Pen]::new($C::FromArgb(160,45,26,14),2)),$x,$y,128,64) } }
for($i=0;$i -lt 20000;$i++){ $x=$rnd.Next(0,$w); $y=$rnd.Next(0,$w); $g.FillRectangle(([System.Drawing.SolidBrush]::new($C::FromArgb(25,255,240,220))),$x,$y,1,1) }
$g.Dispose(); $b.Save("$dst\T_S13_Linoleum.png",[System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose()
ls $dstG,$dstT | % { "{0} {1:N0}KB" -f $_.Name,($_.Length/1KB) }


