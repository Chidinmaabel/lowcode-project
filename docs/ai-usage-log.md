# AI-usage log: Customer Enquiry Tracker

This log is a graded part of CA2. It feeds the AI Fluency declaration (Delegation, Description, Discernment, Diligence). Add an entry every time AI does something meaningful for your project, including the times it got things wrong. Paste prompts **exactly** as you typed them.

## Tools I used

| Tool | Version or plan | What I used it for |
|---|---|---|
| [e.g. Cursor / Claude Code / GitHub Copilot / Gemini / ChatGPT] | [free / paid / version] | [schema, data layer, tests ...] |

## Log entries

Copy the block below for each entry.

---

### Entry 1: Interview and design the data model

- **Date:** 2026-12-01 
- **Tool:** Claude (browser)
- **Task (why I used AI here):** To help me think through the information my Customer Enquiry Tracker needed to store and make decisions about customers, enquiries, fields, relationships and deletion rules before creating the database.

- **Prompt (verbatim):**

```text
You are helping me design the data model for my app. I am not a professional developer.
Read AGENTS.md first.

My app: A Customer Enquiry Tracker for sole traders and small service businesses, such as painters and handymen. It helps them record customer enquiries, organise contact details and track potential jobs so that enquiries are not forgotten.

My paper sketch has these things in it: Enquiry, customer name, phone number, email address, service type, description and status.

Interview me about my data. Rules:
- Ask ONE question at a time and wait for my answer.
- Use plain English, no jargon. If you must use a database word, explain it in brackets.
- Ask about: what each thing is, which details are required, what must never be duplicated, which values are only allowed from a fixed list or within limits, how the things connect, and what should happen to connected records when something is deleted.
- Do NOT write any code, SQL or schema.
- Do NOT decide anything for me. If I am unsure, give me the options and what each means.
- Stop after about 10 questions.

When the interview is finished, draft docs/data-model.md using the template already in that file. Fill in the tables, the relationships, the delete rule section (with MY reason in my words) and a Mermaid erDiagram. Mark anything you guessed with "(GUESS: please check)".
Then list any decision you made that I did not specify.
```

- **What it produced:** A completed `docs/data-model.md` describing the Customer and Enquiry records, their fields, validation rules, relationship, deletion rule and data-model diagram.
- **Decision:** Accepted after review and corrections.
- **Why:** I answered Claude's questions and brought the responses back for discussion before confirming the decisions. I wanted to understand and approve the data model rather than let AI decide for me.
- **What I checked:** Reviewed the questions and decisions, checked the completed data-model document, corrected assumptions and confirmed the deletion rule as RESTRICT.
- **Decisions the AI made that I did not specify:** Claude identified additional design details and assumptions, which were reviewed and documented separately in Entry 3 and my 32-decision review.
- **Commit:** Add data model (written before generating the schema)


- 

---
### Entry 2: Generate the initial database schema

- **Date:** Please enter the date you used Prompt 02.
- **Tool:** Claude (browser)
- **Task (why I used AI here):** To translate my approved Customer Enquiry Tracker data model into a SQLite database schema without changing my agreed design.

- **Prompt (verbatim):**

```text
Read docs/data-model.md and AGENTS.md.

Create ONE file, schema/001_initial.sql, that builds exactly the tables, fields and rules in
docs/data-model.md, using SQLite syntax.
- Do not change any other file.
- Do not add tables or fields I did not list.
- Use the delete rule I wrote in docs/data-model.md. If it is missing, STOP and ask me.
- Store dates as TEXT in YYYY-MM-DD form.
- Put a short comment on each line that has a rule (NOT NULL, UNIQUE, CHECK, REFERENCES).

After the file, explain each constraint in one line of plain English.
Then list any decision you made that I did not specify.
```

