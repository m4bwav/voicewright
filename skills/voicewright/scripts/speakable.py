"""Turn technical notation into words a TTS engine can read: big-O, ratios, multipliers, units, ranges,
versions, comparison signs, arrows, percent, degrees, powers.
harvestwright: viz-tts-normalize https://github.com/Aaryan1524/Visualize tier A 2026-12-05
Idea from that repo's studio-voice.mjs (MIT); rules written fresh in Python, wider unit and range coverage.
Standard library only. `speakable(text)` returns the spoken form; `leftovers(text)` lists notation still in it.
"""
import re

NUM = r"\d+(?:\.\d+)?"

# symbol -> word; longest keys first when matched
UNITS = {
    "µm": "micrometers", "μm": "micrometers", "nm": "nanometers", "mm": "millimeters", "cm": "centimeters",
    "km": "kilometers", "m/s": "meters per second", "km/h": "kilometers per hour", "mph": "miles per hour",
    "kPa": "kilopascals", "MPa": "megapascals", "Pa": "pascals", "psi": "P S I",
    "mg": "milligrams", "kg": "kilograms", "kgs": "kilograms", "g": "grams", "lb": "pounds", "lbs": "pounds",
    "ms": "milliseconds", "µs": "microseconds", "μs": "microseconds", "ns": "nanoseconds", "s": "seconds",
    "min": "minutes", "h": "hours", "hr": "hours",
    "Hz": "hertz", "kHz": "kilohertz", "MHz": "megahertz", "GHz": "gigahertz",
    "KB": "kilobytes", "kB": "kilobytes", "MB": "megabytes", "GB": "gigabytes", "TB": "terabytes",
    "Kb": "kilobits", "Mb": "megabits", "Gb": "gigabits", "Mbps": "megabits per second", "Gbps": "gigabits per second",
    "mA": "milliamps", "A": "amps", "mV": "millivolts", "kV": "kilovolts", "V": "volts",
    "kW": "kilowatts", "MW": "megawatts", "W": "watts", "kWh": "kilowatt hours", "Wh": "watt hours",
    "mL": "milliliters", "ml": "milliliters", "L": "liters", "dB": "decibels", "px": "pixels", "fps": "frames per second",
    "°C": "degrees Celsius", "°F": "degrees Fahrenheit",
}
# bare unit names that are safe without a number in front (never single letters)
BARE = {"µm", "μm", "kPa", "MPa", "m/s", "km/h", "GHz", "MHz", "kHz", "Mbps", "Gbps", "kWh"}
ONE = {k: (v[:-1] if v.endswith("s") and not v.endswith("ss") and v not in ("hertz", "P S I", "kelvin") else v)
       for k, v in UNITS.items()}
ONE.update({"m/s": "meter per second", "km/h": "kilometer per hour", "Mbps": "megabit per second",
            "Gbps": "gigabit per second", "fps": "frame per second", "mph": "mile per hour", "lbs": "pound", "°C": "degree Celsius",
            "°F": "degree Fahrenheit", "kWh": "kilowatt hour", "Wh": "watt hour"})
GREEK = {"Δ": "delta ", "∆": "delta ", "π": "pi", "σ": "sigma", "λ": "lambda", "θ": "theta", "α": "alpha",
         "β": "beta", "Ω": "ohms", "∞": "infinity", "√": "square root of "}
SIGNS = [("≥", " at least "), (">=", " at least "), ("≤", " at most "), ("<=", " at most "), ("≠", " not equal to "),
         ("!=", " not equal to "), ("≈", " about "), ("~", " about "), ("±", " plus or minus "), ("↔", " and "),
         ("→", " to "), ("->", " to "), ("←", " from "), ("=>", " gives ")]
POW = {"2": "squared", "3": "cubed"}
SUP = {"²": "^2", "³": "^3", "⁴": "^4"}


def _unit_re():
    keys = sorted(UNITS, key=len, reverse=True)
    return "(" + "|".join(re.escape(k) for k in keys) + ")"


_U = _unit_re()


def _power(base, exp):
    return "%s %s" % (base, POW.get(exp, "to the %s" % exp))


