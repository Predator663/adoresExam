"""Mathematics, Forms 1 to 4. Every answer is computed from the random numbers in the question."""
import math
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

from .core import Collector, fmt, matching, mcq, near, numq, ordering, sub, sup, tf

PI = "22/7"


def _t(rng, form, topic, subtopic, diff, prompt, ans, expl, **kw):
    return numq(rng, form, topic, subtopic, diff, prompt, ans, expl, **kw)


def _sgn(n):
    return f"({n})" if n < 0 else str(n)


# ----------------------------------------------------------------------------- Form 1
def g_integers(rng):
    a, b = rng.randint(-30, 40), rng.randint(-25, 35)
    op = rng.choice("+-×")
    if op == "×":
        a, b = rng.randint(-12, 12), rng.randint(-12, 12)
    ans = a + b if op == "+" else a - b if op == "-" else a * b
    return _t(rng, 1, "Numbers", "Operations on integers", "easy", f"Calculate {_sgn(a)} {op} {_sgn(b)}.", ans, f"{_sgn(a)} {op} {_sgn(b)} = {ans}.")


def g_bodmas(rng):
    a, b, c, d = rng.randint(2, 12), rng.randint(2, 9), rng.randint(2, 9), rng.randint(1, 20)
    k = rng.randint(0, 2)
    if k == 0:
        ans, e = a + b * c - d, f"{a} + {b} × {c} - {d}"
    elif k == 1:
        ans, e = (a + b) * c - d, f"({a} + {b}) × {c} - {d}"
    else:
        ans, e = a * b + c * d, f"{a} × {b} + {c} × {d}"
    return _t(rng, 1, "Numbers", "Order of operations", "easy", f"Evaluate {e}.", ans, "Multiply and divide before you add and subtract; brackets first.")


def g_frac_add(rng):
    a, b = Fraction(rng.randint(1, 7), rng.randint(2, 9)), Fraction(rng.randint(1, 7), rng.randint(2, 9))
    op = rng.choice("+-")
    ans = a + b if op == "+" else a - b
    return _t(rng, 1, "Numbers", "Fractions", "medium", f"Calculate {fmt(a)} {op} {fmt(b)}. Give the answer as a fraction in its simplest form (or a whole number).", ans,
              f"The answer in simplest form is {fmt(ans)}.", plain=False)


def g_frac_mul(rng):
    a, b = Fraction(rng.randint(1, 9), rng.randint(2, 9)), Fraction(rng.randint(1, 9), rng.randint(2, 9))
    op = rng.choice("×÷")
    ans = a * b if op == "×" else a / b
    return _t(rng, 1, "Numbers", "Fractions", "medium", f"Calculate {fmt(a)} {op} {fmt(b)}. Give the answer in simplest form.", ans,
              "To divide, multiply by the reciprocal. Simplify at the end.", plain=False)


def g_decimals(rng):
    a, b = round(rng.uniform(1, 50), 1), round(rng.uniform(1, 20), 1)
    op = rng.choice("+-×")
    ans = round(a + b, 2) if op == "+" else round(a - b, 2) if op == "-" else round(a * b, 2)
    return _t(rng, 1, "Numbers", "Decimals", "easy", f"Calculate {fmt(a)} {op} {fmt(b)}.", ans, f"The answer is {fmt(ans)}.", tol=0.01)


def g_percent(rng):
    p, n = rng.choice([5, 10, 12, 15, 20, 25, 30, 40, 45, 60, 75]), rng.choice([40, 60, 80, 120, 200, 240, 360, 500, 800, 1200, 2500])
    return _t(rng, 1, "Numbers", "Percentages", "easy", f"Find {p}% of {n}.", Fraction(p * n, 100), f"{p}/100 × {n} = {fmt(Fraction(p * n, 100))}.")


def g_percent_change(rng):
    n, p = rng.choice([200, 400, 500, 800, 1000, 1500, 2000, 5000]), rng.choice([5, 10, 15, 20, 25, 30, 40])
    up = rng.random() < 0.5
    ans = n * (100 + p if up else 100 - p) / 100
    return _t(rng, 1, "Numbers", "Percentages", "medium", f"The price of an item is TSh {n}. It is {'increased' if up else 'decreased'} by {p}%. What is the new price in TSh?", ans,
              f"New price = {n} × {100 + p if up else 100 - p}/100 = {fmt(ans)}.", unit="")


def g_express_percent(rng):
    t = rng.choice([20, 25, 40, 50, 80, 120, 200])
    p = rng.choice([5, 10, 20, 25, 40, 50, 60, 75])
    a = t * p // 100
    if a * 100 != t * p:
        return None
    return _t(rng, 1, "Numbers", "Percentages", "easy", f"Express {a} as a percentage of {t}.", p, f"{a}/{t} × 100 = {p}%.", unit="%")


