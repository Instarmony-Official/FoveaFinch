"""Visible common modal boundary. The overlay is not a score input to the planner."""
import cv2
import numpy as np
def result_overlay(rgb):
    # Calibrated from the actual visible native result card, not game internals.
    # Conservative centered white rounded card of moderate size; text result is
    # independently read from the saved image/recording outside agent.
    x0,y0=300,320
    crop=rgb[y0:705,x0:980]
    mask=(crop.min(axis=2)>236).astype(np.uint8)
    n,_,st,c=cv2.connectedComponentsWithStats(mask,8)
    for i in range(1,n):
        l,t,w,h,a=map(int,st[i]); x,y=c[i]+(x0,y0)
        if 350<=w<=530 and 100<=h<=205 and a/(w*h)>=.70 and abs(x-640)<65 and abs(y-500)<75:
            interior=crop[t+12:t+h-12,l+16:l+w-16]
            # Result card contains visible lettering, not a blank white field.
            if np.mean(interior.min(axis=2)<100)>.012:return True
    return False
