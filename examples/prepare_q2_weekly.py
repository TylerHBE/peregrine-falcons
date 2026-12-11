"""Prepare selected weekly Q2 NumPy inputs; this command does not train a model."""
import argparse
from pathlib import Path
import numpy as np
from src.q2_weekly_preprocessing import CONDITION, TemperatureWeekPreparation
from src.q2_weekly_preprocessing.io import write_json


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ebird-csv',type=Path,required=True);p.add_argument('--era5-netcdf',type=Path,required=True)
    p.add_argument('--species',default='Antigone canadensis');p.add_argument('--cache-dir',type=Path,default=Path('.cache/q2_weekly'))
    p.add_argument('--output-dir',type=Path,default=Path('artifacts/q2_weekly'))
    a=p.parse_args();prep=TemperatureWeekPreparation(ebird_csv=a.ebird_csv,era5_netcdf=a.era5_netcdf,species_name=a.species,cache_dir=a.cache_dir).prepare()
    out=a.output_dir.expanduser().resolve();out.mkdir(parents=True,exist_ok=True)
    X,y=prep.as_numpy();np.save(out/'geographic.npy',X);np.save(out/'targets.npy',y);np.save(out/'calendar.npy',prep.calendar_inputs())
    prep.lineage.to_csv(out/'dates.csv',index=False);prep.coordinate.to_csv(out/'lookup.csv',index=False)
    prep.scaler.save(out/'scaler.json');write_json(out/'splits.json',prep.split);write_json(out/'provenance.json',prep.manifest)
    write_json(out/'model_settings.json',dict(condition=CONDITION,calendar_enabled=True,temporal_resolution='ISO weekly Monday-Sunday'))
    print('Exported',X.shape,y.shape,'to',out);print('No CNN executed.')


if __name__=='__main__':main()