def g_ratio(rng):
    a, b = rng.randint(1, 7), rng.randint(2, 9)
    if a == b:
        return None
    k = rng.randint(3, 40)
    total = (a + b) * k
    big = max(a, b) * k
    return _t(rng, 1, "Numbers", "Ratio and proportion", "medium", f"Share {total} in the ratio {a} : {b}. What is the larger share?", big,
              f"Total parts = {a + b}; one part = {total}/{a + b} = {k}; larger share = {max(a, b)} × {k} = {big}.")


def g_hcf_lcm(rng):
    a, b = rng.randint(2, 15) * rng.choice([1, 2, 3]), rng.randint(2, 15) * rng.choice([1, 2, 3, 4])
    if a == b:
        return None
    which = rng.choice(["HCF", "LCM"])
    ans = math.gcd(a, b) if which == "HCF" else a * b // math.gcd(a, b)
    name = "highest common factor (HCF)" if which == "HCF" else "lowest common multiple (LCM)"
    return _t(rng, 1, "Numbers", "Factors and multiples", "medium", f"Find the {name} of {a} and {b}.", ans, f"{which}({a}, {b}) = {ans}.")


def g_roots(rng):
    n = rng.randint(2, 25)
    if rng.random() < 0.7:
        return _t(rng, 1, "Numbers", "Squares and square roots", "easy", f"Find the value of √{n * n}.", n, f"{n} × {n} = {n * n}.")
    n = rng.randint(2, 12)
    return _t(rng, 1, "Numbers", "Cubes and cube roots", "medium", f"Find the value of ³√{n ** 3}.", n, f"{n} × {n} × {n} = {n ** 3}.")


def g_rect(rng):
    l, w = rng.randint(3, 40), rng.randint(2, 30)
    if rng.random() < 0.5:
        return _t(rng, 1, "Geometry", "Perimeter and area", "easy", f"A rectangle is {l} cm long and {w} cm wide. Find its area in cm².", l * w, f"Area = length × width = {l} × {w}.")
    return _t(rng, 1, "Geometry", "Perimeter and area", "easy", f"A rectangle is {l} cm long and {w} cm wide. Find its perimeter in cm.", 2 * (l + w), f"Perimeter = 2(l + w) = 2({l} + {w}).")


def g_triangle_area(rng):
    b, h = rng.randint(4, 30), rng.randint(3, 24)
    ans = Fraction(b * h, 2)
    return _t(rng, 1, "Geometry", "Perimeter and area", "easy", f"A triangle has base {b} cm and height {h} cm. Find its area in cm².", ans, f"Area = ½ × {b} × {h} = {fmt(ans)}.", tol=0.01)


def g_circle(rng):
    r = 7 * rng.randint(1, 6)
    if rng.random() < 0.5:
        return _t(rng, 1, "Geometry", "Circles", "medium", f"Find the circumference of a circle of radius {r} cm. (Use π = {PI})", 2 * 22 * r // 7, f"C = 2πr = 2 × 22/7 × {r}.")
    return _t(rng, 1, "Geometry", "Circles", "medium", f"Find the area of a circle of radius {r} cm. (Use π = {PI})", Fraction(22 * r * r, 7), f"A = πr² = 22/7 × {r} × {r}.")


def g_angles(rng):
    k = rng.randint(0, 3)
    if k == 0:
        a = rng.randint(10, 80)
        return _t(rng, 1, "Geometry", "Angles", "easy", f"Two angles are complementary. One is {a}°. Find the other.", 90 - a, "Complementary angles add up to 90°.", unit="°")
    if k == 1:
        a = rng.randint(20, 160)
        return _t(rng, 1, "Geometry", "Angles", "easy", f"Two angles on a straight line are {a}° and x°. Find x.", 180 - a, "Angles on a straight line add up to 180°.", unit="°")
    if k == 2:
        a, b = rng.randint(20, 80), rng.randint(20, 80)
        return _t(rng, 1, "Geometry", "Triangles", "easy", f"Two angles of a triangle are {a}° and {b}°. Find the third angle.", 180 - a - b, "Angles of a triangle add up to 180°.", unit="°")
    n = rng.randint(3, 12)
    return _t(rng, 1, "Geometry", "Polygons", "medium", f"Find the sum of the interior angles of a polygon with {n} sides.", (n - 2) * 180, f"(n - 2) × 180° = ({n} - 2) × 180°.", unit="°")


def g_linear1(rng):
    x = rng.randint(-9, 15)
    a = rng.choice([2, 3, 4, 5, 6, 7, 8, 9])
    b = rng.randint(-20, 20)
    c = a * x + b
    bs = f"+ {b}" if b >= 0 else f"- {-b}"
    return _t(rng, 1, "Algebra", "Linear equations", "easy", f"Solve for x: {a}x {bs} = {c}.", x, f"{a}x = {c} {'-' if b >= 0 else '+'} {abs(b)} = {c - b}, so x = {x}.")


def g_round(rng):
    v = Decimal(str(round(rng.uniform(1, 999), 5)))
    dp = rng.choice([1, 2, 3])
    ans = v.quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP)
    return _t(rng, 1, "Numbers", "Approximation", "medium", f"Round {v} to {dp} decimal place{'s' if dp > 1 else ''}.", float(ans), f"Look at the next digit: {ans}.", tol=0.0)


