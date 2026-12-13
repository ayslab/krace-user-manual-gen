"""주메뉴별 화면의 최신 auto_nav 회차(모자이크 적용분) 목록 + 판독용 축소 미리보기.

사용: python latest_runs.py <주메뉴> [미리보기폴더]
"""
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent


def latest(item):
    d = HERE / "screens" / f"{item['screen_id']}_{item['name'].replace(' ', '')}" / "captures"
    runs = []
    for p in sorted(d.iterdir()) if d.exists() else []:
        mp = p / "meta.json"
        if mp.exists():
            m = json.loads(mp.read_text(encoding="utf-8"))
            if m.get("mode") == "auto_nav" and "masked" in m:
                runs.append((p, m))
    return runs[-1] if runs else (None, None)


def main():
    l1 = sys.argv[1]
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    items = [i for i in json.loads((HERE / "menu_list.json").read_text(encoding="utf-8")) if i["l1"] == l1 and not i["exclude"]]
    for i in items:
        r, m = latest(i)
        if not r:
            print(i["menu_id"], i["screen_id"], i["name"], "캡처 없음")
            continue
        sizes = []
        for f in m["files"]:
            im = Image.open(r / f)
            sizes.append(im.size)
            if out:
                out.mkdir(parents=True, exist_ok=True)
                im.resize((1000, int(im.height * 1000 / im.width))).save(out / f"{i['screen_id']}_{f}")
        print(i["menu_id"], i["screen_id"], i["name"], r.name, m["files"], m.get("query", {}).get("status"), sizes)


if __name__ == "__main__":
    main()
