"""The badge catalogue (SRS 5.4). Pure data, English and Swahili.

Every badge has three tiers (bronze, silver, gold). The BRONZE target is the SRS rule itself
(for example "Complete 50 practice quizzes"); silver and gold are higher targets. Admins can change
the three targets of any badge in settings (ADM-09). `metric` names a number that
`services.compute_metrics` works out from the student's published results and activity.

Swahili wording should be checked by a Kiswahili teacher before go-live."""

TIER_LABELS = {
    "bronze": ("Bronze", "Shaba"),
    "silver": ("Silver", "Fedha"),
    "gold": ("Gold", "Dhahabu"),
}

BADGES = [
    {"code": "first_steps", "metric": "exams_completed", "tiers": [1, 5, 15],
     "name": ("First Steps", "Hatua za Kwanza"),
     "desc": ("Complete your first exam.", "Maliza mtihani wako wa kwanza."),
     "unit": ("exams", "mitihani")},
    {"code": "perfect_score", "metric": "perfect_scores", "tiers": [1, 3, 10],
     "name": ("Perfect Score", "Alama Kamili"),
     "desc": ("Score 100 percent in any exam.", "Pata asilimia 100 katika mtihani wowote."),
     "unit": ("perfect scores", "alama kamili")},
    {"code": "comeback_kid", "metric": "comebacks", "tiers": [1, 3, 6],
     "name": ("Comeback Kid", "Kurudi kwa Nguvu"),
     "desc": ("Improve by 15 percentage points or more compared with your previous exam in the same subject.",
              "Boresha alama zako kwa pointi 15 za asilimia au zaidi ukilinganisha na mtihani wako wa awali wa somo hilo hilo."),
     "unit": ("big improvements", "maboresho makubwa")},
    {"code": "on_fire", "metric": "best_streak", "tiers": [7, 14, 30],
     "name": ("On Fire", "Moto wa Kuwaka"),
     "tier_names": {3: ("Unstoppable", "Hazuiliki")},  # the gold tier is the 30-day "Unstoppable" badge
     "desc": ("Reach a 7-day learning streak. Reach 30 days to become Unstoppable.",
              "Fikia mfululizo wa siku 7 za kujifunza. Fikia siku 30 uwe Hazuiliki."),
     "unit": ("days in a row", "siku mfululizo")},
    {"code": "subject_star", "metric": "top_grades_by_subject", "tiers": [1, 3, 5], "per_subject": True,
     "name": ("Subject Star", "Nyota ya Somo"),
     "desc": ("Earn the top grade in an exam of that subject.", "Pata daraja la juu kabisa katika mtihani wa somo hilo."),
     "unit": ("top grades", "madaraja ya juu")},
    {"code": "all_rounder", "metric": "all_rounder_terms", "tiers": [1, 2, 4],
     "name": ("All-Rounder", "Hodari wa Yote"),
     "desc": ("Earn grade B or better in every subject in a term.",
              "Pata daraja B au bora zaidi katika kila somo ndani ya muhula."),
     "unit": ("terms", "mihula")},
    {"code": "steady_pace", "metric": "steady_exams", "tiers": [1, 5, 15],
     "name": ("Steady Pace", "Mwendo Thabiti"),
     "desc": ("Finish before time runs out with a score of 70 percent or more.",
              "Maliza kabla ya muda kuisha ukiwa na alama ya asilimia 70 au zaidi."),
     "unit": ("exams", "mitihani")},
    {"code": "mistake_master", "metric": "reviewed_exams", "tiers": [1, 5, 15],
     "name": ("Mistake Master", "Bingwa wa Kurekebisha"),
     "desc": ("Review every wrong answer after results.", "Pitia kila jibu ulilokosea baada ya matokeo kutoka."),
     "unit": ("exams reviewed", "mitihani iliyopitiwa")},
    {"code": "always_on_time", "metric": "early_starts", "tiers": [5, 15, 30],
     "name": ("Always On Time", "Daima kwa Wakati"),
     "desc": ("Start 5 exams within the first 5 minutes of the exam window.",
              "Anza mitihani 5 ndani ya dakika 5 za kwanza za dirisha la mtihani."),
     "unit": ("early starts", "kuanza mapema")},
    {"code": "practice_pro", "metric": "practice_quizzes", "tiers": [50, 100, 250],
     "name": ("Practice Pro", "Bingwa wa Mazoezi"),
     "desc": ("Complete 50 practice quizzes.", "Maliza maswali ya mazoezi 50."),
     "unit": ("practice quizzes", "mazoezi")},
    # ---- more badges, mostly for practice mode (no exam marks are involved in any of them)
    {"code": "quiz_crusher", "metric": "questions_answered", "tiers": [100, 500, 1500],
     "name": ("Question Crusher", "Mshindi wa Maswali"),
     "desc": ("Answer 100 questions in practice quizzes.", "Jibu maswali 100 katika mazoezi."),
     "unit": ("questions", "maswali")},
    {"code": "flawless", "metric": "flawless_quizzes", "tiers": [1, 5, 15],
     "name": ("Flawless", "Bila Kosa"),
     "desc": ("Get every answer right in a practice quiz.", "Pata majibu yote sahihi katika zoezi moja."),
     "unit": ("perfect quizzes", "mazoezi kamili")},
    {"code": "sharp_mind", "metric": "strong_quizzes", "tiers": [3, 10, 30],
     "name": ("Sharp Mind", "Akili Kali"),
     "desc": ("Score 80 percent or more in a practice quiz.", "Pata asilimia 80 au zaidi katika zoezi la mazoezi."),
     "unit": ("strong quizzes", "mazoezi mazuri")},
    {"code": "sharpshooter", "metric": "answer_run", "tiers": [5, 10, 20],
     "name": ("Sharpshooter", "Mdunguaji"),
     "desc": ("Answer 5 practice questions correctly in a row.", "Jibu maswali 5 ya mazoezi sahihi mfululizo."),
     "unit": ("correct in a row", "sahihi mfululizo")},
    {"code": "explorer", "metric": "practice_subjects", "tiers": [2, 3, 5],
     "name": ("Explorer", "Mgunduzi"),
     "desc": ("Finish practice quizzes in 2 different subjects.", "Maliza mazoezi ya masomo 2 tofauti."),
     "unit": ("subjects", "masomo")},
    {"code": "early_bird", "metric": "morning_quizzes", "tiers": [3, 10, 25],
     "name": ("Early Bird", "Ndege wa Asubuhi"),
     "desc": ("Finish 3 practice quizzes before 8:00 in the morning.", "Maliza mazoezi 3 kabla ya saa 2:00 asubuhi."),
     "unit": ("morning quizzes", "mazoezi ya asubuhi")},
    {"code": "weekend_warrior", "metric": "weekend_days", "tiers": [2, 6, 15],
     "name": ("Weekend Warrior", "Shujaa wa Wikendi"),
     "desc": ("Do a practice quiz on 2 different Saturdays or Sundays.", "Fanya zoezi la mazoezi siku 2 tofauti za Jumamosi au Jumapili."),
     "unit": ("weekend days", "siku za wikendi")},
    # ---- tournaments (1v1 with a classmate)
    {"code": "duelist", "metric": "tournaments_played", "tiers": [1, 5, 20],
     "name": ("Duelist", "Mpiganaji"),
     "desc": ("Finish your first tournament against a classmate.", "Maliza mashindano yako ya kwanza dhidi ya mwanafunzi mwenzako."),
     "unit": ("tournaments", "mashindano")},
    {"code": "tournament_champion", "metric": "tournament_wins", "tiers": [1, 5, 15],
     "name": ("Tournament Champion", "Bingwa wa Mashindano"),
     "desc": ("Win a tournament against a classmate.", "Shinda mashindano dhidi ya mwanafunzi mwenzako."),
     "unit": ("wins", "ushindi")},
    {"code": "flawless_victory", "metric": "flawless_wins", "tiers": [1, 3, 10],
     "name": ("Flawless Victory", "Ushindi Kamili"),
     "desc": ("Win a tournament without a single wrong answer.", "Shinda mashindano bila kukosea jibu hata moja."),
     "unit": ("victories", "ushindi")},
    {"code": "xp_hunter", "metric": "total_xp", "tiers": [500, 2000, 5000],
     "name": ("XP Hunter", "Mwindaji wa XP"),
     "desc": ("Collect 500 XP from exams and practice.", "Kusanya XP 500 kutoka mitihani na mazoezi."),
     "unit": ("XP", "XP")},
    # ---- more badges (13): exam quality, consistency, evening and long practice, tournaments, levels
    {"code": "ace_student", "metric": "ace_exams", "tiers": [1, 5, 15],
     "name": ("Ace", "Hodari wa Juu"),
     "desc": ("Score 90 percent or more in an exam.", "Pata asilimia 90 au zaidi katika mtihani."),
     "unit": ("exams", "mitihani")},
    {"code": "solid_performer", "metric": "solid_exams", "tiers": [3, 10, 25],
     "name": ("Solid Performer", "Mwenye Msimamo"),
     "desc": ("Score 70 percent or more in 3 exams.", "Pata asilimia 70 au zaidi katika mitihani 3."),
     "unit": ("exams", "mitihani")},
    {"code": "rising_star", "metric": "improved_exams", "tiers": [3, 10, 25],
     "name": ("Rising Star", "Nyota Inayochipukia"),
     "desc": ("Beat your previous score in the same subject, 3 times.", "Shinda alama yako ya awali ya somo hilo hilo, mara 3."),
     "unit": ("improvements", "maboresho")},
    {"code": "never_miss", "metric": "exam_streak_best", "tiers": [3, 6, 12],
     "name": ("Never Miss", "Hukosi Kamwe"),
     "desc": ("Sit 3 scheduled exams in a row without missing one.", "Fanya mitihani 3 mfululizo iliyopangwa bila kukosa hata mmoja."),
     "unit": ("exams in a row", "mitihani mfululizo")},
    {"code": "dedicated", "metric": "active_days", "tiers": [10, 30, 100],
     "name": ("Dedicated", "Mwenye Bidii"),
     "desc": ("Learn on 10 different days.", "Jifunze siku 10 tofauti."),
     "unit": ("days", "siku")},
    {"code": "regular_learner", "metric": "practice_days", "tiers": [5, 15, 40],
     "name": ("Regular", "Mazoea Mazuri"),
     "desc": ("Do a practice quiz on 5 different days.", "Fanya zoezi la mazoezi siku 5 tofauti."),
     "unit": ("practice days", "siku za mazoezi")},
    {"code": "night_owl", "metric": "evening_quizzes", "tiers": [3, 10, 25],
     "name": ("Night Owl", "Bundi wa Usiku"),
     "desc": ("Finish 3 practice quizzes after 8:00 in the evening.", "Maliza mazoezi 3 baada ya saa 2:00 usiku."),
     "unit": ("evening quizzes", "mazoezi ya usiku")},
    {"code": "marathoner", "metric": "long_quizzes", "tiers": [1, 5, 15],
     "name": ("Marathoner", "Mkimbiaji wa Masafa"),
     "desc": ("Finish a practice quiz of 15 questions or more.", "Maliza zoezi lenye maswali 15 au zaidi."),
     "unit": ("long quizzes", "mazoezi marefu")},
    {"code": "win_streak", "metric": "tournament_win_run", "tiers": [2, 4, 8],
     "name": ("Win Streak", "Ushindi Mfululizo"),
     "desc": ("Win 2 tournaments in a row.", "Shinda mashindano 2 mfululizo."),
     "unit": ("wins in a row", "ushindi mfululizo")},
    {"code": "rival_crusher", "metric": "rivals_beaten", "tiers": [3, 8, 20],
     "name": ("Rival Crusher", "Mshindi wa Wapinzani"),
     "desc": ("Beat 3 different classmates in tournaments.", "Washinde wanafunzi wenzako 3 tofauti katika mashindano."),
     "unit": ("classmates beaten", "wapinzani walioshindwa")},
    {"code": "challenger", "metric": "challenges_made", "tiers": [5, 20, 50],
     "name": ("Challenger", "Mwenye Changamoto"),
     "desc": ("Challenge classmates to 5 tournaments.", "Wape wanafunzi wenzako changamoto za mashindano 5."),
     "unit": ("challenges", "changamoto")},
    {"code": "level_climber", "metric": "level", "tiers": [3, 6, 10],
     "name": ("Climber", "Mpandaji"),
     "desc": ("Reach level 3.", "Fikia daraja la 3."),
     "unit": ("level", "daraja")},
    {"code": "xp_titan", "metric": "total_xp", "tiers": [10000, 25000, 50000],
     "name": ("XP Titan", "Jabari wa XP"),
     "desc": ("Collect 10,000 XP.", "Kusanya XP 10,000."),
     "unit": ("XP", "XP")},
    {"code": "season_regular", "metric": "seasons_completed", "tiers": [1, 3, 6],
     "name": ("Season Regular", "Mshiriki wa Msimu"),
     "desc": ("Earn 200 XP in a calendar month.", "Pata XP 200 katika mwezi mmoja."),
     "unit": ("seasons", "misimu")},
    {"code": "chest_opener", "metric": "chests_opened", "tiers": [7, 30, 100],
     "name": ("Chest Opener", "Mfungua Masanduku"),
     "desc": ("Open your daily chest 7 times.", "Fungua sanduku la kila siku mara 7."),
     "unit": ("chests", "masanduku")},
    {"code": "quest_master", "metric": "quests_done", "tiers": [3, 12, 40],
     "name": ("Quest Master", "Bingwa wa Majukumu"),
     "desc": ("Complete 3 weekly quests.", "Kamilisha majukumu 3 ya wiki."),
     "unit": ("quests", "majukumu")},
]

