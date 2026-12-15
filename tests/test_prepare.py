import pandas as pd
from src.data.prepare import feature_frame

def test_feature_frame_excludes_identifier_and_target():
    df=pd.DataFrame({"encounter_id":[1],"patient_nbr":[9],"readmitted":["<30"],"readmitted_30d":[1],"discharge_disposition_id":[1],"age":["[50-60]"],"time_in_hospital":[3]})
    X,y=feature_frame(df)
    assert list(X.columns)==["age","time_in_hospital"]
    assert y.iloc[0]==1
