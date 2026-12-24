# maskcode-skill

An agent skill that masks a sensitive file locally, lets the agent work on the
masked copy, then restores the real values. Built on the redaction engine from
[MaskCode](https://github.com/HassanEltahirr/maskcode).

```
customers.csv  ->  customers.masked.csv  ->  agent writes followup.md  ->  followup.restored.md
(real, local)      (placeholders)            (placeholders)                (real, local)
```

## Install

Copy the skill folder into your agent's skills directory. For Claude Code:

```sh
git clone https://github.com/HassanEltahirr/maskcode-skill.git
mkdir -p ~/.claude/skills
cp -R maskcode-skill/maskcode-files ~/.claude/skills/
```

Then ask: "Mask customers.csv and draft follow-ups for everyone who is late."

You can also run the script yourself:

```sh
python3 maskcode-files/scripts/maskfile.py mask customers.csv --columns "name,company"
```

## What it does not do

- It does not mask what you type or paste into the chat. That reaches the model
  before any skill runs. Use [MaskCode](https://github.com/HassanEltahirr/maskcode) for that.
- It does not find names by itself. Use `--columns` for CSV files or a policy file.
- It does not lock the original file. The skill tells the agent not to open it.
- It does not guarantee anonymity. Detection is best effort. Check the masked
  copy before you rely on it.

Details: [what is detected](maskcode-files/references/detection.md),
[policy file](maskcode-files/references/policy.md),
[walkthrough](maskcode-files/examples/walkthrough.md).

## Develop

```sh
python3 -m unittest discover tests
./build.sh   # creates dist/maskcode-files.zip
```

`maskcode-files/scripts/redaction.py` is an unmodified copy of MaskCode's
`privacy_gateway/redaction.py` at commit `dc26b3c`.

MIT licensed.
