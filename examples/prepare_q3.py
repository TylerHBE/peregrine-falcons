"""Export selected weekly Q3 NumPy inputs without training a model."""
import argparse
from pathlib import Path
import numpy as np
from src.q3_preprocessing import PreviousWeekPreparation,CONDITION
from src.q3_preprocessing.io import write_json


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ebird-csv',type=Path,required=True);p.add_argument('--species',default='Antigone canadensis')
    p.add_argument('--cache-dir',type=Path,default=Path('.cache/q3_preprocessing'))
    p.add_argument('--output-dir',type=Path,default=Path('artifacts/q3'))
    a=p.parse_args();prep=PreviousWeekPreparation(ebird_csv=a.ebird_csv,species_name=a.species,cache_dir=a.cache_dir).prepare()
    output=a.output_dir.expanduser().resolve();output.mkdir(parents=True,exist_ok=True)
    X,y=prep.as_numpy();np.save(output/'geographic.npy',X);np.save(output/'targets.npy',y);np.save(output/'calendar.npy',prep.calendar_inputs())
    prep.lineage.to_csv(output/'dates.csv',index=False);prep.coordinate.to_csv(output/'lookup.csv',index=False)
    prep.scaler.save(output/'scaler.json');write_json(output/'splits.json',prep.split);write_json(output/'provenance.json',prep.manifest)
    write_json(output/'model_settings.json',dict(condition=CONDITION,calendar_enabled=True,temporal_resolution='ISO weekly Monday-Sunday'))
    print('Exported weekly Q3:',output,'\nGeographic:',X.shape,'Calendar:',prep.calendar_inputs().shape,'Targets:',y.shape)
    print('Week starts:',prep.dates[0].date(),'through',prep.dates[-1].date())
    print('No CNN executed. See src/q3_preprocessing/README.md for the model interface.')


if __name__=='__main__':main()
