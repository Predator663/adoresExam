"""Things that make coming back fun: the daily chest, weekly quests, the monthly season, the class goal, a rival to chase,
the mastery map and duel stickers.

No new tables. Every reward is an XPEvent with a fixed key (so it can only be paid once), and everything else is worked out
from what is already stored. The server decides every outcome; the phone only shows it."""
import random
from collections import defaultdict
from datetime import timedelta

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone

from academics.models import Subject
from accounts.models import User
from core.i18n import lang_of
from questions.models import Question
from . import services as S
from .models import ActivityDay, PracticeSession, Tournament, XPEvent

STICKERS = ["clap", "fire", "muscle", "wow", "gg", "smile"]


# ---------------------------------------------------------------- daily goal ring

DAILY_QUESTION_GOAL = 10


def daily_goal(student, now=None):
    now = now or timezone.now()
    today = timezone.localdate(now)
    start = timezone.localtime(now).replace(hour=0, minute=0, second=0, microsecond=0)
    done = ActivityDay.objects.filter(user=student, day=today).exists()
    answered = sum(len(a) for a in PracticeSession.objects.filter(user=student, status=PracticeSession.COMPLETED, completed_at__gte=start)
                   .values_list("answers", flat=True))
    pct = 100 if done else min(99, round(answered / DAILY_QUESTION_GOAL * 100))
    return {"done": done, "questions": answered, "goal": DAILY_QUESTION_GOAL, "percent": pct}


# ---------------------------------------------------------------- daily chest

CHEST_ODDS = [(60, 15, "common"), (25, 30, "good"), (12, 60, "rare"), (3, 120, "epic")]


def _chest_key(day):
    return f"chest:{day.isoformat()}"


def chest_roll(student, day):
    """The same chest for the same day, so reloading the page never rerolls it."""
    r = random.Random(f"{student.pk}:{day.isoformat()}").random() * 100
    total = 0
    for weight, points, rarity in CHEST_ODDS:
        total += weight
        if r < total:
            return points, rarity
    return CHEST_ODDS[0][1], CHEST_ODDS[0][2]


def chest_status(student, now=None):
    day = timezone.localdate(now or timezone.now())
    ev = XPEvent.objects.filter(user=student, key=_chest_key(day)).first()
    if ev:
        return {"state": "opened", "points": ev.points, "rarity": (ev.detail or {}).get("rarity", "common")}
    ready = ActivityDay.objects.filter(user=student, day=day).exists()
    return {"state": "ready" if ready else "locked", "points": 0, "rarity": ""}


def open_chest(student, now=None):
    day = timezone.localdate(now or timezone.now())
    cur = chest_status(student, now)
    if cur["state"] == "opened":
        return {**cur, "new": False}
    if cur["state"] == "locked":
        raise S.GamificationError("Finish a practice quiz or an exam today to unlock your chest.", 409, "locked")
    points, rarity = chest_roll(student, day)
    S.award_xp(student, "chest", points, _chest_key(day), rarity=rarity)
    S.check_level(student, S.config())
    return {**chest_status(student, now), "new": True}


# ---------------------------------------------------------------- weekly quests

# id, metric, target, xp, English, Swahili
QUESTS = [
    ("quizzes", "practice_quizzes", 3, 40, "Finish 3 practice quizzes", "Maliza mazoezi 3"),
    ("questions", "questions", 40, 40, "Answer 40 practice questions", "Jibu maswali 40 ya mazoezi"),
    ("days", "days", 4, 50, "Learn on 4 different days", "Jifunze siku 4 tofauti"),
    ("duel", "duels", 1, 30, "Finish a duel with a classmate", "Maliza pambano na mwenzako"),
    ("win", "wins", 1, 50, "Win a duel", "Shinda pambano"),
    ("sharp", "sharp", 1, 40, "Score 90% or more in a practice quiz", "Pata 90% au zaidi katika zoezi"),
    ("long", "questions", 80, 70, "Answer 80 practice questions", "Jibu maswali 80 ya mazoezi"),
    ("streak", "days", 6, 80, "Learn on 6 different days", "Jifunze siku 6 tofauti"),
]
QUEST_BONUS = 60


