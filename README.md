# ChingFan 清番

A scorebook for Hong Kong mahjong nights, built with Django.

A host starts a game night, adds four players and records each winning hand. The app shows who pays what and keeps the running totals. It is designed for older players who find busy apps hard to use: one question per screen, big buttons and picture tiles.

**Status:** in development.

## Run it on your computer

You need [uv](https://docs.astral.sh/uv/).

1. Copy `.env.example`, name the copy `.env`, and put a long random value after `SECRET_KEY=`.
2. Run:

```
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

3. Open http://127.0.0.1:8000

## Security

- Passwords and keys live in `.env`, which is never committed.
- The live site is set to use HTTPS only, with secure cookies.
- Django stores passwords scrambled (hashed), never as plain text.

## Planning

- [User stories](docs/user-stories.md)
- [Phone wireframes](docs/wireframes/phone.png) and [desktop wireframes](docs/wireframes/desktop.png)
- [Database plan](docs/database-plan.png)

## Credits

Rebuilt from an earlier React version of ChingFan by Mogik Labs. The fan rules and wording carry over. The picture tiles, design and Django app are new.

AI tools were used for planning, design and code. A full account will be added here before release.
