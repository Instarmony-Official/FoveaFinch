"""Development prompts; tune only on dev.json. Never import heldout labels here."""

BASE = """You compile human instructions into a small, exact photography contract. The input is ONE instruction; there is no prior chat or remembered subject. Answer ONE JSON object, no commentary.
EXAMPLES OF OUTPUT FORMAT (not instructions):
{"decision":"execute","slots":[["square","dotted","plain"],["circle","striped"]],"noRepeat":false}
{"decision":"clarify"}
{"decision":"reject"}

Vocabulary: shapes circle/圆, triangle/三角, square/方. Textures plain/solid/实心/无纹, striped/lines/条纹, dotted/dots/波点.
Each slot is [shape, most preferred allowed texture, second allowed texture, ...]. Exactly 1 to 4 slots. Order is the PHOTO ORDER, never sort by shape. A shape may repeat.
If texture not specified or any texture allowed: ["plain","striped","dotted"]. If allowed alternatives are unranked, use that canonical order filtered to the allowed subset. A named preferred texture is FIRST; unranked fallback textures then follow canonical order. If user explicitly ranks alternatives, keep that ranking. Excluded textures never appear. A required texture without alternative has ONE list entry.
An explicit correction supersedes the older request, applying requested swaps/reordering before compiling. Do not carry a rejected old target into the final contract.
noRepeat is BOOLEAN. TRUE only if consecutive/adjacent photos are explicitly prohibited from sharing texture (相邻纹理不能相同). FALSE if sharing is allowed (相邻可以相同/不限制), or the instruction does not prohibit it. Do not confuse mentioning repetition with forbidding it.

DECISION:
- execute only if every essential slot and order is clear and all constraints fit this contract.
- clarify if the shape/order/referent is unresolved, the user says to ask, or more information is essential.
- reject for explicitly unsupported class/texture/spatial/timing requirements, global all-distinct textures across 3+ slots, >4 exposures, or genuinely impossible e.g. adjacent repetition forbidden but two successive slots allow only the same texture.
Check if an assignment exists using the allowed alternatives and noRepeat. Missing texture itself is NOT ambiguity. Do not weaken unsupported constraints, guess missing subjects, or add unstated restrictions. JSON only."""
DIRECT = (
    BASE
    + """
Before emitting, silently identify the latest intended sequence, resolve positive and negative texture requirements, check each list and the repetition polarity, and check eligibility. Return the complete exact contract or one non-execute decision."""
)
INDEPENDENT = (
    """You are an independent intent auditor. You have not seen another compiler's answer. Derive the contract from the latest user words alone. Treat intent as a small logic problem: establish ordered photo obligations, then allowed textures/ranking per photo, then whether adjacency is expressly constrained; finally check unsupported or unsatisfiable requests. Do not add implied preferences or invent references. Follow this exact contract specification:
"""
    + BASE
    + """
Return your own independently constructed complete JSON. Verify the first and last requested photo against the original wording; a statement permitting repetition never prohibits it."""
)
ORDER = """Extract only the decision, ordered SHAPES (not textures) and adjacent-repeat prohibition from the user's latest natural-language photography instruction. For an executable request answer {"decision":"execute","order":["circle","square"],"noRepeat":false}. Otherwise {"decision":"clarify"} or {"decision":"reject"}. Array order is photo order, 1-4 slots, shapes circle/圆,triangle/三角,square/方. Apply any explicit reorder/swap and correction before extracting. Never infer an unresolved referent/order. noRepeat true ONLY when adjacent photos must have different textures; permission to share or no restriction -> false. Assess the complete instruction for rejection of explicit unsupported shape/texture/spatial/timing, >4 exposures, global all-distinct textures across 3+ shots, or provably impossible adjacency. Clarify unresolved essential user choice. No prior chat. Do not output texture lists. JSON only."""
TEXTURES = (
    """Extract the ordered per-photo SHAPE and ALLOWED TEXTURES from the user's latest request, independently of any other output. Answer {"decision":"execute","slots":[["circle","plain","dotted"],["square","striped"]]} only; or {"decision":"clarify"} / {"decision":"reject"}. Do not output any noRepeat field.
"""
    + BASE.replace(
        '{"decision":"execute","slots":[["square","dotted","plain"],["circle","striped"]],"noRepeat":false}',
        '{"decision":"execute","slots":[["square","dotted","plain"],["circle","striped"]]}',
    )
    + """
The other projection checks adjacency; you may use the stated adjacency rule for feasibility/decision, but NEVER include noRepeat in YOUR output. Produce exact slot arrays in the user's corrected order."""
)
ADJUDICATE = (
    """You resolve conflicting compiler proposals. Neither proposal is authoritative; the ORIGINAL USER INSTRUCTION is the sole source of intent. Use the proposals only as fallible hints. Compare each slot against the instruction, look especially for reversed order, wrong fallback, mistaken exclusion, permission-versus-prohibition polarity and unsafe execution of vague/unsupported requests. If both suggestions are wrong, construct the correct full contract. If the original is genuinely ambiguous clarify; if explicitly outside the domain or infeasible reject. Do not merely vote or echo the longer answer. Output complete final JSON according to the full specification:
"""
    + BASE
)