def g_units(rng):
    k = rng.randint(0, 3)
    if k == 0:
        n = rng.randint(2, 90)
        return _t(rng, 1, "Numbers", "Units of measurement", "easy", f"Convert {n} km to metres.", n * 1000, "1 km = 1000 m.", unit="m")
    if k == 1:
        n = rng.randint(2, 40) * 100
        return _t(rng, 1, "Numbers", "Units of measurement", "easy", f"Convert {n} g to kilograms.", Fraction(n, 1000), "1 kg = 1000 g.", unit="kg", tol=0.001)
    if k == 2:
        n = rng.randint(2, 15)
        return _t(rng, 1, "Numbers", "Units of measurement", "easy", f"How many minutes are there in {n} hours?", n * 60, "1 hour = 60 minutes.")
    n = rng.randint(2, 20)
    return _t(rng, 1, "Numbers", "Units of measurement", "easy", f"Convert {n} litres to millilitres.", n * 1000, "1 litre = 1000 ml.", unit="ml")


def g_speed(rng):
    s, t = rng.choice([20, 30, 40, 45, 50, 60, 72, 80, 90, 100]), rng.randint(2, 8)
    k = rng.randint(0, 2)
    if k == 0:
        return _t(rng, 1, "Numbers", "Speed, distance and time", "medium", f"A car travels at {s} km/h for {t} hours. How far does it travel (in km)?", s * t, "distance = speed × time.")
    if k == 1:
        return _t(rng, 1, "Numbers", "Speed, distance and time", "medium", f"A bus covers {s * t} km in {t} hours. Find its average speed in km/h.", s, "speed = distance ÷ time.")
    return _t(rng, 1, "Numbers", "Speed, distance and time", "medium", f"A cyclist rides {s * t} km at {s} km/h. How many hours does the journey take?", t, "time = distance ÷ speed.")


def g_estimate_sets(rng):
    a, b, both = rng.randint(10, 40), rng.randint(10, 40), rng.randint(2, 9)
    return _t(rng, 1, "Sets", "Union and intersection", "medium", f"In a class, n(A) = {a}, n(B) = {b} and n(A ∩ B) = {both}. Find n(A ∪ B).", a + b - both, "n(A ∪ B) = n(A) + n(B) - n(A ∩ B).")


# ----------------------------------------------------------------------------- Form 2
def _lin(a, b):
    """The expression ax + b written the usual way."""
    if a == 0:
        return str(b)
    s = ("" if a == 1 else "-" if a == -1 else str(a)) + "x"
    return s + (f" + {b}" if b > 0 else f" - {-b}" if b < 0 else "")


def g_collect(rng):
    a, b, c, d = rng.randint(2, 9), rng.randint(1, 12), rng.randint(1, 8), rng.randint(1, 12)
    e = f"{a}x + {b} + {c}x - {d}"
    ans = _lin(a + c, b - d)
    wrong = [_lin(a - c, b - d), _lin(a + c, b + d), _lin(a + c + 1, b - d), _lin(a + c, d - b)]
    return mcq(2, "Algebra", "Simplifying expressions", "easy", f"Simplify {e}.", ans, wrong, "Collect the x terms and the numbers separately.", rng)


def g_expand(rng):
    a, b, c = rng.randint(2, 9), rng.randint(1, 9), rng.randint(1, 9)
    sg = rng.choice([1, -1])
    ans = _lin(a * b, sg * a * c)
    wrong = [_lin(a * b, sg * c), _lin(a + b, sg * a * c), _lin(a * b, -sg * a * c), _lin(b, sg * a * c)]
    return mcq(2, "Algebra", "Brackets", "medium", f"Expand {a}({b}x {'+' if sg > 0 else '-'} {c}).", ans, wrong, f"Multiply every term inside the bracket by {a}.", rng)


def g_linear2(rng):
    x = rng.randint(-8, 12)
    a, c = rng.randint(3, 9), rng.randint(1, 2)
    b = rng.randint(-15, 15)
    d = (a - c) * x + b
    rhs = ("x" if c == 1 else f"{c}x") + (f" + {d}" if d >= 0 else f" - {-d}")
    return _t(rng, 2, "Algebra", "Linear equations", "medium", f"Solve: {a}x {'+' if b >= 0 else '-'} {abs(b)} = {rhs}.", x,
              "Collect the x terms on one side and the numbers on the other.")


