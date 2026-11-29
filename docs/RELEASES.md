# Releasing safely (exam days)

A release restarts the server and makes every phone download the new app files. Doing that during an exam costs students data and can interrupt someone mid-answer.

1. Before every release run `python manage.py release_check`. It exits with an error while any school has an exam live or scheduled today (East Africa Time). Use `--days 1` to keep tomorrow clear too.
2. In a deploy script: `python manage.py release_check && <your deploy command>`.
3. `--force` only for a real emergency fix; it prints the exams and carries on.
4. Release on a day with no exams, in the evening, and not on the morning of the next exam.
