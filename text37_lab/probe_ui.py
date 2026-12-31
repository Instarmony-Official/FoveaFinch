from editor_lab.host import Editor, ROOT
from pathlib import Path
with Editor(ROOT/'proof/editor-calibration/text37-dev.png',ROOT/'proof/text37-ui-probe') as e:
    e.capture('initial')
    e.click(56,10);e.capture('view-menu')
    e.key('Escape');e.capture('reset')
