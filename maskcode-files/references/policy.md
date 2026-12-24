# maskcode.policy.json

The user creates this in the project folder and edits it in their own editor, so
the names never pass through the chat. Template:

```json
{
  "literals": [
    {"value": "FULL NAME HERE", "label": "PERSON", "ignore_case": true},
    {"value": "COMPANY HERE", "label": "ORG", "ignore_case": true}
  ],
  "patterns": [
    {"regex": "INV-[0-9]{6}", "label": "INVOICE"}
  ]
}
```

- `literals` match exact text. `ignore_case` also catches other capitalisation.
- `patterns` are Python regular expressions for IDs with a fixed shape.
- Labels are uppercase letters, digits and underscores, up to 24 characters.
- Add the first name, last name and full name as separate entries if all are used.
- Keep this file out of git. It lists exactly what you want to hide.