- **What it produced:** Created `schema/001_initial.sql` containing the SQLite schema for the `customer` and `enquiry` tables, including the agreed fields, constraints and foreign-key deletion rule.
- **Decision:** Modified after reviewing Claude's output.
- **Why:** I checked the generated SQL against my approved data model. I retained the agreed `ON DELETE RESTRICT` rule and did not add unnecessary `AUTOINCREMENT` to the primary keys.
- **What I checked:** Reviewed the SQL field by field against `docs/data-model.md`, applied the migration to `session5_test.db`, ran database health checks and tested invalid data and foreign-key protection.
- **Decisions the AI made that I did not specify:** The initial schema included implementation choices such as `AUTOINCREMENT`. I reviewed these and kept the design consistent with my data model.
- **Commit:** Complete Session 5 data model and database integration.



### Entry 3: Review of Claude's independent decisions

| # | Decision | What you chose | What else you could have chosen | Why you chose it | Risk if it is wrong |
|---|---|---|---|---|---|
| 1 | **Schema:** `AUTOINCREMENT` on the ids | I added it at first. After you objected it became plain `INTEGER PRIMARY KEY`. | Plain primary key (your data model) | I wanted ids never to be reused | Fixed now. With the plain key, an id can be reused after the newest row is deleted. |
| 2 | **Schema:** how "spaces only" is checked | `length(trim(x)) > 0` | A longer `trim` that also strips tabs and new lines | The simplest form a beginner can read | Text made only of tabs or new lines passes the database check. The app's `strip()` catches it first. |
| 3 | **Schema:** lengths and capital letters | Lengths count characters, and status values are case-sensitive (`'New'`, not `'new'`) | Count bytes; ignore case with `COLLATE NOCASE` | These are SQLite's defaults | A hand-typed `'new'` is rejected. |
| 4 | **Schema:** `created_at` | `DEFAULT (strftime('%Y-%m-%d %H:%M:%S','now'))`, which is UTC, with no format check | Add a `CHECK` on the format | Your model says automatic and UTC, and you listed no format rule | A badly formatted value could be inserted by hand. |
| 5 | **Schema:** date format | I followed your data model (`created_at` has date and time) over Prompt 02's wording ("YYYY-MM-DD") | Follow the prompt literally | `AGENTS.md` calls the data model the source of truth | A tutor expecting date-only for every column would see a mismatch. |
| 6 | **Schema:** extras left out | No indexes, no `IF NOT EXISTS`, no `PRAGMA` in the file. `customer` is created first. | Add an index on `customer_id`; add `IF NOT EXISTS` | You listed none of them, and your rules put the `PRAGMA` in `db.py` | Slower lookups on very large data. Re-running the file errors, which also stops a double-apply. |
| 7 | **Practice SQL:** sample inserts | Explicit `id` 1, made-up data, follow-up date 2026-12-18, a spaces-only name for the CHECK test, plus a `PRAGMA foreign_keys = ON;` line | Other values and other CHECKs | A clean, repeatable test | Skipping the `PRAGMA` makes the foreign-key test behave differently. |
| 8 | **db.py:** database path | `DATABASE_PATH`, default `app.db`, relative to the folder Flask runs from | An absolute path next to `app.py`, as your old code did | Prompt 03 gave the variable and default, and I chose to leave the path relative | Running from another folder creates a second, empty `app.db` and gives "no such table". |
| 9 | **db.py:** structure | Kept `get_db()` as a per-request wrapper over `get_connection()`. Removed the `init-db` command, the `click` import and the use of `schema.sql`. | Drop `get_db()` and change every caller; keep `init-db` | Fewer edits in `app.py`, and `tools/migrate.py` now builds the tables | `flask init-db` no longer exists, and a forgotten migration gives errors. |
| 10 | **db.py:** function names and return values | `add_...` names. `get_...` returns `None` if not found. `update_...` and `delete_...` return `True` or `False`. | `create_...` names; raise exceptions; return ids | `create_enquiry` is already your route name | Names differ from the prompt's wording, and callers must check the `True`/`False`. |
| 11 | **db.py:** commits | The database functions never commit. The routes call `db.commit()`. | Commit inside each function | It lets a customer and its enquiry save together | A future route that forgets `db.commit()` silently saves nothing. |
| 12 | **db.py:** functions nothing uses yet | Wrote get, list, update and delete for customers, plus update and delete for enquiries | Write only what the routes need | Prompt 03 asked for all five operations | Code the app doesn't exercise. The tests cover only the `get_` functions and `None`. |
| 13 | **db.py:** inserting an enquiry | `add_enquiry` leaves out `status` and `created_at`, so the database defaults apply | Pass them in explicitly | The defaults are in your schema | There is no way to set a status at creation. |
| 14 | **db.py:** read queries | A `JOIN` using `enquiry.*` plus aliases `customer_name`, `phone`, `email`, ordered newest first | Rename the fields in the templates; two separate queries | It keeps `index.html` unchanged | A future enquiry column named `phone` or `email` would clash with the aliases. |
| 15 | **db.py/app.py:** error handling | Only `sqlite3.IntegrityError` is caught. It rolls back, shows a friendly form message and returns 400. | Catch all `sqlite3` errors | Prompt 03 named only `IntegrityError` | A missing table or locked file shows Flask's error page. |
| 16 | **app.py:** validation rules | Limits kept as constants matching the schema. At least one of phone or email is needed. Empty boxes are saved as NULL. No email-format check. | Check the email format; different wording | It mirrors the schema and adds nothing you didn't list | The app and schema limits could drift apart if one changes later. |
| 17 | **app.py:** blank optional text | A service type or description of only spaces is treated as empty and saved as NULL | Reject it with an error message | It is friendlier | The app silently changes what the user typed, but only blanks. |
| 18 | **app.py:** follow-up date | Only "is a real date" is checked. It is always saved as `YYYY-MM-DD`, and a comment marks the outstanding rule. | Enforce the rule, with `tzdata` | You chose to defer the rule. Saving as `YYYY-MM-DD` was my addition. | The rule isn't enforced, and the `AGENTS.md` test for it can't pass yet. |
| 19 | **app.py:** saving | A new customer and its enquiry are saved in one transaction. On failure the app rolls back and returns 400 with a message. | Two separate commits | It means both rows are saved or neither is | Duplicate customers pile up (your decision for now). |
| 20 | **app.py:** status route and 404 | The status route now checks the enquiry exists using `get_enquiry`. It keeps Flask's default 404 page. | A lighter id-only query; a custom 404 page | It keeps one set of queries | A slightly heavier query, and a plain 404 page. |
| 21 | **app.py:** things I left alone | CSRF code, the secret-key fallback, routes, and `index.html` are untouched | Tidy them | Your rule: change only what was asked | None from the code itself. |
| 22 | **Templates:** `enquiry_form.html` | Added `maxlength` limits. Labels are "Phone" and "Email" with a line saying "phone, email, or both". Extra error lines for service type, description and a form-level message. | Keep "(required)"; no `maxlength` | It matches the new rules | Browsers may count some characters differently from Python. The Flask check decides. |
| 23 | **Templates:** `enquiry_detail.html` | Empty phone and email show as blank (`or ''`) | Show a dash | It matches how the other cells already work | A blank cell gives no hint it is empty. |
| 24 | **Templates:** `created_at` display | Left as stored (UTC) with no label | Label it "UTC" | You deferred local-time display | In summer the owner sees times an hour off, with nothing saying so. |
| 25 | **Templates:** location | I assumed they live in `enquiry_tracker/templates/` | Another folder | Flask's usual layout | You might drop the files in the wrong folder. |
| 26 | **Tests:** extra file | Added `tests/__init__.py` | Skip it and use `-s tests` | Without it `unittest` doesn't find the tests in newer Python versions | An extra file you didn't ask for. |
| 27 | **Tests:** finding your folders | They look for `schema/` and `db.py` next to `tests/`, inside `enquiry_tracker/`, or one level up | A fixed path | I don't know exactly where your folders are | A very different layout gives a "could not find" error. |
| 28 | **Tests:** building the database | They run each `.sql` file in `schema/` with `executescript`, not through `tools/migrate.py` | Call `migrate.py` | The prompt said to run the files in number order, and I haven't seen `migrate.py` | Passing tests don't prove that `migrate.py` works on your schema. |
| 29 | **Tests:** how bad data is tested | Plain SQL inserts, several bad values inside one test, error text matched loosely, and an extra "delete works after the enquiry is gone" check | One test per bad value; call the app's functions | Clear, and it fails for the right reason | The error wording could differ across SQLite versions. |
| 30 | **Tests:** "duplicate" test | Repeated a primary key, because there is no `UNIQUE` column | Add a `UNIQUE` column | Your schema has none, and phone and email are deliberately not unique | None, but note it in your log. |
| 31 | **Other:** `.gitignore` | I didn't look at it or change it | Check for `*.db` | It wasn't in scope | If `*.db` is missing, `git add .` could commit `app.db` with customer data. |
| 32 | **Other:** `docs/data-model.md` | I didn't edit it. I suggested a line for "Still to decide" instead. | Edit it | You said not to change unrelated files | The doc stays out of date until you add the line. |

