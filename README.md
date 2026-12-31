# ChingFan 清番

A scorebook for Hong Kong mahjong nights, built with Django.

A host starts a game night, adds four players and records each winning hand. The app shows who pays what and keeps the running totals.

**Live site:** https://chingfan.vercel.app

![The table on a laptop](docs/screenshots/table-desktop.png)

## Contents

- [Who it is for](#who-it-is-for)
- [What it does](#what-it-does)
- [Design](#design)
- [Database](#database)
- [Planning](#planning)
- [Testing](#testing)
- [Run it on your computer](#run-it-on-your-computer)
- [Put it online](#put-it-online)
- [Security](#security)
- [Credits](#credits)

## Who it is for

Families and friends who play mahjong together and want the scoring done for them. It is designed first for older players who find busy apps hard to use.

## What it does

| Feature | Host | Player with an account | Logged out |
| --- | --- | --- | --- |
| Look through the hand guide | Yes | Yes | Yes |
| Start a game night, and become its host | Yes | Yes | No |
| See a night's table, scores and money | Yes | Only nights they are in | No |
| Edit or delete a night | Yes | No | No |
| Record, edit or delete a winning hand | Yes | No | No |
| Change the round or the dealer by hand | Yes | No | No |
| Fill in the money log | Yes | No | No |
| Link a player's account to their seat | Yes | No | No |

Roles belong to a night, not to a person. Someone can host one night and be a player at the next.

Also:

- Each host sets their own house rules: the prices for small, middle and big hands, self-draw and false wins. A night keeps the prices it started with.
- The dealer and the round move on by themselves after each hand.
- Every change shows a message, and every delete asks first.
- Anyone who opens a page they shouldn't is sent back with a message saying why.

![Four phone screens: the table, how someone won, who pays what, and the round and dealer page](docs/screenshots/phone.png)

![The hand guide on a laptop](docs/screenshots/guide-desktop.png)

## Design

**Wireframes:** [phone](docs/wireframes/phone.png) and [desktop](docs/wireframes/desktop.png). There is also a [clickable prototype](docs/prototype/index.html), made before the Django app.

**Reasons for the main choices**

- **One question per screen.** Recording a win is a short set of questions, each answered with one tap. Going back never loses an answer.
- **Big buttons and text.** Buttons are at least 44 pixels high and the text starts at 18 pixels on most pages.
- **Real tiles.** The photos are of a real Hong Kong set, so the screen matches what is on the table.
- **Cantonese and English together.** Both show at once, so nobody has to find a language setting.
- **Laid out like the table.** Each player sits on their own side, with the round in the middle.
- **Never colour alone.** Wins and losses also say Won, Lost, Gets or Pays.

**What changed from the wireframes**

- The bar of links along the bottom of each screen went. The table page has buttons to its other pages instead, and each page has a link back.
- Points became pounds, using prices each host can change.
- The money log, house rules and player accounts were added.
- Drawn tiles were replaced with photos.

## Database

```mermaid
erDiagram
    USER ||--o{ GAMENIGHT : hosts
    USER ||--o| HOUSERULES : sets
    USER |o--o{ PLAYER : "logs in as"
    GAMENIGHT ||--|{ PLAYER : seats
    GAMENIGHT ||--o{ HAND : records
    PLAYER ||--o{ HAND : wins
    PLAYER |o--o{ HAND : discards
    PLAYER ||--o{ HAND : deals

    GAMENIGHT {
        string title
        date date
        string round_wind
        int dealer_seat
        decimal prices "11 columns, copied from house rules"
    }
    HOUSERULES {
        decimal prices "the same 11 columns"
    }
    PLAYER {
        string name
        int seat "1 to 4"
        decimal start_money
        decimal top_up
        decimal end_money
    }
    HAND {
        string round_wind
        int fan
        boolean false_win
        json tiles
        json flowers
        json extras
    }
    TILE {
        string code "unique"
        string suit
        int number
        string name_en
        string name_zh
        string photo
    }
```

- All five tables besides `USER` were designed for this project. `USER` is Django's own.
- Scores are worked out from the hands, not stored. Correcting an old hand corrects every total.
- The database itself refuses two players in one seat, the same name twice in a night, and a winner who is also the discarder.
- `Tile` holds the 42 different tiles in a Hong Kong set. A migration fills it in.

The [first plan](docs/database-plan.png) is kept for comparison.

## Planning

The work was planned as [user stories](docs/user-stories.md) with acceptance criteria, labelled Must, Should or Could. Each one is a [GitHub issue](https://github.com/MOGIKLABS/chingfan/issues?q=is%3Aissue).

## Testing

### Automated tests

The tests are written in Python with Django's test tools. To run them:

```
uv run python manage.py test
```

| Group | What it checks | Tests |
| --- | --- | --- |
| Tables | The database refuses impossible seats, names and winners | 5 |
| Accounts | Register, log in, log out and wrong passwords | 5 |
| Nights | Create, edit, delete, form errors and who may do what | 10 |
| Money log | Totals, missing money and bad amounts | 8 |
| House rules | Prices are remembered, checked and kept per night | 7 |
| Hands | Every price level, false wins, dealer moves, edit and delete | 14 |
| Tiles | All 42 tiles load, each with its own photo | 5 |
| Player accounts | Linking, unlinking, wrong usernames and access | 6 |
| Round and dealer | Changing each by hand, and refusing nonsense | 4 |
| Hand guide | Works logged out, and every example is a possible hand | 2 |

Last run on 31 December 2026: all 66 passed.

### Browser tests

On 31 December 2026, a script used the app in Google Chrome the way people would, with a host, a player and a stranger logged in at the same time. It ran on a local copy of the app.

| Story | Test | Expected | Actual | Result |
| --- | --- | --- | --- | --- |
| 1 | Register with two different passwords | Refused with an error | "The two password fields didn't match." | Pass |
| 1 | Register properly | Logged in, with a welcome | "Welcome, host!" | Pass |
| 2 | Open the site while logged out | Sent to log in | Sent to log in | Pass |
| 2 | Log in with a wrong password | Refused with an error | Error shown | Pass |
| 2 | Log out | A message says so | "You are logged out." | Pass |
| 3 | Start a night with the same name twice | Refused with an error | "Ben is already at the table." | Pass |
| 3 | Start a night with a player missing | Refused with an error | Error beside the empty box | Pass |
| 3 | Start a night properly | Opens at the table | "New Year is ready." | Pass |
| 4 | Rename a night | Saved, with a message | "New Year 2027 is updated." | Pass |
| 4 | Delete a night | Asks first, then deletes | "New Year 2027 is deleted." | Pass |
| 5 | Open the table at 360 pixels wide | No sideways scrolling | None | Pass |
| 6 | Go back a step while recording a win | The answer is still marked | Still marked | Pass |
| 8 | Ben wins with 4 fan and Carol discarded | Ben +£1.30, Carol -£0.70 | Ben +£1.30, Carol -£0.70 | Pass |
| 9 | Correct that hand to 7 fan | Ben goes up to +£2.00 | +£2.00, "Hand updated." | Pass |
| 10 | Delete that hand | Asks first, then scores return to zero | £0.00, "Hand deleted." | Pass |
| 11 | Host links a username nobody has | Refused with an error | "Nobody has registered as nobody99." | Pass |
| 11 | Player opens a night they are in | Scores, but no host buttons | No host buttons | Pass |
| 11 | Player types in the edit, delete, accounts, round or new hand address | Sent back with a message | "Only the host can..." each time | Pass |
| 11 | Stranger types in the night's address | Sent back with a message | "You are not in that game night." | Pass |
| 12 | Money left is 50p short | A warning | "£0.50 is missing" | Pass |
| 13 | Give middle hands a lower fan than small ones | Refused with an error | "This must be more than 3 fan." | Pass |
| 13 | Change a price after a night has started | That night keeps its old price | Still £1.00 | Pass |
| 14 | Open the hand guide while logged out | All 15 hands show | 15 hands | Pass |
| 15 | Choose a new dealer and round | The table changes | "Dan is now dealer.", South round | Pass |

### Live site test

On 31 December 2026, the same kind of script used https://chingfan.vercel.app at phone size. It registered, started, renamed and deleted a night, recorded, corrected and deleted a hand, filled in the money log, saved the house rules, logged out and logged back in. Every step passed, the tile photos loaded, and the site gave no errors.

### Code and accessibility checks

| Check | Covered | Result |
| --- | --- | --- |
| Nu HTML Checker | 17 pages, as the browser receives them | No errors |
| Nu HTML Checker, CSS | `style.css` | No errors |
| pycodestyle (PEP 8) | All Python except the migrations Django writes | No errors |
| axe-core accessibility checks | 17 pages, at 360 and 1280 pixels wide | No problems found |

### Faults found and fixed

- An empty `DATABASE_URL` line in `.env` stopped the app starting on a laptop. An empty line now counts as no address.
- Some links were announced differently from the words on screen, which is awkward for people using voice control. The accessibility check found this on the home and table pages.

## Run it on your computer

You need [uv](https://docs.astral.sh/uv/) and [Git](https://git-scm.com).

1. Copy the project and go into its folder:

```
git clone https://github.com/MOGIKLABS/chingfan.git
cd chingfan
```

2. Copy `.env.example`, name the copy `.env`, and put a long random value after `SECRET_KEY=`.
3. Run:

```
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

4. Open http://127.0.0.1:8000

To see the tiles and tables in Django's admin panel, run `uv run python manage.py createsuperuser` once, then log in at http://127.0.0.1:8000/admin

## Put it online

The live site runs on [Vercel](https://vercel.com), with its Postgres database on [Neon](https://neon.com). Both are in Frankfurt.

1. In Neon, make a project in the Frankfurt region and copy its connection string.
2. In Vercel, choose Add New, then Project, and import this repo. Vercel recognises Django by itself.
3. Under Environment Variables, add two values for Production:

| Name | Value |
| --- | --- |
| `SECRET_KEY` | A long random value, different from the one on your laptop |
| `DATABASE_URL` | The Neon connection string |

4. Press Deploy. Vercel installs the packages and runs `migrate`, which makes the tables and loads the tiles.
5. Open the address Vercel gives you and register an account.

After that, every push to `main` updates the site. Leave `DEBUG` out of Vercel: it stays off unless it is set to `True`.

If the build stops with `KeyError: 'SECRET_KEY'`, step 3 was missed.

## Security

- Passwords and keys live in `.env` or in Vercel's settings, never in the code.
- `DEBUG` is off on the live site, and every page uses HTTPS with secure cookies.
- Django stores passwords scrambled (hashed), never as plain text.
- Each page checks who is asking. Hiding a button is never the only protection.

## Credits

Rebuilt from an earlier React version of ChingFan by Mogik Labs. The hand names, fan values and wording carry over. The Django app, design and tile photos are new.

Built with Django, WhiteNoise, dj-database-url, python-dotenv and Psycopg.

AI tools were used for planning, design, code and tests.
