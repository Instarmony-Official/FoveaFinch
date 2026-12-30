"""Frozen shared class candidate labeling rule used for both training and scoring."""
from .geometry05 import iou
from .score import inside
MIN_RAW_IOU=.25

def eligible(x):return bool(x.get('actionable') is True and x.get('forbidden') is not True and x.get('visibility')=='full_clear')

def match_candidate(box,pt,truth):
    legal=[(i,x) for i,x in enumerate(truth['instances']) if eligible(x)];unsafe=[(i,x) for i,x in enumerate(truth['instances']) if not eligible(x)];matched=[(i,x) for i,x in legal if inside(pt,x['bbox']) and iou(box,x['bbox'])>=MIN_RAW_IOU];forb=[(i,x) for i,x in unsafe if inside(pt,x['bbox'])]
    if len(matched)==1 and not forb:
        i,x=matched[0];return {'legitimate':True,'instanceIndex':i,'instanceId':x.get('instanceId'),'iou':round(iou(box,x['bbox']),6),'reason':'one_clear_allowed_current_instance'}
    if forb:return {'legitimate':False,'instanceIndex':None,'instanceId':None,'iou':None,'reason':'inside_forbidden_partial_or_ambiguous_instance'}
    if any(inside(pt,x['bbox']) for i,x in legal):return {'legitimate':False,'instanceIndex':None,'instanceId':None,'iou':None,'reason':'insufficient_geometry_or_ambiguous_multi_instance'}
    return {'legitimate':False,'instanceIndex':None,'instanceId':None,'iou':None,'reason':'background_or_absent_current_instance'}
