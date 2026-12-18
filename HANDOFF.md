# 인계 문서 — VDI 화면캡처 기반 사용자매뉴얼 자동생성

최종 갱신: 2026-12-18. AI 작업자는 `AGENTS.md`(Claude Code는 `CLAUDE.md`로 같은 내용)를 자동으로 읽는다 — 시작 안내·커밋 전 절차가 거기 있다. **새 세션은 이 문서만 읽고 시작**한다. 세부 이력은 `STATUS.md`, 양식 실측은 `template_spec.md`.
다른 AI 도구(또는 새 Claude Code 세션)로 이어받으면 **8절**부터 확인. 답변은 한국어로. 사용자에게는 자료 **위치만** 요청하고 수집·정리는 직접 한다. 작업 폴더: 저장소 루트(GitHub `ayslab/krace-user-manual-gen`을 내려받은 폴더).

## 0. 지금 어디까지 왔나 (한눈에)
- **GitHub 관리**(2026-12-13~): Private `ayslab/krace-user-manual-gen`. 다른 작업자는 clone 후 AI에게 지시(8-5절), 작업 끝마다 커밋→`check_publish.ps1`→push(8-6절). 캡처·PPT는 저장소에 없음.
- 경주사업관리 RA061M01 지사입금액 조회 13장 생성 및 배포, 검토 대기.
- **시스템공통 19화면: 캡처·모자이크·PPT·최종본 복사까지 완료** → 사용자 검토 대기.
  - 최종본: `screens\시스템공통\KSPO_SCM_S0211_사용자매뉴얼({메뉴명}).pptx` 19개.
  - 알림관리는 사용자 개선요청(필수조건 첫 항목 조회 + SMS전송 팝업)까지 반영(5장).
- **다음 할 일**: ① 사용자 검토 의견 반영 ② 2절의 새 규칙(필수조건 첫 항목 조회·버튼 클릭 팝업 캡처)을 `auto_nav.py`에 자동화 ③ 다음 주메뉴 순회.

## 1. 목표
업무시스템(경주운영관리시스템) 화면을 VDI에서 자동 캡처 → Claude가 판독해 명세(spec.json) 작성 → 양식 PPT 생성.
화면당 3장: ①"OO 화면"(캡처+주황 번호 라벨) ②"OO 화면 설명"(개요/주요기능/참고사항) ③"OO 처리 절차"(카드, 라벨 번호와 1:1).
탭·팝업: 공통 3장 + 탭(또는 팝업)마다 (화면, 처리 절차) 2장. 표지 없음.

## 2. 확정된 사용자 결정 (다시 묻지 말 것)
| 항목 | 결정 |
|---|---|
| 환경 | **운영환경** (운영 URL: VDI 브라우저에 열어 둔 주소), 브라우저 배율 **75%** — VDI 작업 시작 전 매번 `python vdi_step.py zoom`으로 확인, 75%가 아니면 이 명령이 맞춘다(5절 1번) |
| 순서 | **시스템공통부터** (완료) → 나머지 주메뉴 |
| 조회 | 데이터 조회된 상태로 캡처. 필수조건(빨간 `*`) 콤보는 **맨 처음 실제 항목('선택' 다음)** 을 골라 조회 |
| 버튼 | [결함작성]·[초기화]·[저장]·[엑셀]·[닫기]·[조회] **외 버튼은 실제로 눌러** 팝업 캡처. 체크박스 선택이 필요한 버튼(SMS전송 등)은 목록 1행 체크 후 누름. **팝업 안 실행 버튼(전송·저장 등)은 누르지 않고 ×로 닫음** |
| 금지 | 저장·삭제·초기화·전송 등 데이터 바뀌는 동작 |
| 개인정보 | **모자이크**(흐림 아님): 성명·ID·이메일·전화·IP·부여자/등록자, 로그인 사용자명 등 |
| 화면명 | 메뉴명과 화면 제목이 다르면 **메뉴명** |
| 저장 | 화면 단위 폴더, 회차별 누적(덮어쓰기 금지) + history.jsonl |
| 작성 단위 | **화면(메뉴) 하나 = spec.json 하나 = PPT 하나**. 여러 화면을 PPT 하나에 합치지 않음(2026-12-18 사용자 지적, AGENTS.md 2-2절) |
| 최종본 | 주메뉴 폴더 `screens\<주메뉴>\KSPO_SCM_S0211_사용자매뉴얼({메뉴명}).pptx` (사용자 표기는 .ppt, 도구 한계로 .pptx — 사용자에게 알림) |
| 저장 위치 | **모든 산출물은 작업 폴더(저장소 루트) 안에만**. AI 도구 자체 작업공간(outputs·work 등)에 두고 끝내면 미완료 |
| 이름 규칙 | 화면 폴더 `screens\<화면ID>_<메뉴명 공백제거>` (예: `RC031M01_용지입고관리`), 최종본의 `{메뉴명}`도 공백 제거. `latest_runs.py`·`publish_final.py`가 이 이름으로 찾음 |
| 산출 | 지금은 **PPT만**. 최종 이상 없으면 PDF 일괄 변환 |
| [결함작성] | 개발용 버튼, 라벨 제외 |

