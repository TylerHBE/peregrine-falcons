"""Selected weekly Q2 preprocessing with explicit NumPy/model adapters."""
import base64, io
from pathlib import Path
import numpy as np
import pandas as pd
from src.PreparationModule import PreparationModule
from .calendar import calendar_array
from .geometry import CHANNELS, flatten_maps, lookup, restore_maps
from .io import read_json, write_json
from .scaling import CONDITION, Q2WeeklyScaler
from .sources import prepare as prepare_sources


class TemperatureWeekPreparation(PreparationModule):
    """Weekly global maps using the validation-selected Q2 preprocessing.

    Inputs have five geographic channels; calendar values are supplied separately.
    Targets remain unscaled reported-record counts.
    """
    def __init__(self, name='q2_temperature_weekly', species_name='Antigone canadensis', *,
                 ebird_csv, era5_netcdf, cache_dir='.cache/q2_weekly_preprocessing', scaler_path=None):
        super().__init__(name, species_name)
        self.ebird_csv=Path(ebird_csv).expanduser().resolve();self.era5_netcdf=Path(era5_netcdf).expanduser().resolve()
        self.cache=Path(cache_dir).expanduser().resolve();self.cache.mkdir(parents=True,exist_ok=True)
        self.scaler_path=Path(scaler_path).expanduser() if scaler_path else None
        self.X=self.y=self.scaler=None;self.coordinate=lookup()

    def prepare(self, rerun=False):
        self.folder=prepare_sources(self.ebird_csv,self.era5_netcdf,self.cache,species_name=self.species_name,rerun=rerun)
        self.X=np.load(self.folder/'X.npy',mmap_mode='r');self.y=np.load(self.folder/'y.npy',mmap_mode='r')
        self.lineage=pd.read_csv(self.folder/'dates.csv',keep_default_na=False);self.dates=pd.DatetimeIndex(self.lineage.target_week_start)
        self.split=read_json(self.folder/'splits.json');self.manifest=read_json(self.folder/'provenance.json')
        self.scaler=Q2WeeklyScaler.load(self.scaler_path) if self.scaler_path else self.fit_scaler(self.split['development'])
        self.scaler.save(self.folder/'selected_scaler.json')
        write_json(self.folder/'selected_preparation.json',dict(condition=CONDITION,calendar_enabled=True,channels=list(CHANNELS),
            temporal_resolution='ISO weekly Monday-Sunday',split_method='random 80/20 with seed 42 after the 2000 cutoff',
            default_scaler_scope='random development weeks only',source_provenance=self.manifest))
        return self

    def _check(self):
        if self.X is None:raise ValueError('Call prepare() first')

    def fit_scaler(self, train_indices):
        self._check();return Q2WeeklyScaler().fit(self.X,self.dates,train_indices)

    def as_numpy(self, indices=None, *, scaler=None):
        self._check();indices=np.arange(len(self.X)) if indices is None else np.atleast_1d(indices)
        return (scaler or self.scaler).transform(self.X[indices]),np.asarray(self.y[indices])

    def calendar_inputs(self, indices=None, *, scaler=None):
        self._check();indices=np.arange(len(self.X)) if indices is None else np.atleast_1d(indices)
        return (scaler or self.scaler).calendar_inputs(self.dates[indices])

    @staticmethod
    def to_model_inputs(X, layout='NCHW'):
        a=np.asarray(X,dtype=np.float32)
        if a.ndim!=4 or a.shape[1:]!=(90,180,5):raise ValueError('Expected NHWC [N,90,180,5]')
        if layout=='NCHW':return np.ascontiguousarray(a.transpose(0,3,1,2))
        if layout=='NHWC':return np.ascontiguousarray(a)
        raise ValueError('layout must be NCHW or NHWC')

    def model_inputs(self, indices=None, *, scaler=None, layout='NCHW'):
        X,_=self.as_numpy(indices,scaler=scaler)
        return dict(geographic=self.to_model_inputs(X,layout),calendar=self.calendar_inputs(indices,scaler=scaler),calendar_enabled=True)

    def training_set(self):self._check();return self.as_numpy(self.split['development'])
    def test_set(self):self._check();return self.as_numpy(self.split['final_test'])

    def tensor_to_df(self, tensor, year='', week=''):
        values=np.asarray(tensor)
        if values.shape==(90,180):values=flatten_maps(values)
        elif values.shape not in ((16200,),(1,16200)):raise ValueError('Expected one 90x180 map or 16200 x-major cells')
        frame=self.coordinate.copy();frame['Count']=values.reshape(-1);frame.insert(0,'week',week);frame.insert(0,'year',year);return frame

    def display_df(self, df):
        import matplotlib.pyplot as plt
        if not {'pos','Count'}.issubset(df) or len(df)!=16200 or not np.array_equal(np.sort(df.pos.to_numpy()),np.arange(16200)):
            raise ValueError('Expected a complete coordinate-enriched map')
        image=restore_maps(df.sort_values('pos').Count.to_numpy());fig,ax=plt.subplots(figsize=(10,4))
        im=ax.imshow(image,origin='lower',extent=(-180,180,-90,90),aspect='auto')
        ax.set(xlabel='Longitude (°)',ylabel='Latitude (°)',title='Weekly reported observation records')
        fig.colorbar(im,ax=ax,label='Observation records per cell');stream=io.BytesIO();fig.savefig(stream,format='png',bbox_inches='tight');plt.close(fig)
        return '<img alt="Weekly observation records" src="data:image/png;base64,'+base64.b64encode(stream.getvalue()).decode()+'">'