PRACTICE_METRICS = ("practice_quizzes", "questions_answered", "flawless_quizzes", "strong_quizzes", "answer_run",
                    "practice_subjects", "morning_quizzes", "weekend_days", "practice_days", "evening_quizzes", "long_quizzes")

BY_CODE = {b["code"]: b for b in BADGES}


def _pick(pair, lang):
    return pair[1] if lang == "sw" else pair[0]


def badge_name(code, lang="en", tier=None):
    """The badge's name. A tier can carry its own name (On Fire becomes Unstoppable at gold)."""
    b = BY_CODE[code]
    if tier and tier in b.get("tier_names", {}):
        return _pick(b["tier_names"][tier], lang)
    return _pick(b["name"], lang)


def badge_desc(code, lang="en"):
    return _pick(BY_CODE[code]["desc"], lang)


def badge_unit(code, lang="en"):
    return _pick(BY_CODE[code]["unit"], lang)


def tier_label(tier_index, lang="en"):
    """tier_index 1..3 -> 'Bronze' / 'Shaba' ..."""
    key = ("bronze", "silver", "gold")[tier_index - 1]
    return _pick(TIER_LABELS[key], lang)


def tier_key(tier_index):
    return ("bronze", "silver", "gold")[tier_index - 1] if tier_index else None