## 3. 시스템 제약 (실측)
- MDI 탭 **10개 넘으면 화면이 더 안 열림** → 캡처 후 [닫기](없으면 MDI 탭 ×)로 닫음.
- 사이드바 메뉴 선택 시 **다른 그룹은 접힘** → 메뉴마다 그룹 펼침 재확인.
- 조회 로딩 시간 화면마다 다름 → 고정 대기 금지, `detect.wait_stable`.
- 이 PC는 **Office 문서(pptx)가 주기적으로 자동 삭제**됨(보안 프로그램 추정, 우회 금지). 없어지면 `make_manual.ps1`+`publish_final.py`로 재생성(spec.json·캡처만 있으면 됨).
- 양식 원본: 저장소 `templates\KSPO_SCM_S0211_사용자매뉴얼_탬플릿.pptx`(생성기는 여기를 먼저, 없으면 `~\Downloads`에서 읽음). 자동 삭제되면 `git restore templates`.
- PowerPoint/LibreOffice 없음 → PPT 화면 확인은 사용자. Windows OCR은 **powershell.exe(5.1)에서만**(pwsh 7 불가).
- PowerShell에서 `python -c "..."` 여러 줄은 동작함. 단 `$`·중괄호 주의. 음수 인수는 이름 지정(`-N -4`).
- 좌표: 창 캡처 1936×1048. 업무 영역 REGION=(224,200,1912,995) → screen.png는 이 영역을 자른 1688×795. 미리보기(폭 1000) 좌표 × 1.688 = 캡처 좌표, 미리보기(창 전체 1000폭) × 1.936 = 창 좌표.

