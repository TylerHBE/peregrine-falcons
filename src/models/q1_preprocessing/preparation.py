"""Weekly Q1 preparation implementing Tyler's current preparation method names."""
import base64
import io
from pathlib import Path
import numpy as np
import pandas as pd
from src.PreparationModule import PreparationModule
from .geometry import CHANNELS,coordinate_maps,flatten_maps,restore_maps,lookup
from .io import identity,read_json,write_json
from .sources import bird_maps,co2_maps,longest_continuous,week_month_weights
from .scaling import CONDITION,Q1Scaler

ANALYSIS_START_WEEK = pd.Period('2000-01-03',freq='W-SUN')


def random_split(n,seed=42):
    """Random 80/20 week holdout; chronological expanding validation within train weeks."""
    cutoff=int(.8*n);size=cutoff//4
    if size<5 or cutoff>=n:raise ValueError('Need at least 25 samples for three expanding validation folds')
    order=np.random.default_rng(seed).permutation(n)
    development=np.sort(order[:cutoff]);test=np.sort(order[cutoff:])
    folds=[dict(train=development[:stop].tolist(),validation=development[stop:stop+size].tolist())
           for stop in range(cutoff-3*size,cutoff,size)]
    return dict(split_method='random_week_holdout',seed=int(seed),test_fraction=float((n-cutoff)/n),
        development=development.tolist(),final_test=test.tolist(),folds=folds,
        final_test_status='Randomly held-out weeks; estimates within-period generalization, not future forecasting')


