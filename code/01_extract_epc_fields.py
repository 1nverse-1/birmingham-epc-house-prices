"""Keep only the columns needed for the analysis from the full Birmingham domestic EPC download.
Usage: python 01_extract_epc_fields.py <downloaded_epc.csv> data/epc_birmingham_domestic_slim.csv"""
import sys, pandas as pd
src, dst = sys.argv[1], sys.argv[2]
cols = ["certificate_number","address1","address2","address3","postcode","current_energy_rating",
        "current_energy_efficiency","potential_energy_rating","property_type","built_form",
        "construction_age_band","total_floor_area","lodgement_date","inspection_date","tenure",
        "transaction_type","main_fuel","number_habitable_rooms","uprn","uprn_source"]
df = pd.read_csv(src, usecols=cols, dtype=str, low_memory=False)
print(len(df), "rows")
df.to_csv(dst, index=False)