## 4. 파일
| 파일 | 역할 |
|---|---|
| `auto_nav.py` | **메인 순회**: `python auto_nav.py <주메뉴> [그룹..] [메뉴ID..]`. 사이드바 OCR→메뉴 클릭→제목 확인→[조회]→탭별 스크롤 캡처→모자이크→닫기. 결과 `runs/<시각>_<주메뉴>.json` |
| `vdi_step.py` | 수동 단계: `cap <이름>`(→`_scratch\nav\<이름>_pv.png`), `click <x> <y> [대기초]`(창 좌표, 업무영역만), `zoom`(배율 확인→75% 아니면 Ctrl+0·Ctrl+- 3번으로 맞춤, 종료코드 0=75%) |
| `capture_vdi.ps1` / `vdi_input.ps1` / `drive_tabs.py` | 창 캡처 / 클릭·휠 / 스크롤 이어붙이기 |
| `ocr.ps1` | 한국어 OCR → JSON. UTF-8 BOM 유지 |
| `detect.py` | 탭 감지, [조회] 견본 대조(templates/), wait_stable |
| `mask.py` | 모자이크. 그리드 머리글의 개인정보 열 전체 / 양식 항목명 오른쪽 칸. `mask.blur(im, box)`로 수동 영역 |
| `remask.py` | `python remask.py <주메뉴>` 최신 회차 전체 재모자이크(규칙 보강 후) |
| `latest_runs.py` | `python latest_runs.py <주메뉴> [미리보기폴더]` 화면별 최신 회차 목록 + 폭 1000 미리보기 |
| `spec_fill.py` | spec의 `pbox`(미리보기 좌표)→`box` 변환, 또는 `target` 글자 OCR로 box 채움 |
| `make_manual.ps1` | `pwsh -File make_manual.ps1 <화면ID...>` = spec_fill + 라벨 검사(`_build\preview.png`) + PPT |
| `publish_final.py` | `python publish_final.py <주메뉴>` 화면별 최신 PPT → 주메뉴 폴더 최종본 이름으로 복사(덮어씀) |
| `poc/build_manual.py`, `poc/preview_labels.py` | PPT 생성 / 라벨 겹침·이탈 검사 |
| `menu_list.json` | 메뉴 계층(184행, 대상 181). 원본 `menu_tree.md` → `menu_tree.py` |
| `check_publish.ps1` | push 전 검사(8-6절): 커밋된 파일에 이미지·PPT·민감 문자열이 없는지. 종료코드 0 = 통과 |
| `README.md` / `AGENTS.md` / `CLAUDE.md` | 사람용 개요(GitHub 첫 화면) / AI 작업자 지침(시작 안내·커밋 전 절차) / Claude Code용(AGENTS.md 불러옴) |
| `.gitignore` / `.git` | 로컬 형상관리(8-6절). 캡처·png·pptx는 커밋 제외 |
| `screens/<화면ID>_<메뉴명>/` | spec.json, history.jsonl, captures/<시각>/(screen.png, tabNN.png, popup_*.png, meta.json), output/, _build/ |

## 5. 작업 방법 (주메뉴 하나 기준)
1. 사용자에게 VDI 열기 요청(MDI 탭 비움, 사이드바 열림).
   → **`python vdi_step.py zoom`으로 배율 75% 확인·맞춤**(출력 "→ OK", 종료코드 0이어야 진행. 실패면 `_scratch\nav\zoom.png` 보고 사용자에게 알림). 모든 좌표·견본·라벨 위치가 75% 기준이라 배율이 다르면 클릭이 빗나가고 캡처 크기가 달라진다.
   → `python auto_nav.py <주메뉴>` (백그라운드 권장, 요약 JSON만 확인).
   - 배율 확인 방식: 주소창 돋보기 아이콘(배율≠100%일 때만 보임)을 눌러 말풍선의 'NN%'를 OCR → 제목 줄 빈 곳을 눌러 닫음. 말풍선의 [초기화]는 누르지 않는다. 좌표는 창 1936×1048 기준 실측(2026-12-13, 100%·90%·67%→75% 시험 통과).
2. `python latest_runs.py <주메뉴> <scratchpad>\pv` → 미리보기를 보고 화면마다:
   - **모자이크 누락 확인**(차트 축 이름, 셀 안 JSON의 ID 등 규칙이 못 잡는 곳) → mask 규칙 보강 후 `remask.py`, 또는 `mask.blur` 수동.
   - spec.json 작성: overview(화면명=메뉴명, 접근체계=menu_list path), functions(≤50자), notes, verify(추정·미캡처 명시), steps(`pbox`=미리보기 좌표, pos top/left/right), 탭·팝업은 `tabs`.
3. `pwsh -File make_manual.ps1 <화면ID...>` → "이미지 밖/겹침" 나오면 pos 조정. `_build\preview.png`로 라벨이 버튼·글자를 가리지 않는지 확인.
4. `python publish_final.py <주메뉴>` → 사용자 검토.
5. `HANDOFF.md` 0절·6절 갱신.

**화면 1개만 시험 작업할 때도 같은 절차·같은 위치**(1번만 `auto_nav.py <주메뉴> <메뉴ID>` 또는 `vdi_step.py cap`으로 대체). 캡처는 `capture_vdi.ps1`/`vdi_step.py`로 해야 크기(1688×795)·좌표 규칙이 맞는다.

