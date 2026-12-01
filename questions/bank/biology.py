"""Biology question bank. Fact tables are one-to-one (each answer belongs to one row); calculations are computed."""
from fractions import Fraction

from .core import Collector, pair_facts, sentence_facts, numq, mcq, tf, order_facts, matching

ORGANELLES = [("the nucleus", "controls the activities of the cell and contains the genetic material"), ("the cell membrane", "controls what enters and leaves the cell"),
              ("the mitochondria", "release energy from food during respiration"), ("the ribosomes", "make proteins"),
              ("the chloroplasts", "contain chlorophyll and carry out photosynthesis"), ("the cell wall", "gives a plant cell its fixed shape and support"),
              ("the vacuole", "stores cell sap in a plant cell"), ("the cytoplasm", "is the jelly-like substance where many chemical reactions take place")]

ORGAN_FUNCTIONS = [("the heart", "pumps blood around the body"), ("the lungs", "exchange oxygen and carbon dioxide with the blood"), ("the stomach", "churns food and begins the digestion of protein"),
                   ("the kidneys", "filter the blood and make urine"), ("the liver", "makes bile and breaks down harmful substances"), ("the small intestine", "absorbs digested food into the blood"),
                   ("the large intestine", "absorbs water from undigested food"), ("the brain", "coordinates the body's activities"), ("the pancreas", "makes insulin and digestive enzymes"),
                   ("the bladder", "stores urine"), ("the skin", "protects the body and helps control body temperature"), ("the gall bladder", "stores bile")]

NUTRIENTS = [("carbohydrates", "are the main source of energy in food"), ("proteins", "are needed for growth and repair of body tissues"), ("fats", "provide stored energy and insulate the body"),
             ("vitamin C", "prevents scurvy"), ("vitamin D", "helps the body absorb calcium for strong bones"), ("calcium", "is needed for strong bones and teeth"),
             ("iron", "is needed to make haemoglobin"), ("roughage (fibre)", "helps food move through the gut and prevents constipation"), ("iodine", "prevents goitre"),
             ("vitamin A", "is needed for good eyesight")]

DEFICIENCY = [("kwashiorkor", "protein"), ("scurvy", "vitamin C"), ("rickets", "vitamin D"), ("anaemia", "iron"), ("goitre", "iodine"), ("night blindness", "vitamin A")]

ENZYMES = [("amylase", "starch"), ("protease", "protein"), ("lipase", "fats")]

DISEASES = [("Malaria", "the female Anopheles mosquito"), ("Sleeping sickness", "the tsetse fly"), ("Cholera", "drinking water contaminated with faeces"), ("Dengue fever", "the Aedes mosquito"), ("Bilharzia (schistosomiasis)", "water snails"), ("Yellow fever", "the Aedes mosquito"), ("Tapeworm infection", "undercooked meat"),
            ("Ringworm", "direct contact with an infected person")]

DISEASE_FACTS = [("malaria", "is caused by a protozoan called Plasmodium"), ("cholera", "is caused by a bacterium"), ("HIV", "is a virus that weakens the immune system"),
                 ("tuberculosis", "is a bacterial disease that mainly affects the lungs"), ("measles", "is a viral disease with a skin rash"), ("tetanus", "is prevented by vaccination and caused by a bacterium in soil")]

PLANT_PARTS = [("the roots", "absorb water and mineral salts from the soil"), ("the stem", "supports the plant and transports water and food"), ("the leaf", "makes food by photosynthesis"),
               ("the xylem", "carries water and mineral salts up the plant"), ("the phloem", "carries manufactured food around the plant"), ("the stomata", "let gases enter and leave the leaf"),
               ("the guard cells", "open and close the stomata"), ("the flower", "is the reproductive organ of the plant"), ("the anther", "produces pollen"), ("the ovary", "contains the ovules and becomes the fruit")]

