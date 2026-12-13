"""menu_tree.md(계층 메뉴 표, 빈 칸 = 위 행과 같은 상위) → menu_list.json.

사용: python menu_tree.py
각 항목: {l1, l2, l3, l4, name, path, menu_id, screen_id, exclude}
- 메뉴ID = 주소창 scrId (지사기본정보 관리 85 = scrId=85로 확인)
- 최하위 칸이 비면 그 앞 단계가 화면 이름(시스템공통은 3단계)
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
EXCLUDE = {"DashBoard": "대시보드", "DEVSAMPLE": "개발 예제", "": "화면ID 없음"}


def main():
    rows = [l for l in (HERE / "menu_tree.md").read_text(encoding="utf-8").splitlines() if l.startswith("|")][2:]
    cur = ["", "", "", ""]
    items = []
    for line in rows:
        cells = line.split("|")[1:-1]
        lv, mid, sid = cells[:4], cells[4].strip(), cells[5].strip()
        first = next(i for i, c in enumerate(lv) if c.strip())     # 처음 값이 있는 단계부터 새 값
        for i in range(first, 4):
            cur[i] = lv[i].strip()
        names = [c for c in cur if c]
        items.append({"l1": cur[0], "l2": cur[1], "l3": cur[2], "l4": cur[3],
                      "name": names[-1], "path": " > ".join(names),
                      "menu_id": mid, "screen_id": sid,
                      "exclude": EXCLUDE.get(sid)})
    (HERE / "menu_list.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    ids = [i["menu_id"] for i in items]
    sids = [i["screen_id"] for i in items if i["screen_id"]]
    target = [i for i in items if not i["exclude"]]
    print(f"전체 {len(items)}행, 대상 {len(target)}, 제외 {len(items) - len(target)}")
    print("메뉴ID 중복:", sorted({x for x in ids if ids.count(x) > 1}) or "없음")
    print("화면ID 중복:", sorted({x for x in sids if sids.count(x) > 1}) or "없음")
    by_l1 = {}
    for i in target:
        by_l1[i["l1"]] = by_l1.get(i["l1"], 0) + 1
    print("주메뉴별:", by_l1)


if __name__ == "__main__":
    main()
