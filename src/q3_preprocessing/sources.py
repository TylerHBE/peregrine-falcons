"""Count valid records into ISO weeks on the fixed global grid; no neural code."""
from pathlib import Path
import numpy as np
import pandas as pd
from .geometry import cell_indices,coordinate_maps,flatten_maps,lookup
from .io import digest_file,identity,read_json,write_json
from .calendar import calendar_array

ANALYSIS_START_WEEK=pd.Period('2000-01-03',freq='W-SUN')
ALGORITHM='q3-iso-week-record-counts-global2deg-v5-2000-random-split'


def longest_run(weeks):
    weeks=pd.PeriodIndex(sorted(set(weeks)),freq='W-SUN')
    if not len(weeks):raise ValueError('No complete reporting weeks')
    runs=np.split(np.arange(len(weeks)),np.flatnonzero(np.diff(weeks.asi8)!=1)+1)
    best=max(runs,key=lambda ix:(len(ix),weeks[ix[-1]].ordinal))
    if len(best)<26:raise ValueError('Need at least 26 continuous reporting weeks for this study')
    return weeks[best]


def aggregate(csv_path,*,scientific_name='Antigone canadensis'):
    counts={};seen=set();audit=dict(rows=0,other_species_records=0,valid_records=0,pre_cutoff_valid_records=0,
        x_records=0,pre_cutoff_x_records=0,invalid_dates=0,
        invalid_coordinates=0,invalid_either=0,duplicate_identifier_rows=0,missing_identifiers=0)
    lower=upper=None
    needed=['GLOBAL UNIQUE IDENTIFIER','SCIENTIFIC NAME','OBSERVATION COUNT','LATITUDE','LONGITUDE','OBSERVATION DATE']
    for chunk in pd.read_csv(csv_path,dtype=str,keep_default_na=False,chunksize=250000,usecols=needed):
        audit['rows']+=len(chunk);selected=chunk['SCIENTIFIC NAME'].str.strip().eq(scientific_name)
        audit['other_species_records']+=int((~selected).sum());chunk=chunk.loc[selected]
        if chunk.empty:continue
        dates=pd.to_datetime(chunk['OBSERVATION DATE'],format='%Y-%m-%d',errors='coerce')
        lat=pd.to_numeric(chunk['LATITUDE'],errors='coerce').to_numpy();lon=pd.to_numeric(chunk['LONGITUDE'],errors='coerce').to_numpy()
        geo=np.isfinite(lat)&np.isfinite(lon)&(np.abs(lat)<=90)&(np.abs(lon)<=180);valid_date=dates.notna().to_numpy();valid=geo&valid_date
        audit['invalid_dates']+=int((~valid_date).sum());audit['invalid_coordinates']+=int((~geo).sum());audit['invalid_either']+=int((~valid).sum())
        for identifier in chunk['GLOBAL UNIQUE IDENTIFIER']:
            if not identifier:audit['missing_identifiers']+=1
            elif identifier in seen:audit['duplicate_identifier_rows']+=1
            else:seen.add(identifier)
        week_start=dates.dt.to_period('W-SUN').dt.start_time
        in_period=valid&(week_start.to_numpy()>=ANALYSIS_START_WEEK.start_time.to_datetime64())
        x=chunk['OBSERVATION COUNT'].eq('X').to_numpy()
        audit['pre_cutoff_valid_records']+=int((valid&~in_period).sum())
        audit['pre_cutoff_x_records']+=int((x&valid&~in_period).sum())
        audit['valid_records']+=int(in_period.sum());audit['x_records']+=int((x&in_period).sum())
        d=dates.loc[in_period]
        if d.empty:continue
        lower=d.min() if lower is None else min(lower,d.min());upper=d.max() if upper is None else max(upper,d.max())
        ordinal=d.dt.to_period('W-SUN').array.asi8;y,x=cell_indices(lat[in_period],lon[in_period]);cell=y*180+x
        for week in np.unique(ordinal):
            counts.setdefault(int(week),np.zeros(16200,dtype=np.int64))
            counts[int(week)]+=np.bincount(cell[ordinal==week],minlength=16200)
    if not counts:raise ValueError('No valid records for species')
    if sum(int(v.sum()) for v in counts.values())!=audit['valid_records']:raise AssertionError('Record count conservation failed')
    weeks=pd.PeriodIndex([pd.Period(ordinal=o,freq='W-SUN') for o in sorted(counts)])
    complete=[w for w in weeks if w.start_time>=lower and w.end_time.normalize()<=upper]
    run=longest_run(complete)
    all_weeks=pd.period_range(weeks[0],weeks[-1],freq='W-SUN')
    audit.update(analysis_start_week=str(ANALYSIS_START_WEEK),source_first_record_date=str(lower.date()),source_last_record_date=str(upper.date()),
        observed_weeks=len(weeks),complete_observed_weeks=len(complete),selected_reporting_weeks=len(run),
        missing_reporting_weeks=[str(w.start_time.date()) for w in all_weeks if w.ordinal not in counts],
        partial_boundary_weeks=[str(w.start_time.date()) for w in weeks if w not in complete],
        excluded_complete_weeks=[str(w.start_time.date()) for w in complete if w not in run],
        duplicate_policy='Audit repeated identifiers; count every valid matching observation record',
        missing_week_policy='No zero imputation; use the longest continuous complete reporting run, most recent tie',
        boundary_policy='Use only weeks beginning 2000-01-03 or later and conservatively keep weeks fully within first/last valid post-cutoff observation dates; drop incomplete boundary weeks',
        selected_records=sum(int(counts[w.ordinal].sum()) for w in run))
    return counts,run,audit