def _bigo(m):
    letter, inner = m.group(1), re.sub(r"\s+", " ", m.group(2).strip())
    inner = re.sub(r"(\w+)\s*\^\s*(\w+)", lambda k: _power(k.group(1), k.group(2)), inner)
    inner = inner.replace("*", " times ").replace("+", " plus ").replace("·", " times ")
    inner = re.sub(r"\blog\s*n\b", "log n", inner)
    name = {"O": "O of", "Θ": "theta of", "Ω": "omega of", "o": "little o of"}[letter]
    return "%s %s" % (name, re.sub(r"\s+", " ", inner).strip())


def _is_one(n):
    """Singular only for exactly one: "1 meter", "1.0 meter"; "0.2" and "1.5" take the plural."""
    return re.fullmatch(r"1(?:\.0+)?", n) is not None


def _num_unit(m):
    n, u = m.group(1), m.group(2)
    word = ONE[u] if _is_one(n) else UNITS[u]
    return "%s %s" % (n, word)


# spelled-out unit words in both forms, so "1 micrometers" and "0.2 micrometer" agree with the number
_FORMS = {}
for _k in UNITS:
    if UNITS[_k] != ONE[_k]:
        _FORMS[UNITS[_k]] = (ONE[_k], UNITS[_k])
        _FORMS[ONE[_k]] = (ONE[_k], UNITS[_k])
_WORDS = "(" + "|".join(re.escape(w) for w in sorted(_FORMS, key=len, reverse=True)) + ")"


def _agree(m):
    n, w = m.group(1), m.group(2)
    one, many = _FORMS[w]
    return "%s %s" % (n, one if _is_one(n) else many)


# a:b is a time of day only when it is a valid h:mm AND a cue says so (a word like "at" before it, am/pm or
# o'clock after it, or a leading zero like 09:30), and no ratio word (ratio, scale, mix...) comes just before.
# Everything else reads as a ratio: "1:10" -> "1 to 10", "1:75" -> "1 to 75".
_RATIO_CUE = re.compile(r"\b(?:ratios?|scaled?|mix|mixed|aspect|odds|dilut\w*|proportions?)\b\W*(?:\w+\W+){0,2}$", re.I)
_TIME_BEFORE = re.compile(r"\b(?:at|by|until|till|from|before|after|around|since|between|and|to)\s+$", re.I)
_TIME_AFTER = re.compile(r"\s*(?:[ap]\.?m\b|o'?clock\b)", re.I)


def _clock_or_ratio(m):
    raw, a, b = m.group(0), m.group(1), m.group(2)
    before, after = m.string[:m.start()], m.string[m.end():]
    clock = re.fullmatch(r"\d{1,2}:\d{2}", raw) and int(a) < 24 and int(b) < 60
    cue = _TIME_BEFORE.search(before) or _TIME_AFTER.match(after) or re.fullmatch(r"0\d:\d{2}", raw)
    if clock and cue and not _RATIO_CUE.search(before):
        return raw
    return "%s to %s" % (a, b)


def speakable(text):
    s = text
    for k, v in SUP.items():
        s = s.replace(k, v)
    # big-O family
    s = re.sub(r"(?<![A-Za-z])([OΘΩo])\(\s*([^()]*(?:\([^()]*\)[^()]*)*)\)", _bigo, s)
    # versions: v1.2.3 / version 2.0 -> "version 1 point 2 point 3"
    s = re.sub(r"\b[vV](\d+(?:\.\d+)+)\b", lambda m: "version " + m.group(1).replace(".", " point "), s)
    s = re.sub(r"(?<=\bversion )(\d+(?:\.\d+){2,})\b", lambda m: m.group(1).replace(".", " point "), s)
    # times of day stay ("at 12:30", "9:15 pm"); other a:b are ratios, "a to b"
    s = re.sub(r"(?<![\d:])(" + NUM + r")\s*:\s*(" + NUM + r")(?![\d:])", _clock_or_ratio, s)
    # dimensions 1920x1080 / 3 × 4
    s = re.sub(r"(?<![\w.])(" + NUM + r")\s*[x×]\s*(" + NUM + r")(?![\w])", r"\1 by \2", s)
    # multipliers 26×, 30x, ×2
    s = re.sub(r"(?<![\w.])(" + NUM + r")\s*(?:×|x)(?![\w])", r"\1 times", s)
    s = re.sub(r"[×✕]\s*(" + NUM + r")", r"times \1", s)
    # ranges 10-20 kPa, 3–5 (en dash); keep dates like 2026-12-05 and phone-ish runs
    s = re.sub(r"(?<![\w.\-])(" + NUM + r")\s*[–—]\s*(" + NUM + r")(?![\w.\-])", r"\1 to \2", s)
    s = re.sub(r"(?<![\w.\-])(" + NUM + r")-(" + NUM + r")(?![\w.\-])", r"\1 to \2", s)
    # powers 10^6, x^2
    s = re.sub(r"(\w+)\s*\^\s*(-?\w+)", lambda m: _power(m.group(1), m.group(2).replace("-", "minus ")), s)
    # Greek and maths symbols
    for k, v in GREEK.items():
        s = s.replace(k, v)
    for k, v in SIGNS:
        s = s.replace(k, v)
    # number + unit (unit must end at a word edge)
    s = re.sub(r"(?<![\w.])(" + NUM + r")\s?" + _U + r"(?![\w/])", _num_unit, s)
    s = re.sub(r"(?<![\w.])(" + NUM + r") " + _WORDS + r"\b", _agree, s)
    s = re.sub(r"(?<![\w.])(" + NUM + r")\s?°(?![CF])", r"\1 degrees", s)
    s = re.sub(r"(" + NUM + r")\s?%", r"\1 percent", s)
    for k in sorted(BARE, key=len, reverse=True):
        s = re.sub(r"(?<![\w/])" + re.escape(k) + r"(?![\w/])", UNITS[k], s)
    s = re.sub(r"(?<=\w)\s*&\s*(?=\w)", " and ", s)
    return re.sub(r"\s+", " ", s).strip()


