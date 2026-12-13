"""화면 단위 디렉터리에 캡처 회차를 새로 만들어 저장하고 이력을 남긴다(기존 회차는 덮어쓰지 않음).

사용: python capture_screen.py <메뉴ID(=scrId)> [--tabs]
  menu_list.json에서 화면ID·이름을 찾아 screens/<화면ID>_<화면명>/ 에 저장
  단순 화면: captures/<YYYYMMDD_HHMMSS>/screen.png
  --tabs   : 같은 폴더에 drive_tabs 결과(tabNN_*.png, raw_*, result.json). screens/<...>/config.json 필요
회차 폴더에 meta.json(시각·화면·사용 설정)을, 화면 폴더 history.jsonl에 한 줄을 추가한다.
"""
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).parent


def lookup(menu_id):
    items = json.loads((HERE / "menu_list.json").read_text(encoding="utf-8"))
    m = next((i for i in items if i["menu_id"] == str(menu_id)), None)
    if not m or not m["screen_id"]:
        sys.exit(f"menu_list.json에 메뉴ID {menu_id}(화면ID 있음)가 없습니다.")
    return m


def screen_dir(m):
    return HERE / "screens" / f"{m['screen_id']}_{m['name'].replace(' ', '')}"


def log(sdir, rec):
    with open(sdir / "history.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    tabs = "--tabs" in sys.argv
    m = lookup(args[0])
    sdir = screen_dir(m)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    run = sdir / "captures" / ts
    run.mkdir(parents=True)
    meta = {"time": datetime.now().isoformat(timespec="seconds"), "menu_id": m["menu_id"],
            "screen_id": m["screen_id"], "screen_name": m["name"], "path": m["path"],
            "mode": "tabs" if tabs else "single"}
    if tabs:
        cfg_path = sdir / "config.json"
        if not cfg_path.exists():
            sys.exit(f"탭 설정이 없습니다: {cfg_path}")
        shutil.copy(cfg_path, run / "config.json")          # 이 회차에 쓴 설정 보존
        import drive_tabs
        drive_tabs.run(json.loads(cfg_path.read_text(encoding="utf-8")), run)
    else:
        r = subprocess.run(["pwsh", "-NoProfile", "-File", str(HERE / "capture_vdi.ps1"), str(run / "screen.png")],
                           check=True, capture_output=True, text=True)
        meta["window"] = r.stdout.strip()
    meta["files"] = sorted(p.name for p in run.glob("*.png") if not p.name.startswith("raw_"))
    (run / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    log(sdir, {"time": meta["time"], "type": "capture", "run": ts, "mode": meta["mode"], "files": meta["files"]})
    print("captured", run)
    print("  명세(spec.json)의 capture 경로를 이 회차로 바꿔야 PPT에 반영됩니다:", f"captures/{ts}/...")


if __name__ == "__main__":
    main()
