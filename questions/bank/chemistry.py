"""Chemistry, Forms 1 to 4. Calculations use the relative atomic masses written in AR below; facts come from hand-written tables."""
from fractions import Fraction
from math import gcd

from .core import Collector, fmt, matching, mcq, numq, order_facts, pair_facts, sentence_facts, sub, tf

AR = {"H": 1, "C": 12, "N": 14, "O": 16, "Na": 23, "Mg": 24, "Al": 27, "S": 32, "Cl": 35.5, "K": 39, "Ca": 40, "Fe": 56, "Zn": 65}

# name, display formula, atoms
COMPOUNDS = [("water", "H₂O", {"H": 2, "O": 1}), ("carbon dioxide", "CO₂", {"C": 1, "O": 2}), ("sodium chloride", "NaCl", {"Na": 1, "Cl": 1}), ("calcium carbonate", "CaCO₃", {"Ca": 1, "C": 1, "O": 3}),
             ("sulphuric acid", "H₂SO₄", {"H": 2, "S": 1, "O": 4}), ("sodium hydroxide", "NaOH", {"Na": 1, "O": 1, "H": 1}), ("hydrochloric acid", "HCl", {"H": 1, "Cl": 1}), ("ammonia", "NH₃", {"N": 1, "H": 3}),
             ("methane", "CH₄", {"C": 1, "H": 4}), ("magnesium oxide", "MgO", {"Mg": 1, "O": 1}), ("calcium hydroxide", "Ca(OH)₂", {"Ca": 1, "O": 2, "H": 2}), ("aluminium oxide", "Al₂O₃", {"Al": 2, "O": 3}),
             ("iron(III) oxide", "Fe₂O₃", {"Fe": 2, "O": 3}), ("potassium nitrate", "KNO₃", {"K": 1, "N": 1, "O": 3}), ("sodium carbonate", "Na₂CO₃", {"Na": 2, "C": 1, "O": 3}), ("zinc oxide", "ZnO", {"Zn": 1, "O": 1}),
             ("nitric acid", "HNO₃", {"H": 1, "N": 1, "O": 3}), ("calcium oxide", "CaO", {"Ca": 1, "O": 1}), ("magnesium chloride", "MgCl₂", {"Mg": 1, "Cl": 2}), ("potassium hydroxide", "KOH", {"K": 1, "O": 1, "H": 1}),
             ("glucose", "C₆H₁₂O₆", {"C": 6, "H": 12, "O": 6}), ("ethanol", "C₂H₅OH", {"C": 2, "H": 6, "O": 1}), ("sodium sulphate", "Na₂SO₄", {"Na": 2, "S": 1, "O": 4}), ("zinc chloride", "ZnCl₂", {"Zn": 1, "Cl": 2})]


def mr(atoms):
    return sum(AR[s] * n for s, n in atoms.items())


def _t(rng, form, topic, sub_, diff, prompt, ans, expl, **kw):
    return numq(rng, form, topic, sub_, diff, prompt, ans, expl, **kw)


ARTXT = "(Relative atomic masses: " + ", ".join(f"{k} = {fmt(v)}" for k, v in AR.items()) + ")"


def _ar(atoms):
    return "(" + ", ".join(f"{s} = {fmt(AR[s])}" for s in atoms) + ")"


def g_mr(rng):
    name, f, at = rng.choice(COMPOUNDS)
    return _t(rng, 3, "Mole concept", "Relative molecular mass", "medium", f"Calculate the relative molecular (formula) mass of {name}, {f}. {_ar(at)}", Fraction(mr(at)).limit_denominator(10), f"Add the relative atomic masses of all the atoms in {f}.", tol=0.1)


