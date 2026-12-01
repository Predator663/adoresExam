from django.conf import settings
from django.db import models

# Avatar frames and their unlock level (shown around her picture on her home screen and the class leaderboard)
FRAMES = {"none": 1, "ring": 1, "sun": 2, "leaf": 3, "flame": 4, "aurora": 5, "crown": 7,
          "ocean": 8, "emerald": 9, "galaxy": 10, "diamond": 12, "legend": 15}
AVATARS = ["owl", "lion", "giraffe", "zebra", "elephant", "flamingo", "star", "rocket", "book", "sun", "tree", "flower",
           "cheetah", "parrot", "turtle", "dolphin", "butterfly", "eagle", "rhino", "gem", "lightning", "moon", "trophy", "dragon"]
# The first twelve avatars are free. The others unlock as she reaches a level (the key is missing = free from level 1).
AVATAR_LEVELS = {"cheetah": 2, "parrot": 3, "turtle": 3, "dolphin": 4, "butterfly": 5, "eagle": 6, "rhino": 7,
                 "gem": 8, "lightning": 9, "moon": 10, "trophy": 12, "dragon": 15}


class GamificationSettings(models.Model):
    """Singleton row (pk=1). Admin-editable XP values, levels, badge targets and limits (ADM-09).
    Empty values mean 'use the defaults from the SRS', so a fresh install needs no setup."""

    xp_values = models.JSONField(default=dict, blank=True)    # only the values an admin changed
    levels = models.JSONField(default=list, blank=True)       # [] = the SRS 5.2 levels
    badge_tiers = models.JSONField(default=dict, blank=True)  # {badge code: [bronze, silver, gold]}
    freezes_per_month = models.PositiveSmallIntegerField(default=2)  # SRS 5.3
    practice_daily_xp_quizzes = models.PositiveSmallIntegerField(default=5)  # practice quizzes per day that earn XP

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Profile(models.Model):
    """A student's gamification profile (SRS 5.6). Created the first time it is needed."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="gamification")
    avatar = models.CharField(max_length=20, default="owl")  # one of AVATARS; shown to classmates (leaderboard)
    # The student's own photo. Shown only to her and to staff, never to classmates. A random file name, re-encoded and stripped of
    # location data on upload (see services.set_photo). Empty = she has not added one, the avatar is used instead.
    photo = models.ImageField(upload_to="profile_photos/", blank=True)
    display_name = models.CharField(max_length=30, blank=True)  # shown to classmates; empty = "Amina K."
    hide_from_leaderboard = models.BooleanField(default=False)  # each student can hide herself
    last_seen_level = models.PositiveSmallIntegerField(default=1)  # drives the level-up celebration
    frame = models.CharField(max_length=12, default="ring")  # a key of FRAMES she has unlocked
    title_level = models.PositiveSmallIntegerField(null=True, blank=True)  # the level NAME she shows as her title (any level she has reached); empty = her current level
    goal_percent = models.PositiveSmallIntegerField(null=True, blank=True)  # her own target average (50-100); empty = no goal
    goal_subject = models.CharField(max_length=60, blank=True)  # the subject the goal is about; empty = all her subjects


class XPEvent(models.Model):
    """The XP ledger. Append-only in practice: a student's XP is the sum of her events.
    `key` makes every award idempotent (for example 'score:12'), so running a job twice never pays twice."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="xp_events")
    kind = models.CharField(max_length=20)  # submit, early, score, improve, perfect, review, practice, streak
    points = models.IntegerField()
    key = models.CharField(max_length=80)
    exam_id = models.PositiveIntegerField(null=True, blank=True)  # a plain number: the ledger outlives a deleted exam
    detail = models.JSONField(default=dict, blank=True)  # values for the label, e.g. {"percent": 80}
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["user", "-created_at"], name="gam_xp_user_time")]
        constraints = [models.UniqueConstraint(fields=["user", "key"], name="gam_xp_once")]


class ActivityDay(models.Model):
    """A day on which the student did meaningful learning (SRS 5.3). Streaks are worked out from these."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activity_days")
    day = models.DateField()  # East Africa Time
    source = models.CharField(max_length=10)  # exam, practice, review

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "day"], name="gam_one_day")]


class ExamRewardMark(models.Model):
    """Proof that a student's rewards for one exam were handed out (so it happens exactly once)
    and a record of what that exam earned her (RES-03)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reward_marks")
    exam_id = models.PositiveIntegerField()
    processed_at = models.DateTimeField(auto_now_add=True)
    badges = models.JSONField(default=list, blank=True)  # badges newly earned in this step: [{"code", "scope", "tier"}]

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "exam_id"], name="gam_mark_once")]


