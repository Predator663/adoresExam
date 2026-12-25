"""Physics, Forms 1 to 4. Calculations are computed (g = 10 N/kg unless the question says otherwise); facts come from the tables below."""
from fractions import Fraction

from .core import Collector, fmt, matching, mcq, numq, order_facts, pair_facts, sentence_facts, sup, tf


def _t(rng, form, topic, sub_, diff, prompt, ans, expl, **kw):
    return numq(rng, form, topic, sub_, diff, prompt, ans, expl, **kw)


def g_speed(rng):
    s, t = rng.randint(2, 30), rng.randint(2, 20)
    d = s * t
    k = rng.randint(0, 2)
    if k == 0:
        return _t(rng, 2, "Motion", "Speed", "easy", f"A runner covers {d} m in {t} s. Calculate the average speed in m/s.", Fraction(d, t), "speed = distance / time.", unit="m/s", tol=0.01)
    if k == 1:
        return _t(rng, 2, "Motion", "Speed", "easy", f"A car moves at a steady speed of {s} m/s for {t} s. How far does it travel (m)?", s * t, "distance = speed × time.", unit="m")
    return _t(rng, 2, "Motion", "Speed", "easy", f"A cyclist moving at {s} m/s covers {s * t} m. How long does it take (s)?", t, "time = distance / speed.", unit="s")


def g_accel(rng):
    u, a, t = rng.randint(0, 20), rng.randint(1, 9), rng.randint(2, 12)
    v = u + a * t
    k = rng.randint(0, 2)
    if k == 0:
        return _t(rng, 2, "Motion", "Acceleration", "medium", f"A car's speed rises from {u} m/s to {v} m/s in {t} s. Find its acceleration in m/s{sup(2)}.", a, "a = (v - u)/t.", unit=f"m/s{sup(2)}")
    if k == 1:
        return _t(rng, 2, "Motion", "Equations of motion", "medium", f"A body starts with a speed of {u} m/s and accelerates at {a} m/s{sup(2)} for {t} s. Find its final speed (m/s).", v, "v = u + at.", unit="m/s")
    return _t(rng, 3, "Motion", "Equations of motion", "hard", f"A body starts from rest and accelerates uniformly at {a} m/s{sup(2)} for {t} s. How far does it travel (m)?", Fraction(a * t * t, 2), "s = ut + ½at² with u = 0.", unit="m", tol=0.01)


def g_newton(rng):
    m, a = rng.randint(2, 60), rng.randint(1, 9)
    k = rng.randint(0, 2)
    if k == 0:
        return _t(rng, 2, "Forces", "Newton's second law", "easy", f"A force acts on a mass of {m} kg and gives it an acceleration of {a} m/s{sup(2)}. Find the force (N).", m * a, "F = ma.", unit="N")
    if k == 1:
        return _t(rng, 2, "Forces", "Newton's second law", "medium", f"A resultant force of {m * a} N acts on a body of mass {m} kg. Find its acceleration in m/s{sup(2)}.", a, "a = F/m.", unit=f"m/s{sup(2)}")
    return _t(rng, 2, "Forces", "Weight and mass", "easy", f"Find the weight of a body of mass {m} kg. (g = 10 N/kg)", m * 10, "W = mg.", unit="N")


def g_density(rng):
    V, rho = rng.randint(2, 50), rng.choice([800, 1000, 1200, 2700, 7800, 11300])
    m = rho * V / 1000
    k = rng.randint(0, 1)
    if k == 0:
        return _t(rng, 1, "Matter", "Density", "medium", f"A block has a mass of {fmt(m)} kg and a volume of {fmt(Fraction(V, 1000))} m³. Find its density in kg/m³.", rho, "density = mass / volume.", unit=f"kg/m{sup(3)}")
    return _t(rng, 1, "Matter", "Density", "medium", f"A liquid has a density of {rho} kg/m³. What is the mass of {fmt(Fraction(V, 1000))} m³ of it (kg)?", Fraction(rho * V, 1000), "mass = density × volume.", unit="kg", tol=0.01)