def g_moles(rng):
    name, f, at = rng.choice(COMPOUNDS)
    M = mr(at)
    n = rng.choice([Fraction(1, 10), Fraction(1, 4), Fraction(1, 2), 1, 2, 3, 5, Fraction(3, 2), Fraction(1, 5)])
    m = Fraction(M).limit_denominator(10) * Fraction(n)
    k = rng.randint(0, 1)
    if k == 0:
        return _t(rng, 3, "Mole concept", "Moles and mass", "hard", f"How many moles are there in {fmt(m)} g of {name}, {f}? {_ar(at)}", Fraction(n), "moles = mass / molar mass.", unit="mol", tol=0.01)
    return _t(rng, 3, "Mole concept", "Moles and mass", "hard", f"What is the mass of {fmt(float(n))} mol of {name}, {f}? {_ar(at)} (in grams)", m, "mass = moles × molar mass.", unit="g", tol=0.1)


def g_percent_comp(rng):
    name, f, at = rng.choice(COMPOUNDS)
    el = rng.choice(list(at))
    pct = Fraction(AR[el] * at[el] * 100).limit_denominator(1000) / Fraction(mr(at)).limit_denominator(10)
    ans = round(float(pct), 1)
    return _t(rng, 4, "Mole concept", "Percentage composition", "hard", f"Find the percentage by mass of {el} in {name}, {f}. {_ar(at)} (1 decimal place)", ans, "% = (Ar × number of atoms / Mr) × 100.", unit="%", tol=0.1)


def g_conc(rng):
    n, V = rng.choice([Fraction(1, 10), Fraction(1, 5), Fraction(1, 2), 1, 2, Fraction(3, 2)]), rng.choice([Fraction(1, 4), Fraction(1, 2), 1, 2, 5])
    c = Fraction(n) / V
    if rng.random() < 0.5:
        return _t(rng, 4, "Solutions", "Concentration", "hard", f"{fmt(float(n))} mol of a solute is dissolved to make {fmt(float(V))} dm³ of solution. Find the concentration (mol/dm³).", c, "concentration = moles / volume.", unit="mol/dm³", tol=0.01)
    return _t(rng, 4, "Solutions", "Concentration", "hard", f"How many moles of solute are in {fmt(float(V))} dm³ of a {fmt(float(c))} mol/dm³ solution?", Fraction(n), "moles = concentration × volume.", unit="mol", tol=0.01)


def g_gas_vol(rng):
    n = rng.choice([Fraction(1, 2), 1, 2, 3, Fraction(1, 4), 5])
    return _t(rng, 4, "Mole concept", "Molar volume of gases", "hard", f"What volume does {fmt(float(n))} mol of any gas occupy at room temperature and pressure? (1 mole of gas occupies 24 dm³ at r.t.p.) in dm³", 24 * Fraction(n), "volume = moles × 24 dm³.", unit="dm³", tol=0.1)


def g_atom(rng):
    Z, A, el = rng.choice([(3, 7, "lithium"), (6, 12, "carbon"), (7, 14, "nitrogen"), (8, 16, "oxygen"), (9, 19, "fluorine"), (11, 23, "sodium"), (12, 24, "magnesium"), (13, 27, "aluminium"),
                           (15, 31, "phosphorus"), (16, 32, "sulphur"), (19, 39, "potassium"), (20, 40, "calcium")])
    k = rng.randint(0, 2)
    if k == 0:
        return _t(rng, 1, "Atomic structure", "Protons, neutrons and electrons", "easy", f"An atom of {el} has atomic number {Z} and mass number {A}. How many neutrons does it have?", A - Z, "neutrons = mass number - atomic number.")
    if k == 1:
        return _t(rng, 1, "Atomic structure", "Protons, neutrons and electrons", "easy", f"A neutral atom of {el} has atomic number {Z}. How many electrons does it have?", Z, "In a neutral atom, electrons = protons = atomic number.")
    return _t(rng, 1, "Atomic structure", "Protons, neutrons and electrons", "easy", f"An atom of {el} has {Z} protons and {A - Z} neutrons. What is its mass number?", A, "mass number = protons + neutrons.")


def _arr(z):
    if z <= 2:
        return [z]
    if z <= 10:
        return [2, z - 2]
    if z <= 18:
        return [2, 8, z - 10]
    return [2, 8, 8, z - 18]