TERMS = [("photosynthesis", "is the process by which green plants make glucose using light, water and carbon dioxide"), ("respiration", "is the release of energy from food"),
         ("osmosis", "is the movement of water through a partially permeable membrane from dilute to concentrated solution"), ("diffusion", "is the movement of particles from a high to a low concentration"),
         ("transpiration", "is the loss of water vapour from the leaves of a plant"), ("excretion", "is the removal of waste products made by the body's chemical reactions"),
         ("germination", "is the start of growth of a seed into a seedling"), ("pollination", "is the transfer of pollen from an anther to a stigma"),
         ("digestion", "is the breakdown of large insoluble food molecules into small soluble ones"), ("homeostasis", "is the maintenance of a constant internal environment"),
         ("a habitat", "is the place where an organism lives"), ("an ecosystem", "is a community of living things and their environment working together"),
         ("a producer", "is an organism that makes its own food, usually a green plant"), ("a herbivore", "is an animal that eats only plants"), ("a carnivore", "is an animal that eats only other animals"),
         ("a decomposer", "is an organism that breaks down dead matter")]

CLASSIFY = [("a mammal", "has hair or fur and feeds its young on milk"), ("a bird", "has feathers and lays eggs with hard shells"), ("a fish", "has gills and fins"),
            ("an amphibian", "has moist skin and lives on land and in water"), ("an insect", "has six legs and three body parts"), ("a spider", "has eight legs and two body parts"),
            ("a reptile", "has dry scaly skin")]

SENSE = [("the eye", "detects light"), ("the ear", "detects sound and helps with balance"), ("the nose", "detects chemicals in the air as smell"), ("the tongue", "detects taste"),
         ("the skin", "detects touch, pressure and temperature"), ("the pupil", "controls the amount of light entering the eye"), ("the retina", "contains the light-sensitive cells"),
         ("the lens", "focuses light onto the retina")]

REPRO = [("the testis", "produces sperm"), ("the ovary", "produces egg cells"), ("the placenta", "passes food and oxygen from mother to foetus"), ("the uterus", "is where the foetus develops"),
         ("the sperm duct", "carries sperm from the testis"), ("the umbilical cord", "connects the foetus to the placenta")]

CIRCULATION = [("red blood cells", "carry oxygen"), ("white blood cells", "fight disease-causing microbes"), ("platelets", "help the blood to clot"), ("plasma", "is the liquid part of blood"),
               ("arteries", "carry blood away from the heart"), ("veins", "carry blood back to the heart and have valves"), ("capillaries", "are tiny vessels where substances are exchanged with the cells")]

ORDER_DIGESTIVE = ["mouth", "oesophagus", "stomach", "small intestine", "large intestine", "anus"]
ORDER_PLANT_LIFE = ["seed", "germination", "seedling", "mature plant", "flower", "fruit"]
ORDER_FOOD_CHAIN = [("grass", "grasshopper", "frog", "snake", "eagle"), ("maize", "mouse", "snake", "eagle"), ("algae", "tadpole", "fish", "heron")]


def g_magnification(rng):
    img = rng.choice([12, 18, 24, 30, 36, 45, 60, 72, 90])
    act = rng.choice([0.5, 1, 1.5, 2, 3, 4])
    m = Fraction(img) / Fraction(str(act))
    return numq(rng, 3, "Cells", "Microscope magnification", "medium",
                f"A cell has an actual length of {act} mm. In a drawing its length is {img} mm. Find the magnification (drawing length divided by actual length).",
                m, "Magnification = image size ÷ actual size.", plain=True)


def g_magnif_eye(rng):
    eye = rng.choice([4, 5, 8, 10, 12, 15])
    obj = rng.choice([4, 8, 10, 20, 40])
    return numq(rng, 3, "Cells", "Microscope magnification", "easy",
                f"A microscope has an eyepiece lens of ×{eye} and an objective lens of ×{obj}. What is the total magnification?",
                eye * obj, "Total magnification = eyepiece × objective.")


