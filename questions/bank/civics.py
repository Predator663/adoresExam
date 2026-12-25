"""Civics question bank (Tanzania-focused, O-level Forms 1-4). Hand-written fact tables, plus a few computed items."""
from fractions import Fraction

from .core import Collector, pair_facts, sentence_facts, numq, mcq, tf, order_facts

DATES = [("Independence Day (Tanganyika)", "9 December"), ("Zanzibar Revolution Day", "12 January"), ("Union Day", "26 April"), ("Workers' Day (May Day)", "1 May"),
         ("Nyerere Day", "14 October"), ("Karume Day", "7 April"), ("Farmers' Day (Nane Nane)", "8 August")]

EVENTS = [("Tanganyika became independent in", "1961"), ("The Zanzibar Revolution took place in", "1964"), ("The Union of Tanganyika and Zanzibar was formed in", "1964, on 26 April"),
          ("The Arusha Declaration was made in", "1967"), ("Tanganyika became a republic in", "1962"), ("The name Tanzania was adopted in", "October 1964"),
          ("Chama Cha Mapinduzi (CCM) was formed in", "1977"), ("Multiparty politics was re-introduced in Tanzania in", "1992"), ("The United Nations was founded in", "1945"),
          ("The Universal Declaration of Human Rights was adopted in", "1948")]

PRESIDENTS = [("first", "Julius Nyerere"), ("second", "Ali Hassan Mwinyi"), ("third", "Benjamin Mkapa"), ("fourth", "Jakaya Kikwete"), ("fifth", "John Magufuli"), ("sixth", "Samia Suluhu Hassan")]

SYMBOLS = [("The national language of Tanzania", "is Kiswahili"), ("The national motto of Tanzania", "is Uhuru na Umoja (Freedom and Unity)"),
           ("The title of the national anthem of Tanzania", "is Mungu Ibariki Afrika"), ("The administrative capital of Tanzania", "is Dodoma"),
           ("The commercial capital of Tanzania", "is Dar es Salaam"), ("The Uhuru Torch", "is a symbol of freedom and was first lit on Mount Kilimanjaro"),
           ("The Tanzanian flag", "has green, yellow, black and blue colours"), ("The Tanzanian coat of arms", "contains a torch, a spear, an axe and a hoe")]

GOVERNMENT = [("The Legislature (Parliament)", "makes the laws"), ("The Executive", "carries out the laws and runs the government"), ("The Judiciary", "interprets the laws and settles disputes in courts"),
              ("The President", "is the head of state and head of government"), ("A Member of Parliament", "represents the people of a constituency in the Bunge"),
              ("The Speaker", "presides over the sittings of Parliament"), ("The Constitution", "is the supreme law of the country"), ("The Attorney General", "is the chief legal adviser to the government"),
              ("The Tanzania Revenue Authority (TRA)", "collects taxes for the government"), ("The Bank of Tanzania", "is the central bank of Tanzania"),
              ("The Prevention and Combating of Corruption Bureau (PCCB)", "investigates and fights corruption"), ("The Tanzania Police Force", "keeps law and order and protects lives and property"),
              ("A local government authority", "provides services such as primary education and health at district level"), ("The National Bureau of Statistics", "collects and publishes official statistics")]

CONCEPTS = [("Democracy", "is government by the people, usually through free elections"), ("The rule of law", "means that everyone, including leaders, must obey the law"),
            ("Citizenship", "is the legal membership of a country with rights and duties"), ("A right", "is something a person is entitled to, such as the right to life"),
            ("A duty", "is something a citizen is expected to do, such as paying taxes"), ("A tax", "is money that people and businesses must pay to the government"),
            ("An election", "is the process by which citizens choose their leaders by voting"), ("A political party", "is an organised group that seeks to win power through elections"),
            ("Corruption", "is the misuse of public office for private gain"), ("Good governance", "means leading with transparency, accountability and respect for the law"),
            ("Patriotism", "is love for and loyalty to one's country"), ("A constituency", "is an area that elects one Member of Parliament"),
            ("Gender equality", "means that women and men have equal rights and opportunities"), ("A referendum", "is a vote by all citizens on a single important question"),
            ("Tolerance", "means respecting the beliefs and opinions of others even when they differ from yours"), ("Cooperation", "means people working together to achieve a common goal"),
            ("A trade union", "is an organisation that protects the interests of workers"), ("An NGO", "is a non-governmental organisation that works to help society"),
            ("Accountability", "means that leaders must explain and answer for their actions"), ("Transparency", "means that leaders act openly so people can see how decisions are made")]

