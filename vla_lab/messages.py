"""Official pinned GameScaling template; safe visible rules and owned action history."""
from pathlib import Path
from io import BytesIO
from PIL import Image
from .shadow_guard import PREFILL,NOOP
ROOT=Path(__file__).resolve().parents[1]
TEMPLATE=(ROOT/"vla_lab/system_prompt_template.txt").read_text(encoding="utf8")
# Relative per-mille pointer displacement, within native visual arena.
MOUSE="- Mouse X Y -> move the cursor (X>0 right, Y>0 down; relative per-mille of full screen)"
KEYMAP={
 "mole":"- LB -> click an ordinary visible mole, not a red-hat friend\n"+MOUSE,
 "notes":"- D -> leftmost lane\n- F -> next lane\n- J -> next lane\n- K -> rightmost lane",
 "road":"- Up -> move upward one step\n- Down -> move downward one step\n- Left -> move left one step\n- Right -> move right one step",
 "fish":MOUSE+"; the orange fish follows the mouse",
 "tennis":MOUSE+"; the blue right bat follows mouse Y",
 "tower":"- LB -> drag from aircraft to visible runway of matching color; release when finished\n"+MOUSE,
}
RESOLUTION=(640,450)
def game_key(clip):return clip["id"].split("-",1)[0]
def make_image(path):
    # Actual frozen RGB pixels, 2x downscale and JPEG90 like client compression.
    # Explicit speed-oriented adaptation, not official client's native-size setting.
    im=Image.open(path).convert("RGB").resize(RESOLUTION,Image.Resampling.LANCZOS)
    buf=BytesIO();im.save(buf,format="JPEG",quality=90);buf.seek(0)
    return Image.open(buf).convert("RGB")
def make_messages(clip,corpus,rule,images=None):
    task=game_key(clip)
    ptr=clip["launch_pointer_px"]
    # This is our actual known prior ordinary navigation position, not game state.
    text=rule
    if task in ("mole","fish","tennis","tower"):
        text+=f" Your last known cursor position from your own previous ordinary UI input is ({ptr[0]}, {ptr[1]}) on the 1280 by 900 screen. No gameplay input has occurred in these observations."
    system=TEMPLATE.replace("{GAME_NAME}",clip["title"]).replace("{GAME_RULES}",text).replace("{KEY_BINDINGS}",KEYMAP[task])
    msgs=[{"role":"system","content":system}]
    ims=images or [make_image(corpus/f["filename"]) for f in clip["frames"]]
    for i,im in enumerate(ims):
        msgs.append({"role":"user","content":[{"type":"text","text":"current game screen"},{"type":"image","image":im}]})
        if i<len(ims)-1:
            msgs.append({"role":"assistant","content":PREFILL+"\n\n"+NOOP})
    msgs.append({"role":"assistant","content":PREFILL})
    return msgs
