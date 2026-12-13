"""좌측 사이드바 메뉴를 따라 화면을 차례로 열고 [조회] → 탭 전체(스크롤 포함) 캡처.

사용: python auto_nav.py <주메뉴(L1)> [그룹(L2) ...]
  예) python auto_nav.py 시스템공통            (해당 주메뉴 전체)
      python auto_nav.py 시스템공통 메뉴관리    (그룹만)
전제: VDI에서 해당 주메뉴의 사이드바가 열려 있는 상태(시스템 아이콘 선택).
허용 클릭: ① 사이드바 안 OCR로 찾은 메뉴 글자 ② 감지한 탭 ③ 견본 대조를 통과한 [조회]. 그 밖은 클릭하지 않는다.
결과: screens/<화면ID>_<화면명>/captures/<시각>/(screen.png, tabNN_*.png, meta.json) + history.jsonl,
      runs/<시각>_<주메뉴>.json(전체 요약)
"""
import difflib
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from PIL import Image

import detect
import drive_tabs as dt
import mask

HERE = Path(__file__).parent
# 좌표: Horizon 창 1936x1048, 브라우저 배율 75% 실측(12-12). 배율이 바뀌면 다시 잰다.
SIDE = (70, 200, 220, 1000)          # 사이드바(메뉴 글자) 영역 — 메뉴 클릭은 이 안에서만
CONTENT = (224, 255, 1912, 995)      # 업무 화면 영역(로딩 대기 판정)
TITLE = (224, 275, 1300, 345)        # 화면 제목 OCR 영역(가장 큰 글씨를 제목으로)
REGION = (224, 200, 1912, 995)       # 스크롤 이어붙이기 영역
SCROLL_TOP = 285                     # 이 아래가 스크롤되는 부분(위는 경로·MDI 탭 고정)
WHEEL_AT = (230, 650)                # 휠은 사이드바와 업무 상자 사이 여백(그리드 위 금지)
TMP = HERE / "_scratch" / "nav"


def cap(name="cur.png"):
    TMP.mkdir(parents=True, exist_ok=True)
    return dt.capture(TMP / name)


def ocr(im, box, scale=3):
    TMP.mkdir(parents=True, exist_ok=True)
    p = TMP / "ocr.png"
    im.crop(box).save(p)
    r = subprocess.run(["powershell.exe", "-NoProfile", "-File", str(HERE / "ocr.ps1"), "-Path", str(p), "-Scale", str(scale)],
                       capture_output=True, text=True, encoding="utf-8", check=True)
    lines = json.loads(r.stdout.strip() or "[]")
    for ln in lines:
        ln["x"] += box[0]
        ln["y"] += box[1]
    return lines


OCR_FIX = {"간리": "관리", "에뉴": "메뉴", "완림": "알림", "할림": "알림", "활리": "관리", "돨리": "관리"}  # 작은 글씨 오독(실측)


def norm(s):
    s = s.replace(" ", "").replace("|", "").replace("I", "")
    for a, b in OCR_FIX.items():
        s = s.replace(a, b)
    return s


