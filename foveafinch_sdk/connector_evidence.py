"""Conservative draw.io selected-connector evidence from actual RGB only.

The caller owns authorization, the physical drag, pre-release green/blue gates,
and rollback. This verifier only accepts a narrowly specified newly-added edge
whose selected handles and highlight isolate one path despite old ink crossing.
No graph/DOM/file input or app interaction. Failure is HOLD, not a guessed edge.
The current calibrated profile is the light-mode 100%-zoom draw.io Lab30 host.
"""
from __future__ import annotations

import math

import cv2
import numpy as np


def _fail(reason, evidence=None):
    return {"ok": False, "reason": reason, **(evidence or {})}


def _boxes(scene):
    if not scene.get("allVisibleLabelsUniqueReadable"):
        raise ValueError("visible labels not unique/readable")
    nodes = scene["visibleObjects"]
    boxes = {str(n["label"]).casefold(): tuple(map(int, n["box"])) for n in nodes}
    if len(boxes) != len(nodes):
        raise ValueError("duplicate visible labels")
    return boxes


def _point_border_distance(point, box):
    x, y = point
    a, b, c, d = box
    # Distance to the boundary, also for points outside the bounding rectangle.
    if a <= x <= c and b <= y <= d:
        return min(x-a, c-x, y-b, d-y)
    return math.hypot(max(a-x, 0, x-c), max(b-y, 0, y-d))


def _components(mask):
    n, labels, stats, centroids = cv2.connectedComponentsWithStats(
        np.ascontiguousarray(mask, dtype=np.uint8), connectivity=8
    )
    return labels, [
        {
            "label": i,
            "box": [int(x), int(y), int(x+w), int(y+h)],
            "width": int(w),
            "height": int(h),
            "pixels": int(area),
            "center": [float(v) for v in centroids[i]],
        }
        for i, (x, y, w, h, area) in enumerate(stats[1:], 1)
    ]


def _marker_candidates(mask, min_size, max_size, min_area):
    _, components = _components(mask)
    return [
        q for q in components
        if min_size <= q["width"] <= max_size
        and min_size <= q["height"] <= max_size
        and min_area <= q["pixels"] <= max_size**2
    ]


def selected_connector_markers(selected_rgb, deselected_rgb, page_box):
    """Return observed source-X and target-ring marker candidates, not guesses.

    Pinned editor theme: attached source marker is saturated green and target
    ring is saturated cyan. Interior waypoint handles use a different cyan.
    The mask is gated on changed pixels, so static colored cards cannot qualify.
    """
    s = np.asarray(selected_rgb, dtype=np.int16)
    a = np.asarray(deselected_rgb, dtype=np.int16)
    if s.shape != a.shape or s.ndim != 3 or s.shape[2] != 3:
        raise ValueError("RGB frame shape mismatch")
    x, y, r, b = map(int, page_box)
    if not (0 <= x < r <= s.shape[1] and 0 <= y < b <= s.shape[0]):
        raise ValueError("bad page bounds")
    page = np.zeros(s.shape[:2], bool)
    page[y:b, x:r] = True
    delta = np.max(np.abs(s-a), axis=2) > 20
    red, green, blue = s.transpose(2, 0, 1)
    g = page & delta & (green > 140) & (red < 85) & (blue < 110) & (green-red > 90) & (green-blue > 65)
    c = page & delta & (blue > 180) & (green > 95) & (blue-red > 100) & (green-red > 60)
    source = _marker_candidates(g, 7, 15, 35)
    target = _marker_candidates(c, 10, 19, 45)
    # An attached target is a cyan ring around a cyan dot, separated by a
    # deliberately pale circular gap. Detached endpoints and bend handles
    # are solid disks: geometric proximity alone must not imply attachment.
    for q in target:
        a,b,d,e=q["box"]
        tile=np.pad(c[b:e,a:d],1)
        _, holes = _components(~tile)
        q["enclosedRingGapPixels"]=sum(
            h["pixels"] for h in holes
            if h["box"][0]>0 and h["box"][1]>0
            and h["box"][2]<tile.shape[1] and h["box"][3]<tile.shape[0]
            and math.dist(h["center"],[(tile.shape[1]-1)/2,(tile.shape[0]-1)/2])<3
        )
    return source, target


