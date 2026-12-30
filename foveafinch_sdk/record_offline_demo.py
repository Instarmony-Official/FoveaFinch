"""Record the actual default OFFLINE fixture user flow, no audio/model or edit cuts."""
from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright
from .test_panel import smoke
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();out=Path(a.output).resolve()
 with sync_playwright() as p:
  b=p.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu','--disable-background-networking','--mute-audio'])
  try:smoke(b,out,'revised',record=True)
  finally:b.close()
