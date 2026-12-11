"""Audited source loading. Raw inputs are never modified."""
from pathlib import Path
import numpy as np
import pandas as pd
from netCDF4 import Dataset, num2date
from .io import digest_file, identity, read_json, write_json
from .geometry import cell_indices, overlap_weights, regrid

ANALYSIS_START_WEEK = pd.Period('2000-01-03',freq='W-SUN')
ANALYSIS_START_MONTH = pd.Period('2000-01',freq='M')
BIRD_SOURCE_ALGORITHM = 'global2deg-area-overlap-record-count-v5-complete-iso-weeks-from-2000'
CO2_SOURCE_ALGORITHM = 'global2deg-area-overlap-co2-v3-from-2000'


def fingerprint(path):
    path = Path(path).resolve()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest_file(path))


def bird_maps(path, cache, *, species_name, rerun=False):
    source = fingerprint(path)
    key = identity(dict(source=source, species_name=species_name, algorithm=BIRD_SOURCE_ALGORITHM))
    folder = Path(cache)/('birds-'+key[:16])
    if (folder/'manifest.json').exists() and not rerun:
        meta = read_json(folder/'manifest.json')
        return np.load(folder/'maps.npy', mmap_mode='r'), pd.PeriodIndex(meta['weeks'], freq='W-SUN'), meta
    folder.mkdir(parents=True, exist_ok=True)
    counts, seen, audits = {}, set(), dict(rows=0, other_species_records=0, invalid_dates=0, invalid_coordinates=0,
        invalid_either=0, duplicate_identifier_rows=0, missing_identifiers=0,
        duplicate_policy='Audit repeated identifiers; include valid records from the analysis cutoff onward',
        x_records=0, valid_records=0, pre_cutoff_valid_records=0, pre_cutoff_x_records=0, observed_week_count=0)
    first_date=last_date=None
    for chunk in pd.read_csv(path, dtype=str, keep_default_na=False, chunksize=250000):
        audits['rows'] += len(chunk)
        required = {'SCIENTIFIC NAME', 'OBSERVATION DATE', 'LATITUDE', 'LONGITUDE', 'GLOBAL UNIQUE IDENTIFIER', 'OBSERVATION COUNT'}
        if not required.issubset(chunk.columns):
            raise ValueError('eBird CSV is missing required columns: '+', '.join(sorted(required-set(chunk.columns))))
        selected = chunk['SCIENTIFIC NAME'].str.strip().eq(species_name)
        audits['other_species_records'] += int((~selected).sum())
        chunk = chunk.loc[selected].copy()
        if chunk.empty:
            continue
        dates = pd.to_datetime(chunk['OBSERVATION DATE'], errors='coerce', format='%Y-%m-%d')
        lat = pd.to_numeric(chunk['LATITUDE'], errors='coerce').to_numpy()
        lon = pd.to_numeric(chunk['LONGITUDE'], errors='coerce').to_numpy()
        valid_geo = np.isfinite(lat) & np.isfinite(lon) & (np.abs(lat) <= 90) & (np.abs(lon) <= 180)
        valid_date = dates.notna().to_numpy()
        audits['invalid_coordinates'] += int((~valid_geo).sum())
        audits['invalid_dates'] += int((~valid_date).sum())
        audits['invalid_either'] += int((~(valid_geo & valid_date)).sum())
        identifiers = chunk['GLOBAL UNIQUE IDENTIFIER']
        duplicates = np.zeros(len(chunk), dtype=bool)
        for i, identifier in enumerate(identifiers):
            if not identifier:
                audits['missing_identifiers'] += 1
            elif identifier in seen:
                duplicates[i] = True
            else:
                seen.add(identifier)
        audits['duplicate_identifier_rows'] += int(duplicates.sum())
        valid = valid_geo & valid_date
        week_start=dates.dt.to_period('W-SUN').dt.start_time
        in_period=valid & (week_start.to_numpy() >= ANALYSIS_START_WEEK.start_time.to_datetime64())
        is_x=chunk['OBSERVATION COUNT'].eq('X').to_numpy()
        audits['pre_cutoff_valid_records'] += int((valid & ~in_period).sum())
        audits['pre_cutoff_x_records'] += int((is_x & valid & ~in_period).sum())
        audits['x_records'] += int((is_x & in_period).sum())
        audits['valid_records'] += int(in_period.sum())
        observed_dates=dates[in_period]
        if len(observed_dates):
            first_date=observed_dates.min() if first_date is None else min(first_date,observed_dates.min())
            last_date=observed_dates.max() if last_date is None else max(last_date,observed_dates.max())
        weeks = dates[in_period].dt.to_period('W-SUN').astype(str).to_numpy()
        y, x = cell_indices(lat[in_period], lon[in_period])
        cells = y*180+x
        for week in np.unique(weeks):
            counts.setdefault(week, np.zeros(16200, dtype=np.int64))
            counts[week] += np.bincount(cells[weeks == week], minlength=16200)
    observed_weeks = sorted(counts)
    if not observed_weeks:
        raise ValueError('No valid observation records for species '+species_name)
    periods=pd.PeriodIndex(observed_weeks,freq='W-SUN')
    complete=[w for w in periods if w.start_time>=first_date.normalize() and w.end_time.normalize()<=last_date.normalize()]
    weeks=[str(w) for w in complete]
    if not weeks:raise ValueError('No complete ISO weeks lie within the valid eBird date range')
    maps=np.stack([counts[w].reshape(90,180) for w in weeks]).astype(np.float32)
    excluded=sum(int(counts[str(w)].sum()) for w in periods if w not in complete)
    if int(maps.sum(dtype=np.float64))+excluded!=audits['valid_records']:
        raise AssertionError('Observation-record count conservation failed')
    audits['observed_week_count'] = len(observed_weeks)
    audits['complete_observed_week_count']=len(complete)
    audits['selected_complete_week_records']=int(maps.sum(dtype=np.float64))
    audits['partial_boundary_records']=excluded
    audits['partial_boundary_weeks']=[str(w) for w in periods if w not in complete]
    audits['source_first_record_date']=str(first_date.date());audits['source_last_record_date']=str(last_date.date())
    all_weeks = pd.period_range(periods[0], periods[-1], freq='W-SUN')
    audits['missing_reporting_weeks'] = [str(w) for w in all_weeks if str(w) not in counts]
    meta = dict(source=source, algorithm=BIRD_SOURCE_ALGORITHM, key=key, weeks=weeks,
                analysis_start_week=str(ANALYSIS_START_WEEK),audit=audits,
                missing_policy='A week with no species reports is missing, never imputed as zero')
    np.save(folder/'maps.npy', maps)
    write_json(folder/'manifest.json', meta)
    return maps, pd.PeriodIndex(weeks, freq='W-SUN'), meta


