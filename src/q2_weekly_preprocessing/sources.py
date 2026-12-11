"""Weekly eBird counts and day-weighted weekly temperature from monthly ERA5."""
from pathlib import Path
import time
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from src.q3_preprocessing.sources import aggregate as aggregate_birds, longest_run, splits
from .geometry import HEIGHT, WIDTH, coordinate_maps, flatten_maps, lookup
from .calendar import calendar_array
from .io import digest_file, identity, read_json, write_json

ALGORITHM = 'q2-weekly-era5-monthly-day-weighted-global2deg-v1-2000-random80'


def overlap_weights(centers, *, latitude):
    centers = np.asarray(centers, dtype=float)
    order = np.argsort(centers if latitude else (centers+180) % 360-180)
    c = centers[order] if latitude else (centers+180) % 360-180
    if len(c) < 2 or np.any(np.diff(c) <= 0): raise ValueError('Distinct coordinate centers required')
    edges = np.r_[c[0]-(c[1]-c[0])/2, (c[:-1]+c[1:])/2, c[-1]+(c[-1]-c[-2])/2]
    if latitude:
        edges = np.clip(edges,-90,90); target=np.arange(-90,92,2); measure=lambda v: np.sin(np.deg2rad(v)); shifts=(0,)
    else:
        if not np.allclose(np.diff(c),np.diff(c)[0]) or not np.isclose(np.diff(c)[0]*len(c),360): raise ValueError('Need a complete regular longitude cycle')
        target=np.arange(-180,182,2);measure=lambda v:v;shifts=(-360,0,360)
    weights=np.zeros((len(target)-1,len(c)))
    for shift in shifts:
        lo=np.maximum(target[:-1,None],edges[None,:-1]+shift);hi=np.minimum(target[1:,None],edges[None,1:]+shift)
        weights+=np.where(hi>lo,measure(hi)-measure(lo),0)
    expected=measure(target[1:])-measure(target[:-1])
    if not np.allclose(weights.sum(axis=1),expected,rtol=1e-7,atol=1e-9): raise ValueError('ERA5 source does not cover the global target grid')
    weights/=expected[:,None];ordered=np.empty_like(weights);ordered[:,order]=weights
    return csr_matrix(ordered)


def regrid(block, wy, wx):
    if not np.isfinite(block).all(): raise ValueError('Missing ERA5 cells require an explicit policy')
    out=np.empty((len(block),HEIGHT,WIDTH),dtype=np.float32)
    for i,field in enumerate(block):out[i]=wx.dot(wy.dot(field).T).T
    return out


def temperature_monthly(path, cache, *, rerun=False):
    from netCDF4 import Dataset, num2date
    path=Path(path).resolve();source=dict(path=str(path),bytes=path.stat().st_size,sha256=digest_file(path))
    spec=dict(source=source,variable='t2m',algorithm=ALGORITHM,cutoff='2000-01')
    folder=Path(cache)/('era5-monthly-'+identity(spec)[:16])
    if (folder/'manifest.json').exists() and not rerun:
        meta=read_json(folder/'manifest.json')
        return np.load(folder/'maps.npy',mmap_mode='r'),pd.PeriodIndex(meta['months'],freq='M'),meta
    folder.mkdir(parents=True,exist_ok=True)
    with Dataset(path) as ds:
        time_name='valid_time' if 'valid_time' in ds.variables else 'time';t=ds[time_name]
        decoded=num2date(t[:],t.units,calendar=getattr(t,'calendar','standard'))
        all_months=pd.PeriodIndex([f'{d.year:04}-{d.month:02}' for d in decoded],freq='M')
        select=np.flatnonzero(all_months>=pd.Period('2000-01',freq='M'));months=all_months[select]
        if not len(months) or months.has_duplicates or not months.is_monotonic_increasing:raise ValueError('ERA5 months must be unique, increasing and cover 2000 onward')
        wy=overlap_weights(ds['latitude'][:],latitude=True);wx=overlap_weights(ds['longitude'][:],latitude=False);var=ds['t2m']
        if var.dimensions!=(time_name,'latitude','longitude'):raise ValueError('Unexpected ERA5 dimension order')
        units=getattr(var,'units','')
        if units not in ('K','kelvin'):raise ValueError(f'Expected ERA5 Kelvin, received {units}')
        out=np.lib.format.open_memmap(folder/'maps.npy',mode='w+',dtype='float32',shape=(len(months),90,180))
        started=time.monotonic()
        for offset in range(0,len(select),12):
            ix=select[offset:offset+12];block=var[ix.tolist()]
            if np.ma.isMaskedArray(block) and np.ma.getmaskarray(block).any():raise ValueError('Masked ERA5 values are not silently filled')
            out[offset:offset+len(ix)]=regrid(np.asarray(block),wy,wx)-np.float32(273.15);out.flush()
            if offset+len(ix)==len(select) or (offset+len(ix))%120==0:print(f'ERA5 weekly prep: {offset+len(ix)}/{len(select)} months ({time.monotonic()-started:.1f}s)',flush=True)
        meta=dict(source=source,variable='t2m',source_units=units,units='Celsius',months=months.astype(str).tolist(),
            target_shape=list(out.shape),regridding='Spherical area-weighted footprint overlap; periodic longitude',
            temporal_reduction='For each Monday-Sunday target week, monthly mean maps weighted by overlapping day count',
            cutoff='2000-01',algorithm=ALGORITHM)
    write_json(folder/'manifest.json',meta)
    return np.load(folder/'maps.npy',mmap_mode='r'),months,meta


