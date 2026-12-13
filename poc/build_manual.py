"""화면별 사용자매뉴얼 PPT(화면 / 화면 설명 / 처리 절차 3장) 생성.

사용: python build_manual.py <spec.json> [출력.pptx]
양식 원본(TEMPLATE)의 GENERAL 레이아웃 위에 그린다. 좌표·색은 ../template_spec.md 실측값(cm, 테마 색).
캡처 좌표(box, crop, mask)는 캡처 이미지 픽셀이다.
"""
import copy
import json
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageFilter
from pptx import Presentation
from pptx.enum.dml import MSO_THEME_COLOR as T
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Cm, Pt

TEMPLATE_NAME = "KSPO_SCM_S0211_사용자매뉴얼_탬플릿.pptx"
# 저장소 templates/ 우선, 없으면 ~/Downloads (이 PC는 Office 문서가 자동 삭제될 수 있음 → git restore로 복구)
TEMPLATE = next((p for p in (Path(__file__).resolve().parent.parent / "templates" / TEMPLATE_NAME,
                             Path.home() / "Downloads" / TEMPLATE_NAME) if p.exists()),
                Path(__file__).resolve().parent.parent / "templates" / TEMPLATE_NAME)
LAYOUT = "GENERAL"
AREA = (0.93, 3.56, 25.65, 11.62)      # 캡처 그림 영역 x, y, w, h
LABEL_D = 0.53                         # 캡처 위 번호 라벨 지름
CONTENT_BOTTOM = 17.6                  # 바닥글(17.83) 위 본문 하한
warnings = []


def text_box(slide, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None):
    """runs: [(text, pt, theme_color, bold), ...] 한 문단. 글꼴은 테마(맑은 고딕) 상속."""
    tb = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    for text, size, color, bold in runs:
        r = p.add_run()
        r.text = text
        r.font.size, r.font.bold = Pt(size), bold
        r.font.color.theme_color = color
    if name:
        tb.name = name
    return tb


