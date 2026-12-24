---
name: maskcode-files
description: Use when the user asks to mask, redact, anonymize or pseudonymize a file, remove PII or secrets before AI reads it, or work on a customer list, log, config or contract without exposing names, emails, phone numbers or API keys. Masks the file locally with reversible placeholders, works on the masked copy, then restores the real values.
---

# MaskCode Files

Work on a sensitive text file without reading the real values. A local Python
script swaps them for placeholders such as `PG_EMAIL_1a2b3c4d_0001`. You work on
the masked copy, and the script puts the real values back at the end.

Needs Python 3.10+ and shell access. The script makes no network calls.
`SKILL_DIR` below is the folder that contains this file.

## Rules

1. Never open, print, search or diff the original file, a `.restored` file, or
   anything in `.maskcode/`. Whatever you read is sent to the model provider.
2. Never ask the user to type sensitive names or keys into the chat. They put
   them in `maskcode.policy.json` themselves, and you do not read that file.
3. If the user already pasted sensitive data into the chat, say that it has
   already been sent and that this skill cannot undo it.
4. Copy placeholders exactly. Do not shorten, translate, renumber or reformat them.
5. A placeholder belongs to the person in its row. Do not use a customer's phone or
   email as the user's own contact details.
6. Never say a file is fully anonymous or safe. Detection can miss things.

## Steps

Run everything from the user's project folder.

1. **Scan.** This prints labels and counts, never values.

   ```
   python3 SKILL_DIR/scripts/maskfile.py scan customers.csv
   ```

2. **Cover names.** Emails, phone numbers, UAE IDs, cards, IPv4 addresses, common API
   key formats and password-style fields are detected automatically. People,
   companies and street addresses are not. Before masking, ask the user which apply:
   - CSV or TSV: ask for the column names to hide, then add
     `--columns "name,company"` to both scan and mask.
   - Other text: ask them to fill in `maskcode.policy.json`. Give them the
     template from `references/policy.md`.

   Wait for the answer. Skip this only if the user has already told you.

3. **Mask.** Give related files in one command so the same value gets the same
   placeholder in all of them.

   ```
   python3 SKILL_DIR/scripts/maskfile.py mask customers.csv --columns "name,company"
   ```

4. **Work on `customers.masked.csv` only.** Write results to a new file. Keep the
   placeholders wherever a real value belongs.

   If you notice an unmasked name or secret, stop. Tell the user the type and line
   number without repeating it, then mask again with a wider policy and `--force`.

5. **Restore** the finished file.

   ```
   python3 SKILL_DIR/scripts/maskfile.py restore report.md
   ```

   This writes `report.restored.md`. Exit code 3 means some placeholders were
   changed: fix them in your output and run it again with `--force`.

6. **Offer cleanup.** `.maskcode/` holds the real values in plain text. When the
   user no longer needs to restore, offer to run `maskfile.py forget`.

## What to report

End with:

- Masked: labels and counts from the script
- Result: path of the restored file, for the user to open
- Not covered: anything the user chose not to mask, plus "Detection is best
  effort, so check the masked copy before sharing it."

See `examples/walkthrough.md` for a full run and `references/detection.md` for
exactly what is and is not detected.
