r"""명세(spec.json)의 처리 절차 라벨 좌표를 OCR로 채운다 — Claude는 대상 글자만 적으면 된다.

사용: python spec_fill.py screens\<폴더>\spec.json [--force]
step: {"no":1, "title":..., "desc":..., "target":"조회", "nth":1, "pos":"left"}
  target: 캡처 안 글자. 완전 일치 우선, 없으면 유사도 0.7 이상. nth: 같은 점수 후보의 위→아래·왼→오른 순번(기본 1)
  box가 이미 있으면 그대로 둔다(--force면 다시 계산). 못 찾으면 OCR 줄 목록을 출력한다.
작은 파란 버튼(흰 글자)도 읽도록 원본 + 반전 이미지 OCR을 합친다.
"""
import difflib
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageOps

import mask   # ocr() 재사용

FIX = {"에뉴": "메뉴", "그릅": "그룹", "그름": "그룹", "그룸": "그룹", "간리": "관리", "활리": "관리", "영가": "평가"}


def norm(s):
    s = re.sub(r"[^0-9A-Za-z가-힣]", "", s)
    for a, b in FIX.items():
        s = s.replace(a, b)
    return s


def ocr_all(path, tmp):
    lines = mask.ocr(path, 3)
    ImageOps.invert(Image.open(path).convert("RGB")).save(tmp)
    seen = {(l["x"] // 6, l["y"] // 6) for l in lines}
    lines += [l for l in mask.ocr(tmp, 3) if (l["x"] // 6, l["y"] // 6) not in seen]
    return sorted(lines, key=lambda l: (l["y"] // 8, l["x"]))


def score(text, target):
    a, b = norm(text), norm(target)
    if not a or not b:
        return 0
    if a == b:
        return 1.0
    if b in a and len(a) <= len(b) + 2:
        return 0.9
    return difflib.SequenceMatcher(None, a, b).ratio()


def fill(part, base, cache, force):
    cap = base / part["capture"]
    if all(st.get("pbox") or st.get("box") for st in part.get("steps", [])):
        cache.setdefault(cap, [])          # OCR 불필요
    if cap not in cache:
        cache[cap] = ocr_all(cap, base / "_build" / "_inv.png")
    lines = cache[cap]
    missing = []
    W = Image.open(cap).width
    for st in part.get("steps", []):
        if st.get("pbox"):          # 폭 1000px 미리보기에서 잰 좌표 → 원본 좌표
            st["box"] = [round(v * W / 1000) for v in st["pbox"]]
            continue
        if (st.get("box") and not force) or not st.get("target"):
            continue
        scored = [(score(l["text"], st["target"]), l) for l in lines]
        top = max((s for s, _ in scored), default=0)
        if top < 0.7:
            missing.append((st["no"], st["target"]))
            continue
        hits = [l for s, l in scored if s >= top - 0.05]
        n = min(st.get("nth", 1), len(hits))
        l = hits[n - 1]
        st["box"] = [l["x"] - 4, l["y"] - 4, l["x"] + l["w"] + 4, l["y"] + l["h"] + 4]
    return missing


def main():
    p = Path(sys.argv[1])
    force = "--force" in sys.argv
    (p.parent / "_build").mkdir(exist_ok=True)
    spec = json.loads(p.read_text(encoding="utf-8"))
    cache = {}
    miss = fill(spec, p.parent, cache, force)
    for t in spec.get("tabs", []):
        miss += [(f"{t['name']}:{n}", tg) for n, tg in fill(t, p.parent, cache, force)]
    p.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    if miss:
        print("못 찾은 대상:", miss)
        for cap, lines in cache.items():
            print(cap.name, [(l["text"], l["x"], l["y"]) for l in lines])
    else:
        print("모든 라벨 좌표 채움")


if __name__ == "__main__":
    main()
