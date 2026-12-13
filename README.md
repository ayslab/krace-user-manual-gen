# user-manual-gen — VDI 화면 캡처 기반 사용자매뉴얼(PPT) 자동 생성

업무시스템 화면을 VDI(Horizon) 창에서 자동으로 열고·조회하고·캡처한 뒤, 개인정보를 모자이크하고,
AI(Claude/Codex 등)가 캡처를 판독해 쓴 명세(`spec.json`)로 양식 PPT를 만든다.

> **이어받는 법**: 이 저장소를 내려받고, 그 폴더를 AI 도구(Claude Code·Codex)로 열어 지시하면 된다.
> AI는 `AGENTS.md`를 자동으로 읽고 `HANDOFF.md`(진행 상황·확정 결정·제약)를 기준으로 이어서 작업한다.
> 운영 화면 캡처·PPT는 개인정보 때문에 저장소에 없다 — 필요한 화면은 AI가 VDI에서 다시 캡처한다. 양식 원본 PPT·Python 패키지 목록도 저장소에 있다.

## 1. 결과물 형태
화면 하나당 PPT 3장(양식의 GENERAL 레이아웃):
1. **OO 화면** — 캡처 + 주황 원형 번호 라벨
2. **OO 화면 설명** — 개요(화면명·접근체계) / 주요기능 / 참고사항
3. **OO 처리 절차** — 번호 카드(라벨 번호와 1:1)

탭·팝업이 있으면 탭(팝업)마다 "화면 + 처리 절차" 2장이 더 붙는다. 표지 없음.

## 2. 처리 흐름
```
VDI 사이드바 메뉴 클릭 → [조회] → 탭별 스크롤 캡처 → 모자이크      (auto_nav.py)
        ↓ screens/<화면ID>_<메뉴명>/captures/<시각>/screen.png, tabNN.png, meta.json
AI가 캡처를 보고 spec.json 작성(설명 문장 + 라벨 위치)
        ↓
라벨 좌표 채움 → 겹침 검사 미리보기 → PPT 생성                       (make_manual.ps1)
        ↓ screens/<화면ID>_<메뉴명>/output/*.pptx
주메뉴 폴더로 최종본 복사                                             (publish_final.py)
```

## 3. 필요 환경 (Windows)
| 항목 | 내용 |
|---|---|
| Python 3 | `pip install -r requirements.txt` (pillow, python-pptx) |
| PowerShell 7 (`pwsh`) | 스크립트 실행 |
| Windows PowerShell 5.1 (`powershell.exe`) | OCR 전용(pwsh 7에서는 WinRT OCR 로드 실패) |
| Windows 한국어 OCR | 설정 → 언어 → 한국어 추가. 확인: `powershell.exe -NoProfile -File ocr.ps1 -Path templates\query_btn.png` 가 JSON 출력 |
| VMware Horizon 클라이언트 | 업무시스템이 열린 VDI 창. **창 크기 1936×1048 기준으로 좌표를 실측**했다 |
| 양식 원본 PPT | 저장소 `templates\KSPO_SCM_S0211_사용자매뉴얼_탬플릿.pptx`에 포함(없으면 `git restore templates`) |
| AI 도구 | 이미지 판독 + 이 PC에서 명령 실행이 가능한 것(Claude Code, Codex 등) |

PowerPoint 없이도 동작한다(검증은 `_build\preview.png` 미리보기로).

## 4. 빠른 시작
```powershell
# 0) git clone https://github.com/ayslab/krace-user-manual-gen.git → 그 폴더에서 시작. HANDOFF.md를 먼저 읽는다.
python vdi_step.py cap t          # 출력 크기가 (1936, 1048)인지 확인
python vdi_step.py zoom           # VDI 브라우저 배율 75% 확인·맞춤 → "→ OK"

# 1) 주메뉴 순회·캡처·모자이크 (VDI에 해당 주메뉴 사이드바가 열린 상태)
python auto_nav.py <주메뉴> [그룹..] [메뉴ID..]
python latest_runs.py <주메뉴> <미리보기폴더>   # 화면별 최신 회차 + 판독용 축소본

# 2) AI가 미리보기를 보고 screens\<화면ID>_<메뉴명>\spec.json 작성 (아래 5절)

# 3) PPT 생성 → 최종본 복사
pwsh -File make_manual.ps1 <화면ID> [<화면ID> ...]
python publish_final.py <주메뉴>
```

