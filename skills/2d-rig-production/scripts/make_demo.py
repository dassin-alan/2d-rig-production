"""Create an original, three-layer geometric robot in a new directory."""
import argparse
from pathlib import Path
import shutil

from PIL import Image, ImageDraw

from common import write_json
from build_file_fallback import build_project_fallback


def create(project):
    project.mkdir(parents=True, exist_ok=False)
    assets = project / "assets/character"
    assets.mkdir(parents=True)
    groups = ["render-back", "render-middle", "render-front"]
    config = {"canvas": {"width": 512, "height": 512},
              "renderGroups": [{"id": name} for name in groups],
              "joints": [{"id": "root", "parent": None, "x": 0, "y": 0, "originX": 256, "originY": 410},
                         {"id": "neck", "parent": "root", "x": 0, "y": 0, "originX": 256, "originY": 259}],
              "layers": {}}
    for i, name in enumerate(("arms", "body", "head")):
        img = Image.new("RGBA", (512, 512))
        d = ImageDraw.Draw(img)
        if name == "arms":
            d.rounded_rectangle((85, 271, 427, 341), 32, "#4cbbc4")
        elif name == "body":
            d.rounded_rectangle((148, 222, 364, 402), 48, "#ffc074")
            d.ellipse((235, 300, 277, 342), "#18364f")
        else:
            d.rounded_rectangle((117, 87, 395, 260), 58, "#d9f9f2")
            d.rounded_rectangle((151, 123, 361, 217), 38, "#18364f")
            for x in (204, 308):
                d.ellipse((x-12, 155, x+12, 183), "#6dfbe2")
        img.save(assets / (name + ".png"))
        config["layers"][name] = dict(asset=name + ".png", parent="neck" if i == 2 else "root",
                                      renderGroup=groups[i], width=512, height=512, visible=True,
                                      zIndex=i, x=0, y=0, originX=256, originY=259 if i == 2 else 410)
    write_json(project / "rig-config.json", config)
    templates = Path(__file__).resolve().parents[1] / "templates"
    for file in ("player/index.html", "editor/rig-editor.html"):
        shutil.copyfile(templates / file, project / Path(file).name)
    build_project_fallback(project)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    create(parser.parse_args().destination)
