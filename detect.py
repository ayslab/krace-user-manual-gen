"""캡처 이미지에서 탭 줄·[조회] 버튼을 찾고, 클릭 후 화면이 멈출 때까지 기다리는 공통 함수.

numpy 없이 PIL만 사용. 좌표는 캡처 이미지(Horizon 창) 픽셀.
사용(감지 확인): python detect.py <캡처.png> [표시본.png]
"""
import sys
import time
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

HERE = Path(__file__).parent
TAB_SEL = (29, 41, 61)          # 선택된 탭 남색
BTN_BLUE = (20, 92, 252)        # [조회]·[저장] 공통 파랑 → 색만으로 구분 금지
QUERY_TPL = HERE / "templates" / "query_btn.png"


def color_mask(im, rgb, tol):
    """rgb에서 채널별 tol 이내인 픽셀 = 255."""
    bands = [b.point(lambda v, c=c: 255 if abs(v - c) <= tol else 0) for b, c in zip(im.convert("RGB").split(), rgb)]
    return ImageChops.multiply(ImageChops.multiply(bands[0], bands[1]), bands[2])


def blobs(mask, min_px=30):
    """이진 마스크의 연결 영역 bbox 목록 [(x1,y1,x2,y2,픽셀수)] — 가로 run 병합 방식."""
    w, h = mask.size
    data = mask.load()
    parent, box = {}, {}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    prev, nid = [], 0
    for y in range(h):
        cur, x = [], 0
        while x < w:
            if data[x, y]:
                s = x
                while x < w and data[x, y]:
                    x += 1
                parent[nid] = nid
                box[nid] = [s, y, x - 1, y, x - s]
                for ps, pe, pid in prev:
                    if ps <= x - 1 and pe >= s:
                        a, b = find(pid), find(nid)
                        if a != b:
                            parent[b] = a
                cur.append((s, x - 1, nid))
                nid += 1
            x += 1
        prev = cur
    out = {}
    for i, b in box.items():
        r = find(i)
        if r in out:
            o = out[r]
            o[0], o[1], o[2], o[3], o[4] = min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3]), o[4] + b[4]
        else:
            out[r] = list(b)
    return [tuple(b) for b in out.values() if b[4] >= min_px]


def diff(a, b):
    return sum(ImageStat.Stat(ImageChops.difference(a.convert("RGB"), b.convert("RGB"))).mean) / 3


# ---------------- [조회] 버튼 ----------------

