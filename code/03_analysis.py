"""Birmingham 2023-2025: EPC rating and sale price, share of homes sold below the 2030 rental standard, and record consistency."""
import re, json, numpy as np, pandas as pd, statsmodels.formula.api as smf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = {}
d = pd.read_csv("data/matched_sales.csv", dtype=str)
R["standard_sales"] = len(d)
R["match_counts"] = d.match.value_counts().to_dict()
m = d[d.match.eq("before_sale")].copy()
m["price"] = m.price_paid.astype(float)
m["area"] = pd.to_numeric(m.total_floor_area, errors="coerce")
m = m[(m.area >= 15) & (m.area <= 500)]
m["band"] = m.current_energy_rating.str.upper().replace({"A": "A/B", "B": "A/B", "F": "F/G", "G": "F/G"})
m = m[m.band.isin(["A/B", "C", "D", "E", "F/G"])]
m["ppsm"] = m.price / m.area
m["deed"] = pd.to_datetime(m.deed_date); m["lodged"] = pd.to_datetime(m.lodgement_date)
m["epc_age_y"] = (m.deed - m.lodged).dt.days / 365.25
m["yq"] = m.deed.dt.year.astype(str) + "Q" + m.deed.dt.quarter.astype(str)
m["district"] = m.postcode.str.split().str[0]; m["sector"] = m.postcode.str[:-2].str.strip(); m["agefine"] = m.construction_age_band.fillna("unknown")
m["age"] = m.construction_age_band.fillna("unknown").str.extract(r"(\d{4})", expand=False).fillna("unknown")
m["age"] = m.age.map(lambda a: "unknown" if a == "unknown" else ("pre1930" if int(a) < 1930 else "1930-1975" if int(a) < 1976 else "1976-2002" if int(a) < 2003 else "2003+"))
R["analysis_n"] = len(m)

order = ["A/B", "C", "D", "E", "F/G"]
tab = m.groupby("band").agg(n=("price", "size"), median_price=("price", "median"), median_ppsm=("ppsm", "median"), median_area=("area", "median")).reindex(order)
tab["share_%"] = (tab.n / tab.n.sum() * 100).round(1)
R["by_band"] = tab.round(0).reset_index().to_dict("records")

# Main model: floor area, property type, construction-age band, postcode sector, sale quarter, tenure, new build
f = "np.log(price) ~ C(band, Treatment('D')) + np.log(area) + C(property_type) + C(agefine) + C(sector) + C(yq) + C(estate_type) + C(new_build)"
fit = smf.ols(f, data=m).fit(cov_type="cluster", cov_kwds={"groups": m.district})
coef = {}
for b in ["A/B", "C", "E", "F/G"]:
    k = f"C(band, Treatment('D'))[T.{b}]"
    coef[b] = {"pct": round((np.exp(fit.params[k]) - 1) * 100, 1), "ci_low": round((np.exp(fit.conf_int().loc[k, 0]) - 1) * 100, 1), "ci_high": round((np.exp(fit.conf_int().loc[k, 1]) - 1) * 100, 1), "p": round(fit.pvalues[k], 4)}
R["regression_vs_D"] = coef; R["r2"] = round(fit.rsquared, 3); R["reg_n"] = int(fit.nobs)
# Houses only (excluding flats), as a robustness check
h = m[m.property_type != "F"]
fh = smf.ols(f, data=h).fit(cov_type="cluster", cov_kwds={"groups": h.district})
R["regression_houses_only"] = {b: round((np.exp(fh.params[f"C(band, Treatment('D'))[T.{b}]"]) - 1) * 100, 1) for b in ["A/B", "C", "E", "F/G"]}

# Collateral view: value-weighted share of homes sold below C
tot = m.price.sum()
R["value_share_FG_%"] = round(m.loc[m.band.eq("F/G"), "price"].sum() / tot * 100, 1)
R["value_share_below_C_%"] = round(m.loc[m.band.isin(["D", "E", "F/G"]), "price"].sum() / tot * 100, 1)
R["count_share_below_C_%"] = round(m.band.isin(["D", "E", "F/G"]).mean() * 100, 1)
pot = m.potential_energy_rating.str.upper()
below = m.band.isin(["D", "E", "F/G"])
R["below_C_with_potential_C_or_better_%"] = round(pot[below].isin(["A", "B", "C"]).mean() * 100, 1)
R["epc_age_at_sale_median_y"] = round(m.epc_age_y.median(), 1)
R["epc_older_than_10y_%"] = round((m.epc_age_y > 10).mean() * 100, 1)
R["epc_older_than_5y_%"] = round((m.epc_age_y > 5).mean() * 100, 1)

# Record consistency: properties with more than one certificate
epc = pd.read_csv("data/epc_birmingham_domestic_slim.csv", dtype=str, usecols=["certificate_number","uprn","total_floor_area","current_energy_rating","lodgement_date","property_type"])
u = epc[epc.uprn.notna()].copy(); u["area"] = pd.to_numeric(u.total_floor_area, errors="coerce")
g = u.groupby("uprn")
cnt = g.size(); R["epc_with_uprn_%"] = round(epc.uprn.notna().mean() * 100, 1)
R["properties_with_multiple_epcs_%"] = round((cnt > 1).mean() * 100, 1)
ar = g.area.agg(["min", "max", "size"]); ar = ar[ar["size"] > 1]
R["multi_epc_area_diff_over_10pct_%"] = round(((ar["max"] - ar["min"]) / ar["min"] > 0.10).mean() * 100, 1)
R["multi_epc_property_type_disagree_%"] = round((g.property_type.nunique()[cnt > 1] > 1).mean() * 100, 1)
R["sales_type_mismatch_%"] = round(((m.property_type == "F") != m.property_type_epc.isin(["Flat", "Maisonette"])).mean() * 100, 1)

json.dump(R, open("results/results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(json.dumps(R, ensure_ascii=False, indent=1, default=float))

# Figure 1: median price per m2
fig, ax = plt.subplots(figsize=(6, 3.6)); ax.bar(tab.index, tab.median_ppsm, color="#4C7A9A")
for i, v in enumerate(tab.median_ppsm): ax.text(i, v, f"£{v:,.0f}", ha="center", va="bottom", fontsize=9)
ax.set_ylabel("Median price per m² (£)"); ax.set_xlabel("EPC rating at sale"); ax.set_title("Birmingham sales 2023–2025: price per m² by EPC rating", fontsize=10)
ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig("figures/fig1_price_per_m2_by_rating.png", dpi=200)
# Figure 2: regression coefficients
fig, ax = plt.subplots(figsize=(6, 3.4)); bs = ["A/B", "C", "E", "F/G"]
y = [coef[b]["pct"] for b in bs]; lo = [coef[b]["pct"] - coef[b]["ci_low"] for b in bs]; hi = [coef[b]["ci_high"] - coef[b]["pct"] for b in bs]
ax.errorbar(bs, y, yerr=[lo, hi], fmt="o", color="#4C7A9A", capsize=4); ax.axhline(0, color="grey", lw=0.8)
ax.set_ylabel("Price difference vs D (%)"); ax.set_title("Price difference vs D-rated homes, after controls (95% CI)", fontsize=10)
ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig("figures/fig2_price_difference_vs_D.png", dpi=200)
