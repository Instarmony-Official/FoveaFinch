"""Pixel-only current visible graph observation. No diagram file/tree/DOM access."""
import cv2, numpy as np, math
from diagram30_lab.vision import Observer,center

def distance_to_box(x,y,b):
    return np.maximum(np.maximum(b[0]-x,x-b[2]+1),np.maximum(b[1]-y,y-b[3]+1))

def graph_edges(rgb,s):
    # Isolate dark non-grid ink outside observed rectangular nodes, then connected
    # paths. Ambiguous crossings or unlabeled/free endpoints are explicitly unknown.
    x,y,r,b=s['pageBox'];m=np.zeros(rgb.shape[:2],np.uint8)
    m[y+5:b-5,x+5:r-5]=(rgb[y+5:b-5,x+5:r-5].max(2)<175).astype(np.uint8)
    nodes=s['visibleObjects']
    for q in nodes:
        a,c,d,e=q['box'];m[max(0,c-2):e+3,max(0,a-2):d+3]=0
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((2,2),np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(m,8)
    result=[];unknown=[];pixel_components={}
    for i,(a,c,w,h,area) in enumerate(st[1:],1):
        if area<16 or max(w,h)<15:continue
        yy,xx=np.nonzero(l[c:c+h,a:a+w]==i);xx=xx+a;yy=yy+c
        ds=[distance_to_box(xx,yy,q['box']) for q in nodes]
        touches=[j for j,d in enumerate(ds) if d.min()<=9]
        box=[int(a),int(c),int(a+w),int(c+h)]
        if len(touches)!=2:
            unknown.append({'box':box,'touches':[nodes[j]['label'] for j in touches],'reason':'not_unique_pair','inkPixels':int(area)});continue
        # Arrowheads create a locally wider denser ink region near the destination.
        # Score each endpoint based on actual component pixels within 17px of card.
        scores=[int(np.count_nonzero(ds[j]<=17)) for j in touches]
        source,target=touches if scores[1]>scores[0] else touches[::-1]
        low,high=sorted(scores)
        if high<low*1.2 or high-low<5:
            unknown.append({'box':box,'touches':[nodes[j]['label'] for j in touches],'reason':'arrow_direction_not_distinct','inkPixels':int(area),'nearEndpointInk':scores});continue
        safe=np.minimum.reduce(ds);mx=float(safe.max())
        if mx<10:unknown.append({'box':box,'touches':[nodes[j]['label'] for j in touches],'reason':'no_safe_line_hit'});continue
        # Pick a real ink pixel away from nodes; midpoint tie-break deterministic.
        mxs=np.where(safe>=mx-2)[0];mid=np.array([xx.mean(),yy.mean()]);p=mxs[np.argmin((xx[mxs]-mid[0])**2+(yy[mxs]-mid[1])**2)]
        src=nodes[source]['label'];dst=nodes[target]['label'];key=(src.casefold(),dst.casefold())
        if key in pixel_components:
            unknown.append({'box':box,'touches':[src,dst],'reason':'multiple_paths_same_pair'});continue
        pixel_components[key]=np.column_stack((xx,yy));result.append({'sourceLabel':src,'targetLabel':dst,'box':box,'safeScreenHit':[int(xx[p]),int(yy[p])],'nearEndpointInk':scores,'inkPixels':int(area),'visibility':'two_visible_endpoints_directional_ink'})
    result.sort(key=lambda z:(z['sourceLabel'].casefold(),z['targetLabel'].casefold()))
    return result,unknown,pixel_components

class GraphObserver(Observer):
    def observe(self,rgb):
        q=super().observe(rgb)
        for n in q['visibleObjects']:
            x,y,r,b=n['box'];im=rgb[y+5:b-5,x+5:r-5];g=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY)
            n['textDarkPixels']=int((g<125).sum())
        ed,un,pc=graph_edges(rgb,q);q['visibleEdges']=ed;q['ambiguousVisibleInk']=un;q['visibleGraphFullyResolved']=not un
        return q

def green_anchor(rgb,p):
    x,y=map(lambda t:int(round(t)),p);z=rgb[y-11:y+12,x-11:x+12].astype(np.int16)
    return int(((z[:,:,1]>160)&(z[:,:,1]-z[:,:,0]>70)&(z[:,:,1]-z[:,:,2]>40)).sum())

def outline_blue(rgb,b):
    x,y,r,d=map(int,b);z=rgb[max(0,y-5):d+6,max(0,x-5):r+6].astype(np.int16);m=(z[:,:,2]>180)&(z[:,:,1]>120)&(z[:,:,2]-z[:,:,0]>80)
    e=np.ones_like(m);e[11:-11,11:-11]=False
    return int((m&e).sum())

def selected_text_blue(rgb,b):
    x,y,r,d=map(int,b);z=rgb[y+8:d-8,x+8:r-8].astype(np.int16)
    return int(((z[:,:,2]-z[:,:,0]>100)&(z[:,:,2]>155)&(z[:,:,0]<100)&(z[:,:,1]<145)).sum())

def edge_set(s):
    return {(q['sourceLabel'].casefold(),q['targetLabel'].casefold()) for q in s['visibleEdges']}

def document_pixels(rgb,scene):
    x,y,r,b=scene['pageBox'];return rgb[y:b,x:r].copy()
