-- ============================================================
-- HEALTHCARE ONTOLOGY ENGINE - COMPLETE SQL BACKUP
-- Databricks Hackbricks Demo Project
-- ============================================================
-- This file contains all SQL from the DataPrep notebook
-- Run cells sequentially to recreate the entire database
-- ============================================================

-- ============================================================
-- SECTION 1: ENVIRONMENT SETUP
-- ============================================================

-- Cell 3: Create Catalog and Schema
CREATE CATALOG IF NOT EXISTS hackathon;
CREATE SCHEMA IF NOT EXISTS hackathon.health_ontology;

-- ============================================================
-- SECTION 2: MOCK HEALTHCARE DATA
-- ============================================================

-- Cell 5: Patients Table
CREATE OR REPLACE TABLE hackathon.health_ontology.patients (
  patient_id STRING,
  patient_name STRING,
  age INT,
  gender STRING,
  city STRING
);

INSERT INTO hackathon.health_ontology.patients VALUES
('P001','Aarav',67,'M','Delhi'),
('P002','Meera',54,'F','Mumbai'),
('P003','Rohan',71,'M','Bengaluru'),
('P004','Isha',43,'F','Chennai'),
('P005','Vikram',62,'M','Hyderabad');

-- Cell 6: Providers Table
CREATE OR REPLACE TABLE hackathon.health_ontology.providers (
  provider_id STRING,
  provider_name STRING,
  specialty STRING
);

INSERT INTO hackathon.health_ontology.providers VALUES
('PR01','Dr. Shah','Cardiology'),
('PR02','Dr. Menon','Endocrinology'),
('PR03','Dr. Rao','General Medicine');

-- Cell 7: Encounters Table
CREATE OR REPLACE TABLE hackathon.health_ontology.encounters (
  encounter_id STRING,
  patient_id STRING,
  provider_id STRING,
  encounter_date DATE,
  encounter_type STRING
);

INSERT INTO hackathon.health_ontology.encounters VALUES
('E001','P001','PR01','2026-01-10','ER'),
('E002','P001','PR01','2026-02-05','FollowUp'),
('E003','P002','PR02','2026-02-15','OPD'),
('E004','P003','PR03','2026-02-18','ER'),
('E005','P003','PR03','2026-03-02','FollowUp'),
('E006','P003','PR03','2026-03-10','OPD'),
('E007','P005','PR01','2026-03-12','ER');

-- Cell 8: Diagnoses Table
CREATE OR REPLACE TABLE hackathon.health_ontology.diagnoses (
  diagnosis_id STRING,
  encounter_id STRING,
  diagnosis_code STRING,
  diagnosis_name STRING
);

INSERT INTO hackathon.health_ontology.diagnoses VALUES
('D001','E001','I10','Hypertension'),
('D002','E002','I50','Heart Failure'),
('D003','E003','E11','Type 2 Diabetes'),
('D004','E004','J18','Pneumonia'),
('D005','E005','J18','Pneumonia'),
('D006','E006','R06','Shortness of Breath'),
('D007','E007','I20','Angina');

-- Cell 9: Medications Table
CREATE OR REPLACE TABLE hackathon.health_ontology.medications (
  med_id STRING,
  patient_id STRING,
  drug_name STRING,
  start_date DATE
);

INSERT INTO hackathon.health_ontology.medications VALUES
('M001','P001','Furosemide','2026-02-05'),
('M002','P002','Metformin','2026-02-15'),
('M003','P003','Azithromycin','2026-02-18'),
('M004','P005','Aspirin','2026-03-12');

-- Cell 10: Lab Results Table
CREATE OR REPLACE TABLE hackathon.health_ontology.lab_results (
  lab_id STRING,
  patient_id STRING,
  test_name STRING,
  result_value DOUBLE,
  result_date DATE
);

INSERT INTO hackathon.health_ontology.lab_results VALUES
('L001','P001','BNP',950,'2026-02-05'),
('L002','P002','HbA1c',8.7,'2026-02-15'),
('L003','P003','WBC',17000,'2026-02-18'),
('L004','P003','OxygenSat',88,'2026-03-02'),
('L005','P005','Troponin',0.7,'2026-03-12');

