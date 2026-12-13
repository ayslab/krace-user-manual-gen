"""캡처 이미지의 개인정보 자동 흐림(1차). 최종 확인은 판독 단계에서 사람이/Claude가 한다.

- 그리드 머리글(진한 회색 칸)에 개인정보 항목명이 있으면 그 열 전체를 아래 끝까지 흐림
- 입력 양식의 항목명 칸이면 오른쪽 값 칸을 흐림
- 우측 상단 로그인 사용자명 고정 흐림
사용: python mask.py <이미지.png> [...]  (제자리 덮어쓰기)
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageFilter

HERE = Path(__file__).parent
PII = ["사용자명", "성명", "이름", "사용자ID", "사용자 ID", "아이디", "이메일", "메일", "전화번호", "휴대전화", "휴대폰",
       "연락처", "주소", "생년월일", "주민", "담당자명", "등록자", "수정자", "작성자", "신청자", "요청자", "발송자", "수신자"]


def ocr(path, scale=2):
    r = subprocess.run(["powershell.exe", "-NoProfile", "-File", str(HERE / "ocr.ps1"), "-Path", str(path), "-Scale", str(scale)],
                       capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(r.stdout.strip() or "[]")


def blur(im, box, cell=10):
    """모자이크(사용자 지정 12-12: 흐림이 아니라 모자이크)."""
    box = tuple(int(v) for v in box)
    w, h = box[2] - box[0], box[3] - box[1]
    if w > 2 and h > 2:
        small = im.crop(box).resize((max(1, w // cell), max(1, h // cell)), Image.BILINEAR)
        im.paste(small.resize((w, h), Image.NEAREST), box[:2])


def is_dark(p):
    return sum(p) / 3 < 190          # 그리드 머리글 회색(158,162,170) 포함


def column_bounds(im, x, y, w):
    """머리글 칸 경계: 글자 좌우로 머리글 배경색이 끊기는 곳까지(최대 250px)."""
    px = im.load()
    bg = px[x - 3, y] if x > 3 else px[x, y]

    def edge(start, step):
        xx = start
        for _ in range(250):
            n = xx + step
            if n <= 0 or n >= im.width - 1:
                return xx
            # 칸 구분선 = 위·가운데·아래가 모두 진한 세로선(실측 (50,64,86), 배경 (158,162,170))
            lb = sum(bg) / 3
            if all(sum(px[n, yy]) / 3 < lb - 50 for yy in (y - 8, y, y + 8)):
                return xx
            xx = n
        return xx
    return edge(x, -1), edge(x + w, 1)


def mask_image(path, login_box=None):
    im = Image.open(path).convert("RGB")
    hits = []
    for ln in ocr(path):
        t = ln["text"].replace(" ", "")
        pii = any(k.replace(" ", "") in t for k in PII) or re.search(r"사용자.?[Il1|][Dd]|비[밀일]번호|암호|부여자|등록자|승인자|작성자|작업내역|보낸사람|받는사람|[Il1|][Pp]$", t)
        if not pii or len(t) > 12:
            continue
        x, y, w, h = ln["x"], ln["y"], ln["w"], ln["h"]
        cy = y + h // 2
        if is_dark(im.getpixel((max(0, x - 4), cy))):            # 그리드 머리글
            x1, x2 = column_bounds(im, x, cy, w)
            blur(im, (x1 + 2, y + h + 6, x2 - 1, im.height))
            hits.append(("열", ln["text"]))
        else:                                                     # 양식 항목명 → 오른쪽 값 칸
            blur(im, (x + w + 8, y - 6, min(im.width, x + w + 420), y + h + 6))
            hits.append(("칸", ln["text"]))
    if login_box:
        blur(im, login_box)
    im.save(path)
    return hits


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(p, mask_image(p))