class CO2Preparation(PreparationModule):
    """Explicit source paths; weekly arrays and separate target-week calendar inputs.

    training_set()/test_set() return (NHWC NumPy maps, raw NumPy targets).
    These arrays require a multichannel model adapter; they are not weekly DataFrames.
    """
    def __init__(self,name='q1_co2',species_name='Antigone canadensis',*,
                 ebird_csv,co2_netcdf,cache_dir='.cache/q1_preprocessing',scaler_path=None):
        super().__init__(name,species_name)
        self.ebird_csv=Path(ebird_csv).expanduser().resolve()
        self.co2_netcdf=Path(co2_netcdf).expanduser().resolve()
        self.cache=Path(cache_dir).expanduser().resolve();self.cache.mkdir(parents=True,exist_ok=True)
        self.scaler_path=Path(scaler_path) if scaler_path is not None else None
        self.X=self.y=None;self.coordinate=lookup();self.scaler=None;self.split=None

    def prepare(self,rerun=False):
        birds,bird_weeks,bird_meta=bird_maps(self.ebird_csv,self.cache,species_name=self.species_name,rerun=rerun)
        co2,co2_months,co2_meta=co2_maps(self.co2_netcdf,self.cache,rerun=rerun)
        month_lookup={str(month):i for i,month in enumerate(co2_months)}
        week_pieces=[week_month_weights(week) for week in bird_weeks]
        eligible=np.array([week.start_time>=ANALYSIS_START_WEEK.start_time
            and all(month in month_lookup for month,_ in pieces)
            for week,pieces in zip(bird_weeks,week_pieces)])
        overlap=bird_weeks[eligible];run=longest_continuous(overlap)
        targets,previous=run[1:],run[:-1]
        spec=dict(format_version=4,question='Q1',species=self.species_name,
            source_keys=dict(ebird=bird_meta['key'],co2=co2_meta['key']),
            analysis_start_week=str(ANALYSIS_START_WEEK),split_method='random_week_holdout',split_seed=42,
            weeks=run.astype(str).tolist(),co2_week_mapping='day-weighted monthly means',
            contract='weekly-NHWC-90x180x5-xmajor-counts-v2')
        self.folder=self.cache/('prepared-'+identity(spec)[:16]);self.folder.mkdir(parents=True,exist_ok=True)
        if rerun or not (self.folder/'manifest.json').exists():
            X=np.lib.format.open_memmap(self.folder/'X.npy',mode='w+',dtype='float32',shape=(len(targets),90,180,5))
            X[:]=0
            X[...,0]=birds[bird_weeks.get_indexer(previous)]
            target_pieces=[week_month_weights(week) for week in targets]
            co2_week_maps=np.zeros((len(targets),90,180),dtype=np.float64)
            for i,pieces in enumerate(target_pieces):
                for month,weight in pieces:co2_week_maps[i]+=co2[month_lookup[month]]*weight
            X[...,1]=co2_week_maps.astype(np.float32)
            X[...,3],X[...,4]=coordinate_maps();X.flush()
            np.save(self.folder/'y.npy',flatten_maps(birds[bird_weeks.get_indexer(targets)]))
            iso=targets.start_time.isocalendar()
            pd.DataFrame(dict(target_week_start=[str(w.start_time.date()) for w in targets],
                target_week_end=[str(w.end_time.date()) for w in targets],
                previous_bird_week_start=[str(w.start_time.date()) for w in previous],
                previous_bird_week_end=[str(w.end_time.date()) for w in previous],
                environment_month_weights=[';'.join(f'{m}:{weight:.12g}' for m,weight in pieces) for pieces in target_pieces],
                year=iso.year.to_numpy(),week=iso.week.to_numpy())).to_csv(self.folder/'dates.csv',index=False)
            self.coordinate.to_csv(self.folder/'lookup.csv',index=False)
            write_json(self.folder/'manifest.json',dict(spec=spec,condition=CONDITION,
                sources=dict(ebird=bird_meta,co2=co2_meta),channels=list(CHANNELS),
                splits=random_split(len(targets)),samples=len(targets),
                excluded_overlapping_weeks=[str(w) for w in overlap if w not in run],
                environment_mapping='Day-weight monthly JMA CO2 maps by the number of target-week days in each calendar month; these are weekly aggregates of monthly values, not weekly JMA observations',
                analysis_start_week=str(ANALYSIS_START_WEEK),
                split_note='Random 80/20 week holdout with random_state=42; three expanding chronological validation folds among development weeks',
                missing_week_policy='Use longest continuous overlap; missing reporting weeks are not zero maps',
                target_units='unscaled observation-record counts, including X records'))
        self.manifest=read_json(self.folder/'manifest.json')
        self.X=np.load(self.folder/'X.npy',mmap_mode='r');self.y=np.load(self.folder/'y.npy',mmap_mode='r')
        self.lineage=pd.read_csv(self.folder/'dates.csv');self.dates=pd.PeriodIndex(self.lineage.target_week_start,freq='W-SUN')
        self.split=self.manifest['splits']
        self.scaler=Q1Scaler.load(self.scaler_path) if self.scaler_path else self.fit_scaler(self.split['development'])
        self.scaler.save(self.folder/'selected_scaler.json')
        return self

    def _check(self):
        if self.X is None:
            raise ValueError('Call prepare() first')

    def fit_scaler(self,train_indices):
        """Return an independent fold-specific scaler; do not replace the default scaler."""
        self._check()
        return Q1Scaler().fit(self.X,self.dates,train_indices)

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
        return dict(geographic=self.to_model_inputs(X,layout),calendar=self.calendar_inputs(indices,scaler=scaler))

    def training_set(self):
        self._check();return self.as_numpy(self.split['development'])

    def test_set(self):
        self._check();return self.as_numpy(self.split['final_test'])

    def persistence_baseline_metrics(self):
        """Measure copying the previous week's map in target x-major order."""
        self._check()
        indices=np.asarray(self.split['final_test'],dtype=np.int64)
        previous_maps=np.asarray(self.X[indices,:,:,0])
        predicted=flatten_maps(previous_maps)
        actual=np.asarray(self.y[indices])
        errors=predicted-actual
        return {
            'mae':float(np.mean(np.abs(errors))),
            'rmse':float(np.sqrt(np.mean(np.square(errors)))),
            'total_count_mae':float(
                np.mean(np.abs(predicted.sum(axis=1)-actual.sum(axis=1)))
            ),
        }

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
