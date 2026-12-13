# 다른 작업자 인계용 압축. 개인정보가 남은 원본 캡처는 빼고, 양식 원본은 넣고, 결과 이미지를 검사한다.
# 사용: pwsh -File handover_pack.ps1 [-Out 압축파일경로]
#   기본 출력: 작업 폴더 옆 user-manual-gen_인계_<시각>.zip
# 포함: 코드·문서·spec·history·.git, 모자이크 완료 회차(meta.json masked=true)만, 주메뉴 폴더 최종본 PPT, 양식 원본(_양식원본\)
# 제외: _scratch\, captures\(초기 POC), 모자이크 안 된 회차(meta 없거나 masked 아님), 화면별 output\·_build\(재생성), poc 이미지·PPT
param([string]$Out = "")
$ErrorActionPreference = "Stop"
$src = $PSScriptRoot
if (-not $Out) { $Out = Join-Path (Split-Path $src) ("user-manual-gen_인계_" + (Get-Date -Format "yyyyMMdd_HHmm") + ".zip") }
$template = Join-Path $HOME "Downloads\KSPO_SCM_S0211_사용자매뉴얼_탬플릿.pptx"
if (-not (Test-Path $template)) { throw "양식 원본 없음: $template" }

$masked = @{}   # 회차 폴더 → 모자이크 완료 여부
function Test-MaskedRun([string]$dir) {
  if (-not $masked.ContainsKey($dir)) {
    $m = Join-Path $dir "meta.json"
    $masked[$dir] = (Test-Path $m) -and [bool]((Get-Content $m -Raw -Encoding UTF8 | ConvertFrom-Json).masked)
  }
  $masked[$dir]
}

# 파일별 판정: 반환값이 빈 문자열이면 포함, 아니면 제외 사유
function Get-Skip([string]$rel) {
  $p = $rel -split '\\'
  if ($p[0] -in "_scratch", "captures", ".omc") { return "원본·임시" }
  if ($p -contains "__pycache__") { return "캐시" }
  if ($rel -like "*.zip") { return "압축" }
  if ($p[0] -eq "poc" -and $rel -notmatch '\.(py|json)$') { return "POC 이미지·PPT" }
  if ($p[0] -eq "screens" -and $p.Count -ge 3) {
    if ($p[2] -in "output", "_build" -or $p[2] -eq "preview_spec.png") { return "재생성 산출물" }
    if ($p[2] -eq "captures") {
      if ($p.Count -lt 5) { return "회차 밖 파일" }
      if (-not (Test-MaskedRun (Join-Path $src ($p[0..3] -join '\')))) { return "모자이크 안 된 회차" }
    }
  }
  return ""
}

$stage = Join-Path ([IO.Path]::GetTempPath()) ("umg_pack_" + [guid]::NewGuid().ToString("N"))
$root = Join-Path $stage "user-manual-gen"
$skipped = @{}
try {
  foreach ($f in Get-ChildItem $src -Recurse -File -Force) {
    $rel = $f.FullName.Substring($src.Length + 1)
    if ($rel -notlike ".git\*") {
      $why = Get-Skip $rel
      if ($why) { $skipped[$why] = 1 + [int]$skipped[$why]; continue }
    }
    $dst = Join-Path $root $rel
    New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
    Copy-Item -LiteralPath $f.FullName -Destination $dst -Force
  }
  New-Item -ItemType Directory -Force (Join-Path $root "_양식원본") | Out-Null
  Copy-Item -LiteralPath $template -Destination (Join-Path $root "_양식원본") -Force

  # 검사: 이미지는 [조회] 견본 또는 모자이크 완료 회차 안에만, PPT는 양식 원본·주메뉴 최종본만
  $bad = foreach ($f in Get-ChildItem $root -Recurse -File -Force -Include *.png, *.jpg, *.jpeg, *.bmp, *.pptx, *.ppt) {
    $rel = $f.FullName.Substring($root.Length + 1); $p = $rel -split '\\'
    $ok = if ($f.Extension -match 'pptx?$') {
      ($p[0] -eq "_양식원본") -or ($p[0] -eq "screens" -and $p.Count -eq 3 -and $p[2] -like "KSPO_SCM_S0211_사용자매뉴얼(*).pptx")
    } else {
      ($p[0] -eq "templates") -or ($p[0] -eq "screens" -and $p[2] -eq "captures" -and (Test-MaskedRun (Join-Path $src ($p[0..3] -join '\'))))
    }
    if (-not $ok) { $rel }
  }
  if ($bad) { throw "허용되지 않은 이미지·문서가 들어감(압축 중단):`n" + ($bad -join "`n") }

  if (Test-Path $Out) { Remove-Item -LiteralPath $Out -Force }
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  [IO.Compression.ZipFile]::CreateFromDirectory($root, $Out, [IO.Compression.CompressionLevel]::Optimal, $true)

  $all = Get-ChildItem $root -Recurse -File -Force
  $img = ($all | Where-Object Extension -in ".png", ".jpg").Count
  $ppt = ($all | Where-Object Extension -eq ".pptx").Count
  "압축 완료: $Out ({0:N1} MB)" -f ((Get-Item $Out).Length / 1MB)
  "포함: 파일 $($all.Count)개 (이미지 $img, PPT $ppt — 검사 통과)"
  "제외:"; $skipped.GetEnumerator() | Sort-Object Name | ForEach-Object { "  $($_.Name): $($_.Value)개" }
  $dirty = git -C $src status --porcelain
  if ($dirty) { "주의: 커밋 안 된 변경 $(@($dirty).Count)건 — 압축에는 현재 파일 그대로 들어감. 이력에 남기려면 먼저 커밋." }
} finally {
  Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
}
