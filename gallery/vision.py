"""Screen pixels -> observations. No scene module, seeds, actor identities or true coordinates."""

import cv2
import numpy as np

cv2.setNumThreads(1)


def read(image, threshold="opencv"):
    a = np.asarray(image)
    # These thresholds are exactly equivalent. inRange avoids a Python-side
    # reduction over every RGB triplet and uses the compiled OpenCV path.
    if threshold == "numpy":
        mask = (a.min(axis=-1) > 157).astype("uint8") * 255
    elif threshold == "opencv":
        mask = cv2.inRange(a, (158, 158, 158), (255, 255, 255))
    else:
        raise ValueError("unknown threshold implementation")
    # Top rail, identified by its visible golden marker, is not part of any glyph.
    rail = (a[3, :, 0] > 180) & (a[3, :, 1] > 150) & (a[3, :, 2] < 120)
    xs = np.flatnonzero(rail)
    anchor = float(xs.mean()) if len(xs) > 5 else None
    mask[:10, :] = 0
    cont, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cont:
        x, y, w, h = cv2.boundingRect(c)
        if not (19 <= w <= 55 and 19 <= h <= 55) or cv2.contourArea(c) < 220:
            continue
        ar = cv2.approxPolyDP(c, 0.04 * cv2.arcLength(c, True), True)
        shape = (
            "triangle"
            if len(ar) == 3
            else "square"
            if len(ar) == 4
            else "circle"
            if len(ar) >= 5
            else None
        )
        if shape is None:
            continue
        # Estimate interior negative space from the actual contour. Pattern marks do not
        # touch the boundary. Aspect ratios are rotation-invariant via minAreaRect.
        region = np.zeros((h + 4, w + 4), np.uint8)
        cc = c.copy()
        cc[:, :, 0] -= x - 2
        cc[:, :, 1] -= y - 2
        cv2.drawContours(region, [cc], 0, 255, -1)
        local = mask[y - 2 : y + h + 2, x - 2 : x + w + 2]
        if local.shape != region.shape:
            continue
        holes = cv2.bitwise_and(
            cv2.erode(region, np.ones((3, 3), np.uint8)), cv2.bitwise_not(local)
        )
        hs, _ = cv2.findContours(holes, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        stats = []
        for hole in hs:
            if cv2.contourArea(hole) < 3:
                continue
            u, v = cv2.minAreaRect(hole)[1]
            stats.append(max(u, v) / max(1, min(u, v)))
        pattern = (
            "striped"
            if any(k >= 2.3 for k in stats)
            else "dotted"
            if stats
            else "plain"
        )
        out.append(
            dict(
                shape=shape,
                pattern=pattern,
                x=round(x + w / 2, 2),
                y=round(y + h / 2, 2),
            )
        )
    return anchor, sorted(out, key=lambda z: z["y"])
