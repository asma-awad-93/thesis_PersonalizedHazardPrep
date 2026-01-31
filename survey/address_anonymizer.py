import re
from typing import List

ANONYMIZE_STRING = "[REDACTED]"

# Street suffix equivalents
STREET_SUFFIX_GROUPS = [
    {"street", "st", "st."},
    {"road", "rd", "rd."},
    {"avenue", "ave", "ave.", "av", "av."},
    {"boulevard", "blvd", "blvd.", "boul", "boul."},
    {"lane", "ln", "ln."},
    {"drive", "dr", "dr."},
    {"court", "ct", "ct."},
    {"place", "pl", "pl."},
    {"terrace", "ter", "ter.", "terr", "terr."},
    {"way", "wy", "wy."},
    {"highway", "hwy", "hwy.", "hiway"},
    {"parkway", "pkwy", "pkwy.", "pky", "pky."},
    {"circle", "cir", "cir."},
    {"plaza", "plz", "plz."},
    {"square", "sq", "sq."},
    {"trail", "trl", "trl."},
    {"loop", "lp", "lp."},
    {"alley", "aly", "aly."},
    {"crescent", "cres", "cres."},
]

# Prefix equivalents (Saint, Mount, Fort, etc.)
PREFIX_GROUPS = [
    {"saint", "st", "st."},
    {"mount", "mt", "mt."},
    {"fort", "ft", "ft."},
]

# Directional abbreviations
DIRECTIONAL_GROUPS = [
    {"north", "n", "n."},
    {"south", "s", "s."},
    {"east", "e", "e."},
    {"west", "w", "w."},
    {"northeast", "ne", "n.e.", "ne."},
    {"northwest", "nw", "n.w.", "nw."},
    {"southeast", "se", "s.e.", "se."},
    {"southwest", "sw", "s.w.", "sw."},
]

# Common unit/apartment indicators (normalized forms)
UNIT_INDICATORS = {"apt", "apt.", "apartment", "unit", "suite", "ste", "ste.", "#"}

# Regex for tokenization
TOKEN_RE = re.compile(r"\w+(?:['\-]\w+)*|[.,;:!?]|\S", re.UNICODE)


def _canon_form(s: str) -> str:
    """Normalize a suffix/prefix/directional string for map keys."""
    return s.lower().strip(".,")  # same as the base of normalize_token


# Build normalization maps using normalized keys
SUFFIX_MAP = {}
for group in STREET_SUFFIX_GROUPS:
    canon_group = {_canon_form(g) for g in group}
    canon = min(canon_group, key=len)  # use shortest normalized form as canonical
    for form in canon_group:
        SUFFIX_MAP[form] = canon

PREFIX_MAP = {}
for group in PREFIX_GROUPS:
    canon_group = {_canon_form(g) for g in group}
    canon = min(canon_group, key=len)
    for form in canon_group:
        PREFIX_MAP[form] = canon

DIRECTIONAL_MAP = {}
for group in DIRECTIONAL_GROUPS:
    canon_group = {_canon_form(g) for g in group}
    canon = min(canon_group, key=len)
    for form in canon_group:
        DIRECTIONAL_MAP[form] = canon

# For quick suffix membership checks
SUFFIX_CANONICAL_SET = set(SUFFIX_MAP.values())


def normalize_token(tok: str) -> str:
    """
    Normalize token to handle abbreviations for suffixes/prefixes/directionals.
    """
    t = tok.lower().strip(".,")
    if t in SUFFIX_MAP:
        return SUFFIX_MAP[t]
    if t in PREFIX_MAP:
        return PREFIX_MAP[t]
    if t in DIRECTIONAL_MAP:
        return DIRECTIONAL_MAP[t]
    return t


def tokenize(text: str) -> List[tuple]:
    """Return [(token_string, start_index, end_index), ...]"""
    return [(m.group(0), m.start(), m.end()) for m in TOKEN_RE.finditer(text)]


