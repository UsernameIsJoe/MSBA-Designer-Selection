import numpy as np
import pandas as pd
import pytest
from msba_dsp.research.capacity_proxy import features, SPECS, INTERACTION_CONTROLS


def frame():
    return pd.DataFrame(dict(selection_id=['a','a','b','b','c','c'],firm_id=['f','g']*3,original_firm_id=['f','g']*3,selection_date=pd.to_datetime(['2020-01-01']*4+['2021-01-01']*2),winner=[1,0,0,1,1,0]))


def profiles():
    return pd.DataFrame(dict(firm_id=['f','g'],staff_size=['51-200','11-50'],verification_status=['Verified','Unverified']))


def test_activity_excludes_same_date_and_future_outcomes():
    f=frame();a=features(f,profiles())
    assert a.recent_wins_log.iloc[:4].eq(0).all()
    assert a.recent_finals_log.iloc[:4].eq(0).all()
    assert np.isclose(a.recent_wins_log.iloc[4],np.log(2))
    assert np.isclose(a.recent_finals_log.iloc[4],np.log(3))
    changed=f.copy();changed.loc[4:,'winner']=[0,1]
    b=features(changed,profiles())
    np.testing.assert_array_equal(a.recent_wins_log,b.recent_wins_log)


def test_unknown_is_explicit_and_never_drops_choice_alternatives():
    a=features(frame(),profiles())
    assert len(a)==6
    assert a.size_unknown.tolist()==[0,1]*3
    assert not a.complete_staff_list.any()
    assert a.retrospective_staff_band.iloc[1]==''
    assert a.wins_x_mid.iloc[4]==a.recent_wins_log.iloc[4]
    assert a.wins_x_unknown.iloc[5]==a.recent_wins_log.iloc[5]


def test_pooled_staff_disagreement_fails():
    f=frame();f.loc[f.original_firm_id.eq('g'),'firm_id']='f'
    p=profiles();p['verification_status']='Verified';p.loc[1,'staff_size']='201-500'
    with pytest.raises(ValueError,match='Conflicting bands'):
        features(f,p)


def test_interactions_retain_main_effects():
    for interaction,main in INTERACTION_CONTROLS.items():
        assert set(SPECS[main])<set(SPECS[interaction])
