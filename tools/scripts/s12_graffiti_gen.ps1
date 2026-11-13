param($dst)
Add-Type -AssemblyName System.Drawing
$rnd=[System.Random]::new(2007)
function NewBmp($w,$h){ $b=[System.Drawing.Bitmap]::new($w,$h,[System.Drawing.Imaging.PixelFormat]::Format32bppArgb); $g=[System.Drawing.Graphics]::FromImage($b); $g.SmoothingMode='AntiAlias'; $g.TextRenderingHint='AntiAliasGridFit'; $g.Clear([System.Drawing.Color]::FromArgb(0,0,0,0)); return @($b,$g) }
function TextPath($lines,$font,$size,$w,$h,$rot){
  $p=[System.Drawing.Drawing2D.GraphicsPath]::new()
  $ff=[System.Drawing.FontFamily]::new($font)
  $y=0; foreach($ln in $lines){ $p.AddString($ln,$ff,[int][System.Drawing.FontStyle]::Bold,$size,([System.Drawing.PointF]::new(0,$y)),[System.Drawing.StringFormat]::GenericTypographic); $y+=$size*1.15 }
  $bb=$p.GetBounds(); $m=[System.Drawing.Drawing2D.Matrix]::new()
  $sc=[Math]::Min(($w*0.86)/$bb.Width,($h*0.80)/$bb.Height)
  $m.Translate($w/2,$h/2); $m.Rotate($rot); $m.Scale($sc,$sc); $m.Translate(-($bb.X+$bb.Width/2),-($bb.Y+$bb.Height/2))
  $p.Transform($m); return $p }
