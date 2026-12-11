"""Synthetic Q1 tests: counts, geographic alignment, lag/scaling and NumPy adapters."""
import json
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np
import pandas as pd
from netCDF4 import Dataset,date2num
from src.PreparationModule import PreparationModule
from src.models.q1_preprocessing import CO2Preparation,Q1Scaler,flatten_maps,restore_maps
from src.models.q1_preprocessing.geometry import cell_indices,overlap_weights,regrid
from src.models.q1_preprocessing.preparation import random_split
from src.models.q1_preprocessing.scaling import calendar_array
from src.models.q1_preprocessing.sources import bird_maps,week_month_weights


def make_sources(folder,missing_week=None):
    months=pd.period_range('2000-01',periods=24,freq='M')
    weeks=pd.period_range('2000-01-03','2001-12-30',freq='W-SUN')
    rows=[]
    for i,week in enumerate(weeks):
        if str(week)==missing_week:continue
        rows.append({'GLOBAL UNIQUE IDENTIFIER':str(i),'SCIENTIFIC NAME':'Antigone canadensis',
            'OBSERVATION COUNT':'X' if i==0 else '100','LATITUDE':0,'LONGITUDE':0,
            'OBSERVATION DATE':str(week.start_time.date())})
    rows.append(dict(rows[-1],**{'GLOBAL UNIQUE IDENTIFIER':'last-sunday','OBSERVATION DATE':'2001-12-30'}))
    rows.append(dict(rows[0],**{'GLOBAL UNIQUE IDENTIFIER':'pre-cutoff','OBSERVATION DATE':'1999-12-31'}))
    rows.extend([dict(rows[1]),dict(rows[1],**{'GLOBAL UNIQUE IDENTIFIER':'invalid-date','OBSERVATION DATE':'bad'}),
        dict(rows[1],**{'GLOBAL UNIQUE IDENTIFIER':'invalid-geo','LATITUDE':91}),
        dict(rows[1],**{'GLOBAL UNIQUE IDENTIFIER':'other','SCIENTIFIC NAME':'Other species'})])
    csv=folder/'birds.csv';pd.DataFrame(rows).to_csv(csv,index=False)
    nc=folder/'co2.nc'
    with Dataset(nc,'w') as ds:
        for name,n in [('time',24),('latitude',2),('longitude',2)]:ds.createDimension(name,n)
        lat=ds.createVariable('latitude','f4',('latitude',));lat[:]=[-45,45]
        lon=ds.createVariable('longitude','f4',('longitude',));lon[:]=[-90,90]
        time=ds.createVariable('time','f8',('time',));time.units='days since 2000-01-01'
        time[:]=date2num(months.to_timestamp().to_pydatetime(),time.units)
        var=ds.createVariable('co2_surf','f4',('time','latitude','longitude'));var.units='ppm'
        var[:]=(400+np.arange(24,dtype=np.float32))[:,None,None]+np.zeros((24,2,2),np.float32)
    return csv,nc


class GeometryTests(unittest.TestCase):
    def test_boundaries_and_xmajor_roundtrip(self):
        y,x=cell_indices([-90,90,0],[-180,180,0])
        np.testing.assert_array_equal(y,[0,89,45]);np.testing.assert_array_equal(x,[0,0,90])
        maps=np.zeros((2,90,180),np.float32);maps[:,13,72]=[3,4]
        flat=flatten_maps(maps)
        np.testing.assert_array_equal(flat[:,72*90+13],[3,4])
        np.testing.assert_array_equal(restore_maps(flat),maps)
        with self.assertRaises(ValueError):cell_indices([91],[0])

    def test_area_weighting_periodic_longitude_and_constant_conservation(self):
        wy=overlap_weights(np.array([45,-45]),latitude=True)
        wx=overlap_weights(np.array([90,270]),latitude=False)
        result=regrid(np.ones((1,2,2),np.float32)*412,wy,wx)
        np.testing.assert_allclose(result,412,rtol=0,atol=0)
        source=np.array([[[1.,3.],[5.,7.]]])
        result=regrid(source,wy,wx)
        area=np.diff(np.sin(np.deg2rad(np.arange(-90,92,2))))
        self.assertAlmostEqual(float(np.average(result[0].mean(axis=1),weights=area)),4.)


