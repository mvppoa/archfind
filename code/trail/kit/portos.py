"""Which havens a journey over the water would have used, when no text names them: of the havens in use in those years, the pair that costs the least time by land and sea."""
import math
ISLE = dict(GB="britain", IE="ireland", JE="jersey", GG="guernsey", IM="man", **{"GB-WIT": "wight"}); shore = lambda cc: ISLE.get(cc, "continent")
USHANT, LAND_END = (-5.4, 48.6), (-5.9, 49.9)


def miles(a, b): return 69.1 * math.hypot(a[1] - b[1], (a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)))


def sail(a, b):
    """Miles by sea, round the end of Brittany and of Cornwall where the straight line would cross them."""
    south, north = sorted((a, b), key=lambda p: p[1])
    if south[1] < 48.2 and south[0] < 3 and north[1] > 48.4: return miles(south, USHANT) + miles(USHANT, north) + (0 if north[0] > -5.3 else 30)
    west, east = sorted((a, b)); return miles(west, LAND_END) + miles(LAND_END, east) if west[0] < -4.5 and west[1] > 50.6 and east[0] > -4.5 and east[1] < 51.2 else miles(a, b)


def pair(a, b, ports, land=1.0, sea=0.9):
    """a, b: (point, cc). ports: name -> (point, cc). The names of the haven of leaving and of landing."""
    here, there = ([(n, p) for n, (p, cc) in ports.items() if shore(cc) == shore(x[1])] for x in (a, b))
    return min((land * miles(a[0], p) + sea * sail(p, q) + land * miles(q, b[0]), n, m) for n, p in here for m, q in there)[1:]