RIGHTS = [("the right to life", "is protected by the Constitution and means no one may be killed unlawfully"), ("freedom of expression", "is the right to speak and share opinions within the law"),
          ("the right to education", "allows every child to go to school"), ("the right to vote", "allows citizens of 18 years and above to choose leaders"),
          ("the right to own property", "allows a person to own land and goods lawfully"), ("freedom of worship", "allows a person to follow the religion of their choice"),
          ("the right to work", "allows a person to earn a living lawfully"), ("freedom of association", "allows people to form and join groups and organisations")]

INTERNATIONAL = [("The United Nations (UN)", "has its headquarters in New York"), ("The African Union (AU)", "has its headquarters in Addis Ababa"), ("The East African Community (EAC)", "has its headquarters in Arusha"),
                 ("The Southern African Development Community (SADC)", "has its headquarters in Gaborone"), ("UNICEF", "is the United Nations agency that works for children"),
                 ("The World Health Organization (WHO)", "is the United Nations agency that deals with health"), ("The International Court of Justice", "settles disputes between countries")]

LEADERS = [("Julius Nyerere", "was the first President of Tanganyika and later of Tanzania, known as Mwalimu"), ("Abeid Amani Karume", "was the first President of Zanzibar after the 1964 revolution"),
           ("Bibi Titi Mohamed", "was a leading woman in the struggle for Tanganyika's independence"), ("Nelson Mandela", "was the first Black President of South Africa"),
           ("Kwame Nkrumah", "was the first President of independent Ghana"), ("Jomo Kenyatta", "was the first President of Kenya")]

DEMOCRACY_ORDER = ["The electoral commission announces the election", "Candidates campaign", "Citizens vote", "Votes are counted", "The winner is declared", "The winner is sworn in"]


def g_majority(rng):
    a = rng.randint(3, 40) * 100
    b = rng.randint(3, 40) * 100
    if a == b:
        raise ValueError
    return numq(rng, 3, "Elections", "Counting votes", "easy", f"In an election, candidate A received {a} votes and candidate B received {b} votes. By how many votes did the winner win?", abs(a - b), f"{max(a, b)} − {min(a, b)} = {abs(a - b)}.")


