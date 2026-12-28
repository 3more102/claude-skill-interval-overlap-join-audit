Independent replay: python3 evidence/independent_oracle.py .
Uses 40 generated synthetic cases and 6 variants each (240 actual subprocess calls plus byte-identical repeat per call), checks independent structural/count or exact missing interval evidence and expected statuses. Native suite: python3 -m unittest discover -s tests -v. No live agent runtime or physical validation.
