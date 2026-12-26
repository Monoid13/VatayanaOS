"""Money and dates in the calculator's Algebra: loans, savings, and the days between two dates."""
import datetime
import re

import mpmath
import sympy as s

import vatayana_algebra as algebra
from vatayana_calculator import Problem, between, moved, no_answer

MONEY = r"[\d][\d.,' ]*"
RATE = r"(?:at|with|zu|mit|bei|al|à|avec|,|利率)?\s*(?P<rate>[\d.,]+)\s*%(?:\s*(?:interest|zinsen|de interés|d['’]intérêts?|a year|per year|p\.\s?a\.))?"
TIME = r"(?:for|über|auf|für|in|durante|a|pendant|sur|en|after|,)?\s*(?P<time>[\d.,]+)\s*(?P<unit>years?|months?|jahren?|jahre|monaten?|monate|años?|mes(?:es)?|ans?|années?|mois|年|个月)"
OFTEN = r"(?:[\s,]+(?:compounded\s+)?(?P<often>yearly|annually|monthly|quarterly|weekly|daily|continuously|half-yearly|semi-annually|jährlich|monatlich|vierteljährlich|täglich|anualmente|mensualmente|annuellement|mensuellement))?"
MORE = r"(?:[\s,]+(?:plus|and|und|y|et|with|\+)?\s*(?P<more>[\d.,]+)\s*(?:a|per|every|each|pro|im|al|por|par)\s*(?P<each>month|year|monat|jahr|mes|año|mois|an))?"
LOAN = re.compile(rf"(?:loan|mortgage|credit|borrow|kredit|darlehen|hypothek|préstamo|hipoteca|prêt|crédit|贷款)\s+(?:of\s+|über\s+|von\s+|de\s+)?(?P<sum>{MONEY}?)\s*{RATE}\s*{TIME}", re.I)
SAVE = re.compile(rf"(?:(?:invest|save|savings?|deposit|compound interest(?:\s+on|\s+of)?|sparen|anlegen|zinseszins(?:\s+auf)?|invertir|ahorrar|investir|épargner|placer|存款)\s+(?:of\s+|von\s+|de\s+)?)(?P<sum>{MONEY}?)\s*{RATE}\s*{TIME}{OFTEN}{MORE}", re.I)
PRESENT = re.compile(rf"present value\s+(?:of\s+)?(?P<sum>{MONEY}?)\s*(?:{TIME}\s*{RATE}|{RATE.replace('rate>', 'rate2>')}\s*{TIME.replace('time>', 'time2>').replace('unit>', 'unit2>')})", re.I)
FLOWS = re.compile(r"(?P<kind>npv|net present value|irr|internal rate of return)\s*(?:of\s+|\()?\s*(?P<rest>[^()]+)\)?", re.I)
TIMES = {"y": 1, "a": 1, "j": 1, "m": 12, "q": 4, "v": 4, "w": 52, "d": 365, "t": 365, "h": 2, "s": 2}

SYSTEMS = {word: base for base, words in ((2, "binary binär binario binaire 二进制"), (8, "octal oktal 八进制"), (10, "decimal dezimal décimal 十进制"), (16, "hexadecimal hex hexadezimal hexadécimal 十六进制")) for word in words.split()}
SYSTEM = "|".join(sorted(SYSTEMS, key=len, reverse=True))
WRITTEN = re.compile(rf"(?:convert\s+)?(?:(?P<sign>0[xbo])(?P<rest>[0-9a-f]+)|(?P<digits>[0-9][0-9a-f]*|[a-f]+[0-9][0-9a-f]*))(?:\s*(?:from\s+)?(?P<one>{SYSTEM}))?(?:\s*(?:in|to|into|as|als|nach|en|a|转换?为?)\s*(?P<two>{SYSTEM}))?", re.I)

