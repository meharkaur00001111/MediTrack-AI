CREATE OR REPLACE VIEW v_readmission_overview AS
SELECT COUNT(*) AS encounters, AVG(readmitted_30d::int)::numeric(8,5) AS readmission_rate,
       AVG(time_in_hospital)::numeric(8,2) AS avg_length_of_stay FROM encounters;
CREATE OR REPLACE VIEW v_readmission_by_age AS
SELECT p.age_group, COUNT(*) AS encounters, AVG(e.readmitted_30d::int)::numeric(8,5) AS readmission_rate
FROM encounters e JOIN patients p USING(patient_id) GROUP BY p.age_group;
CREATE OR REPLACE VIEW v_readmission_by_disposition AS
SELECT discharge_disposition_id, COUNT(*) AS encounters, AVG(readmitted_30d::int)::numeric(8,5) AS readmission_rate
FROM encounters GROUP BY discharge_disposition_id;
CREATE OR REPLACE VIEW v_monthly_readmission AS
SELECT admission_month, COUNT(*) AS encounters, AVG(readmitted_30d::int)::numeric(8,5) AS readmission_rate
FROM encounters GROUP BY admission_month;
CREATE OR REPLACE VIEW v_medication_change AS
SELECT diabetes_medication_changed, COUNT(*) AS encounters, AVG(readmitted_30d::int)::numeric(8,5) AS readmission_rate
FROM encounters GROUP BY diabetes_medication_changed;