def g_indices(rng):
    a, m, n = rng.choice([2, 3, 5, 7, "x", "a", "y"]), rng.randint(2, 9), rng.randint(2, 7)
    k = rng.randint(0, 2)
    if k == 0:
        ans, e, w = f"{a}{sup(m + n)}", f"{a}{sup(m)} × {a}{sup(n)}", [f"{a}{sup(m * n)}", f"{a}{sup(abs(m - n))}", f"{a}{sup(m + n + 1)}"]
        rule = "add the powers"
    elif k == 1:
        m = max(m, n + 1)
        ans, e, w = f"{a}{sup(m - n)}", f"{a}{sup(m)} ÷ {a}{sup(n)}", [f"{a}{sup(m + n)}", f"{a}{sup(m * n)}", f"{a}{sup(m - n + 1)}"]
        rule = "subtract the powers"
    else:
        ans, e, w = f"{a}{sup(m * n)}", f"({a}{sup(m)}){sup(n)}", [f"{a}{sup(m + n)}", f"{a}{sup(m)}", f"{a}{sup(m * n + 1)}"]
        rule = "multiply the powers"
    return mcq(2, "Algebra", "Indices", "medium", f"Simplify {e}.", ans, w, f"Rule: {rule}.", rng)


def g_pyth(rng):
    trip = rng.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41)])
    k = rng.randint(1, 6)
    a, b, c = (x * k for x in trip)
    if rng.random() < 0.5:
        return _t(rng, 2, "Geometry", "Pythagoras' theorem", "medium", f"A right-angled triangle has shorter sides {a} cm and {b} cm. Find the length of the hypotenuse in cm.", c, f"c² = {a}² + {b}² = {a * a + b * b}, so c = {c}.")
    return _t(rng, 2, "Geometry", "Pythagoras' theorem", "medium", f"In a right-angled triangle the hypotenuse is {c} cm and one side is {a} cm. Find the other side in cm.", b, f"b² = {c}² - {a}² = {c * c - a * a}, so b = {b}.")