class ScalingTests(unittest.TestCase):
    def test_training_only_parameters_channel_isolation_and_serialization(self):
        X=np.zeros((4,90,180,5),np.float32)
        X[...,0]=np.arange(4)[:,None,None];X[...,1]=np.array([400,410,500,600])[:,None,None]
        X[...,3]=.25;X[...,4]=-.5
        dates=['2000-01','2001-01','2010-01','2020-01']
        scaler=Q1Scaler().fit(X,dates,[0,1]);scaled=scaler.transform(X)
        np.testing.assert_array_equal(scaled[...,[0,2,3,4]],X[...,[0,2,3,4]])
        self.assertEqual(scaled[3,0,0,1],20.)
        cal=scaler.calendar_inputs(dates)
        self.assertEqual(scaler.parameters['year_mean'],2000.5)
        self.assertEqual(scaler.parameters['year_std'],.5)
        self.assertEqual(cal[3,0],39.)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'scaler.json';scaler.save(path)
            np.testing.assert_array_equal(Q1Scaler.load(path).transform(X),scaled)

    def test_zero_variance_and_seasonal_values(self):
        X=np.zeros((2,90,180,5),np.float32);X[...,1]=410
        scaler=Q1Scaler().fit(X,['2000-01','2000-02'],[0,1])
        np.testing.assert_array_equal(scaler.transform(X)[...,1],0)
        cal=scaler.calendar_inputs(['2000-12','2001-01'])
        np.testing.assert_array_equal(cal[:,1:],calendar_array(['2000-12','2001-01'])[:,1:])
        self.assertLess(np.linalg.norm(cal[0,1:]-cal[1,1:]),.52)
        self.assertTrue(np.isfinite(cal).all())
        self.assertEqual(cal[1,0],1.)

    def test_random_80_20_split_is_reproducible_and_folds_stay_in_development(self):
        split=random_split(100,seed=42);again=random_split(100,seed=42)
        self.assertEqual(split,again)
        self.assertEqual(len(split['development']),80);self.assertEqual(len(split['final_test']),20)
        self.assertFalse(set(split['development'])&set(split['final_test']))
        self.assertEqual(len(split['folds']),3)
        for fold in split['folds']:
            self.assertTrue(set(fold['train']).issubset(split['development']))
            self.assertTrue(set(fold['validation']).issubset(split['development']))
            self.assertFalse(set(fold['train'])&set(fold['validation']))

    def test_week_month_day_weights(self):
        pieces=week_month_weights('2000-02-28/2000-03-05')
        self.assertEqual(pieces,[('2000-02',3/7),('2000-03',4/7)])

    def test_invalid_fit_and_inactive_channel(self):
        X=np.zeros((2,90,180,5),np.float32)
        for indices in ([],[0,0],[-1],[2]):
            with self.assertRaises(ValueError):Q1Scaler().fit(X,['2000-01','2000-02'],indices)
        scaler=Q1Scaler().fit(X,['2000-01','2000-02'],[0])
        X[...,2]=1
        with self.assertRaises(ValueError):scaler.transform(X)