**완료 조건** — 아래가 모두 있어야 "완료"라고 보고한다:
- `screens\<화면ID>_<메뉴명 공백제거>\captures\<시각>\screen.png` + `meta.json`(`mode:"auto_nav"`, `masked:true`), `spec.json`, `history.jsonl`, `output\*.pptx`
- `screens\<주메뉴>\KSPO_SCM_S0211_사용자매뉴얼(<메뉴명 공백제거>).pptx`
- **탭·스크롤·팝업이 빠지지 않을 것**(AGENTS.md 2-1절): 화면의 탭 수 = `meta.json`의 `tabs`·`tabs_captured` = `tabNN.png` 수, 눌러야 하는 버튼마다 `popup_*.png`, `spec.json`의 `tabs` 항목 수 = 탭 수 + 팝업 수. 첫 화면 한 장만 캡처한 경우는 미완료다.
- **화면마다 최종본이 따로 있을 것**: 작업한 화면 수 = `screens\<주메뉴>`의 최종본 수(그 화면들 기준). 여러 화면을 PPT 하나에 합친 경우는 미완료다.
- 확인 명령: `python latest_runs.py <주메뉴>`에 해당 화면이 "캡처 없음"이 아니게 나오고, `Get-ChildItem screens\<주메뉴>`에 최종본이 보일 것.

