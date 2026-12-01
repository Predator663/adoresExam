"""Geography question bank (physical, human, East Africa / Tanzania, map work). One-to-one tables + computed map/time questions."""
from fractions import Fraction

from .core import Collector, pair_facts, sentence_facts, numq, mcq, tf, order_facts

CAPITALS_AFRICA = [("Tanzania", "Dodoma"), ("Kenya", "Nairobi"), ("Uganda", "Kampala"), ("Rwanda", "Kigali"), ("Ethiopia", "Addis Ababa"), ("Egypt", "Cairo"), ("Nigeria", "Abuja"),
                   ("Ghana", "Accra"), ("Zambia", "Lusaka"), ("Zimbabwe", "Harare"), ("Malawi", "Lilongwe"), ("Mozambique", "Maputo"), ("Angola", "Luanda"), ("Namibia", "Windhoek"),
                   ("Botswana", "Gaborone"), ("Senegal", "Dakar"), ("Algeria", "Algiers"), ("Morocco", "Rabat"), ("Libya", "Tripoli"), ("Sudan", "Khartoum"), ("Somalia", "Mogadishu"),
                   ("the Democratic Republic of the Congo", "Kinshasa"), ("Madagascar", "Antananarivo")]
CAPITALS_WORLD = [("France", "Paris"), ("the United Kingdom", "London"), ("Germany", "Berlin"), ("Italy", "Rome"), ("Spain", "Madrid"), ("Japan", "Tokyo"), ("China", "Beijing"),
                  ("India", "New Delhi"), ("Brazil", "Brasília"), ("Canada", "Ottawa"), ("Australia", "Canberra"), ("the United States of America", "Washington, D.C."), ("Russia", "Moscow"),
                  ("Argentina", "Buenos Aires")]

PHYSICAL = [("Mount Kilimanjaro", "is the highest mountain in Africa"), ("Lake Victoria", "is the largest lake in Africa"), ("Lake Tanganyika", "is the deepest lake in Africa"),
            ("the River Nile", "is the longest river in Africa"), ("the Sahara", "is the largest hot desert in the world"), ("Mount Everest", "is the highest mountain in the world"),
            ("the Pacific Ocean", "is the largest ocean in the world"), ("Mount Kenya", "is the second highest mountain in Africa"), ("the Rufiji", "is the longest river wholly within Tanzania"),
            ("Ol Doinyo Lengai", "is an active volcano in northern Tanzania"), ("the Ngorongoro Crater", "is a large caldera formed when a volcano collapsed"),
            ("Victoria Falls", "is a waterfall on the Zambezi River"), ("the Serengeti", "is famous for the annual wildebeest migration"), ("the Kalahari", "is a semi-desert in southern Africa"),
            ("Mount Meru", "is a volcanic mountain near Arusha"), ("Zanzibar", "is an island in the Indian Ocean off the coast of Tanzania")]

LANDFORMS = [("a meander", "is a bend in a river"), ("an ox-bow lake", "is a curved lake formed when a meander is cut off"), ("a delta", "forms where a river deposits sediment at its mouth"),
             ("a V-shaped valley", "is formed by vertical erosion in the upper course of a river"), ("a waterfall", "forms where a river flows over a band of hard rock"),
             ("a flood plain", "is the flat land beside a river in its lower course that floods"), ("a tributary", "is a small river that joins a larger river"),
             ("a river mouth", "is the place where a river enters the sea"), ("a watershed", "is the high ground separating one river basin from another")]

ROCKS = [("igneous rocks", "are formed when molten magma cools and hardens"), ("sedimentary rocks", "are formed from layers of deposited material that are compressed"),
         ("metamorphic rocks", "are formed when existing rocks are changed by heat and pressure"), ("granite", "is an igneous rock"), ("sandstone", "is a sedimentary rock"),
         ("marble", "is a metamorphic rock formed from limestone"), ("a fossil", "is usually found in sedimentary rocks")]

