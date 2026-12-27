import platform
import re
from typing import Match

IS_GRAAL: bool = platform.python_implementation() == "GraalVM"
PATTERN = re.compile(r"\$(\d)")


# rep ? rep.replace('$1', m[1]) : m[1],
def ua_family_replacer(spec: str | None, m: Match[str]) -> str:
    match spec:
        case None:
            return m[1]
        case s if "$1" in spec:
            return s.replace("$1", m[1])
        case s:
            return s


# rep || m[2] || null,
def fallback_replacer(
    spec: str | None,
    m: Match[str],
    group: int,
) -> str | None:
    return spec or get(m, group) or None


# (famRep ? replaceMatches(famRep, m) : m[1]) || 'Other'
def family_replacer(spec: str | None, m: Match[str]) -> str:
    return (
        PATTERN.sub(lambda n: get(m, int(n[1])) or "", spec).strip() if spec else m[1]
    )


# (majorRep ? replaceMatches(majorRep, m) : m[2]) || null,
# (brandRep ? replaceMatches(brandRep, m) : null) || null
def generic_replacer(
    spec: str | None,
    m: Match[str],
    group: int,
) -> str | None:
    return (
        PATTERN.sub(lambda n: get(m, int(n[1])) or "", spec).strip()
        if spec
        else get(m, group)
    ) or None


def get(m: Match[str], idx: int) -> str | None:
    """JS-style match access semantics: out-of-bounds group indexes
    result in a `None` rather than an error
    """
    return m[idx] if 0 < idx <= m.re.groups else None


REPETITION_PATTERN = re.compile(r"\{(0|1)\s*,\s*\d{3,}\}")
CLASS_PATTERN = re.compile(
    r"""
\[[^]]*\\(d|w)[^]]*\]
|
\\(d|w)
""",
    re.VERBOSE,
)


def class_replacer(m: re.Match[str]) -> str:
    d, w = ("0-9", "A-Za-z0-9_") if m[1] else ("[0-9]", "[A-Za-z0-9_]")
    return m[0].replace(r"\d", d).replace(r"\w", w)


def fa_simplifier(pattern: str) -> str:
    """uap-core makes significant use of large bounded repetitions, to
    mitigate catastrophic backtracking.

    However this explodes the number of states (and thus graph size)
    for finite automaton engines, which significantly increases their
    memory use, and for those which use JITs it can exceed the JIT
    threshold and force fallback to a slower engine (seems to be the
    case for graal's TRegex).
    """
    pattern = REPETITION_PATTERN.sub(lambda m: "*" if m[1] == "0" else "+", pattern)
    return CLASS_PATTERN.sub(class_replacer, pattern)
