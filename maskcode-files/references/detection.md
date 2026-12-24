# What gets detected

| Label | Detected |
|---|---|
| EMAIL | Email addresses |
| PHONE | International numbers starting with + or 00, and UAE local numbers |
| UAE_ID | Emirates ID numbers (784-...) |
| CREDIT_CARD | 13 to 19 digit numbers that pass the Luhn check |
| IPV4 | IPv4 addresses, except loopback |
| SECRET | AWS, OpenAI, Anthropic, Stripe, GitHub, Slack and Google key formats, JWTs, Bearer and Basic credentials, passwords inside URLs, and values of fields named password, token, api_key, secret and similar |
| PRIVATE_KEY | PEM private key blocks |

# What is missed unless you add it

- Names of people, companies and projects
- Street addresses, dates of birth, job titles
- Local phone formats outside the UAE
- National IDs other than Emirates ID
- Keys in unusual formats that are not next to a field name like `api_key`
- Parts of a masked value: masking "Alice Smith" does not mask "Alice" alone
- Clues in the text itself, such as "the only dentist in Hatta"
- File names

# File limits

UTF-8 text up to 2 MB: csv, tsv, txt, md, json, yaml, env, log and source code.
Files with thousands of rows can take up to a minute.
Export PDF, Word and Excel files to text or CSV first.

A masked JSON file may stop being valid JSON when a number was replaced. It is
valid again after restoring.
