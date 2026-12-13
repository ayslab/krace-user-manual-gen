# 화면 폴더들의 spec.json → 좌표 채움 → 라벨 검사 → PPT. 사용: pwsh -File make_manual.ps1 ZA011M01 ZB021M01 ...
param([Parameter(ValueFromRemainingArguments)] [string[]]$Ids)
Set-Location $PSScriptRoot
foreach ($id in $Ids) {
  $dir = Get-ChildItem screens -Directory -Filter "$id*" | Select-Object -First 1
  if (-not $dir) { "## $id 폴더 없음"; continue }
  $f = Join-Path $dir.FullName 'spec.json'
  "## $($dir.Name)"
  python spec_fill.py $f | Select-Object -First 3
  python poc\preview_labels.py $f (Join-Path $dir.FullName '_build\preview.png') | Where-Object { $_ -notmatch '^saved' }
  python poc\build_manual.py $f
}
