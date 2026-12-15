import json
import streamlit as st
import plotly.express as px
from sqlalchemy import text
from database.connection import get_engine
from config import ARTIFACT_DIR, MEDIUM_THRESHOLD, HIGH_THRESHOLD
from src.ai_assistant.rules import answer

st.set_page_config(page_title="MediTrack AI", page_icon="🏥", layout="wide")
st.title("MediTrack AI")
st.caption("Research dashboard · Historical diabetes encounter cohort · Experimental, not for clinical decisions")
page = st.sidebar.radio("Workspace", ["Executive Overview", "Patient Analytics", "Readmission Prediction", "Explainable AI", "SQL Analytics", "AI Insights Assistant", "Model Performance"])

@st.cache_data(ttl=60)
def fetch(sql):
    with get_engine().connect() as c:
        return __import__('pandas').read_sql(text(sql), c)

def show_error(error): st.error(f"Could not load database results: {error}. Configure DATABASE_URL and run scripts/prepare_data.py.")

if page in ["Executive Overview", "AI Insights Assistant"]:
    try:
        overview=fetch("SELECT COUNT(*) encounters, AVG(readmitted_30d::int) readmission_rate, AVG(time_in_hospital) avg_length_of_stay FROM encounters").iloc[0].to_dict()
        ages=fetch("SELECT p.age_group, COUNT(*) encounters, AVG(e.readmitted_30d::int) readmission_rate FROM encounters e JOIN patients p USING(patient_id) GROUP BY 1 ORDER BY 3 DESC").to_dict('records')
    except Exception as e: overview=None; ages=[]; show_error(e)
    if page == "Executive Overview" and overview:
        try: high_count=int(fetch("SELECT COUNT(*) AS count FROM readmission_predictions WHERE risk_category='High'").iloc[0]["count"])
        except Exception: high_count=0
        a,b,c,d=st.columns(4); a.metric("Encounters",f"{int(overview['encounters']):,}"); b.metric("30-day readmission",f"{float(overview['readmission_rate']):.1%}"); c.metric("Mean stay",f"{float(overview['avg_length_of_stay']):.1f} days"); d.metric("Saved high-risk estimates",f"{high_count:,}")
        if ages: st.plotly_chart(px.bar(ages,x="age_group",y="readmission_rate",title="Observed readmission rate by age group"),use_container_width=True)
        st.info("Historical measures are descriptive, not clinical evidence.")
    elif page == "AI Insights Assistant":
        q=st.text_input("Ask about the cohort",placeholder="Which age group has the highest observed rate?")
        if st.button("Summarize") and q: st.write(answer(q,overview,ages))
elif page == "Patient Analytics":
    try:
        for title,sql in [("Age groups","SELECT p.age_group, COUNT(*) encounters, AVG(e.readmitted_30d::int) readmission_rate FROM encounters e JOIN patients p USING(patient_id) GROUP BY 1"),("Admission type","SELECT admission_type_id, COUNT(*) encounters, AVG(readmitted_30d::int) readmission_rate FROM encounters GROUP BY 1"),("Discharge disposition","SELECT discharge_disposition_id, COUNT(*) encounters, AVG(readmitted_30d::int) readmission_rate FROM encounters GROUP BY 1")]:
            st.subheader(title); st.dataframe(fetch(sql),use_container_width=True)
        st.subheader("Most frequent diagnoses"); st.dataframe(fetch("SELECT diagnosis_code, COUNT(*) encounters, AVG(e.readmitted_30d::int) readmission_rate FROM diagnoses d JOIN encounters e USING(encounter_id) GROUP BY 1 ORDER BY 2 DESC LIMIT 20"),use_container_width=True)
    except Exception as e: show_error(e)