MONTHS = {name: at for names in ("january february march april may june july august september october november december", "jan feb mar apr may jun jul aug sep oct nov dec", "januar februar märz april mai juni juli august september oktober november dezember",
                                 "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre", "janvier février mars avril mai juin juillet août septembre octobre novembre décembre") for at, name in enumerate(names.split(), 1)} | {"sept": 9, "okt": 10, "dez": 12, "mai": 5}
MONTH = "|".join(sorted(MONTHS, key=len, reverse=True))
DAY = rf"(?:\d{{4}}-\d{{1,2}}-\d{{1,2}}|\d{{1,2}}\.\s?\d{{1,2}}\.\s?\d{{4}}|\d{{1,2}}/\d{{1,2}}/\d{{4}}|\d{{4}}年\d{{1,2}}月\d{{1,2}}日|\d{{1,2}}月\d{{1,2}}日|(?:\d{{1,2}}(?:st|nd|rd|th|\.)?\s+(?:of\s+|de\s+)?(?:{MONTH})\.?|(?:{MONTH})\.?\s+\d{{1,2}}(?:st|nd|rd|th)?)(?:,?\s+(?:de\s+)?\d{{4}})?|today|tomorrow|yesterday|heute|morgen|gestern|hoy|mañana|ayer|aujourd['’]hui|demain|hier|今天|明天|昨天|now|christmas|weihnachten|navidad|noël|圣诞节|new year)"
SPAN = r"(?P<count>\d+)\s*(?P<span>days?|weeks?|months?|years?|tage?n?|wochen?|monate?n?|jahre?n?|días?|semanas?|mes(?:es)?|años?|jours?|semaines?|mois|ans?|années?|天|周|个月|年)"
BETWEEN = re.compile(rf"(?:(?:how many\s+)?(?:days|weeks|time|months|years)|(?:wie viele\s+)?tage|(?:cuántos\s+)?días|(?:combien de\s+)?jours)\s+(?:are there\s+)?(?:between|from|zwischen|von|entre|del?|du)\s+(?:the\s+|dem\s+|el\s+|le\s+)?(?P<one>{DAY})\s+(?:and|to|until|und|bis|y|al?|et|au)\s+(?:the\s+|zum\s+|dem\s+|el\s+|le\s+)?(?P<two>{DAY})|(?P<one2>{DAY})\s*(?:到|和|至)\s*(?P<two2>{DAY})(?:之间)?(?:有)?(?:几天|多少天)?", re.I)
UNTIL = re.compile(rf"(?:(?:how many|wie viele|cuántos|combien de)\s+)?(?:days|weeks|time|tage|días|jours|how long)\s+(?:is it\s+|sind es\s+|faltan\s+|reste-t-il\s+)?(?:until|till|to|since|bis(?:\s+zum)?|seit(?:\s+dem)?|hasta(?:\s+el)?|desde(?:\s+el)?|para(?:\s+el)?|jusqu['’]au|avant(?:\s+le)?|depuis(?:\s+le)?)\s+(?:the\s+)?(?P<day>{DAY})", re.I)
WEEKDAY = re.compile(rf"(?:(?:what|which)\s+(?:day|weekday)(?:\s+of the week)?\s+(?:is|was|will be|does)|(?:welcher|was für ein)\s+(?:wochen)?tag\s+(?:ist|war)(?:\s+der)?|qué día (?:de la semana )?(?:es|fue|era)(?:\s+el)?|quel jour (?:est|était|tombe)(?:\s+le)?|weekday(?:\s+of)?)\s+(?:the\s+)?(?P<day>{DAY})(?:\s+(?:on|fall on))?|(?P<day2>{DAY})\s*是?星期几", re.I)
LATER = re.compile(rf"{SPAN}\s*(?P<way>after|from|before|nach(?:\s+dem)?|ab|vor(?:\s+dem)?|después del?|antes del?|après(?:\s+le)?|avant(?:\s+le)?)\s+(?:the\s+)?(?P<day>{DAY})|(?P<day2>{DAY})\s*(?P<sign>[+\-−])\s*{SPAN.replace('count>', 'count2>').replace('span>', 'span2>')}|(?P<day3>{DAY})\s*(?P<way3>后|前)?\s*{SPAN.replace('count>', 'count3>').replace('span>', 'span3>')}(?P<way4>后|前)", re.I)
LEAP = re.compile(r"(?:is|ist|es|est-ce que)\s+(\d{1,4})\s+(?:a\s+|ein\s+|bisiesto|bissextile|est\s+)?\s*(?:leap\s*year|schaltjahr|bissextile|年是闰年吗)?", re.I)
WEEK = re.compile(rf"(?:week number|calendar week|week|kalenderwoche|semana|semaine)\s+(?:of|vom|del?|du)\s+(?:the\s+)?(?P<day>{DAY})", re.I)
AGE = re.compile(rf"(?:how old is (?:someone|somebody|a person)\s+|age (?:of (?:someone|somebody)\s+)?|how old am i\s+(?:if\s+)?(?:i was\s+)?)born\s+(?:on\s+)?(?:the\s+)?(?P<day>{DAY})", re.I)


