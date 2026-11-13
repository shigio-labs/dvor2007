param([string[]]$Files)
Add-Type -AssemblyName System.Drawing
foreach($f in $Files){
  $b=[System.Drawing.Bitmap]::FromFile($f); $n=0; $sum=0; $clip=0; $dark=0; $hist=@(0)*8
  for($y=0;$y -lt $b.Height;$y+=6){ for($x=0;$x -lt $b.Width;$x+=6){ $c=$b.GetPixel($x,$y); $l=0.2126*$c.R+0.7152*$c.G+0.0722*$c.B; $sum+=$l; $n++; if($l -ge 250){$clip++}; if($l -lt 12){$dark++}; $hist[[int][math]::Floor($l/32)]++ } }
  "{0,-34} mean={1,5:n1} clip%={2,5:n2} dark%={3,5:n1} hist={4}" -f (Split-Path $f -Leaf),($sum/$n),(100*$clip/$n),(100*$dark/$n),(($hist | % { [int](100*$_/$n) }) -join '/')
  $b.Dispose()
}