elif page == "Readmission Prediction":
    st.warning("Experimental research output only. Not a diagnosis or clinical decision. Enter encounter features from the training schema.")
    model_path=ARTIFACT_DIR/"pipeline.joblib"
    if not model_path.exists(): st.info("Train a model with python scripts/train_model.py first.")
    else:
        import joblib, pandas as pd
        from src.explainability.attribution import explain
        pipe=joblib.load(model_path); feature_names=list(pipe.feature_names_in_)
        categorical=set(pipe.named_steps["preprocess"].transformers_[1][2])
        vals={}
        for name in feature_names:
            if name in categorical: vals[name]=st.text_input(name,"Unknown")
            else: vals[name]=st.number_input(name,value=0)
        if st.button("Estimate risk"):
            prob=float(pipe.predict_proba(pd.DataFrame([vals]))[0,1]); cat="High" if prob>=HIGH_THRESHOLD else "Medium" if prob>=MEDIUM_THRESHOLD else "Low"
            st.metric("Estimated probability",f"{prob:.1%}",cat); st.write("Consider reviewing routine discharge follow-up processes. This is not patient-specific medical advice.")
            try:
                from src.predictions.service import persist_prediction
                persist_prediction(prob,cat); st.success("Score and model provenance saved. Entered feature values were not saved.")
            except Exception as e: st.info(f"Prediction remains visible but could not be saved to PostgreSQL: {e}")
            attribution=explain(pipe,pd.DataFrame([vals]))
            if attribution: st.subheader("Top model associations"); st.dataframe(sorted(attribution,key=lambda x:abs(x[1]),reverse=True)[:5],use_container_width=True)
elif page == "Explainable AI":
    f=ARTIFACT_DIR/"metrics.json"
    st.write("Explanations describe model associations, not causes. Individual attribution is shown after a prediction; SHAP is attempted when installed and supported.")
    if f.exists():
        try:
            import joblib, pandas as pd
            pipe=joblib.load(ARTIFACT_DIR/"pipeline.joblib")
            st.caption("Global model weights for linear models; tree models require SHAP or permutation attribution.")
            model=pipe.named_steps["model"]; names=pipe.named_steps["preprocess"].get_feature_names_out()
            if hasattr(model,"feature_importances_"):
                st.plotly_chart(px.bar(x=model.feature_importances_,y=names,orientation="h",labels={"x":"Importance","y":"Feature"},title="Global feature importance"),use_container_width=True)
            elif hasattr(model,"coef_"):
                st.plotly_chart(px.bar(x=model.coef_[0],y=names,orientation="h",labels={"x":"Coefficient","y":"Feature"},title="Global logistic regression coefficients"),use_container_width=True)
        except Exception as e: st.info(f"Could not display global attribution: {e}")
elif page == "SQL Analytics":
    st.caption("Fixed, parameter-free analytical queries from sql/analytical_queries.sql")
    try: st.dataframe(fetch("SELECT admission_type_id, discharge_disposition_id, COUNT(*) encounters, AVG(readmitted_30d::int) readmission_rate FROM encounters GROUP BY 1,2 ORDER BY 4 DESC LIMIT 100"),use_container_width=True)
    except Exception as e: show_error(e)
elif page == "Model Performance":
    f=ARTIFACT_DIR/"metrics.json"
    if f.exists():
        report=json.loads(f.read_text()); st.caption(f"Selected by grouped CV PR-AUC: {report['selected_model']} · test set: {report['test_rows']:,} patient-disjoint encounters")
        rows=[]
        for model,values in report["models"].items(): rows.append({"Model":model,**values["test"]})
        st.dataframe(__import__('pandas').DataFrame(rows).drop(columns="confusion_matrix"),use_container_width=True)
        chosen=report["models"][report["selected_model"]]["test"]
        st.subheader("Selected model confusion matrix at 0.50 threshold")
        st.dataframe(__import__('pandas').DataFrame(chosen["confusion_matrix"],index=["Actual negative","Actual positive"],columns=["Predicted negative","Predicted positive"]),use_container_width=True)
        curves=ARTIFACT_DIR/"curves.json"
        if curves.exists():
            c=json.loads(curves.read_text()); st.plotly_chart(px.line(x=c["roc"]["fpr"],y=c["roc"]["tpr"],labels={"x":"False positive rate","y":"True positive rate"},title="Selected model ROC curve (held-out patients)"),use_container_width=True)
            st.plotly_chart(px.line(x=c["pr"]["recall"],y=c["pr"]["precision"],labels={"x":"Recall","y":"Precision"},title="Selected model precision-recall curve (held-out patients)"),use_container_width=True)
        else: st.info("Run python scripts/evaluate_model.py to calculate held-out ROC and precision-recall curves.")
        with st.expander("Full evaluation report"): st.json(report)
    else: st.info("No model metrics yet. Run training; metrics appear only after an actual run.")