def g_punnett(rng):
    cases = [("Tt", "Tt", Fraction(1, 4), "homozygous recessive (tt)"), ("Tt", "tt", Fraction(1, 2), "homozygous recessive (tt)"), ("Tt", "Tt", Fraction(3, 4), "the dominant phenotype"),
             ("TT", "tt", Fraction(1, 1), "heterozygous (Tt)"), ("Tt", "TT", Fraction(1, 2), "heterozygous (Tt)"), ("Tt", "Tt", Fraction(1, 2), "heterozygous (Tt)"),
             ("Tt", "Tt", Fraction(1, 4), "homozygous dominant (TT)"), ("TT", "Tt", Fraction(1, 1), "the dominant phenotype"), ("tt", "tt", Fraction(1, 1), "homozygous recessive (tt)"),
             ("Tt", "tt", Fraction(1, 2), "the dominant phenotype")]
    a, b, p, what = rng.choice(cases)
    ca, cb = list(a), list(b)
    def count(w):
        n = 0
        for x in ca:
            for y in cb:
                g = "".join(sorted(x + y))  # 'Tt' sorts as 'Tt'
                if w.startswith("homozygous recessive") and g == "tt": n += 1
                elif w.startswith("homozygous dominant") and g == "TT": n += 1
                elif w.startswith("heterozygous") and g == "Tt": n += 1
                elif w.startswith("the dominant") and "T" in g: n += 1
        return Fraction(n, 4)
    p = count(what)
    options = ["0", "1/4", "1/2", "3/4", "1"]
    correct = {Fraction(0): "0", Fraction(1, 4): "1/4", Fraction(1, 2): "1/2", Fraction(3, 4): "3/4", Fraction(1): "1"}[p]
    wrong = [o for o in options if o != correct]
    rng.shuffle(wrong)
    return mcq(4, "Genetics", "Punnett squares", "hard",
               f"In pea plants, tall (T) is dominant to short (t). Two plants with genotypes {a} and {b} are crossed. What fraction of the offspring is expected to be {what}?",
               correct, wrong[:3], f"Cross {a} × {b}: the four possible offspring combinations give {correct} of the offspring as {what}.", rng)


