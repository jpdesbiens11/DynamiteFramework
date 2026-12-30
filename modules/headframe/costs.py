"""What an option costs (0.2.0, D-F-017, JP: « identifier les outils et modèles adéquats selon leur $$$, les infrastructures »): a
model, the place where it runs, and the money it takes -- plain dictionaries in, figures out.

  a month    seats x price, or tokens x price of a million, or a server (a month, or hours x price of an hour), plus electricity;
  use        only what is paid by the token follows the number of requests (the « x 2, x 5 » of the page);
  at first   a machine is paid once, and again at the end of its life; the set-up is hours of people;
  people     upkeep and set-up in hours x hourly rate; without a rate they are shown in hours, never turned into money;
  missing    a cost with a missing field is None, and says which field: an unknown is never read as « free ».
Prices typed in another currency are multiplied by « fx » (all but the electricity, bought here).
"""
import datetime as dt
import math

MONTHS = 36
STALE_DAYS = 90
FACTORS = (1, 2, 5, 10)  # « et si l'usage grandit ? »
# what each place cannot do without; a tuple inside: one of these groups is enough
NEEDS = {"web": ("seats", "seat_month"), "api": ("requests_month", "tokens_in", "tokens_out", "price_in", "price_out"),
         "vps": ("fixed_month",), "gpu_rent": ((("fixed_month",), ("hour_price", "hours_month")),), "gpu_local": ("purchase", "life_years"), "pc": ()}
PRICES = ("seat_month", "price_in", "price_out", "fixed_month", "hour_price", "purchase")  # what a provider asks: a source and a date go with it
# half a price is no price: a field that is given asks for the ones it is multiplied by
TOKENS = ("requests_month", "tokens_in", "tokens_out", "price_in", "price_out")
WITH = {"seat_month": ("seats",), "price_in": TOKENS, "price_out": TOKENS, "hour_price": ("hours_month",), "purchase": ("life_years",),
        "life_years": ("purchase",), "power_w": ("hours_month", "power_price")}


def missing(o):
    """The fields still needed to work the cost out, in order."""
    out = []
    for need in NEEDS[o["place"]]:
        if isinstance(need, tuple):
            if not any(all(o[f] is not None for f in group) for group in need):
                out += [f for f in max(need, key=lambda g: sum(o[f] is not None for f in g)) if o[f] is None]
        elif o[need] is None:
            out.append(need)
    for given, others in WITH.items():
        if o[given] is not None:
            out += [f for f in others if o[f] is None and f not in out]
    return out


def cost(o, rate, today=None):
    """{missing, fixed, usage, month, first, people_month, people_first, year1, year3, per_request, renewals, stale, sourced, fits, curves}."""
    fx = o["fx"] or 1
    lacks = missing(o)
    hours = {"admin": o["admin_hours"], "setup": o["setup_hours"]}
    today = today or dt.date.today().isoformat()
    stale = bool(o["price_date"]) and (dt.date.fromisoformat(today) - dt.date.fromisoformat(o["price_date"])).days > STALE_DAYS
    fits = None if o["memory_gb"] is None or o["memory_need"] is None else o["memory_need"] <= o["memory_gb"]
    out = {"missing": lacks, "stale": stale, "sourced": bool(o["source"] and o["price_date"]) or all(o[f] is None for f in PRICES), "fits": fits, "hours": hours,
           "people_counted": rate is not None or not (o["admin_hours"] or o["setup_hours"])}
    if lacks:
        return dict(out, **{k: None for k in ("fixed", "usage", "month", "first", "people_month", "people_first", "year1", "year3", "per_request", "renewals", "curves")})

    def v(name):
        return o[name] or 0
    fixed = (v("seats") * v("seat_month") + v("fixed_month") + v("hour_price") * v("hours_month")) * fx
    fixed += v("power_w") / 1000.0 * v("hours_month") * v("power_price")
    usage = v("requests_month") * (v("tokens_in") * v("price_in") + v("tokens_out") * v("price_out")) / 1e6 * fx
    first = v("purchase") * fx
    people_month = v("admin_hours") * rate if rate is not None else 0
    people_first = v("setup_hours") * rate if rate is not None else 0
    renewals = math.ceil(MONTHS / (12.0 * o["life_years"])) if first and o["life_years"] else 1
    month = fixed + usage
    parts = {"fixed": fixed, "usage": usage, "first": first, "people_month": people_month, "people_first": people_first}
    return dict(out, curves={str(f): curve(parts, o["life_years"], f) for f in FACTORS}, fixed=round(fixed, 2), usage=round(usage, 2), month=round(month, 2), first=round(first, 2), people_month=round(people_month, 2),
                people_first=round(people_first, 2), renewals=renewals, year1=round(first + people_first + 12 * (month + people_month), 2),
                year3=round(first * renewals + people_first + MONTHS * (month + people_month), 2),
                per_request=round(month / o["requests_month"], 4) if o["requests_month"] else None)


def spent(c, life_years, month, factor=1):
    """Money spent after `month` months, for a use multiplied by `factor`."""
    times = 1 + (math.floor((month - 1e-9) / (12.0 * life_years)) if c["first"] and life_years and month else 0)
    return c["first"] * times + c["people_first"] + month * (c["fixed"] + c["usage"] * factor + c["people_month"])


def curve(c, life_years, factor=1):
    """The corners of the line « money spent, month after month »: [[month, amount], …]; a machine bought again makes a step."""
    out = [[0, round(spent(c, life_years, 0, factor), 2)]]
    every = 12.0 * life_years if c["first"] and life_years else MONTHS
    n = 1
    while n * every < MONTHS:
        at = n * every
        before = spent(c, life_years, at, factor)
        out += [[round(at, 2), round(before, 2)], [round(at, 2), round(before + c["first"], 2)]]
        n += 1
    return out + [[MONTHS, round(spent(c, life_years, MONTHS, factor), 2)]]


def allowed(o):
    """An option that can be kept: its cost is known, nobody set it aside, the data may go there, the model fits in the memory."""
    return o["cost"]["month"] is not None and o["status"] != "dropped" and o["data_ok"] != "no" and o["cost"]["fits"] is not False


def leaders(options, factor=1):
    """[{code, start, ties}]: the cheapest of the options allowed, month after month (start: the month it takes the lead), over three years;
    ties: the codes that cost the same all along -- two free options, for example, are named together."""
    ready, out = [o for o in options if allowed(o)], []
    if len(ready) < 2:
        return []
    for month in range(1, MONTHS + 1):
        price = {o["code"]: round(spent(o["cost"], o["life_years"], month, factor), 2) for o in ready}
        best = min(ready, key=lambda o: (price[o["code"]], o["status"] != "chosen", o["number"]))["code"]
        same = [c for c in price if c != best and price[c] == price[best]]
        if not out or out[-1]["code"] != best:
            out.append({"code": best, "start": month if out else 0, "ties": same})
        else:
            out[-1]["ties"] = [c for c in out[-1]["ties"] if c in same]
    return out
