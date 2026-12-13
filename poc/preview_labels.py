"""PPT를 열 수 없는 환경용 검증: 화면 장마다 캡처+번호 라벨을 그린 미리보기를 한 장으로 모으고 라벨 겹침을 보고한다.

사용: python preview_labels.py <spec.json> [출력.png]
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import build_manual as b

S = 36                                 # 미리보기 px/cm
AREA_W, AREA_H = int(b.AREA[2] * S), int(b.AREA[3] * S)


def render(part, base):
    img_path, (dx, dy) = b.prepare_image(part, base)
    im = Image.open(img_path).convert("RGB")
    k = min(AREA_W / im.width, AREA_H / im.height)
    im = im.resize((int(im.width * k), int(im.height * k)))
    d = ImageDraw.Draw(im)
    r = b.LABEL_D / 2 * S
    pts = []
    for st in part["steps"]:
        x1, y1, x2, y2 = st["box"]
        cx, cy = b.label_center((x1 - dx, y1 - dy, x2 - dx, y2 - dy), st.get("pos", "top"), r / k)
        cx, cy = cx * k, cy * k
        pts.append((st["no"], cx, cy))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(245, 164, 71))
        d.text((cx - 4, cy - 6), str(st["no"]), fill=(0, 0, 0))
    overlaps = [(a[0], c[0]) for i, a in enumerate(pts) for c in pts[i + 1:]
                if ((a[1] - c[1]) ** 2 + (a[2] - c[2]) ** 2) ** 0.5 < 2 * r]
    outside = [n for n, x, y in pts if not (0 <= x - r and x + r <= im.width and 0 <= y - r and y + r <= im.height)]
    return im, overlaps, outside


def main():
    spec_path = Path(sys.argv[1])
    base = spec_path.parent
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    parts = [("공통", spec)] + [(t["name"], t) for t in spec.get("tabs", [])]
    ims = []
    for name, part in parts:
        im, ov, outside = render(part, base)
        print(f"{name}: 라벨 {len(part['steps'])}개, 겹침 {ov or '없음'}, 이미지 밖 {outside or '없음'}")
        ims.append(im)
    W = AREA_W
    sheet = Image.new("RGB", (W * 2 + 10, sum(max(i.height for i in ims[j:j + 2]) + 10 for j in range(0, len(ims), 2))), "gray")
    y = 0
    for j in range(0, len(ims), 2):
        for c, im in enumerate(ims[j:j + 2]):
            sheet.paste(im, (c * (W + 10), y))
        y += max(i.height for i in ims[j:j + 2]) + 10
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else base / f"preview_{spec_path.stem}.png"
    sheet.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()
