"""Control points -> transforms (affine, thin plate spline) and leave-one-out error in km."""
import json, math, os
import numpy as np
R = 6378.137


def merc(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat)
    return np.c_[R * lon, R * np.log(np.tan(np.pi / 4 + lat / 2))]


def unmerc(M):
    return np.c_[np.degrees(M[:, 0] / R), np.degrees(2 * np.arctan(np.exp(M[:, 1] / R)) - np.pi / 2)]


def load(path):
    d = json.load(open(path, encoding="utf-8"))
    d = d.get("items", [d])[0]
    f = d["body"]["features"]
    return (np.array([x["properties"]["resourceCoords"] for x in f], float),
            np.array([x["geometry"]["coordinates"] for x in f], float))


def _u(d):
    with np.errstate(all="ignore"):
        return np.nan_to_num(d ** 2 * np.log(d))


class Affine:
    def __init__(s, a, b):
        s.w = np.linalg.lstsq(np.c_[np.ones(len(a)), a], b, rcond=None)[0]

    def __call__(s, q):
        return np.c_[np.ones(len(q)), q] @ s.w


class TPS:
    """lam > 0 smooths: useful when points themselves are noisy."""
    def __init__(s, a, b, lam=0.0):
        s.c, s.k = a.mean(0), np.abs(a - a.mean(0)).max() or 1
        s.a = (a - s.c) / s.k
        n = len(a)
        K = _u(np.linalg.norm(s.a[:, None] - s.a[None], axis=2)) + lam * np.eye(n)
        Q = np.c_[np.ones(n), s.a]
        s.w = np.linalg.solve(np.block([[K, Q], [Q.T, np.zeros((3, 3))]]), np.r_[b, np.zeros((3, 2))])

    def __call__(s, q):
        q = (np.asarray(q, float) - s.c) / s.k
        return np.c_[_u(np.linalg.norm(q[:, None] - s.a[None], axis=2)), np.ones(len(q)), q] @ s.w


def loo(make, px, ll):
    M = merc(ll[:, 0], ll[:, 1])
    s = np.cos(np.radians(ll[:, 1]))
    return np.array([np.linalg.norm(make(np.delete(px, i, 0), np.delete(M, i, 0))(px[i:i + 1])[0] - M[i]) * s[i]
                     for i in range(len(px))])


if __name__ == "__main__":
    P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "piloto", "anot")
    for f in sorted(os.listdir(P)):
        px, ll = load(os.path.join(P, f))
        print(f, len(px))
        for n, mk in (("affine", Affine), ("tps", TPS), ("tps smooth", lambda a, b: TPS(a, b, .05))):
            if n != "affine" and len(px) < 6:
                continue
            e = loo(mk, px, ll)
            i = e.argmax()
            print(f"   {n:10} LOO median {np.median(e):.3f} max {e[i]:.3f} km at px {px[i]} {ll[i].round(3)}")
