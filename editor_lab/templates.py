"""Generate small visual anchor templates from the actual calibration UI.

These rectangles are based on observed generic English classic app controls,
not task/answer states. Only cropped controls are bundled (no holiday art).
"""

from pathlib import Path
from PIL import Image
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "anchors"
SRC = ROOT / "proof/editor-calibration"
TABLE = {
    "winter-extras": (
        "theme3/classic.png",
        None,
    ),  # special from winter screenshot below
    "winter-menu": ("theme/extras.png", (445, 155, 515, 177)),
    "winter-classic": ("theme2/themes.png", (837, 158, 974, 180)),
    "classic-image": ("theme3/classic.png", (97, 2, 133, 18)),
    "classic-file": ("theme3/classic.png", (2, 2, 27, 18)),
    "image-flip": ("menus/image-menu.png", (111, 23, 198, 43)),
    "image-invert": ("menus/image-menu.png", (111, 58, 199, 74)),
    "image-attributes": ("menus/image-menu.png", (111, 75, 200, 91)),
    "flip-title": ("controls/flip-dialog.png", (350, 286, 500, 304)),
    "flip-ok": ("controls/flip-dialog.png", (601, 318, 666, 333)),
    "attributes-title": ("trim/attributes.png", (329, 239, 452, 257)),
    "attributes-units": ("trim/attributes.png", (527, 389, 584, 406)),
    "attributes-ok": ("trim/attributes.png", (621, 270, 683, 287)),
    "save-title": ("trim/save-dialog.png", (284, 333, 400, 350)),
    "save-png": ("trim/save-dialog.png", (409, 407, 487, 424)),
    "save-button": ("trim/save-dialog.png", (660, 366, 725, 385)),
}


def main():
    OUT.mkdir(exist_ok=True)
    anchors = {}
    for name, (path, box) in TABLE.items():
        if name == "winter-extras":
            path = "smoke/initial.png"
            box = (400, 1, 475, 29)
        im = Image.open(SRC / path).convert("RGB")
        im.crop(box).save(OUT / (name + ".png"))
        anchors[name] = list(box)
    (OUT / "anchors.json").write_text(json.dumps(anchors, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
