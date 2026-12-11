"""Weekly Q3 source/scaler/adapters/CLI tests. No neural execution."""
from pathlib import Path
import json,subprocess,sys,tempfile,unittest
import numpy as np
import pandas as pd
from src.PreparationModule import PreparationModule
from src.q3_preprocessing import PreviousWeekPreparation,Q3Scaler,flatten_maps,restore_maps
from src.q3_preprocessing.geometry import cell_indices
from src.q3_preprocessing.calendar import calendar_array
from src.q3_preprocessing.sources import aggregate,splits


def source(root,missing=None):
    weeks=pd.period_range('2000-01-03',periods=60,freq='W-SUN');rows=[]
    for i,w in enumerate(weeks):
        if i==missing:continue
        for d in (w.start_time,w.end_time.normalize()):
            rows.append(dict(zip(['GLOBAL UNIQUE IDENTIFIER','SCIENTIFIC NAME','OBSERVATION DATE','LATITUDE','LONGITUDE','OBSERVATION COUNT'],[str(d.date()),'Antigone canadensis',str(d.date()),'0','0','X' if i==0 else '100'])))
    rows.extend([dict(rows[0]),dict(rows[0],**{'GLOBAL UNIQUE IDENTIFIER':'bad-date','OBSERVATION DATE':'bad'}),dict(rows[0],**{'GLOBAL UNIQUE IDENTIFIER':'bad-geo','LATITUDE':'91'}),dict(rows[0],**{'SCIENTIFIC NAME':'Other'})])
    for day in ('1999-12-27','1999-12-31'):
        rows.append(dict(rows[0],**{'GLOBAL UNIQUE IDENTIFIER':'pre-'+day,'OBSERVATION DATE':day}))
    for d in ((weeks[-1]+1).start_time,(weeks[-1]+1).start_time+pd.Timedelta(days=2)):
        rows.append(dict(rows[0],**{'GLOBAL UNIQUE IDENTIFIER':str(d.date()),'OBSERVATION DATE':str(d.date())}))
    p=Path(root)/'birds.csv';pd.DataFrame(rows).to_csv(p,index=False);return p


