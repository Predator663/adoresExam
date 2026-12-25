# Multi-school settings, gender and the platform overview

## What changed
* **Gender (optional)** on every student: Female / Male / Other / not set. Used only for the school's own lists and the platform counts, never for permissions or exam rules.
  Set it in Staff > Students (edit), or add a `Gender` column to the upload (the downloaded template now has it; `F`, `M`, `girl`, `boy`, `kike`, `kiume` are understood).
  The students list API accepts `?gender=female|male|other|unset`.
* **Per-school regional settings** (Staff > Settings > Region and classes): time zone, phone country code, the word for a class level (Form / Grade / Year) and the highest level.
  * Every date and time on screen, the exam calendar and messages follow the school's time zone. Times staff type are read in that zone (before, they were always +03:00).
  * Parents' phone numbers like `0712 345 678` are read with the school's country code (255 stays exactly as before).
  * Class names and the "choose form" lists use the school's own word and range.
* The default school name is now "My School" (existing schools keep their name). Pronouns and Tanzania-only wording were removed from screens, the terms and the privacy page.
* **Schools overview** for the platform owner: `/controlroom/overview/` (menu: "Schools overview"). Platform address only.
  Schools on the platform, actively used (a student signed in or sat an exam in 30 days), quiet (<=90 days), inactive, never used, suspended; students in all schools; per school and in total by gender;
  teachers, classes, exams, sign-ins 7/30 days, last activity. Kept 5 minutes; **Refresh now** and **Download as spreadsheet** (CSV) are on the page. A broken school shows a red row and is left out of totals.

## Deploy
```
python manage.py migrate_schemas      # accounts 0006 (gender), core 0009 (regional settings) in every school
```
Then rebuild the frontend. Each existing school keeps Tanzania/Form 0-4 defaults until its admin changes them.
Test: `python manage.py test accounts.test_gender controlroom.test_overview guardians accounts.test_parent_upload`

## Notes
* Existing students have gender "not set" until the school fills it (upload the new template column, or edit one by one).
* Gender is personal data: mention it in the school's privacy notice if the school fills it.
* Swahili/other-language wording of the new Settings labels is English only for now.

## Multi-school audit fixes (second pass)
* **Push notifications**: the background thread that sends them started on the platform schema (no school), so pushes failed or looked in the wrong place. It now runs inside the school that sent it.
* **Scheduler**: `python manage.py run_scheduler` (the one-minute cron) now visits **every active school** itself, and `--loop N` works for all schools. Inside one school (`for_each_school run_scheduler`) it still works as before. Suspended schools are skipped.
* Neutral names in the old root `public/manifest.webmanifest` and `public/sw.js` (the app you install shows the school's own name from Settings).
* Checked and fine: cache keys include the school; uploaded files go to one folder per school; login tokens live in each school's own tables so a token from school A is useless in school B; CORS accepts every registered school address; scheduled commands (`release_check`, `announce_tournaments`) loop through schools.
* Remember: other daily jobs run as `for_each_school <command>` (`purge_locations`, `calibrate_difficulty`, `seed_question_bank`).
* If a school's web address also points at the API host itself, add its domain to `DJANGO_ALLOWED_HOSTS` (a leading dot allows a whole base domain, e.g. `.exams.example.com`).

## Third pass (deeper search)
* **Scheduler and for_each_school run on the school's own clock** (they have no web request, so before they used the platform default): streak days, reminders and "today" now follow each school's time zone.
* **Exam-window picker** ("now" and the calendar) and the **greeting hour** (Good morning/afternoon) used a fixed UTC+3; they now follow the school's time zone.
* **New schools** get a time zone and phone code from the country on their application (Tanzania, Kenya, Uganda, Rwanda, Burundi, Ethiopia, Zambia, Zimbabwe, Malawi, Mozambique, South Africa, Nigeria, Ghana). Other countries keep the defaults until the admin sets them.
* Left on purpose: developer/operator credit in `lib/site.ts`; the NECTA grade defaults (a school can edit its own scale in Settings > Subject grades).
* The loose folders `app/`, `components/` and `lib/` at the project root are partial older copies of `frontend/`. They were not changed; delete them if nothing uses them, so nobody edits the wrong copy.

## Fourth pass
* **Friendly screens for a wrong or suspended school address.** Before, the web app showed a blank page or a raw error. Now an address that is not a registered school says so (with a "Register a school" link; the sign-up page itself stays usable), and a suspended school says its access is paused and to contact the administrator.
* **Backing up or moving one school** (no code needed): `pg_dump -n <schema_name> -Fc -f school.dump $DATABASE_URL`, plus its folder `MEDIA_ROOT/<schema_name>/`. Restore into a fresh database with `pg_restore`.
* Switching a school off = untick *Active* on it in the platform admin (nothing is deleted). Schemas are never dropped automatically.

## Fifth pass
* **The installed app is named after the school.** The web app builds its install manifest at run time from the school's name, so "Add to home screen" shows e.g. "Kilimo Exams" instead of one name for every school. (The icon picture is still the shared one.)
* **School-data commands refuse to run on the platform schema** (`purge_locations`, `calibrate_difficulty`, `seed_question_bank`, `rotate_initial_passwords`, `seed_loadtest`, `exam_selftest`) and print the exact `for_each_school ...` line to use, instead of a database error.
* Known and harmless: the difficulty model scales a class level by 4 (a school with Grade 12 gets values above 1, which only makes the label estimate slightly less smooth).

## Proving the schools are separate
`schools/test_isolation.py` builds two real schools in PostgreSQL and checks: rows stay in their own school, the same username may exist in both, a login and its token work only in their own school, branding / unknown / suspended addresses answer correctly, and the overview counts each school on its own. It takes about a minute (it builds two schemas), so it only runs when asked:
```
RUN_TENANT_TESTS=1 python manage.py test schools.test_isolation
```
It needs PostgreSQL. Run it once on your computer before the first real second school goes live.

## Landing page (/welcome/)
A public, animated landing page for the platform: live exam demo in the hero, scroll-revealed feature cards, a step line that fills as you scroll, a diagram of one platform with many separate schools, "Register your school" and "Find my school" (type the school's address to go to its sign-in). It respects "reduce motion" (shows the finished state, nothing moves).
* Files: `frontend/app/welcome/{page.tsx,landing.ts,welcome.css}` (no new packages).
* On the platform's own address (not a school), opening `/` or `/login/` goes to `/welcome/` by itself. On a school's address nothing changes: students still see that school's sign-in.
* Set `NEXT_PUBLIC_SCHOOL_BASE_DOMAIN` (for example `exams.example.com`) at build time so people can type only the short name in "Find my school".
* The text claims only what the product does. Add real school names or numbers later in `landing.ts` (HTML string) when you have them.
