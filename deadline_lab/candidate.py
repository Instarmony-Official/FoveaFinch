"""A deliberately small, task-name-free, fail-closed compositional language.

Not a trained model, not an instruction substring search. The entire utterance
must decompose into supported explicit clauses. All labels/literals are user
text; no answer table, task name, seed, world state or reward is accepted.
"""

from dataclasses import dataclass
import re
from miniwob_lab.tickets import valid


@dataclass(frozen=True)
class Proposal:
    tickets: tuple
    exact_selection: bool = False


# Explicit reversible UI primitives, plus explicit named final clicks.
CLICK = r'(?:click|press|hit)\s+(?:on\s+)?(?:the\s+)?(?:button\s+)?(?:"([^"]+)"|([A-Za-z0-9_-]+))(?:\s+button)?'
ORDINAL = r"(?:click|check|select)\s+(?:the\s+)?(\d{1,2})(?:st|nd|rd|th)\s+checkbox"
SLIDER = r"(?:select|set)\s+(-?\d{1,3})\s+(?:with|on)\s+(?:the\s+)?slider"
FILL = r'(?:enter|type|fill)\s+"([^"]+)"\s+(?:into|in)\s+(?:the\s+)?(?:text\s+)?field'
LABEL = r"[A-Za-z0-9_-]{1,30}"
SELECT = r"(?:select|check)\s+(.+)"


def compile_intent(utterance):
    if not isinstance(utterance, str) or not 1 <= len(utterance) <= 512:
        return None
    s = utterance.strip()
    if s.endswith("."):
        s = s[:-1].strip()
    # split only on a conjunction followed by an actual high-level verb,
    # outside quotes. Thus a label list retains its own commas and and.
    if s.count('"') % 2:
        return None
    chunks = re.split(
        r'(?:,\s*then\s+|,\s*and\s+|,\s*|\s+and\s+|\s+then\s+)(?=(?:click|press|hit|check|select|set|enter|type|fill)\s)(?=(?:[^"]*"[^"]*")*[^"]*$)',
        s,
        flags=re.I,
    )
    out = []
    exact = False
    for i, clause in enumerate(chunks):
        clause = clause.strip()
        m = re.fullmatch(ORDINAL, clause, re.I)
        if m:
            out.append({"op": "check", "index": int(m[1])})
            continue
        m = re.fullmatch(SLIDER, clause, re.I)
        if m:
            out.append({"op": "slider", "value": int(m[1])})
            continue
        m = re.fullmatch(FILL, clause, re.I)
        if m:
            out.append({"op": "fill", "label": "", "text": m[1]})
            continue
        m = re.fullmatch(CLICK, clause, re.I)
        if m:
            out.append({"op": "click", "text": m[1] or m[2]})
            continue
        m = re.fullmatch(SELECT, clause, re.I)
        if m and i == 0:
            raw = m[1].strip()
            labels = (
                []
                if raw.casefold() == "nothing"
                else re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", raw, flags=re.I)
            )
            if any(
                not re.fullmatch(LABEL, l)
                or l.casefold()
                in {"all", "any", "not", "nothing", "only", "none", "either"}
                for l in labels
            ):
                return None
            if len(set(labels)) != len(labels) or len(labels) > 9:
                return None
            out.extend({"op": "check", "label": l} for l in labels)
            exact = True
            continue
        return None
    if not out or len(out) > 10 or any(valid(t) is None for t in out):
        return None
    # Named clicks are final authorizations, not arbitrary intermediate jumps.
    if any(t["op"] == "click" for t in out[:-1]):
        return None
    if exact and (
        out[-1]["op"] != "click" or any(t["op"] != "check" for t in out[:-1])
    ):
        return None
    return Proposal(tuple(out), exact)
