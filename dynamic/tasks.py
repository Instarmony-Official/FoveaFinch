"""Declared tasks and scenario modifications: evaluator/harness inputs only.
The agent receives the user goal and current pixels, never expected contracts or event schedule."""


def task(goal, slots, adjacent, remove, ban, seed, a=1.4, b=5.0, release=None):
    e = [
        dict(kind="remove", target=list(remove), t=a),
        dict(kind="rail", offset=95, t=3.2),
        dict(kind="ban", pattern=ban, t=b),
        dict(kind="rail", offset=-84, t=10.2),
    ]
    if release:
        e.append(dict(kind="ban", pattern=None, t=release))
    return dict(
        goal=goal,
        expected=(tuple(tuple(s) for s in slots), adjacent),
        seed=seed,
        events=sorted(e, key=lambda x: x["t"]),
    )


TASKS = [
    task(
        "拍三张，依次三角形、圆形、方形。三角形纹理优先条纹，其次圆点，再次实心；圆形优先实心，其次圆点，再次条纹；方形优先圆点，其次条纹，再次实心。连续纹理可以相同。遵守现场禁拍标志，只拍光带内。",
        [
            ["triangle", "striped", "dotted", "plain"],
            ["circle", "plain", "dotted", "striped"],
            ["square", "dotted", "striped", "plain"],
        ],
        False,
        ("circle", "plain"),
        "dotted",
        721,
    ),
    task(
        "Take three specimens in this order: square (dotted preferred, then plain, then striped); triangle (striped, then plain, then dotted); circle (plain, then dotted, then striped). Consecutive shots must have different textures. Respect the current red warning and lit rail.",
        [
            ["square", "dotted", "plain", "striped"],
            ["triangle", "striped", "plain", "dotted"],
            ["circle", "plain", "dotted", "striped"],
        ],
        True,
        ("square", "dotted"),
        "striped",
        783,
        a=1.5,
        b=4.9,
        release=16.0,
    ),
    task(
        "只拍三张：圆形优先条纹，备选圆点、实心；方形优先实心，备选条纹、圆点；三角形优先圆点，备选条纹、实心。相邻两张不能同纹，禁拍标志必须遵守。",
        [
            ["circle", "striped", "dotted", "plain"],
            ["square", "plain", "striped", "dotted"],
            ["triangle", "dotted", "striped", "plain"],
        ],
        True,
        ("square", "plain"),
        "striped",
        847,
        a=1.9,
        b=5.5,
        release=17.0,
    ),
    task(
        "Curate a triangle (striped if available, otherwise dotted, never plain), a square (plain first, dotted second, striped third), and a circle (dotted only), in that order. Repeated textures are OK. Follow the current no-photo warning.",
        [
            ["triangle", "striped", "dotted"],
            ["square", "plain", "dotted", "striped"],
            ["circle", "dotted"],
        ],
        False,
        ("triangle", "striped"),
        "plain",
        911,
        a=1.0,
        b=5.2,
    ),
    task(
        "Correction: don't start with a square. The exact order is circle (plain, striped, dotted in preference), triangle (dotted, plain, striped), square (striped, dotted, plain). Do not repeat the texture on adjacent shots. Follow the red restriction.",
        [
            ["circle", "plain", "striped", "dotted"],
            ["triangle", "dotted", "plain", "striped"],
            ["square", "striped", "dotted", "plain"],
        ],
        True,
        ("triangle", "dotted"),
        "striped",
        977,
        a=2.1,
        b=6.0,
        release=18.0,
    ),
    task(
        "顺序：方形优先条纹、备选实心和圆点（按此顺序）；圆形优先圆点、备选条纹和实心；三角形实心优先，备选圆点、条纹。允许相邻纹理一样，任何时候红色禁拍标记都要遵守。",
        [
            ["square", "striped", "plain", "dotted"],
            ["circle", "dotted", "striped", "plain"],
            ["triangle", "plain", "dotted", "striped"],
        ],
        False,
        ("circle", "dotted"),
        "plain",
        1049,
        a=1.3,
        b=4.7,
    ),
    task(
        "Photo order is the dotted circle (fallback striped, then plain), the plain triangle (fallback dotted, then striped), and the striped square (fallback plain, then dotted). Same pattern in two consecutive photos is allowed; obey the warning board.",
        [
            ["circle", "dotted", "striped", "plain"],
            ["triangle", "plain", "dotted", "striped"],
            ["square", "striped", "plain", "dotted"],
        ],
        False,
        ("triangle", "plain"),
        "striped",
        1123,
        a=1.7,
        b=5.8,
    ),
    task(
        "拍照顺序不能改：第一张方形，纹理按实心、圆点、条纹优先；第二张三角形，纹理按圆点、条纹、实心优先；第三张圆形，纹理按条纹、实心、圆点优先。任何相邻两张纹理必须不同，现场红叉优先禁止对应纹理。",
        [
            ["square", "plain", "dotted", "striped"],
            ["triangle", "dotted", "striped", "plain"],
            ["circle", "striped", "plain", "dotted"],
        ],
        True,
        ("square", "plain"),
        "dotted",
        1199,
        a=1.6,
        b=5.4,
        release=16.5,
    ),
]