class PreparationTests(unittest.TestCase):
    def test_current_base_api_counts_pairing_metadata_and_adapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);csv,nc=make_sources(folder)
            prep=CO2Preparation(ebird_csv=csv,co2_netcdf=nc,cache_dir=folder/'cache').prepare()
            self.assertIsInstance(prep,PreparationModule)
            self.assertEqual(prep.X.shape,(103,90,180,5));self.assertEqual(prep.y.shape,(103,16200))
            self.assertEqual(str(prep.dates[0]),'2000-01-10/2000-01-16')
            self.assertEqual(float(prep.X[0,:,:,0].sum()),1.)
            self.assertTrue(np.all(prep.y.sum(axis=1)[:-1]==1));self.assertEqual(prep.y[-1].sum(),2.)
            audit=prep.manifest['sources']['ebird']['audit']
            self.assertEqual(audit['valid_records'],106);self.assertEqual(audit['x_records'],1)
            self.assertEqual(audit['pre_cutoff_valid_records'],1)
            self.assertTrue(all(pd.Period(w,freq='W-SUN').start_time>=pd.Timestamp('2000-01-03') for w in prep.manifest['sources']['ebird']['weeks']))
            self.assertEqual(prep.manifest['sources']['co2']['analysis_start_month'],'2000-01')
            self.assertEqual(audit['duplicate_identifier_rows'],1);self.assertEqual(audit['other_species_records'],1)
            self.assertEqual(audit['invalid_dates'],1);self.assertEqual(audit['invalid_coordinates'],1)
            np.testing.assert_array_equal(flatten_maps(prep.X[1:,:,:,0]),prep.y[:-1])
            self.assertEqual(prep.manifest['splits']['split_method'],'random_week_holdout')
            self.assertEqual(len(prep.manifest['splits']['development']),82)
            self.assertEqual(len(prep.manifest['splits']['final_test']),21)
            self.assertGreater(prep.scaler.parameters['co2_maximum'],400.)
            self.assertLessEqual(prep.scaler.parameters['co2_maximum'],423.)
            original=prep.scaler.to_dict();fold=prep.split['folds'][0]
            fitted=prep.fit_scaler(fold['train']);self.assertEqual(prep.scaler.to_dict(),original)
            X,y=prep.as_numpy(fold['validation'],scaler=fitted)
            self.assertEqual(X.dtype,np.float32);self.assertEqual(y.dtype,np.float32)
            tensors=prep.model_inputs([0,1]);self.assertEqual(tensors['geographic'].shape,(2,5,90,180))
            self.assertEqual(tensors['calendar'].shape,(2,3))
            self.assertTrue(tensors['geographic'].flags.c_contiguous)
            df=prep.tensor_to_df(prep.y[0],year=2000,week=2)
            self.assertEqual(len(df),16200);self.assertEqual(df.Count.sum(),1.)
            with self.assertRaises(ValueError):prep.tensor_to_df(np.zeros((180,90)))
            cached=CO2Preparation(ebird_csv=csv,co2_netcdf=nc,cache_dir=folder/'cache').prepare()
            np.testing.assert_array_equal(cached.X,prep.X)
            self.assertNotIn('torch',sys.modules);self.assertNotIn('keras',sys.modules)

    def test_missing_reporting_week_is_not_imputed(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);csv,nc=make_sources(folder,missing_week='2000-06-05/2000-06-11')
            prep=CO2Preparation(ebird_csv=csv,co2_netcdf=nc,cache_dir=folder/'cache').prepare()
            self.assertNotIn(pd.Period('2000-06-05/2000-06-11',freq='W-SUN'),prep.dates)
            self.assertIn('2000-06-05/2000-06-11',prep.manifest['sources']['ebird']['audit']['missing_reporting_weeks'])
            self.assertTrue(np.all(prep.y.sum(axis=1)>0))

    def test_unreported_species_fails_with_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);csv,_=make_sources(folder)
            with self.assertRaisesRegex(ValueError,'No valid observation records'):
                bird_maps(csv,folder/'cache',species_name='Unknown species')

    def test_export_example_runs_without_neural_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);csv,nc=make_sources(folder);output=folder/'export'
            result=subprocess.run([sys.executable,'-m','examples.prepare_q1',
                '--ebird-csv',str(csv),'--co2-netcdf',str(nc),'--output-dir',str(output),
                '--cache-dir',str(folder/'cache')],cwd=Path(__file__).resolve().parents[1],
                check=True,text=True,capture_output=True)
            self.assertIn('No CNN executed',result.stdout)
            self.assertEqual(np.load(output/'geographic.npy').shape,(103,90,180,5))
            self.assertEqual(np.load(output/'calendar.npy').shape,(103,3))
            sums=np.load(output/'targets.npy').sum(axis=1)
            self.assertTrue(np.all(sums[:-1]==1));self.assertEqual(sums[-1],2.)
            self.assertEqual(len(json.loads((output/'splits.json').read_text())['development']),82)

    def test_invalid_co2_units_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);csv,nc=make_sources(folder)
            with Dataset(nc,'a') as ds:ds['co2_surf'].units='unknown'
            with self.assertRaisesRegex(ValueError,'Expected CO2 in ppm'):
                CO2Preparation(ebird_csv=csv,co2_netcdf=nc,cache_dir=folder/'cache').prepare()


if __name__=='__main__':unittest.main()