class BadgeAward(models.Model):
    """The highest tier a student holds of one badge. `scope` is the subject id for Subject Star, else ''."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="badges")
    code = models.CharField(max_length=30)
    scope = models.CharField(max_length=20, blank=True, default="")
    tier = models.PositiveSmallIntegerField(default=1)  # 1 bronze, 2 silver, 3 gold
    awarded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    seen = models.BooleanField(default=False)  # false until the student has seen the unlock animation

    class Meta:
        ordering = ["-updated_at", "-id"]
        constraints = [models.UniqueConstraint(fields=["user", "code", "scope"], name="gam_badge_once")]


class ReviewProgress(models.Model):
    """Which wrong answers a student has looked at in review mode (Mistake Master, +XP)."""

    attempt = models.OneToOneField("exams.Attempt", on_delete=models.CASCADE, related_name="review_progress")
    seen = models.JSONField(default=list, blank=True)  # question numbers she has viewed
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)


class PracticeSession(models.Model):
    """One practice quiz (SRS 5.5). Never counts toward exam marks and never touches Result.
    `items` keeps a private copy of the questions, with answers, on the server only."""

    IN_PROGRESS, COMPLETED, ABANDONED = "in_progress", "completed", "abandoned"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="practice_sessions")
    subject = models.ForeignKey("academics.Subject", on_delete=models.CASCADE, related_name="practice_sessions")
    items = models.JSONField(default=list)    # [{"qid": 3, "payload": {...}}]
    answers = models.JSONField(default=list, blank=True)  # [{"qid": 3, "response": ..., "fraction": 1.0}]
    seed = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=12, default="in_progress")
    question_count = models.PositiveSmallIntegerField(default=0)  # how many questions this quiz has
    correct_score = models.FloatField(default=0)  # sum of the fractions correct
    xp_awarded = models.PositiveIntegerField(default=0)
    daily = models.BooleanField(default=False)  # the day's challenge: a short quiz from her weakest subject, with a bonus
    # Smart mode (gamification/adaptive.py): {"theta": ability, "mastery": {topic: 0..1}, "recent": [topics], "reserve": [{"qid","d","topic"}]}.
    # Empty = a normal quiz whose questions never change.
    adaptive = models.JSONField(default=dict, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]
        indexes = [models.Index(fields=["user", "status"], name="gam_prac_user_status")]


class Tournament(models.Model):
    """A 1v1 tournament between two classmates. Both get the SAME questions (frozen here, answers included, never sent to a phone),
    each in her own order, and each question has a timer the SERVER enforces. They play at different times: the challenger can finish
    today and the opponent any time before `expires_at`. When both have finished (or the deadline passes) it is settled once."""
    OPEN, FINISHED, EXPIRED, DECLINED, CANCELLED = "open", "finished", "expired", "declined", "cancelled"

    challenger = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tournaments_made")
    opponent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tournaments_received")
    subject = models.ForeignKey("academics.Subject", on_delete=models.CASCADE, related_name="tournaments")
    items = models.JSONField(default=list)          # [{"qid": 3, "payload": {...}}]
    question_count = models.PositiveSmallIntegerField(default=0)
    seconds_per_question = models.PositiveSmallIntegerField(default=30)
    status = models.CharField(max_length=10, default=OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()             # the timeout after the challenge was declared
    finished_at = models.DateTimeField(null=True, blank=True)
    # set once when settled: {"outcome": win|draw|no_contest|none, "winner_id", "how": score|time, "players": {uid: {...}}, "badges": {uid: [...]}}
    result = models.JSONField(default=dict, blank=True)
    # class stakes frozen when declared: {user_id: {"gap", "win_pct", "penalty"}} (a win against a higher form pays more, losing to a lower one costs XP)
    stakes = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "expires_at"], name="tour_status_expires_idx")]


class TournamentPlay(models.Model):
    """One student's run through a tournament."""
    IN_PROGRESS, FINISHED = "in_progress", "finished"

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name="plays")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tournament_plays")
    seed = models.PositiveIntegerField(default=0)    # her own question order and option order
    order = models.JSONField(default=list)           # indexes into Tournament.items
    answers = models.JSONField(default=list, blank=True)  # [{"i": item index, "response": ..., "fraction": 1.0, "ms": 8200, "timed_out": false}]
    question_started_at = models.DateTimeField(null=True, blank=True)  # when the current question was first shown: the timer starts here
    status = models.CharField(max_length=12, default=IN_PROGRESS)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    score = models.FloatField(default=0)             # sum of the fractions correct
    time_ms = models.PositiveIntegerField(default=0)  # total thinking time; a timed-out question counts its full time

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tournament", "user"], name="one_play_per_player")]