WEATHER = [("a rain gauge", "measures rainfall"), ("a thermometer", "measures temperature"), ("a barometer", "measures air pressure"), ("an anemometer", "measures wind speed"),
           ("a wind vane", "shows wind direction"), ("a hygrometer", "measures humidity"), ("a Stevenson screen", "protects weather instruments from direct sunlight and rain"),
           ("a sunshine recorder", "measures the hours of bright sunshine")]

CLIMATE = [("relief rainfall", "occurs when moist air is forced to rise over mountains"), ("convectional rainfall", "occurs when the ground is heated and warm air rises and cools"),
           ("frontal rainfall", "occurs when warm air meets cold air and rises over it"), ("the equator", "is the line of latitude at 0°"), ("the Prime Meridian", "is the line of longitude at 0°"),
           ("the Tropic of Cancer", "is the line of latitude at 23½° north"), ("the Tropic of Capricorn", "is the line of latitude at 23½° south"),
           ("the Arctic Circle", "is the line of latitude at 66½° north"), ("a monsoon", "is a seasonal wind that changes direction between summer and winter"),
           ("climate", "is the average weather of a place over many years"), ("weather", "is the day-to-day condition of the atmosphere")]

TZ = [("Tanzanite", "is mined only in Tanzania near Mererani"), ("Gold", "is mined in Tanzania at Geita"), ("Diamonds", "are mined at Mwadui in Shinyanga"),
      ("Natural gas", "is found in southern Tanzania at Songo Songo and Mtwara"), ("Cloves", "are a major cash crop of Zanzibar and Pemba"), ("Dar es Salaam", "is the largest city and main port of Tanzania"),
      ("Mwanza", "is a major port on Lake Victoria"), ("Kigoma", "is a major port on Lake Tanganyika"), ("Dodoma", "is the capital city of Tanzania"),
      ("The TAZARA railway", "links Dar es Salaam with Zambia"), ("Julius Nyerere Hydropower Project", "is built on the Rufiji River"),
      ("The Ngorongoro Conservation Area", "is a World Heritage Site where people and wildlife live together")]

HUMAN = [("population density", "is the number of people per square kilometre"), ("migration", "is the movement of people from one place to another"),
         ("urbanisation", "is the growth in the proportion of people living in towns and cities"), ("birth rate", "is the number of live births per 1000 people in a year"),
         ("death rate", "is the number of deaths per 1000 people in a year"), ("a census", "is an official count of the population"), ("subsistence farming", "is growing food mainly for the farmer's own family"),
         ("commercial farming", "is growing crops or rearing animals mainly to sell"), ("irrigation", "is the artificial supply of water to crops"), ("deforestation", "is the clearing of forests"),
         ("afforestation", "is the planting of trees where there were none"), ("soil erosion", "is the removal of topsoil by wind or water"), ("conservation", "is the careful protection of natural resources"),
         ("a renewable resource", "is one that can be replaced naturally, such as solar energy"), ("a rural area", "is an area of countryside with farms and small settlements")]

MAPS = [("a contour line", "joins places of equal height above sea level"), ("a key", "explains the symbols used on a map"), ("a scale", "shows the relationship between map distance and real distance"),
        ("a compass", "is used to find direction"), ("a grid reference", "gives the position of a place using eastings and northings"), ("an atlas", "is a book of maps"),
        ("a photograph taken from directly above", "is called a vertical aerial photograph"), ("a bearing", "is a direction measured clockwise from north")]


def g_longitude_time(rng):
    d = rng.choice([15, 30, 45, 60, 75, 90, 105, 120])
    return numq(rng, 3, "Time", "Longitude and time", "medium", f"Two places are {d}° of longitude apart. What is the difference in local time between them in hours? (The Earth turns 15° each hour.)", d // 15,
                f"{d} ÷ 15 = {d // 15} hours.", unit="hours")


