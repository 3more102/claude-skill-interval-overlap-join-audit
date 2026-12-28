# Interval overlap join audit — Claude Code skill

A standard-library Python 3.9+ offline verifier for claims about exact numeric half-open interval intersections. It reports omissions separately from contradictions, checks strict schema and stable regular-file admission, and never modifies evidence.

```sh
git clone https://github.com/3more102/claude-skill-interval-overlap-join-audit.git
cd claude-skill-interval-overlap-join-audit
python3 .claude/skills/interval-overlap-join-audit/scripts/audit.py examples/pass.json
python3 .claude/skills/interval-overlap-join-audit/scripts/audit.py examples/review.json
python3 .claude/skills/interval-overlap-join-audit/scripts/audit.py examples/fail.json
python3 -m unittest discover -s tests -v
```

POSIX required. Review the skill instructions, code and schema before installation. From an authorized checkout, copy into a new, unoccupied project skill path (run in repository containing this skill and replace TARGET_PROJECT with your own authorized project):

```sh
dest="TARGET_PROJECT/.claude/skills/interval-overlap-join-audit"
test ! -e "$dest" && test ! -L "$dest" && mkdir -p "$(dirname "$dest")" && mkdir "$dest" && cp -r .claude/skills/interval-overlap-join-audit/SKILL.md .claude/skills/interval-overlap-join-audit/scripts .claude/skills/interval-overlap-join-audit/references "$dest/"
```

Do not overwrite an existing skill. Open Claude Code in the chosen project and invoke `/interval-overlap-join-audit examples/pass.json` if available. Example data are entirely synthetic. Native Claude Code invocation is not required for the CLI and has not been tested. No date arithmetic, timestamp normalization, unit conversion, source authenticity, or external completeness is inferred. See [schema](.claude/skills/interval-overlap-join-audit/references/schema.md).

Official Claude Code skill documentation: https://code.claude.com/docs/en/skills.