def week_key(now=None):
    ws = S.week_start(now)
    iso = ws.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def _week_numbers(student, now=None):
    ws = S.week_start(now)
    m = {"practice_quizzes": 0, "questions": 0, "sharp": 0, "days": 0, "duels": 0, "wins": 0}
    for answers, n, score in PracticeSession.objects.filter(user=student, status=PracticeSession.COMPLETED, completed_at__gte=ws).values_list("answers", "question_count", "correct_score"):
        m["practice_quizzes"] += 1
        m["questions"] += len(answers)
        total = n or len(answers)
        if total and score / total >= 0.9 - 1e-9:
            m["sharp"] += 1
    m["days"] = ActivityDay.objects.filter(user=student, day__gte=ws.date()).count()
    mine = str(student.pk)
    for r in Tournament.objects.filter(status=Tournament.FINISHED, finished_at__gte=ws).filter(Q(challenger=student) | Q(opponent=student)).values_list("result", flat=True):
        if (r or {}).get("players", {}).get(mine):
            m["duels"] += 1
            if r.get("winner_id") == student.pk:
                m["wins"] += 1
    return m


def quests(student, now=None):
    key = week_key(now)
    lang = lang_of(student)
    # three different missions, the same for the whole school this week, with different targets so none repeats a metric
    rng = random.Random(key)
    picked, used = [], set()
    for q in rng.sample(QUESTS, len(QUESTS)):
        if q[1] in used:
            continue
        used.add(q[1])
        picked.append(q)
        if len(picked) == 3:
            break
    nums = _week_numbers(student, now)
    paid = set(XPEvent.objects.filter(user=student, key__startswith=f"quest:{key}:").values_list("key", flat=True))
    rows = []
    for qid, metric, target, xp, en, sw in picked:
        value = nums.get(metric, 0)
        rows.append({"id": qid, "text": sw if lang == "sw" else en, "progress": min(value, target), "target": target, "xp": xp,
                     "done": value >= target, "claimed": f"quest:{key}:{qid}" in paid})
    return {"week": key, "quests": rows, "bonus_xp": QUEST_BONUS, "bonus_claimed": f"quest:{key}:all" in paid,
            "all_claimed": all(r["claimed"] for r in rows)}


def claim_quest(student, qid, now=None):
    cur = quests(student, now)
    q = next((r for r in cur["quests"] if r["id"] == qid), None)
    if q is None:
        raise S.GamificationError("That quest is not one of this week's quests.", 404, "not_found")
    if not q["done"]:
        raise S.GamificationError("Finish the quest first.", 409, "not_done")
    S.award_xp(student, "quest", q["xp"], f"quest:{cur['week']}:{qid}")
    cur = quests(student, now)
    if cur["all_claimed"]:
        S.award_xp(student, "quest_bonus", QUEST_BONUS, f"quest:{cur['week']}:all")
        cur = quests(student, now)
    S.check_level(student, S.config())
    return cur


# ---------------------------------------------------------------- the monthly season

SEASONS = {  # month: (emoji, English, Swahili)
    1: ("🚀", "Fresh Start", "Mwanzo Mpya"), 2: ("💖", "Heart & Habit", "Moyo na Tabia"), 3: ("🌧️", "Rain Runners", "Wakimbiaji wa Mvua"),
    4: ("🌱", "Growth Month", "Mwezi wa Ukuaji"), 5: ("🔥", "Fire Focus", "Moto wa Umakini"), 6: ("🦁", "Savanna Sprint", "Mbio za Savana"),
    7: ("⚡", "Lightning July", "Radi ya Julai"), 8: ("🌍", "Explorer Month", "Mwezi wa Wagunduzi"), 9: ("🎯", "Sharp Aim", "Shabaha Kali"),
    10: ("🏔️", "Kilimanjaro Climb", "Kupanda Kilimanjaro"), 11: ("📚", "Exam Season", "Msimu wa Mitihani"), 12: ("🎆", "Grand Finale", "Fainali Kuu"),
}
SEASON_TIERS = [200, 600, 1200]


