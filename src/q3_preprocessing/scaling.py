"""Q3 selected raw bird maps and train-standardized target ISO-year calendar."""
import numpy as np
import pandas as pd
from .calendar import calendar_array
from .io import read_json,write_json

CONDITION='c0-raw__calendar-on'


class Q3Scaler:
    def __init__(self,parameters=None):
        self.parameters=parameters
        if parameters is not None:self._validate()

    def fit(self,X,week_starts,train_indices):
        dates=pd.DatetimeIndex(week_starts);raw_calendar=calendar_array(dates);indices=np.asarray(train_indices)
        if (indices.ndim!=1 or not len(indices) or indices.dtype.kind not in 'iu'
                or len(np.unique(indices))!=len(indices) or np.any(indices<0) or np.any(indices>=len(X))):
            raise ValueError('Supply nonempty unique training indices within the arrays')
        if np.shape(X)!=(len(dates),90,180,5):raise ValueError('Expected matching Monday keys and NHWC [N,90,180,5]')
        self._check_maps(X[indices])
        years=raw_calendar[indices,0].astype(np.float64)
        self.parameters=dict(year_mean=float(years.mean()),year_std=float(years.std(ddof=0)),training_weeks=len(indices),
            training_first_index=int(indices.min()),training_last_index=int(indices.max()),
            training_first_week=str(dates[indices].min().date()),training_last_week=str(dates[indices].max().date()))
        self._validate();return self

    def _validate(self):
        p=self.parameters
        if not np.isfinite([p['year_mean'],p['year_std']]).all() or p['year_std']<0 or p['training_weeks']<1:
            raise ValueError('Invalid fitted Q3 calendar parameters')

    @staticmethod
    def _check_maps(X):
        a=np.asarray(X)
        if (a.ndim!=4 or a.shape[1:]!=(90,180,5) or not np.isfinite(a).all()
                or np.any(a[...,0]<0) or np.any(a[...,1:3]!=0)):
            raise ValueError('Expected finite Q3 maps, nonnegative raw birds, and zero environmental channels')

    def transform(self,X):
        if self.parameters is None:raise ValueError('Fit or load Q3Scaler before transform')
        self._check_maps(X)
        return np.array(X,dtype=np.float32,copy=True) # No fitted/log/L2/minmax transformation of birds or targets.

    def calendar_inputs(self,week_starts):
        if self.parameters is None:raise ValueError('Fit or load Q3Scaler before transforming ISO year')
        a=calendar_array(week_starts)
        a[:,0]=(a[:,0].astype(np.float64)-self.parameters['year_mean'])/(self.parameters['year_std'] or 1.)
        return a

    def to_dict(self):
        if self.parameters is None:raise ValueError('Scaler is not fitted')
        return dict(format_version=1,condition=CONDITION,temporal_resolution='ISO weekly Monday-Sunday',parameters=self.parameters,
            calendar_enabled=True,calendar_columns=['iso_year_zscore','week_sin','week_cos'],
            calendar_phase='2*pi*target_ISO_week/53',bird_transformation='raw observation-record counts')

    def save(self,path):write_json(path,self.to_dict())

    @classmethod
    def load(cls,path):
        value=read_json(path)
        if (value.get('format_version')!=1 or value.get('condition')!=CONDITION
                or value.get('temporal_resolution')!='ISO weekly Monday-Sunday' or value.get('calendar_enabled') is not True
                or value.get('calendar_phase')!='2*pi*target_ISO_week/53'):
            raise ValueError('Expected the selected weekly Q3 scaler format')
        return cls(value['parameters'])
