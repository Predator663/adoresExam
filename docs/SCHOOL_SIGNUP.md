# School sign-up and approval

Schools register themselves; nothing is built until the platform owner approves.

```
School  -> /register-school/ (on the platform's web address)  -> application (status: Waiting)
Owner   -> Control room > School applications                  -> Approve / Ask a question / Reject
Approve -> the school is built in the background (about a minute) -> Active; the first login is e-mailed
School  -> /register-school/ > "Check my application" (reference + e-mail) shows where it stands
```

## One-time set-up
1. `python manage.py migrate_schemas` (adds the `schools_schoolapplication` table to the platform).
2. The sign-up page is part of the normal web build. Open it on the **platform's** web address: `https://<platform web address>/register-school/`
   (any address works, it never asks "which school"). Add that web address to **CORS_ORIGINS** on the API service, because it is not a school.
3. Optional environment variables on the API service:
   | Variable | What it does |
   |---|---|
   | `SCHOOL_BASE_DOMAIN` | e.g. `exams.example.com`: approved schools get `<name>.exams.example.com` by default. Needs a wildcard DNS record and a wildcard custom domain on the web host. Empty = you type each school's address when approving. |
   | `PLATFORM_NOTIFY_EMAIL` | who is e-mailed about each new application (comma separated) |
   | `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | an SMTP account. Without `EMAIL_HOST` nothing is sent and you give the first login to the school yourself ("Show the first login", shown once). |
4. Cron job (platform, **not** `for_each_school`), every 5 minutes: `python manage.py provision_schools`. It finishes any approval cut short by a restart.

## Approving
Open **Control room > School applications**. Tabs: Waiting, Asked for more, Setting up, Active, Failed, Rejected. Open an application, check the
address and data-area name (suggested from the school's name; the data-area name cannot be changed later), press **Approve and build the school**.
The school administrator is created with the user name `admin` and a random password, and must change it at the first sign-in.
If the address is the school's own (e.g. `exams.kilimo.ac.tz`), add it as a custom domain on the web host and point its DNS there (the dashboard reminds you).

## Protection against abuse
- 5 applications per internet address per hour, 60 status checks per hour.
- A hidden field that people never see: a robot that fills it gets a fake "received" and nothing is saved.
- One open application per e-mail address and per school name; addresses already used are refused.
- The status page needs the reference **and** the e-mail; a password is never shown on it.
- Reject, question, approval and "show first login" are all written to the control-room event log.