def g_stats(rng):
    n = rng.randint(5, 9)
    data = [rng.randint(1, 20) for _ in range(n)]
    k = rng.randint(0, 3)
    s = ", ".join(map(str, data))
    if k == 0:
        data = data[:-1] + [sum(data[:-1]) % 1 + data[-1]]
        tot = sum(data)
        pad = (-tot) % len(data)
        data[-1] += pad
        s = ", ".join(map(str, data))
        return _t(rng, 2, "Statistics", "Mean", "easy", f"Find the mean of {s}.", Fraction(sum(data), len(data)), f"Sum = {sum(data)}, number of values = {len(data)}.")
    if k == 1:
        sd = sorted(data)
        m = Fraction(sd[len(sd) // 2]) if len(sd) % 2 else Fraction(sd[len(sd) // 2 - 1] + sd[len(sd) // 2], 2)
        return _t(rng, 2, "Statistics", "Median", "medium", f"Find the median of {s}.", m, f"Arrange in order: {', '.join(map(str, sd))}. The middle value is {fmt(m)}.", tol=0.01)
    if k == 2:
        return _t(rng, 2, "Statistics", "Range", "easy", f"Find the range of {s}.", max(data) - min(data), f"Range = largest - smallest = {max(data)} - {min(data)}.")
    mode = data[0]
    data += [mode, mode]
    rng.shuffle(data)
    from collections import Counter
    c = Counter(data).most_common()
    if len(c) > 1 and c[0][1] == c[1][1]:
        return None
    return _t(rng, 2, "Statistics", "Mode", "easy", f"Find the mode of {', '.join(map(str, data))}.", c[0][0], f"{c[0][0]} appears most often ({c[0][1]} times).")


def g_interest(rng):
    p, r, t = rng.choice([100000, 200000, 250000, 400000, 500000, 800000, 1000000]), rng.choice([2, 4, 5, 8, 10, 12]), rng.randint(2, 6)
    if rng.random() < 0.6:
        return _t(rng, 2, "Numbers", "Simple interest", "medium", f"Find the simple interest on TSh {p} at {r}% per year for {t} years. (TSh)", p * r * t // 100, f"I = PRT/100 = {p} × {r} × {t} / 100.")
    ans = p * (100 + r) ** 2 // 10000
    if p * (100 + r) ** 2 % 10000:
        return None
    return _t(rng, 2, "Numbers", "Compound interest", "hard", f"TSh {p} is invested at {r}% compound interest per year. What is the amount after 2 years (TSh)?", ans, f"A = P(1 + r/100)² = {p} × {(100 + r) / 100}².")


def g_profit(rng):
    cost = rng.choice([200, 400, 500, 800, 1000, 1200, 2000, 5000])
    p = rng.choice([5, 10, 20, 25, 40, 50])
    sell = cost * (100 + p) // 100
    if cost * (100 + p) % 100:
        return None
    return _t(rng, 2, "Numbers", "Profit and loss", "medium", f"A trader buys goods for TSh {cost} and sells them for TSh {sell}. Find the percentage profit.", p, f"Profit = {sell - cost}; {sell - cost}/{cost} × 100 = {p}%.", unit="%")


def g_gradient(rng):
    x1, y1, m, dx = rng.randint(-4, 5), rng.randint(-5, 6), rng.randint(-5, 5), rng.randint(1, 5)
    x2, y2 = x1 + dx, y1 + m * dx
    k = rng.randint(0, 1)
    if k == 0:
        return _t(rng, 2, "Coordinate geometry", "Gradient", "medium", f"Find the gradient of the line through A({x1}, {y1}) and B({x2}, {y2}).", m, f"m = (y₂ - y₁)/(x₂ - x₁) = ({y2} - {_sgn(y1)})/({x2} - {_sgn(x1)}).")
    return mcq(2, "Coordinate geometry", "Midpoint", "medium", f"Find the midpoint of A({x1}, {y1}) and B({x1 + 2 * dx}, {y1 + 2 * m * dx}).", f"({x1 + dx}, {y1 + m * dx})",
               [f"({x1 + 2 * dx}, {y1 + 2 * m * dx})", f"({x1 + dx}, {y1 - m * dx})", f"({dx}, {m * dx})"], "Midpoint = ((x₁ + x₂)/2, (y₁ + y₂)/2).", rng)


def g_simul(rng):
    x, y = rng.randint(-5, 9), rng.randint(-5, 9)
    a1, b1, a2, b2 = rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 4)
    if a1 * b2 == a2 * b1:
        return None
    c1, c2 = a1 * x + b1 * y, a2 * x + b2 * y
    which = rng.choice("xy")
    return _t(rng, 2, "Algebra", "Simultaneous equations", "hard", f"Solve the simultaneous equations {a1}x + {b1}y = {c1} and {a2}x + {b2}y = {c2}. Find the value of {which}.", x if which == "x" else y,
              f"Eliminate one letter. The solution is x = {x}, y = {y}.")


def g_subst(rng):
    a, b, x = rng.randint(2, 9), rng.randint(1, 12), rng.randint(-4, 8)
    return _t(rng, 2, "Algebra", "Substitution", "easy", f"If x = {x}, find the value of {a}x {'+' if b >= 0 else '-'} {b}.", a * x + b, f"{a} × {_sgn(x)} + {b} = {a * x + b}.")


def g_volume(rng):
    k = rng.randint(0, 2)
    if k == 0:
        l, w, h = rng.randint(2, 20), rng.randint(2, 15), rng.randint(2, 12)
        return _t(rng, 2, "Geometry", "Volume", "easy", f"Find the volume of a cuboid {l} cm by {w} cm by {h} cm (in cm³).", l * w * h, "V = l × w × h.")
    r, h = 7 * rng.randint(1, 3), rng.randint(2, 20)
    if k == 1:
        return _t(rng, 2, "Geometry", "Volume", "medium", f"Find the volume of a cylinder of radius {r} cm and height {h} cm (in cm³). (π = {PI})", Fraction(22 * r * r * h, 7), "V = πr²h.")
    return _t(rng, 2, "Geometry", "Surface area", "hard", f"Find the curved surface area of a cylinder of radius {r} cm and height {h} cm (cm²). (π = {PI})", Fraction(2 * 22 * r * h, 7), "Curved surface area = 2πrh.")


def g_similar(rng):
    k, a = rng.randint(2, 5), rng.randint(2, 9)
    return _t(rng, 2, "Geometry", "Similarity", "medium", f"Two similar figures have lengths in the ratio 1 : {k}. A side of the smaller figure is {a} cm. Find the matching side of the larger figure (cm).", a * k, f"Multiply by the scale factor {k}.")


def g_standard_form(rng):
    m, e = rng.randint(11, 99) / 10, rng.randint(2, 7)
    n = int(m * 10 ** e)
    return mcq(2, "Numbers", "Standard form", "medium", f"Write {n} in standard form.", f"{fmt(m)} × 10{sup(e)}", [f"{fmt(m * 10)} × 10{sup(e - 1)}", f"{fmt(m)} × 10{sup(e + 1)}", f"{fmt(m / 10)} × 10{sup(e + 1)}"],
               "Standard form is A × 10ⁿ with 1 ≤ A < 10.", rng)


# ----------------------------------------------------------------------------- Form 3
def g_quadratic(rng):
    p, q = rng.randint(-8, 9), rng.randint(-8, 9)
    if p == q or p == 0 or q == 0:
        return None
    b, c = -(p + q), p * q
    eq = f"x{sup(2)}" + (f" + {b}x" if b > 0 else f" - {-b}x" if b < 0 else "") + (f" + {c}" if c > 0 else f" - {-c}")
    lo, hi = sorted((p, q))
    ans = f"x = {lo} or x = {hi}"
    wrong = [f"x = {-lo} or x = {-hi}", f"x = {lo} or x = {-hi}", f"x = {-lo} or x = {hi}", f"x = {lo + 1} or x = {hi + 1}"]
    return mcq(3, "Algebra", "Quadratic equations", "hard", f"Solve {eq} = 0.", ans, wrong, f"Factorise: (x {'-' if p > 0 else '+'} {abs(p)})(x {'-' if q > 0 else '+'} {abs(q)}) = 0.", rng)


def g_logs(rng):
    base, k = rng.choice([2, 3, 4, 5, 10]), rng.randint(2, 5)
    n = base ** k
    if rng.random() < 0.6:
        return _t(rng, 3, "Algebra", "Logarithms", "medium", f"Find the value of log{sub(base)} {n}.", k, f"{base}{sup(k)} = {n}, so log{sub(base)} {n} = {k}.")
    a, b = rng.randint(1, 4), rng.randint(1, 4)
    return _t(rng, 3, "Algebra", "Logarithms", "hard", f"Evaluate log{sub(10)} {10 ** a} + log{sub(10)} {10 ** b}.", a + b, "log A + log B = log AB, so this is log₁₀ 10" + sup(a + b) + f" = {a + b}.")


def g_ap(rng):
    a, d, n = rng.randint(-5, 20), rng.randint(-4, 9), rng.randint(5, 25)
    if d == 0:
        return None
    seq = ", ".join(str(a + i * d) for i in range(4))
    k = rng.randint(0, 1)
    if k == 0:
        return _t(rng, 3, "Sequences", "Arithmetic progression", "medium", f"The first terms of an arithmetic progression are {seq}, ... Find the {n}th term.", a + (n - 1) * d, f"Tₙ = a + (n - 1)d = {a} + ({n} - 1) × {_sgn(d)}.")
    return _t(rng, 3, "Sequences", "Arithmetic progression", "hard", f"Find the sum of the first {n} terms of the arithmetic progression {seq}, ...", n * (2 * a + (n - 1) * d) // 2,
              f"Sₙ = n/2 [2a + (n - 1)d] = {n}/2 [2({a}) + ({n} - 1)({d})].")


def g_gp(rng):
    a, r, n = rng.randint(1, 6), rng.choice([2, 3, 4, -2]), rng.randint(4, 7)
    seq = ", ".join(str(a * r ** i) for i in range(3))
    return _t(rng, 3, "Sequences", "Geometric progression", "hard", f"A geometric progression begins {seq}, ... Find the {n}th term.", a * r ** (n - 1), f"Tₙ = a rⁿ⁻¹ = {a} × {_sgn(r)}{sup(n - 1)}.")


def g_prob(rng):
    r, b, g = rng.randint(2, 9), rng.randint(2, 9), rng.randint(1, 8)
    tot = r + b + g
    col = rng.choice([("red", r), ("blue", b), ("green", g)])
    ans = Fraction(col[1], tot)
    return _t(rng, 3, "Probability", "Simple probability", "medium", f"A bag has {r} red, {b} blue and {g} green balls. One ball is picked at random. Find the probability that it is {col[0]}. Give a fraction in simplest form.", ans,
              f"{col[1]}/{tot} = {fmt(ans)}.", plain=False)


def g_prob2(rng):
    a, b = Fraction(rng.randint(1, 4), rng.randint(5, 9)), Fraction(rng.randint(1, 4), rng.randint(5, 9))
    return _t(rng, 3, "Probability", "Independent events", "hard", f"Two independent events have probabilities {fmt(a)} and {fmt(b)}. Find the probability that BOTH happen. (Simplest form.)", a * b, "P(A and B) = P(A) × P(B).", plain=False)


def g_surds(rng):
    sq, k = rng.choice([4, 9, 16, 25, 36, 49]), rng.choice([2, 3, 5, 6, 7])
    n = sq * k
    s = int(math.isqrt(sq))
    return mcq(3, "Numbers", "Surds", "hard", f"Simplify √{n}.", f"{s}√{k}", [f"{k}√{s}", f"{s * k}", f"√{n - 1}", f"{s + 1}√{k}"], f"√{n} = √{sq} × √{k} = {s}√{k}.", rng)


def g_variation(rng):
    k, x1, x2 = rng.randint(2, 9), rng.randint(2, 8), rng.randint(9, 20)
    return _t(rng, 3, "Algebra", "Variation", "hard", f"y varies directly as x. When x = {x1}, y = {k * x1}. Find y when x = {x2}.", k * x2, f"y = kx with k = {k * x1}/{x1} = {k}; y = {k} × {x2}.")


def g_inequality(rng):
    a, b, x = rng.randint(2, 6), rng.randint(1, 10), rng.randint(2, 9)
    c = a * x + b
    ans = f"x greater than {x}"
    return mcq(3, "Algebra", "Inequalities", "medium", f"Solve the inequality {a}x + {b} > {c}.", ans, [f"x less than {x}", f"x greater than {x + 1}", f"x greater than {-x}", f"x less than {-x}"],
               f"{a}x > {c - b}, so x > {x}.", rng)


def g_sector(rng):
    r = 7 * rng.randint(1, 3)
    ang = rng.choice([45, 60, 90, 120, 180, 270])
    if rng.random() < 0.5:
        ans = Fraction(ang * 2 * 22 * r, 360 * 7)
        return _t(rng, 3, "Geometry", "Circles", "hard", f"Find the length of an arc of a circle of radius {r} cm that subtends an angle of {ang}° at the centre. (π = {PI}) Answer in cm.", ans, f"Arc = {ang}/360 × 2πr.", tol=0.01)
    ans = Fraction(ang * 22 * r * r, 360 * 7)
    return _t(rng, 3, "Geometry", "Circles", "hard", f"Find the area of a sector of a circle of radius {r} cm with angle {ang}°. (π = {PI}) Answer in cm².", ans, f"Area = {ang}/360 × πr².", tol=0.01)


def g_trig_ratio(rng):
    a, b, c = rng.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25)])
    k = rng.choice(["sin", "cos", "tan"])
    num, den = {"sin": (a, c), "cos": (b, c), "tan": (a, b)}[k]
    return mcq(3, "Trigonometry", "Trigonometric ratios", "medium", f"In a right-angled triangle the sides are opposite = {a}, adjacent = {b} and hypotenuse = {c}, with respect to angle θ. Find {k} θ.", f"{num}/{den}",
               [f"{den}/{num}", f"{a}/{c}" if k != "sin" else f"{b}/{c}", f"{b}/{a}" if k != "tan" else f"{a}/{c}", f"{c}/{b}"], {"sin": "sin = opposite / hypotenuse", "cos": "cos = adjacent / hypotenuse", "tan": "tan = opposite / adjacent"}[k] + ".", rng)