-- ============================================================
-- SECTION 3: ONTOLOGY INFRASTRUCTURE
-- ============================================================

-- Cell 12: Create Ontology Tables
CREATE OR REPLACE TABLE hackathon.health_ontology.ontology_terms (
  term_id STRING,
  term_name STRING,
  term_type STRING,
  parent_term_id STRING,
  description STRING
);

CREATE OR REPLACE TABLE hackathon.health_ontology.ontology_relationships (
  src_term_id STRING,
  dst_term_id STRING,
  relationship_type STRING
);

CREATE OR REPLACE TABLE hackathon.health_ontology.ontology_annotations (
  source_table STRING,
  source_column STRING,
  mapped_term_id STRING,
  confidence DOUBLE
);

CREATE OR REPLACE TABLE hackathon.health_ontology.ontology_instances (
  instance_id STRING,
  term_id STRING,
  source_table STRING,
  source_key STRING
);

CREATE OR REPLACE TABLE hackathon.health_ontology.inferred_relationships (
  src_instance STRING,
  dst_instance STRING,
  relationship_type STRING,
  confidence DOUBLE,
  reason STRING
);

CREATE OR REPLACE TABLE hackathon.health_ontology.llm_explanations (
  patient_id STRING,
  explanation STRING,
  generated_at TIMESTAMP
);

-- ============================================================
-- SECTION 4: POPULATE ONTOLOGY TERMS
-- ============================================================

-- Cell 14: Insert Ontology Terms and Hierarchy
TRUNCATE TABLE hackathon.health_ontology.ontology_terms;
INSERT INTO hackathon.health_ontology.ontology_terms VALUES
('T1','Patient','Entity',NULL,'Person receiving care'),
('T2','Encounter','Event','T10','Clinical visit'),
('T3','Diagnosis','Entity','T11','Medical condition'),
('T4','Medication','Entity','T12','Treatment'),
('T5','LabTest','Entity','T13','Clinical measurement'),
('T6','Provider','Entity',NULL,'Healthcare provider'),
('T7','ReadmissionRisk','Outcome',NULL,'Risk of readmission'),

('T10','ClinicalEvent','Category',NULL,'Clinical event'),
('T11','ClinicalCondition','Category',NULL,'Clinical condition'),
('T12','Treatment','Category',NULL,'Treatment category'),
('T13','ClinicalMeasurement','Category',NULL,'Clinical measurement category');

-- Cell 15: Insert Ontology Relationships
INSERT INTO hackathon.health_ontology.ontology_relationships VALUES
('T1','T2','HAS_ENCOUNTER'),
('T2','T3','RESULTED_IN'),
('T1','T4','RECEIVED'),
('T1','T5','HAS_LAB_RESULT'),
('T1','T7','AT_RISK_FOR'),
('T6','T1','TREATS'),
('T3','T11','IS_A'),
('T4','T12','IS_A'),
('T5','T13','IS_A');

-- ============================================================
-- SECTION 5: SEMANTIC ANNOTATIONS
-- ============================================================

-- Cell 17: Add Semantic Annotations
TRUNCATE TABLE hackathon.health_ontology.ontology_annotations;
INSERT INTO hackathon.health_ontology.ontology_annotations VALUES
('patients',NULL,'T1',0.95),
('encounters',NULL,'T2',0.95),
('diagnoses',NULL,'T3',0.95),
('medications',NULL,'T4',0.95),
('lab_results',NULL,'T5',0.95),
('providers',NULL,'T6',0.95),

('patients','patient_id','T1',0.90),
('encounters','encounter_id','T2',0.90),
('diagnoses','diagnosis_name','T3',0.90),
('medications','drug_name','T4',0.90),
('lab_results','test_name','T5',0.90),
('providers','provider_id','T6',0.90);

-- ============================================================
-- SECTION 6: MATERIALIZE ONTOLOGY INSTANCES
-- ============================================================

-- Cell 19: Materialize Ontology Instances
TRUNCATE TABLE hackathon.health_ontology.ontology_instances;

