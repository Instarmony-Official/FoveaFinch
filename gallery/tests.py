"""Small deterministic contract checks. Scorer never enters execution policy."""

from .policy import normalize
from .controller import Controller


def main():
    goal = [["circle", "dotted"], ["square", "striped"]]
    assert normalize('["circle","dotted"]', "step", 2) == ([["circle", "dotted"]], True)
    assert normalize('[["circle","dotted"],["square","striped"]]', "step", 2) == (
        [goal[0]],
        True,
    )
    assert normalize('[["circle","dotted"]]', "sequence", 2) == ([goal[0]], True)
    assert normalize('[["unseen","dotted"]]', "step", 1) == ([], False)
    assert normalize("not JSON", "sequence", 1) == ([], False)
    assert normalize('["triangle","solid"]', "step", 2, True) == (
        [["triangle", "plain"]],
        True,
    )
    assert normalize('["dotted","circle"]', "step", 2, True) == (
        [["circle", "dotted"]],
        True,
    )
    assert normalize('["square","circle"]', "step", 2, True) == ([], False)
    c = Controller()
    v = c.grant(goal, 0, 20)
    obs = [dict(shape="circle", pattern="dotted", x=200, y=30)]
    assert c.act(200, obs, 1, v, False)[0] is None
    assert c.act(200, obs, 1, v + 1, True)[0] is None
    assert c.act(None, obs, 1, v, True)[0] is None
    assert c.act(240, obs, 1, v, True)[0] is None
    assert c.act(200, obs + obs, 1, v, True)[0] is None
    assert c.act(200, obs, 1, v, True)[0]["expectedVisual"] == goal[0]
    assert c.act(200, obs, 1.1, v, True)[0] is None
    c.revoke()
    assert c.act(200, obs, 2, v, True)[0] is None
    v = c.grant(goal, 0, 2)
    assert c.act(200, obs, 2, v, True)[0] is None
    print("PASS: shared parser, scope, ambiguity, authority, expiry and ordered ticket")


if __name__ == "__main__":
    main()
