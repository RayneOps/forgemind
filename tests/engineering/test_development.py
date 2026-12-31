"""Static, dynamic and historical development evidence have distinct contracts."""
import math
import sys
import zipfile
from pathlib import Path

import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"apps/api"))
from app.core.contracts import PRESETS,validate
from app.core.development import simulate
from app.core.package import export
from app.core.replay import replay


@pytest.mark.parametrize("index,measurement,expected",[
    (2,"output_V",2.5),(3,"final_m",3*math.exp(-2)),(4,"period_s",2.04099)
])
def test_development_case_and_archive(index,measurement,expected,tmp_path):
    d=PRESETS[index]
    result=simulate(d)
    assert result["metrics"][measurement]==pytest.approx(expected,abs=1e-5)
    assert result["numerical"]=="passed" and result["verdict"]=="not evaluated"
    path=tmp_path/"lab.zip"
    export(path,{"design":d.model_dump()},result,{})
    with zipfile.ZipFile(path) as z:
        assert ("trace.csv" in z.namelist())==(index!=2)
        assert "candidates.csv" not in z.namelist()
    assert replay(path)["model_id"]==d.model_id


@pytest.mark.parametrize("index,changes",[
    (2,{"top_kohm":0}),(3,{"damping_Ns_m":-1}),(3,{"duration_s":5000}),
    (4,{"angle_deg":170}),(4,{"gravity_m_s2":float("nan")}),
])
def test_development_range_checks(index,changes):
    with pytest.raises(ValueError):
        validate(PRESETS[index].model_dump()|changes)



@pytest.mark.parametrize("name,length,volume",[("original",80,22112),("revised",90,24232)])
def test_archived_build123d_files_reopen(name,length,volume):
    from app.core.geometry import reopen
    folder = Path(__file__).resolve().parents[2]/"docs/demo"
    result = reopen(PRESETS[0].model_copy(update={"length":length}),
                    folder/(name+".step"),folder/(name+".stl"))
    assert result["volume_mm3"]==pytest.approx(volume,abs=.01)
    assert result["closed"] and result["cavity_clear"] and result["floor_material"]
