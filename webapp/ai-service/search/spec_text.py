"""The seller's spec fields as one short line of words, so that search can read them.

Search used to ignore `specs` altogether: a listing whose title never said "12GB" could not be found by "12GB".
"""

SPEC_LABELS = (
    ("ramGb", "RAM {}GB"),
    ("storageGb", "bộ nhớ {}GB"),
    ("screenInch", "màn hình {} inch"),
    ("batteryHealth", "pin {}%"),
    ("color", "màu {}"),
)
MAX_OTHER_SPECS = 6


def _plain(value) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def spec_line(post: dict) -> str:
    specs = post.get("specs") or {}
    parts = []
    for key, template in SPEC_LABELS:
        value = specs.get(key)
        if value not in (None, "", False) and not isinstance(value, bool):
            parts.append(template.format(_plain(value)))
    if specs.get("noiseCancelling") not in (None, "", False, "false", "no"):
        parts.append("chống ồn")
    known = {key for key, _ in SPEC_LABELS} | {"noiseCancelling"}
    others = [(key, value) for key, value in specs.items()
              if key not in known and isinstance(value, (str, int, float)) and not isinstance(value, bool)
              and str(value).strip()]
    for key, value in others[:MAX_OTHER_SPECS]:
        parts.append(f"{key} {_plain(value)}")
    return ", ".join(parts)