def today():
    return datetime.date.today()


def read_day(text, later=False):
    """A date as people write it. 3/4/2025 is only clear if one of them can't be a month."""
    text = re.sub(r"\s+", " ", text.strip().lower())
    now = today()
    for words, days in (("today heute hoy aujourd'hui aujourd’hui 今天 now", 0), ("tomorrow morgen mañana demain 明天", 1), ("yesterday gestern ayer hier 昨天", -1)):
        if text in words.split():
            return now + datetime.timedelta(days=days)
    text = {**dict.fromkeys(("christmas", "weihnachten", "navidad", "noël", "圣诞节"), "25 december"), "new year": "1 january"}.get(text, text)
    try:
        if found := re.fullmatch(r"(\d{4})(?:-|年)(\d{1,2})(?:-|月)(\d{1,2})日?", text):
            return datetime.date(*map(int, found.groups()))
        if found := re.fullmatch(r"(\d{1,2})\.\s?(\d{1,2})\.\s?(\d{4})", text):
            return datetime.date(int(found[3]), int(found[2]), int(found[1]))
        if found := re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text):
            a, b, year = map(int, found.groups())
            if a <= 12 and b <= 12 and a != b:
                raise Problem("Write the month as a word, such as 3 April 2025, so that it's clear")
            return datetime.date(year, *((a, b) if b > 12 else (b, a)))
        if found := re.fullmatch(r"(\d{1,2})月(\d{1,2})日", text):
            month, day, year = int(found[1]), int(found[2]), None
        else:
            found = re.fullmatch(rf"(?:(\d{{1,2}})(?:st|nd|rd|th|\.)?\s+(?:of\s+|de\s+)?({MONTH})\.?|({MONTH})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?)(?:,?\s+(?:de\s+)?(\d{{4}}))?", text)
            month, day, year = MONTHS[found[2] or found[3]], int(found[1] or found[4]), int(found[5]) if found[5] else None
        if year is None:                                    # the next one, for “days until 25 December”
            found = datetime.date(now.year, month, day)
            return datetime.date(now.year + 1, month, day) if later and found < now else found
        return datetime.date(year, month, day)
    except ValueError:
        raise Problem("There's no such date") from None