### 5-1. 팝업 화면 (2절 조회·버튼 규칙 적용, 현재는 수동)
- `vdi_step.py zoom`으로 75% 확인 후, `vdi_step.py`로 필수 콤보 첫 항목 선택→[조회]→(필요 시 1행 체크)→버튼 클릭→`cap`.
- 팝업 영역을 잘라 `captures/<시각>/popup_<이름>.png` 저장. **팝업은 회색 양식 칸 때문에 mask 규칙이 '열'로 오인**하므로 `mask.blur`로 수동 영역 지정 후 눈으로 확인.
- 팝업 ×로 닫고 화면이 정상인지 `cap`으로 확인. meta.json(`mode:"auto_nav"`, `masked`, files)과 history.jsonl 기록 — `latest_runs`가 meta의 mode·masked로 최신 회차를 고름.
- 예시: `screens\ZD011M01_알림관리\captures\20261212_1601\` (screen.png + popup_sms.png).

## 6. 현재 상태 상세 / 남은 문제
- RA061M01 지사입금액 조회(화면 제목 지사입금 관리) 2026-11-22 경륜 자료로 공통 3장, 4탭 및 인쇄 팝업 각 2장. Horizon 프로세스가 셸에서 보이지 않아 Codex 창 캡처에서 1688×795 추출, 로그인 정보와 발매원ID 모자이크. publish_final.py 주메뉴 뒤 화면ID 지정 가능. build_manual.py의 tabs에 kind 값을 팝업으로 지정 가능.
- 시스템공통 화면별 최신 회차·PPT: `python latest_runs.py 시스템공통`으로 확인.
- 빈 목록으로 캡처된 화면(데이터 있을 때 재캡처 여부 사용자 판단 대기): 부서이동자관리, 팀권한관리, 개별권한관리, 개인정보처리메뉴권한관리, 경주준비사항관리, 알림발송관리, 연계모니터링관리.
- [조회] 견본 미감지: ZG041M01, ZZ011M01(목록은 열 때 표시됨, verify에 기재).
- 공지사항관리 목록이 '성능테스트_…' 테스트 글.
- 알림관리 팝업: [전송결과] 등 팝업 내 버튼은 미클릭 — 캡처할지 사용자 답 대기. 2번 라벨이 '발신번호' 첫 글자에 살짝 걸침.
- 1차 실행(13:56) 회차에 모자이크 미적용 원본이 남아 있음 → 정리 필요(PPT는 최신 회차만 사용).
- RC017M01 지사기본정보관리(개발계 POC) 폴더는 경주사업관리 쪽 — 해당 주메뉴 순회 때 운영 캡처로 교체. **교체 전 `publish_final.py 경주사업관리`를 돌리면 이 개발계 PPT도 최종본으로 복사되니 지울 것.**
- RC031M01 용지입고관리: 2026-12-13 Codex 시험 작업분(최종본 있음). 캡처를 Codex 자체 스크린샷(jpg)에서 잘라 1688×751로 표준(1688×795)과 다름 → 경주사업관리 순회 때 표준 캡처로 다시 만들지 판단.

## 7. 다음 할 일 (순서대로)
- 지사입금액 조회 검토 의견 반영. 경주사업관리 순회 시 기존 회차 보존.
1. 사용자 시스템공통 검토 의견 반영(spec 수정 → make_manual → publish_final).
2. **auto_nav.py 자동화 보강**(다른 주메뉴 순회 전 필수):
   - 필수조건 감지 시 조회 생략 대신: 빨간 `*` 옆 콤보 클릭 → 목록 둘째 줄(첫 실제 항목) 클릭 → 모든 필수 콤보 처리 후 [조회].
   - 제목 줄 버튼 OCR → 제외 목록(결함작성·초기화·저장·엑셀·닫기·조회) 외 버튼 클릭 → 팝업 감지(화면 어두워짐/새 창 테두리) → 팝업 영역 캡처 → × 닫기 → 닫힘 확인. 팝업이 안 뜨면 1행 체크박스 후 재시도. 행추가/행삭제/글쓰기/등록 등 그리드·편집 버튼은 클릭 여부를 사용자에게 먼저 확인.
   - 팝업 모자이크는 자동 규칙 대신 '그리드 본문 행 + 항목명 오른쪽 칸' 방식 검토, 최종은 눈으로 확인.
3. 다음 주메뉴 순회(경주사업관리 117, 종사원평가 30, 경륜 8, 경정 7 화면) → 5절 방법대로.
4. 최종 확인 후 PDF 일괄 변환 방법 결정(이 PC엔 변환 도구 없음).

## 8. 다른 AI 도구로 이어받을 때 (Claude Code 포함)

### 8-1. 필요한 실행 환경
- **이 PC에서 명령을 실행할 수 있는 AI 도구**여야 한다: Claude Code, Codex CLI 등(파일 읽기·쓰기 + PowerShell 실행 + 이미지 보기). 웹 대화창 AI는 PC·VDI에 접근할 수 없어 순회·캡처·PPT 생성 불가(문장 작성 보조만 가능).
- 작업 폴더(저장소 루트)에서 시작. **이 폴더 전체에 쓰기 권한이 있어야 한다.**
  - Codex 앱은 기본 작업공간이 `Documents\Codex\<날짜>\...`이고 다른 폴더는 읽기 전용(샌드박스) → 시작하자마자 작업 폴더(저장소 루트) 쓰기 권한을 요청하거나, 이 폴더를 작업공간으로 열 것. 자체 `outputs`·`work` 폴더에 만들고 끝내지 말 것(2026-12-13 실제 발생).
- Python 3(+Pillow, python-pptx), PowerShell 7(`pwsh`), Windows PowerShell 5.1(`powershell.exe`, OCR용), VMware Horizon 창(제목 "경륜")이 열려 있어야 함.
- 이미지(캡처 미리보기 png)를 직접 볼 수 있는 모델이어야 spec.json 판독·라벨 위치 확인 가능.

### 8-2. 이 문서의 Claude 전용 표현
| 표현 | 뜻 / 다른 도구에서 |
|---|---|
| TaskStop | 백그라운드 작업 중지 → 해당 프로세스 종료(`Get-Process python`, `Stop-Process`) |
| scratchpad | 세션 임시 폴더 → 아무 임시 폴더(예: `_scratch\`) 사용 |
| 메모리 / MEMORY.md | Claude Code 자동 기억. 다른 도구는 무시(이 문서가 기준) |
| 백그라운드 실행 | 오래 걸리는 `auto_nav.py`는 별도 프로세스로 실행하고 `runs\*.json` 요약만 확인 |
| Read로 이미지 보기 | 도구의 이미지 열람 기능으로 `_build\preview.png`, 미리보기 png 확인 |

### 8-3. 첫 지시문 예시 (복사해서 사용)
```
HANDOFF.md를 먼저 끝까지 읽고 그 기준대로 이어서 진행해줘.
- 답변은 한국어로.
- VDI 작업 전에 python vdi_step.py zoom 으로 브라우저 배율 75%인지 확인하고, 아니면 맞춘 뒤 시작할 것("→ OK" 확인).
- 2절 확정 결정은 다시 묻지 말고 따를 것.
- VDI에서는 저장·삭제·초기화·전송 등 데이터를 바꾸는 버튼을 절대 누르지 말 것. 팝업은 캡처 후 ×로 닫기.
- 내가 "멈춰/잠깐"이라고 하면 즉시 VDI 입력과 실행 중인 스크립트를 멈출 것.
- 개인정보는 모자이크 후에만 사용하고, 원본 캡처를 외부로 내보내지 말 것.
- 캡처는 auto_nav.py로 하고, 탭·스크롤·팝업을 빠짐없이 캡처했는지 spec 작성 전에 확인할 것(AGENTS.md 2-1절).
- 매뉴얼은 화면 단위로 하나씩(화면 하나 = spec 하나 = PPT 하나). 여러 화면을 한 PPT에 합치지 말 것(AGENTS.md 2-2절).
- 결과물은 전부 작업 폴더(저장소 루트) 안에(쓰기 권한 없으면 먼저 요청). 화면 1개라도 5절 절차(make_manual.ps1 → publish_final.py)와 5절 "완료 조건"을 지키고, 확인 명령 결과를 보여줄 것.
- 시작할 때 git pull --rebase 와 git status로 남의 변경을 확인하고, 작업 하나가 끝나면 8-6절대로 커밋 → check_publish.ps1 → push 할 것.
- 작업이 끝나면 HANDOFF.md 0절·6절·7절을 갱신할 것.
오늘 할 일: (예: 시스템공통 검토 의견 반영 / auto_nav 팝업 자동화 / 경주사업관리 순회)
```

### 8-4. 넘기기 전 확인
- **보안**: 작업 중 AI가 모자이크 전 운영 화면을 보게 됨 → 해당 AI 서비스로 전송된다. 기관 보안 기준상 허용되는 도구인지 사용자가 먼저 확인.
- **품질**: 모델마다 화면 판독·라벨 배치 품질이 다르다 → 처음 1~2화면은 기존 결과(`screens\시스템공통\` 최종본)와 비교 검토.
- **검증 습관**: spec 작성 후 반드시 `make_manual.ps1` 결과의 "겹침/이미지 밖" 메시지와 `_build\preview.png`를 확인, 모자이크 누락은 미리보기를 눈으로 확인.

### 8-5. 다른 작업자(새 PC)가 이어받을 때 — GitHub에서 내려받아 AI에게 지시
**저장소에 있는 것**: 코드, 이 문서·STATUS·양식 실측, 메뉴 목록, 화면별 `spec.json`·`history.jsonl`. 양식 원본 PPT(`templates\`), `requirements.txt`. **없는 것**: 캡처 이미지·산출 PPT(개인정보·재생성 가능 → `.gitignore`).
1. 권한: 저장소 소유자가 GitHub Settings → Collaborators로 초대 → 수락.
2. `git clone https://github.com/ayslab/krace-user-manual-gen.git` → 그 폴더를 AI 도구(Claude Code·Codex)의 작업 폴더로 연다. AI는 `AGENTS.md`/`CLAUDE.md`를 자동으로 읽고 첫 응답에 이어받기 안내를 보여준다.
3. 양식 원본은 저장소 `templates\`에 있다(따로 받을 것 없음).
4. 설치: Python 3 + `pip install -r requirements.txt`, PowerShell 7(`pwsh`), Windows 한국어 OCR(설정 → 언어 → 한국어 추가 시 함께 설치). 확인: `powershell.exe -File ocr.ps1 -Path templates\query_btn.png`가 오류 없이 JSON을 내면 됨.
5. **Horizon 창 크기 1936×1048 확인**: `python vdi_step.py cap t` 출력의 크기가 `(1936, 1048)`이어야 한다. 모든 클릭 좌표·업무영역(3절)·배율 아이콘 위치가 이 크기 실측값이다. 다르면 창 크기/모니터 배율을 맞추거나, 좌표를 다시 재야 한다(`auto_nav.py` 상단 상수, `vdi_step.py` zoom의 ICON·BLANK).
6. `python vdi_step.py zoom`으로 VDI 배율 75% → "→ OK".
7. **캡처가 없으므로** 기존 화면 PPT를 고치려면 그 화면을 먼저 다시 캡처한다(`python auto_nav.py <주메뉴> <메뉴ID>`) → 새 회차 기준으로 spec의 `capture`·라벨 위치(`pbox`) 확인 → `make_manual.ps1` → `publish_final.py`. 새 주메뉴는 5절 그대로.
8. Claude 메모리 등 도구별 기억은 따라오지 않는다. 기준은 이 문서 + `git log`.
9. 자기 git 사용자 설정: `git config user.name <이름>`, `git config user.email <메일>`(이 저장소에만 적용).

### 8-6. 형상관리(GitHub)
- 원격 `origin` = `https://github.com/ayslab/krace-user-manual-gen.git`(Private, 2026-12-13 생성, 요청에 따라 GitHub 관리). 모든 작업자가 이 저장소 `main` 하나로 작업한다.
- 올라가는 것: 코드·문서·메뉴 목록·`spec.json`·`history.jsonl`·`templates\*.png`. **png/jpg·pptx·캡처 폴더·`runs\`는 `.gitignore`로 제외**(개인정보·재생성 가능). `.gitignore`의 제외 규칙을 풀지 말 것.
- 문서·코드에 운영 도메인, 이메일, 전화번호, IP, 사용자 폴더 절대경로를 쓰지 않는다(경로는 저장소 루트 기준 상대 경로로).
- 작업 시작: `git pull --rebase` → `git status`(커밋 안 된 변경이 있으면 누구 것인지 확인).
- 작업 하나 끝: `git add -A` → `git commit -m "[도구명] 내용"` (예: `[codex] 용지입고관리 추가`) → **`pwsh -File check_publish.ps1`**(커밋된 파일에 이미지·PPT·민감 문자열이 없는지 검사, 실패하면 고치고 다시) → `git push`.
- 원래 작업 PC의 이전 로컬 이력(경로·도메인 포함)은 그 PC의 `archive-local` 브랜치에만 있고 push하지 않는다.
- 되돌리기: `git log --oneline`으로 찾고 `git diff <커밋>`으로 비교. 파일 하나 복구는 `git restore --source <커밋> <파일>`. 사용자 확인 없이 `reset --hard` 등 이력을 지우는 명령 금지.
- 저장소 설정: `core.autocrlf false`(줄바꿈 그대로, `ocr.ps1`의 UTF-8 BOM 유지), `core.quotepath false`(한글 파일명 표시). 이 PC의 커밋 사용자는 임시로 `kspo <kspo@localhost>` — 바꾸려면 `git config user.name/user.email`.

## 9. 주의
- 사용자가 "멈춰/잠깐"이라고 하면 즉시 VDI 입력 중단(백그라운드 작업 TaskStop + python 프로세스 종료 확인).
- **여러 AI 협업**(2026-12-13~, Claude Code + Codex): VDI는 한 번에 한 도구만 조작(동시 클릭 시 서로 꼬임). 이어받을 때 상대가 만든 화면 폴더가 2절 이름 규칙·표준 캡처 크기(1688×795)·모자이크를 지켰는지 먼저 확인. Codex 캡처에 마우스 커서가 찍힌 적 있음 → 캡처 전 커서를 업무 영역 밖으로.
- 검증 원칙: 실제 화면·실데이터로 확인 못 한 것은 "미검증"으로 보고(가짜 데이터·추정만으로 완료라고 하지 않음). 사용자는 VDI 작업에 매번 수고가 들어 헛돈 한 번이 크게 체감된다.
- 운영 데이터 원본 캡처는 개인정보 포함 → 반출 금지, 모자이크 후 사용.
- 메뉴 판독 확신 낮은 값: 388(전자카드 은행별내역), RA078M01, RC038M01, RB018M01, RD018M01, JA018M01, FA048M01 — 순회 시 제목 OCR로 대조.
