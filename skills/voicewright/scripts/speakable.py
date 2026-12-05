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
    "mg": "milligrams", "kg": "kilograms", "g": "grams", "lb": "pounds", "lbs": "pounds",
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
            "Gbps": "gigabit per second", "fps": "frame per second", "lbs": "pound", "°C": "degree Celsius",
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


def _num_unit(m):
    n, u = m.group(1), m.group(2)
    word = ONE[u] if n in ("1", "1.0") else UNITS[u]
    return "%s %s" % (n, word)


def speakable(text):
    s = text
    for k, v in SUP.items():
        s = s.replace(k, v)
    # big-O family
    s = re.sub(r"(?<![A-Za-z])([OΘΩo])\(\s*([^()]*(?:\([^()]*\)[^()]*)*)\)", _bigo, s)
    # versions: v1.2.3 / version 2.0 -> "version 1 point 2 point 3"
    s = re.sub(r"\b[vV](\d+(?:\.\d+)+)\b", lambda m: "version " + m.group(1).replace(".", " point "), s)
    s = re.sub(r"(?<=\bversion )(\d+(?:\.\d+){2,})\b", lambda m: m.group(1).replace(".", " point "), s)
    # times of day stay (12:30); ratios a:b become "a to b"
    s = re.sub(r"(?<![\d:])(" + NUM + r")\s*:\s*(" + NUM + r")(?![\d:])",
               lambda m: m.group(0) if re.fullmatch(r"\d{1,2}:\d{2}", m.group(0).replace(" ", "")) and int(m.group(1)) < 24 and " " not in m.group(0)
               else "%s to %s" % (m.group(1), m.group(2)), s)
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
    s = re.sub(r"(?<![\w.])(" + NUM + r")\s?°(?![CF])", r"\1 degrees", s)
    s = re.sub(r"(" + NUM + r")\s?%", r"\1 percent", s)
    for k in sorted(BARE, key=len, reverse=True):
        s = re.sub(r"(?<![\w/])" + re.escape(k) + r"(?![\w/])", UNITS[k], s)
    s = re.sub(r"(?<=\w)\s*&\s*(?=\w)", " and ", s)
    return re.sub(r"\s+", " ", s).strip()


# what a reader would still trip over; used by tests and by `vw.py say --check`
LEFT = [r"\b[OΘΩ]\(", r"\d\s*:\s*\d", r"[×^µμΔ∆≥≤≠≈±↔→←√∞²³]", r"\d\s?(?:x|X)\b", r"\d\s?%",
        r"\d\s?" + _U + r"(?![\w/])", r"(?<![\w.\-])\d+(?:\.\d+)?\s?[-–—]\s?\d", r"\b[vV]\d+\.\d", r"->|=>|>=|<=|!=",
        r"(?<![\w/])(?:kPa|MPa|GHz|MHz|m/s)(?![\w/])", r"\w\^\w"]


def leftovers(text):
    out = []
    for p in LEFT:
        for m in re.finditer(p, text):
            if p == r"\d\s*:\s*\d" and re.search(r"(?<!\d)\d{1,2}:\d{2}(?!\d)", text[max(0, m.start() - 2):m.end() + 2]):
                continue  # a clock time reads fine
            out.append(m.group(0))
    return out
