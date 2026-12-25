# Testing everything on your own computer

You need three programs once: **Python 3.11+**, **Node.js (LTS)** and **PostgreSQL** (remember its password).

## 1. First time (about 5 minutes)
1. Open `local\env.bat` in Notepad and put your PostgreSQL password after `PGPASSWORD=`.
2. Double-click **`local\setup.bat`**. It makes the database, installs everything, builds the platform and three sample schools.
   It is safe to run again. (Mac/Linux: `bash local/setup.sh`.)
3. Double-click **`local\start.bat`**. Two black windows open (the API and the web app) and the browser opens the landing page.
   Close the two windows to stop. (Mac/Linux: `bash local/start.sh`.)

`local\reset.bat` deletes all local test data and builds it again. `local\test.bat` runs the automated tests, including two real schools side by side.

## 2. The addresses (every school is its own address)
Browsers open anything ending in `.localhost` on your own computer, so no setup is needed.

| What | Address | Login |
|---|---|---|
| Landing page (the platform) | http://localhost:3000/welcome/ | none |
| Register a school (public form) | http://localhost:3000/register-school/ | none |
| **Platform owner**: schools overview | http://localhost:8000/controlroom/overview/ | `owner` / `Owner#12345` (sign in first at http://localhost:8000/django-admin/login/) |
| Platform owner: applications | http://localhost:8000/controlroom/schools/ | same |
| School 1, **Kilimo** (Form 1 to 4, Tanzania, recently active) | http://kilimo.localhost:3000/login/ | admin `admin` / `Admin#12345`, teacher `teacher1` / `Teach#12345` |
| School 2, **Bahari** (Grade 7 to 12, Kenya, never used) | http://bahari.localhost:3000/login/ | same logins |
| School 3, **Mlima** (switched off) | http://mlima.localhost:3000/login/ | shows the "paused" screen |
| A student | the school's login page | username printed by setup (for example `amina1`); the password is the **index number** (for example `KIL001`) |

If a `*.localhost` address does not open on your computer, add these lines to `C:\Windows\System32\drivers\etc\hosts` (as administrator):
`127.0.0.1 kilimo.localhost bahari.localhost mlima.localhost`

## 3. What to try (a 20-minute tour)
1. **Landing page** http://localhost:3000/welcome/: watch the demo answer a question; scroll; try the phone view (browser menu > More tools > Developer tools > phone icon); type `kilimo.localhost` in "Find my school" and press Go: it opens that school's sign-in.
2. **Overview** (sign in as `owner`): Kilimo = *active* with about 48 students, Bahari = *never used* (includes one with gender "other"), Mlima = *suspended*. Try **Refresh now** and **Download as spreadsheet**. Gender totals add up per school and in total.
3. **Isolation**: sign in to Kilimo as `admin`, look at Students; sign in to Bahari as `admin`: a different list, different class names (**Grade**), different time zone (Settings > Region and classes).
4. **Settings per school**: in Bahari change the time zone, phone code, and class word; the pages follow it. In Kilimo change nothing and compare.
5. **Gender**: Students > edit a student > Gender. Download the upload template: it has an optional Gender column.
6. **Sign up flow**: open http://localhost:3000/register-school/, fill the form (country Kenya, say), send it. In the owner's **School applications** approve it with the suggested address (`<name>.localhost`). Wait for "active", then open that address and sign in with the logins shown in the dashboard (the e-mail text is printed in the API window).
7. **Suspend / resume**: the owner can switch a school off; its address then shows the "paused" screen within a minute.
8. **Exam**: as Kilimo admin create a subject, a few questions and an exam (Staff > Exams); use **Test an exam** to run the robot, sit it as a student in another browser, and watch the result and the overview change.

## 4. If something goes wrong
* *Login says it cannot reach the server*: the API window is closed or crashed; run `start.bat` again.
* *"We could not find this school"*: the address is not one of the three above (or `localhost` itself). Use the table.
* *PostgreSQL password* wrong: fix `local\env.bat`, run `local\reset.bat`.
* *Port busy*: close old black windows, or restart the computer.
* Seeing old data after code changes: press Ctrl+F5 in the browser.
