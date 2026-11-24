"""Compare two signatures written by tools/blend_signature.py (plain python, no Blender needed).

    python tools/compare_blend_signatures.py A.json B.json [--ignore-prefix PREFIX ...]

Prints every difference (objects only in one file, per-field object differences, material / world / collection /
render-setting differences) and exits 0 only when the files are geometrically and materially identical.
"""
import json
import sys


def main():
    args = sys.argv[1:]
    ign = [args[i + 1] for i, a in enumerate(args) if a == "--ignore-prefix"]
    files = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--ignore-prefix")]
    A, B = (json.load(open(p)) for p in files[:2])
    keep = lambda n: not any(n.startswith(p) for p in ign)  # noqa: E731
    oa = {k: v for k, v in A["objects"].items() if keep(k)}
    ob = {k: v for k, v in B["objects"].items() if keep(k)}
    diffs = []
    for n in sorted(set(oa) - set(ob)):
        diffs.append(("only in A", n))
    for n in sorted(set(ob) - set(oa)):
        diffs.append(("only in B", n))
    same = 0
    for n in sorted(set(oa) & set(ob)):
        a, b = oa[n], ob[n]
        fields = [f for f in set(a) | set(b) if a.get(f) != b.get(f)]
        if fields:
            diffs.append(("object", n, {f: (a.get(f), b.get(f)) if f != "mw" else "transform differs" for f in fields}))
        else:
            same += 1
    for kind in ("materials", "worlds"):
        for n in sorted(set(A[kind]) | set(B[kind])):
            if A[kind].get(n) != B[kind].get(n):
                diffs.append((kind, n, A[kind].get(n), B[kind].get(n)))
    for k in A["info"]:
        if A["info"][k] != B["info"].get(k):
            diffs.append(("info", k))
    print(f"objects compared: {len(set(oa) & set(ob))}, identical: {same}; materials A/B: {len(A['materials'])}/{len(B['materials'])}")
    for d in diffs[:60]:
        print("DIFF", str(d)[:400])
    print("RESULT", "IDENTICAL" if not diffs else f"{len(diffs)} DIFFERENCES")
    sys.exit(0 if not diffs else 1)


if __name__ == "__main__":
    main()
