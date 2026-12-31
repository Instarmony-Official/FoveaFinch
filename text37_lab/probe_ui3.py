from editor_lab.host import Editor, ROOT
with Editor(ROOT/'proof/editor-calibration/text37-dev-large.png',ROOT/'proof/text37-ui-probe3') as e:
    e.capture('base')
    e.click(40,83);e.click(25,248);e.capture('2x-after-option')
    e.click(190,180);e.capture('2x-after-canvas-click')
    e.page.mouse.move(700,420);e.page.mouse.wheel(0,240);e.page.wait_for_timeout(180);e.capture('2x-vscroll')
    e.page.mouse.wheel(440,0);e.page.wait_for_timeout(180);e.capture('2x-hscroll')
    e.click(40,83);e.click(25,232);e.capture('base-return')
    e.click(40,32);e.drag(94,308,264,488);e.capture('selected')
    e.drag(178,390,809,536);e.capture('moved')
    e.click(900,650);e.capture('deselected')