def g_pressure(rng):
    F, A = rng.choice([20, 50, 100, 200, 400, 600, 1000]), rng.choice([2, 4, 5, 10, 20, 25, 50])
    k = rng.randint(0, 1)
    if k == 0:
        return _t(rng, 2, "Pressure", "Pressure on a surface", "medium", f"A force of {F} N acts on an area of {A} m². Find the pressure in pascals.", Fraction(F, A), "P = F/A.", unit="Pa", tol=0.01)
    h = rng.randint(2, 40)
    return _t(rng, 2, "Pressure", "Pressure in liquids", "hard", f"Find the pressure due to water at a depth of {h} m. (density of water = 1000 kg/m³, g = 10 N/kg) in pascals", 1000 * 10 * h, "P = ρgh.", unit="Pa")


def g_work(rng):
    F, d, t = rng.randint(5, 200), rng.randint(2, 30), rng.randint(2, 20)
    k = rng.randint(0, 2)
    if k == 0:
        return _t(rng, 2, "Work, energy and power", "Work", "easy", f"A force of {F} N moves a body {d} m in the direction of the force. How much work is done (J)?", F * d, "W = F × d.", unit="J")
    if k == 1:
        return _t(rng, 2, "Work, energy and power", "Power", "medium", f"A machine does {F * d * t} J of work in {t} s. Find its power in watts.", F * d, "P = W/t.", unit="W")
    m, h = rng.randint(2, 80), rng.randint(2, 30)
    return _t(rng, 2, "Work, energy and power", "Potential energy", "medium", f"Find the gain in potential energy of a {m} kg mass raised through {h} m. (g = 10 N/kg)", m * 10 * h, "PE = mgh.", unit="J")


def g_ke(rng):
    m, v = rng.choice([2, 4, 6, 8, 10, 20, 50]), rng.randint(2, 20)
    return _t(rng, 3, "Work, energy and power", "Kinetic energy", "medium", f"Find the kinetic energy of a {m} kg body moving at {v} m/s.", Fraction(m * v * v, 2), "KE = ½mv².", unit="J", tol=0.01)


def g_momentum(rng):
    m, v = rng.randint(2, 50), rng.randint(2, 30)
    return _t(rng, 3, "Forces", "Momentum", "medium", f"Find the momentum of a {m} kg object moving at {v} m/s (kg m/s).", m * v, "momentum = mass × velocity.")


def g_efficiency(rng):
    out = rng.choice([40, 60, 120, 150, 200, 300])
    pct = rng.choice([20, 25, 40, 50, 60, 75, 80])
    inp = out * 100 // pct
    if out * 100 % pct:
        return None
    return _t(rng, 3, "Work, energy and power", "Efficiency", "hard", f"A machine receives {inp} J of energy and gives out {out} J of useful work. Find its efficiency (%).", pct, "efficiency = useful output / input × 100%.", unit="%", tol=0.1)


def g_moment(rng):
    F, d = rng.randint(5, 100), rng.randint(1, 12)
    k = rng.randint(0, 1)
    if k == 0:
        return _t(rng, 2, "Forces", "Moments", "medium", f"A force of {F} N acts at a perpendicular distance of {d} m from a pivot. Find the moment (N m).", F * d, "moment = force × perpendicular distance.", unit="N m")
    return _t(rng, 2, "Forces", "Principle of moments", "hard", f"A {F} N weight is {d * 2} m from the pivot of a balanced see-saw. A second weight is {d} m on the other side. What is the second weight (N)?", F * 2, "Clockwise moments = anticlockwise moments.", unit="N")


def g_hooke(rng):
    k_, x = rng.choice([20, 40, 50, 100, 200, 250]), rng.randint(2, 20)
    return _t(rng, 2, "Forces", "Hooke's law", "medium", f"A spring has a force constant of {k_} N/m. What force stretches it by {x} cm? (answer in N)", Fraction(k_ * x, 100), "F = kx with x in metres.", unit="N", tol=0.01)