def shape(slide, kind, x, y, w, h, fill=None, line=None, adj=None, name=None):
    s = slide.shapes.add_shape(kind, Cm(x), Cm(y), Cm(w), Cm(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.theme_color = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.theme_color = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    if adj is not None:
        s.adjustments[0] = adj
    if name:
        s.name = name
    return s


def number_label(slide, x, y, d, no, size, name):
    """양식처럼 원 + 같은 위치 텍스트 상자 한 쌍."""
    shape(slide, MSO_SHAPE.OVAL, x, y, d, d, fill=T.ACCENT_3, name=f"{name}_{no}")
    text_box(slide, x, y, d, d, [(str(no), size, T.TEXT_1, True)],
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name=f"{name}_text_{no}")


def new_slide(prs, title):
    layout = next(l for l in prs.slide_layouts if l.name == LAYOUT)
    s = prs.slides.add_slide(layout)
    # 양식 제목 자리표시자는 idx=101이라 shapes.title(idx 0)로는 안 잡힌다 → 종류로 찾는다
    next(p for p in s.placeholders if p.placeholder_format.type == 1).text_frame.text = title  # TITLE
    # 쪽번호 자리표시자는 add_slide가 복제하지 않으므로 레이아웃에서 복사
    for sp in layout.placeholders:
        if sp.placeholder_format.type is not None and sp.placeholder_format.type == 13:  # SLIDE_NUMBER
            s.shapes._spTree.append(copy.deepcopy(sp._element))
    return s


def clear_slides(prs):
    """양식에 들어 있는 샘플 슬라이드 제거(저장 시 참조 끊긴 부분은 빠진다)."""
    lst = prs.slides._sldIdLst
    for sld in list(lst):
        prs.part.drop_rel(sld.rId)
        lst.remove(sld)


def text_width(s, pt):
    """대략적 글자 폭(cm): 한글 1em, 그 외 0.55em."""
    em = pt / 72 * 2.54
    return sum(em if ord(c) > 0x2E80 else em * 0.55 for c in s)


def label_center(box, pos, r):
    """r: 라벨 반지름(캡처 이미지 px). 반환도 캡처 px."""
    x1, y1, x2, y2 = box
    if pos == "left":
        return x1 - r - 3, (y1 + y2) / 2
    if pos == "right":
        return x2 + r + 3, (y1 + y2) / 2
    if pos == "corner":                       # 넓은 영역: 왼쪽 위 모서리에 걸침
        return x1, y1
    return (x1 + x2) / 2, y1 - r - 2          # top


def prepare_image(part, base):
    """crop(자르기)·mask(흐림) 적용본을 _build/ 에 저장. 좌표는 원본 캡처 기준, 반환 offset으로 보정."""
    src = base / part["capture"]
    crop, mask = part.get("crop"), part.get("mask", [])
    if not crop and not mask:
        return src, (0, 0)
    im = Image.open(src).convert("RGB")
    for b in mask:
        im.paste(im.crop(b).filter(ImageFilter.GaussianBlur(7)), tuple(b[:2]))
    if crop:
        im = im.crop(crop)
    out = base / "_build" / f"{Path(part['capture']).stem}_{(crop or [0, 0])[1]}.png"
    out.parent.mkdir(exist_ok=True)
    im.save(out)
    return out, tuple((crop or [0, 0])[:2])


def fit_image(iw, ih):
    """캡처를 AREA에 비율 유지로 맞춘 (left, top, k[cm/px])."""
    ax, ay, aw, ah = AREA
    k = min(aw / iw, ah / ih)
    return ax + (aw - iw * k) / 2, ay + (ah - ih * k) / 2, k


def slide_screen(prs, part, base, title):
    s = new_slide(prs, title)
    img, (dx, dy) = prepare_image(part, base)
    iw, ih = Image.open(img).size
    ox, oy, k = fit_image(iw, ih)
    shape(s, MSO_SHAPE.RECTANGLE, ox - 0.08, oy - 0.08, iw * k + 0.16, ih * k + 0.16, line=T.ACCENT_6, name="capture_frame")
    pic = s.shapes.add_picture(str(img), Cm(ox), Cm(oy), Cm(iw * k), Cm(ih * k))
    pic.name = "screen-capture"
    for st in part["steps"]:
        x1, y1, x2, y2 = st["box"]
        cx, cy = label_center((x1 - dx, y1 - dy, x2 - dx, y2 - dy), st.get("pos", "top"), LABEL_D / 2 / k)
        number_label(s, ox + cx * k - LABEL_D / 2, oy + cy * k - LABEL_D / 2, LABEL_D, st["no"], 8, "label")
    return s


def section(s, y, head, items, step):
    """구역 상자 + 머리 탭 + 항목. items: [(굵은 용어 or None, 본문)]. 다음 구역 y 반환."""
    x, w = 0.76, 25.98
    h = 1.32 + step * len(items) + 0.16
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=T.BACKGROUND_1, line=T.ACCENT_6, adj=0.06349)
    tab = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.38, y + 0.25, 3.17, 0.86, fill=T.TEXT_2, adj=0.23529)
    tf = tab.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Cm(0.01)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = head
    r.font.size, r.font.bold = Pt(13), True
    r.font.color.theme_color = T.BACKGROUND_1
    for i, (term, body) in enumerate(items):
        iy = y + 1.32 + i * step
        shape(s, MSO_SHAPE.OVAL, 1.73, iy + 0.2, 0.25, 0.25, fill=T.ACCENT_3)
        runs = ([(term, 13, T.TEXT_1, True), ("  ", 13, T.TEXT_1, False)] if term else []) + [(body, 13, T.TEXT_1, False)]
        text_box(s, 2.34, iy, 24.0, 0.86, runs)
        if text_width((term + "  " if term else "") + body, 13) > 24.0:
            warnings.append(f"[{head}] 한 줄 초과 추정: {(term or '')} {body}")
    return y + h + 0.25


