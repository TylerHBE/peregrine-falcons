"""Selected Q2 weekly recipe: raw birds, standardized temperature, calendar on."""
import numpy as np
import pandas as pd
from .calendar import calendar_array
from .io import read_json, write_json

CONDITION = 'c0-raw__c2-standard__calendar-on'


class Q2WeeklyScaler:
    def __init__(self, parameters=None):
        self.parameters = parameters
        if parameters is not None: self._validate()

    def fit(self, X, week_starts, train_indices):
        dates = pd.DatetimeIndex(week_starts); ix = np.asarray(train_indices)
        if dates.hasnans or ix.ndim != 1 or not len(ix) or ix.dtype.kind not in 'iu' or len(np.unique(ix)) != len(ix) or np.any(ix < 0) or np.any(ix >= len(X)):
            raise ValueError('Provide valid Monday dates and unique in-range training indices')
        if np.shape(X) != (len(dates), 90, 180, 5): raise ValueError('Expected NHWC [N,90,180,5]')
        self._check_maps(X[ix]); values = np.asarray(X[ix, :, :, 2], dtype=np.float64)
        years = calendar_array(dates)[ix, 0].astype(np.float64)
        self.parameters = dict(temperature_mean=float(values.mean()), temperature_std=float(values.std(ddof=0)),
            year_mean=float(years.mean()), year_std=float(years.std(ddof=0)), training_weeks=len(ix),
            training_first_week=str(dates[ix].min().date()), training_last_week=str(dates[ix].max().date()))
        self._validate(); return self

    def _validate(self):
        p = self.parameters
        keys = ('temperature_mean','temperature_std','year_mean','year_std')
        if not np.isfinite([p[k] for k in keys]).all() or p['temperature_std'] < 0 or p['year_std'] < 0 or p['training_weeks'] < 1:
            raise ValueError('Invalid Q2 weekly scaler parameters')

    @staticmethod
    def _check_maps(X):
        a = np.asarray(X)
        if a.ndim != 4 or a.shape[1:] != (90,180,5) or not np.isfinite(a).all() or np.any(a[...,0] < 0) or np.any(a[...,1] != 0):
            raise ValueError('Expected finite maps, nonnegative birds and zero CO2')

    def transform(self, X):
        if self.parameters is None: raise ValueError('Fit Q2WeeklyScaler before transform')
        self._check_maps(X); a = np.array(X, dtype=np.float32, copy=True); p = self.parameters
        a[...,2] = (a[...,2].astype(np.float64)-p['temperature_mean'])/(p['temperature_std'] or 1.)
        return a

    def calendar_inputs(self, week_starts):
        if self.parameters is None: raise ValueError('Fit Q2WeeklyScaler before calendar transform')
        a = calendar_array(week_starts); p = self.parameters
        a[:,0] = (a[:,0].astype(np.float64)-p['year_mean'])/(p['year_std'] or 1.)
        return a

    def to_dict(self):
        if self.parameters is None: raise ValueError('Scaler is not fitted')
        return dict(format_version=1, condition=CONDITION, temporal_resolution='ISO weekly Monday-Sunday',
            parameters=self.parameters, temperature_units='Celsius', calendar_enabled=True,
            calendar_columns=['iso_year_zscore','week_sin','week_cos'], calendar_phase='2*pi*ISO_week/53',
            bird_transformation='raw observation-record counts', temperature_transformation='training-only population z-score')

    def save(self, path): write_json(path, self.to_dict())

    @classmethod
    def load(cls, path):
        value = read_json(path)
        if value.get('condition') != CONDITION or value.get('calendar_enabled') is not True or value.get('temperature_units') != 'Celsius':
            raise ValueError('Expected selected Q2 weekly scaler')
        return cls(value['parameters'])
