"""Convert validated India and Singapore extraction artifacts to the common schema."""
from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd

COLUMNS = ["country","indicator","date","value","unit","source","frequency","index_base","source_url","aggregation"]

INDIA = {
"india_cpi_monthly_integrated.csv": ("cpi_all_items_2024_100","index_points","monthly","2024=100","published monthly all-items CPI index; All India, Combined; 2024=100"),
"india_cpi_inflation_monthly_integrated.csv": ("cpi_inflation_yoy_derived_from_index","percent","monthly","2024=100","year-on-year CPI inflation calculated from the continuous official index; 12-month percentage change"),
"india_labour_force_participation_monthly_integrated.csv": ("labour_force_participation_rate_plfs_monthly_15plus","percent","monthly","","published monthly PLFS current weekly status LFPR; All India, persons aged 15+, rural+urban; calendar month; redesigned methodology from January 2025"),
"india_worker_population_ratio_monthly_integrated.csv": ("worker_population_ratio_plfs_monthly_15plus","percent","monthly","","published monthly PLFS current weekly status worker-population ratio; All India, persons aged 15+, rural+urban; calendar month; redesigned methodology from January 2025"),
"india_unemployment_monthly_cws_integrated.csv": ("unemployment_rate_plfs_monthly_cws_15plus","percent","monthly","","published monthly PLFS current weekly status unemployment rate; All India, persons aged 15+, rural+urban; calendar month; redesigned methodology from January 2025"),
"india_unemployment_annual_usual_status_integrated.csv": ("unemployment_rate_plfs_usual_status_15plus","percent","annual","","published annual PLFS usual-status unemployment rate (principal + subsidiary status); All India, persons aged 15+, rural+urban; July-June agricultural year"),
"india_unemployment_annual_cws_integrated.csv": ("unemployment_rate_plfs_cws_calendar_year_15plus","percent","annual","","published annual PLFS current weekly status unemployment rate; All India, persons aged 15+, rural+urban; calendar year"),
"india_real_gdp_quarterly_integrated.csv": ("real_gdp_constant_2022_23_prices","INR_crore","quarterly","2022-23 constant prices","published quarterly national real GDP at constant 2022-23 prices; seasonal adjustment not stated"),
"india_nominal_gdp_quarterly_integrated.csv": ("nominal_gdp_current_prices","INR_crore","quarterly","current prices","published quarterly national GDP at current prices; seasonal adjustment not stated"),
}
SINGAPORE = {
"singapore_cpi_monthly_integrated.csv": ("cpi_all_items_2024_100","index_points","monthly","2024=100","published monthly all-items CPI index; not seasonally adjusted; 2024=100"),
"singapore_cpi_monthly_sa_integrated.csv": ("cpi_all_items_2024_100_sa","index_points","monthly","2024=100","published monthly all-items CPI index; seasonally adjusted; 2024=100"),
"singapore_cpi_inflation_yoy_monthly_integrated.csv": ("cpi_inflation_yoy_2024_base","percent","monthly","2024=100","published monthly all-items CPI year-on-year inflation rate"),
"singapore_unemployment_quarterly_sa_integrated.csv": ("unemployment_rate_quarterly_sa","percent","quarterly","","published quarterly total unemployment rate; seasonally adjusted"),
"singapore_labour_force_participation_annual_integrated.csv": ("resident_labour_force_participation_rate_15plus","percent","annual","","published annual labour-force participation rate for resident population aged 15+; measured at end-June"),
"singapore_real_gdp_quarterly_sa_integrated.csv": ("real_gdp_chained_2015_dollars_sa","SGD_million","quarterly","2015 chained dollars","published quarterly GDP in chained 2015 dollars; seasonally adjusted"),
"singapore_nominal_gdp_quarterly_integrated.csv": ("nominal_gdp_current_prices","SGD_million","quarterly","current prices","published quarterly GDP at current market prices; seasonal adjustment not stated"),
}

def _find(root: Path, filename: str) -> Path:
    matches=list(root.rglob(filename))
    if len(matches)!=1: raise FileNotFoundError(f"Expected exactly one {filename} under {root}; found {len(matches)}")
    return matches[0]

def _convert_country(root: Path, *, country: str, definitions: dict[str,tuple], expected_rows: int) -> pd.DataFrame:
    frames=[]
    for filename,(indicator,unit,frequency,index_base,aggregation) in definitions.items():
        src=pd.read_csv(_find(root,filename),keep_default_na=False)
        required={"country","indicator","date","value","source","frequency","source_url"}
        missing=sorted(required-set(src.columns))
        if missing: raise ValueError(f"{filename}: missing source fields {missing}")
        if set(src.country.astype(str))!={country}: raise ValueError(f"{filename}: unexpected country code")
        if set(src.indicator.astype(str))!={indicator}: raise ValueError(f"{filename}: unexpected indicator")
        if set(src.frequency.astype(str).str.lower())!={frequency}: raise ValueError(f"{filename}: unexpected frequency")
        if src.empty: raise ValueError(f"{filename}: source file is empty")
        frame=pd.DataFrame({
            "country":country,"indicator":indicator,
            "date":pd.to_datetime(src.date,errors="raise"),
            "value":pd.to_numeric(src.value,errors="raise"),"unit":unit,
            "source":src.source.astype(str).str.strip(),"frequency":frequency,
            "index_base":index_base,"source_url":src.source_url.astype(str).str.strip(),
            "aggregation":aggregation,
        })
        if frame[["date","value"]].isna().any().any(): raise ValueError(f"{filename}: missing dates or numeric values")
        if frame.source.eq("").any() or frame.source_url.eq("").any(): raise ValueError(f"{filename}: blank source provenance")
        if frame.date.duplicated().any(): raise ValueError(f"{filename}: duplicate dates")
        frames.append(frame[COLUMNS])
    result=pd.concat(frames,ignore_index=True)
    if len(result)!=expected_rows: raise ValueError(f"{country}: expected {expected_rows} observations, got {len(result)}")
    if result.indicator.nunique()!=len(definitions): raise ValueError(f"{country}: unexpected series count")
    if result.duplicated(["country","indicator","date"]).any(): raise ValueError(f"{country}: duplicate observation keys")
    if result.groupby("indicator").frequency.nunique().gt(1).any(): raise ValueError(f"{country}: inconsistent frequency")
    if result[COLUMNS].isna().any().any(): raise ValueError(f"{country}: missing common-schema fields")
    return result.sort_values(["country","indicator","date"]).reset_index(drop=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--india-dir",type=Path,required=True)
    parser.add_argument("--singapore-dir",type=Path,required=True)
    parser.add_argument("--output-dir",type=Path,default=Path("data/processed"))
    args=parser.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    outputs={
      "india_national_observations.csv":_convert_country(args.india_dir,country="IND",definitions=INDIA,expected_rows=429),
      "singapore_national_observations.csv":_convert_country(args.singapore_dir,country="SGP",definitions=SINGAPORE,expected_rows=2951),
    }
    for filename,frame in outputs.items():
        frame.to_csv(args.output_dir/filename,index=False,date_format="%Y-%m-%d")
        print(f"{filename}: {len(frame)} observations, {frame.indicator.nunique()} series")

if __name__=="__main__": main()
