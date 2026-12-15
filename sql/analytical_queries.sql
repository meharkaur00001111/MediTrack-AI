-- 1 Overall rate
SELECT AVG(readmitted_30d::int) AS readmission_rate FROM encounters;
-- 2 Age-group rates
SELECT p.age_group, AVG(e.readmitted_30d::int) rate FROM encounters e JOIN patients p USING(patient_id) GROUP BY 1 ORDER BY 2 DESC;
-- 3 Admission type
SELECT admission_type_id, COUNT(*) n, AVG(readmitted_30d::int) rate FROM encounters GROUP BY 1 ORDER BY 3 DESC;
-- 4 Diagnosis codes associated with readmission
SELECT d.diagnosis_code, COUNT(*) n, AVG(e.readmitted_30d::int) rate FROM diagnoses d JOIN encounters e USING(encounter_id) GROUP BY 1 HAVING COUNT(*)>=50 ORDER BY 3 DESC;
-- 5 Discharge disposition
SELECT discharge_disposition_id, COUNT(*) n, AVG(readmitted_30d::int) rate FROM encounters GROUP BY 1 ORDER BY 3 DESC;
-- 6 Length of stay by age
SELECT p.age_group, AVG(e.time_in_hospital) avg_days FROM encounters e JOIN patients p USING(patient_id) GROUP BY 1 ORDER BY 2 DESC;
-- 7 Monthly trends
SELECT admission_month, COUNT(*) n, AVG(readmitted_30d::int) rate FROM encounters WHERE admission_month IS NOT NULL GROUP BY 1 ORDER BY 1;
-- 8 Hospital rates are unavailable: source does not map encounters to facility IDs.
SELECT 'Unavailable: no encounter-level facility identifier in source' AS limitation;
-- 9 Medication changes
SELECT diabetes_medication_changed, COUNT(*) n, AVG(readmitted_30d::int) rate FROM encounters GROUP BY 1;
-- 10 Highest-risk recorded predictions
SELECT encounter_id, probability, risk_category FROM readmission_predictions ORDER BY probability DESC LIMIT 25;
-- 11 CTE: cohort risk by prior inpatient encounters
WITH bands AS (SELECT CASE WHEN number_inpatient=0 THEN '0' WHEN number_inpatient=1 THEN '1' ELSE '2+' END band, readmitted_30d FROM encounters)
SELECT band, COUNT(*) n, AVG(readmitted_30d::int) rate FROM bands GROUP BY band ORDER BY band;
-- 12 CTE: diagnosis-level rate and minimum volume
WITH dx AS (SELECT d.diagnosis_code, e.readmitted_30d FROM diagnoses d JOIN encounters e USING(encounter_id))
SELECT diagnosis_code, COUNT(*) n, AVG(readmitted_30d::int) rate FROM dx GROUP BY diagnosis_code HAVING COUNT(*)>=100 ORDER BY rate DESC;
-- 13 CTE and window: rank age groups within admission type
WITH grp AS (SELECT admission_type_id, p.age_group, COUNT(*) n, AVG(e.readmitted_30d::int) rate FROM encounters e JOIN patients p USING(patient_id) GROUP BY 1,2)
SELECT *, RANK() OVER(PARTITION BY admission_type_id ORDER BY rate DESC) risk_rank FROM grp;
-- 14 Window: rolling monthly readmission rate
WITH m AS (SELECT admission_month, AVG(readmitted_30d::int) rate FROM encounters WHERE admission_month IS NOT NULL GROUP BY 1)
SELECT admission_month, rate, AVG(rate) OVER(ORDER BY admission_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) rolling_3_period FROM m;
-- 15 Window: patient encounter sequence and following outcome (descriptive, not model feature)
SELECT patient_id, encounter_id, readmitted_30d, ROW_NUMBER() OVER(PARTITION BY patient_id ORDER BY encounter_id) encounter_sequence,
       LEAD(readmitted_30d) OVER(PARTITION BY patient_id ORDER BY encounter_id) next_recorded_readmission FROM encounters;