def g_ohm(rng):
    I, R = rng.randint(1, 10), rng.randint(2, 60)
    k = rng.randint(0, 3)
    if k == 0:
        return _t(rng, 3, "Current electricity", "Ohm's law", "easy", f"A current of {I} A flows through a resistor of {R} Ω. Find the potential difference across it (V).", I * R, "V = IR.", unit="V")
    if k == 1:
        return _t(rng, 3, "Current electricity", "Ohm's law", "easy", f"A potential difference of {I * R} V is applied across a {R} Ω resistor. Find the current (A).", I, "I = V/R.", unit="A")
    if k == 2:
        return _t(rng, 3, "Current electricity", "Ohm's law", "easy", f"A current of {I} A flows when {I * R} V is applied. Find the resistance (Ω).", R, "R = V/I.", unit="Ω")
    t = rng.randint(2, 60)
    return _t(rng, 3, "Current electricity", "Charge", "medium", f"A current of {I} A flows for {t} s. How much charge passes (C)?", I * t, "Q = It.", unit="C")


def g_resist(rng):
    a, b = rng.randint(2, 30), rng.randint(2, 30)
    if rng.random() < 0.5:
        return _t(rng, 3, "Current electricity", "Resistors in series", "easy", f"Two resistors of {a} Ω and {b} Ω are connected in series. Find the total resistance (Ω).", a + b, "R = R₁ + R₂.", unit="Ω")
    r = rng.choice([2, 3, 4, 5, 6, 8, 10, 12])
    return _t(rng, 3, "Current electricity", "Resistors in parallel", "hard", f"Two resistors of {r} Ω each are connected in parallel. Find the total resistance (Ω).", Fraction(r, 2), "1/R = 1/R₁ + 1/R₂.", unit="Ω", tol=0.01)


def g_elec_power(rng):
    V, I, t = rng.choice([6, 12, 24, 110, 220, 240]), rng.randint(1, 10), rng.randint(2, 60)
    k = rng.randint(0, 1)
    if k == 0:
        return _t(rng, 3, "Current electricity", "Electrical power", "medium", f"A device uses {I} A from a {V} V supply. Find its power (W).", V * I, "P = VI.", unit="W")
    p = rng.choice([100, 500, 1000, 2000]) 
    h = rng.randint(2, 10)
    return _t(rng, 3, "Current electricity", "Electrical energy", "hard", f"An electric heater of power {p} W works for {h} hours. How many kilowatt-hours (kWh) of energy does it use?", Fraction(p * h, 1000), "energy (kWh) = power (kW) × time (h).", unit="kWh", tol=0.01)


def g_wave(rng):
    f, lam = rng.randint(2, 500), rng.choice([1, 2, 3, 4, 5, 10])
    k = rng.randint(0, 2)
    if k == 0:
        return _t(rng, 3, "Waves", "Wave speed", "medium", f"A wave has frequency {f} Hz and wavelength {lam} m. Find its speed (m/s).", f * lam, "v = fλ.", unit="m/s")
    if k == 1:
        if f not in (2, 4, 5, 8, 10, 20, 25, 50, 100, 200, 250, 500):
            return None
        return _t(rng, 3, "Waves", "Frequency and period", "easy", f"A wave has a period of {fmt(1 / f)} s. Find its frequency (Hz).", f, "f = 1/T.", unit="Hz")
    return _t(rng, 3, "Waves", "Wave speed", "medium", f"A wave travels at {f * lam} m/s and has a wavelength of {lam} m. Find its frequency (Hz).", f, "f = v/λ.", unit="Hz")


def g_heat(rng):
    m, dt = rng.choice([0.5, 1, 2, 3, 5]), rng.randint(5, 80)
    return _t(rng, 3, "Heat", "Specific heat capacity", "hard", f"How much heat is needed to raise the temperature of {fmt(m)} kg of water by {dt} °C? (specific heat capacity of water = 4200 J/kg °C) (J)", Fraction(int(m * 2) * 4200 * dt, 2), "Q = mcΔθ.", unit="J")


