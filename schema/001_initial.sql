-- Customer Enquiry Tracker: initial schema (SQLite)
-- Built from docs/data-model.md

CREATE TABLE customer (
    id INTEGER PRIMARY KEY,                              -- PRIMARY KEY: unique id, filled in automatically
    name TEXT NOT NULL                                   -- NOT NULL: a customer must have a name
        CHECK (length(trim(name)) > 0)                   -- CHECK: name cannot be empty or spaces only
        CHECK (length(name) <= 100),                     -- CHECK: name is at most 100 characters
    phone TEXT                                           -- optional, so NULL is allowed; NOT unique
        CHECK (phone IS NULL OR length(trim(phone)) > 0) -- CHECK: if given, must contain real text
        CHECK (phone IS NULL OR length(phone) <= 20),    -- CHECK: if given, at most 20 characters
    email TEXT                                           -- optional, so NULL is allowed; NOT unique
        CHECK (email IS NULL OR length(trim(email)) > 0) -- CHECK: if given, must contain real text
        CHECK (email IS NULL OR length(email) <= 254),   -- CHECK: if given, at most 254 characters
    CHECK (phone IS NOT NULL OR email IS NOT NULL)       -- CHECK: at least one of phone or email is required
);

CREATE TABLE enquiry (
    id INTEGER PRIMARY KEY,                              -- PRIMARY KEY: unique id, filled in automatically
    customer_id INTEGER NOT NULL                         -- NOT NULL: every enquiry must belong to a customer
        REFERENCES customer(id) ON DELETE RESTRICT,      -- FOREIGN KEY: must match a real customer; RESTRICT blocks deleting a customer who still has enquiries
    service_type TEXT      
                                  -- optional, so NULL is allowed
        CHECK (service_type IS NULL OR length(trim(service_type)) > 0) -- CHECK: if given, must contain real text
        CHECK (service_type IS NULL OR length(service_type) <= 100),   -- CHECK: if given, at most 100 characters
    description TEXT                                     -- optional, so NULL is allowed
        CHECK (description IS NULL OR length(trim(description)) > 0)   -- CHECK: if given, must contain real text
        CHECK (description IS NULL OR length(description) <= 2000),    -- CHECK: if given, at most 2,000 characters
    status TEXT NOT NULL DEFAULT 'New'                   -- NOT NULL: always has a status; DEFAULT: starts as New
        CHECK (status IN ('New', 'Contacted', 'Quoted', 'Won', 'Lost')), -- CHECK: only these five values allowed
    created_at TEXT NOT NULL                             -- NOT NULL: always has a creation time
        DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),  -- DEFAULT: filled in automatically, in UTC
    follow_up_date TEXT                                  -- optional, date only (YYYY-MM-DD)
    -- No database rule on follow_up_date: your data model says the Flask app checks it
);