INSERT INTO hackathon.health_ontology.ontology_instances
SELECT patient_id, 'T1', 'patients', patient_id
FROM hackathon.health_ontology.patients;

INSERT INTO hackathon.health_ontology.ontology_instances
SELECT encounter_id, 'T2', 'encounters', encounter_id
FROM hackathon.health_ontology.encounters;

INSERT INTO hackathon.health_ontology.ontology_instances
SELECT diagnosis_id, 'T3', 'diagnoses', diagnosis_id
FROM hackathon.health_ontology.diagnoses;

INSERT INTO hackathon.health_ontology.ontology_instances
SELECT med_id, 'T4', 'medications', med_id
FROM hackathon.health_ontology.medications;

INSERT INTO hackathon.health_ontology.ontology_instances
SELECT lab_id, 'T5', 'lab_results', lab_id
FROM hackathon.health_ontology.lab_results;

INSERT INTO hackathon.health_ontology.ontology_instances
SELECT provider_id, 'T6', 'providers', provider_id
FROM hackathon.health_ontology.providers;

-- ============================================================
-- SECTION 7: BUILD KNOWLEDGE GRAPH
-- ============================================================

-- Cell 21: Build Patient Journey Edges
TRUNCATE TABLE hackathon.health_ontology.inferred_relationships;

INSERT INTO hackathon.health_ontology.inferred_relationships
SELECT
  e.patient_id,
  e.encounter_id,
  'HAS_ENCOUNTER',
  1.0,
  'Direct foreign key from encounters.patient_id'
FROM hackathon.health_ontology.encounters e;

INSERT INTO hackathon.health_ontology.inferred_relationships
SELECT
  e.encounter_id,
  d.diagnosis_id,
  'RESULTED_IN',
  1.0,
  'Direct foreign key from diagnoses.encounter_id'
FROM hackathon.health_ontology.encounters e
JOIN hackathon.health_ontology.diagnoses d
  ON e.encounter_id = d.encounter_id;

INSERT INTO hackathon.health_ontology.inferred_relationships
SELECT
  m.patient_id,
  m.med_id,
  'RECEIVED',
  1.0,
  'Direct foreign key from medications.patient_id'
FROM hackathon.health_ontology.medications m;

INSERT INTO hackathon.health_ontology.inferred_relationships
SELECT
  l.patient_id,
  l.lab_id,
  'HAS_LAB_RESULT',
  1.0,
  'Direct foreign key from lab_results.patient_id'
FROM hackathon.health_ontology.lab_results l;

INSERT INTO hackathon.health_ontology.inferred_relationships
SELECT
  e.provider_id,
  e.patient_id,
  'TREATS',
  1.0,
  'Direct foreign key from encounters.provider_id'
FROM hackathon.health_ontology.encounters e;

-- ============================================================
-- SECTION 8: PATIENT RISK SCORING
-- ============================================================

