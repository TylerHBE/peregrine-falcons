"""Export Q2 NumPy inputs and metadata. This script does not train a model."""
import argparse
from pathlib import Path
import numpy as np
from src.q2_preprocessing import TemperaturePreparation
from src.q2_preprocessing.io import write_json


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ebird-csv',required=True,type=Path)
    parser.add_argument('--era5-netcdf',required=True,type=Path)
    parser.add_argument('--species',default='Antigone canadensis')
    parser.add_argument('--output-dir',type=Path,default=Path('artifacts/q2'))
    parser.add_argument('--cache-dir',type=Path,default=Path('.cache/q2_preprocessing'))
    args=parser.parse_args()
    prep=TemperaturePreparation(ebird_csv=args.ebird_csv,era5_netcdf=args.era5_netcdf,
        species_name=args.species,cache_dir=args.cache_dir).prepare()
    output=args.output_dir.expanduser().resolve();output.mkdir(parents=True,exist_ok=True)
    X,y=prep.as_numpy()
    np.save(output/'geographic.npy',X)
    np.save(output/'targets.npy',y)
    np.save(output/'calendar.npy',prep.calendar_inputs())
    prep.lineage.to_csv(output/'dates.csv',index=False)
    prep.coordinate.to_csv(output/'lookup.csv',index=False)
    prep.scaler.save(output/'scaler.json')
    write_json(output/'splits.json',prep.split)
    write_json(output/'model_settings.json',dict(condition='c0-raw__c2-minmax__calendar-off',calendar_enabled=False))
    write_json(output/'provenance.json',prep.manifest)
    print('Exported monthly Q2 inputs:',output)
    print('Geographic:',X.shape,X.dtype,'Calendar:',prep.calendar_inputs().shape,'Targets:',y.shape,y.dtype)
    print('Target period:',prep.dates[0],'to',prep.dates[-1])
    print('No CNN executed. See docs/q2_preprocessing.md for model integration.')


if __name__=='__main__':main()
