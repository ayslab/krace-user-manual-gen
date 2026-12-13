# push 전 검사: git이 관리하는 파일(커밋된 HEAD)에 이미지·PPT·민감 문자열이 없는지 확인. 통과해야 git push.
# 사용: pwsh -File check_publish.ps1      (종료코드 0 = 통과)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
# 허용: templates/의 [조회] 견본 png·양식 원본 pptx만. 그 외 png/jpg/pptx/pdf 등은 금지
$badFile = '\.(jpe?g|bmp|gif|pptx?|pdf|xlsx?|docx?|zip)$|\.png$'
$okFile = '^templates/[^/]+\.(png|pptx)$'
# 민감 문자열: 기관 도메인, 이메일, 전화번호, IP, 사용자 폴더 절대경로
$deny = '\.or\.kr|\.go\.kr|[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}|01[016789]-?\d{3,4}-?\d{4}|\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b|[A-Za-z]:\\Users\\'
$okText = 'noreply@anthropic\.com|@users\.noreply\.github\.com'

$files = @(git ls-tree -r --name-only HEAD)
$hits = @()
foreach ($f in $files) {
  if ($f -match $badFile -and $f -notmatch $okFile) { $hits += "금지 파일: $f"; continue }
  if ($f -match '\.(png|pptx)$') { continue }   # 바이너리(양식 pptx 글자는 2026-12-13 확인: 민감정보 없음)
  $n = 0
  foreach ($line in (git show "HEAD:$f") -split "`n") {
    $n++
    if ($line -match $deny -and $line -notmatch $okText) { $hits += "{0}:{1}: {2}" -f $f, $n, $line.Trim() }
  }
}
if (git status --porcelain) { "참고: 커밋 안 된 변경이 있음(검사는 커밋된 HEAD 기준)" }
if ($hits) { "검사 실패 — push 하지 말 것:"; $hits; exit 1 }
"검사 통과: 파일 $($files.Count)개 (이미지·PPT·민감 문자열 없음)"