def g_latent(rng):
    m, L = rng.choice([0.1, 0.2, 0.5, 1, 2]), rng.choice([336000, 2260000])
    nm = "melt" if L == 336000 else "boil"
    return _t(rng, 3, "Heat", "Latent heat", "hard", f"The specific latent heat of {'fusion of ice' if L == 336000 else 'vaporisation of water'} is {L} J/kg. How much heat is needed to {nm} {fmt(m)} kg at its {'melting' if L == 336000 else 'boiling'} point (J)?",
              Fraction(int(m * 10) * L, 10), "Q = mL.", unit="J")


def g_lens(rng):
    f = rng.choice([5, 10, 15, 20, 30])
    u = rng.choice([2 * f, 3 * f])
    v = Fraction(f * u, u - f)
    return _t(rng, 3, "Light", "Lenses", "hard", f"A convex lens has a focal length of {f} cm. An object is placed {fmt(u)} cm from it. Using 1/f = 1/u + 1/v, find the image distance v (cm).", v, "1/v = 1/f - 1/u.", unit="cm", tol=0.01)


def g_machine(rng):
    E, MA = rng.randint(10, 100), rng.randint(2, 8)
    return _t(rng, 2, "Machines", "Mechanical advantage", "medium", f"A machine lifts a load of {E * MA} N using an effort of {E} N. Find the mechanical advantage.", MA, "MA = load / effort.")


def g_transformer(rng):
    Np, k, Vp = rng.choice([100, 200, 500, 1000]), rng.choice([2, 5, 10, 20]), rng.choice([12, 24, 110, 220])
    return _t(rng, 4, "Electromagnetism", "Transformers", "hard", f"A transformer has {Np} turns on the primary coil and {Np * k} turns on the secondary coil. The primary voltage is {Vp} V. Find the secondary voltage (V).", Vp * k, "Vs/Vp = Ns/Np.", unit="V")


def g_halflife(rng):
    n, N0 = rng.randint(2, 5), rng.choice([64, 128, 160, 320, 640, 800, 1000])
    T = rng.choice([2, 3, 5, 10, 12, 30])
    rem = Fraction(N0, 2 ** n)
    return _t(rng, 4, "Radioactivity", "Half-life", "hard", f"A radioactive sample has a half-life of {T} days. How much of a {N0} g sample is left after {n * T} days (g)?", rem, f"{n} half-lives pass, so divide by 2{sup(n)}.", unit="g", tol=0.01)


# ----------------------------------------------------------------------------- facts
UNITS = [("force", "newton (N)"), ("pressure", "pascal (Pa)"), ("power", "watt (W)"), ("frequency", "hertz (Hz)"), ("electric charge", "coulomb (C)"), ("electrical resistance", "ohm (Ω)"),
         ("potential difference", "volt (V)"), ("electric current", "ampere (A)"), ("mass", "kilogram (kg)"), ("length", "metre (m)"), ("time", "second (s)"), ("thermodynamic temperature", "kelvin (K)"),
         ("density", "kilogram per cubic metre (kg/m³)"), ("speed", "metre per second (m/s)"), ("acceleration", "metre per second squared (m/s²)"), ("momentum", "kilogram metre per second (kg m/s)"),
         ("moment of a force", "newton metre (N m)"), ("area", "square metre (m²)"), ("volume", "cubic metre (m³)"), ("energy", "joule (J)")]

INSTRUMENTS = [("an ammeter", "measures electric current"), ("a voltmeter", "measures potential difference"), ("a thermometer", "measures temperature"), ("a barometer", "measures atmospheric pressure"),
               ("a stopwatch", "measures short intervals of time"), ("a spring balance", "measures weight"), ("a beam balance", "measures mass"), ("a measuring cylinder", "measures the volume of a liquid"),
               ("a micrometer screw gauge", "measures small lengths to the nearest 0.01 mm"), ("a vernier calliper", "measures small lengths to the nearest 0.1 mm"),
               ("a hydrometer", "measures the density of a liquid"), ("a galvanometer", "detects very small electric currents"), ("a hygrometer", "measures humidity"), ("an anemometer", "measures wind speed"),
               ("a manometer", "measures the pressure of a gas supply")]

