"""주메뉴의 최신 회차 캡처 전체에 모자이크를 다시 적용(규칙 보강 후). 사용: python remask.py <주메뉴>"""
import json
import sys

import mask
from latest_runs import HERE, latest

for i in json.loads((HERE / "menu_list.json").read_text(encoding="utf-8")):
    if i["l1"] != sys.argv[1] or i["exclude"]:
        continue
    r, m = latest(i)
    if not r:
        continue
    for f in m["files"]:
        hits = mask.mask_image(r / f, (1780 - 224, 0, 1912 - 224, 48))
        print(i["screen_id"], f, hits)
