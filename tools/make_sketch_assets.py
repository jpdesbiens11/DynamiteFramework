"""Visual assets of the two themes: icons, models of the tools, check boxes, illustrations, pictograms.

    python tools/make_sketch_assets.py

Writes (all local, no text inside the images, docs/DESIGN.md), each one twice, for « Carnet » and for « Terminal R&D »:
- static/img/icons[-term].svg            sprite of the small icons (<symbol id="i-…">, line = currentColor in Carnet): visual_icons.py, visual_flat.py;
- static/img/marks[-term]/<key>.svg      the model of each tool (left panel, Dashboard), and the signs of what is not a tool: visual_models.py;
- static/img/ticks[-term]/<kind>.svg     check boxes: visual_flat.py;
- static/img/sketch/{hero,site,empty}[-term].svg   sign-in page, map of the site, empty pages: visual_site.py, visual_models.py;
- static/img/{story,competencies,forge,bench}[-term].svg   the coloured pictograms of Diamond and of Forge (tools/*_pictos.py, competency_icons.py).
The small icon of a tool shows the same object as its model (0.7.0, D-F-050).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sketch_rough import Pen  # noqa: E402
import competency_icons  # noqa: E402  (0.60.116, D-O-129: icons of the competencies of Diamond)
import bench_pictos  # noqa: E402  (0.8.0, D-F-065: pictograms of the test bench)
import forge_pictos  # noqa: E402  (0.6.0, D-F-038: pictograms of Forge)
import story_pictos  # noqa: E402  (0.60.51, D-O-060: pictograms of the Diamond Storyline)
import visual_flat  # noqa: E402
import visual_models  # noqa: E402
import visual_site  # noqa: E402
from visual_draw import HL, INK  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent / "static" / "img"
# what waits for a person and is not a tool: a sign on its tile, its icon printed on it -- sign-<icon>: accent
SIGNS = {"news": "orange", "tickets": "blue", "changemgmt": "pink", "approve": "green", "auditlist": "red", "comment": "yellow", "message": "cyan"}


def bolt(x, y, s=1.0):
    return ("poly", [(x + 1.2 * s, y), (x - 1.6 * s, y + 4.2 * s), (x + 0.4 * s, y + 4.2 * s), (x - 0.8 * s, y + 8 * s),
                     (x + 2.4 * s, y + 3.2 * s), (x + 0.3 * s, y + 3.2 * s)], True)


def scaled(shape, s, dx, dy):
    return (shape[0], [(x * s + dx, y * s + dy) for x, y in shape[1]], shape[2])


def favicon_svg():
    pen = Pen("favicon", jitter=0.5, passes=1)
    p = [pen.fill(("rect", 3, 3, 26, 26), HL["yellow"], 0.95, 0, 0),
         pen.stroke(("rect", 3, 3, 26, 26), color=INK, width=2.2),
         pen.stroke(scaled(bolt(12, 3, 1.0), 2.4, -13, -3), color=INK, width=2.4)]
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">{}</svg>'.format("".join(p))


def write(name, text):
    path = ROOT / name
    path.parent.mkdir(exist_ok=True)
    if text.startswith("<svg") and "xmlns=" not in text[:200]:
        text = text.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    path.write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")


def main():
    for night, tail in ((False, ""), (True, "-term")):
        write("icons{}.svg".format(tail), visual_flat.sprite(night))
        for key in visual_models.MODELS:
            write("marks{}/{}.svg".format(tail, key), visual_models.mark(key, night))
        for icon, accent in SIGNS.items():
            write("marks{}/sign-{}.svg".format(tail, icon), visual_models.mark_sign(icon, HL[accent], night))
        for kind in ("off", "on", "part", "lock", "held"):
            write("ticks{}/{}.svg".format(tail, kind), visual_flat.box(kind, night))
        write("sketch/hero{}.svg".format(tail), visual_site.hero(night))
        write("sketch/site{}.svg".format(tail), visual_site.site_map(night))
        write("sketch/empty{}.svg".format(tail), visual_models.empty(night))
        write("story{}.svg".format(tail), story_pictos.sprite(Pen, HL, term=night))
        write("competencies{}.svg".format(tail), competency_icons.sprite(Pen, HL, term=night))
        write("forge{}.svg".format(tail), forge_pictos.sprite(Pen, HL, term=night))
        write("bench{}.svg".format(tail), forge_pictos.sprite(Pen, HL, term=night, pictos=bench_pictos.PICTOS, name="bench"))
    (ROOT.parent / "favicon.svg").write_text(favicon_svg() + "\n", encoding="utf-8")
    print("{} icons, {} models, {} signs, 3 illustrations, favicon, {} pictograms of the Storyline, {} of Forge, in the two themes".format(
        len(visual_flat.TOOLS) + len(visual_flat.ICONS), len(visual_models.MODELS), len(SIGNS), len(story_pictos.PICTOS), len(forge_pictos.PICTOS)))


if __name__ == "__main__":
    main()