### My review and decisions

| Row | My decision | My reason |
|---|---|---|
| 1 | Keep | Plain INTEGER PRIMARY KEY matches my agreed data model. |
| 2 | Keep | The application uses strip() to reject names containing only spaces. |
| 3 | Keep | The field length limits and exact status values match my data model. |
| 4 | Keep | The automatic UTC creation timestamp matches my data model. |
| 5 | Keep | created_at stores date and time, while follow_up_date stores a date only. |
| 6 | Keep | The agreed design did not require extra indexes or IF NOT EXISTS. Foreign keys are enabled in db.py. |
| 7 | Keep | Made-up sample records allow repeatable testing without using real customer information. |
| 8 | Keep | The relative database path is convenient, but the application must be run from the correct folder. |
| 9 | Keep | Database creation is handled by tools/migrate.py rather than the old Flask init-db command. |
| 10 | Keep | The function names and return values make database operations easier to understand and use. |
| 11 | Keep | Committing related changes in the route helps save them together. |
| 12 | Keep | The extra functions may support future features, although not all are currently used. |
| 13 | Keep | The database supplies the default New status and creation timestamp automatically. |
| 14 | Keep | JOIN retrieves customer and enquiry information together, making it easier to display. |
| 15 | Keep | Integrity errors are handled with rollback and a friendly error message. Other database errors need safe handling too. |
| 16 | Keep | The application validation matches the agreed field limits and customer contact requirements. |
| 17 | Keep | Treating spaces-only optional fields as NULL prevents meaningless data from being stored. |
| 18 | Keep | Real dates are checked and stored in YYYY-MM-DD format. The local-date restriction remains outstanding. |
| 19 | Keep | Saving the customer and enquiry together prevents partially saved records. Duplicate customers are an accepted limitation for now. |
| 20 | Keep | Checking that an enquiry exists before displaying it prevents access to missing records. |
| 21 | Keep | Existing CSRF protection, secret-key handling and unrelated routes were preserved. |
| 22 | Keep | The form improvements make field limits and customer contact requirements clearer. |
| 23 | Keep | Blank phone and email values are consistent with the optional fields in the data model. |
| 24 | Keep | UTC storage matches the agreed decision. Local-time display remains a future improvement. |
| 25 | Keep | The template location matches the Flask project folder structure. |
| 26 | Keep | The __init__.py file helps Python discover tests using unittest. |
| 27 | Keep | Flexible folder detection helps tests locate the schema and database helper. |
| 28 | Keep | Temporary databases protect real data, but the migration script still needs separate testing. |
| 29 | Keep | Testing invalid data confirms that database rules reject information that should not be accepted. |
| 30 | Keep | The test checks that duplicate primary keys are rejected without making phone or email unique. |
| 31 | Keep | Database files should be excluded from Git to protect customer data. I still need to verify .gitignore. |
| 32 | Keep | Leaving the data-model document unchanged respected the task scope, but the outstanding follow-up date rule must be documented. |