function Spray($name,$lines,$font,$col,$rot,$w=1024,$h=512,$drips=$true){
  $b,$g=NewBmp $w $h; $p=TextPath $lines $font 120 $w $h $rot
  for($i=0;$i -lt 7;$i++){ $m=[System.Drawing.Drawing2D.Matrix]::new(); $m.Translate(($rnd.NextDouble()-0.5)*5,($rnd.NextDouble()-0.5)*5); $q=$p.Clone(); $q.Transform($m)
    $pen=[System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(40,$col.R,$col.G,$col.B),9+$i*1.5); $pen.LineJoin='Round'; $g.DrawPath($pen,$q) }
  $g.FillPath(([System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(235,$col.R,$col.G,$col.B))),$p)
  if($drips){ $bb=$p.GetBounds(); for($i=0;$i -lt 9;$i++){ $x=$bb.X+$rnd.NextDouble()*$bb.Width; $y0=$bb.Y+$bb.Height*(0.55+$rnd.NextDouble()*0.4); if(-not $p.IsVisible($x,$y0-6)){continue}; $len=20+$rnd.NextDouble()*70
      $lg=[System.Drawing.Drawing2D.LinearGradientBrush]::new(([System.Drawing.PointF]::new($x,$y0)),([System.Drawing.PointF]::new($x,$y0+$len)),[System.Drawing.Color]::FromArgb(220,$col.R,$col.G,$col.B),[System.Drawing.Color]::FromArgb(0,$col.R,$col.G,$col.B))
      $g.FillRectangle($lg,[float]($x-1.6),[float]$y0,[float]3.2,[float]$len) } }
  $g.Dispose(); $b.Save("$dst\$name.png",[System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose() }
function Marker($name,$lines,$font,$col,$rot,$w=1024,$h=512,$heart=$false){
  $b,$g=NewBmp $w $h; $p=TextPath $lines $font 110 $w $h $rot
  $pen=[System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(230,$col.R,$col.G,$col.B),3.5); $pen.LineJoin='Round'
  $g.FillPath(([System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(215,$col.R,$col.G,$col.B))),$p); $g.DrawPath($pen,$p)
  if($heart){ $bb=$p.GetBounds(); $hx=$bb.Right-30; $hy=$bb.Top-10; $hs=70; $hp=[System.Drawing.Drawing2D.GraphicsPath]::new()
    $hp.AddBezier($hx,$hy+$hs*0.3,$hx,$hy,$hx-$hs*0.5,$hy,$hx-$hs*0.5,$hy+$hs*0.3); $hp.AddBezier($hx-$hs*0.5,$hy+$hs*0.3,$hx-$hs*0.5,$hy+$hs*0.6,$hx,$hy+$hs*0.75,$hx,$hy+$hs); $hp.AddBezier($hx,$hy+$hs,$hx,$hy+$hs*0.75,$hx+$hs*0.5,$hy+$hs*0.6,$hx+$hs*0.5,$hy+$hs*0.3); $hp.AddBezier($hx+$hs*0.5,$hy+$hs*0.3,$hx+$hs*0.5,$hy,$hx,$hy,$hx,$hy+$hs*0.3)
    $hpen=[System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(235,200,25,30),6); $g.DrawPath($hpen,$hp) }
  $g.Dispose(); $b.Save("$dst\$name.png",[System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose() }
function Scratch($name,$lines,$font,$rot,$w=1024,$h=512){
  $b,$g=NewBmp $w $h; $p=TextPath $lines $font 110 $w $h $rot
  $pen=[System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(200,215,212,200),4); $pen.DashPattern=@(3,1.2,5,0.8); $g.DrawPath($pen,$p)
  $pen2=[System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(120,60,55,50),2); $m=[System.Drawing.Drawing2D.Matrix]::new(); $m.Translate(1.5,2); $q=$p.Clone(); $q.Transform($m); $g.DrawPath($pen2,$q)
  $g.Dispose(); $b.Save("$dst\$name.png",[System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose() }
function Notice($name,$title,$body,$w=600,$h=800,$tint=@(238,232,214)){
  $b,$g=NewBmp $w $h
  $g.FillRectangle(([System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(255,$tint[0],$tint[1],$tint[2]))),8,8,$w-16,$h-16)
  for($i=0;$i -lt 2500;$i++){ $x=$rnd.Next(8,$w-8); $y=$rnd.Next(8,$h-8); $v=$rnd.Next(-18,8); $c=[System.Drawing.Color]::FromArgb(60,[Math]::Max(0,[Math]::Min(255,$tint[0]+$v)),[Math]::Max(0,[Math]::Min(255,$tint[1]+$v)),[Math]::Max(0,[Math]::Min(255,$tint[2]+$v))); $g.FillRectangle(([System.Drawing.SolidBrush]::new($c)),$x,$y,3,3) }
  $tape=[System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(150,225,215,170)); $g.FillRectangle($tape,20,0,110,38); $g.FillRectangle($tape,$w-130,0,110,38)
  $ink=[System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(255,25,25,30))
  $sf=[System.Drawing.StringFormat]::new(); $sf.Alignment='Center'
  $g.DrawString($title,([System.Drawing.Font]::new('Times New Roman',44,[System.Drawing.FontStyle]::Bold)),$ink,([System.Drawing.RectangleF]::new(30,60,$w-60,120)),$sf)
  $g.DrawString($body,([System.Drawing.Font]::new('Times New Roman',28)),$ink,([System.Drawing.RectangleF]::new(40,190,$w-80,$h-230)))
  $g.Dispose(); $b.Save("$dst\$name.png",[System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose() }
$C=[System.Drawing.Color]
Spray 'T_S12G_TsoiZhiv' @('ЦОЙ ЖИВ!') 'Impact' $C::FromArgb(20,20,22) -4
Spray 'T_S12G_Kino' @('КИНО') 'Arial Black' $C::FromArgb(25,25,28) 3
Spray 'T_S12G_Spartak' @('СПАРТАК','ЧЕМПИОН') 'Impact' $C::FromArgb(190,20,25) -6
Spray 'T_S12G_Zenit' @('ЗЕНИТ') 'Arial Black' $C::FromArgb(25,70,170) 5
Spray 'T_S12G_KiSh' @('КиШ') 'Impact' $C::FromArgb(30,30,30) -8 512 512
Spray 'T_S12G_Alisa' @('АЛИСА') 'Impact' $C::FromArgb(150,20,20) 2
Spray 'T_S12G_DDT' @('ДДТ') 'Arial Black' $C::FromArgb(40,40,45) -3 768 512
Marker 'T_S12G_SashaLena' @('Саша + Лена','= любовь') 'Segoe Print' $C::FromArgb(170,25,35) -5 1024 512 $true
Marker 'T_S12G_Vasya' @('Здесь был Вася') 'Segoe Script' $C::FromArgb(30,40,120) 4
Marker 'T_S12G_Svetka' @('Светка','2-14-37') 'Ink Free' $C::FromArgb(25,25,25) -3 768 512
Marker 'T_S12G_Dimon' @('Димон, верни','кассету!') 'Comic Sans MS' $C::FromArgb(20,90,40) 6
Marker 'T_S12G_Tanya' @('Таня, я тебя','люблю') 'Segoe Print' $C::FromArgb(40,40,140) -4
Marker 'T_S12G_Hoy' @('ХОЙ!') 'Impact' $C::FromArgb(30,30,30) 7 512 512
Marker 'T_S12G_Mnogotochie' @('Многоточие') 'Ink Free' $C::FromArgb(35,35,40) -2
Marker 'T_S12G_Year' @('Миша','2007') 'Comic Sans MS' $C::FromArgb(110,60,20) 3 512 512
Scratch 'T_S12G_ScratchLyosha' @('Лёха + Катя') 'Segoe Script' -3
Scratch 'T_S12G_ScratchKino' @('Кино') 'Ink Free' 4 512 512
Spray 'T_S12G_Rayon' @('5-й район') 'Impact' $C::FromArgb(25,25,25) -2
Notice 'T_S12N_Water' 'ОБЪЯВЛЕНИЕ' "Уважаемые жильцы!`n`n15 ноября с 9:00 до 18:00 будет отключена горячая вода в связи с ремонтом теплотрассы.`n`nПриносим извинения.`n`nЖЭУ № 3"
Notice 'T_S12N_Cat' 'ПОТЕРЯЛАСЬ КОШКА' "Рыжая, пушистая, зовут Мурка. Пропала 2 ноября во дворе.`n`nНашедшего просим позвонить:`n2-31-45 (Нина Петровна)`n`nВознаграждение!" 600 800 @(244,240,228)
Notice 'T_S12N_Meeting' 'СОБРАНИЕ ЖИЛЬЦОВ' "В четверг в 19:00 у 1-го подъезда.`n`nПовестка: ремонт крыши, установка домофона, уборка подъезда.`n`nЯвка обязательна!`n`nСтарший по дому" 600 800 @(232,236,240)
Notice 'T_S12N_Trash' 'НЕ МУСОРИТЬ!' "Убедительная просьба не оставлять мусор у мусоропровода и не курить в подъезде.`n`nСоблюдайте чистоту!`n`nСовет дома" 600 800 @(240,228,206)
Notice 'T_S12N_Repair' 'РЕМОНТ КВАРТИР' "Обои, плитка, сантехника, электрика.`n`nБыстро, недорого, качественно.`n`nТел. 8-917-***-**-**`n`nСпросить Сергея" 600 800 @(250,248,240)
ls $dst | % { "{0} {1:N0}KB" -f $_.Name,($_.Length/1KB) }