def g_percent_change_pop(rng):
    n = rng.choice([200, 400, 500, 800, 1000, 2000])
    pct = rng.choice([10, 20, 25, 50])
    return numq(rng, 4, "Ecology", "Population growth", "medium",
                f"A population of {n} insects increases by {pct}%. What is the new population?", n + n * pct // 100, f"Increase = {pct}% of {n} = {n * pct // 100}; new population = {n + n * pct // 100}.")


def g_quadrat(rng):
    q = rng.choice([4, 5, 6, 8, 10])
    avg = rng.choice([3, 4, 5, 6, 8])
    area = rng.choice([100, 200, 400, 500])
    return numq(rng, 3, "Ecology", "Sampling with quadrats", "hard",
                f"The average number of daisies in a quadrat of area 1 m² is {avg}. Estimate the number of daisies in a field of area {area} m².", avg * area, f"{avg} × {area} = {avg * area}.")


def g_pulse(rng):
    c = rng.choice([30, 35, 40, 45])
    return numq(rng, 2, "Circulation", "Pulse rate", "easy", f"A student's pulse is counted as {c} beats in 30 seconds. What is the pulse rate in beats per minute?", c * 2, f"{c} × 2 = {c * 2} beats per minute.")


def g_chromosomes(rng):
    n = rng.choice([4, 8, 12, 23, 24])
    return numq(rng, 4, "Genetics", "Chromosomes", "medium", f"A gamete of an organism has {n} chromosomes. How many chromosomes are in a body cell of that organism?", n * 2,
                "Gametes are haploid; body cells are diploid, so double the number.")


def g_energy_pyramid(rng):
    e = rng.choice([1000, 2000, 5000, 10000])
    return numq(rng, 3, "Ecology", "Energy flow", "medium",
                f"Producers in a food chain contain {e} kJ of energy. About 10% is passed on to each next level. How much energy reaches the secondary consumer?", e // 100,
                f"Producers → primary consumer: {e // 10} kJ; then → secondary consumer: {e // 100} kJ.", unit="kJ")


def generate(rng, target):
    col = Collector("Biology", target)
    GENS = [g_magnification, g_magnif_eye, g_punnett, g_percent_change_pop, g_quadrat, g_pulse, g_chromosomes, g_energy_pyramid]
    facts = []
    facts += sentence_facts(rng, 1, "Cells", "Cell structure and function", "easy", "cell part", ORGANELLES, matching_sets=5)
    facts += sentence_facts(rng, 2, "Organ systems", "Functions of organs", "easy", "organ", ORGAN_FUNCTIONS, matching_sets=6)
    facts += sentence_facts(rng, 1, "Nutrition", "Food nutrients", "easy", "nutrient", NUTRIENTS, matching_sets=5)
    facts += pair_facts(rng, 2, "Nutrition", "Deficiency diseases", "medium", DEFICIENCY, "A lack of which nutrient causes {k}?", "A lack of {v} causes which deficiency disease?", fill=True,
                        tf_true="{k} is caused by a lack of {v}.", tf_false=True, expl="{k} is caused by a lack of {v}.", matching_prompt="Match each deficiency disease with the nutrient that is lacking.", matching_sets=2)
    facts += pair_facts(rng, 2, "Nutrition", "Digestive enzymes", "medium", ENZYMES, "Which food does {k} digest?", "Which enzyme digests {v}?", fill=True,
                        tf_true="{k} digests {v}.", tf_false=True, expl="{k} digests {v}.")
    facts += pair_facts(rng, 3, "Health and disease", "Transmission of diseases", "medium", DISEASES, "{k} is spread mainly by ____.", None,
                        tf_true="{k} is spread mainly by {v}.", tf_false=True, expl="{k} is spread mainly by {v}.", matching_prompt="Match each disease with how it is spread.", matching_sets=0)
    facts += sentence_facts(rng, 3, "Health and disease", "Causes of diseases", "medium", "disease", DISEASE_FACTS, matching_sets=0)
    facts += sentence_facts(rng, 2, "Plants", "Plant structure", "easy", "plant part", PLANT_PARTS, matching_sets=5)
    facts += sentence_facts(rng, 1, "Biological processes", "Key terms", "medium", "term", TERMS, matching_sets=6)
    facts += sentence_facts(rng, 1, "Classification", "Animal groups", "easy", "animal group", CLASSIFY, matching_sets=3)
    facts += sentence_facts(rng, 3, "Co-ordination", "Sense organs", "easy", "part of the body", SENSE, matching_sets=4)
    facts += sentence_facts(rng, 3, "Reproduction", "Human reproduction", "medium", "structure", REPRO, matching_sets=2)
    facts += sentence_facts(rng, 2, "Circulation", "Blood and blood vessels", "easy", "blood component or vessel", CIRCULATION, matching_sets=3)
    facts.append(order_facts(2, "Nutrition", "The alimentary canal", "medium", "Put these parts of the alimentary canal in the order that food passes through them.", ORDER_DIGESTIVE,
                             "Food passes from the mouth to the anus in this order."))
    facts.append(order_facts(1, "Plants", "Life cycle of a plant", "easy", "Put the stages of the life cycle of a flowering plant in order, starting with the seed.", ORDER_PLANT_LIFE,
                             "Seed, germination, seedling, mature plant, flower, fruit."))
    for chain in ORDER_FOOD_CHAIN:
        facts.append(order_facts(2, "Ecology", "Food chains", "easy", "Put this food chain in order, starting with the producer and ending with the top consumer.", list(chain),
                                 "Energy passes from the producer along the chain, to each consumer in turn."))
    for chain in ORDER_FOOD_CHAIN:
        facts.append(mcq(2, "Ecology", "Food chains", "easy", f"In the food chain {' → '.join(chain)}, which organism is the producer?", chain[0],
                         [c for c in chain[1:]][:3] if len(chain) >= 4 else None, "The producer makes its own food and starts the chain.", rng))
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
