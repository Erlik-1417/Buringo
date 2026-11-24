"""Plain-python test of the favela_res unit families (no Blender needed: build_unit only builds mesh data).

    python tools/test_favela_res_families.py

For every family and a grid of plot widths / depths / storeys / party-wall variants it
  1. generates the unit spec,
  2. builds its geometry with unit.build_unit on gently sloping ground (raises if an opening does not fit its wall),
  3. runs families.check_unit and expects: no errors, except that homes below 4.3 m / 24 m2 must be rejected (R1)
     while small shops are only warned,
  4. checks that the approved Composition V2 units also pass check_unit.
Writes verification/favela_res_family_test.json and exits 1 on any failure.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from favela_res import families as F  # noqa: E402
from favela_res.unit import build_unit  # noqa: E402
from favela_res.data.composition_v2 import UNITS as V2  # noqa: E402

WIDTHS = [4.4, 5.0, 5.6, 6.2, 7.0, 7.5]
DEPTHS = [4.4, 5.2, 6.0, 6.6, 7.5, 9.0]


def gz(x, y):
    return -0.10 - 0.04 * y            # ground falls 4 % towards the back, 10 cm below the floor at the front


def cases():
    k = 0
    for W in WIDTHS:
        for D in DEPTHS:
            k += 1
            yield "D_row", F.d_row(f"R{k}", W, D, storeys=2, party=("left", "right"), k=k)
            yield "D_row", F.d_row(f"R{k}b", W, D, storeys=3 if (W >= 5.6 and D >= 6.0) else 2, party=("left",), k=k + 1)
            yield "C_expand", F.c_expand(f"C{k}", W, D, storeys=3 if D >= 6.0 else 2, party=("right",), stair_side="left", k=k)
            yield "C_expand", F.c_expand(f"C{k}b", W, D, storeys=2, party=(), stair_side=None, k=k + 2)
            yield "D_low", F.d_low(f"L{k}", W, D, party=("left",), shop=True, sign="MERCEARIA", stair_side="right" if D >= 5.0 else None, k=k)
            yield "D_sheet", F.d_sheet(f"S{k}", W, D, party=("right",), tower_side="left", k=k)
            yield "Old_plastered", F.old_plastered(f"O{k}", W, D, party=("right",), k=k)
    yield "D_low", F.d_low("SMALL_SHOP", 3.6, 4.0, party=("left", "right"), shop=True, k=3)   # R1: small shop -> warning, not error


def main():
    rows, fails = [], []
    for fam, u in cases():
        try:
            c, info = build_unit(u, gz)
            nfaces = sum(len(mb.f) for mb in c.values())
            chk = F.check_unit(u)
            small_home = u["use"] == "home" and (min(u["W"], u["D"]) < 4.3 or u["W"] * u["D"] < 24)
            other = [e for e in chk["errors"] if not e.startswith("below family-home guideline")]
            # expected: geometry builds; only undersized HOMES are rejected (R1), everything else passes the rules
            ok = nfaces > 0 and not other and (bool(chk["errors"]) == small_home)
            rows.append(dict(family=fam, id=u["id"], W=u["W"], D=u["D"], storeys=len(u["floors"]), use=u["use"], faces=nfaces, rejected_small_home=small_home,
                             openings=len(info["openings"]), errors=chk["errors"], warnings=chk["warnings"], ok=ok))
            if not ok:
                fails.append((fam, u["id"], chk["errors"]))
        except Exception as e:  # noqa: BLE001
            fails.append((fam, u["id"], repr(e)))
            rows.append(dict(family=fam, id=u["id"], W=u["W"], D=u["D"], exception=repr(e), ok=False))
    v2 = {u["id"]: F.check_unit(u) for u in V2}
    v2_fail = {k: v["errors"] for k, v in v2.items() if v["errors"]}
    summary = dict(cases=len(rows), passed=sum(r["ok"] for r in rows), valid_units=sum(1 for r in rows if r["ok"] and not r.get("rejected_small_home")),
                   correctly_rejected_small_homes=sum(1 for r in rows if r["ok"] and r.get("rejected_small_home")), failures=fails, v2_units_errors=v2_fail,
                   per_family={f: sum(1 for r in rows if r["family"] == f and r["ok"]) for f in F.FAMILIES},
                   small_shop=[r for r in rows if r["id"] == "SMALL_SHOP"])
    out = ROOT / "verification" / "favela_res_family_test.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(dict(summary=summary, cases=rows), indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "failures"}, indent=1))
    for f in fails[:20]:
        print("FAIL", f)
    sys.exit(0 if not fails and not v2_fail else 1)


if __name__ == "__main__":
    main()