-- Cell 23: Create Patient Risk Signals
CREATE OR REPLACE TABLE hackathon.health_ontology.patient_risk_signals AS
WITH encounter_counts AS (
  SELECT patient_id, COUNT(*) AS encounter_count
  FROM hackathon.health_ontology.encounters
  GROUP BY patient_id
),
lab_flags AS (
  SELECT
    patient_id,
    MAX(CASE WHEN test_name = 'BNP' AND result_value > 400 THEN 1 ELSE 0 END) AS high_bnp,
    MAX(CASE WHEN test_name = 'HbA1c' AND result_value > 8 THEN 1 ELSE 0 END) AS high_hba1c,
    MAX(CASE WHEN test_name = 'WBC' AND result_value > 12000 THEN 1 ELSE 0 END) AS high_wbc,
    MAX(CASE WHEN test_name = 'OxygenSat' AND result_value < 90 THEN 1 ELSE 0 END) AS low_oxygen,
    MAX(CASE WHEN test_name = 'Troponin' AND result_value > 0.4 THEN 1 ELSE 0 END) AS high_troponin
  FROM hackathon.health_ontology.lab_results
  GROUP BY patient_id
)
SELECT
  p.patient_id,
  p.patient_name,
  COALESCE(e.encounter_count,0) AS encounter_count,
  COALESCE(l.high_bnp,0) AS high_bnp,
  COALESCE(l.high_hba1c,0) AS high_hba1c,
  COALESCE(l.high_wbc,0) AS high_wbc,
  COALESCE(l.low_oxygen,0) AS low_oxygen,
  COALESCE(l.high_troponin,0) AS high_troponin,
  (
    CASE WHEN COALESCE(e.encounter_count,0) > 2 THEN 2 ELSE 0 END +
    COALESCE(l.high_bnp,0) +
    COALESCE(l.high_hba1c,0) +
    COALESCE(l.high_wbc,0) +
    COALESCE(l.low_oxygen,0) +
    COALESCE(l.high_troponin,0)
  ) AS risk_score,
  CASE
    WHEN (
      CASE WHEN COALESCE(e.encounter_count,0) > 2 THEN 2 ELSE 0 END +
      COALESCE(l.high_bnp,0) +
      COALESCE(l.high_hba1c,0) +
      COALESCE(l.high_wbc,0) +
      COALESCE(l.low_oxygen,0) +
      COALESCE(l.high_troponin,0)
    ) >= 3 THEN 'HIGH'
    WHEN (
      CASE WHEN COALESCE(e.encounter_count,0) > 2 THEN 2 ELSE 0 END +
      COALESCE(l.high_bnp,0) +
      COALESCE(l.high_hba1c,0) +
      COALESCE(l.high_wbc,0) +
      COALESCE(l.low_oxygen,0) +
      COALESCE(l.high_troponin,0)
    ) >= 1 THEN 'MEDIUM'
    ELSE 'LOW'
  END AS risk_level
FROM hackathon.health_ontology.patients p
LEFT JOIN encounter_counts e ON p.patient_id = e.patient_id
LEFT JOIN lab_flags l ON p.patient_id = l.patient_id;

-- Cell 24: Link Risk to Ontology
INSERT INTO hackathon.health_ontology.inferred_relationships
SELECT
  patient_id,
  'T7',
  'AT_RISK_FOR',
  CASE risk_level WHEN 'HIGH' THEN 0.90 WHEN 'MEDIUM' THEN 0.70 ELSE 0.50 END,
  CONCAT('Risk score = ', CAST(risk_score AS STRING), ', risk level = ', risk_level)
FROM hackathon.health_ontology.patient_risk_signals
WHERE risk_level IN ('HIGH','MEDIUM');

-- Cell 25: Populate LLM Explanations
TRUNCATE TABLE hackathon.health_ontology.llm_explanations;

INSERT INTO hackathon.health_ontology.llm_explanations VALUES
('P001',
 'Patient shows high readmission risk due to frequent encounters and elevated BNP, indicating possible heart failure instability. Recommended action: schedule cardiology follow-up.',
 current_timestamp()),

('P003',
 'Patient has elevated risk driven by repeated visits, high WBC, and low oxygen, suggesting unresolved infection or respiratory issue. Recommended action: reassess infection and oxygen therapy.',
 current_timestamp()),

('P005',
 'Patient has moderate cardiac risk indicated by elevated troponin and emergency visit. Recommended action: immediate cardiology evaluation.',
 current_timestamp());

-- ============================================================
-- SECTION 9: AGENTIC AI BOOKING SYSTEM
-- ============================================================

-- Cell 27: Create Appointment Booking Tables
CREATE OR REPLACE TABLE hackathon.health_ontology.appointment_recommendations (
  recommendation_id STRING,
  patient_id STRING,
  patient_name STRING,
  appointment_type STRING,
  specialty STRING,
  priority STRING,
  reason STRING,
  recommended_by STRING,
  created_at TIMESTAMP,
  status STRING
);

CREATE OR REPLACE TABLE hackathon.health_ontology.appointment_bookings (
  booking_id STRING,
  recommendation_id STRING,
  patient_id STRING,
  patient_name STRING,
  appointment_type STRING,
  specialty STRING,
  appointment_date DATE,
  appointment_time STRING,
  provider_id STRING,
  status STRING,
  approved_by STRING,
  approved_at TIMESTAMP,
  notes STRING
);

