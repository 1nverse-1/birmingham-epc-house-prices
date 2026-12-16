# Energy efficiency, house prices and record consistency in Birmingham

An independent research project by **YiChen Pan** (December 2026), using UK government open data.

I linked 27,894 of the 28,666 standard-price residential sales (97.3%) recorded by HM Land Registry in Birmingham in 2023–2025 to each property's Energy Performance Certificate (EPC), and asked three questions:

1. **Does energy efficiency show up in sale prices?** Compared with similar D-rated homes in the same postcode sector, E-rated homes sold for about 4–5% less and F/G-rated homes for about 11–13% less, across seven model specifications. There is no robust difference for A/B or C.
2. **How much of the housing changing hands sits below the 2030 rental standard?** 62.8% of the value of homes sold was rated D or below on the current rating. The government has confirmed that privately rented homes must reach EPC C or equivalent from 1 October 2030, subject to Parliamentary approval.
3. **How consistent are the official records for the same property?** The sales register carries no property identifier (UPRN), so the link had to be rebuilt from address text. Within the EPC register, among consecutive certificates for the same property lodged within two years and unrelated to any retrofit scheme, 24.5% recorded floor areas more than 10% apart.

The full write-up, with method, robustness checks and limitations, is in [`report/Birmingham_EPC_price_report_YiChen_Pan.docx`](report/Birmingham_EPC_price_report_YiChen_Pan.docx).

![Price per m² by EPC rating](figures/fig1_price_per_m2_by_rating.png)
![Price difference relative to D-rated homes](figures/fig2_price_difference_vs_D.png)

## Data

Both sources are published under the Open Government Licence. The raw and linked files are **not** included in this repository: EPC address fields carry separate copyright conditions.

| Source | What | How to get it |
|---|---|---|
| HM Land Registry, Price Paid Data | Sales in Birmingham district, 1 Jan 2023 – 31 Dec 2025 | `https://landregistry.data.gov.uk/app/ppd/ppd_data.csv?header=true&district=BIRMINGHAM&min_date=2023-01-01&max_date=2025-12-31&limit=all` → save as `data/ppd_birmingham_2023_2025.csv` |
| MHCLG, Get energy performance of buildings data | Domestic EPCs, Birmingham local authority, all dates | Sign in at [get-energy-performance-data.communities.gov.uk](https://get-energy-performance-data.communities.gov.uk/), download domestic certificates filtered to Birmingham, then run script 01 |

## How to run

```bash
pip install -r requirements.txt
python code/01_extract_epc_fields.py <downloaded_epc.csv> data/epc_birmingham_domestic_slim.csv
python code/02_link_sales_to_epc.py      # link sales to certificates -> data/matched_sales.csv
python code/03_analysis.py               # prices, collateral share, consistency -> results/results.json, figures/
python code/04_repeat_certificates.py    # repeat certificates within two years -> results/repeat_certificates.json
python code/05_robustness.py             # seven model specifications -> results/robustness.json
```

`results/` holds the aggregate outputs used in the report. They contain no addresses.

## Limitations

- Price differences are associations, not causal effects.
- Address matching can introduce errors (estimated 0.4–0.8% of matches, mostly flats), and unmatched sales over-represent flats and new builds.
- EPC ratings are modelled estimates, not measured energy use; the sample covers only homes that sold, in one city, over three years.

## Licence

Code: MIT. Data: Open Government Licence v3.0 (EPC address fields excluded).