NAMES = ["hydrogen", "helium", "lithium", "beryllium", "boron", "carbon", "nitrogen", "oxygen", "fluorine", "neon", "sodium", "magnesium", "aluminium", "silicon", "phosphorus", "sulphur", "chlorine", "argon",
         "potassium", "calcium"]
SYMB = ["H", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne", "Na", "Mg", "Al", "Si", "P", "S", "Cl", "Ar", "K", "Ca"]


def g_config(rng):
    z = rng.randint(3, 20)
    ans = ",".join(map(str, _arr(z)))
    wrong = set()
    for dz in (1, -1, 2, -2):
        if 1 <= z + dz <= 20:
            wrong.add(",".join(map(str, _arr(z + dz))))
    wrong.discard(ans)
    return mcq(1, "Atomic structure", "Electron arrangement", "medium", f"What is the electron arrangement of {NAMES[z - 1]} (atomic number {z})?", ans, sorted(wrong), f"Fill the shells 2, 8, 8, 2: {ans}.", rng)


def g_group(rng):
    z = rng.choice([3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17, 19, 20])
    arr = _arr(z)
    ans = arr[-1]
    return _t(rng, 2, "Periodic table", "Groups and periods", "medium", f"Atomic number {z} gives the electron arrangement {','.join(map(str, arr))}. How many electrons are in its outer shell?", ans, "The last number is the outer shell.")


def g_period(rng):
    z = rng.choice([3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17, 19, 20])
    arr = _arr(z)
    return _t(rng, 2, "Periodic table", "Groups and periods", "medium", f"An element has the electron arrangement {','.join(map(str, arr))}. In which period of the periodic table is it?", len(arr), "The number of shells = the period number.")


def g_ph(rng):
    n = rng.randint(1, 13)
    kind = "acidic" if n < 7 else "alkaline" if n > 7 else "neutral"
    k = rng.randint(0, 1)
    if k == 0 and n != 7:
        return mcq(2, "Acids and bases", "pH scale", "easy", f"A solution has pH {n}. What kind of solution is it?", kind, [x for x in ("acidic", "alkaline", "neutral", "a salt") if x != kind][:3], "pH below 7 is acidic; above 7 is alkaline; 7 is neutral.", rng)
    return _t(rng, 4, "Acids and bases", "pH scale", "hard", f"The hydrogen ion concentration of a solution is 1 × 10{'⁻' + str(n).translate(str.maketrans('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹'))} mol/dm³. What is its pH?", n, "pH = -log[H⁺].")


def _lcm(a, b):
    return a * b // gcd(a, b)


CATIONS = [("sodium", "Na", 1), ("potassium", "K", 1), ("magnesium", "Mg", 2), ("calcium", "Ca", 2), ("zinc", "Zn", 2), ("aluminium", "Al", 3), ("hydrogen", "H", 1)]
ANIONS = [("chloride", "Cl", 1, False), ("oxide", "O", 2, False), ("hydroxide", "OH", 1, True), ("nitrate", "NO₃", 1, True), ("sulphate", "SO₄", 2, True), ("carbonate", "CO₃", 2, True)]


def formula(cat, an):
    _, cs, cc = cat
    _, asym, ac, poly = an
    L = _lcm(cc, ac)
    nc, na = L // cc, L // ac
    c = cs + (sub(nc) if nc > 1 else "")
    a = (f"({asym})" if poly and na > 1 else asym) + (sub(na) if na > 1 else "")
    return c + a


def g_formula(rng):
    cat, an = rng.choice(CATIONS), rng.choice(ANIONS)
    if cat[1] == "H" and an[0] in ("oxide", "hydroxide", "carbonate"):
        return None  # water, and the acids that are not simple compounds, are left out
    if cat[1] == "Al" and an[0] == "carbonate":
        return None
    right = formula(cat, an)
    wrong = set()
    for c2, a2 in ((rng.choice(CATIONS), an), (cat, rng.choice(ANIONS)), (rng.choice(CATIONS), rng.choice(ANIONS))):
        f = formula(c2, a2)
        if f != right:
            wrong.add(f)
    # a common slip: forget to swap the charges
    wrong.add(cat[1] + (sub(cat[2]) if cat[2] > 1 else "") + an[1])
    wrong.discard(right)
    return mcq(3, "Chemical bonding", "Formulae of ionic compounds", "hard", f"What is the formula of {cat[0]} {an[0]}? ({cat[0].capitalize()} forms a {cat[1]} ion of charge {cat[2]}+; the {an[0]} ion has charge {an[2]}-.)", right, sorted(wrong), "Balance the charges: the total positive charge equals the total negative charge.", rng)


EQUATIONS = [  # (reactants, products) as [(coefficient, formula)]
    ([(2, "H₂"), (1, "O₂")], [(2, "H₂O")]), ([(1, "N₂"), (3, "H₂")], [(2, "NH₃")]), ([(2, "Mg"), (1, "O₂")], [(2, "MgO")]), ([(1, "CH₄"), (2, "O₂")], [(1, "CO₂"), (2, "H₂O")]),
    ([(2, "Na"), (2, "H₂O")], [(2, "NaOH"), (1, "H₂")]), ([(1, "CaCO₃")], [(1, "CaO"), (1, "CO₂")]), ([(4, "Al"), (3, "O₂")], [(2, "Al₂O₃")]), ([(1, "Zn"), (2, "HCl")], [(1, "ZnCl₂"), (1, "H₂")]),
    ([(2, "KClO₃")], [(2, "KCl"), (3, "O₂")]), ([(1, "C₃H₈"), (5, "O₂")], [(3, "CO₂"), (4, "H₂O")]), ([(2, "H₂O₂")], [(2, "H₂O"), (1, "O₂")]), ([(1, "Fe₂O₃"), (3, "CO")], [(2, "Fe"), (3, "CO₂")]),
    ([(2, "NaOH"), (1, "H₂SO₄")], [(1, "Na₂SO₄"), (2, "H₂O")]), ([(1, "CaCO₃"), (2, "HCl")], [(1, "CaCl₂"), (1, "H₂O"), (1, "CO₂")]), ([(2, "C₂H₆"), (7, "O₂")], [(4, "CO₂"), (6, "H₂O")]),
    ([(4, "Fe"), (3, "O₂")], [(2, "Fe₂O₃")]), ([(1, "Mg"), (2, "HCl")], [(1, "MgCl₂"), (1, "H₂")]), ([(2, "Ca"), (1, "O₂")], [(2, "CaO")])]


def g_balance(rng):
    r, p = rng.choice(EQUATIONS)
    skeleton = " + ".join(f for _, f in r) + " → " + " + ".join(f for _, f in p)
    sp = rng.choice(r + p)
    return _t(rng, 3, "Chemical equations", "Balancing equations", "hard", f"Balance this equation: {skeleton}. What is the coefficient of {sp[1]} in the balanced equation?", sp[0], "Count the atoms of each element on both sides and adjust the coefficients.")


# ----------------------------------------------------------------------------- facts
SYMBOLS = list(zip(NAMES, SYMB)) + [("iron", "Fe"), ("copper", "Cu"), ("zinc", "Zn"), ("silver", "Ag"), ("gold", "Au"), ("lead", "Pb"), ("mercury", "Hg"), ("tin", "Sn")]
ATOMIC_NO = [(n, str(i)) for i, n in enumerate(NAMES, 1)]

FORMULAE = [(n, f) for n, f, _ in COMPOUNDS if n not in ("glucose", "ethanol")]

GAS_TESTS = [("hydrogen", "burns with a 'pop' sound when a lighted splint is placed in it"), ("oxygen", "relights a glowing splint"), ("carbon dioxide", "turns limewater milky"),
             ("ammonia", "turns damp red litmus paper blue and has a sharp smell"), ("chlorine", "bleaches damp litmus paper"), ("sulphur dioxide", "turns acidified potassium dichromate from orange to green")]

SEPARATION = [("filtration", "separates an insoluble solid from a liquid"), ("evaporation", "obtains a dissolved solid from its solution by heating away the solvent"),
              ("simple distillation", "obtains a pure solvent from a solution"), ("fractional distillation", "separates a mixture of miscible liquids with different boiling points"),
              ("chromatography", "separates substances such as the coloured dyes in ink"), ("using a magnet", "separates iron filings from sulphur powder"),
              ("using a separating funnel", "separates two liquids that do not mix, such as oil and water"), ("sublimation", "separates a solid that turns directly into a gas from one that does not, such as ammonium chloride from sand")]

INDICATORS = [("litmus paper in an acid", "turns red"), ("litmus paper in an alkali", "turns blue"), ("phenolphthalein in an alkali", "turns pink"), ("phenolphthalein in an acid", "stays colourless"),
              ("methyl orange in an acid", "turns red"), ("methyl orange in an alkali", "turns yellow")]
# the indicator table repeats colours (red twice, ...) so it is turned into one-to-one sentences below instead

ALLOYS = [("brass", "is an alloy of copper and zinc"), ("bronze", "is an alloy of copper and tin"), ("steel", "is an alloy of iron and a small amount of carbon"), ("solder", "is an alloy of tin and lead"),
          ("stainless steel", "is an alloy of iron, chromium and nickel")]

GROUPS = [("Group 1 elements", "are called the alkali metals"), ("Group 2 elements", "are called the alkaline earth metals"), ("Group 7 elements", "are called the halogens"),
          ("Group 0 elements", "are called the noble gases and are very unreactive"), ("the elements between Group 2 and Group 3", "are called the transition metals")]

ACIDS = [("hydrochloric acid", "HCl"), ("sulphuric acid", "H₂SO₄"), ("nitric acid", "HNO₃"), ("ethanoic acid", "CH₃COOH"), ("carbonic acid", "H₂CO₃")]

BONDING = [("an ionic bond", "is formed by the transfer of electrons from a metal atom to a non-metal atom"), ("a covalent bond", "is formed when atoms share pairs of electrons"),
           ("a metallic bond", "is the attraction between positive metal ions and a sea of free electrons"), ("a cation", "is a positively charged ion"), ("an anion", "is a negatively charged ion"),
           ("an isotope", "is an atom of the same element with a different number of neutrons"), ("the atomic number", "is the number of protons in the nucleus of an atom"), ("the mass number", "is the total number of protons and neutrons in a nucleus")]

REACTIONS = [("an exothermic reaction", "gives out heat to the surroundings"), ("an endothermic reaction", "takes in heat from the surroundings"), ("oxidation", "is the gain of oxygen or the loss of electrons"),
             ("reduction", "is the loss of oxygen or the gain of electrons"), ("neutralisation", "is the reaction of an acid with a base to form a salt and water"), ("a catalyst", "speeds up a reaction and is not used up"),
             ("combustion", "is burning a substance in oxygen and giving out heat and light"), ("decomposition", "is the breaking down of one compound into simpler substances")]

ORGANIC = [("methane", "CH₄"), ("ethane", "C₂H₆"), ("propane", "C₃H₈"), ("butane", "C₄H₁₀"), ("ethene", "C₂H₄"), ("ethanol", "C₂H₅OH")]


INDICATOR_WRONG = {"litmus paper in an acid": ["turns blue", "turns green", "turns yellow"], "litmus paper in an alkali": ["turns red", "turns yellow", "turns green"],
                   "phenolphthalein in an alkali": ["stays colourless", "turns blue", "turns yellow"], "phenolphthalein in an acid": ["turns pink", "turns blue", "turns yellow"],
                   "methyl orange in an acid": ["turns blue", "turns green", "stays colourless"], "methyl orange in an alkali": ["turns blue", "turns green", "stays colourless"]}


def indicator_facts(rng):
    out = []
    for s, p in INDICATORS:
        others = [x for x in INDICATORS if x[0] != s]
        out.append(tf(2, "Acids and bases", "Indicators", "easy", f"{s[0].upper() + s[1:]} {p}.", True, f"{s} {p}."))
        wrong = INDICATOR_WRONG[s]
        out.append(mcq(2, "Acids and bases", "Indicators", "easy", f"What colour change is seen with {s}?", p, wrong[:3], f"{s} {p}.", rng))
        out.append(tf(2, "Acids and bases", "Indicators", "easy", f"{s[0].upper() + s[1:]} {rng.choice(wrong)}.", False, f"{s} {p}."))
    return out


def generate(rng, target):
    col = Collector("Chemistry", target)
    GENS = [g_mr, g_moles, g_percent_comp, g_conc, g_gas_vol, g_atom, g_config, g_group, g_period, g_ph, g_formula, g_balance]
    facts = []
    facts += pair_facts(rng, 1, "Atomic structure", "Symbols of elements", "easy", SYMBOLS, "What is the chemical symbol of {k}?", "Which element has the symbol {v}?", fill=True,
                        tf_true="The chemical symbol of {k} is {v}.", tf_false=True, expl="{k} has the symbol {v}.", matching_prompt="Match each element with its chemical symbol.", matching_sets=8)
    facts += pair_facts(rng, 1, "Atomic structure", "Atomic numbers", "medium", ATOMIC_NO, "What is the atomic number of {k}?", "Which element has atomic number {v}?", fill=True,
                        tf_true="The atomic number of {k} is {v}.", tf_false=True, expl="{k} has atomic number {v}.", matching_prompt="Match each element with its atomic number.", matching_sets=6)
    facts += pair_facts(rng, 2, "Chemical formulae", "Formulae of compounds", "medium", FORMULAE, "What is the chemical formula of {k}?", "Which compound has the formula {v}?", fill=True,
                        tf_true="The chemical formula of {k} is {v}.", tf_false=True, expl="The formula of {k} is {v}.", matching_prompt="Match each compound with its formula.", matching_sets=8)
    facts += pair_facts(rng, 2, "Acids and bases", "Common acids", "easy", ACIDS, "What is the formula of {k}?", "Which acid has the formula {v}?", fill=False, tf_true="The formula of {k} is {v}.", tf_false=True,
                        expl="{k} is {v}.", matching_prompt="Match each acid with its formula.", matching_sets=3)
    facts += pair_facts(rng, 4, "Organic chemistry", "Alkanes, alkenes and alcohols", "medium", ORGANIC, "What is the formula of {k}?", "Which compound has the formula {v}?", fill=False, tf_true="The formula of {k} is {v}.", tf_false=True,
                        expl="{k} is {v}.", matching_prompt="Match each organic compound with its formula.", matching_sets=2)
    facts += sentence_facts(rng, 2, "Laboratory work", "Tests for gases", "medium", "gas", GAS_TESTS, matching_sets=3)
    facts += sentence_facts(rng, 1, "Separation of mixtures", "Methods of separation", "medium", "method of separation", SEPARATION, matching_sets=4)
    facts += sentence_facts(rng, 2, "Metals", "Alloys", "easy", "alloy", ALLOYS, matching_sets=2)
    facts += sentence_facts(rng, 2, "Periodic table", "Groups of the periodic table", "easy", "group of elements", GROUPS, matching_sets=0)
    facts += sentence_facts(rng, 3, "Chemical bonding", "Bonding and atomic terms", "medium", "term", BONDING, matching_sets=3)
    facts += sentence_facts(rng, 3, "Chemical reactions", "Types of reactions", "medium", "type of reaction or term", REACTIONS, matching_sets=3)
    facts += indicator_facts(rng)
    facts.append(order_facts(2, "Periodic table", "Reactivity series", "medium", "Arrange these metals from the MOST reactive to the LEAST reactive.", ["potassium", "sodium", "calcium", "magnesium", "zinc", "iron", "copper"],
                             "Reactivity series: K, Na, Ca, Mg, Al, Zn, Fe, Pb, H, Cu, Ag, Au."))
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
