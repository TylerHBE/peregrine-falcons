"""Audited source loading. Raw inputs are never modified."""
from pathlib import Path
import time
import numpy as np
import pandas as pd
from netCDF4 import Dataset, num2date
from .io import digest_file, file_lock, identity, read_json, write_json
from .geometry import cell_indices, overlap_weights, regrid

SOURCE_ALGORITHM = 'global2deg-area-overlap-record-count-v2-audit-duplicates'
BIRD_SOURCE_ALGORITHM = 'global2deg-area-overlap-record-count-v3-iso-weeks-from-1960'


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
        duplicate_policy='Audit repeated nonempty identifiers; count every valid source record',
        x_records=0, valid_records=0, pre_1960_records=0, observed_week_count=0)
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
        pre_1960 = (valid_date & (dates < pd.Timestamp('1960-01-01')).to_numpy())
        audits['invalid_coordinates'] += int((~valid_geo).sum())
        audits['invalid_dates'] += int((~valid_date).sum())
        audits['invalid_either'] += int((~(valid_geo & valid_date)).sum())
        audits['pre_1960_records'] += int(pre_1960.sum())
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
        valid = valid_geo & valid_date & ~pre_1960
        audits['x_records'] += int((chunk['OBSERVATION COUNT'].eq('X').to_numpy() & valid).sum())
        audits['valid_records'] += int(valid.sum())
        weeks = dates[valid].dt.to_period('W-SUN').astype(str).to_numpy()
        y, x = cell_indices(lat[valid], lon[valid])
        cells = y*180+x
        for week in np.unique(weeks):
            counts.setdefault(week, np.zeros(16200, dtype=np.int64))
            counts[week] += np.bincount(cells[weeks == week], minlength=16200)
    weeks = sorted(counts)
    if not weeks:
        raise ValueError('No valid observation records for species '+species_name)
    maps = np.stack([counts[w].reshape(90,180) for w in weeks]).astype(np.float32)
    if int(maps.sum(dtype=np.float64)) != audits['valid_records']:
        raise AssertionError('Observation-record count conservation failed')
    audits['observed_week_count'] = len(weeks)
    all_weeks = pd.period_range(weeks[0], weeks[-1], freq='W-SUN')
    audits['missing_reporting_weeks'] = [str(w) for w in all_weeks if str(w) not in counts]
    meta = dict(source=source, algorithm=BIRD_SOURCE_ALGORITHM, key=key, weeks=weeks, audit=audits,
                cutoff='Exclude observation dates before 1960-01-01',
                missing_policy='A week with no species reports is missing, never imputed as zero')
    np.save(folder/'maps.npy', maps)
    write_json(folder/'manifest.json', meta)
    return maps, pd.PeriodIndex(weeks, freq='W-SUN'), meta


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



def temperature_maps(path, cache, *, rerun=False):
    """ERA5 monthly t2m, area overlap and float32 Kelvin-to-Celsius conversion."""
    variable = 't2m'
    source = fingerprint(path)
    key = identity(dict(source=source, variable=variable, algorithm=SOURCE_ALGORITHM))
    folder = Path(cache)/(variable+'-'+key[:16])
    folder.mkdir(parents=True, exist_ok=True)
    with file_lock(folder/'build.lock'):
        if (folder/'manifest.json').exists() and not rerun:
            meta = read_json(folder/'manifest.json')
            return np.load(folder/'maps.npy', mmap_mode='r'), pd.PeriodIndex(meta['months'], freq='M'), meta
        return _build_temperature_maps(path, folder, source, key)


def _build_temperature_maps(path, folder, source, key):
    variable = 't2m'
    with Dataset(path) as ds:
        time_name = 'valid_time' if 'valid_time' in ds.variables else 'time'
        t = ds[time_name]
        dates = num2date(t[:], t.units, calendar=getattr(t, 'calendar', 'standard'))
        months = pd.PeriodIndex([f'{d.year:04}-{d.month:02}' for d in dates], freq='M')
        if not len(months) or months.has_duplicates or not months.is_monotonic_increasing:
            raise ValueError('Environmental months must be unique and increasing')
        wy = overlap_weights(ds['latitude'][:], latitude=True)
        wx = overlap_weights(ds['longitude'][:], latitude=False)
        var = ds[variable]
        if var.dimensions != (time_name, 'latitude', 'longitude'):
            raise ValueError('Unexpected environmental dimension order')
        units = getattr(var, 'units', '')
        if variable == 't2m' and units not in ('K', 'kelvin'):
            raise ValueError(f'Expected Kelvin, got {units}')
        maps = np.lib.format.open_memmap(folder/'maps.npy', mode='w+', dtype='float32',
                                         shape=(len(months),90,180))
        chunking = var.chunking()
        block_size = min(chunking[0], 12) if isinstance(chunking, list) else 12
        started = time.monotonic()
        for start in range(0, len(months), block_size):
            stop = min(start+block_size, len(months))
            block = var[start:stop]
            if np.ma.isMaskedArray(block) and np.ma.getmaskarray(block).any():
                raise ValueError('Masked environmental measurements; no silent fill is allowed')
            reduced = regrid(np.asarray(block), wy, wx)
            if variable == 't2m':
                reduced -= np.float32(273.15)
            maps[start:stop] = reduced
            maps.flush()
            if stop == len(months) or stop % max(block_size, 60) == 0:
                print(f'{variable}: regridded {stop}/{len(months)} months ({time.monotonic()-started:.1f}s)', flush=True)
        meta = dict(source=source, key=key, algorithm=SOURCE_ALGORITHM,
            variable=variable, original_units=units, units='Celsius' if variable == 't2m' else 'ppm',
            months=months.astype(str).tolist(), source_shape=list(var.shape),
            target_shape=list(maps.shape), source_storage_chunks=chunking,
            regridding='Spherical-area weighted geographic footprint overlap; periodic longitude',
            source_version=getattr(ds, 'source_data_version', None),
            expver=([str(v) for v in ds['expver'][:]] if 'expver' in ds.variables else None))
    write_json(folder/'manifest.json', meta)
    return maps, months, meta