-- Cell 28: AI Agent - Generate Appointment Recommendations
TRUNCATE TABLE hackathon.health_ontology.appointment_recommendations;

-- High-risk cardiac patients → Cardiology Lab Tests
INSERT INTO hackathon.health_ontology.appointment_recommendations
SELECT
  CONCAT('REC_', patient_id, '_CARDIO'),
  r.patient_id,
  r.patient_name,
  'Lab Test',
  'Cardiology',
  'HIGH',
  CONCAT('Patient has risk score ', r.risk_score, 
    CASE WHEN r.high_bnp = 1 THEN ', elevated BNP (heart failure marker)' ELSE '' END,
    CASE WHEN r.high_troponin = 1 THEN ', elevated troponin (cardiac damage)' ELSE '' END,
    '. Recommend echocardiogram and BNP retest.'),
  'AI_AGENT',
  current_timestamp(),
  'PENDING_APPROVAL'
FROM hackathon.health_ontology.patient_risk_signals r
WHERE r.risk_level = 'HIGH' AND (r.high_bnp = 1 OR r.high_troponin = 1);

-- Respiratory issues → Pulmonology Therapy
INSERT INTO hackathon.health_ontology.appointment_recommendations
SELECT
  CONCAT('REC_', patient_id, '_PULMO'),
  r.patient_id,
  r.patient_name,
  'Therapy Session',
  'Pulmonology',
  CASE WHEN r.low_oxygen = 1 THEN 'HIGH' ELSE 'MEDIUM' END,
  CONCAT('Patient has risk score ', r.risk_score,
    CASE WHEN r.low_oxygen = 1 THEN ', low oxygen saturation (<90%)' ELSE '' END,
    CASE WHEN r.high_wbc = 1 THEN ', elevated WBC (infection indicator)' ELSE '' END,
    '. Recommend pulmonary function test and oxygen therapy.'),
  'AI_AGENT',
  current_timestamp(),
  'PENDING_APPROVAL'
FROM hackathon.health_ontology.patient_risk_signals r
WHERE r.risk_level IN ('HIGH', 'MEDIUM') AND (r.low_oxygen = 1 OR r.high_wbc = 1);

-- Diabetes patients → Endocrinology Lab Tests
INSERT INTO hackathon.health_ontology.appointment_recommendations
SELECT
  CONCAT('REC_', patient_id, '_ENDO'),
  r.patient_id,
  r.patient_name,
  'Lab Test',
  'Endocrinology',
  CASE WHEN r.high_hba1c = 1 THEN 'HIGH' ELSE 'MEDIUM' END,
  CONCAT('Patient has risk score ', r.risk_score,
    CASE WHEN r.high_hba1c = 1 THEN ', HbA1c >8% (uncontrolled diabetes)' ELSE '' END,
    '. Recommend HbA1c retest and diabetes management review.'),
  'AI_AGENT',
  current_timestamp(),
  'PENDING_APPROVAL'
FROM hackathon.health_ontology.patient_risk_signals r
WHERE r.risk_level IN ('HIGH', 'MEDIUM') AND r.high_hba1c = 1;

-- Cell 29: View Generated Recommendations
SELECT 
  recommendation_id,
  patient_name,
  appointment_type,
  specialty,
  priority,
  reason,
  status,
  created_at
FROM hackathon.health_ontology.appointment_recommendations
ORDER BY 
  CASE priority WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 ELSE 3 END,
  created_at DESC;

-- ============================================================
-- END OF SQL BACKUP
-- ============================================================
-- Database Schema Summary:
-- - 6 Healthcare Tables (patients, providers, encounters, diagnoses, medications, lab_results)
-- - 6 Ontology Tables (terms, relationships, annotations, instances, inferred_relationships, llm_explanations)
-- - 2 Booking Tables (appointment_recommendations, appointment_bookings)
-- - 12 Ontology Terms (T1-T7, T10-T13)
-- - 9 Ontology Relationships
-- - 5 Patients with varying risk profiles
-- ============================================================