def week_temperature(maps, months, week_starts):
    index={str(m):i for i,m in enumerate(months)};result=np.empty((len(week_starts),90,180),np.float32)
    for i,start in enumerate(pd.DatetimeIndex(week_starts)):
        by_month={}
        for day in pd.date_range(start,start+pd.Timedelta(days=6),freq='D'):
            key=str(day.to_period('M'));by_month[key]=by_month.get(key,0)+1
        missing=set(by_month)-set(index)
        if missing:raise ValueError('ERA5 does not cover target week month(s): '+', '.join(sorted(missing)))
        field=np.zeros((90,180),np.float64)
        for key,days in by_month.items():field+=np.asarray(maps[index[key]],dtype=np.float64)*(days/7)
        result[i]=field
    return result


def prepare(ebird_csv,era5_netcdf,cache,*,scientific_name='Antigone canadensis',rerun=False):
    cache=Path(cache);cache.mkdir(parents=True,exist_ok=True)
    counts,weeks,bird_audit=aggregate_birds(ebird_csv,scientific_name=scientific_name)
    era,months,era_meta=temperature_monthly(era5_netcdf,cache,rerun=rerun)
    covered_months=set(months.astype(str))
    common=[]
    for week in weeks:
        week_months={str(day.to_period('M')) for day in pd.date_range(week.start_time,week.end_time.normalize(),freq='D')}
        if week_months.issubset(covered_months):common.append(week)
    run=longest_run(common)
    if len(run)<2:raise ValueError('Need at least two common consecutive reporting weeks')
    target,previous=run[1:],run[:-1];starts=[str(w.start_time.date()) for w in target]
    weekly_temp=week_temperature(era,months,[w.start_time for w in target])
    source=dict(algorithm=ALGORITHM,species=scientific_name,
        ebird=dict(path=str(Path(ebird_csv).resolve()),bytes=Path(ebird_csv).stat().st_size,sha256=digest_file(ebird_csv)),
        era5=era_meta,ebird_audit=bird_audit,reporting_weeks=len(run),target_first_week=starts[0],target_last_week=starts[-1])
    spec=dict(algorithm=ALGORITHM,species=scientific_name,sources=dict(ebird=source['ebird']['sha256'],era5=era_meta['source']['sha256']),n_weeks=len(target))
    folder=cache/('weekly-'+identity(spec)[:16])
    if (folder/'data_manifest.json').exists() and not rerun:return folder
    folder.mkdir(parents=True,exist_ok=True);birds=np.stack([counts[w.ordinal].reshape(90,180) for w in previous]).astype(np.float32)
    X=np.lib.format.open_memmap(folder/'X.npy',mode='w+',dtype='float32',shape=(len(target),90,180,5));X[:]=0
    X[...,0]=birds;X[...,2]=weekly_temp;cx,cy=coordinate_maps();X[...,3]=cx;X[...,4]=cy;X.flush();del X
    y=np.stack([counts[w.ordinal].reshape(90,180) for w in target]).astype(np.float32)
    y=flatten_maps(y);np.save(folder/'y.npy',y)
    iso=pd.DatetimeIndex(starts).isocalendar();pd.DataFrame(dict(target_week_start=starts,
        target_week_end=[str(w.end_time.date()) for w in target],previous_bird_week_start=[str(w.start_time.date()) for w in previous],
        previous_bird_week_end=[str(w.end_time.date()) for w in previous],iso_year=iso.year.to_numpy(),iso_week=iso.week.to_numpy())).to_csv(folder/'dates.csv',index=False)
    lookup().to_csv(folder/'lookup.csv',index=False);split=splits(len(target),seed=42);write_json(folder/'splits.json',split)
    np.save(folder/'calendar_raw.npy',calendar_array(starts))
    write_json(folder/'provenance.json',dict(question='Q2',temporal_resolution='ISO weekly Monday-Sunday',analysis_start_week='2000-01-03',
        split_method='random_week_holdout',split_seed=42,sources=dict(ebird=source,era5=era_meta),spec=spec,
        first_target_week=starts[0],last_target_week=starts[-1],samples=len(target),lag_weeks=1,
        environmental_week_rule='Day-weight monthly ERA5 2 m temperature maps to the seven days in each target week; convert K to °C before regridding/scaling',
        target_units='Unscaled eBird reported observation-record counts per week and 2° cell; X reports included'))
    write_json(folder/'data_manifest.json',dict(spec=spec,samples=len(target),shape_X=[len(target),90,180,5],shape_y=[len(target),16200]))
    return folder