def similar(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def click(x, y, allowed, why):
    x1, y1, x2, y2 = allowed
    if not (x1 <= x <= x2 and y1 <= y <= y2):
        raise RuntimeError(f"허용 영역 밖 클릭 거부({why}): ({x},{y}) not in {allowed}")
    dt.ps(HERE / "vdi_input.ps1", "-Action", "click", "-X", int(x), "-Y", int(y))


def side_items():
    """사이드바 OCR → 그룹(큰 글씨)과 하위 메뉴(작은 글씨). 배율에 따라 크기가 달라 상대 비교로 나눈다."""
    im = cap()
    lines = sorted((l for l in ocr(im, SIDE) if len(l["text"].strip()) >= 2), key=lambda l: l["y"])  # 한 글자 잡음 제외
    hs = sorted(l["h"] for l in lines)
    cut = (hs[0] + hs[-1]) / 2 if hs and hs[-1] - hs[0] >= 2 else 0
    out = [{**ln, "group": ln["h"] > cut, "cx": ln["x"] + ln["w"] // 2, "cy": ln["y"] + ln["h"] // 2} for ln in lines]
    return im, out


def find_line(items, name, group, after_y=-1, before_y=10 ** 6, others=()):
    """others: 같은 그룹의 다른 메뉴명 — OCR 글자가 그쪽과 더 비슷하면 고르지 않는다(팀권한관리/개별권한관리 오클릭 방지)."""
    cands = [i for i in items if i["group"] == group and after_y < i["cy"] < before_y]
    cands = [i for i in cands if all(similar(i["text"], name) > similar(i["text"], o) for o in others if o != name)]
    best = max(cands, key=lambda i: similar(i["text"], name), default=None)
    return best if best and similar(best["text"], name) >= (0.75 if group else 0.6) else None


def wait(before, box=CONTENT, timeout=90):
    return detect.wait_stable(lambda: cap(), box, timeout=timeout, before=before)


def capture_page(path):
    """맨 위로 올린 뒤 휠로 내려가며 캡처·이어붙이기. 반환: (이미지, 메모)"""
    dt.wheel(*WHEEL_AT, 30)
    time.sleep(0.6)
    frames, shifts, note = [cap()], [], ""
    for k in range(1, 15):
        dt.wheel(*WHEEL_AT, -4)
        time.sleep(0.8)
        cur = cap()
        if dt.same(frames[-1], cur, REGION):
            break
        d = dt.find_shift(frames[-1], cur, REGION, SCROLL_TOP)
        if d is None:
            note = f"스크롤 {k}회차 겹침 못 찾음 → 그 앞까지만 이어붙임"
            break
        frames.append(cur)
        shifts.append(d)
    img = dt.stitch(frames, REGION, shifts, SCROLL_TOP) if len(frames) > 1 else frames[0].crop(REGION)
    img.save(path)
    dt.wheel(*WHEEL_AT, 30)
    time.sleep(0.4)
    return img, note


def do_screen(m, run_dir, log):
    """화면이 열린 상태에서: 제목 확인 → [조회] → 탭별 캡처."""
    meta = {"menu_id": m["menu_id"], "screen_id": m["screen_id"], "screen_name": m["name"], "path": m["path"]}
    im = cap()
    tl = ocr(im, TITLE)
    title = max(tl, key=lambda l: l["h"])["text"] if tl else ""
    meta["title_ocr"] = title
    meta["title_ok"] = similar(title, m["name"]) >= 0.8 or norm(m["name"]) in norm(title)
    q = detect.find_query_button(im)
    meta["required"] = bool(q["center"]) and has_required(im, q["center"])
    if meta["required"]:
        meta["query"] = {"status": "필수조건 있음 → 조회 생략"}
    elif q["center"]:
        click(*q["center"], allowed=q["box"], why="조회")
        im, st, sec = wait(im)
        meta["query"] = {"status": st, "sec": sec}
    else:
        meta["query"] = {"status": "버튼 없음/불확실", "candidates": q["candidates"][:3]}
    tabs = detect.find_tabs(im)
    meta["tabs"] = len(tabs)
    files, notes = [], []
    if len(tabs) >= 2:
        for i, t in enumerate(tabs, 1):
            for attempt in (1, 2):
                before = cap()
                click(*t["center"], allowed=t["box"], why="탭")
                _, st, sec = wait(before, timeout=60)
                if detect.selected_index(cap(), tabs) == i - 1:
                    break
            else:
                notes.append(f"탭{i}: 선택 확인 실패")
            img, note = capture_page(run_dir / f"tab{i:02d}.png")
            files.append(f"tab{i:02d}.png")
            if note:
                notes.append(f"탭{i}: {note}")
            log(f"    탭 {i}/{len(tabs)} 대기 {st} {sec}s {img.size}")
        before = cap()
        click(*tabs[0]["center"], allowed=tabs[0]["box"], why="탭 원복")
        wait(before, timeout=30)
        meta["tabs_captured"] = len(files)
    img, note = capture_page(run_dir / "screen.png")
    files.insert(0, "screen.png")
    if note:
        notes.append(f"화면: {note}")
    # 개인정보 모자이크(저장 즉시). 로그인 사용자명: REGION 기준 우측 상단 고정
    lx = 1780 - REGION[0]
    meta["masked"] = {f: mask.mask_image(run_dir / f, (lx, 0, REGION[2] - REGION[0], 48)) for f in files}
    meta.update({"files": files, "notes": notes})
    return meta


def has_required(im, qc):
    """[조회]와 같은 줄 검색 영역에 빨간 '*'(필수 표시)가 있는가."""
    qx, qy = qc
    px = im.convert("RGB").load()
    n = sum(1 for x in range(REGION[0], qx - 60) for y in range(qy - 22, qy + 22)
            if px[x, y][0] > 200 and px[x, y][1] < 90 and px[x, y][2] < 90)
    return n >= 3


def close_screen():
    """제목 줄 오른쪽 버튼 중 '닫기'를 OCR로 찾아 클릭. MDI 10개 제한 때문에 필수."""
    dt.wheel(*WHEEL_AT, 30)                      # 맨 위로(스크롤 중이면 OCR 실패)
    time.sleep(1.5)
    for _ in range(3):
        im = cap()
        box = (1300, 250, 1912, 380)
        hit = next((l for l in ocr(im, box) if l["text"].replace(" ", "") in ("닫기", "단기")), None)
        if not hit:
            time.sleep(1.5)
            continue
        b = (hit["x"] - 10, hit["y"] - 8, hit["x"] + hit["w"] + 10, hit["y"] + hit["h"] + 8)
        click((b[0] + b[2]) // 2, (b[1] + b[3]) // 2, b, "닫기")
        wait(im, timeout=30)
        return closed(im)
    # [닫기] 버튼이 없는 화면(예: 경주준비사항보고) → 활성 MDI 탭(남색)의 × 클릭
    im = cap()
    row = (224, 240, 1760, 300)
    tabs = [b for b in detect.blobs(detect.color_mask(im.crop(row), (52, 64, 84), 25), 200)
            if 80 <= b[2] - b[0] <= 260 and 18 <= b[3] - b[1] <= 35]
    if len(tabs) != 1:
        return False
    x1, y1, x2, y2, _ = tabs[0]
    box = (row[0] + x2 - 22, row[1] + y1, row[0] + x2, row[1] + y2)
    click(box[2] - 10, (box[1] + box[3]) // 2, box, "MDI 탭 닫기(×)")
    wait(im, timeout=30)
    return closed(im)


def closed(before):
    """닫기 확인: 제목 영역 글자가 바뀌었는가."""
    t0 = [l["text"] for l in ocr(before, TITLE)]
    t1 = [l["text"] for l in ocr(cap(), TITLE)]
    return t0 != t1


def main():
    # 인수: 주메뉴 [그룹명 ...] [메뉴ID ...]  (숫자 = 메뉴ID만 다시 찍기)
    l1 = sys.argv[1]
    ids = {a for a in sys.argv[2:] if a.isdigit()}
    groups = [a for a in sys.argv[2:] if not a.isdigit()]
    all_items = [i for i in json.loads((HERE / "menu_list.json").read_text(encoding="utf-8"))
                 if i["l1"] == l1 and not i["exclude"]]
    if ids:
        groups = groups or sorted({i["l2"] for i in all_items if i["menu_id"] in ids})
    items = [i for i in all_items if not groups or i["l2"] in groups]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    (HERE / "runs").mkdir(exist_ok=True)
    summary_path = HERE / "runs" / f"{ts}_{l1}.json"
    summary = []

    def log(s):
        print(s, flush=True)

    order = []
    for i in items:
        if i["l2"] not in order:
            order.append(i["l2"])
    for g in order:
        group_all = [i for i in items if i["l2"] == g]
        leaves = [i for i in group_all if not ids or i["menu_id"] in ids]
        if not leaves:
            continue
        _, side = side_items()
        if not find_line(side, g, group=True):
            for m in leaves:
                summary.append({**{k: m[k] for k in ("menu_id", "screen_id", "name", "path")}, "status": "사이드바에 그룹 없음"})
            log(f"[{g}] 사이드바에 없음 → 건너뜀")
            continue
        for m in leaves:
            name = m["l3"] or m["name"]
            rec = {k: m[k] for k in ("menu_id", "screen_id", "name", "path")}
            leaf, clicked = None, False
            for attempt in range(4):                 # 다른 메뉴 선택 시 그룹이 접히므로 매번 확인·펼침(클릭은 1회만)
                _, side = side_items()
                head = find_line(side, g, group=True)
                if not head:
                    break
                nxt = min((i["cy"] for i in side if i["group"] and i["cy"] > head["cy"]), default=SIDE[3])
                names = [x["l3"] or x["name"] for x in group_all]
                leaf = find_line(side, name, group=False, after_y=head["cy"], before_y=nxt, others=names)
                if not leaf and nxt - head["cy"] > 70:
                    # 펼쳐져 있는데 못 읽음 = 선택된 메뉴(파란 바탕 흰 글자) → 반전해서 다시 OCR
                    from PIL import ImageOps
                    span = (SIDE[0], head["cy"] + 10, SIDE[2], nxt - 10)
                    inv = ImageOps.invert(cap().convert("RGB"))
                    extra = [{**l, "group": False, "cx": l["x"] + l["w"] // 2, "cy": l["y"] + l["h"] // 2}
                             for l in ocr(inv, span)]
                    leaf = find_line(extra, name, group=False, others=names)
                    if not leaf:
                        # 순번으로 위치 계산(실측: 첫 메뉴 = 그룹 제목 +43px, 간격 33px). 틀리면 제목 확인에서 걸러진다
                        cy = head["cy"] + 43 + names.index(name) * 33
                        if cy < nxt - 10:
                            leaf = {"cx": head["cx"] + 10, "cy": cy, "text": "(위치 추정)"}
                if leaf:
                    break
                if not clicked and not any(not i["group"] and head["cy"] < i["cy"] < nxt for i in side):
                    click(head["cx"], head["cy"], SIDE, "그룹 펼치기")
                    clicked = True
                time.sleep(1.5)
            if not leaf:
                summary.append({**rec, "status": "사이드바에서 못 찾음",
                                "side_ocr": [(i["text"], i["h"], i["cy"]) for i in side]})
                log(f"[{g}] {name}: 사이드바에서 못 찾음")
                continue
            log(f"[{g}] {name} ({m['screen_id']}) 열기")
            before = cap()
            click(leaf["cx"], leaf["cy"], SIDE, "메뉴")
            _, st, sec = wait(before)
            sdir = HERE / "screens" / f"{m['screen_id']}_{m['name'].replace(' ', '')}"
            run_ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            run_dir = sdir / "captures" / run_ts
            run_dir.mkdir(parents=True)
            try:
                meta = do_screen(m, run_dir, log)
                meta["open"] = {"status": st, "sec": sec}
                status = "ok" if meta["title_ok"] else "제목 불일치(확인 필요)"
            except Exception as e:          # 한 화면 실패가 전체를 멈추지 않게
                meta, status = {"error": str(e)}, f"오류: {e}"
            meta.update({"time": datetime.now().isoformat(timespec="seconds"), "mode": "auto_nav", "status": status})
            (run_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
            with open(sdir / "history.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"time": meta["time"], "type": "capture", "run": run_ts, "mode": "auto_nav",
                                    "files": meta.get("files", []), "status": status}, ensure_ascii=False) + "\n")
            summary.append({**rec, "status": status, "run": f"{sdir.name}/captures/{run_ts}",
                            "query": meta.get("query", {}).get("status"), "tabs": meta.get("tabs"),
                            "title_ocr": meta.get("title_ocr"), "notes": meta.get("notes")})
            log(f"    → {status}, 조회 {summary[-1]['query']}, 탭 {summary[-1]['tabs']}, 제목 '{summary[-1]['title_ocr']}'")
            summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
            if not close_screen():
                log("    [닫기] 실패 → MDI 10개 제한 위험으로 순회 중단")
                summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
                return
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"완료: {summary_path}")


if __name__ == "__main__":
    main()
