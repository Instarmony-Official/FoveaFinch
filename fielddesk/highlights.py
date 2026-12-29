"""Create a normal-speed captioned edit of the actual browser capture."""

import json
import subprocess
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "proof"
src = OUT / "fielddesk-full.mp4"
r = json.loads((OUT / "fielddesk-recorded.json").read_text(encoding="utf8"))
duration = float(
    subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            str(src),
        ],
        text=True,
    )
)
times = r["recordingTiming"]
proposal = r["proposals"][0] if r["proposals"] else None
font = Path("C:/Windows/Fonts/msyh.ttc")
# The source starts just before navigation; keep two seconds before proposal-ready.
cut1 = min(times.get("proposalClickedS", 0) + 2.0, 5.0)
cut2 = max(cut1, min(duration - 1, times.get("proposalReadyS", cut1) - 1.5))
wait = proposal["roundTripMs"] / 1000 if proposal is not None else 0
assert (
    proposal
    and proposal["finish"] == "length"
    and proposal["contract"] is None
    and r["reviewerCorrected"]
    and r["status"] == "Mission complete"
    and len(r["world"]["shots"]) == 3
    and all(x["legal"] for x in r["world"]["shots"])
), "Captions are specific to the verified recording; revise for a different run."
titles = [
    (
        "01  真实本地提案：8B思考模型，并非即时完成。",
        f"原速录屏节选 · 本次提案真实往返 {wait:.2f} 秒；片中明确省略等待。完整原片 {duration:.2f} 秒。",
    ),
    (
        "02  提案达到长度上限，未生成可执行合同。人工补正后确认。",
        "原速录屏节选 · UI待澄清占位非模型判断；人工补正之后3次合法曝光，非模型独立理解成功。",
    ),
]
for i, (title, sub) in enumerate(titles):
    im = Image.new("RGB", (1160, 88), "#152627")
    d = ImageDraw.Draw(im)
    d.text((22, 7), title, font=ImageFont.truetype(str(font), 27), fill="#e4c674")
    d.text((22, 49), sub, font=ImageFont.truetype(str(font), 19), fill="#e2e9df")
    im.save(OUT / f"fielddesk-caption-{i}.png")
f = (
    "[0:v]split[a][b];"
    f"[a]trim=start=0:end={cut1:.3f},setpts=PTS-STARTPTS[a1];"
    f"[b]trim=start={cut2:.3f}:end={duration:.3f},setpts=PTS-STARTPTS[b1];"
    "[a1][1:v]vstack=inputs=2[a2];[b1][2:v]vstack=inputs=2[b2];"
    "[a2][b2]concat=n=2:v=1:a=0[out]"
)
subprocess.run(
    [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(src),
        "-i",
        str(OUT / "fielddesk-caption-0.png"),
        "-i",
        str(OUT / "fielddesk-caption-1.png"),
        "-filter_complex",
        f,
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
        str(OUT / "fielddesk-highlights.mp4"),
    ],
    check=True,
)
(OUT / "fielddesk-edit.json").write_text(
    json.dumps(
        {
            "sourceSeconds": duration,
            "cuts": [[0, cut1], [cut2, duration]],
            "speed": 1,
            "proposalWaitRoundTripSeconds": wait,
            "explicitLabel": "Model output length limit; reviewer corrected before execution.",
        },
        indent=2,
    ),
    encoding="utf8",
)
print("normal-speed captioned edit", cut1, cut2, duration, flush=True)