def week_month_weights(week):
    """Calendar-month pieces weighted by days within an ISO Monday-Sunday week."""
    period=week if isinstance(week,pd.Period) else pd.Period(week,freq='W-SUN')
    cursor=period.start_time.normalize();end=period.end_time.normalize()+pd.Timedelta(days=1);pieces=[]
    while cursor<end:
        boundary=min(end,cursor+pd.offsets.MonthBegin(1))
        pieces.append((cursor.strftime('%Y-%m'),(boundary-cursor).days/7.0))
        cursor=boundary
    if not np.isclose(sum(weight for _,weight in pieces),1.0):raise AssertionError('Weekly month weights must sum to one')
    return pieces


def longest_continuous(weeks):
    weeks = pd.PeriodIndex(sorted(set(weeks)), freq='W-SUN')
    if not len(weeks):
        raise ValueError('No common reporting weeks')
    breaks = np.flatnonzero(np.diff(weeks.asi8) != 1)+1
    # Prefer most recent if two runs have the same length.
    runs = np.split(np.arange(len(weeks)), breaks)
    best = max(runs, key=lambda r: (len(r), weeks[r[-1]].ordinal))
    if len(best) < 2:
        raise ValueError('No consecutive reporting weeks')
    return weeks[best]


def co2_maps(path, cache, *, rerun=False):
    """JMA co2_surf monthly ppm, with spherical-area-weighted footprint overlap."""
    source = fingerprint(path)
    key = identity(dict(source=source, variable='co2_surf', algorithm=CO2_SOURCE_ALGORITHM))
    folder = Path(cache)/('co2_surf-'+key[:16])
    if (folder/'manifest.json').exists() and not rerun:
        meta = read_json(folder/'manifest.json')
        return np.load(folder/'maps.npy', mmap_mode='r'), pd.PeriodIndex(meta['months'],freq='M'), meta
    folder.mkdir(parents=True, exist_ok=True)
    with Dataset(path) as ds:
        time_var = ds['time']
        dates = num2date(time_var[:], time_var.units, calendar=getattr(time_var,'calendar','standard'))
        months = pd.PeriodIndex([f'{d.year:04}-{d.month:02}' for d in dates], freq='M')
        if not len(months) or months.has_duplicates or not months.is_monotonic_increasing:
            raise ValueError('JMA months must be nonempty, unique and increasing')
        var = ds['co2_surf']
        if var.dimensions != ('time','latitude','longitude'):
            raise ValueError('Expected JMA co2_surf[time,latitude,longitude]')
        units = getattr(var,'units','')
        if units.lower() not in ('ppm','parts per million'):
            raise ValueError(f'Expected CO2 in ppm, got {units}')
        start_index=int(months.searchsorted(ANALYSIS_START_MONTH))
        if start_index>=len(months):
            raise ValueError('JMA CO2 source has no monthly data from 2000 onward')
        months=months[start_index:]
        wy = overlap_weights(ds['latitude'][:], latitude=True)
        wx = overlap_weights(ds['longitude'][:], latitude=False)
        maps = np.lib.format.open_memmap(folder/'maps.npy',mode='w+',dtype='float32',shape=(len(months),90,180))
        for start in range(0,len(months),12):
            block = var[start_index+start:start_index+start+12]
            if np.ma.isMaskedArray(block) and np.ma.getmaskarray(block).any():
                raise ValueError('Missing CO2 measurements; no silent fill is allowed')
            maps[start:start+len(block)] = regrid(np.asarray(block),wy,wx)
        maps.flush()
        meta = dict(source=source,key=key,algorithm=CO2_SOURCE_ALGORITHM,variable='co2_surf',units='ppm',
            analysis_start_month=str(ANALYSIS_START_MONTH),
            months=months.astype(str).tolist(),source_shape=list(var.shape),target_shape=list(maps.shape),
            regridding='Spherical-area weighted geographic footprint overlap; periodic longitude',
            source_version=getattr(ds,'source_data_version',None))
    write_json(folder/'manifest.json',meta)
    return maps, months, meta
