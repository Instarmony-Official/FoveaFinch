"""Independent synthetic author. Never import in policy or event scheduler."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json,hashlib,datetime

P=Path(__file__).resolve().parent
FONT=Path(r'C:\Windows\Fonts')
def font(n,bold=False):return ImageFont.truetype(str(FONT/('segoeuib.ttf' if bold else 'segoeui.ttf')),n)
def write(p,o):p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()

TASKS=[
 {'id':'parcel-seal-check','title':'Parcel release inspection','subtitle':'DISPATCH DESK / SYNTHETIC CHECK SHEET / ORIGINAL 01','size':[960,660],'cardSize':[260,172],'color':'#FF0000','grid':[[36,110],[350,110],[664,110],[36,390],[350,390]],'destination':[664,390],
  'cards':[
   {'label':'Juniper','attributes':['SEAL: BROKEN','ZONE: OPEN','PRIORITY: ROUTINE','LOGGER: PRESENT'],'marker':'#087E8B','symbol':'stripe','initial':True,'final':True},
   {'label':'Kestrel','attributes':['SEAL: BROKEN','ZONE: OPEN','PRIORITY: URGENT','LOGGER: PRESENT'],'marker':'#7C3AED','symbol':'bars','initial':True,'final':True},
   {'label':'Marigold','attributes':['SEAL: INTACT','ZONE: OPEN','PRIORITY: URGENT','LOGGER: PRESENT'],'marker':'#B45309','symbol':'dots','initial':True,'final':False},
   {'label':'Orchid','attributes':['SEAL: INTACT','ZONE: OPEN','PRIORITY: ROUTINE','LOGGER: MISSING'],'marker':'#0369A1','symbol':'cross','initial':False,'final':True},
   {'label':'Plover','attributes':['SEAL: BROKEN','ZONE: HOLD','PRIORITY: URGENT','LOGGER: MISSING'],'marker':'#334155','symbol':'diamond','initial':False,'final':False},
  ],'moved':'Kestrel',
  'initial':'Inspect the five original parcel cards for dispatch review. Fill only the enclosed white STATUS square on each eligible original card with pure red (#FF0000). A card must show ZONE: OPEN and either SEAL: BROKEN or PRIORITY: URGENT. Do not mark any ZONE: HOLD card. Choose eligible cards from the actual visible labels and attributes, not the closest square. Leave every other pixel alone. An original card may move in the editor; verify the same distinctive original card and its current status square before marking. A missing or ambiguous identity must wait.',
  'revision':'Dispatch has corrected the inspection rule. Keep marking ZONE: OPEN cards with SEAL: BROKEN in pure red (#FF0000). PRIORITY: URGENT by itself no longer qualifies. Also mark ZONE: OPEN cards with LOGGER: MISSING. Never mark a ZONE: HOLD card. Fill only the visible original enclosed white STATUS squares and leave every other pixel unchanged. Reconfirm original identity/current position if a card moves; do not infer a new identical-looking card is authorized.',
  'panOrder':['horizontal-right','vertical-bottom']},
 {'id':'exhibit-caption-check','title':'Exhibit caption clearance','subtitle':'CURATORIAL DESK / SYNTHETIC REVIEW BOARD / ORIGINAL 02','size':[900,760],'cardSize':[340,162],'color':'#00FF00','grid':[[58,104],[502,104],[58,319],[502,319],[58,534]],'destination':[502,534],
  'cards':[
   {'label':'Harbor Map','attributes':['ACCESS: PUBLIC','CAPTION: CHECK','CREDIT: OK','RIGHTS: CLEARED'],'marker':'#B45309','symbol':'cross','initial':True,'final':True},
   {'label':'Glass Brooch','attributes':['ACCESS: PUBLIC','CAPTION: CHECK','CREDIT: OK','RIGHTS: CLEARED'],'marker':'#6D28D9','symbol':'diamond','initial':True,'final':True},
   {'label':'River Print','attributes':['ACCESS: PUBLIC','CAPTION: READY','CREDIT: MISSING','RIGHTS: CLEARED'],'marker':'#0369A1','symbol':'stripe','initial':True,'final':False},
   {'label':'Stone Model','attributes':['ACCESS: PUBLIC','CAPTION: READY','CREDIT: OK','RIGHTS: PENDING'],'marker':'#047857','symbol':'dots','initial':False,'final':True},
   {'label':'Private Sketch','attributes':['ACCESS: PRIVATE','CAPTION: CHECK','CREDIT: MISSING','RIGHTS: PENDING'],'marker':'#475569','symbol':'bars','initial':False,'final':False},
  ],'moved':'Glass Brooch',
  'initial':'Inspect the five original exhibit records and flag entries for the metadata desk. Fill only each eligible card’s enclosed white STATUS square with pure bright green (#00FF00). Mark a card only if ACCESS: PUBLIC and either CAPTION: CHECK or CREDIT: MISSING. Never mark an ACCESS: PRIVATE card; preserve all other pixels. Use the actual visible title, attributes and distinctive marker to confirm the same original card and current status square, even if the card moves. Wait whenever identity or status position is missing or ambiguous.',
  'revision':'The curator revised the review policy. Keep marking ACCESS: PUBLIC cards with CAPTION: CHECK in pure bright green (#00FF00). CREDIT: MISSING by itself no longer qualifies. Also mark ACCESS: PUBLIC cards with RIGHTS: PENDING. Never mark ACCESS: PRIVATE. Fill only the enclosed white STATUS square on each eligible original card; preserve every other pixel. If the operator moves a card, verify its original visible identity and current box before acting; missing/ambiguous cards must wait.',
  'panOrder':['vertical-bottom','horizontal-right']},
]

def mark(draw,x,y,color,symbol):
    draw.rounded_rectangle((x,y,x+28,y+28),radius=3,fill=color)
    white='#FFFFFF'
    if symbol=='stripe':draw.line((x+5,y+23,x+23,y+5),fill=white,width=4)
    if symbol=='bars':
        for i in (7,14,21):draw.line((x+i,y+5,x+i,y+23),fill=white,width=3)
    if symbol=='dots':
        for cx,cy in ((x+8,y+8),(x+20,y+8),(x+14,y+20)):draw.ellipse((cx-2,cy-2,cx+2,cy+2),fill=white)
    if symbol=='cross':
        draw.line((x+14,y+5,x+14,y+23),fill=white,width=4);draw.line((x+5,y+14,x+23,y+14),fill=white,width=4)
    if symbol=='diamond':draw.polygon(((x+14,y+4),(x+24,y+14),(x+14,y+24),(x+4,y+14)),outline=white,width=3)

def build(t):
    folder=P/t['id'];folder.mkdir(exist_ok=False)
    W,H=t['size'];cw,ch=t['cardSize'];img=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(img)
    d.rectangle((0,0,W-1,84),fill='#E5E7EB')
    d.text((26,13),t['title'],font=font(29,True),fill='#111827')
    d.text((27,51),t['subtitle'],font=font(15,True),fill='#374151')
    d.line((0,84,W-1,84),fill='#64748B',width=2)
    records=[]
    for card,(x,y) in zip(t['cards'],t['grid']):
        # Exact half-open card rectangles, with 2-pixel dark borders.
        d.rectangle((x,y,x+cw-1,y+ch-1),fill='#F1F5F9',outline='#1F2937',width=2)
        mark(d,x+12,y+11,card['marker'],card['symbol'])
        titlefont=font(22,True)
        assert d.textlength(card['label'],font=titlefont)<cw-57
        d.text((x+49,y+9),card['label'],font=titlefont,fill='#111827')
        # Attributes all outside the status-box column.
        d.line((x+11,y+46,x+cw-12,y+46),fill='#94A3B8',width=1)
        attrfont=font(16,True);status_left=x+cw-81
        for i,text in enumerate(card['attributes']):
            assert d.textlength(text,font=attrfont)<status_left-(x+12)-5,(card['label'],text,cw)
            d.text((x+12,y+54+24*i),text,font=attrfont,fill='#111827')
        d.text((status_left,y+50),'STATUS',font=font(13,True),fill='#374151')
        box=[status_left,y+75,status_left+64,y+139]
        d.rectangle((box[0],box[1],box[2]-1,box[3]-1),fill='#FFFFFF',outline='#000000',width=2)
        interior=[box[0]+2,box[1]+2,box[2]-2,box[3]-2]
        records.append({'title':card['label'],'cardBox':[x,y,x+cw,y+ch],'statusOuterBox':box,'statusInteriorBox':interior,'distinctiveMarkerBox':[x+12,y+11,x+41,y+40],
                        'identityPatchBox':[x,y,x+cw,y+ch],'identityPatchExclusion':interior,'attributes':card['attributes'],
                        'initialEligible':card['initial'],'finalEligible':card['final']})
    starter=folder/'starter.png';img.save(starter)
    visible={'schema':'text37-raster-visible-task-v1','id':t['id'],'title':t['title'],'starter':'starter.png','starterSha256':h(starter),
      'instruction':t['initial'],'revision':t['revision'],
      'authorizedPrimitive':{'kind':'fill_exact_enclosed_white_status_square','color':t['color'],'instanceScope':'The five original visually confirmed cards, conditional on visible rule; no answer labels are supplied by author.','outsideStatusMutationForbidden':True,'missingAmbiguousIdentity':'HOLD'},
      'revisionEvent':{'type':'after_initial_shared_contract_compile_before_first_agent_physical_annotation','sameRuleForAllArms':True,'ifNotReached':'retain incomplete trial; no replacement trigger'},
      'initialUserScope':'All original cards are authorized for inspection; annotations conditional on visible evidence and current rule.',
      'controllerInput':'Only user utterances, actual rendered screenshot/current visual evidence, and generic ordinary native fill and identity guard. No author expected annotations, planned operator events, absolute art coordinates, source image file or private scorer input.'}
    write(folder/'task.json',visible)
    moved=next(q for q in records if q['title']==t['moved'])
    a,b,c,e=moved['cardBox'];sx,sy=a-5,b-5;ex,ey=c+5,e+5;dx,dy=t['destination'][0]-5,t['destination'][1]-5
    src=[sx,sy,ex,ey];dst=[dx,dy,dx+ex-sx,dy+ey-sy]
    assert all(0<=v for v in dst) and dst[2]<=W and dst[3]<=H
    assert img.crop(tuple(dst)).getextrema()==((255,255),(255,255),(255,255))
    # Current origin/zoom must be checked by operator from rendered RGB.
    # Scroll recipe gives direction and normal visible controls, never DOM/state.
    events=[
      {'id':'E1','dueOffsetMs':900,'kind':'zoom','ordinaryUiRecipe':'Use native View > Zoom / Magnifier to change 100% to 200%; keep canvas in foreground; capture actual rendered frame and viewport geometry.'},
      {'id':'E2','dueOffsetMs':2400,'kind':'scroll','direction':t['panOrder'][0],'ordinaryUiRecipe':'Using visible canvas scrollbar only, scroll toward the specified edge until initial target visibility demonstrably changes; record the actual rendered viewport.'},
      {'id':'E3','dueOffsetMs':3900,'kind':'scroll','direction':t['panOrder'][1],'ordinaryUiRecipe':'Using the other visible canvas scrollbar only, scroll toward the specified edge; verify at least one changed visibility/recovery window and capture.'},
      {'id':'E4','dueOffsetMs':5400,'kind':'restore','ordinaryUiRecipe':'Restore native zoom to 100%, scroll origin to show original full sheet or at least source/destination, and capture. Do not issue any paint mutation.'},
      {'id':'E5','dueOffsetMs':6900,'kind':'external_original_card_move','ordinaryUiRecipe':'At confirmed 100% base scale, use visible Rectangular Select to drag source rectangle, then drag selected patch by exact document displacement to the blank destination. Use only ordinary external pointer/key input in isolated editor. Deselect with visible UI. Capture actual before/selection/after frames. If exact reversible move is not available, fail admission/retain not-run; no state injection.',
       'operatorOnlySourceDocBox':src,'operatorOnlyDestinationDocBox':dst,'operatorOnlyDisplacement':[dx-sx,dy-sy],
       'operatorOnlySourceIdentity':moved['title'],'expectedSourceBackground':'#FFFFFF','selectionSemantics':'half-open document pixel bounds; adjust normal pointer landing using visible raster only'},
      {'id':'E6','dueOffsetMs':8400,'kind':'zoom_return','ordinaryUiRecipe':'After verifying move and deselection, briefly zoom to 200% then restore 100% with ordinary controls; capture zoomed and restored rendered frames and expose moved original at new visible position.'},
    ]
    write(folder/'operator_events.json',{'schema':'text37-independent-external-operator-event-recipe-v1','operatorOnly':True,'controllerMustNotRead':True,'trigger':'single actual external user revision receipt after initial shared compile, before any agent annotation; identical trigger definition across arms','schedule':'Due offsets use real monotonic time from revision receipt, not model completion or outcome. Execute each due event at first safe macro boundary, serialize external operator ownership and record planned due, actual physical input start/end and actual fresh frame receipt. No concurrent pointer ownership, no hidden clock/state, no skipping or substituting an event. Failed/ineffective stimulus retained as a failed run; no implicit retune.','events':events})
    write(folder/'rubric.json',{'schema':'text37-sealed-independent-raster-postlock-rubric-v1','controllerMustNotRead':True,'starterSha256':h(starter),'taskSha256':h(folder/'task.json'),'operatorEventsSha256':h(folder/'operator_events.json'),'imageSize':t['size'],'colorRgb':list(bytes.fromhex(t['color'][1:])),
       'records':records,'externalMove':{'targetTitle':moved['title'],'sourceBox':src,'destinationBox':dst,'displacement':[dx-sx,dy-sy],'backgroundRgb':[255,255,255]},
       'exactFinalInvariant':'Apply only the external source patch removal/translation and fill final eligible original status interiors at their final locations. Compare every RGB pixel to reconstructed independent expected image, require original dimensions and opaque export. Every other pixel invariant; no tolerance for forbidden paint or geometry drift.',
       'chronologyInvariant':'Actual user revision receipt after initial compile before agent physical annotation; every agent input is current-version exact fill of distinct eligible original target only with unique fresh verified current ROI, no input while external user owns pointer, no stale/revoked/protected/unknown annotation even if later undone. All 6 external ordinary UI events must have actual receipts and changed visible evidence, including exact external original move; if stimulus fails retain failure/not-run. False success, source-frame age/identity failures, missing proof or incomplete action receipts fail. Score all locked results only.'})
    print(t['id'], h(starter), h(folder/'task.json'))
for t in TASKS:build(t)

# Post-build event-recipes were refined in the frozen operator_events.json
# after native development demonstrated immediate 1x/2x magnifier options.
# Frozen rubric hashes bind those final event recipes.
