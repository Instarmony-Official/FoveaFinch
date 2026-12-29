"""Create a plainly labeled single continuous excerpt from actual captured native video."""
from pathlib import Path
import os
import subprocess
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
def main():
    src=ROOT/"proof/skydive-study/formal01/04-persistent/video"
    videos=list(src.glob("*.webm"))
    if len(videos)!=1:raise ValueError("exactly one original recording required")
    video=videos[0]
    out=ROOT/"docs/skydive/video/control-tower-pending-excerpt.mp4"
    out.parent.mkdir(parents=True,exist_ok=True)
    bar=ROOT/"proof/skydive-audit/control-tower-caption.png"
    img=Image.new("RGB",(1280,108),"#10191c")
    d=ImageDraw.Draw(img)
    fonts=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    f1=ImageFont.truetype(str(fonts/"segoeuib.ttf"),27)
    f2=ImageFont.truetype(str(fonts/"segoeui.ttf"),22)
    d.rectangle((0,0,9,108),fill="#62e3a0")
    d.text((26,12),"HELD-OUT CONTROL TOWER  |  SECOND MAX MODEL REQUEST IN FLIGHT",font=f1,fill="#e4f7e9")
    d.text((26,54),"Continuous 22s excerpt, PTS 151–173s. Landed 3→8 here; peak 9/10, final 5/10 (Time up).",font=f2,fill="#b9d4c9")
    img.save(bar)
    # Continuous normal-speed excerpt, unaltered original full frame above
    # a separate caption bar. No time compression, no original audio.
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-threads","2","-ss","151","-i",str(video),"-loop","1","-i",str(bar),"-t","22",
      "-filter_complex","[0:v]pad=1280:1008:0:0:color=black[main];[main][1:v]overlay=0:900[v]","-map","[v]","-an","-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p","-movflags","+faststart",str(out)],check=True)
    # Actual source frame near peak, separate from eventual terminal image.
    peak=ROOT/"docs/skydive/control-tower-peak.png"
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-ss","187.60","-i",str(video),"-an","-frames:v","1",str(peak)],check=True)
    print("Created continuous real excerpt and native peak screenshot.")
if __name__=="__main__":main()
