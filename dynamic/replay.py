"""Deterministic event replay, not a live inference recording.
One shared initial compile is pre-roll; measured repair delays are shown as pending."""

import argparse, json, math, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from .world import DynamicWorld

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 1240, 1296
FONT = Path("C:/Windows/Fonts/msyh.ttc")


def font(sz):
    return (
        ImageFont.truetype(str(FONT), sz)
        if FONT.exists()
        else ImageFont.load_default(size=sz)
    )


F = {x: font(x) for x in [15, 17, 19, 20, 23, 32]}


def put(d, x, y, s, z=17, c="#edf4ec"):
    d.text((x, y), str(s), font=F[z], fill=c)


NAMES = {
    "fixed": "固定计划 / FIXED",
    "whole": "全量重规划 / WHOLE",
    "local": "局部重规划 / LOCAL",
    "symbolic": "全局符号求解 / SYMBOLIC",
}


def item(a):
    if not a:
        return "—"
    return (
        {"circle": "圆", "triangle": "三角", "square": "方"}[a[0]]
        + "·"
        + {"plain": "实心", "striped": "条纹", "dotted": "圆点"}[a[1]]
    )


def panel(im, x, y, r, w, t):
    d = ImageDraw.Draw(im)
    t = min(t, r["sceneSec"])
    h = 518
    d.rounded_rectangle(
        (x - 2, y - 34, x + 562, y + h + 58),
        radius=8,
        fill="#1a2928",
        outline="#456259",
    )
    put(d, x + 6, y - 32, NAMES[r["mode"]], 23, "#cff3a6")
    frame = w.frame(t)
    fd = ImageDraw.Draw(frame)
    shots = [a for a in r["actions"] if a["t"] <= t]
    for a in shots:
        dt = t - a["t"]
        if dt < 0.40:
            px, py = a["pointer"]
            rr = 19 + int(dt * 10)
            fd.ellipse(
                (px - rr, py - rr, px + rr, py + rr),
                outline="#eefa9c" if a["valid"] else "#ef6d64",
                width=2,
            )
    im.paste(frame, (x, y))
    d = ImageDraw.Draw(im)
    calls = [c for c in r["decisions"] if c["start"] <= t]
    pending = next((c for c in calls if c["start"] <= t < c["ready"]), None)
    repairs = [p for p in r["repairs"] if p["t"] <= t]
    revoked = [p for p in r["revocations"] if p["t"] <= t]
    rejected = [p for p in repairs if p["method"] == "reject_stale"]
    status = (
        "完成"
        if r["success"]
        else "到期未完成"
        if r["status"] == "deadline"
        else r["status"]
    )
    if t < r["sceneSec"]:
        status = "模型修复中" if pending else "观察 / 有效票执行"
    put(d, x + 286, y - 28, status, 15, "#efc88f" if pending else "#a9e3aa")
    put(
        d,
        x + 8,
        y + h + 3,
        f"快门 {len(shots)}/{len(r['expectedContract'][0])}    调用 {1 + len(calls)}    撤票 {len(revoked)}  拒旧 {len(rejected)}  {t:05.2f}s",
        19,
    )
    put(
        d,
        x + 8,
        y + h + 29,
        "已拍：" + " → ".join(item(a["actual"]) for a in shots),
        15,
        "#bad3c6",
    )
    if pending:
        put(
            d,
            x + 290,
            y + h + 29,
            "修复槽：" + ",".join(str(k + 1) for k in pending["scope"]),
            15,
            "#edc991",
        )
    elif rejected and t - rejected[-1]["t"] <= 1.8:
        put(d, x + 290, y + h + 29, "已拒绝过期回复", 15, "#edc991")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="proof/dynamic-v2.json")
    p.add_argument("--case", type=int, default=None)
    p.add_argument("--speed", type=float, default=2.0)
    p.add_argument("--out", default="proof/DynamicGallery.mp4")
    a = p.parse_args()
    data = json.loads((ROOT / a.data).read_text(encoding="utf8"))
    # Select first exact contract paired success with an actual rejected stale whole response.
    # If absent, fall back to first exact paired success; never label this illustration aggregate evidence.
    case = a.case
    if case is None:
        for j in sorted({r["task"] for r in data["results"]}):
            rs = [r for r in data["results"] if r["task"] == j]
            m = {r["mode"]: r for r in rs}
            if (
                len(m) == 4
                and m["whole"]["contractMatches"]
                and m["whole"]["success"]
                and m["local"]["success"]
                and m["whole"]["discarded"] > 0
            ):
                case = j
                break
    if case is None:
        case = 0
    order = ["fixed", "whole", "local", "symbolic"]
    mapping = {r["mode"]: r for r in data["results"] if r["task"] == case}
    if any(m not in mapping for m in order):
        raise SystemExit("missing four-way case")
    rows = [mapping[m] for m in order]
    worlds = [DynamicWorld(r["seed"], r["events"]) for r in rows]
    duration = max(r["sceneSec"] for r in rows)
    fps = 16
    out = ROOT / a.out
    # Extend canvas to keep all status text and honest timing legend visible.
    actualHeight = 1398
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-video_size",
            f"{WIDTH}x{actualHeight}",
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
            "22",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out),
        ],
        stdin=subprocess.PIPE,
    )

    def render(t):
        # Use an expanded panel canvas directly: panel labels are not clipped.
        im = Image.new("RGB", (WIDTH, actualHeight), "#101b1b")
        d = ImageDraw.Draw(im)
        put(d, 28, 14, "FOVEAFINCH / DYNAMIC GALLERY / LAB 003", 15, "#cef29b")
        put(d, 28, 36, "目标消失。规则变了。原意图不该被改写。", 32)
        put(
            d,
            28,
            82,
            f"同一合同 · case {case} · 首选："
            + ", ".join(item(s[:2]) for s in rows[0]["compiledContract"][0])
            + (
                " · 允许备选，且相邻纹理不同"
                if rows[0]["compiledContract"][1]
                else " · 允许合同备选"
            ),
            20,
            "#b6d0c6",
        )
        for (x, y), r, w in zip(
            ((25, 146), (655, 146), (25, 765), (655, 765)), rows, worlds
        ):
            panel(im, x, y, r, w, t)
        d = ImageDraw.Draw(im)
        put(
            d,
            25,
            1355,
            f"实测事件重放 · 非实时录屏 · {a.speed:g}× 场景时间 · 初始编译 {rows[0]['initialCall']['elapsedMs'] / 1000:.2f}s 为前置开销，未放入画面",
            17,
            "#9fc4b2",
        )
        put(
            d,
            25,
            1378,
            "模型修复等待按真实测量值计入；同一像素执行器，固定模式也禁止拍失效对象。",
            15,
            "#9fc4b2",
        )
        return im

    try:
        for i in range(math.ceil((duration / a.speed + 0.9) * fps)):
            proc.stdin.write(render(min(duration, i / fps * a.speed)).tobytes())
    finally:
        proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("encode failed")
    render(duration).save(ROOT / "proof" / "dynamic-final.png")
    (ROOT / "proof" / "dynamic-replay-selection.json").write_text(
        json.dumps(
            dict(
                case=case,
                reason="first exact-contract, whole/local paired success with whole stale rejection; otherwise case 0",
                sceneSeconds=duration,
                speed=a.speed,
            ),
            indent=2,
        ),
        encoding="utf8",
    )
    print(out, "case", case)


if __name__ == "__main__":
    main()