## 5. spec.json 형식
```json
{
  "screen_name": "메뉴관리", "menu_id": "3", "screen_id": "ZA011M01",
  "capture": "captures/<시각>/screen.png",
  "overview": {"화면명": "메뉴관리", "접근체계": "주메뉴 > 그룹 > 메뉴"},
  "functions": [["기능명", "설명(50자 이내)"]],
  "notes": ["참고사항"],
  "verify": ["캡처로 확인 못 한 추정 내용"],
  "steps": [
    {"no": 1, "title": "조건 선택", "desc": "…를 선택합니다.", "target": "시스템구분", "pos": "top"},
    {"no": 2, "title": "조회", "desc": "[조회]를 누릅니다.", "pbox": [948, 60, 980, 75], "pos": "left"}
  ],
  "tabs": [{"name": "탭 또는 팝업 이름", "capture": "captures/<시각>/tab02.png", "steps": []}]
}
```
- 라벨 위치는 `target`(캡처 속 글자, OCR로 찾음) 또는 `pbox`(폭 1000 미리보기 좌표) 중 하나. `spec_fill.py`가 `box`(캡처 픽셀)로 바꾼다.
- `pos`: 라벨을 대상의 `top`/`left`/`right` 중 어디에 붙일지. `make_manual.ps1`이 "겹침/이미지 밖"을 알려주면 바꾼다.
- 화면명은 메뉴명을 쓴다(화면 제목과 다르면 메뉴명).

## 6. 파일
| 파일 | 역할 |
|---|---|
| `auto_nav.py` | 사이드바 OCR → 메뉴 클릭 → 제목 확인 → [조회] → 탭별 스크롤 캡처 → 모자이크 → 화면 닫기 |
| `vdi_step.py` | 수동 단계: `cap <이름>`, `click <x> <y>`(업무 영역만), `zoom`(배율 75%) |
| `capture_vdi.ps1` / `vdi_input.ps1` | Horizon 창 캡처 / 클릭·휠·배율 단축키 입력 |
| `drive_tabs.py` / `detect.py` | 탭 순회·스크롤 이어붙이기 / 탭·[조회] 감지, 화면 정지 대기 |
| `ocr.ps1` | Windows 한국어 OCR → JSON |
| `mask.py` / `remask.py` | 개인정보 모자이크(그리드 열·양식 칸 규칙, 수동 영역 `mask.blur`) / 최신 회차 재적용 |
| `latest_runs.py` / `spec_fill.py` | 최신 회차 목록·미리보기 / 라벨 좌표 채움 |
| `make_manual.ps1` / `poc/build_manual.py` / `poc/preview_labels.py` | PPT 생성 일괄 / PPT 생성기 / 라벨 검사 미리보기 |
| `publish_final.py` | 주메뉴 폴더에 `KSPO_SCM_S0211_사용자매뉴얼(<메뉴명>).pptx`로 복사 |
| `capture_screen.py` / `menu_tree.py` | 단일 화면 캡처 / 메뉴 표(md) → `menu_list.json` |
| `check_publish.ps1` | push 전 검사: 커밋된 파일에 이미지·PPT·민감 문자열이 없는지(8절) |
| `HANDOFF.md` / `STATUS.md` / `template_spec.md` | 진행 상황·확정 결정·제약(이어받을 때 기준) / 세부 이력 / 양식 실측 |
| `menu_list.json` / `menu_tree.md` | 대상 메뉴 목록(메뉴ID·화면ID·경로) |
| `screens/<화면ID>_<메뉴명>/spec.json` | 화면별 명세(캡처·PPT는 저장소에 없음) |
| `templates/` | [조회] 버튼 견본(배율별) |

## 7. 안전 규칙 (반드시)
- **VDI에서 데이터를 바꾸는 동작 금지**: 저장·삭제·초기화·전송 등. 클릭은 사이드바 메뉴, 탭, [조회], 화면 닫기, 정해진 조회성 버튼만. 팝업은 캡처 후 ×로 닫는다.
- 사용자가 "멈춰/잠깐"이라고 하면 VDI 입력과 실행 중인 스크립트를 즉시 멈춘다.
- **운영 화면 원본 캡처는 개인정보 포함** → 모자이크 전 원본은 반출 금지. 이 저장소에는 캡처 이미지·PPT를 올리지 않는다.
- 좌표는 창 1936×1048·배율 75% 실측값이다. 다르면 클릭이 빗나간다(`auto_nav.py` 상단 상수, `vdi_step.py` zoom의 좌표).

## 8. 형상관리
- 모든 작업자가 이 저장소 `main` 하나로 작업한다. 캡처·이미지·PPT·`runs/`는 `.gitignore`로 제외(규칙을 풀지 말 것).
- 문서·코드에 운영 도메인, 이메일, 전화번호, IP, 사용자 폴더 절대경로를 쓰지 않는다.
  ```powershell
  git pull --rebase                              # 시작 전
  git add -A; git commit -m "[도구명] 내용"
  pwsh -File check_publish.ps1                   # 이미지·PPT·민감 문자열 검사, 통과해야
  git push
  ```
- 커밋 메시지 앞에 작업 도구를 붙인다: `[claude] …`, `[codex] …`, `[이름] …`.