class Everyday:
    """Part of vatayana_algebra's Work."""

    def number_in(self, text):
        return self.q.read_plain(text.strip(" ,"))

    def money(self, value):
        return self.exact(s.Float(str(round(float(value), 2)), 15) if not float(value).is_integer() else s.Integer(int(value)))

    def months(self, count, unit):
        value = self.number_in(count) * (1 if re.match(r"m(?!ayo)|个", unit, re.I) else 12)
        if not 0 < value <= 12000:
            raise no_answer()
        return value

    def loan(self, found):
        """The same amount every month until it's paid back."""
        much, rate, months = self.number_in(found["sum"]), self.number_in(found["rate"]) / 100, self.months(found["time"], found["unit"])
        if not months.is_Integer or not much > 0:
            raise no_answer()
        step = rate / 12
        each = much / months if step == 0 else much * step / (1 - (1 + s.N(step, 40)) ** -months)
        yield self.card("Monthly payment", self.money(each))
        yield self.card("Paid altogether", self.money(each * months))
        yield self.card("Interest", self.money(each * months - much))
        yield self.card("Payments", str(months))

    def savings(self, found):
        much, rate, months = self.number_in(found["sum"]), self.number_in(found["rate"]) / 100, self.months(found["time"], found["unit"])
        often = (found["often"] or "yearly").lower()
        yearly = s.exp(rate) if often.startswith("con") else (1 + rate / TIMES[often[0]]) ** TIMES[often[0]]
        grown = s.N(yearly, 40) ** (months / 12)
        after, paid = much * grown, much
        if found["more"]:
            every = 1 if re.match("m", found["each"], re.I) else 12
            part, count = s.N(yearly, 40) ** s.Rational(every, 12), s.floor(months / every)
            extra = self.number_in(found["more"])
            after += extra * (count if part == 1 else (part ** count - 1) / (part - 1)) * s.N(yearly, 40) ** ((months - count * every) / 12)
            paid += extra * count
        yield self.card("Afterwards", self.money(after))
        yield self.card("Paid in", self.money(paid))
        yield self.card("Interest", self.money(after - paid))
        if rate > 0:
            yield self.card("Doubles after", ["row", self.exact(s.N(s.log(2) / s.log(s.N(yearly, 30)), 4)), " ", ["word", "years"]])
        if often[0] not in "ya" or often.startswith("anual"):
            yield self.card("Interest in one year", ["row", self.exact(s.N((yearly - 1) * 100, 6)), "%"])

    def present(self, found):
        much = self.number_in(found["sum"])
        rate, months = self.number_in(found["rate"] or found["rate2"]) / 100, self.months(found["time"] or found["time2"], found["unit"] or found["unit2"])
        yield self.card("Worth today", self.money(much / (1 + s.N(rate, 40)) ** (months / 12)))

    def flows(self, found):
        """npv 10%, −1000, 300, 400, 500 and irr −1000, 300, 400, 500: one a year, the first one now"""
        parts = [part for part in self.q.cut(algebra.tidy(found["rest"])) if part]
        asks_rate = found["kind"].lower().startswith("i")
        if not asks_rate:
            rate, *parts = parts
            rate = self.q.read(rate if "%" in rate else rate)
        values = [self.q.read(part) for part in parts]
        if len(values) < 2 or any(not v.is_real for v in values):
            raise Problem("Write numbers with commas between them")
        if not asks_rate:
            if not rate > -1:
                raise no_answer()
            yield self.card("Worth today", self.money(sum(v / (1 + s.N(rate, 40)) ** at for at, v in enumerate(values))), note="One a year, and the first one now")
            return
        x = s.Symbol("x")
        poly = s.Poly(sum(v * x ** at for at, v in enumerate(values)), x)
        good = [1 / v - 1 for v in poly.nroots(n=25, maxsteps=200) if v.is_real and v > 0]
        if not good or poly.degree() < 1:
            raise no_answer()
        for v in sorted(good):
            yield self.card("Interest in one year", ["row", self.exact(s.N(v * 100, 7)), "%"], note="One a year, and the first one now")

    def written(self, found):
        """255 in binary, 0xff"""
        base = SYSTEMS[found["one"].lower()] if found["one"] else {"0x": 16, "0b": 2, "0o": 8}[found["sign"].lower()] if found["sign"] else 10
        try:
            value = int(found["rest"] or found["digits"], base)
        except ValueError:
            raise Problem("“{text}” isn't a number", text=found["digits"] or found["rest"]) from None
        if value.bit_length() > 256:
            raise Problem("This is too long")
        wish = SYSTEMS[found["two"].lower()] if found["two"] else None
        found = []
        for title, other in (("Decimal number", 10), ("Binary number", 2), ("Hexadecimal number", 16), ("Octal number", 8)):
            if other != base:
                found.insert(0 if other == wish else len(found), self.card(title, in_base(value, other)))
        yield from found

    # Dates

    @staticmethod
    def day_box(day):
        return ["day", day.isoformat()]

    def gap(self, one, two):
        years, months, weeks, days, whole = between(one, two)
        yield self.card("Days", str(whole))
        out = []
        for count, name, names in ((years, "year", "years"), (months, "month", "months"), (weeks * 7 + days, "day", "days")):
            if count:
                out += [", "] * bool(out) + [f"{count} ", ["word", name if count == 1 else names]]
        if years or months:
            yield self.card("The same in years and months", ["row", *out])
        elif whole >= 14:
            yield self.card("Weeks", ["row", str(whole // 7), *([f" + {whole % 7} ", ["word", "days" if whole % 7 > 1 else "day"]] if whole % 7 else [])])

    def days_between(self, found):
        one, two = read_day(found["one"] or found["one2"]), read_day(found["two"] or found["two2"])
        yield from self.gap(one, two)
        yield self.card("From", self.day_box(one))
        yield self.card("To", self.day_box(two))

    def days_until(self, found):
        past = re.search(r"since|seit|desde|depuis", found[0], re.I)
        day = read_day(found["day"], not past)
        yield from self.gap(today(), day)
        yield self.card("Date", self.day_box(day))

    def weekday(self, found):
        yield self.card("Date", self.day_box(read_day(found["day"] or found["day2"])))

    def later(self, found):
        at = "" if found["day"] else "2" if found["day2"] else "3"
        day = read_day(found["day" + at])
        way = found["way"] if not at else found["sign"] if at == "2" else (found["way3"] or found["way4"])
        count = int(found["count" + at]) * (-1 if re.match(r"before|vor|antes|avant|[-−]|前", way, re.I) else 1)
        if abs(count) > 4000000:
            raise Problem("That date is too far away")
        unit = found["span" + at].lower()
        kind = "weeks" if re.match("w|s|周", unit) else "months" if re.match("m|个", unit) else "years" if re.match("y|ja|a|年", unit) else "days"
        yield self.card("Date", self.day_box(moved(day, count if kind == "years" else 0, count if kind == "months" else 0, count * {"weeks": 7, "days": 1}.get(kind, 0))))

    def leap(self, found):
        year = int(found[1])
        if not year:
            raise Problem("There's no such date")
        yield self.card("Is it a leap year?", ["word", "Yes" if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else "No"])

    def week(self, found):
        day = read_day(found["day"])
        yield self.card("Calendar week", str(day.isocalendar()[1]))
        yield self.card("Date", self.day_box(day))

    def age(self, found):
        day = read_day(found["day"])
        if day > today():
            raise no_answer()
        yield self.card("Age", ["row", str(between(day, today())[0]), " ", ["word", "years"]])
        yield from self.gap(day, today())


def in_base(number, base):
    out = ""
    while number or not out:
        number, left = divmod(number, base)
        out = "0123456789ABCDEF"[left] + out
    return out


def topic(text):
    """Which of these the question is about: (the method, what was found), or None."""
    for pattern, name in ((LOAN, "loan"), (SAVE, "savings"), (PRESENT, "present"), (FLOWS, "flows"), (BETWEEN, "days_between"), (UNTIL, "days_until"), (WEEKDAY, "weekday"), (LATER, "later"), (WEEK, "week"), (AGE, "age")):
        if found := pattern.fullmatch(text):
            return name, found
    if (found := LEAP.fullmatch(text)) and re.search("leap|schalt|bis|闰", text, re.I):
        return "leap", found
    if (found := WRITTEN.fullmatch(text)) and (found["sign"] or found["one"] or found["two"]):
        return "written", found
    return None
