"""탭마다 클릭 → 스크롤하며 캡처 → 세로로 이어붙이기.

사용: python drive_tabs.py <설정.json> <출력폴더>
설정: {"tabs": [{"name":..., "x":..., "y":...}], "tab_row": [x1,y1,x2,y2],
       "wheel_at": [x,y], "region": [x1,y1,x2,y2], "scroll_top": y}  # 좌표는 Horizon 창 기준, 스크롤 맨 위 상태
클릭은 tab_row 안쪽 좌표만 허용한다(저장·삭제 등 다른 버튼 오클릭 방지).
"""
import json
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

HERE = Path(__file__).parent


def ps(*args):
    subprocess.run(["pwsh", "-NoProfile", "-File", *map(str, args)], check=True,
                   capture_output=True)


def capture(path):
    ps(HERE / "capture_vdi.ps1", path)
    return Image.open(path).convert("RGB")


def wheel(x, y, n):
    ps(HERE / "vdi_input.ps1", "-Action", "wheel", "-X", x, "-Y", y, "-N", n)   # 음수 N은 이름 지정 필수


def click(cfg, x, y):
    x1, y1, x2, y2 = cfg["tab_row"]
    if not (x1 <= x <= x2 and y1 <= y <= y2):
        raise ValueError(f"탭 줄 밖 클릭 거부: ({x},{y})")
    ps(HERE / "vdi_input.ps1", "-Action", "click", "-X", x, "-Y", y)


def mean_diff(a, b):
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean)


def same(a, b, box):
    return mean_diff(a.crop(box), b.crop(box)) < 0.5


def find_shift(prev, cur, box, scroll_top, band_h=60):
    """cur가 prev보다 몇 px 위로 올라갔는지(스크롤 양).
    cur 스크롤 영역에서 내용이 가장 많은 가로 띠를 골라 prev에서 가장 잘 맞는 위치를 찾는다."""
    x1, _, x2, y2 = box
    cands = range(scroll_top, y2 - band_h - 450, 20)   # 한 번에 최대 약 400px 스크롤 가정
    py = max(cands, key=lambda y: sum(ImageStat.Stat(cur.crop((x1, y, x2, y + band_h)).convert("L")).stddev))
    probe = cur.crop((x1, py, x2, py + band_h))
    best = min((mean_diff(prev.crop((x1, py + d, x2, py + d + band_h)), probe), d)
               for d in range(1, y2 - band_h - py))
    return best[1] if best[0] < 3 else None


def stitch(frames, box, shifts, scroll_top):
    """box 위쪽 ~ scroll_top 은 고정 머리(경로·MDI 탭)라 첫 장 것만 쓴다."""
    x1, y1, x2, y2 = box
    h = (y2 - y1) + sum(shifts)
    out = Image.new("RGB", (x2 - x1, h), "white")
    out.paste(frames[0].crop(box), (0, 0))
    y = 0
    for f, d in zip(frames[1:], shifts):
        y += d
        out.paste(f.crop((x1, scroll_top, x2, y2)), (0, y + scroll_top - y1))
    return out


def run(cfg, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    wx, wy = cfg["wheel_at"]
    box = tuple(cfg["region"])
    result = []
    for i, tab in enumerate(cfg["tabs"], 1):
        wheel(wx, wy, 30)                       # 맨 위로
        time.sleep(0.6)
        click(cfg, tab["x"], tab["y"])
        time.sleep(1.5)                          # 탭 내용 로딩 대기
        frames = [capture(outdir / f"raw_{i:02d}_0.png")]
        shifts = []
        for k in range(1, 20):
            wheel(wx, wy, -4)
            time.sleep(0.8)
            cur = capture(outdir / f"raw_{i:02d}_{k}.png")
            if same(frames[-1], cur, box):
                break                            # 더 내려가지 않음 = 끝
            d = find_shift(frames[-1], cur, box, cfg["scroll_top"])
            if d is None:
                raise RuntimeError(f"{tab['name']}: 겹침 위치를 찾지 못함 (raw_{i:02d}_{k})")
            frames.append(cur)
            shifts.append(d)
        img = stitch(frames, box, shifts, cfg["scroll_top"])
        name = outdir / f"tab{i:02d}_{tab['name']}.png"
        img.save(name)
        result.append({"tab": tab["name"], "file": name.name, "size": img.size, "shifts": shifts})
        print(result[-1], flush=True)
    # 원상 복구: 맨 위로, 첫 탭
    wheel(wx, wy, 30)
    time.sleep(0.6)
    click(cfg, cfg["tabs"][0]["x"], cfg["tabs"][0]["y"])
    (outdir / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2]))