def g_turnout(rng):
    reg = rng.choice([200, 400, 500, 800, 1000, 2000])
    pct = rng.choice([40, 50, 60, 70, 75, 80])
    return numq(rng, 3, "Elections", "Voter turnout", "medium", f"A polling station has {reg} registered voters and {pct}% of them vote. How many people voted?", reg * pct // 100, f"{pct}% of {reg} = {reg * pct // 100}.")


def g_tax(rng):
    inc = rng.choice([200000, 400000, 500000, 800000, 1000000])
    r = rng.choice([5, 10, 15, 20])
    return numq(rng, 4, "Public finance", "Taxes", "medium", f"A worker earns TSh {inc} and pays {r}% tax on it. How much tax does the worker pay (in TSh)?", inc * r // 100, f"{r}% of {inc} = {inc * r // 100}.")


def g_budget(rng):
    rev = rng.choice([50, 60, 80, 100, 120]) * 100
    spend = rng.choice([40, 70, 90, 110, 130]) * 100
    if rev == spend:
        raise ValueError
    kind = "surplus" if rev > spend else "deficit"
    return numq(rng, 4, "Public finance", "Government budget", "hard",
                f"A government plans to collect TSh {rev} million in revenue and spend TSh {spend} million. What is the size of the budget {kind}, in TSh million?", abs(rev - spend),
                f"Revenue {rev}, spending {spend}: the {kind} is {abs(rev - spend)}.")


def g_years(rng):
    t = rng.choice([2, 3])
    return numq(rng, 2, "Elections", "Terms of office", "easy", f"A President serves a term of 5 years. How many years is {t} full terms?", 5 * t, f"5 × {t} = {5 * t} years.")


def g_since(rng):
    ev = rng.choice([("Tanganyika became independent", 1961), ("the Union of Tanganyika and Zanzibar was formed", 1964), ("the Arusha Declaration was made", 1967)])
    y = rng.choice([1970, 1980, 1990, 2000, 2010, 2020])
    return numq(rng, 2, "History of Tanzania", "Timelines", "easy", f"How many years passed between the year {ev[0]} ({ev[1]}) and {y}?", y - ev[1], f"{y} − {ev[1]} = {y - ev[1]} years.")


def generate(rng, target):
    col = Collector("Civics", target)
    GENS = [g_majority, g_turnout, g_tax, g_budget, g_years, g_since]
    facts = []
    facts += pair_facts(rng, 2, "History of Tanzania", "National days", "medium", DATES, "On what date is {k} celebrated?", "Which day is celebrated on {v}?", fill=True,
                        tf_true="{k} is celebrated on {v}.", tf_false=True, expl="{k} is celebrated on {v}.", matching_prompt="Match each national day with its date.", matching_sets=2)
    facts += pair_facts(rng, 2, "History of Tanzania", "Key dates", "medium", [(k, v) for k, v in EVENTS if k != "The Zanzibar Revolution took place in"], "{k} which year?", None, tf_true=None, expl="{k} {v}.")
    facts.append(mcq(2, "History of Tanzania", "Key dates", "easy", "In which year did the Zanzibar Revolution take place?", "1964", ["1961", "1967", "1977"], "The Zanzibar Revolution took place on 12 January 1964.", rng))
    facts.append(mcq(2, "History of Tanzania", "Key dates", "easy", "In which year did Tanganyika become independent?", "1961", ["1964", "1962", "1967"], "Tanganyika became independent on 9 December 1961.", rng))
    facts.append(mcq(2, "History of Tanzania", "Key dates", "easy", "On what date did Tanganyika and Zanzibar unite to form the United Republic?", "26 April 1964", ["9 December 1961", "12 January 1964", "5 February 1967"],
                     "The Union was formed on 26 April 1964.", rng))
    facts.append(mcq(2, "History of Tanzania", "Arusha Declaration", "medium", "The Arusha Declaration of 1967 set out the policy of ____.", "socialism and self-reliance (Ujamaa)",
                     ["free-market capitalism", "military rule", "colonial administration"], "The Arusha Declaration announced the policy of Ujamaa and Self-Reliance.", rng))
    facts += pair_facts(rng, 3, "Leadership", "Presidents of Tanzania", "medium", PRESIDENTS, "Who was the {k} President of the United Republic of Tanzania?", "{v} was which President of Tanzania?",
                        fill=False, tf_true="{v} was the {k} President of the United Republic of Tanzania.", tf_false=True, expl="{v} was the {k} President of Tanzania.")
    facts += sentence_facts(rng, 1, "National symbols", "Symbols and national identity", "easy", "national symbol or fact", SYMBOLS, matching_sets=3)
    facts += sentence_facts(rng, 2, "Government", "Organs and institutions of government", "medium", "government body or office", GOVERNMENT, matching_sets=6)
    facts += sentence_facts(rng, 1, "Citizenship", "Civic concepts", "easy", "civic term", CONCEPTS, matching_sets=8)
    facts += sentence_facts(rng, 3, "Human rights", "Rights and freedoms", "medium", "right or freedom", RIGHTS, matching_sets=3)
    facts += sentence_facts(rng, 4, "International relations", "International organisations", "medium", "organisation", INTERNATIONAL, matching_sets=3)
    facts += sentence_facts(rng, 3, "Leadership", "Famous leaders", "medium", "leader", LEADERS, matching_sets=2)
    facts.append(order_facts(3, "Elections", "Election process", "easy", "Put these steps of an election in order.", DEMOCRACY_ORDER, "An election runs from announcement to campaigning, voting, counting, declaration and swearing in."))
    for f in facts:
        col.add(f)
    stall = {g: 0 for g in GENS}
    live, tries = list(GENS), 0
    while not col.full and live and tries < target * 60:
        tries += 1
        g = live[tries % len(live)]
        try:
            ok = col.add(g(rng))
        except (ZeroDivisionError, ValueError):
            ok = False
        stall[g] = 0 if ok else stall[g] + 1
        if stall[g] > 150:
            live.remove(g)
    return col.specs
