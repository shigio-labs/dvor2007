param([string[]]$Files)
Add-Type -AssemblyName System.Drawing
foreach($f in $Files){
  $bmp=[System.Drawing.Bitmap]::FromFile($f); $sum=0.0; $n=0; $dark=0; $bright=0
  for($y=0;$y -lt $bmp.Height;$y+=8){ for($x=0;$x -lt $bmp.Width;$x+=8){ $c=$bmp.GetPixel($x,$y); $l=0.2126*$c.R+0.7152*$c.G+0.0722*$c.B; $sum+=$l; $n++; if($l -lt 12){$dark++}; if($l -gt 245){$bright++} } }
  "{0}  {1}x{2}  mean_luma={3:N1}  <12:{4:P0}  >245:{5:P0}" -f (Split-Path $f -Leaf),$bmp.Width,$bmp.Height,($sum/$n),($dark/$n),($bright/$n); $bmp.Dispose() }