EXACT = [("sin 30°", "1/2"), ("cos 60°", "1/2"), ("tan 45°", "1"), ("sin 90°", "1"), ("cos 0°", "1"), ("sin 0°", "0"), ("cos 90°", "0"), ("sin 45°", "√2/2"), ("cos 45°", "√2/2"),
         ("sin 60°", "√3/2"), ("cos 30°", "√3/2"), ("tan 30°", "√3/3"), ("tan 60°", "√3")]


def g_exact(rng):
    q, a = rng.choice(EXACT)
    pool = list({v for _, v in EXACT} - {a})
    rng.shuffle(pool)
    return mcq(3, "Trigonometry", "Exact values", "medium", f"What is the exact value of {q}?", a, pool[:3], "Learn the table of exact values for 30°, 45° and 60°.", rng)


def g_bearing(rng):
    h = rng.randint(2, 40)
    return _t(rng, 3, "Trigonometry", "Angle of elevation", "medium", f"The angle of elevation of the top of a tower from a point on level ground is 45°. The point is {h} m from the base. Find the height of the tower in metres.", h, "tan 45° = 1, so height = distance.", unit="m")


# ----------------------------------------------------------------------------- Form 4
def g_matrix(rng):
    a, b, c, d = (rng.randint(-5, 9) for _ in range(4))
    e, f, g, h = (rng.randint(-5, 9) for _ in range(4))
    k = rng.randint(0, 2)
    M = lambda w, x, y, z: f"({w} {x}; {y} {z})"  # noqa: E731
    if k == 0:
        return _t(rng, 4, "Matrices", "Determinant", "medium", f"Find the determinant of the matrix {M(a, b, c, d)} (rows are separated by a semicolon).", a * d - b * c, "det = ad - bc.")
    if k == 1:
        return mcq(4, "Matrices", "Addition", "easy", f"Add the matrices {M(a, b, c, d)} and {M(e, f, g, h)}.", M(a + e, b + f, c + g, d + h),
                   [M(a - e, b - f, c - g, d - h), M(a + e, b + f, c + g, d + h + 1), M(a * e, b * f, c * g, d * h)], "Add the entries in the same positions.", rng)
    return _t(rng, 4, "Matrices", "Multiplication", "hard", f"The product of {M(a, b, c, d)} and {M(e, f, g, h)} is a matrix. What is the entry in its first row and first column?", a * e + b * g, "Row 1 of the first × column 1 of the second: ae + bg.")


