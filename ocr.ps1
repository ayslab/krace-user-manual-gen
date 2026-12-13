# Windows OCR(한국어)로 이미지 글자를 줄 단위로 읽어 JSON 출력. Windows PowerShell 5.1 전용(pwsh 7은 WinRT 로드 실패).
# 사용: powershell.exe -NoProfile -File ocr.ps1 -Path <이미지.png> [-Scale 2]
# 출력: [{"text":..., "x":..., "y":..., "w":..., "h":...}]  좌표는 원본 이미지 픽셀
param([string]$Path, [double]$Scale = 2)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type -AssemblyName System.Drawing
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Foundation, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-Op($op, [Type]$t) { $task = $asTask.MakeGenericMethod($t).Invoke($null, @($op)); $task.Wait(-1) | Out-Null; $task.Result }

# 작은 글씨 인식률을 위해 확대본을 임시로 만든다
$src = [System.Drawing.Image]::FromFile((Resolve-Path $Path))
$w = [int]($src.Width * $Scale); $h = [int]($src.Height * $Scale)
$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.InterpolationMode = 'HighQualityBicubic'; $g.DrawImage($src, 0, 0, $w, $h); $g.Dispose(); $src.Dispose()
$tmp = [System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), "ocr_$([guid]::NewGuid()).png")
$bmp.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
try {
    $file = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmp)) ([Windows.Storage.StorageFile])
    $stream = Wait-Op ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $dec = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $sb = Wait-Op ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage((New-Object Windows.Globalization.Language 'ko'))
    $res = Wait-Op ($eng.RecognizeAsync($sb)) ([Windows.Media.Ocr.OcrResult])
    $stream.Dispose()
    $out = foreach ($ln in $res.Lines) {
        $ws = $ln.Words
        $x1 = ($ws | ForEach-Object { $_.BoundingRect.X } | Measure-Object -Minimum).Minimum
        $y1 = ($ws | ForEach-Object { $_.BoundingRect.Y } | Measure-Object -Minimum).Minimum
        $x2 = ($ws | ForEach-Object { $_.BoundingRect.X + $_.BoundingRect.Width } | Measure-Object -Maximum).Maximum
        $y2 = ($ws | ForEach-Object { $_.BoundingRect.Y + $_.BoundingRect.Height } | Measure-Object -Maximum).Maximum
        [pscustomobject]@{ text = $ln.Text; x = [int]($x1 / $Scale); y = [int]($y1 / $Scale); w = [int](($x2 - $x1) / $Scale); h = [int](($y2 - $y1) / $Scale) }
    }
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    ConvertTo-Json @($out) -Compress
} finally { Remove-Item $tmp -ErrorAction SilentlyContinue }
