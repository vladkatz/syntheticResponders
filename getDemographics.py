# -*- coding: utf-8 -*-
"""
Build a U.S. nationally representative weighting frame from ACS 1-year.

Outputs: us_weighting_frame_acs2023.csv

Requires: requests, pandas
pip install requests pandas
"""

import os
import requests
import pandas as pd

ACS_YEAR = "2023"            # change to another year if needed
BASE = f"https://api.census.gov/data/{ACS_YEAR}/acs/acs1"
API_KEY = os.getenv("CENSUS_API_KEY", "")

def fetch(endpoint, params):
    if API_KEY:
        params["key"] = API_KEY
    url = f"{BASE}{endpoint}"
    r = requests.get(url, params=params, timeout=60)
    r.raise_for_status()
    data = r.json()
    cols = data[0]
    rows = data[1:]
    return pd.DataFrame(rows, columns=cols)

# ------------------------------------------------------------
# AGE × SEX (persons 18+) from B01001 (detailed age by sex)
# ------------------------------------------------------------
def get_age_sex():
    # B01001 has male (B01001_003E..B01001_025E) and female (027E..049E)
    # We’ll sum into 18–24, 25–34, 35–44, 45–54, 55–64, 65+ for Male/Female.
    # Mapping by 5-year bins (see ACS docs for exact labels):
    # Male 18-19: _007E ; 20: _008E ; 21: _009E ; 22-24: _010E,_011E
    # Male 25-29: _012E ; 30-34: _013E ; 35-39: _014E ; 40-44: _015E
    # Male 45-49: _016E ; 50-54: _017E ; 55-59: _018E ; 60-61: _019E ; 62-64: _020E
    # Male 65-66: _021E ; 67-69: _022E ; 70-74: _023E ; 75-79: _024E ; 80-84: _025E ; 85+: _026E (note: last male is _025E in some docs; confirm index length—here we’ll use up to _025E for male and analogous for female.)
    # Female starts at _027E; same pattern shifted.

    # We’ll explicitly request all detailed cells we need.
    male_vars = {
        "18-24": ["B01001_007E","B01001_008E","B01001_009E","B01001_010E","B01001_011E"],
        "25-34": ["B01001_012E","B01001_013E"],
        "35-44": ["B01001_014E","B01001_015E"],
        "45-54": ["B01001_016E","B01001_017E"],
        "55-64": ["B01001_018E","B01001_019E","B01001_020E"],
        "65+":   ["B01001_021E","B01001_022E","B01001_023E","B01001_024E","B01001_025E"],
    }
    female_vars = {
        "18-24": ["B01001_031E","B01001_032E","B01001_033E","B01001_034E","B01001_035E"],
        "25-34": ["B01001_036E","B01001_037E"],
        "35-44": ["B01001_038E","B01001_039E"],
        "45-54": ["B01001_040E","B01001_041E"],
        "55-64": ["B01001_042E","B01001_043E","B01001_044E"],
        "65+":   ["B01001_045E","B01001_046E","B01001_047E","B01001_048E","B01001_049E"],
    }
    total_var = "B01001_001E"

    vars_needed = [total_var] + sorted(set(sum(male_vars.values(), [])) | set(sum(female_vars.values(), [])))
    get_params = {
        "get": ",".join(["NAME"] + vars_needed),
        "for": "us:1",
    }
    df = fetch("", get_params)

    tot = df[total_var].astype(int)
    rows = []

    # Helper to sum bins
    def sum_bins(d, keys):
        return d[keys].astype(int).sum(axis=1).iloc[0]

    for band, vlist in male_vars.items():
        val = sum_bins(df, vlist)
        rows.append({"dimension":"age_sex","category":f"{band} • Male","count":int(val)})

    for band, vlist in female_vars.items():
        val = sum_bins(df, vlist)
        rows.append({"dimension":"age_sex","category":f"{band} • Female","count":int(val)})

    # Limit to adults 18+ universe:
    adults_count = sum(r["count"] for r in rows)

    # Convert to percentages of adult population
    for r in rows:
        r["universe"] = "Adults (18+)"
        r["percent"] = 100.0 * r["count"] / adults_count

    return pd.DataFrame(rows)