def g_vector(rng):
    ax, ay, bx, by = (rng.randint(-6, 9) for _ in range(4))
    k = rng.randint(0, 1)
    if k == 0:
        return mcq(4, "Vectors", "Position vectors", "medium", f"A is the point ({ax}, {ay}) and B is the point ({bx}, {by}). Find the vector AB.", f"({bx - ax}, {by - ay})",
                   [f"({ax - bx}, {ay - by})", f"({ax + bx}, {ay + by})", f"({bx - ax}, {ay - by})"], "AB = OB - OA.", rng)
    a, b, c = rng.choice([(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17)])
    return _t(rng, 4, "Vectors", "Magnitude", "medium", f"Find the magnitude of the vector ({a}, {b}).", c, f"√({a}² + {b}²) = {c}.")


def g_binomial(rng):
    a, b = rng.randint(1, 9), rng.randint(1, 9)
    k = rng.randint(0, 1)
    if k == 0:
        ans = f"x{sup(2)} + {2 * a}x + {a * a}"
        return mcq(4, "Algebra", "Expansion", "medium", f"Expand (x + {a}){sup(2)}.", ans, [f"x{sup(2)} + {a * a}", f"x{sup(2)} + {a}x + {a * a}", f"x{sup(2)} + {2 * a}x + {2 * a}"], "(x + a)² = x² + 2ax + a².", rng)
    if a == b:
        return None
    ans = f"x{sup(2)} - {a * a}"
    return mcq(4, "Algebra", "Difference of two squares", "medium", f"Expand (x + {a})(x - {a}).", ans, [f"x{sup(2)} + {a * a}", f"x{sup(2)} - {2 * a}x", f"x{sup(2)} + {2 * a}x - {a * a}"], "(x + a)(x - a) = x² - a².", rng)


