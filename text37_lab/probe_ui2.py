from editor_lab.host import Editor, ROOT
with Editor(ROOT/'proof/editor-calibration/text37-dev.png',ROOT/'proof/text37-ui-probe2') as e:
    e.capture('initial')
    e.click(75,10);e.capture('view-menu');e.key('Escape')
    e.click(40,83);e.capture('magnifier-selected')
    e.click(181,150);e.capture('zoomed')
    e.page.mouse.move(700,420);e.page.mouse.wheel(0,380);e.page.wait_for_timeout(200);e.capture('scrolled')
    e.click(40,83);e.capture('magnifier-options')
