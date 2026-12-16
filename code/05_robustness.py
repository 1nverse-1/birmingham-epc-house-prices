"""Robustness checks for the price differences (relative to D-rated homes)."""
import json, numpy as np, pandas as pd, statsmodels.formula.api as smf
d = pd.read_csv("data/matched_sales.csv", dtype=str); m = d[d.match.eq("before_sale")].copy()
m["price"] = m.price_paid.astype(float); m["area"] = pd.to_numeric(m.total_floor_area, errors="coerce"); m = m[(m.area >= 15) & (m.area <= 500)]
m["band"] = m.current_energy_rating.str.upper().replace({"A": "A/B", "B": "A/B", "F": "F/G", "G": "F/G"}); m = m[m.band.isin(["A/B", "C", "D", "E", "F/G"])]
m["deed"] = pd.to_datetime(m.deed_date); m["lodged"] = pd.to_datetime(m.lodgement_date)
m["yq"] = m.deed.dt.year.astype(str) + "Q" + m.deed.dt.quarter.astype(str)
m["district"] = m.postcode.str.split().str[0]; m["sector"] = m.postcode.str[:-2].str.strip()
m["agefine"] = m.construction_age_band.fillna("unknown"); m["bf"] = m.built_form.fillna("unknown")
m["rooms"] = m.number_habitable_rooms.fillna("na"); m["fuel"] = m.main_fuel.fillna("na")
base = "np.log(price) ~ C(band, Treatment('D')) + np.log(area) + C(property_type) + C(agefine) + C(yq) + C(estate_type) + C(new_build)"
specs = {
 "1 District FE": (base + " + C(district)", m),
 "2 Postcode-sector FE": (base + " + C(sector)", m),
 "3 Sector FE, excluding new builds": (base + " + C(sector)", m[m.new_build.eq("N")]),
 "4 Sector FE, 2024-25 sales only": (base + " + C(sector)", m[m.deed.dt.year >= 2024]),
 "5 Sector FE, EPC lodged <=2 years before sale": (base + " + C(sector)", m[(m.deed - m.lodged).dt.days <= 730]),
 "6 Sector FE + built form, rooms, main fuel": (base + " + C(sector) + C(bf) + C(rooms) + C(fuel)", m),
 "7 Houses only, sector FE + built form, rooms": (base + " + C(sector) + C(bf) + C(rooms)", m[m.property_type != "F"]),
}
R = {}
for name, (f, df) in specs.items():
    fit = smf.ols(f, data=df).fit(cov_type="cluster", cov_kwds={"groups": df.district})
    row = {"n": int(fit.nobs), "r2": round(fit.rsquared, 3)}
    for b in ["A/B", "C", "E", "F/G"]:
        k = f"C(band, Treatment('D'))[T.{b}]"
        lo, hi = fit.conf_int().loc[k]
        row[b] = [round((np.exp(fit.params[k]) - 1) * 100, 1), round((np.exp(lo) - 1) * 100, 1), round((np.exp(hi) - 1) * 100, 1)]
    R[name] = row; print(name, row)
json.dump(R, open("results/robustness.json", "w"), indent=1)