ENERGY = [("a dry cell", "changes chemical energy into electrical energy"), ("a solar cell", "changes light energy into electrical energy"), ("an electric motor", "changes electrical energy into kinetic energy"),
          ("a microphone", "changes sound energy into electrical energy"), ("a loudspeaker", "changes electrical energy into sound energy"), ("an electric heater", "changes electrical energy into heat energy"),
          ("a green leaf", "changes light energy into chemical energy"), ("a burning candle", "changes chemical energy into heat and light energy")]

STATES = [("a solid", "has a fixed shape and a fixed volume"), ("a liquid", "has a fixed volume but takes the shape of its container"), ("a gas", "has neither a fixed shape nor a fixed volume"),
          ("melting", "is the change of a solid into a liquid"), ("evaporation", "is the change of a liquid into a vapour at any temperature below its boiling point"),
          ("sublimation", "is the change of a solid directly into a gas"), ("condensation", "is the change of a gas into a liquid"), ("freezing", "is the change of a liquid into a solid")]

HEAT = [("conduction", "is the transfer of heat through solids without movement of the material"), ("convection", "is the transfer of heat by the movement of particles in a fluid"),
        ("radiation", "is the transfer of heat as electromagnetic waves and needs no medium")]

LIGHT = [("reflection", "is the bouncing back of light from a surface"), ("refraction", "is the bending of light as it passes from one medium to another"), ("dispersion", "is the splitting of white light into its colours"),
         ("diffraction", "is the spreading of waves as they pass through a gap or round an edge"), ("a real image", "can be formed on a screen"), ("a virtual image", "cannot be formed on a screen"),
         ("a concave mirror", "can form a magnified image when the object is close to it and is used as a shaving mirror"), ("a convex mirror", "gives a wide field of view and is used as a car driving mirror")]

ELEC = [("a fuse", "melts and breaks the circuit when the current is too large"), ("a switch", "opens and closes a circuit"), ("a conductor", "allows electric current to pass through easily"),
        ("an insulator", "does not allow electric current to pass through easily"), ("an earth wire", "carries leaking current safely to the ground"), ("a rheostat", "is a variable resistor used to change the current"),
        ("a series circuit", "has only one path for the current"), ("a parallel circuit", "has more than one path for the current")]

RADIATION = [("an alpha particle", "is a helium nucleus and is stopped by a sheet of paper"), ("a beta particle", "is a fast-moving electron and is stopped by a thin sheet of aluminium"),
             ("a gamma ray", "is high-energy electromagnetic radiation and is stopped only by thick lead or concrete")]

MAGNET = [("a magnetic material", "is attracted by a magnet, for example iron, nickel or cobalt"), ("a permanent magnet", "keeps its magnetism for a long time, for example steel"),
          ("a temporary magnet", "loses its magnetism easily, for example soft iron"), ("the north pole of a magnet", "points towards the Earth's geographic north when the magnet swings freely"),
          ("an electromagnet", "is a coil of wire with a soft iron core that is magnetic only while a current flows"), ("magnetic field lines", "show the direction of the force on a north pole")]

MOTION_FACTS = [("speed", "is a scalar quantity: it has size only"), ("velocity", "is a vector quantity: it has size and direction"), ("inertia", "is the tendency of a body to stay at rest or keep moving at constant speed in a straight line"),
                ("friction", "is the force that opposes motion between two surfaces in contact"), ("weight", "is the force of gravity acting on a mass"), ("mass", "is the amount of matter in a body"),
                ("a resultant force", "is the single force that has the same effect as all the forces acting on a body")]

SCALARS = ["speed", "distance", "mass", "time", "energy", "temperature", "density", "volume", "power"]
VECTORS = ["velocity", "displacement", "force", "weight", "acceleration", "momentum"]


