Account storage
===============

Accounts are now read from and saved to account.json (a JSON array).
The file is created automatically when a new account is saved. It is included
as an empty array initially. Keep it private because it contains credentials.

Example structure:
[
  {
    "uid": "YOUR_UID",
    "pass": "YOUR_PASSWORD",
    "name": "",
    "region": "IND",
    "open_id": "",
    "access_token": "",
    "jwt": "",
    "ingame_id": 0,
    "game_url": "",
    "platform": 4
  }
]

