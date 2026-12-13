# GitHub에는 도구 파일만 올린다. 로컬 main(명세·인계 문서 포함 전체)의 마지막 커밋에서 허용 목록 파일만 골라
# 별도 브랜치 github에 커밋하고 origin의 main으로 push 한다. main의 이력은 GitHub로 가지 않는다.
# 사용: pwsh -File publish_github.ps1 ["변경 요약"] [-DryRun]
#   -DryRun: 올라갈 파일 목록과 검사 결과만 보여주고 커밋·push 안 함
param([string]$Message = "", [switch]$DryRun)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# 허용 목록(이 외에는 올라가지 않음 — 새 파일도 여기 추가해야 올라감)
$allow = '^(README\.md|AGENTS\.md|CLAUDE\.md|\.gitignore|[^/]+\.(py|ps1)|poc/[^/]+\.py|templates/[^/]+\.png)$'
# 민감 문자열: 기관 도메인, 이메일, 전화번호, IP, 사용자 폴더 경로
$deny = '\.or\.kr|\.go\.kr|[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}|01[016789]-?\d{3,4}-?\d{4}|\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b|[A-Za-z]:\\Users\\'

if (git status --porcelain) { "주의: 커밋 안 된 변경이 있음 — 마지막 main 커밋 기준으로 올린다." }
$files = @(git ls-tree -r --name-only main | Where-Object { $_ -match $allow })
if (-not $files) { throw "올릴 파일이 없음" }

# 내용 검사(텍스트 파일만)
$hits = foreach ($f in $files | Where-Object { $_ -notmatch '\.png$' }) {
  $n = 0
  foreach ($line in (git show "main:$f") -split "`n") {
    $n++
    if ($line -match $deny -and $line -notmatch '(noreply@anthropic\.com|@users\.noreply\.github\.com)') { "{0}:{1}: {2}" -f $f, $n, $line.Trim() }
  }
}
"올릴 파일 $($files.Count)개:"; $files | ForEach-Object { "  $_" }
if ($hits) { throw "민감 문자열 발견 — 올리지 않음:`n" + ($hits -join "`n") }
"민감 문자열 검사 통과"
if ($DryRun) { return }

# 임시 인덱스로 허용 파일만 담은 트리를 만든다(작업 폴더·main은 건드리지 않음)
$idx = Join-Path ([IO.Path]::GetTempPath()) ("umg_idx_" + [guid]::NewGuid().ToString("N"))
try {
  $env:GIT_INDEX_FILE = $idx
  git read-tree --empty
  foreach ($f in $files) {
    $line = git ls-tree main -- $f            # "<mode> blob <sha>\t<path>"
    $mode, $type, $rest = $line -split ' ', 3
    $sha = ($rest -split "`t")[0]
    git update-index --add --cacheinfo "$mode,$sha,$f"
  }
  $tree = git write-tree
} finally {
  Remove-Item Env:GIT_INDEX_FILE -ErrorAction SilentlyContinue
  Remove-Item $idx -Force -ErrorAction SilentlyContinue
}

$parent = git rev-parse -q --verify refs/heads/github 2>$null
if ($parent -and (git rev-parse "$parent^{tree}") -eq $tree) { "변경 없음 — 올리지 않음"; return }
if (-not $Message) { $Message = git log -1 --format=%s main }
$commit = if ($parent) { $Message | git commit-tree $tree -p $parent } else { $Message | git commit-tree $tree }
git update-ref refs/heads/github $commit
"github 브랜치 커밋: $commit"
git push origin github:main
