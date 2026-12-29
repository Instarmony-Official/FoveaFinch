"""A replay of actual stored experiment events, NOT a live inference recording.
Both viewfinders advance by the measured planner delays used in the simulation."""

import argparse, json, math, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from .scene import World

ROOT = Path(__file__).resolve().parents[1]
W, H = 1200, 732


def font(size):
    for p in (
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ):
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size)


F = {i: font(i) for i in (13, 15, 17, 20, 23, 28, 38)}


def label(draw, x, y, t, size=17, color="#e5efe9"):
    draw.text((x, y), str(t), font=F[size], fill=color)


def tags(items):
    return " → ".join(
        {"triangle": "三角", "circle": "圆", "square": "方"}[a]
        + {"plain": " · 实心", "striped": " · 条纹", "dotted": " · 圆点"}[b]
        for a, b in items
    )


def panel(im, x, run, world, t):
    d = ImageDraw.Draw(im)
    offset = 148
    end = run["elapsedSceneSec"]
    t = min(end, t)
    d.rounded_rectangle(
        (x - 1, offset - 42, x + 560, offset + 534),
        radius=10,
        fill="#1d2928",
        outline="#52635b",
    )
    label(
        d,
        x + 10,
        offset - 35,
        "A  批量签票 / sequence"
        if run["scope"] == "sequence"
        else "B  每步签票 / one-step",
        23,
        "#cff19d",
    )
    frame = world.frame(t)
    fd = ImageDraw.Draw(frame)
    acc = [a for a in run["actions"] if a["t"] <= t]
    for a in acc:
        delta = t - a["t"]
        if delta < 0.45:
            px, py = a["pointer"]
            r = 23 + int(delta * 10)
            fd.ellipse((px - r, py - r, px + r, py + r), outline="#e9f9ac", width=2)
    im.paste(frame, (x, offset))
    d = ImageDraw.Draw(im)
    calls = [c for c in run["calls"] if c["start"] <= t]
    waiting = next((c for c in calls if c["start"] <= t < c["end"]), None)
    completed = [c for c in calls if c["end"] <= t]
    status = (
        ("完成" if run["success"] else run["status"])
        if t >= end - 0.001
        else ("模型思考中 · 快门禁用" if waiting else "动作票生效 · 仅像素跟踪")
    )
    d.rounded_rectangle(
        (x + 8, offset + 8, x + 300, offset + 36), radius=4, fill="#12201f"
    )
    label(d, x + 16, offset + 10, status, 17, "#f4d49c" if waiting else "#c7f4a2")
    label(
        d,
        x + 13,
        offset + 468,
        f"已拍 {len(acc)}/3    模型调用 {len(calls)}    场景 {t:05.2f}s",
        20,
    )
    label(
        d,
        x + 13,
        offset + 499,
        tags([a["actual"] for a in acc if a["actual"]]),
        15,
        "#b6d9c3",
    )
    if completed and not waiting and t < end:
        last = completed[-1]
        txt = tags(last["plan"])
        label(d, x + 13, offset + 522, "当前票：" + txt, 13, "#91ac9e")


def frame(runs, worlds, t, scale):
    im = Image.new("RGB", (W, H), "#111b1b")
    d = ImageDraw.Draw(im)
    label(d, 25, 13, "FOVEAFINCH  /  GLASS GALLERY  /  LAB 002", 13, "#cdf5a0")
    label(d, 25, 35, "同一个模型，同一个任务。少问几次，什么时候才更好？", 28)
    label(d, 26, 77, "目标：" + tags(runs[0]["expected"]), 20)
    for x, r, w in zip((25, 615), runs, worlds):
        panel(im, x, r, w, t)
    d = ImageDraw.Draw(im)
    label(
        d,
        25,
        704,
        f"实测事件重放（非实时录屏） · {scale:g}× 场景时间 · 模型等待=实测往返 · 同种子；未暂停环境等模型",
        15,
        "#a6c0b1",
    )
    return im


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="proof/gallery-comparison.json")
    p.add_argument("--pair", type=int, default=0)
    p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--out", default="proof/GlassGallery.mp4")
    a = p.parse_args()
    data = json.loads((ROOT / a.data).read_text(encoding="utf8"))
    rows = sorted(
        [r for r in data["runs"] if r["task"] == a.pair], key=lambda r: r["scope"]
    )
    if len(rows) != 2:
        raise SystemExit("Need a complete paired experiment")
    worlds = [World(r["seed"], r["variant"]) for r in rows]
    duration = max(r["elapsedSceneSec"] for r in rows)
    fps = 20
    args = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{W}x{H}",
        "-framerate",
        str(fps),
        "-i",
        "-",
        "-an",
        "-threads",
        "2",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(ROOT / a.out),
    ]
    proc = subprocess.Popen(args, stdin=subprocess.PIPE)
    try:
        for i in range(math.ceil((duration / a.speed + 1.5) * fps)):
            proc.stdin.write(
                frame(rows, worlds, min(duration, i / fps * a.speed), a.speed).tobytes()
            )
    finally:
        proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("FFmpeg encode failed")
    frame(rows, worlds, duration, a.speed).save(ROOT / "proof" / "gallery-paired.png")
    print(ROOT / a.out)


if __name__ == "__main__":
    main()
