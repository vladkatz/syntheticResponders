# -*- coding: utf-8 -*-
"""
Generate a random sample of N people from ACS-style benchmark CSV.

Input CSV columns:
dimension,category,count,universe,percent

Creates person-level attributes:
- age (uniform within bin; 65+ uses [65, age65_max])
- sex (parsed from age_sex category)
- race_ethnicity (weighted)
- education (weighted; for age<25 sets 'Under 25')
- household_income_bracket (weighted)
- household_income (uniform within bracket; $150k+ upper bound is configurable)

Usage:
    python synth_sample.py

Adjust N, paths, and caps in the CONFIG section below.
"""

import re
import numpy as np
import pandas as pd
from pathlib import Path

# ---------------- CONFIG ----------------
CSV_PATH = "us_weighting_frame_acs2023.csv"  # your input file path
OUTPUT_CSV = "synthetic_people.csv"
N = 100
RANDOM_SEED = 42

# Open-ended caps (customize if you like)
AGE65_MAX = 90           # ages '65+' ~ Uniform[65, AGE65_MAX]
HI_INCOME_MAX = 500_000  # for $150k+ ~ Uniform[150000, HI_INCOME_MAX]
LOW_INCOME_MIN = 0       # for <$25k ~ Uniform[LOW_INCOME_MIN, 24999]

# ---------------------------------------


def load_benchmarks(path):
    df = pd.read_csv(path)
    # normalize unicode punctuation to be safe
    df["category"] = (
        df["category"]
        .str.replace("–", "-", regex=False)
        .str.replace("—", "-", regex=False)
        .str.replace("•", "|", regex=False)  # use | to split age and sex
        .str.strip()
    )
    # ensure percent is float in [0, 100]
    df["percent"] = df["percent"].astype(float)
    return df


def probs_from_percent(df):
    # Convert percents to probabilities (sum to 1.0)
    p = df["percent"].to_numpy(dtype=float)
    p = p / p.sum()
    return p


# --------- AGE & SEX PARSING ---------
_age_re = re.compile(r"(?P<lo>\d+)\s*-\s*(?P<hi>\d+)|(?P<lo2>\d+)\s*\+$", re.ASCII)

def parse_age_range(label):
    """
    label example: "18-24 | Female" OR "65+ | Male"
    Returns (lo, hi) inclusive integers.
    """
    age_part = label.split("|")[0].strip()
    m = _age_re.search(age_part)
    if not m:
        raise ValueError(f"Could not parse age range from '{label}'")
    if m.group("lo") and m.group("hi"):
        lo, hi = int(m.group("lo")), int(m.group("hi"))
    else:
        lo, hi = int(m.group("lo2")), AGE65_MAX
    return lo, hi


def parse_sex(label):
    # after normalization we expect "18-24 | Female"
    parts = [s.strip() for s in label.split("|")]
    if len(parts) >= 2:
        return parts[1]
    # fallback: infer from suffix
    if "Female" in label:
        return "Female"
    if "Male" in label:
        return "Male"
    return "Unknown"


# --------- INCOME BRACKET PARSING ---------
def parse_income_range(bracket):
    """
    Converts bracket labels to numeric [lo, hi] ranges (inclusive).
    Examples:
      "<$25k" -> [LOW_INCOME_MIN, 24_999]
      "$25-49k" -> [25_000, 49_000]
      "$150k+" -> [150_000, HI_INCOME_MAX]
    """
    s = bracket.replace(",", "").replace(" ", "")
    # Handle <$25k
    if s.startswith("<$"):
        # extract the number before 'k'
        m = re.search(r"<\$(\d+)k", s, flags=re.IGNORECASE)
        if not m:
            raise ValueError(f"Cannot parse income bracket: {bracket}")
        upper = int(m.group(1)) * 1000 - 1
        return int(LOW_INCOME_MIN), upper
    # Handle $150k+
    if s.endswith("k+"):
        m = re.search(r"\$(\d+)k\+", s, flags=re.IGNORECASE)
        if not m:
            raise ValueError(f"Cannot parse income bracket: {bracket}")
        lower = int(m.group(1)) * 1000
        return lower, int(HI_INCOME_MAX)
    # Handle typical '$25-49k'
    m = re.search(r"\$(\d+)-(\d+)k", s, flags=re.IGNORECASE)
    if m:
        lo_k, hi_k = int(m.group(1)), int(m.group(2))
        return lo_k * 1000, hi_k * 1000
    # Some labels might be like '$50–99k' (en dash replaced earlier)
    m = re.search(r"\$(\d+)-(\d+)k", s)
    if m:
        lo_k, hi_k = int(m.group(1)), int(m.group(2))
        return lo_k * 1000, hi_k * 1000
    raise ValueError(f"Cannot parse income bracket: {bracket}")


