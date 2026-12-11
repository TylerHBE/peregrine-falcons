"""Weekly Q2 preparation implementing Tyler's current preparation method names."""
import base64
import io
from pathlib import Path
import numpy as np
import pandas as pd
from src.PreparationModule import PreparationModule
from .geometry import CHANNELS,coordinate_maps,flatten_maps,restore_maps,lookup
from .io import identity,read_json,write_json
from .sources import bird_maps,temperature_maps,longest_continuous
from .scaling import CONDITION,Q2Scaler


def chronological_split(n):
    cutoff = int(.8*n); size = cutoff//4
    if size < 1 or cutoff == n:
        raise ValueError('Need at least five paired weekly samples for three validation folds')
    return dict(development=list(range(cutoff)),final_test=list(range(cutoff,n)),
        folds=[dict(train=list(range(stop)),validation=list(range(stop,stop+size)))
               for stop in range(cutoff-3*size,cutoff,size)])


class TemperaturePreparation(PreparationModule):
    """Explicit source paths; weekly arrays and separate target-week calendar inputs.

    training_set()/test_set() return (NHWC NumPy maps, raw NumPy targets).
    These arrays require a multichannel model adapter; they are not weekly DataFrames.
    """
    def __init__(self,name='q2_temperature',species_name='Antigone canadensis',*,
                 ebird_csv,era5_netcdf,cache_dir='.cache/q2_preprocessing',scaler_path=None):
        super().__init__(name,species_name)
        self.ebird_csv=Path(ebird_csv).expanduser().resolve()
        self.era5_netcdf=Path(era5_netcdf).expanduser().resolve()
        self.cache=Path(cache_dir).expanduser().resolve();self.cache.mkdir(parents=True,exist_ok=True)
        self.scaler_path=Path(scaler_path) if scaler_path is not None else None
        self.X=self.y=None;self.coordinate=lookup();self.scaler=None

    def prepare(self,rerun=False):
        birds,bird_weeks,bird_meta=bird_maps(self.ebird_csv,self.cache,species_name=self.species_name,rerun=rerun)
        temperature,temperature_months,temperature_meta=temperature_maps(self.era5_netcdf,self.cache,rerun=rerun)
        environment_months=(bird_weeks.start_time+pd.Timedelta(days=3)).to_period('M')
        temperature_week_indices=temperature_months.get_indexer(environment_months)
        overlap=bird_weeks[temperature_week_indices>=0];run=longest_continuous(overlap)
        targets,previous=run[1:],run[:-1]
        spec=dict(format_version=2,question='Q2',species=self.species_name,
            source_keys=dict(ebird=bird_meta['key'],temperature=temperature_meta['key']),
            weeks=run.astype(str).tolist(),contract='weekly-NHWC-90x180x5-xmajor-counts-v1')
        self.folder=self.cache/('prepared-'+identity(spec)[:16]);self.folder.mkdir(parents=True,exist_ok=True)
        if rerun or not (self.folder/'manifest.json').exists():
            X=np.lib.format.open_memmap(self.folder/'X.npy',mode='w+',dtype='float32',shape=(len(targets),90,180,5))
            X[:]=0
            X[...,0]=birds[bird_weeks.get_indexer(previous)]
            target_environment_months=(targets.start_time+pd.Timedelta(days=3)).to_period('M')
            target_temperature_indices=temperature_months.get_indexer(target_environment_months)
            if (target_temperature_indices<0).any():
                raise ValueError('A target week has no monthly ERA5 temperature value')
            X[...,2]=temperature[target_temperature_indices]
            X[...,3],X[...,4]=coordinate_maps();X.flush()
            np.save(self.folder/'y.npy',flatten_maps(birds[bird_weeks.get_indexer(targets)]))
            iso=targets.start_time.isocalendar()
            pd.DataFrame(dict(target_week=targets.astype(str),previous_bird_week=previous.astype(str),
                environment_month=target_environment_months.astype(str),
                year=iso.year.to_numpy(),week=iso.week.to_numpy())).to_csv(self.folder/'dates.csv',index=False)
            self.coordinate.to_csv(self.folder/'lookup.csv',index=False)
            write_json(self.folder/'manifest.json',dict(spec=spec,condition=CONDITION,
                sources=dict(ebird=bird_meta,temperature=temperature_meta),channels=list(CHANNELS),
                splits=chronological_split(len(targets)),samples=len(targets),
                excluded_overlapping_weeks=[str(w) for w in overlap if w not in run],
                environment_mapping='Use the monthly ERA5 temperature value for the month containing the ISO week Thursday',
                missing_week_policy='Use longest continuous overlap; missing reporting weeks are not zero maps',
                target_units='unscaled observation-record counts, including X records'))
        self.manifest=read_json(self.folder/'manifest.json')
        self.X=np.load(self.folder/'X.npy',mmap_mode='r');self.y=np.load(self.folder/'y.npy',mmap_mode='r')
        self.lineage=pd.read_csv(self.folder/'dates.csv');self.dates=pd.PeriodIndex(self.lineage.target_week,freq='W-SUN')
        self.split=self.manifest['splits']
        self.scaler=Q2Scaler.load(self.scaler_path) if self.scaler_path else self.fit_scaler(self.split['development'])
        self.scaler.save(self.folder/'selected_scaler.json')
        return self

    def _check(self):
        if self.X is None:
            raise ValueError('Call prepare() first')

    def fit_scaler(self,train_indices):
        """Return an independent fold-specific scaler; do not replace the default scaler."""
        self._check()
        return Q2Scaler().fit(self.X,self.dates,train_indices)

    def as_numpy(self,indices=None,*,scaler=None):
        self._check();indices=np.arange(len(self.X)) if indices is None else np.atleast_1d(indices)
        return (scaler or self.scaler).transform(self.X[indices]),np.asarray(self.y[indices])

    def calendar_inputs(self,indices=None,*,scaler=None):
        self._check();indices=np.arange(len(self.X)) if indices is None else np.atleast_1d(indices)
        return (scaler or self.scaler).calendar_inputs(self.dates[indices])

    def test_metadata(self):
        self._check()
        indices=np.asarray(self.split['final_test'],dtype=np.int64)
        return self.lineage.iloc[indices][['year','week']].reset_index(drop=True)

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
        return dict(geographic=self.to_model_inputs(X,layout),calendar=self.calendar_inputs(indices,scaler=scaler),calendar_enabled=False)

    def training_set(self):
        self._check();return self.as_numpy(self.split['development'])

    def test_set(self):
        self._check();return self.as_numpy(self.split['final_test'])

    def tensor_to_df(self,tensor,year: str | int='',week: str | int=''):
        """One map -> coordinate-enriched rows; ISO year/week identify the target."""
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
