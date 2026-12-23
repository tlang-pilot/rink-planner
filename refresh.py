import json, re, sys, subprocess, datetime, zoneinfo
from concurrent.futures import ThreadPoolExecutor
B = "https://www.toronto.ca/data/parks/live/"
def get(p, need=False):
    for _ in range(3):
        r = subprocess.run(["curl", "-sS", "-m", "25", "-w", "\n%{http_code}", B + p], capture_output=True, text=True)
        body, _, code = r.stdout.rpartition("\n")
        if code == "200":
            try: return json.loads(body)
            except ValueError: pass
        if code == "404" and not need: return None
    sys.exit("STOP: could not read " + p + " (" + code + ") " + r.stderr[:200])
old = json.load(open("site/rink-data.json")); known = {r["id"]: r for r in old["rinks"]}
ups = get("skate_allupdates.json", True)["locations"]
ids = sorted({int(k[3:]) for k in ups} | set(known))
def load(i):
    if i not in known:
        f = get(f"locations/{i}/facilities.json") or {}
        if not any(re.search(r"outdoor rink|skate trail", a.get("title") or "", re.I) for a in f.get("assets") or []): return None
        n = get(f"locations/{i}/info.json")
        if not n or not n.get("lat"): return None
        base = dict(id=i, name=n["title"], addr=(n["address"] or "").strip(), lng=round(float(n["lng"]), 4), lat=round(float(n["lat"]), 4), amen="", district=n["district"] or "", phone=n["phone"] or "")
    else: base = {k: v for k, v in known[i].items() if k != "s"}
    sk = get(f"locations/{i}/skate/info.json") or {"weeks": []}
    return base, [(w["title"], get(f"locations/{i}/skate/{w['json']}")) for w in sk["weeks"]]
with ThreadPoolExecutor(6) as ex: got = [g for g in ex.map(load, ids) if g]
weeks = sorted({w for _, ws in got for w, _ in ws if re.fullmatch(r"\d{4}-\d\d-\d\d", w)})
D = "monday tuesday wednesday thursday friday saturday sunday".split()
def mins(s):
    h, m, a = re.fullmatch(r"\s*(\d+):(\d+) ([AP]M)\s*", s).groups(); return (int(h) % 12 + 12 * (a == "PM")) * 60 + int(m)
def q(m): return f"{m/15:.4f}".rstrip("0").rstrip(".")
P, rinks, total, skipped = [], [], 0, 0
for base, ws in got:
    u = {}
    for w, x in ws:
        for p in (x or {}).get("programs") or []:
            for y in p.get("days") or []:
                key = [re.sub(r"\(unsup", "(Unsup", y["title"].replace("- (U", "(U")), y["age"]]
                if key not in P: P.append(key)
                for t in y["times"]:
                    try: a, b = map(mins, t["title"].split(" - ")); d = D.index(t["day"])
                    except (AttributeError, ValueError): skipped += 1; continue
                    if b <= a or "active" != (t.get("status") or "active"): skipped += 1; continue
                    k = (P.index(key), d, a, b); u[k] = u.get(k, 0) | 1 << weeks.index(w)
    g = {}
    for (p, d, a, b), m in u.items():
        total += bin(m).count("1"); g.setdefault((p, a, b, m), []).append(str(d))
    o = {}
    for (p, a, b, m), ds in g.items(): o.setdefault(p, []).append("".join(sorted(ds)) + f" {q(a)}-{q(b)}" + ("" if m == 15 else f"/{m}"))
    rinks.append({**base, "s": ";".join(f"{p}=" + ",".join(e) for p, e in o.items())})
alerts = {}
for i, v in ups.items():
    i = i[3:]
    if not any(str(r["id"]) == i for r in rinks): continue
    for a in v or []:
        if "indoor" in (a.get("Type") or "").lower() or a["Status"] not in (0, 2): continue
        why = " ".join((a.get("Reason") or a.get("Comments") or "").split())[:140] or "no details given by the City"
        if i not in alerts or a["Status"] == 0: alerts[i] = ["closed" if a["Status"] == 0 else "alert", why]
def count(d): return sum(len(e.split(" ")[0]) * bin(int(e.split("/")[1]) if "/" in e else 15).count("1") for r in d["rinks"] if r["s"] for g in r["s"].split(";") for e in g.split("=")[1].split(","))
was = count(old)
if len(rinks) < 45 or total < was * .5: sys.exit(f"STOP: only {len(rinks)} rinks and {total} sessions, down from {was}. Not publishing.")
now = datetime.datetime.now(zoneinfo.ZoneInfo("America/Toronto")).isoformat(timespec="seconds")
json.dump(dict(updated=now, weeks=weeks, alerts=alerts, programs=P, rinks=rinks), open("site/rink-data.json", "w"), indent=0)
print(f"OK {len(rinks)} rinks, {total} sessions (was {was}), weeks {weeks[0]} to {weeks[-1]}, skipped {skipped}, new rinks {[r['name'] for r in rinks if r['id'] not in known]}, alerts {alerts}")
