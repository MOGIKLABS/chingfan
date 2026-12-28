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

## The tiles

The `Tile` table holds the 42 different tiles in a Hong Kong set, photographed from a real one. `migrate` fills it in, and the photos are in `static/images/tiles`.

To see them, run `uv run python manage.py createsuperuser` once, then log in at http://127.0.0.1:8000/admin

## Put it online

The live site runs on [Vercel](https://vercel.com), with its database on [Neon](https://neon.com). Both are in Frankfurt.

1. In Neon, make a project in the Frankfurt region and copy its connection string.
2. In Vercel, import this repo.
3. Before deploying, add two environment variables: `DATABASE_URL`, which is the connection string, and `SECRET_KEY`, a long random value.

Vercel updates the site after every push to `main`, and brings the database up to date as it does. `DEBUG` stays off.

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