# --------- SAMPLING FUNCTIONS ---------
def sample_age_and_sex(age_sex_df, size, rng):
    cats = age_sex_df["category"].tolist()
    p = probs_from_percent(age_sex_df)
    choices = rng.choice(cats, size=size, p=p)
    ages = np.empty(size, dtype=int)
    sexes = np.empty(size, dtype=object)
    for i, c in enumerate(choices):
        lo, hi = parse_age_range(c)
        ages[i] = rng.integers(lo, hi + 1)  # inclusive
        sexes[i] = parse_sex(c)
    return choices, ages, sexes


def sample_simple(dframe, size, rng):
    cats = dframe["category"].tolist()
    p = probs_from_percent(dframe)
    return rng.choice(cats, size=size, p=p)


def sample_income(income_df, size, rng):
    cats = income_df["category"].tolist()
    p = probs_from_percent(income_df)
    chosen = rng.choice(cats, size=size, p=p)
    incomes = np.empty(size, dtype=int)
    for i, b in enumerate(chosen):
        lo, hi = parse_income_range(b)
        incomes[i] = int(rng.integers(lo, hi + 1))
    return chosen, incomes


# --------- MAIN PIPELINE ---------
def generate_people(csv_path, n=N, seed=RANDOM_SEED):
    rng = np.random.default_rng(seed)
    df = load_benchmarks(csv_path)

    age_sex = df[df["dimension"] == "age_sex"].reset_index(drop=True)
    race_eth = df[df["dimension"] == "race_ethnicity"].reset_index(drop=True)
    educ = df[df["dimension"] == "education_25plus"].reset_index(drop=True)
    income = df[df["dimension"] == "household_income"].reset_index(drop=True)

    # Sample each dimension
    age_sex_choice, ages, sexes = sample_age_and_sex(age_sex, n, rng)
    race_choice = sample_simple(race_eth, n, rng)
    income_choice, incomes = sample_income(income, n, rng)

    # Education: apply only to 25+
    educ_choice = np.empty(n, dtype=object)
    is_25plus = ages >= 25
    if is_25plus.any():
        educ_25plus = sample_simple(educ, int(is_25plus.sum()), rng)
        educ_choice[is_25plus] = educ_25plus
    # Under 25: mark explicitly (you could impute differently if desired)
    educ_choice[~is_25plus] = "Under 25"

    people = pd.DataFrame(
        {
            "age": ages,
            "sex": sexes,
            "race_ethnicity": race_choice,
            "education": educ_choice,
            "household_income_bracket": income_choice,
            # Round income to nearest 1000
            "household_income": np.round(incomes, -3).astype(int),
            "age_sex_bin": age_sex_choice,  # keep original bin as provenance
        }
    )
    return people


if __name__ == "__main__":
    people = generate_people(CSV_PATH, N, RANDOM_SEED)
    Path(OUTPUT_CSV).parent.mkdir(parents=True, exist_ok=True)
    people.to_csv(OUTPUT_CSV, index=False)
    print(f"Saved {len(people):,} rows to {OUTPUT_CSV}")
