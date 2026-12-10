"""Selected Q1 recipe: raw birds, training-fitted minmax CO2, ISO-week calendar."""
import numpy as np
import pandas as pd
from .io import read_json, write_json

CONDITION = 'c0-raw__c1-minmax__iso-week-calendar-on'


def calendar_array(weeks):
    dates = pd.PeriodIndex(weeks, freq='W-SUN')
    if dates.hasnans:
        raise ValueError('Calendar weeks must be valid ISO weeks')
    iso = dates.start_time.isocalendar()
    phase = 2 * np.pi * (iso.week.to_numpy() - 1) / 53
    return np.column_stack((iso.year, np.sin(phase), np.cos(phase))).astype(np.float32)


class Q1Scaler:
    """One fitted state for a specific training interval; targets never enter fit()."""
    def __init__(self, parameters=None):
        self.parameters = parameters
        if parameters is not None:
            self._validate()

    def fit(self, X, weeks, train_indices):
        X = np.asarray(X)
        dates = pd.PeriodIndex(weeks, freq='W-SUN')
        indices = np.asarray(train_indices)
        if (indices.ndim != 1 or not len(indices) or indices.dtype.kind not in 'iu'
                or len(np.unique(indices)) != len(indices)
                or np.any(indices < 0) or np.any(indices >= len(X))):
            raise ValueError('Supply nonempty unique training indices within the arrays')
        if X.shape != (len(dates), 90, 180, 5):
            raise ValueError('Expected matching weeks and NHWC [N,90,180,5] maps')
        co2 = np.asarray(X[indices, :, :, 1], dtype=np.float64)
        years = calendar_array(dates)[indices, 0].astype(np.float64)
        if not np.isfinite(co2).all():
            raise ValueError('CO2 must be finite')
        self.parameters = dict(co2_minimum=float(co2.min()), co2_maximum=float(co2.max()),
            year_mean=float(years.mean()), year_std=float(years.std(ddof=0)),
            training_weeks=len(indices), training_first_week=str(dates[indices].min()),
            training_last_week=str(dates[indices].max()))
        self._validate()
        return self

    def _validate(self):
        p = self.parameters
        values = [p[k] for k in ('co2_minimum','co2_maximum','year_mean','year_std')]
        if (not np.isfinite(values).all() or p['co2_maximum'] < p['co2_minimum']
                or p['year_std'] < 0 or p['training_weeks'] < 1):
            raise ValueError('Invalid fitted Q1 parameters')

    def transform(self, X):
        if self.parameters is None:
            raise ValueError('Fit or load Q1Scaler before transform')
        a = np.array(X, dtype=np.float32, copy=True)
        if (a.ndim != 4 or a.shape[1:] != (90,180,5) or not np.isfinite(a).all()
                or np.any(a[...,0] < 0) or np.any(a[...,2] != 0)):
            raise ValueError('Expected finite Q1 maps, nonnegative raw birds, and zero temperature')
        p = self.parameters
        a[...,1] = (a[...,1].astype(np.float64)-p['co2_minimum'])/((p['co2_maximum']-p['co2_minimum']) or 1.)
        return a  # Raw birds/coordinates unchanged. Future CO2 is deliberately not clipped.

    def calendar_inputs(self, weeks):
        if self.parameters is None:
            raise ValueError('Fit or load Q1Scaler before transforming calendar inputs')
        a = calendar_array(weeks)
        a[:,0] = (a[:,0].astype(np.float64)-self.parameters['year_mean'])/(self.parameters['year_std'] or 1.)
        return a

    def to_dict(self):
        if self.parameters is None:
            raise ValueError('Scaler is not fitted')
        return dict(format_version=2, condition=CONDITION, parameters=self.parameters,
                    co2_units='ppm', calendar_columns=['iso_year_zscore','week_sin','week_cos'])

    def save(self, path):
        write_json(path, self.to_dict())

    @classmethod
    def load(cls, path):
        value = read_json(path)
        if value.get('format_version') != 2 or value.get('condition') != CONDITION:
            raise ValueError('Expected the selected weekly Q1 scaler format')
        return cls(value['parameters'])