def g_gmt(rng):
    lon = rng.choice([15, 30, 45, 60, 75, 90])
    base = rng.choice([6, 8, 9, 10, 11])
    d = rng.choice(["east", "west"])
    t = base + lon // 15 if d == "east" else base - lon // 15
    if t <= 0 or t >= 24:
        raise ValueError
    h = lambda x: f"{x if x <= 12 else x - 12}:00 {'a.m.' if x < 12 else 'p.m.'}"
    return mcq(3, "Time", "Longitude and time", "hard", f"The time at longitude 0° is {h(base)} What is the local time at longitude {lon}° {d[0].upper()}?".replace("°  ", "° ") if False else
               f"The time at longitude 0° is {h(base)} What is the local time at longitude {lon}° {'E' if d == 'east' else 'W'}?",
               h(t), [h(x) for x in {base + lon // 15 if d == "west" else base - lon // 15, t + 1, t - 1} if 0 < x < 24 and x != t][:3] or None,
               f"Each 15° is 1 hour; places to the east are ahead of GMT and places to the west are behind.", rng)


def g_scale(rng):
    sc = rng.choice([10000, 20000, 25000, 50000, 100000])
    cm = rng.choice([2, 3, 4, 5, 6, 8, 10])
    km = Fraction(cm * sc, 100000)
    return numq(rng, 2, "Map work", "Scale and distance", "medium", f"A map has a scale of 1:{sc:,}. Two towns are {cm} cm apart on the map. What is the real distance between them in kilometres?".replace(",", " "), km,
                f"{cm} cm × {sc} = {cm * sc} cm = {fmtkm(km)} km.", unit="km")


def fmtkm(k):
    k = float(k)
    return str(int(k)) if k == int(k) else str(k)


def g_scale_rev(rng):
    sc = rng.choice([10000, 20000, 50000, 100000])
    km = rng.choice([1, 2, 3, 4, 5, 10])
    cm = Fraction(km * 100000, sc)
    return numq(rng, 2, "Map work", "Scale and distance", "hard", f"A map has a scale of 1:{sc}. A road is {km} km long. How long is the road on the map in centimetres?", cm,
                f"{km} km = {km * 100000} cm; ÷ {sc} = {fmtkm(cm)} cm.", unit="cm")


def g_density(rng):
    area = rng.choice([50, 100, 200, 250, 400, 500])
    dens = rng.choice([10, 20, 40, 60, 80, 120])
    return numq(rng, 2, "Population", "Population density", "easy", f"A district has {area * dens} people and an area of {area} km². What is its population density (people per km²)?", dens,
                f"{area * dens} ÷ {area} = {dens} people per km².")


def g_natural_increase(rng):
    b = rng.choice([30, 35, 38, 42, 45])
    d = rng.choice([8, 10, 12, 15])
    return numq(rng, 3, "Population", "Natural increase", "medium", f"A country has a birth rate of {b} per 1000 and a death rate of {d} per 1000. What is the natural increase per 1000 people?", b - d, f"{b} − {d} = {b - d}.")


def g_temp_range(rng):
    hi = rng.choice([24, 26, 28, 30, 32, 35])
    lo = rng.choice([10, 12, 14, 16, 18])
    return numq(rng, 1, "Weather and climate", "Temperature range", "easy", f"The highest temperature in a day was {hi}°C and the lowest was {lo}°C. What was the temperature range?", hi - lo, f"{hi} − {lo} = {hi - lo}°C.", unit="°C")


def g_mean_temp(rng):
    t = [rng.choice([20, 22, 24, 26, 28]) for _ in range(4)]
    s = sum(t)
    if s % 4:
        t[0] += 4 - s % 4
    return numq(rng, 1, "Weather and climate", "Mean temperature", "medium", f"The temperatures at four stations were {', '.join(str(x) for x in t[:-1])} and {t[-1]}°C. What is the mean temperature?", sum(t) // 4,
                f"{sum(t)} ÷ 4 = {sum(t) // 4}°C.", unit="°C")


def g_lapse(rng):
    h = rng.choice([1000, 2000, 3000, 4000])
    t0 = rng.choice([24, 26, 28, 30])
    drop = Fraction(13, 2) * h / 1000
    ans = t0 - drop
    return numq(rng, 3, "Weather and climate", "Temperature and altitude", "hard",
                f"The temperature at sea level is {t0}°C. Temperature falls by 6.5°C for every 1000 m of height. What is the temperature at {h} m above sea level?", ans,
                f"Fall = {fmtkm(drop)}°C; {t0} − {fmtkm(drop)} = {fmtkm(ans)}°C.", unit="°C")


def g_gradient(rng):
    v = rng.choice([50, 100, 150, 200])
    h = rng.choice([1000, 2000, 2500, 4000, 5000])
    return numq(rng, 3, "Map work", "Gradient", "hard", f"A road rises {v} m over a horizontal distance of {h} m. What is the gradient, written as 1 in n?", Fraction(h, v), f"{h} ÷ {v} = {fmtkm(Fraction(h, v))}, so the gradient is 1 in {fmtkm(Fraction(h, v))}.", plain=True)


def g_percent(rng):
    tot = rng.choice([200, 400, 500, 800, 1000, 2000])
    p = rng.choice([10, 20, 25, 40, 50])
    return numq(rng, 2, "Population", "Percentages", "medium", f"In a village of {tot} people, {p}% are under 15 years old. How many people are under 15?", tot * p // 100, f"{p}% of {tot} = {tot * p // 100}.")


def g_urban(rng):
    tot = rng.choice([200000, 400000, 500000, 800000])
    p = rng.choice([20, 25, 40, 50, 60])
    return numq(rng, 3, "Population", "Urbanisation", "medium", f"A region has {tot} people and {p}% of them live in towns. How many live in towns?", tot * p // 100, f"{p}% of {tot} = {tot * p // 100}.")


def generate(rng, target):
    col = Collector("Geography", target)
    GENS = [g_longitude_time, g_gmt, g_scale, g_scale_rev, g_density, g_natural_increase, g_temp_range, g_mean_temp, g_lapse, g_gradient, g_percent, g_urban]
    facts = []
    facts += pair_facts(rng, 1, "Africa", "Capital cities of Africa", "easy", CAPITALS_AFRICA, "What is the capital city of {k}?", "{v} is the capital city of which country?", fill=True,
                        tf_true="{v} is the capital city of {k}.", tf_false=True, expl="The capital city of {k} is {v}.", matching_prompt="Match each country with its capital city.", matching_sets=8,
                        left_title="Country", right_title="Capital city")
    facts += pair_facts(rng, 2, "World geography", "Capital cities of the world", "medium", CAPITALS_WORLD, "What is the capital city of {k}?", "{v} is the capital city of which country?", fill=True,
                        tf_true="{v} is the capital city of {k}.", tf_false=True, expl="The capital city of {k} is {v}.", matching_prompt="Match each country with its capital city.", matching_sets=5,
                        left_title="Country", right_title="Capital city")
    facts += sentence_facts(rng, 1, "Physical geography", "Famous natural features", "easy", "natural feature", PHYSICAL, matching_sets=5)
    facts += sentence_facts(rng, 3, "Rivers", "River landforms", "medium", "river term", LANDFORMS, matching_sets=3)
    facts += sentence_facts(rng, 2, "Rocks", "Types of rock", "medium", "rock term", ROCKS, matching_sets=0)
    facts += sentence_facts(rng, 1, "Weather and climate", "Weather instruments", "easy", "weather instrument", WEATHER, matching_sets=4)
    facts += sentence_facts(rng, 2, "Weather and climate", "Climate terms and rainfall", "medium", "term", CLIMATE, matching_sets=4)
    facts += sentence_facts(rng, 3, "Tanzania", "Resources and places in Tanzania", "medium", "place or resource", TZ, matching_sets=4)
    facts += sentence_facts(rng, 2, "Population and resources", "Human geography terms", "medium", "term", HUMAN, matching_sets=6)
    facts += sentence_facts(rng, 1, "Map work", "Map reading terms", "easy", "map term", MAPS, matching_sets=3)
    facts.append(order_facts(2, "Physical geography", "Layers of the Earth", "easy", "Put the layers of the Earth in order, starting from the outside.", ["crust", "mantle", "outer core", "inner core"],
                             "From the surface inwards: crust, mantle, outer core, inner core."))
    facts.append(order_facts(2, "Rivers", "Course of a river", "easy", "Put these parts of a river in order, from its source to the sea.", ["source", "upper course", "middle course", "lower course", "mouth"],
                             "A river flows from its source through its upper, middle and lower courses to its mouth."))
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
