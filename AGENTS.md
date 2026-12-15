# Project rules for AI coding agents

This file tells any AI coding agent (Cursor, GitHub Copilot, Gemini CLI, Claude Code and others) how to work on this project. Read it before making changes, and follow it every time.

## About this project (the student fills this in)

- **What the app does, in one or two sentences:** The Customer Enquiry Tracker is a web application for sole traders and small service businesses, such as painters and handymen. It helps them record customer enquiries, organise contact details and track potential jobs so that enquiries are not forgotten.
- **The main things (entities) the app stores:** Two entities: `customer` and `enquiry`. A customer has a name (required, maximum 100 characters), a phone number and an email address (both optional, but at least one of the two must be given). An enquiry has a service type (optional), a description (optional), a status, a creation date and time (`created_at`, stored in UTC) and an optional follow-up date.
- **How they connect:** One customer can have many enquiries. Each enquiry belongs to exactly one customer. A customer can exist without any enquiries. Deleting a customer who still has enquiries is blocked (RESTRICT).
- **The full data model lives in:** `docs/data-model.md`. Treat it as the source of truth. If the code and that file disagree, stop and ask me.

### Known temporary difference: existing code and the new data model

- The existing application still uses the original single-table design, where customer details are stored inside each enquiry.
- The new design uses two separate tables, `customer` and `enquiry`. It is documented in `docs/data-model.md`.
- This is a known, temporary difference. It will be fixed in the planned database migration stage.
- Do not repeatedly stop and ask about this difference. The "stop and ask me" rule above does not apply to it.
- Do not start the migration, run `tools/migrate.py` or change `enquiries.db` until I ask.

### Decisions I have made (the student fills this in, and keeps it up to date)

| Decision | What I chose | Why |
|---|---|---|
| Deleting a customer that still has enquiries | RESTRICT | A customer cannot be deleted while enquiries are linked to them. This protects the customer's enquiry history and prevents accidental loss of records. |
| Phone number and email address | Neither is unique. Both are individually optional, but at least one must be provided. | Family members may share contact details, and a business owner may have only a phone number or only an email address. |
| Created date and time | Store `created_at` as a date and time in UTC, and display it to the business owner in their local time. | UTC provides consistent timestamp storage, while local display makes the information meaningful to the business owner. |
| Follow-up date | A follow-up date must not be earlier than the business's local calendar date on which the enquiry was created. | This prevents a business owner from accidentally scheduling a follow-up in the past. |
| Business time zone | In the initial version, a configurable application setting, with Ireland as the initial default. In the future, when the application supports multiple businesses in one hosted system, a separate time-zone setting can be introduced for each business. No business or settings table is added now. | Keeps the first version simple, while letting businesses in other countries use their own time zone. |

## Technology

- Python with **Flask** for the web app, **SQLite** for the database. Use SQLite syntax, never MySQL or PostgreSQL syntax (for example `AUTOINCREMENT`, never `AUTO_INCREMENT`).
- Use only Python's built-in `sqlite3` module. Do not add an ORM (such as SQLAlchemy) unless I ask for one.
- Keep things simple enough that a beginner can read them.

## Database rules

1. **The schema lives in numbered migration files:** `schema/001_initial.sql`, `schema/002_description.sql` and so on. They are applied in order with `python tools/migrate.py enquiries.db`.
2. **Never edit a migration that has already been applied.** To change the database, add a new numbered file. Never "fix" things by deleting the database.
3. **Every database connection must run `PRAGMA foreign_keys = ON`.** Put this in one function, `get_connection()` in `db.py`, and make every part of the app use that function. SQLite ignores foreign keys without it.
4. **Only parameterised queries.** Values always go in through `?` placeholders, for example `conn.execute("SELECT * FROM loan WHERE id = ?", (loan_id,))`. Never build SQL with f-strings, `.format()`, `%` or `+`.
5. **Constraints belong in the database:** `NOT NULL` for required fields, `UNIQUE` for things that must never repeat, `CHECK` for allowed values and limits, `FOREIGN KEY` for every relationship.

   **One exception: the follow-up date rule.** This rule is enforced in the Flask application only, not in the database. The follow-up date must not be earlier than the business's local calendar date on which the enquiry was created. The business's configured time zone determines its local date. In the initial version the time zone is a configurable application setting, with Ireland as the initial default. The design must allow businesses in other countries to use their own local time zones. `created_at` must continue to be stored in UTC. The application must show a friendly validation message when the follow-up date is too early. The test for this rule checks that the Flask application rejects a follow-up date that is too early.
6. **Never choose an `ON DELETE` behaviour by yourself.** Whether deleting a parent row blocks (`RESTRICT`), deletes its children (`CASCADE`) or empties the link (`SET NULL`) is a business decision. Ask me, then record my answer and the reason in `docs/data-model.md`.
7. **The database is the app's memory.** Do not store app data in Python lists, dictionaries or global variables. Data must still be there after the app is stopped and started again.
8. Database files (`*.db`) are never committed to Git. Make sure `.gitignore` contains `*.db`.

## Web app rules

- If something is asked for that does not exist (for example `/loans/999`), return a **404 Not Found** page, never a crash (500).
- If the database rejects data (a constraint fails), show the user a friendly message and keep them on the form. Do not show a Python error page.
- **No secrets in code.** Passwords, API keys and secret keys come from environment variables (for example `os.environ["SECRET_KEY"]`), never typed into a `.py` file.

## Tests

- Write tests with Python's built-in `unittest` (they must also run under `pytest`).
- For every constraint, write a test that tries to put **bad data** in and checks it is **rejected**: a duplicate, a value the CHECK rule forbids, a missing required field, a row pointing at something that does not exist, and the delete rule in action.
- Write one test that proves data survives closing and reopening the database file.
- Tests must use a temporary database, never the real `enquiries.db`.

## How to work with me

- Change only what I asked for. Do not rewrite files I did not mention.
- Explain what you did in plain English. I am not a professional developer.
- **At the end of every reply, list any decision you made that I did not specify** (names, types, limits, delete behaviour, libraries, anything). Use the heading "Decisions I made that you did not specify". If there were none, say so.
