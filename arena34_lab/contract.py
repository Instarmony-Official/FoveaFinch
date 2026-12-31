"""Shared finite action-rule contract for all strategies; model, not title, selects rules."""
import json
from .perception import COLORS,box_ok,selector_ok
SCHEMA = """Return JSON ONLY: {"rules":[...],"retain_identical":false}. Up to 3 rules in priority order. Each rule chooses one:
{"kind":"hold"}
{"kind":"track_relation","region":[x0,y0,x1,y1],"cue_region":[x0,y0,x1,y1],"subject":{"color":"red","min_w":10,"max_w":200,"min_h":10,"max_h":200,"min_area":40},"marker":{same selector keys},"relation":"below|above|inside","max_distance":100,"max_targets":2,"acquire_contains":"visible phrase","act_contains":"visible phrase","reset_contains":"visible phrase"}
{"kind":"trace_markers","region":[x0,y0,x1,y1],"selector":{same selector keys},"min_count":3,"max_gap":80,"min_span":60}
{"kind":"join_segments","region":[x0,y0,x1,y1],"surface_color":"white","min_span":100,"min_gap":30,"max_gap":400,"max_step":100,"inset":35,"vertical_offset":0,"arch_height":30,"max_arch":160,"marker":null or same selector keys,"marker_offset":12}
Generic visual primitives: selector uses actual HSV connected components (sizes in pixels); no game semantics built into selector. track_relation acquires only a uniquely associated currently visible marker and object during matching visible caption, preserves distinct continuously visible motion assignment, HOLD on identity loss, emits bounded click only on act caption, reset only explicit current caption. trace_markers traces a single current visible connected chain of small separated same-color marks in x order, one bounded stroke. join_segments identifies adjacent actual horizontal visible color segments, forms a bounded arc between their inward endpoints, with optional visible marker-driven arc; only current geometry, not prewritten coordinates. Multiple rules may be evaluated by common executor, first currently eligible gets priority. All strategies share same primitives, finite action cap and fresh current pixels. No arbitrary keyboard, source, DOM, hidden state, score, or seed-derived answer. Region must be contained within declared arena canvas. Coordinates are 1280×800 pixels. For text cues, choose words from available observed labels, not hidden game timing. If uncertain HOLD. Return concise valid JSON, not code."""
def integer(o,k,lo,hi):return type(o.get(k)) is int and lo<=o[k]<=hi
def inside(a,b):return a[0]>=b[0] and a[1]>=b[1] and a[2]<=b[2] and a[3]<=b[3]
def parse(raw,canvas):
 try:d=json.loads(raw.strip())
 except Exception:return None,'non_json'
 if not isinstance(d,dict) or set(d)!={'rules','retain_identical'} or type(d['retain_identical']) is not bool or not isinstance(d['rules'],list) or not 1<=len(d['rules'])<=3:return None,'top_schema'
 for o in d['rules']:
  if not isinstance(o,dict):return None,'rule_not_object'
  k=o.get('kind')
  if k=='hold':
   if set(o)!={'kind'}:return None,'hold_fields'
   continue
  if not box_ok(o.get('region')) or not inside(o['region'],canvas):return None,'region_scope'
  if k=='track_relation':
   if set(o)!={'kind','region','cue_region','subject','marker','relation','max_distance','max_targets','acquire_contains','act_contains','reset_contains'}:return None,'track_fields'
   if not box_ok(o['cue_region']) or not selector_ok(o['subject']) or not selector_ok(o['marker']) or o['relation'] not in ('below','above','inside') or not integer(o,'max_distance',10,180) or not integer(o,'max_targets',1,3):return None,'track_parameters'
   if any(not isinstance(o[j],str) or not 2<=len(o[j].strip())<=40 or not all(c.isalnum() or c in " -'!" for c in o[j]) for j in ('acquire_contains','act_contains','reset_contains')):return None,'cue_schema'
  elif k=='trace_markers':
   if set(o)!={'kind','region','selector','min_count','max_gap','min_span'} or not selector_ok(o['selector']) or not integer(o,'min_count',3,20) or not integer(o,'max_gap',10,120) or not integer(o,'min_span',30,500):return None,'trace_parameters'
  elif k=='join_segments':
   req={'kind','region','surface_color','min_span','min_gap','max_gap','max_step','inset','vertical_offset','arch_height','max_arch','marker','marker_offset'}
   if set(o)!=req or o['surface_color'] not in COLORS or (o['marker'] is not None and not selector_ok(o['marker'])):return None,'join_fields'
   if not all(integer(o,j,lo,hi) for j,lo,hi in [('min_span',30,500),('min_gap',12,500),('max_gap',20,650),('max_step',5,180),('inset',4,140),('vertical_offset',-20,20),('arch_height',0,180),('max_arch',0,220),('marker_offset',-30,70)]) or o['min_gap']>o['max_gap'] or o['arch_height']>o['max_arch']:return None,'join_parameters'
  else:return None,'unsupported_kind'
 return d,'valid'