def slide_desc(prs, spec):
    s = new_slide(prs, f"{spec['screen_name']} 화면 설명")
    groups = [("개요", list(spec["overview"].items())),
              ("주요기능", spec["functions"]),
              ("참고사항", [(None, n) for n in spec["notes"]])]
    n = sum(len(g[1]) for g in groups)
    # 양식 간격 0.86. 항목이 많아 바닥글에 닿으면 간격만 줄인다.
    step = min(0.86, (CONTENT_BOTTOM - 3.56 - 3 * (1.48 + 0.25) + 0.25) / n)
    if step < 0.7:
        warnings.append(f"화면 설명 항목 {n}개 — 간격 {step:.2f}cm로 좁음, 항목 축소 검토")
    y = 3.56
    for head, items in groups:
        y = section(s, y, head, items, step)
    if spec.get("verify"):
        s.notes_slide.notes_text_frame.text = "[검토 필요]\n" + "\n".join(spec["verify"])
    return s


def slide_steps(prs, steps, title):
    """카드 10개(5열×2행)씩 한 장. 넘치면 '(계속)' 장으로 이어서 만든다."""
    for n in range(0, len(steps), 10):
        chunk = steps[n:n + 10]
        s = new_slide(prs, title if n == 0 else f"{title} (계속)")
        for i, st in enumerate(chunk):
            row, col = divmod(i, 5)
            x, y = 0.76 + col * 5.31, (3.81, 10.79)[row]
            shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, 4.75, 6.35, fill=T.BACKGROUND_2, adj=0.04278, name=f"card_{st['no']}")
            number_label(s, x + 0.46, y + 0.46, 1.02, st["no"], 13, "step")
            text_box(s, x + 0.46, y + 1.78, 3.84, 1.14, [(st["title"], 13, T.TEXT_2, True)], anchor=MSO_ANCHOR.MIDDLE)
            text_box(s, x + 0.46, y + 3.05, 3.84, 3.05, [(st["desc"], 11, T.TEXT_1, False)])
            if col < 4 and i < len(chunk) - 1:
                shape(s, MSO_SHAPE.CHEVRON, x + 4.83, y + 2.79, 0.41, 0.76, fill=T.ACCENT_5, name=f"step-arrow-{st['no']}")
            if text_width(st["title"], 13) > 3.84 * 2:
                warnings.append(f"단계 {st['no']} 제목 2줄 초과 추정: {st['title']}")
            if text_width(st["desc"], 11) > 3.84 * 6 * 0.9:
                warnings.append(f"단계 {st['no']} 설명 6줄 초과 추정: {st['desc']}")


def main():
    """spec: 화면 공통(capture/steps/overview/functions/notes) + 선택 tabs[{name, capture, crop, mask, steps}].
    tabs가 있으면 공통 3장 뒤에 탭마다 화면·처리 절차 장을 붙인다(A안)."""
    spec_path = Path(sys.argv[1])
    base = spec_path.parent
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    now = datetime.now()
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else \
        base / "output" / f"{spec['screen_name']}_사용자매뉴얼_{now:%Y%m%d_%H%M}.pptx"
    out.parent.mkdir(exist_ok=True)
    if not TEMPLATE.exists():
        sys.exit(f"양식 원본이 없습니다(자동 삭제됐을 수 있음). 'git restore templates' 로 복구: {TEMPLATE}")
    prs = Presentation(str(TEMPLATE))
    clear_slides(prs)
    name = spec["screen_name"]
    slide_screen(prs, spec, base, f"{name} 화면")
    slide_desc(prs, spec)
    slide_steps(prs, spec["steps"], f"{name} 처리 절차")
    for tab in spec.get("tabs", []):
        kind = tab.get("kind", "탭")
        slide_screen(prs, tab, base, f"{name} - {tab['name']} {kind}")
        slide_steps(prs, tab["steps"], f"{tab['name']} {kind} 처리 절차")
    prs.save(out)
    print("saved", out, "slides", len(prs.slides))
    for w in warnings:
        print("  경고:", w)
    # 화면 폴더 이력: 어떤 명세·캡처로 언제 만들었는지
    captures = sorted({spec["capture"]} | {t["capture"] for t in spec.get("tabs", [])})
    rec = {"time": now.isoformat(timespec="seconds"), "type": "build", "spec": spec_path.name,
           "captures": captures, "output": out.name, "slides": len(prs.slides), "warnings": warnings}
    with open(base / "history.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
