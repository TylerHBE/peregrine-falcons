"""Selected Q2 recipe: raw birds, train-only temperature min–max, calendar off."""
import numpy as np
import pandas as pd
from .io import read_json,write_json

CONDITION='c0-raw__c2-minmax__calendar-off__weekly'


class Q2Scaler:
    """Independent fitted state per training interval; targets never enter fit()."""
    def __init__(self,parameters=None):
        self.parameters=parameters
        if parameters is not None:self._validate()

    def fit(self,X,weeks,train_indices):
        dates=pd.PeriodIndex(weeks,freq='W-SUN');indices=np.asarray(train_indices)
        if dates.hasnans:raise ValueError('Supply valid ISO weeks')
        if (indices.ndim!=1 or not len(indices) or indices.dtype.kind not in 'iu'
                or len(np.unique(indices))!=len(indices) or np.any(indices<0) or np.any(indices>=len(X))):
            raise ValueError('Supply nonempty unique training indices within the arrays')
        if np.shape(X)!=(len(dates),90,180,5):raise ValueError('Expected matching weeks and NHWC [N,90,180,5]')
        temperature=np.asarray(X[indices,:,:,2],dtype=np.float64)
        if not np.isfinite(temperature).all():raise ValueError('Temperature must be finite Celsius')
        self.parameters=dict(temperature_minimum=float(temperature.min()),temperature_maximum=float(temperature.max()),
            training_weeks=len(indices),training_first_week=str(dates[indices].min()),training_last_week=str(dates[indices].max()))
        self._validate();return self

    def _validate(self):
        p=self.parameters
        if (not np.isfinite([p['temperature_minimum'],p['temperature_maximum']]).all()
                or p['temperature_maximum']<p['temperature_minimum'] or p['training_weeks']<1):
            raise ValueError('Invalid fitted Q2 parameters')

    def transform(self,X):
        if self.parameters is None:raise ValueError('Fit or load Q2Scaler before transform')
        a=np.array(X,dtype=np.float32,copy=True)
        if (a.ndim!=4 or a.shape[1:]!=(90,180,5) or not np.isfinite(a).all()
                or np.any(a[...,0]<0) or np.any(a[...,1]!=0)):
            raise ValueError('Expected finite Q2 maps, nonnegative raw birds and zero CO2')
        p=self.parameters;span=p['temperature_maximum']-p['temperature_minimum']
        a[...,2]=(a[...,2].astype(np.float64)-p['temperature_minimum'])/(span or 1.)
        return a # Raw birds/coordinates are preserved; later temperatures are not clipped.

    def calendar_inputs(self,weeks):
        dates=pd.PeriodIndex(weeks,freq='W-SUN')
        if dates.hasnans:raise ValueError('Supply valid ISO weeks')
        return np.zeros((len(dates),3),dtype=np.float32)

    def to_dict(self):
        if self.parameters is None:raise ValueError('Scaler is not fitted')
        return dict(format_version=2,condition=CONDITION,parameters=self.parameters,temperature_units='Celsius',
            calendar_enabled=False,calendar_columns=['iso_year_zscore','week_sin','week_cos'],
            calendar_policy='zeros; disable or mask the calendar embedding after its bias')

    def save(self,path):write_json(path,self.to_dict())

    @classmethod
    def load(cls,path):
        value=read_json(path)
        if (value.get('format_version')!=2 or value.get('condition')!=CONDITION
                or value.get('calendar_enabled') is not False or value.get('temperature_units')!='Celsius'):
            raise ValueError('Expected the selected weekly Q2 scaler format')
        return cls(value['parameters'])
