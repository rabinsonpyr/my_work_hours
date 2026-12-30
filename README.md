# Work Hours Tracker

A small web app for recording daily work hours and seeing them as totals and charts. Hours are entered through a password-protected Streamlit page and stored in a cloud PostgreSQL database on Supabase.

**Live demo:** https://my-work-hours.streamlit.app/ (the demo asks for a password)_

![App screenshot](docs/screenshot.png)  <img width="1408" height="680" alt="December_Bar" src="https://github.com/user-attachments/assets/060119f7-febd-4d87-9b54-2711104e339f" />
 -->

## Features

- **Add hours** for any date. If the date already has an entry, it is updated and the app shows what changed.
- **Look up one day** to see the weekday and the hours worked.
- **Date range totals** chosen with a slider or exact From/To dates, with total hours, days worked, average per day worked and a bar chart of hours per day.
- **Download** the selected rows as a CSV file.
- **Password login** so only people who have the password can see or change the data.
- The weekday is calculated by the database, so it can never be wrong or out of sync with the date.

## Tech stack

| Part | Tool |
|---|---|
| App and UI | Streamlit |
| Database | Supabase (PostgreSQL) |
| Data access | SQL through SQLAlchemy and psycopg 3 |
| Data handling and charts | pandas, Altair |
| Hosting | Streamlit Community Cloud, deployed from GitHub |

## How it works

```mermaid
flowchart LR
    U[User in browser] --> S[Streamlit app]
    S -->|SQL queries| P[(Supabase PostgreSQL)]
    G[GitHub repository] -->|auto deploy| S
```

The app connects to Supabase through the session pooler. All reads and writes are plain SQL statements with bound parameters. Saving a day uses an upsert (`INSERT ... ON CONFLICT DO UPDATE`), so each date has exactly one row.

## Database

```sql
create table public.work_hours (
  work_date date primary key default current_date,
  hours     numeric(4,2) not null check (hours between 0 and 24),
  day       varchar(15) generated always as (
              case extract(isodow from work_date)
                when 1 then 'Monday'    when 2 then 'Tuesday'
                when 3 then 'Wednesday' when 4 then 'Thursday'
                when 5 then 'Friday'    when 6 then 'Saturday'
                else 'Sunday' end
            ) stored
);
```

The full setup script is in [`setup.sql`](setup.sql). Row Level Security is switched on with no public policies, so the table cannot be reached through Supabase's public API. Only the app, which connects server-side, can read and write it.

## Project structure

```
.
├── app.py             # Streamlit app
├── requirements.txt   # Python dependencies
├── setup.sql          # Table creation script for Supabase
└── .streamlit/
    └── secrets.toml.example   # Template for the secrets file
```

## Run it yourself

1. **Create a Supabase project** and run `setup.sql` in the SQL Editor.
2. **Get the connection details** from the Connect button in Supabase. Choose the **Session pooler** connection. You need the host, the username (like `postgres.yourprojectref`) and your database password.
3. **Create the secrets file.** Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in your values:

   ```toml
   APP_PASSWORD = "a-long-password-for-the-app"

   [connections.supabase]
   dialect  = "postgresql"
   driver   = "psycopg"
   host     = "aws-0-REGION.pooler.supabase.com"
   port     = 5432
   database = "postgres"
   username = "postgres.YOUR_PROJECT_REF"
   password = "YOUR_DATABASE_PASSWORD"
   ```

4. **Install and run:**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   streamlit run app.py
   ```

5. **Deploy (optional).** Push the repository to GitHub, create an app on [Streamlit Community Cloud](https://share.streamlit.io) and paste the contents of your `secrets.toml` into the app's **Secrets** settings.

## Security notes

- `secrets.toml` is listed in `.gitignore` and must never be committed. The real database password lives only in Streamlit's Secrets settings or in your local, untracked file.
- Access to the app is controlled by one shared password. It is simple and suitable for a small private tool, but it does not identify individual users.
- Everyone with the password can add and overwrite entries.

## What I learned

- Designing a small relational schema with generated columns and constraints.
- Connecting a hosted app to a cloud database through a connection pooler.
- Debugging deployment problems, such as database drivers and Streamlit secrets.
- Turning raw rows into a useful summary: totals, averages and a chart that follows the selected date range.

## Ideas for the future

- Separate logins for each user, using Supabase Auth.
- Edit and delete entries inside the app.
- Weekly and monthly summaries.
- Tracking several workplaces in the same app.

## Author

Rabinson, data scientist.
