import pandas as pd
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA_PATH
from src.data.prepare import load_and_validate
from database.connection import get_engine, initialize_schema
from sqlalchemy.dialects.postgresql import insert as pg_insert

def insert_ignore(pd_table, conn, keys, data_iter):
    """Insert missing source records without deleting or replacing existing rows."""
    rows = [dict(zip(keys, row)) for row in data_iter]
    if not rows: return 0
    result = conn.execute(pg_insert(pd_table.table).values(rows).on_conflict_do_nothing())
    return result.rowcount

def main():
    df = load_and_validate(DATA_PATH)
    engine = get_engine(); initialize_schema(engine)
    patients = df[["patient_nbr","race","gender","age"]].drop_duplicates("patient_nbr").rename(columns={"patient_nbr":"patient_id","age":"age_group"})
    # Source records identify 130 hospitals but do not map encounters to a hospital ID.
    # Keep hospital_id NULL rather than fabricating a facility assignment.
    encounters = pd.DataFrame({
      "encounter_id":df.encounter_id,"patient_id":df.patient_nbr,
      # Nullable integer series keep pandas from binding these NULL columns as text.
      "hospital_id":pd.Series(pd.NA,index=df.index,dtype="Int64"),
      "admission_type_id":df.admission_type_id,"discharge_disposition_id":df.discharge_disposition_id,
      "admission_source_id":df.admission_source_id,"time_in_hospital":df.time_in_hospital,
      "num_lab_procedures":df.num_lab_procedures,"num_procedures":df.num_procedures,"num_medications":df.num_medications,
      "number_outpatient":df.number_outpatient,"number_emergency":df.number_emergency,"number_inpatient":df.number_inpatient,
      "number_diagnoses":df.number_diagnoses,"diabetes_medication_changed":df.change.eq("Ch"),
      "readmitted_30d":df.readmitted.eq("<30"),"readmission_label":df.readmitted,
      "admission_month":pd.Series(pd.NA,index=df.index,dtype="Int64")})
    with engine.begin() as conn:
        for table, data in [("patients",patients),("encounters",encounters)]:
            data.to_sql(table, conn, if_exists="append", index=False, method=insert_ignore, chunksize=1000)
    diagnosis_rows = pd.concat([df[["encounter_id",f"diag_{i}"]].rename(columns={f"diag_{i}":"diagnosis_code"}).assign(diagnosis_position=i) for i in (1,2,3)])
    diagnosis_rows.to_sql("diagnoses",engine,if_exists="append",index=False,chunksize=1000,method=insert_ignore)
    medcols=[c for c in ["metformin","repaglinide","nateglinide","chlorpropamide","glimepiride","acetohexamide","glipizide","glyburide","tolbutamide","pioglitazone","rosiglitazone","acarbose","miglitol","troglitazone","tolazamide","insulin","glyburide-metformin","glipizide-metformin","glimepiride-pioglitazone","metformin-rosiglitazone","metformin-pioglitazone"] if c in df]
    meds=df[["encounter_id"]+medcols].melt(id_vars="encounter_id",var_name="medication_name",value_name="medication_status")
    meds=meds[meds.medication_status.ne("No")]
    meds.to_sql("medications",engine,if_exists="append",index=False,chunksize=1000,method=insert_ignore)
    with engine.connect() as conn:
        total = conn.exec_driver_sql("SELECT COUNT(*) FROM encounters").scalar_one()
        print(f"Processed {len(encounters):,} source encounters; {total:,} total encounters are present in PostgreSQL.")
if __name__ == "__main__": main()
