# Data model: Customer Enquiry Tracker

> Written before any schema is generated, and committed first.
> The decisions in this file were confirmed by me on 2026-12-01 and 2026-12-02, except anything listed under "Still to decide" or marked "(GUESS: please check)". Those items are not decided yet.

## The app in one sentence

"A Customer Enquiry Tracker for sole traders and small service businesses, such as painters and handymen, to record customer details, manage enquiries and track potential jobs so that enquiries are not forgotten."

## Entities (the things the app stores)

| Entity | One row means... |
|---|---|
| customer | one person the business owner has had contact with |
| enquiry | one request from a customer about a possible job |

Table names are `customer` and `enquiry` (singular, lowercase).

## Fields

### customer

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| id | INTEGER | yes | PRIMARY KEY | 1 |
| name | TEXT | yes | NOT NULL; must contain real text (not empty, not spaces only); CHECK maximum 100 characters | Sam Murphy |
| phone | TEXT | no | Optional. If given, must contain real text; CHECK maximum 20 characters. NOT unique (family members may share a number) | 087 123 4567 |
| email | TEXT | no | Optional. If given, must contain real text; CHECK maximum 254 characters. NOT unique (family members may share an address) | sam@example.com |

Rule across the whole row: a customer must have **at least one of phone or email** (CHECK). Name is always required.

### enquiry

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| id | INTEGER | yes | PRIMARY KEY | 1 |
| customer_id | INTEGER | yes | NOT NULL; FOREIGN KEY to customer(id), delete rule RESTRICT | 1 |
| service_type | TEXT | no | Optional. If given, must contain real text; CHECK maximum 100 characters | Interior painting |
| description | TEXT | no | Optional. If given, must contain real text (not spaces only); CHECK maximum 2,000 characters | Paint one bedroom, walls and ceiling |
| status | TEXT | yes | NOT NULL; CHECK must be one of: New, Contacted, Quoted, Won, Lost; DEFAULT New | New |
| created_at | TEXT | yes | NOT NULL; stores **both date and time** in the form `YYYY-MM-DD HH:MM:SS`; filled in automatically, never typed by the owner. **Stored in UTC.** It is converted to the business's local time only when it is displayed to the business owner | 2026-11-27 14:30:05 (UTC) |
| follow_up_date | TEXT | no | Optional. **Date only**, in the form `YYYY-MM-DD` (no time). Rule: it must not be earlier than the business's local calendar date on which the enquiry was created. The business's configured time zone determines its local date (see "Time zone setting" below), and businesses in other countries must be able to use their own local time zones. **This rule is enforced in the Flask application only, not in the database**, and the application shows a friendly validation message. It is an exception to the general rule that constraints belong in the database. A follow-up on the same day is allowed | 2026-12-04 |

Tip: SQLite has no date type. Dates and times are stored as TEXT in the forms shown above so they sort and compare correctly.

Time zone note: the business's local date can differ from the UTC date. Example for Ireland (the initial default time zone): Irish local time is the same as UTC in winter and one hour ahead of UTC in summer. `2026-07-01 23:30:00` UTC is shown to the owner as 2026-07-02 00:30:00 Irish time, so for the follow-up rule that enquiry was created on 2026-07-02. A business in another time zone would see its own local time and date.

Because `created_at` is stored in UTC, working out the local date needs a time zone conversion. The database cannot do this reliably by itself, so the Flask application does it (see the `follow_up_date` row).

Time zone setting: in the initial version, the business's time zone is a configurable application setting, with Ireland as the initial default. Businesses in other countries can use their own time zone by changing the setting. No business or settings table is added in this version. Future consideration: when the application supports multiple businesses in one hosted system, a separate time zone setting can be introduced for each business.

Column names: `name` is the customer's name and `created_at` is the enquiry's creation timestamp. The other columns (`customer_id`, `phone`, `email`, `service_type`, `description`, `status`, `follow_up_date`) use clear, consistent names.

## Relationships

- One customer has many enquiries. Each enquiry belongs to exactly one customer.
- A customer can exist without having any enquiry.
- A separate Customers page is not part of this stage. It may be added later.

## The delete rule (my decision, with my reason)

If someone deletes a customer that still has enquiries:

- [x] **RESTRICT**: block the delete. The customer stays until their enquiries are dealt with.
- [ ] **CASCADE**: delete the enquiries too, silently.
- [ ] **SET NULL**: keep the enquiries but empty their link (the link column must then allow NULL).

**I chose:** RESTRICT

**Because:** I don't want a customer's enquiry history to be accidentally deleted. The business owner should deal with the customer's enquiries first before deleting the customer record. Every enquiry must remain linked to a customer.

## Diagram

GitHub draws this as a picture when you view the file.

```mermaid
erDiagram
    CUSTOMER ||--o{ ENQUIRY : "has"
    CUSTOMER {
        int id PK
        text name "required, max 100"
        text phone "optional, max 20"
        text email "optional, max 254"
    }
    ENQUIRY {
        int id PK
        int customer_id FK "required, RESTRICT on delete"
        text service_type "optional, max 100"
        text description "optional, max 2000"
        text status "New, Contacted, Quoted, Won, Lost"
        text created_at "automatic, UTC, YYYY-MM-DD HH:MM:SS"
        text follow_up_date "optional, YYYY-MM-DD, not before business local date of created_at (checked in the app)"
    }
```

Rule not shown in the diagram: each customer needs at least one of phone or email.

## Still to decide (for my review)

Nothing at present.

## What I changed after testing
During testing, I discovered that SQLite accepted an enquiry linked to a customer that did not exist because foreign-key enforcement was switched off. When I enabled foreign-key enforcement using `--fk`, SQLite rejected the invalid enquiry. I also confirmed that ON DELETE RESTRICT prevents deleting a customer who still has linked enquiries.

The database connection must enable foreign-key enforcement every time using PRAGMA foreign_keys = ON.
Fill this in as you go.

| Date | What I changed | Why (what testing showed me) |
|---|---|---|
| | 12 December 2026 | Enabled foreign-key enforcement on database connections using `PRAGMA foreign_keys = ON` | Test C showed that SQLite accepted an enquiry linked to a non-existent customer when foreign keys were off, but rejected it when enforcement was enabled. |
| 12 December 2026 | Tested `ON DELETE RESTRICT` | SQLite rejected deletion of a customer who still had a linked enquiry. | 
