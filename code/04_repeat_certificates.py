"""Same property (same UPRN), consecutive certificates lodged within two years.
Main test excludes pairs where either certificate relates to a retrofit/grant scheme (ECO, Green Deal, FiT, RHI,
grant scheme), because those are expected to change. Ratings are reported as up/down, not as 'inconsistency'.
Floor area is the main consistency measure: a >10% change within two years is unlikely to reflect an extension."""
import json, pandas as pd
e = pd.read_csv("data/epc_birmingham_domestic_slim.csv", dtype=str,
                usecols=["uprn", "total_floor_area", "lodgement_date", "current_energy_rating", "transaction_type"])
e = e[e.uprn.notna()].copy()
e["area"] = pd.to_numeric(e.total_floor_area, errors="coerce")
e["d"] = pd.to_datetime(e.lodgement_date, errors="coerce")
e["tt"] = e.transaction_type.fillna("").str.lower()
retro = e.tt.str.contains("eco assessment|green deal|grant scheme|fit application|rhi application")
e["retro"] = retro
e = e.dropna(subset=["area", "d"]).sort_values(["uprn", "d"])
g = e.groupby("uprn")
for c in ["area", "d", "current_energy_rating", "retro"]:
    e["prev_" + c] = g[c].shift()
p = e.dropna(subset=["prev_area"])
p = p[(p.d - p.prev_d).dt.days.between(1, 730) & (p.prev_area > 0)].copy()
p["diff"] = (p.area - p.prev_area).abs() / p.prev_area
rank = {k: i for i, k in enumerate("GFEDCBA")}
p["r_now"] = p.current_energy_rating.str.upper().map(rank); p["r_prev"] = p.prev_current_energy_rating.str.upper().map(rank)

def stats(q):
    return {"pairs": int(len(q)),
            "area_diff_over_10pct_%": round((q["diff"] > .10).mean() * 100, 1),
            "area_diff_over_20pct_%": round((q["diff"] > .20).mean() * 100, 1),
            "median_area_diff_%": round(q["diff"].median() * 100, 1),
            "rating_up_%": round((q.r_now > q.r_prev).mean() * 100, 1),
            "rating_down_%": round((q.r_now < q.r_prev).mean() * 100, 1)}
clean = p[~p.retro.astype(bool) & ~p.prev_retro.astype(bool)]
pre_method = clean[clean.d < "2025-06-01"]   # both lodged before the RdSAP 10 changeover period
R = {"all_pairs_within_2y": stats(p), "no_retrofit_pairs": stats(clean), "no_retrofit_pairs_before_2025-06": stats(pre_method),
     "properties_with_uprn_%": round(e.uprn.notna().mean() * 100, 1)}
json.dump(R, open("results/repeat_certificates.json", "w"), indent=1); print(json.dumps(R, indent=1))
