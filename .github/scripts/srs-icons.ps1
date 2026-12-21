$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$source=[Drawing.Bitmap]::FromFile((Resolve-Path '.\flutter\assets\sotecno-logo.png'))
# Crop the actual red E in the official wordmark; no re-drawn logo.
$minX=$source.Width;$minY=$source.Height;$maxX=-1;$maxY=-1
for($y=0;$y -lt $source.Height;$y++){
  for($x=0;$x -lt $source.Width;$x++){
    $c=$source.GetPixel($x,$y)
    if($c.A -gt 128 -and $c.R -gt 120 -and $c.G -lt 90 -and $c.B -lt 90){
      $minX=[Math]::Min($minX,$x);$maxX=[Math]::Max($maxX,$x)
      $minY=[Math]::Min($minY,$y);$maxY=[Math]::Max($maxY,$y)
    }
  }
}
if($maxX -lt $minX){throw 'Official Sotecno red glyph not found'}
$icon=New-Object Drawing.Bitmap 256,256
$g=[Drawing.Graphics]::FromImage($icon)
$g.Clear([Drawing.Color]::FromArgb(244,247,250))
$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$crop=New-Object Drawing.Rectangle $minX,$minY,($maxX-$minX+1),($maxY-$minY+1)
$scale=[Math]::Min(208.0/$crop.Width,208.0/$crop.Height)
$w=[int]($crop.Width*$scale);$h=[int]($crop.Height*$scale)
$dest=New-Object Drawing.Rectangle ([int]((256-$w)/2)),([int]((256-$h)/2)),$w,$h
$g.DrawImage($source,$dest,$crop,[Drawing.GraphicsUnit]::Pixel)
$icon.Save((Join-Path (Get-Location) 'flutter\assets\icon.png'),[Drawing.Imaging.ImageFormat]::Png)
$frames=@()
foreach($size in @(16,24,32,48,64,128,256)){
  $frame=New-Object Drawing.Bitmap $size,$size
  $fg=[Drawing.Graphics]::FromImage($frame)
  $fg.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
  $fg.DrawImage($icon,0,0,$size,$size)
  $stream=New-Object IO.MemoryStream
  $frame.Save($stream,[Drawing.Imaging.ImageFormat]::Png)
  $frames+=,@{Size=$size;Data=$stream.ToArray()}
  $stream.Dispose();$fg.Dispose();$frame.Dispose()
}
$ico=New-Object IO.MemoryStream
$writer=New-Object IO.BinaryWriter($ico)
$writer.Write([uint16]0);$writer.Write([uint16]1);$writer.Write([uint16]$frames.Count)
$offset=6+16*$frames.Count
foreach($frame in $frames){
  $edge=if($frame.Size -eq 256){0}else{$frame.Size}
  $writer.Write([byte]$edge);$writer.Write([byte]$edge);$writer.Write([byte]0);$writer.Write([byte]0)
  $writer.Write([uint16]1);$writer.Write([uint16]32)
  $writer.Write([uint32]$frame.Data.Length);$writer.Write([uint32]$offset)
  $offset+=$frame.Data.Length
}
foreach($frame in $frames){$writer.Write([byte[]]$frame.Data)}
[IO.File]::WriteAllBytes((Join-Path (Get-Location) 'srs-official.ico'),$ico.ToArray())
foreach($path in @('res\icon.ico','res\tray-icon.ico','flutter\windows\runner\resources\app_icon.ico','flutter\assets\icon.ico')){
  Copy-Item -Force .\srs-official.ico $path
}
$hash=(Get-FileHash .\srs-official.ico -Algorithm SHA256).Hash.ToLower()
"SRS_ICON_SHA256=$hash" | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
$writer.Dispose();$ico.Dispose();$g.Dispose();$icon.Dispose();$source.Dispose()
Write-Output 'Official Sotecno icon resources prepared'
