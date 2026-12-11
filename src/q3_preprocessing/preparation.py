"""Selected weekly Q3 preparation with explicit NumPy/model adapters; no neural imports."""
import base64
import io
from pathlib import Path
import numpy as np
import pandas as pd
from src.PreparationModule import PreparationModule
from .geometry import CHANNELS,flatten_maps,restore_maps,lookup
from .io import read_json,write_json
from .sources import prepare as prepare_weekly
from .scaling import Q3Scaler,CONDITION


class PreviousWeekPreparation(PreparationModule):
    """Global 2-degree weekly raw maps and target-week calendar-on inputs.

    training_set()/test_set() return NumPy maps and raw targets. Existing weekly
    DataFrame trainers need the explicit tensor/model adapter described in the README.
    """
    def __init__(self,name='q3_weekly',species_name='Antigone canadensis',*,
                 ebird_csv,cache_dir='.cache/q3_preprocessing',scaler_path=None):
        super().__init__(name,species_name)
        self.ebird_csv=Path(ebird_csv).expanduser().resolve()
        self.cache=Path(cache_dir).expanduser().resolve();self.cache.mkdir(parents=True,exist_ok=True)
        self.scaler_path=Path(scaler_path) if scaler_path is not None else None
        self.X=self.y=None;self.scaler=None;self.coordinate=lookup()

    def prepare(self,rerun=False):
        self.folder=prepare_weekly(self.ebird_csv,self.cache,scientific_name=self.species_name,rerun=rerun)
        self.X=np.load(self.folder/'X.npy',mmap_mode='r');self.y=np.load(self.folder/'y.npy',mmap_mode='r')
        self.lineage=pd.read_csv(self.folder/'dates.csv',keep_default_na=False)
        self.dates=pd.DatetimeIndex(self.lineage.target_week_start)
        self.split=read_json(self.folder/'splits.json');self.manifest=read_json(self.folder/'provenance.json')
        self.scaler=Q3Scaler.load(self.scaler_path) if self.scaler_path else self.fit_scaler(self.split['development'])
        self.scaler.save(self.folder/'selected_scaler.json')
        write_json(self.folder/'selected_preparation.json',dict(condition=CONDITION,calendar_enabled=True,channels=list(CHANNELS),
            temporal_resolution='ISO weekly Monday-Sunday',default_scaler_scope='development only',source_provenance=self.manifest))
        return self

    def _check(self):
        if self.X is None:
            raise ValueError('Call prepare() first')

    def fit_scaler(self,train_indices):
        """Return an independent fold-specific scaler; do not replace the default scaler."""
        self._check()
        return Q3Scaler().fit(self.X,self.dates,train_indices)

    def as_numpy(self,indices=None,*,scaler=None):
        self._check();indices=np.arange(len(self.X)) if indices is None else np.atleast_1d(indices)
        return (scaler or self.scaler).transform(self.X[indices]),np.asarray(self.y[indices])

    def calendar_inputs(self,indices=None,*,scaler=None):
        self._check();indices=np.arange(len(self.X)) if indices is None else np.atleast_1d(indices)
        return (scaler or self.scaler).calendar_inputs(self.dates[indices])

    @staticmethod
    def to_model_inputs(X,layout='NCHW'):
        """NumPy layout adapter; no torch or keras import."""
        a=np.asarray(X,dtype=np.float32)
        if a.ndim!=4 or a.shape[1:]!=(90,180,5):raise ValueError('Expected NHWC [N,90,180,5]')
        if layout=='NCHW':return np.ascontiguousarray(a.transpose(0,3,1,2))
        if layout=='NHWC':return np.ascontiguousarray(a)
        raise ValueError('layout must be NCHW or NHWC')

    def model_inputs(self,indices=None,*,scaler=None,layout='NCHW'):
        X,_=self.as_numpy(indices,scaler=scaler)
        return dict(geographic=self.to_model_inputs(X,layout),calendar=self.calendar_inputs(indices,scaler=scaler),calendar_enabled=True)

    def training_set(self):
        self._check();return self.as_numpy(self.split['development'])

    def test_set(self):
        self._check();return self.as_numpy(self.split['final_test'])

    def tensor_to_df(self,tensor,year='',week=''):
        """One map -> coordinate-enriched rows; week identifies Q3's ISO-week target."""
        values=np.asarray(tensor)
        if values.shape==(90,180):values=flatten_maps(values)
        elif values.shape not in ((16200,),(1,16200)):
            raise ValueError('Expected one 90x180 map or 16200 x-major values')
        frame=self.coordinate.copy();frame['Count']=values.reshape(-1)
        frame.insert(0,'week',week);frame.insert(0,'year',year)
        return frame

    def display_df(self,df):
        import matplotlib.pyplot as plt
        if (not {'pos','Count'}.issubset(df) or len(df)!=16200
                or not np.array_equal(np.sort(df.pos.to_numpy()),np.arange(16200))):
            raise ValueError('Expected the coordinate-enriched DataFrame for one complete map')
        image=restore_maps(df.sort_values('pos').Count.to_numpy())
        fig,ax=plt.subplots(figsize=(10,4));im=ax.imshow(image,origin='lower',extent=(-180,180,-90,90))
        ax.set(xlabel='Longitude (°)',ylabel='Latitude (°)',title='Weekly reported observation records')
        fig.colorbar(im,ax=ax,label='Observation records per cell');stream=io.BytesIO()
        fig.savefig(stream,format='png',bbox_inches='tight');plt.close(fig)
        return '<img alt="Weekly observation records" src="data:image/png;base64,'+base64.b64encode(stream.getvalue()).decode()+'">'