class Q3Tests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def prep(self,missing=None):return PreviousWeekPreparation(ebird_csv=source(self.root,missing),cache_dir=self.root/'cache').prepare()
    def test_boundaries_and_orientation(self):
        y,x=cell_indices([-90,90,0],[-180,180,0]);np.testing.assert_array_equal(y,[0,89,45]);np.testing.assert_array_equal(x,[0,0,90])
        a=np.zeros((2,90,180),np.float32);a[:,13,72]=[2,3];np.testing.assert_array_equal(flatten_maps(a)[:,72*90+13],[2,3]);np.testing.assert_array_equal(restore_maps(flatten_maps(a)),a)
        with self.assertRaises(ValueError):cell_indices([91],[0])
    def test_iso_year_week53(self):
        a=calendar_array(['2019-12-30','2020-12-28','2021-01-04']);np.testing.assert_array_equal(a[:,0],[2020,2020,2021])
        phase=2*np.pi*np.array([1,53,1])/53;np.testing.assert_allclose(a[:,1:],np.column_stack((np.sin(phase),np.cos(phase))),atol=1e-7)
        self.assertLess(np.linalg.norm(a[1,1:]-a[2,1:]),.12)
        with self.assertRaises(ValueError):calendar_array(['2021-01-05'])
    def test_random_split_reproducible_and_fold_safe(self):
        first=splits(100,seed=42);second=splits(100,seed=42)
        self.assertEqual(first,second);self.assertEqual(len(first['development']),80);self.assertEqual(len(first['final_test']),20)
        self.assertFalse(set(first['development'])&set(first['final_test']))
        for fold in first['folds']:
            self.assertTrue(set(fold['train']).issubset(first['development']))
            self.assertTrue(set(fold['validation']).issubset(first['development']))
            self.assertLess(max(fold['train']),min(fold['validation']))
    def test_raw_transform_train_only_year_future_and_serialization(self):
        dates=['2019-12-30','2021-01-04','2026-01-05'];X=np.zeros((3,90,180,5),np.float32);X[...,0]=2;X[...,3]=.2
        scaler=Q3Scaler().fit(X,dates,[0,1]);np.testing.assert_array_equal(scaler.transform(X),X);self.assertEqual(scaler.parameters['year_mean'],2020.5)
        self.assertEqual(scaler.calendar_inputs(dates)[2,0],11.)
        np.testing.assert_array_equal(scaler.calendar_inputs(dates)[:,1:],calendar_array(dates)[:,1:])
        p=self.root/'state.json';scaler.save(p);self.assertEqual(Q3Scaler.load(p).to_dict(),scaler.to_dict())
        d=json.loads(p.read_text());d['condition']='c0-raw__calendar-off';p.write_text(json.dumps(d))
        with self.assertRaises(ValueError):Q3Scaler.load(p)
    def test_constant_year_invalid_indices_and_inactive_channels(self):
        X=np.zeros((2,90,180,5),np.float32);dates=['2020-01-06','2021-01-04'];s=Q3Scaler().fit(X,dates,[0]);self.assertEqual(s.calendar_inputs(dates)[1,0],1.)
        for ix in ([],[0,0],[-1],[2],[.5]):
            with self.assertRaises(ValueError):Q3Scaler().fit(X,dates,ix)
        for channel in (1,2):
            a=X.copy();a[...,channel]=1
            with self.assertRaises(ValueError):s.transform(a)
    def test_counts_x_duplicates_invalid_and_partial_boundary(self):
        counts,weeks,a=aggregate(source(self.root));self.assertEqual(a['valid_records'],123);self.assertEqual(a['duplicate_identifier_rows'],1)
        self.assertEqual(a['invalid_dates'],1);self.assertEqual(a['invalid_coordinates'],1);self.assertEqual(a['other_species_records'],1)
        self.assertEqual(a['pre_cutoff_valid_records'],2);self.assertEqual(a['analysis_start_week'],'2000-01-03/2000-01-09')
        self.assertGreaterEqual(a['x_records'],3);self.assertEqual(a['partial_boundary_weeks'],['2001-02-26']);self.assertEqual(len(weeks),60)
        self.assertEqual(sum(int(v.sum()) for v in counts.values()),123)
    def test_base_interface_lag_raw_targets_and_model_adapters(self):
        p=self.prep();self.assertIsInstance(p,PreparationModule);self.assertEqual(p.X.shape,(59,90,180,5));self.assertEqual(p.y.shape,(59,16200))
        self.assertEqual(str(p.dates[0].date()),'2000-01-10');self.assertEqual(p.X[0,:,:,0].sum(),3)
        np.testing.assert_array_equal(p.y.sum(axis=1),2);np.testing.assert_array_equal(flatten_maps(p.X[1:,:,:,0]),p.y[:-1])
        inputs=p.model_inputs([0,1]);self.assertEqual(inputs['geographic'].shape,(2,5,90,180));self.assertEqual(inputs['calendar'].shape,(2,3));self.assertTrue(inputs['calendar_enabled'])
        self.assertTrue(inputs['geographic'].flags.c_contiguous);self.assertEqual(p.tensor_to_df(p.y[0],year=2020,week=1).Count.sum(),2)
        self.assertNotIn('torch',sys.modules);self.assertNotIn('keras',sys.modules)
    def test_missing_week_never_bridged_or_zero_filled(self):
        p=self.prep(20);self.assertEqual(len(p.X),38);self.assertIn('2000-05-22',p.manifest['sources']['ebird']['audit']['missing_reporting_weeks'])
        self.assertTrue(((pd.to_datetime(p.lineage.target_week_start)-pd.to_datetime(p.lineage.previous_bird_week_start)).dt.days==7).all())
    def test_folds_default_state_cache_and_targets_unchanged(self):
        p=self.prep();original=p.scaler.to_dict();f=p.split['folds'][0];s=p.fit_scaler(f['train']);self.assertEqual(p.scaler.to_dict(),original)
        X,y=p.as_numpy(f['validation'],scaler=s);np.testing.assert_array_equal(X,p.X[f['validation']]);np.testing.assert_array_equal(y,p.y[f['validation']])
        self.assertEqual(len(p.training_set()[0]),47);self.assertEqual(len(p.test_set()[0]),12)
        self.assertEqual(p.split['split_method'],'random_week_holdout');self.assertEqual(p.split['seed'],42)
        self.assertFalse(set(p.split['development'])&set(p.split['final_test']))
        for fold in p.split['folds']:
            self.assertTrue(set(fold['train']).issubset(p.split['development']))
            self.assertTrue(set(fold['validation']).issubset(p.split['development']))
        cached=PreviousWeekPreparation(ebird_csv=self.root/'birds.csv',cache_dir=self.root/'cache').prepare();np.testing.assert_array_equal(cached.X,p.X)
        self.assertEqual(cached.split,p.split)
        self.assertTrue((pd.to_datetime(p.lineage.target_week_start)>=pd.Timestamp('2000-01-03')).all())
    def test_unknown_species_clear_error(self):
        with self.assertRaisesRegex(ValueError,'No valid records'):aggregate(source(self.root),scientific_name='Unknown')
    def test_cli_export(self):
        out=self.root/'export';r=subprocess.run([sys.executable,'-m','examples.prepare_q3','--ebird-csv',str(source(self.root)),'--cache-dir',str(self.root/'cache'),'--output-dir',str(out)],cwd=Path(__file__).resolve().parents[1],check=True,text=True,capture_output=True)
        self.assertIn('No CNN executed',r.stdout);self.assertEqual(np.load(out/'geographic.npy').shape,(59,90,180,5));self.assertEqual(np.load(out/'calendar.npy').shape,(59,3))
        np.testing.assert_array_equal(np.load(out/'targets.npy').sum(axis=1),2);self.assertTrue(json.loads((out/'model_settings.json').read_text())['calendar_enabled'])

if __name__=='__main__':unittest.main()
