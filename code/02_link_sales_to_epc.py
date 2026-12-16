"""Link HM Land Registry sales to EPC certificates by postcode + house/flat number (+ street).
The two datasets share no property identifier: Price Paid records carry no UPRN, so the link is rebuilt from address text."""
import re, sys, pandas as pd
ppd = pd.read_csv("data/ppd_birmingham_2023_2025.csv", dtype=str)
epc = pd.read_csv("data/epc_birmingham_domestic_slim.csv", dtype=str)

def norm(s):
    s = "" if pd.isna(s) else str(s).upper()
    s = re.sub(r"[^A-Z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()
def nums(s):
    return tuple(sorted(t for t in norm(s).split() if re.search(r"\d", t)))

ppd = ppd[ppd.transaction_category.eq("A") & ppd.property_type.isin(list("DSTF"))].copy()
ppd["pc"] = ppd.postcode.map(norm)
ppd["num"] = (ppd.saon.fillna("") + " " + ppd.paon.fillna("")).map(nums)
ppd["paon_n"] = ppd.paon.map(norm); ppd["saon_n"] = ppd.saon.map(norm)
ppd["street1"] = ppd.street.map(lambda s: (norm(s).split() or [""])[0])

epc["pc"] = epc.postcode.map(norm)
epc["addr"] = (epc.address1.fillna("") + " " + epc.address2.fillna("") + " " + epc.address3.fillna("")).map(norm)
epc["num"] = epc.addr.map(lambda a: tuple(sorted(t for t in a.split() if re.search(r"\d", t))))
epc["lodged"] = pd.to_datetime(epc.lodgement_date, errors="coerce")
by_pc = {k: g for k, g in epc.groupby("pc")}

out = []
for r in ppd.itertuples():
    g = by_pc.get(r.pc)
    if g is None: out.append((r.unique_id, None, "no_postcode")); continue
    if r.num:
        c = g[g.num.map(lambda n: n == r.num)]
        if r.street1 and len(c) > 1:
            c2 = c[c.addr.str.contains(r"\b" + re.escape(r.street1) + r"\b", regex=True)]
            if len(c2): c = c2
    else:
        name = (r.saon_n + " " + r.paon_n).strip()
        c = g[g.addr.str.contains(re.escape(name), regex=True)] if name else g.iloc[0:0]
    if len(c) == 0: out.append((r.unique_id, None, "no_address")); continue
    # A property can have several certificates: use the latest one lodged on or before the sale date; if all are later, flag as after_sale
    d = pd.Timestamp(r.deed_date)
    before = c[c.lodged <= d]
    pick = before.sort_values("lodged").iloc[-1] if len(before) else c.sort_values("lodged").iloc[0]
    out.append((r.unique_id, pick.certificate_number, "before_sale" if len(before) else "after_sale"))

m = pd.DataFrame(out, columns=["unique_id", "certificate_number", "match"])
res = ppd.merge(m, on="unique_id").merge(epc.drop(columns=["pc", "num"]), on="certificate_number", how="left", suffixes=("", "_epc"))
res.to_csv("data/matched_sales.csv", index=False)
print(m.match.value_counts(), len(m))