def season(student, now=None):
    now = now or timezone.now()
    local = timezone.localtime(now)
    first = local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    nxt = (first + timedelta(days=32)).replace(day=1)
    xp = XPEvent.objects.filter(user=student, created_at__gte=first).aggregate(s=Sum("points"))["s"] or 0
    emoji, en, sw = SEASONS[local.month]
    tier = sum(1 for t_ in SEASON_TIERS if xp >= t_)
    return {"key": f"{local.year}-{local.month:02d}", "emoji": emoji, "name": sw if lang_of(student) == "sw" else en, "xp": xp,
            "tiers": SEASON_TIERS, "tier": tier, "next": SEASON_TIERS[tier] if tier < len(SEASON_TIERS) else None,
            "days_left": max(0, (nxt - local).days), "completed": S.seasons_completed(student)}


# ---------------------------------------------------------------- class goal and rival

CLASS_GOAL_PER_STUDENT = 150


def class_goal(student, now=None):
    if not student.school_class_id:
        return None
    ids = list(User.objects.filter(role=User.Role.STUDENT, is_active=True, is_archived=False, school_class_id=student.school_class_id).values_list("pk", flat=True))
    if len(ids) < 2:
        return None
    rows = dict(XPEvent.objects.filter(user_id__in=ids, created_at__gte=S.week_start(now)).order_by().values_list("user_id").annotate(s=Sum("points")))
    xp = sum(v for v in rows.values() if v > 0)
    target = CLASS_GOAL_PER_STUDENT * len(ids)
    return {"class_name": str(student.school_class), "xp": xp, "target": target, "percent": min(100, round(xp / target * 100)),
            "reached": xp >= target, "students": len(ids), "active": sum(1 for v in rows.values() if v > 0)}


def rival(student, now=None):
    """The classmate just above her this week (or, if she leads, the one right behind). Only classmates who chose to be on the board."""
    board = S.leaderboard(student, "weekly", now, limit=1000, with_ids=True)
    if not board.get("enabled"):
        return None
    entries = board["entries"]
    me = next((i for i, e in enumerate(entries) if e["is_me"]), None)
    if me is None:
        target = entries[-1] if entries else None
        leading = False
    elif me == 0:
        target, leading = (entries[1] if len(entries) > 1 else None), True
    else:
        target, leading = entries[me - 1], False
    if not target:
        return None
    mine = board["you"]["xp"]
    return {"user_id": target["user_id"], "name": target["name"], "avatar": target["avatar"], "frame": target["frame"], "level": target["level"],
            "xp": target["xp"], "gap": abs(target["xp"] - mine), "leading": leading, "my_xp": mine}


# ---------------------------------------------------------------- everything the home screen needs, in one call

def home(student, now=None):
    return {"daily": daily_goal(student, now), "chest": chest_status(student, now), "quests": quests(student, now),
            "season": season(student, now), "class_goal": class_goal(student, now), "rival": rival(student, now)}


# ---------------------------------------------------------------- mastery map

def mastery(student, now=None, days=120, max_sessions=200):
    """Per subject and topic: how well she answers practice questions. Topics light up as she improves."""
    now = now or timezone.now()
    sessions = list(PracticeSession.objects.filter(user=student, status=PracticeSession.COMPLETED, completed_at__gte=now - timedelta(days=days))
                    .order_by("-completed_at").values_list("subject_id", "answers")[:max_sessions])
    qids = {a.get("qid") for _, answers in sessions for a in answers if a.get("qid")}
    topics = dict(Question.objects.filter(pk__in=qids).values_list("pk", "topic"))
    acc = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
    for sid, answers in sessions:
        for a in answers:
            topic = topics.get(a.get("qid")) or ""
            if not topic:
                continue
            cell = acc[sid][topic]
            cell[0] += float(a.get("fraction", 0))
            cell[1] += 1
    names = dict(Subject.objects.filter(pk__in=list(acc)).values_list("pk", "name"))
    out = []
    for sid, tops in acc.items():
        rows = []
        for topic, (score, n) in tops.items():
            pct = round(score / n * 100)
            stars = 0 if n < 3 else 3 if pct >= 85 else 2 if pct >= 65 else 1 if pct >= 40 else 0
            rows.append({"topic": topic, "percent": pct, "answered": n, "stars": stars, "ready": n >= 3})
        rows.sort(key=lambda r: (not r["ready"], r["percent"]))
        ready = [r for r in rows if r["ready"]]
        total_n = sum(r["answered"] for r in rows)
        out.append({"subject": names.get(sid, ""), "subject_id": sid, "answered": total_n,
                    "percent": round(sum(r["percent"] * r["answered"] for r in rows) / total_n) if total_n else 0,
                    "focus": ready[0]["topic"] if ready and ready[0]["stars"] < 3 else "", "topics": rows[:10]})
    out.sort(key=lambda s: -s["answered"])
    return out


