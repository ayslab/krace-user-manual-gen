"""VDI 수동 단계 조작(화면 보며 한 단계씩). 업무 영역(CONTENT) 안 클릭만 허용.

python vdi_step.py cap <이름>            → _scratch/nav/<이름>.png 저장 + 폭 1000 미리보기(<이름>_pv.png), 좌표는 창 기준
python vdi_step.py click <x> <y> [대기초] → 클릭 후 화면이 멈출 때까지 대기(최대 대기초, 기본 30)
python vdi_step.py zoom                 → 브라우저 배율 75%로 맞추고 확인(Ctrl+0 → Ctrl+- 3번: 100→90→80→75)
"""
import re
import sys
import time

import auto_nav as an
import drive_tabs as dt

cmd = sys.argv[1]
if cmd == "cap":
    im = an.cap(f"{sys.argv[2]}.png")
    im.resize((1000, int(im.height * 1000 / im.width))).save(an.TMP / f"{sys.argv[2]}_pv.png")
    print(an.TMP / f"{sys.argv[2]}_pv.png", im.size)
elif cmd == "click":
    x, y = int(sys.argv[2]), int(sys.argv[3])
    before = an.cap()
    an.click(x, y, (224, 200, 1912, 1040), "수동 단계")
    time.sleep(0.8)
    print(an.wait(before, timeout=int(sys.argv[4]) if len(sys.argv) > 4 else 30))
elif cmd == "zoom":
    # 확인: 주소창 돋보기(배율≠100%일 때만 보임)를 눌러 말풍선의 'NN%'를 읽고, 제목 줄 빈 곳을 눌러 닫는다.
    # 말풍선 [초기화]는 누르지 않는다. 아이콘을 다시 누르면 안 닫힘(실측).
    # 75%가 아니면 Ctrl+0 → Ctrl+- 3번(100→90→80→75). 키 입력은 vdi_input.ps1이 배율 단축키 외 거부.
    ICON = (1788, 143)   # 창 좌표, 1936×1048 실측(12-13)
    BLANK = (1162, 316)  # 화면 제목 줄 가운데 빈 곳(75% 기준)

    def read():
        dt.ps(an.HERE / "vdi_input.ps1", "-Action", "click", "-X", ICON[0], "-Y", ICON[1])
        time.sleep(0.7)
        im = an.cap("zoom.png")
        pct = [m.replace(" ", "") for l in an.ocr(im, (1500, 160, 1936, 215))
               for m in re.findall(r"\d{2,3}\s?%", l["text"])]
        # 말풍선 닫기(없었으면 아이콘 자리 = 주소창 클릭이므로 포커스도 페이지로 되돌림)
        dt.ps(an.HERE / "vdi_input.ps1", "-Action", "click", "-X", BLANK[0], "-Y", BLANK[1])
        time.sleep(0.4)
        return pct[0] if pct else "100%?"

    now = read()
    print("현재 배율:", now)
    if now != "75%":
        for k in ["zoomreset"] + ["zoomout"] * 3:
            dt.ps(an.HERE / "vdi_input.ps1", "-Action", "key", "-Key", k)
            time.sleep(0.5)
        time.sleep(1.5)
        now = read()
        if now != "75%":  # 조정 직후 첫 확인은 말풍선이 안 잡힐 때가 있음(실측) → 한 번 더
            now = read()
        print("조정 후 배율:", now)
    print("→ OK" if now == "75%" else "→ 확인 필요(_scratch/nav/zoom.png)")
    sys.exit(0 if now == "75%" else 1)
