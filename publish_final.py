"""화면별 최신 PPT를 주메뉴(1depth) 폴더에 최종본 이름으로 복사.

사용: python publish_final.py <주메뉴>
결과: screens/<주메뉴>/KSPO_SCM_S0211_사용자매뉴얼({메뉴명}).pptx  (같은 이름이 있으면 덮어씀)
"""
import json
import shutil
import sys

from latest_runs import HERE

l1 = sys.argv[1]
dest = HERE / "screens" / l1
dest.mkdir(exist_ok=True)
for i in json.loads((HERE / "menu_list.json").read_text(encoding="utf-8")):
    if i["l1"] != l1 or i["exclude"]:
        continue
    if sys.argv[2:] and i["screen_id"] not in sys.argv[2:]:
        continue
    name = i["name"].replace(" ", "")
    out = HERE / "screens" / f"{i['screen_id']}_{name}" / "output"
    ppts = sorted(out.glob("*.pptx")) if out.exists() else []
    if not ppts:
        print("없음", i["screen_id"], name)
        continue
    target = dest / f"KSPO_SCM_S0211_사용자매뉴얼({name}).pptx"
    shutil.copy2(ppts[-1], target)
    print(target.name, "←", ppts[-1].name)
