import pandas as pd
import numpy as np
from msba_dsp.research.project_experience import make_features


def sample(date):
    return pd.DataFrame(dict(selection_id=['target'],selection_date=pd.to_datetime([date]),selection_year=[pd.Timestamp(date).year],firm_id=['f'],original_firm_id=['f'],district=['Other'],school_name=['Other School']))


def status():
    return pd.DataFrame(dict(snapshot=['2019','2023'],msba_project_id=['123','123'],board_date=['2019-12-11','2023-06-21'],resolved_firm_id=['f','f'],program=['Core Program']*2,scope=['New Construction','Addition / Renovation'],district=['Town']*2,school=['Earlier School']*2))


def scale():
    return pd.DataFrame(dict(snapshot=['2019'],msba_project_id=['123'],enrollment=[500],area_sqft=[90000],construction_budget=[50000000]))


def test_future_and_availability_cutoff():
    before,_=make_features(sample('2020-01-01'),status(),scale())
    after,_=make_features(sample('2020-06-01'),status(),scale())
    assert before.source_projects.iloc[0]==0
    assert after.source_projects.iloc[0]==1
    assert after.new_count.iloc[0]>0
    assert after.renovation_count.iloc[0]==0


def test_repeat_snapshots_deduplicate_and_carry_prior_scale_forward():
    later,evidence=make_features(sample('2024-01-01'),status(),scale())
    assert later.source_projects.iloc[0]==1
    assert later.renovation_count.iloc[0]>0
    assert later.new_count.iloc[0]==0
    assert later.has_enrollment.iloc[0]==1
    assert np.isclose(later.max_enrollment.iloc[0],np.log1p(.5))
    assert evidence.iloc[-1].enrollment_evidence_snapshot=='2019'


def test_target_is_excluded_and_unobserved_is_flagged():
    f=sample('2024-01-01');f['district']='Town';f['school_name']='Earlier School'
    result,_=make_features(f,status(),scale())
    assert result.source_projects.iloc[0]==0
    assert result.has_enrollment.iloc[0]==0


def test_later_source_values_cannot_change_earlier_feature():
    s=status();a,_=make_features(sample('2022-01-01'),s,scale())
    s.loc[1,'scope']='New Construction';b,_=make_features(sample('2022-01-01'),s,scale())
    pd.testing.assert_series_equal(a.new_count,b.new_count)
    pd.testing.assert_series_equal(a.renovation_count,b.renovation_count)