# ---------------------------------------------------------------- duel stickers

def react(tid, student, sticker):
    """One sticker per player, after a duel is settled. Stored with the result; no free text, so nothing to moderate."""
    if sticker not in STICKERS:
        raise S.GamificationError("Choose one of the stickers.", 400, "bad_sticker")
    with transaction.atomic():
        tour = Tournament.objects.select_for_update().filter(pk=tid).filter(challenger=student).first() \
            or Tournament.objects.select_for_update().filter(pk=tid, opponent=student).first()
        if not tour:
            raise S.GamificationError("Tournament not found.", 404, "not_found")
        if tour.status != Tournament.FINISHED:
            raise S.GamificationError("You can send a sticker once the duel is finished.", 409, "not_finished")
        r = dict(tour.result or {})
        reactions = dict(r.get("reactions") or {})
        reactions[str(student.pk)] = sticker
        r["reactions"] = reactions
        tour.result = r
        tour.save(update_fields=["result"])
    return reactions


# ---------------------------------------------------------------- weekly recap

def recap(student, now=None):
    """Her week so far (Monday to now), next to last week: a short, friendly summary. Numbers about her only, never about classmates' XP."""
    now = now or timezone.now()
    ws = S.week_start(now)
    prev = ws - timedelta(days=7)
    lang = lang_of(student)
    xp = lambda a, b=None: XPEvent.objects.filter(user=student, created_at__gte=a, **({"created_at__lt": b} if b else {})).aggregate(s=Sum("points"))["s"] or 0  # noqa: E731
    this_xp, last_xp = xp(ws), xp(prev, ws)
    days = ActivityDay.objects.filter(user=student, day__gte=ws.date()).count()
    nums = _week_numbers(student, now)
    # her strongest subject this week (at least 5 practice answers)
    best = {}
    for sid, answers in PracticeSession.objects.filter(user=student, status=PracticeSession.COMPLETED, completed_at__gte=ws).values_list("subject_id", "answers"):
        cell = best.setdefault(sid, [0.0, 0])
        for a in answers:
            cell[0] += float(a.get("fraction", 0)); cell[1] += 1
    top = max(((s / n, sid) for sid, (s, n) in best.items() if n >= 5), default=None)
    subject = Subject.objects.filter(pk=top[1]).values_list("name", flat=True).first() if top else None
    from .models import BadgeAward
    badges = [S.catalog.badge_name(b.code, lang, b.tier) for b in BadgeAward.objects.filter(user=student, updated_at__gte=ws)[:6]]
    board = S.leaderboard(student, "weekly", now, limit=1000)
    rank = board.get("you", {}).get("rank") if board.get("enabled") else None
    quests_claimed = XPEvent.objects.filter(user=student, kind="quest", created_at__gte=ws).count()
    streak = S.rules.streak_status(S.activity_days(student), timezone.localdate(now), S.config()["freezes"])
    return {"week": week_key(now), "xp": this_xp, "xp_last_week": last_xp, "days": days, "streak": streak["current"],
            "quizzes": nums["practice_quizzes"], "questions": nums["questions"], "duels": nums["duels"], "wins": nums["wins"],
            "quests": quests_claimed, "best_subject": subject, "best_percent": round(top[0] * 100) if top else None,
            "badges": badges, "rank": rank, "is_sunday": timezone.localtime(now).weekday() == 6}
