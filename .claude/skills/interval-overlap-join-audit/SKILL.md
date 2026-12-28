---
name: interval-overlap-join-audit
description: Audit claimed joins between two explicitly supplied sets of keyed numeric half-open intervals for exact intersection spans, contradictions, and missing pairs. Use for interval-overlap join evidence, not dates, timestamps, scheduling, or inferred measurements.
---

# Interval overlap join audit

Use this when the user has two finite sets of numeric half-open intervals and explicit claims about their overlap join.

1. Confirm that all supplied coordinates share the same unit and reference frame. Do not infer coordinates from dates or normalize timestamps. Do not convert floats to strings by guessing precision.
2. Use only explicitly authorized local inputs. Read the interface and limits in [schema](references/schema.md); adapt explicitly supplied data to that schema without inventing claims. Run `python3 scripts/audit.py INPUT.json` from the skill directory.
3. Interpret exit 0 as agreement with the supplied finite model, 1 as a contradiction, 2 as missing overlap claims requiring review, and 3 as invalid evidence. Report contradictions before missing pairs. Empty intervals are not supported.
4. Explain that the audit compares interval relations; it does not verify source measurements, physical properties, timestamps, or real-world completeness. No uploads, external communication, data edits, or automated repairs are authorized by this skill.
