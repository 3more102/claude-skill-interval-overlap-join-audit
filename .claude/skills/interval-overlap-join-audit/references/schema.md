# Strict input schema

Single UTF-8 JSON document with exactly three keys: `left`, `right`, `claims`.

Each side contains zero to 500 records with exactly `id`, `start`, `end`. IDs match ASCII `[A-Za-z0-9_.:-]{1,80}`, unique per side; the same ID on different sides is legal. Each claim contains exactly `left_id`, `right_id`, `start`, `end`.

Coordinates must be JSON integers or strings matching `-?(0|[1-9][0-9]{0,17})(\.[0-9]{1,9})?`. Integer magnitude has at most 18 digits; decimal strings allow at most nine fractional digits. Boolean, JSON floats/exponents, NaN/Infinity, duplicate keys, extra fields, invalid UTF-8, and empty/reversed spans are invalid. Signed zero is numerically zero. No time or unit conversion is performed.

Half-open intervals [start,end) overlap iff max(starts) < min(ends). The expected overlap span is exactly [max(starts),min(ends)). Touching endpoints do not overlap. Every valid left/right pair is assessed; at most 20,000 claims or expected overlaps are supported. Missing claims are listed with canonical exact decimal coordinates. Contradictory claims (duplicate pair, unknown ID, disjoint/touching pair, wrong span) take precedence over missing claims; structurally malformed input is INVALID. `matched_count` counts distinct claims with correct spans even if another claim contradicts the pair. A wrong span for an existing pair is a contradiction rather than an absent claim. Arrays may be empty.

Only stable regular POSIX files up to 2,000,000 bytes are allowed; final-component symlinks, special files, and observed changes during read are rejected. Parent directories must belong to the explicitly admitted local scope; no directory sandbox or cryptographic protection against concurrent mutation is claimed.

CLI exits 0 PASS, 1 FAIL, 2 REVIEW, 3 INVALID. Single deterministic JSON result on stdout. PASS means agreement within this submitted finite data set, not a real-world guarantee.