def g_perm(rng):
    n, r = rng.randint(4, 10), rng.randint(2, 4)
    if r > n:
        return None
    if rng.random() < 0.5:
        return _t(rng, 4, "Probability", "Combinations", "hard", f"In how many ways can {r} students be chosen from {n} students (order does not matter)?", math.comb(n, r), f"ⁿCᵣ = {n}!/({r}!({n}-{r})!).")
    return _t(rng, 4, "Probability", "Permutations", "hard", f"In how many ways can {r} different prizes be given to {n} students if no student gets more than one prize (order matters)?", math.perm(n, r), f"ⁿPᵣ = {n}!/({n}-{r})!.")


def g_function(rng):
    a, b, x = rng.randint(2, 7), rng.randint(-9, 9), rng.randint(-4, 7)
    k = rng.randint(0, 1)
    f = _lin(a, b)
    if k == 0:
        return _t(rng, 4, "Functions", "Evaluating functions", "easy", f"If f(x) = {f}, find f({x}).", a * x + b, f"f({x}) = {a} × {_sgn(x)} + {_sgn(b)}.")
    c, d = rng.randint(2, 5), rng.randint(-5, 5)
    return _t(rng, 4, "Functions", "Composite functions", "hard", f"If f(x) = {f} and g(x) = {_lin(c, d)}, find f(g({x})).", a * (c * x + d) + b, f"g({x}) = {c * x + d}; then f({c * x + d}) = {a * (c * x + d) + b}.")


def g_freq(rng):
    xs = sorted(rng.sample(range(1, 11), 4))
    fs = [rng.randint(1, 8) for _ in xs]
    tot = sum(fs)
    mean = Fraction(sum(x * f for x, f in zip(xs, fs)), tot)
    tab = "; ".join(f"{x} occurs {f} times" for x, f in zip(xs, fs))
    return _t(rng, 4, "Statistics", "Mean from a frequency table", "hard", f"In a survey, {tab}. Find the mean value. (2 decimal places)", round(float(mean), 2), f"Σfx/Σf = {sum(x * f for x, f in zip(xs, fs))}/{tot}.", tol=0.01)


def g_base(rng):
    n = rng.randint(5, 63)
    if rng.random() < 0.5:
        ans = bin(n)[2:]
        return mcq(4, "Numbers", "Number bases", "medium", f"Convert {n} (base 10) to base 2.", ans, [bin(n + 1)[2:], bin(n - 1)[2:], bin(n + 2)[2:]], f"Divide by 2 repeatedly: {n} = {ans} in base 2.", rng)
    s = bin(n)[2:]
    return _t(rng, 4, "Numbers", "Number bases", "medium", f"Convert {s} (base 2) to base 10.", n, f"Add the place values: {n}.")


def g_ladder(rng):
    L = rng.choice([4, 6, 8, 10, 12, 20, 30])
    return _t(rng, 4, "Trigonometry", "Right-angled triangles", "medium", f"A ladder {L} m long leans against a wall and makes an angle of 30° with the ground. How high up the wall does it reach (m)? (sin 30° = 1/2)", Fraction(L, 2), "height = L sin 30°.", unit="m", tol=0.01)


GENS = [g_integers, g_bodmas, g_frac_add, g_frac_mul, g_decimals, g_percent, g_percent_change, g_express_percent, g_ratio, g_hcf_lcm, g_roots, g_rect, g_triangle_area, g_circle, g_angles, g_linear1,
        g_round, g_units, g_speed, g_estimate_sets,
        g_collect, g_expand, g_linear2, g_indices, g_pyth, g_stats, g_interest, g_profit, g_gradient, g_simul, g_subst, g_volume, g_similar, g_standard_form,
        g_quadratic, g_logs, g_ap, g_gp, g_prob, g_prob2, g_surds, g_variation, g_inequality, g_sector, g_trig_ratio, g_exact, g_bearing,
        g_matrix, g_vector, g_binomial, g_perm, g_function, g_freq, g_base, g_ladder]


def generate(rng, target):
    col = Collector("Mathematics", target)
    stall = {g: 0 for g in GENS}
    live = list(GENS)
    tries = 0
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