def prepare(csv_path,cache,*,scientific_name='Antigone canadensis',rerun=False):
    csv_path=Path(csv_path).resolve();cache=Path(cache)
    source=dict(path=str(csv_path),bytes=csv_path.stat().st_size,sha256=digest_file(csv_path))
    spec=dict(algorithm=ALGORITHM,source=source,scientific_name=scientific_name)
    folder=cache/('weekly-'+identity(spec)[:16])
    if (folder/'data_manifest.json').exists() and not rerun:return folder
    counts,weeks,audit=aggregate(csv_path,scientific_name=scientific_name);folder.mkdir(parents=True,exist_ok=True)
    target,previous=weeks[1:],weeks[:-1];n=len(target)
    X=np.lib.format.open_memmap(folder/'X.npy',mode='w+',dtype='float32',shape=(n,90,180,5));X[:]=0
    y=np.lib.format.open_memmap(folder/'y.npy',mode='w+',dtype='float32',shape=(n,16200));cx,cy=coordinate_maps()
    for i,(p,t) in enumerate(zip(previous,target)):
        X[i,:,:,0]=counts[p.ordinal].reshape(90,180);X[i,:,:,3]=cx;X[i,:,:,4]=cy
        y[i]=flatten_maps(counts[t.ordinal].reshape(90,180))
    X.flush();y.flush();del X,y
    starts=[str(w.start_time.date()) for w in target];iso=pd.DatetimeIndex(starts).isocalendar()
    dates=pd.DataFrame(dict(target_week_start=starts,target_week_end=[str(w.end_time.date()) for w in target],
        previous_bird_week_start=[str(w.start_time.date()) for w in previous],previous_bird_week_end=[str(w.end_time.date()) for w in previous],
        iso_year=iso.year.to_numpy(),iso_week=iso.week.to_numpy(),environment_week=['']*n))
    dates.to_csv(folder/'dates.csv',index=False);lookup().to_csv(folder/'lookup.csv',index=False)
    np.save(folder/'calendar_raw.npy',calendar_array(starts));split=splits(n)
    split['final_test_status']='Randomly held-out weeks from 2000 onward; test never controls preprocessing or training'
    write_json(folder/'splits.json',split)
    pd.DataFrame([dict(week_start=str(pd.Period(ordinal=o,freq='W-SUN').start_time.date()),observation_records=int(counts[o].sum())) for o in sorted(counts)]).to_csv(folder/'source_weekly_totals.csv',index=False)
    provenance=dict(question='Q3',temporal_resolution='ISO week Monday-Sunday',analysis_start_week=str(ANALYSIS_START_WEEK),
        split_method='random_week_holdout',split_seed=42,sources=dict(ebird=dict(source=source,audit=audit)),
        spec=spec,samples=n,first_target_week=starts[0],last_target_week=starts[-1],lag_weeks=1,
        target_units='unscaled reported observation-record counts per week per global 2-degree cell',
        dropped_first_reporting_week=str(weeks[0].start_time.date()))
    write_json(folder/'provenance.json',provenance);write_json(folder/'data_manifest.json',dict(spec=spec,samples=n))
    return folder


def splits(n,seed=42):
    """Random 80/20 week holdout; chronological expanding folds within development."""
    cutoff=int(n*.8);size=cutoff//4
    if size<5 or cutoff>=n:
        raise ValueError('Too few weeks for three expanding folds and five neighbors')
    order=np.random.default_rng(seed).permutation(n);development=np.sort(order[:cutoff]);test=np.sort(order[cutoff:])
    folds=[dict(train=development[:stop].tolist(),validation=development[stop:stop+size].tolist())
           for stop in range(cutoff-3*size,cutoff,size)]
    return dict(split_method='random_week_holdout',seed=int(seed),test_fraction=float((n-cutoff)/n),
        development=development.tolist(),final_test=test.tolist(),folds=folds,
        final_test_status='Randomly held-out weeks from 2000 onward; within-period generalization, not future forecasting')