def f_vectors(rng):
    out = []
    for v in VECTORS:
        w = rng.sample(SCALARS, 3)
        out.append(mcq(2, "Motion", "Scalars and vectors", "easy", "Which one of these is a vector quantity?", v, w, f"{v.capitalize()} has both size and direction.", rng))
    for s in SCALARS:
        w = rng.sample(VECTORS, 3)
        out.append(mcq(2, "Motion", "Scalars and vectors", "easy", "Which one of these is a scalar quantity?", s, w, f"{s.capitalize()} has size only.", rng))
    return out


SPECTRUM = ["gamma rays", "X-rays", "ultraviolet rays", "visible light", "infrared rays", "microwaves", "radio waves"]
ELECTRO_FACTS = [("radio waves", "are used for radio and television broadcasting"), ("microwaves", "are used for cooking food in microwave ovens"), ("infrared rays", "are used in television remote controls"),
                 ("ultraviolet rays", "can cause sunburn and skin cancer"), ("X-rays", "are used to see broken bones"), ("gamma rays", "are used to treat cancer")]


def f_spectrum():
    seq = SPECTRUM
    return [order_facts(4, "Waves", "Electromagnetic spectrum", "medium", "Arrange these electromagnetic waves from the HIGHEST frequency to the LOWEST frequency.", seq,
                        "From highest frequency: gamma, X-ray, ultraviolet, visible, infrared, microwave, radio."),
            order_facts(4, "Waves", "Electromagnetic spectrum", "medium", "Arrange these electromagnetic waves from the LONGEST wavelength to the SHORTEST wavelength.", list(reversed(seq)),
                        "Wavelength is longest for radio waves and shortest for gamma rays.")]


def generate(rng, target):
    col = Collector("Physics", target)
    GENS = [g_speed, g_accel, g_newton, g_density, g_pressure, g_work, g_ke, g_momentum, g_efficiency, g_moment, g_hooke, g_ohm, g_resist, g_elec_power, g_wave, g_heat, g_latent, g_lens, g_machine,
            g_transformer, g_halflife]
    facts = []
    facts += pair_facts(rng, 1, "Physical quantities", "SI units", "easy", UNITS, "What is the SI unit of {k}?", "Which quantity is measured in {v}?", fill=True,
                        tf_true="The SI unit of {k} is the {v}.", tf_false=True, expl="The SI unit of {k} is the {v}.", matching_prompt="Match each quantity with its SI unit.", matching_sets=8)
    facts += sentence_facts(rng, 1, "Measurement", "Measuring instruments", "easy", "instrument", INSTRUMENTS, matching_sets=6)
    facts += sentence_facts(rng, 2, "Work, energy and power", "Energy conversions", "medium", "device or process", ENERGY, matching_sets=4)
    facts += sentence_facts(rng, 1, "Matter", "States of matter", "easy", "state or change of state", STATES, matching_sets=4)
    facts += sentence_facts(rng, 2, "Heat", "Heat transfer", "easy", "method of heat transfer", HEAT, matching_sets=0)
    facts += sentence_facts(rng, 3, "Light", "Reflection and refraction", "medium", "light term", LIGHT, matching_sets=4)
    facts += sentence_facts(rng, 3, "Current electricity", "Circuit components", "easy", "electrical term", ELEC, matching_sets=4)
    facts += sentence_facts(rng, 4, "Radioactivity", "Types of radiation", "medium", "type of radiation", RADIATION, matching_sets=0)
    facts += sentence_facts(rng, 3, "Magnetism", "Magnets", "easy", "magnetism term", MAGNET, matching_sets=3)
    facts += sentence_facts(rng, 2, "Motion", "Forces and motion", "medium", "term", MOTION_FACTS, matching_sets=3)
    facts += sentence_facts(rng, 4, "Waves", "Uses of electromagnetic waves", "medium", "type of wave", ELECTRO_FACTS, matching_sets=3)
    facts += f_vectors(rng) + f_spectrum()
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
