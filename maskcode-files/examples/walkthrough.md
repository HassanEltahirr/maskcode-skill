# Walkthrough

All data in `customers.csv` is made up.

User: "Write a follow-up email to every customer who is late, but hide their details from the AI."

1. The agent scans. Only counts are printed:

   ```
   customers.csv: EMAIL 3, PHONE 3
   ```

2. It asks which columns to hide. The user answers "name and company".

3. It masks:

   ```
   $ python3 SKILL_DIR/scripts/maskfile.py mask customers.csv --columns "name,company"
   customers.masked.csv: COMPANY 3, EMAIL 3, NAME 3, PHONE 3
   ```

4. It reads the masked copy. The same person keeps the same placeholder:

   ```
   PG_NAME_1a2b3c4d_0004,PG_COMPANY_1a2b3c4d_0001,PG_EMAIL_...,PG_PHONE_...,Late on invoice 3
   ```

5. It writes `followup.md`:

   ```
   To: PG_EMAIL_1a2b3c4d_0005
   Hi PG_NAME_1a2b3c4d_0004, a reminder that invoice 3 is overdue.
   ```

6. It restores, without opening the result:

   ```
   $ python3 SKILL_DIR/scripts/maskfile.py restore followup.md
   followup.restored.md: 2 placeholders restored
   ```

The user opens `followup.restored.md` and sees Sara's real name and email.
