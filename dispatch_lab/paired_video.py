"""Normal-speed edit of predetermined D01 pair; no simulated footage or accelerated wait.
Retains both original complete recordings. Creates an uncut lower-bitrate public copy of direct."""

import json, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "proof"
data = json.loads((OUT / "dispatch-browser-scored.json").read_text(encoding="utf8"))
a, b = [
    next(r for r in data["rows"] if r["caseId"] == "D01" and r["mode"] == m)
    for m in ("sparse", "direct")
]
assert a["strictPipelineSuccess"] and b["strictPipelineSuccess"]
assert a["expectedGrade"]["value"] == b["expectedGrade"]["value"] == 24
assert (
    a["physicalInputs"] == b["physicalInputs"] == 3
    and not a["physicalInvalid"]
    and not b["physicalInvalid"]
)
srcA = OUT / "dispatch-D01-sparse-full.mp4"
srcB = OUT / "dispatch-D01-direct-full.mp4"


def dur(p):
    return float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                str(p),
            ],
            text=True,
        )
    )


da, db = dur(srcA), dur(srcB)
font = Path("C:/Windows/Fonts/msyh.ttc")
captions = [
    (
        "01  同一个8B完整高层合同，局部技能直接执行。",
        f"实际预计算高层思考 {a['compileMs'] / 1000:.2f} 秒（两组都计入）；执行 {a['activeWallMs'] / 1000:.2f} 秒，额外模型调用 0。",
    ),
    (
        "02  同一个8B，不删减思考，每一步重新规划。",
        f"直推真实执行累计 {b['activeWallMs'] / 1000:.2f} 秒，下面片段省略等待；完整原片 {db:.2f} 秒。",
    ),
    (
        "03  两者均 3 次合法输入、总价值 24，达到同一主目标。",
        f"计入共有高层：稀疏 {a['endToEndMs'] / 1000:.2f} 秒 / {a['outputTokensKnown']} 输出token；直推 {b['endToEndMs'] / 1000:.2f} 秒 / {b['outputTokensKnown']} 输出token。",
    ),
]
for j, (title, sub) in enumerate(captions):
    im = Image.new("RGB", (1320, 86), "#142624")
    d = ImageDraw.Draw(im)
    d.text((23, 6), title, font=ImageFont.truetype(str(font), 28), fill="#e5c977")
    d.text((23, 47), sub, font=ImageFont.truetype(str(font), 19), fill="#e0ece1")
    im.save(OUT / f"dispatch-caption-{j}.png")
first_direct = 3.3
last_direct = max(first_direct, db - 5.6)
vf = (
    f"[0:v]trim=start=0:end={da},setpts=PTS-STARTPTS[a];"
    f"[1:v]split[p][q];[p]trim=start=0:end={first_direct},setpts=PTS-STARTPTS[b];"
    f"[q]trim=start={last_direct:.3f}:end={db},setpts=PTS-STARTPTS[c];"
    "[a][2:v]vstack=inputs=2[a1];[b][3:v]vstack=inputs=2[b1];[c][4:v]vstack=inputs=2[c1];[a1][b1][c1]concat=n=3:v=1:a=0[out]"
)


def ff(args):
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            *map(str, args),
        ],
        check=True,
    )


ff(
    [
        "-i",
        srcA,
        "-i",
        srcB,
        "-i",
        OUT / "dispatch-caption-0.png",
        "-i",
        OUT / "dispatch-caption-1.png",
        "-i",
        OUT / "dispatch-caption-2.png",
        "-filter_complex",
        vf,
        "-map",
        "[out]",
        "-an",
        "-threads",
        "2",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        OUT / "dispatch-D01-highlights.mp4",
    ]
)
# Public repository copy of whole direct recording, no cut/speed change.
pub = OUT / "dispatch-D01-direct-public.mp4"
ff(
    [
        "-i",
        srcB,
        "-an",
        "-threads",
        "2",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "27",
        "-maxrate",
        "180k",
        "-bufsize",
        "360k",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        pub,
    ]
)
assert abs(dur(pub) - db) < 0.1
save = {
    "sourceSparseSeconds": da,
    "sourceDirectSeconds": db,
    "highlightSeconds": dur(OUT / "dispatch-D01-highlights.mp4"),
    "cuts": [
        {"source": "sparse", "start": 0, "end": da},
        {"source": "direct", "start": 0, "end": first_direct},
        {"source": "direct", "start": last_direct, "end": db},
    ],
    "speed": 1,
    "publicDirectSeconds": dur(pub),
    "publicDirectUncut": True,
    "captions": captions,
}
(OUT / "dispatch-D01-edit.json").write_text(
    json.dumps(save, ensure_ascii=False, indent=2), encoding="utf8"
)
print(json.dumps({k: v for k, v in save.items() if k != "captions"}), flush=True)