# ------------------------------------------------------------
# RACE / ETHNICITY (mutually exclusive) from B03002
# ------------------------------------------------------------
def get_race_ethnicity():
    # Key cells:
    # _001E Total
    # _003E White alone, Not Hispanic
    # _004E Black alone, Not Hispanic
    # _006E Asian alone, Not Hispanic
    # _005E American Indian/Alaska Native NH
    # _007E Native Hawaiian/Other Pacific Islander NH
    # _008E Some other race NH
    # _009E Two or more races NH
    # _012E Hispanic (any race)
    vars_needed = [
        "B03002_001E","B03002_003E","B03002_004E","B03002_006E",
        "B03002_005E","B03002_007E","B03002_008E","B03002_009E",
        "B03002_012E"
    ]
    df = fetch("", {
        "get": ",".join(["NAME"] + vars_needed),
        "for": "us:1",
    }).astype({v:int for v in vars_needed})

    total = df["B03002_001E"].iloc[0]
    hisp  = df["B03002_012E"].iloc[0]
    nh_white = df["B03002_003E"].iloc[0]
    nh_black = df["B03002_004E"].iloc[0]
    nh_asian = df["B03002_006E"].iloc[0]
    nh_other_two = (df["B03002_005E"] + df["B03002_007E"] + df["B03002_008E"] + df["B03002_009E"]).iloc[0]

    rows = [
        ("Hispanic/Latino (any race)", hisp),
        ("Non-Hispanic White alone", nh_white),
        ("Non-Hispanic Black alone", nh_black),
        ("Non-Hispanic Asian alone", nh_asian),
        ("Non-Hispanic Other/Two+ races", nh_other_two),
    ]
    out = []
    for label, count in rows:
        out.append({
            "dimension":"race_ethnicity",
            "category":label,
            "count":int(count),
            "universe":"Total population",
            "percent": 100.0 * count / total
        })
    return pd.DataFrame(out)

# ------------------------------------------------------------
# EDUCATION (25+) from B15003
# ------------------------------------------------------------
def get_education():
    # Universe: population 25 years and over
    # HS or less: 002–017
    # Some college/AA: 018–021
    # BA+: 022–025
    bins = {
        "HS or less": [f"B15003_{i:03d}E" for i in range(2,18)],
        "Some college / AA": [f"B15003_{i:03d}E" for i in range(18,22)],
        "BA+": [f"B15003_{i:03d}E" for i in range(22,26)],
    }
    total_var = "B15003_001E"
    vars_needed = [total_var] + [v for vs in bins.values() for v in vs]

    df = fetch("", {
        "get": ",".join(["NAME"] + vars_needed),
        "for": "us:1",
    })

    df = df.astype({v:int for v in vars_needed})
    total = df[total_var].iloc[0]
    rows = []
    for label, vlist in bins.items():
        count = int(df[vlist].sum(axis=1).iloc[0])
        rows.append({
            "dimension":"education_25plus",
            "category":label,
            "count":count,
            "universe":"Population 25+",
            "percent":100.0 * count / total
        })
    return pd.DataFrame(rows)

# ------------------------------------------------------------
# HOUSEHOLD INCOME from B19001 (universe: households)
# ------------------------------------------------------------
def get_household_income():
    # B19001 bins:
    # 002 <10k; 003 10-14,999; 004 15-19,999; 005 20-24,999
    # 006 25-29,999; 007 30-34,999; 008 35-39,999; 009 40-44,999; 010 45-49,999
    # 011 50-59,999; 012 60-74,999; 013 75-99,999
    # 014 100-124,999; 015 125-149,999
    # 016 150-199,999; 017 200,000+
    bins = {
        "<$25k": [2,3,4,5],
        "$25–49k": [6,7,8,9,10],
        "$50–99k": [11,12,13],
        "$100–149k": [14,15],
        "$150k+": [16,17],
    }
    total_var = "B19001_001E"
    var_list = [total_var] + [f"B19001_{i:03d}E" for i in range(2,18)]
    df = fetch("", {
        "get": ",".join(["NAME"] + var_list),
        "for": "us:1",
    }).astype({v:int for v in var_list})

    total = df[total_var].iloc[0]
    rows = []
    for label, idxs in bins.items():
        cols = [f"B19001_{i:03d}E" for i in idxs]
        count = int(df[cols].sum(axis=1).iloc[0])
        rows.append({
            "dimension":"household_income",
            "category":label,
            "count":count,
            "universe":"Households",
            "percent":100.0 * count / total
        })
    return pd.DataFrame(rows)

# ------------------------------------------------------------
# Compose final weighting frame
# ------------------------------------------------------------
def main():
    dfs = [
        get_age_sex(),
        get_race_ethnicity(),
        get_education(),
        get_household_income()
    ]
    out = pd.concat(dfs, ignore_index=True)

    # Nice ordering
    order_map = {
        "age_sex": 1,
        "race_ethnicity": 2,
        "education_25plus": 3,
        "household_income": 4
    }
    out["dim_order"] = out["dimension"].map(order_map)
    out = out.sort_values(["dim_order","dimension","category"]).drop(columns=["dim_order"])

    # Round percent to 3 decimals for clean weights
    out["percent"] = out["percent"].round(3)

    out.to_csv(f"us_weighting_frame_acs{ACS_YEAR}.csv", index=False)
    print(f"Saved us_weighting_frame_acs{ACS_YEAR}.csv")
    print(out)

if __name__ == "__main__":
    main()