def find_query_button(im, tpl_path=QUERY_TPL, max_diff=7, min_gap=5):
    """파란 버튼 후보 중 [조회] 견본과 가장 닮은 것 하나. 확신 없으면 None(=클릭하지 않음).
    실측(3개 화면): [조회] diff 0~4.3, [저장] 10.8~11.8. [조회]는 [저장](머리 버튼 줄)보다 아래 줄.
    반환: {"box", "center", "diff", "candidates"}"""
    # 견본: query_btn*.png (배율별 — 100%, 75% …). 후보마다 크기가 가장 가까운 견본으로 대조
    tpls = [Image.open(p).convert("RGB") for p in sorted(Path(tpl_path).parent.glob("query_btn*.png"))]
    cands, buttons = [], []
    for x1, y1, x2, y2, n in blobs(color_mask(im, BTN_BLUE, 12), 150):
        w, h = x2 - x1 + 1, y2 - y1 + 1
        if 15 <= h <= 45 and w >= h:
            buttons.append(((x1 + x2) // 2, (y1 + y2) // 2))      # 위치 조건 검사용: 크기 무관 모든 파란 버튼
        tpl = min(tpls, key=lambda t: abs(t.size[0] - w) + abs(t.size[1] - h))
        tw, th = tpl.size
        if not (0.85 * tw <= w <= 1.18 * tw and 0.85 * th <= h <= 1.18 * th):
            continue
        d = diff(im.crop((x1, y1, x2 + 1, y2 + 1)).resize((tw, th)), tpl)
        cands.append({"box": (x1, y1, x2, y2), "center": ((x1 + x2) // 2, (y1 + y2) // 2), "diff": round(d, 1)})
    cands.sort(key=lambda c: c["diff"])
    ok = [c for c in cands if c["diff"] <= max_diff]
    # 두 번째 후보와 차이가 분명하고, 다른 파란 버튼([저장] 등)보다 아래 줄이어야 한다
    none = {"box": None, "center": None, "diff": None, "candidates": cands}
    if not ok or (len(cands) > 1 and cands[1]["diff"] - ok[0]["diff"] < min_gap):
        return none
    # 주변(오른쪽 절반, 위아래 120px) 파란 버튼 중 가장 아래 줄이어야 한다 — 위 줄 [저장]과 혼동 방지
    cx, cy = ok[0]["center"]
    near = [(bx, by) for bx, by in buttons if bx > im.width / 2 and abs(by - cy) < 120 and (bx, by) != (cx, cy)]
    if any(by > cy + 5 for bx, by in near):
        return none
    return {**ok[0], "candidates": cands}


def make_query_template(im, box, out=QUERY_TPL):
    out.parent.mkdir(exist_ok=True)
    im.convert("RGB").crop(box).save(out)


# ---------------- 탭 줄 ----------------

def _is_border(p):
    """탭 테두리: 옅은 회색~푸른 회색(예: 232,234,236 / 224,232,240)."""
    return 200 <= min(p) and max(p) <= 245 and max(p) - min(p) <= 20


def find_tabs(im):
    """선택된(남색) 알약 탭을 찾고, 같은 줄에서 회색 테두리 알약을 이어 찾는다.
    반환: [{"box","center","selected"}] x순. 탭 줄이 없으면 []."""
    im = im.convert("RGB")
    px = im.load()
    W = im.width
    groups = []
    for x1, y1, x2, y2, n in blobs(color_mask(im, TAB_SEL, 10), 300):
        w, h = x2 - x1 + 1, y2 - y1 + 1
        if not (14 <= h <= 45 and 1.2 * h <= w <= 8 * h):          # 배율 75%면 약 21px
            continue
        if n > 0.97 * w * h:              # 모서리까지 꽉 찬 사각형 = 알약 아님(MDI 탭 등)
            continue
        tabs = [{"box": (x1, y1, x2, y2), "selected": True}]
        # 회색 위 테두리 run 탐색: 선택 탭 윗변 근처 몇 줄 중 run이 가장 많이 나오는 줄 사용
        best = []
        for yy in range(y1 - 1, y1 + 3):
            runs, x = [], 0
            while x < W:
                if _is_border(px[x, yy]):
                    s = x
                    while x < W and _is_border(px[x, yy]):
                        x += 1
                    if 0.6 * h <= x - s <= 8 * h:
                        runs.append((s, x - 1))
                x += 1
            if len(runs) > len(best):
                best = runs
        # 선택 탭에서 좌우로 간격 60px 이내로 이어지는 run만(다른 박스 테두리 배제)
        r = sorted(best + [(x1, x2)])
        i = r.index((x1, x2))
        keep = [(x1, x2)]
        for j in range(i + 1, len(r)):
            if r[j][0] - keep[-1][1] > 60:
                break
            keep.append(r[j])
        for j in range(i - 1, -1, -1):
            if keep[0][0] - r[j][1] > 60:
                break
            keep.insert(0, r[j])
        for s, e in keep:
            if (s, e) != (x1, x2):
                # 둥근 모서리만큼 run이 짧다 → 좌우로 h/2 보정
                tabs.append({"box": (s - h // 2 + 2, y1, e + h // 2 - 2, y2), "selected": False})
        tabs.sort(key=lambda t: t["box"][0])
        for t in tabs:
            b = t["box"]
            t["center"] = ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2)
        groups.append(tabs)
    groups = [g for g in groups if len(g) >= 2]
    return max(groups, key=len) if groups else []


def selected_index(im, tabs):
    """현재 선택(남색) 탭의 순번. 탭 클릭 성공 확인용."""
    im = im.convert("RGB")
    for i, t in enumerate(tabs):
        cx, cy = t["center"]
        if sum(abs(a - b) for a, b in zip(im.getpixel((t["box"][0] + 6, cy)), TAB_SEL)) < 30:
            return i
    return None


# ---------------- 로딩 대기 ----------------

def wait_stable(capture, box, timeout=60, interval=0.5, stable_n=3, before=None, min_wait=1.0):
    """클릭 후 업무 영역(box)이 '변한 뒤' stable_n장 연속 같으면 완료.
    before: 클릭 전 이미지. 결과가 클릭 전과 같아 변화가 없으면 min_wait+stable 판정으로 끝낸다.
    반환: (마지막 이미지, 상태 'ok'|'nochange'|'timeout', 걸린 초)"""
    t0 = time.time()
    changed = before is None
    last, same = None, 0
    time.sleep(min(interval, min_wait))
    while True:
        cur = capture()
        el = time.time() - t0
        if before is not None and not changed and diff(cur.crop(box), before.crop(box)) > 0.3:
            changed = True
        if last is not None and diff(cur.crop(box), last.crop(box)) < 0.15:
            same += 1
        else:
            same = 0
        last = cur
        if same >= stable_n - 1 and el >= min_wait:
            if changed:
                return cur, "ok", round(el, 1)
            if el >= min_wait + 3:          # 3초 넘게 아무 변화 없음
                return cur, "nochange", round(el, 1)
        if el > timeout:
            return cur, "timeout", round(el, 1)
        time.sleep(interval)


def main():
    im = Image.open(sys.argv[1]).convert("RGB")
    tabs = find_tabs(im)
    print(f"탭 {len(tabs)}개:", [(t["center"], "선택" if t["selected"] else "") for t in tabs])
    q = find_query_button(im) if QUERY_TPL.exists() else None
    if q:
        print("조회 버튼:", q["center"], "diff", q["diff"], "| 후보", [(c["center"], c["diff"]) for c in q["candidates"]])
    if len(sys.argv) > 2:
        d = ImageDraw.Draw(im)
        for t in tabs:
            d.rectangle(t["box"], outline=(255, 0, 0), width=2)
        if q and q["box"]:
            d.rectangle(q["box"], outline=(0, 200, 0), width=3)
        im.save(sys.argv[2])


if __name__ == "__main__":
    main()
