# MaskCode Files

Lets an AI agent work on a sensitive text file through placeholders instead of
the real names, emails, phone numbers and keys.

Ask your agent: "Mask customers.csv, then write a summary of who is late."

- Runs on your machine with Python 3.10+. No installs, API keys or network calls.
- Real values stay in `.maskcode/` in your project, readable only by your user account.
- Best effort: names need a CSV column or a policy entry, and detection can miss things.
- It cannot protect text you paste into the chat. That has already been sent.
- The agent is told not to open the original file. That is an instruction, not a lock.

For masking every prompt automatically, see https://github.com/HassanEltahirr/maskcode