def _expand(mask, radius):
    return cv2.dilate(mask.astype(np.uint8), np.ones((radius*2+1, radius*2+1), np.uint8)).astype(bool)


def _near_marker(mask, point, radius):
    x, y = (int(round(v)) for v in point)
    return bool(mask[max(0,y-radius):y+radius+1,max(0,x-radius):x+radius+1].any())


def _marker_memberships(marker, boxes, radius=5.0):
    return [k for k, box in boxes.items() if _point_border_distance(marker["center"], box) <= radius]


def verify_selected_add(
    before_rgb, after_selected_rgb, after_deselected_rgb,
    before_scene, after_scene, source_label, target_label,
    source_green_pixels, target_blue_pixels,
):
    """Verify a single attached addition via selected edge + additive ink evidence.

    This profile deliberately rejects unknown theme/scale, ambiguous markers,
    hidden/overlapping routes, pre-existing coincident paths, moved cards,
    non-additive edits and incomplete post-drop observations.
    """
    ev = {}
    try:
        if isinstance(source_green_pixels, bool) or isinstance(target_blue_pixels, bool):
            return _fail("missing live attachment evidence")
        if not math.isfinite(float(source_green_pixels)) or not math.isfinite(float(target_blue_pixels)):
            return _fail("missing live attachment evidence")
        if source_green_pixels < 24 or target_blue_pixels < 180:
            return _fail("missing live attachment evidence")
        ev.update(sourceGreenPixels=int(source_green_pixels), targetBluePixels=int(target_blue_pixels))
        frames = tuple(np.asarray(v) for v in (before_rgb, after_selected_rgb, after_deselected_rgb))
        if any(v.dtype != np.uint8 or v.ndim != 3 or v.shape[2] != 3 for v in frames) or not all(v.shape == frames[0].shape for v in frames):
            return _fail("RGB frames must share actual uint8 geometry", ev)
        pre, sel, post = frames
        start, end = source_label.casefold(), target_label.casefold()
        boxes = _boxes(before_scene)
        boxes_after = _boxes(after_scene)
        if start == end or start not in boxes or end not in boxes or boxes.keys() != boxes_after.keys():
            return _fail("requested endpoints not exact distinct current labels", ev)
        if tuple(before_scene["pageBox"]) != tuple(after_scene["pageBox"]):
            return _fail("page geometry changed", ev)
        page_box = tuple(map(int, before_scene["pageBox"]))
        x, y, r, b = page_box
        if not (0 <= x+5 < r-5 <= pre.shape[1] and 0 <= y+5 < b-5 <= pre.shape[0]):
            return _fail("bad page bounds", ev)
        page = np.zeros(pre.shape[:2], bool)
        page[y+5:b-5, x+5:r-5] = True
        interior = np.zeros_like(page)
        for k, (a,c,d,e) in boxes.items():
            if not (x < a < d < r and y < c < e < b) or min(d-a,e-c) < 24:
                return _fail("invalid card geometry", ev)
            if max(abs(u-v) for u,v in zip(boxes[k], boxes_after[k])) > 1:
                return _fail("card geometry changed", ev)
            interior[c+4:e-4,a+4:d-4] = True
        # Pixel equality in card interiors ensures unchanged text/fill. Any
        # substantial unrelated page modification also fails below.
        if np.any(pre[interior] != post[interior]):
            return _fail("visible card interior changed", ev)
        src, dst = selected_connector_markers(sel, post, page_box)
        ev.update(sourceMarkerCandidates=src, targetMarkerCandidates=dst)
        if len(src) != 1 or len(dst) != 1:
            return _fail("post-drop endpoint markers not unique", ev)
        if not 6 <= dst[0]["enclosedRingGapPixels"] <= 35:
            return _fail("selected target marker is not an attached cyan ring", ev)
        source, target = src[0]["center"], dst[0]["center"]
        if _marker_memberships(src[0], boxes) != [start] or _marker_memberships(dst[0], boxes) != [end]:
            return _fail("selected endpoint markers disagree with exact named cards", ev)

        outside = page & ~interior
        # The old neutral connector ink must be preserved, not relocated or
        # removed. Exact loss is held conservatively, not explained away.
        pre_dark = pre.max(axis=2) < 175
        post_dark = post.max(axis=2) < 175
        lost = outside & pre_dark & ~post_dark
        ev["removedPriorInkPixels"] = int(lost.sum())
        if ev["removedPriorInkPixels"]:
            return _fail("prior page ink lost", ev)
        # Strong selected path blue includes the antialiased dashed blue stroke,
        # but only where deselected RGB shows actual dark conductor ink.
        q = sel.astype(np.int16)
        rr, gg, bb = q.transpose(2,0,1)
        change = np.max(np.abs(q-post.astype(np.int16)),axis=2)>20
        cyan = (bb>=125)&(gg>=70)&(bb-rr>=90)&(gg-rr>=45)
        selected_path = outside & cyan & change & post_dark
        # Close small dashed highlight gaps. Permit a wider localized target
        # endpoint halo, but no disconnected arbitrary new path.
        joined = _expand(selected_path, 3) & outside
        labels, cc = _components(joined)
        paths = []
        for z in cc:
            if z["pixels"] < 35:
                continue
            c = labels == z["label"]
            if _near_marker(c, source, 8) and _near_marker(c, target, 8):
                paths.append(c)
        if len(paths) != 1:
            return _fail("selected highlight cannot uniquely bridge both observed endpoint markers", ev)
        path = paths[0]
        stroke = path & selected_path
        ev["selectedStrokePixels"] = int(stroke.sum())
        if ev["selectedStrokePixels"] < 14:
            return _fail("insufficient selected stroke", ev)
        # Reject any substantial alternative selected path. Isolated UI marker
        # tails are not conductor ink; they must remain within the same halo.
        remote = selected_path & ~path
        ev["remoteSelectedStrokePixels"] = int(remote.sum())
        if ev["remoteSelectedStrokePixels"]:
            return _fail("disconnected selected conductor highlight", ev)
        if any(k not in (start,end) and stroke[max(0,c-5):e+6,max(0,a-5):d+6].any()
               for k,(a,c,d,e) in boxes.items()):
            return _fail("selected path touches unrelated visible card", ev)
        # A pixel-level delta, not whole-component graph counting: every new
        # dark pixel must be supported by the selected highlight or its immediate
        # endpoint/antialias halo; selected edge must mostly be new ink.
        added = outside & ~pre_dark & post_dark
        support = _expand(stroke, 3)
        for z in (src[0],dst[0]):
            tx,ty = map(lambda v:int(round(v)),z["center"])
            support[max(0,ty-10):ty+11,max(0,tx-10):tx+11]=True
        ev["newDarkPixels"] = int(added.sum())
        ev["unsupportedNewDarkPixels"] = int((added & ~support).sum())
        ev["selectedStrokeNewInkPixels"] = int((stroke & ~pre_dark).sum())
        ev["selectedStrokeNewInkFraction"] = round(ev["selectedStrokeNewInkPixels"]/max(1,ev["selectedStrokePixels"]),4)
        if ev["newDarkPixels"] < 24 or ev["unsupportedNewDarkPixels"] or ev["selectedStrokeNewInkFraction"] < .80:
            return _fail("added ink not uniquely attributable to selected path", ev)
        # Guard against unrelated light/color edits not counted as dark ink.
        all_delta = page & (np.max(np.abs(pre.astype(np.int16)-post.astype(np.int16)),axis=2)>16)
        ev["unsupportedChangedPagePixels"] = int((all_delta & ~support).sum())
        if ev["unsupportedChangedPagePixels"]:
            return _fail("unrelated visible document pixels changed", ev)
        return {"ok": True, "reason": "unique post-drop attached handles and additive selected-path ink", **ev}
    except (KeyError, ValueError, TypeError, IndexError, OverflowError, cv2.error) as ex:
        return _fail("invalid or unsupported visual evidence: "+str(ex)[:140], ev)



