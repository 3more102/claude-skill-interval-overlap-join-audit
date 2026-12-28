#!/usr/bin/env python3
"""Audit explicit half-open interval join claims without modifying inputs."""
import json
import os
import re
import stat
import sys
from fractions import Fraction

MAX_BYTES = 2_000_000
MAX_ROWS = 500
MAX_CLAIMS = 20_000
COORD = re.compile(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,9})?\Z")
ID = re.compile(r"[A-Za-z0-9_.:-]{1,80}\Z")


class Invalid(ValueError):
    pass


def stable_file(path):
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_NONBLOCK"):
        raise Invalid("requires POSIX nofollow/nonblocking file admission")
    def signature(s):
        return (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    before = os.lstat(path)
    if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_BYTES:
        raise Invalid("input must be a bounded regular file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        opened = os.fstat(fd)
        if not stat.S_ISREG(opened.st_mode) or signature(before) != signature(opened):
            raise Invalid("input changed during admission")
        chunks, actual = [], 0
        while True:
            part = os.read(fd, min(65536, MAX_BYTES + 1 - actual))
            if not part:
                break
            chunks.append(part)
            actual += len(part)
            if actual > MAX_BYTES:
                raise Invalid("input exceeds size limit")
        after = os.fstat(fd)
        final = os.lstat(path)
        if signature(before) != signature(after) or signature(before) != signature(final) or actual != before.st_size:
            raise Invalid("input changed during reading")
        return b"".join(chunks)
    finally:
        os.close(fd)


def pairs(items):
    out = {}
    for key, value in items:
        if key in out:
            raise Invalid("duplicate JSON key")
        out[key] = value
    return out


def reject_num(s):
    raise Invalid("floating-point JSON numbers and nonfinite constants forbidden")


def parse_int(s):
    if len(s.lstrip("-")) > 18:
        raise Invalid("JSON integer exceeds digit bound")
    return int(s)


def shape(obj, keys, where):
    if type(obj) is not dict or set(obj) != set(keys):
        raise Invalid(where + ": unexpected/missing fields")


def coord(value):
    if type(value) is int:
        return Fraction(value)
    if type(value) is str and COORD.fullmatch(value):
        return Fraction(value)
    raise Invalid("coordinate must be integer or bounded decimal string")


def id_value(value):
    if type(value) is not str or not ID.fullmatch(value):
        raise Invalid("invalid ID")
    return value


def span(obj):
    s, e = coord(obj["start"]), coord(obj["end"])
    if s >= e:
        raise Invalid("interval must satisfy start < end")
    return s, e


def record_side(rows, side):
    if type(rows) is not list or len(rows) > MAX_ROWS:
        raise Invalid(side + ": expected bounded array")
    result = {}
    for row in rows:
        shape(row, ("id", "start", "end"), side)
        key = id_value(row["id"])
        if key in result:
            raise Invalid(side + ": duplicate record ID")
        result[key] = span(row)
    return result


def decimal_string(frac):
    v = frac * 1_000_000_000
    assert v.denominator == 1
    n = abs(v.numerator)
    whole, decimals = divmod(n, 1_000_000_000)
    return ("-" if v < 0 else "") + str(whole) + (("." + str(decimals).zfill(9).rstrip("0")) if decimals else "")


def audit(data):
    shape(data, ("left", "right", "claims"), "root")
    left = record_side(data["left"], "left")
    right = record_side(data["right"], "right")
    claims = data["claims"]
    if type(claims) is not list or len(claims) > MAX_CLAIMS:
        raise Invalid("claims: expected bounded array")
    expected = {}
    for l, (ls, le) in left.items():
        for r, (rs, re_) in right.items():
            s, e = max(ls, rs), min(le, re_)
            if s < e:
                expected[(l, r)] = (s, e)
                if len(expected) > MAX_CLAIMS:
                    raise Invalid("actual overlap count exceeds supported claims bound")
    errors, seen, matched = [], set(), set()
    for row in claims:
        shape(row, ("left_id", "right_id", "start", "end"), "claim")
        l, r = id_value(row["left_id"]), id_value(row["right_id"])
        claimed = span(row)
        p = (l, r)
        if p in seen:
            errors.append({"pair": list(p), "reason": "duplicate_claim"})
        seen.add(p)
        if l not in left or r not in right:
            errors.append({"pair": list(p), "reason": "unknown_id"})
        elif p not in expected:
            errors.append({"pair": list(p), "reason": "nonoverlap_claim"})
        elif claimed != expected[p]:
            errors.append({"pair": list(p), "reason": "wrong_span"})
        else:
            matched.add(p)
    missing = [{"pair": list(p), "start": decimal_string(s), "end": decimal_string(e)}
               for p, (s, e) in sorted(expected.items()) if p not in seen]
    status = "FAIL" if errors else "REVIEW" if missing else "PASS"
    return {"status": status, "left_count": len(left), "right_count": len(right),
            "expected_count": len(expected), "claim_count": len(claims),
            "matched_count": len(matched), "contradictions": sorted(errors, key=lambda x: (x["pair"], x["reason"])),
            "missing": missing}


def main(argv):
    try:
        if len(argv) != 2:
            raise Invalid("usage: audit.py INPUT")
        raw = stable_file(argv[1])
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_int=parse_int,
                          parse_float=reject_num, parse_constant=reject_num)
        result = audit(data)
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        result = {"status": "INVALID", "error": str(exc)}
    print(json.dumps(result, sort_keys=True, ensure_ascii=True))
    return {"PASS": 0, "FAIL": 1, "REVIEW": 2, "INVALID": 3}[result["status"]]


if __name__ == "__main__":
    sys.exit(main(sys.argv))