def build_street_patterns(streets: List[str]) -> List[List[str]]:
    """
    Build normalized patterns from street addresses.

    Returns patterns with and without house numbers, and minimal "name + suffix"
    patterns (e.g., ["elm", "st"]) to catch references like "Elm St" alone.
    """
    patterns: List[List[str]] = []

    for street in streets:
        tokens = [t for t, _, _ in tokenize(street)]
        if not tokens:
            continue

        normalized = [normalize_token(t) for t in tokens]

        # Skip if first token is a unit indicator (to avoid false positives)
        if normalized and normalized[0] in UNIT_INDICATORS:
            continue

        # Full pattern, including house number if present
        patterns.append(normalized)

        # Pattern without leading house number
        if tokens[0].replace(",", "").isdigit():
            if len(normalized) > 1:
                patterns.append(normalized[1:])

        # Pattern without trailing unit info (e.g., "123 Main St Apt 4" -> ["123", "main", "st"])
        for i, norm_tok in enumerate(normalized):
            if norm_tok in UNIT_INDICATORS:
                if i > 0:
                    patterns.append(normalized[:i])
                break

        # NEW: minimal "name + suffix" pattern to catch cases like "Elm St"
        suffix_idx = None
        for i, norm_tok in enumerate(normalized):
            if norm_tok in SUFFIX_CANONICAL_SET:
                suffix_idx = i

        if suffix_idx is not None and suffix_idx > 0:
            bare_pattern = normalized[suffix_idx - 1 : suffix_idx + 1]
            patterns.append(bare_pattern)

    # Deduplicate and ensure patterns have at least 2 tokens
    unique_patterns: List[List[str]] = []
    seen = set()
    for pat in patterns:
        if len(pat) < 2:
            continue
        key = tuple(pat)
        if key not in seen:
            seen.add(key)
            unique_patterns.append(pat)

    return unique_patterns


def anonymize_text(text: str, street_patterns: List[List[str]]) -> str:
    """
    Replace street addresses in text with ANONYMIZE_STRING.

    Handles:
    - Abbreviations and variations (St/Street, Rd/Road, etc.)
    - Optional house numbers (123 Main St vs. Main St)
    - Unit information (Apt 4, Unit 3B, #12)
    """
    tokens = tokenize(text)
    if not tokens:
        return text

    normalized = [normalize_token(tok) for tok, _, _ in tokens]
    mask = [False] * len(tokens)

    # Mark tokens belonging to street patterns
    for pattern in street_patterns:
        pattern_len = len(pattern)
        if pattern_len == 0:
            continue

        for i in range(len(normalized) - pattern_len + 1):
            if normalized[i : i + pattern_len] == pattern:
                # Mark pattern tokens
                for j in range(i, i + pattern_len):
                    mask[j] = True

                # Mark preceding house number if present
                if i > 0 and tokens[i - 1][0].replace(",", "").isdigit():
                    mask[i - 1] = True

                # Mark trailing unit info (Apt 4, Unit 3B, etc.)
                j = i + pattern_len
                while j < len(tokens):
                    if normalized[j] in UNIT_INDICATORS:
                        mask[j] = True
                        # Mark next 1-2 tokens after unit indicator (e.g., 4, 3B)
                        for k in range(j + 1, min(j + 3, len(tokens))):
                            candidate = tokens[k][0]
                            candidate_norm = (
                                candidate.replace(",", "")
                                .replace("-", "")
                                .replace(".", "")
                            )
                            if candidate_norm.isalnum():
                                mask[k] = True
                            else:
                                break
                        break
                    else:
                        break

    # Convert token mask -> character spans
    spans = []
    i = 0
    while i < len(tokens):
        if mask[i]:
            start = tokens[i][1]
            end = tokens[i][2]
            j = i + 1
            while j < len(tokens) and mask[j]:
                end = tokens[j][2]
                j += 1
            spans.append((start, end))
            i = j
        else:
            i += 1

    if not spans:
        return text

    # Merge overlapping or adjacent spans
    merged = []
    current_start, current_end = spans[0]
    for start, end in spans[1:]:
        if start <= current_end:
            current_end = max(current_end, end)
        else:
            merged.append((current_start, current_end))
            current_start, current_end = start, end
    merged.append((current_start, current_end))

    # Build final string, preserving all whitespace/punctuation outside redactions
    result_parts = []
    cursor = 0
    for start, end in merged:
        if start > cursor:
            result_parts.append(text[cursor:start])
        result_parts.append(ANONYMIZE_STRING)
        cursor = end
    result_parts.append(text[cursor:])

    return "".join(result_parts)


# Optional manual test
if __name__ == "__main__":
    streets = [
        "123 Main Street",
        "456 Oak Avenue Apt 2B",
        "789 St. George Road",
        "100 N Elm St",
    ]

    patterns = build_street_patterns(streets)

    prompt_text = """
    Please provide hazard info for 123 Main St and 456 Oak Ave, Unit 2B.
    Also check 789 Saint George Rd and the area around Elm St.
    """

    hazard_info = """
    For residents at 123 Main Street, flooding risk is moderate.
    Those at 456 Oak Avenue should prepare for wildfires.
    The area around 100 North Elm Street has low seismic activity.
    In general, Elm St is a quiet neighborhood.
    """

    anonymized_prompt = anonymize_text(prompt_text, patterns)
    anonymized_hazard = anonymize_text(hazard_info, patterns)

    print("=== Original Prompt ===")
    print(prompt_text)
    print("\n=== Anonymized Prompt ===")
    print(anonymized_prompt)
    print("\n=== Original Hazard Info ===")
    print(hazard_info)
    print("\n=== Anonymized Hazard Info ===")
    print(anonymized_hazard)