# what a reader would still trip over; used by tests and by `vw.py say --check`
LEFT = [r"\b[OΘΩ]\([^()]*\)?", NUM + r"\s*:\s*" + NUM, r"[×^µμΔ∆≥≤≠≈±↔→←√∞²³]", NUM + r"\s?(?:x|X)\b", NUM + r"\s?%",
        NUM + r"\s?" + _U + r"(?![\w/])", r"(?<![\w.\-])" + NUM + r"\s?[-–—]\s?" + NUM, r"\b[vV]\d+\.\d", r"->|=>|>=|<=|!=",
        r"(?<![\w/])(?:kPa|MPa|GHz|MHz|m/s)(?![\w/])", r"\w\^\w"]


# rule name -> what it claims in raw text; overlaps() shows spans two rules both claim
RULES = [("big-O", r"(?<![A-Za-z])[OΘΩo]\([^()]*\)"), ("version", r"\b[vV]\d+(?:\.\d+)+\b"),
         ("ratio/clock", r"(?<![\d:])" + NUM + r"\s*:\s*" + NUM + r"(?![\d:])"),
         ("dimensions", r"(?<![\w.])" + NUM + r"\s*[x×]\s*" + NUM + r"(?!\w)"),
         ("multiplier", r"(?<![\w.])" + NUM + r"\s*[x×](?!\w)|[×✕]\s*" + NUM),
         ("range", r"(?<![\w.\-])" + NUM + r"\s*[-–—]\s*" + NUM + r"(?![\w.\-])"),
         ("power", r"\w+\s*\^\s*-?\w+"), ("sign", r"≥|>=|≤|<=|≠|!=|≈|~|±|↔|→|->|←|=>"),
         ("number+unit", r"(?<![\w.])" + NUM + r"\s?" + _U + r"(?![\w/])"), ("percent", NUM + r"\s?%")]


def overlaps(text):
    """Pairs of different rules whose matches overlap in the raw text: [(rule_a, frag_a, rule_b, frag_b)]."""
    hits = [(n, m.start(), m.end(), m.group(0)) for n, p in RULES for m in re.finditer(p, text)]
    out = []
    for i, (n1, s1, e1, f1) in enumerate(hits):
        for n2, s2, e2, f2 in hits[i + 1:]:
            if n1 != n2 and s1 < e2 and s2 < e1:
                out.append((n1, f1, n2, f2))
    return out


def leftovers(text):
    out = []
    clocks = [(k.start(), k.end()) for k in re.finditer(r"(?<![\d:])(" + NUM + r")\s*:\s*(" + NUM + r")(?![\d:])", text)
              if _clock_or_ratio(k) == k.group(0)]
    for p in LEFT:
        for m in re.finditer(p, text):
            if p == LEFT[1] and any(a <= m.start() < b for a, b in clocks):
                continue  # a clock time reads fine
            out.append(m.group(0))
    return out
