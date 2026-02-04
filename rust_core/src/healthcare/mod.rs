//! Healthcare & Biology Module
//!
//! Patient record management, treatment planning, symptom analysis,
//! drug interaction checking, and clinical decision support.

use serde::{Deserialize, Serialize};
use chrono::{DateTime, Utc};
use uuid::Uuid;

// ─── Core Types ───────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Patient {
    pub id: String,
    pub name: String,
    pub age: u16,
    pub sex: BiologicalSex,
    pub blood_type: Option<BloodType>,
    pub conditions: Vec<Condition>,
    pub medications: Vec<Medication>,
    pub allergies: Vec<String>,
    pub vitals: Option<Vitals>,
    pub created_at: DateTime<Utc>,
    pub updated_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub enum BiologicalSex {
    Male,
    Female,
    Intersex,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub enum BloodType {
    APositive, ANegative,
    BPositive, BNegative,
    ABPositive, ABNegative,
    OPositive, ONegative,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Condition {
    pub icd_code: String,
    pub name: String,
    pub severity: Severity,
    pub diagnosed_at: DateTime<Utc>,
    pub status: ConditionStatus,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum Severity {
    Mild,
    Moderate,
    Severe,
    Critical,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum ConditionStatus {
    Active,
    Managed,
    Resolved,
    Chronic,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Medication {
    pub name: String,
    pub dosage: String,
    pub frequency: String,
    pub route: String,
    pub prescribed_at: DateTime<Utc>,
    pub active: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Vitals {
    pub heart_rate_bpm: Option<u16>,
    pub systolic_bp: Option<u16>,
    pub diastolic_bp: Option<u16>,
    pub temperature_c: Option<f32>,
    pub spo2_percent: Option<f32>,
    pub respiratory_rate: Option<u16>,
    pub recorded_at: DateTime<Utc>,
}

// ─── Treatment ────────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Treatment {
    pub id: String,
    pub patient_id: String,
    pub condition: String,
    pub plan: TreatmentPlan,
    pub status: TreatmentStatus,
    pub notes: Vec<ClinicalNote>,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TreatmentPlan {
    pub medications: Vec<Medication>,
    pub procedures: Vec<Procedure>,
    pub follow_up_days: u32,
    pub lifestyle_recommendations: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Procedure {
    pub name: String,
    pub cpt_code: Option<String>,
    pub description: String,
    pub urgency: Severity,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum TreatmentStatus {
    Proposed,
    Active,
    Completed,
    Discontinued,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ClinicalNote {
    pub author: String,
    pub content: String,
    pub timestamp: DateTime<Utc>,
}

// ─── Drug Interaction ─────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DrugInteraction {
    pub drug_a: String,
    pub drug_b: String,
    pub severity: Severity,
    pub description: String,
    pub mechanism: String,
}

// ─── Symptom Analysis ─────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SymptomReport {
    pub symptoms: Vec<Symptom>,
    pub onset: String,
    pub patient_age: u16,
    pub patient_sex: BiologicalSex,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Symptom {
    pub name: String,
    pub severity: Severity,
    pub duration: String,
    pub location: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DifferentialDiagnosis {
    pub condition: String,
    pub probability: f64,
    pub supporting_symptoms: Vec<String>,
    pub recommended_tests: Vec<String>,
}

// ─── Functions ────────────────────────────────────────────

/// Create a new patient record
pub fn create_patient(name: &str, age: u16, sex: BiologicalSex) -> Patient {
    let now = Utc::now();
    Patient {
        id: Uuid::new_v4().to_string(),
        name: name.to_string(),
        age,
        sex,
        blood_type: None,
        conditions: Vec::new(),
        medications: Vec::new(),
        allergies: Vec::new(),
        vitals: None,
        created_at: now,
        updated_at: now,
    }
}

/// Create a treatment plan for a patient
pub fn create_treatment(patient: &Patient, condition: &str, plan: TreatmentPlan) -> Treatment {
    Treatment {
        id: Uuid::new_v4().to_string(),
        patient_id: patient.id.clone(),
        condition: condition.to_string(),
        plan,
        status: TreatmentStatus::Proposed,
        notes: Vec::new(),
        created_at: Utc::now(),
    }
}

/// Check for drug interactions between a list of medications
pub fn check_interactions(medications: &[Medication]) -> Vec<DrugInteraction> {
    let mut interactions = Vec::new();
    // Known critical interaction pairs (simplified lookup)
    let critical_pairs: Vec<(&str, &str, &str)> = vec![
        ("warfarin", "aspirin", "Increased bleeding risk due to additive anticoagulant effects"),
        ("metformin", "contrast dye", "Risk of lactic acidosis with iodinated contrast"),
        ("ssri", "maoi", "Serotonin syndrome risk — potentially fatal"),
        ("ace inhibitor", "potassium", "Hyperkalemia risk"),
    ];

    for i in 0..medications.len() {
        for j in (i + 1)..medications.len() {
            let a = medications[i].name.to_lowercase();
            let b = medications[j].name.to_lowercase();
            for (pa, pb, desc) in &critical_pairs {
                if (a.contains(pa) && b.contains(pb)) || (a.contains(pb) && b.contains(pa)) {
                    interactions.push(DrugInteraction {
                        drug_a: medications[i].name.clone(),
                        drug_b: medications[j].name.clone(),
                        severity: Severity::Severe,
                        description: desc.to_string(),
                        mechanism: "Pharmacodynamic interaction".into(),
                    });
                }
            }
        }
    }
    interactions
}

/// Analyze symptoms and produce differential diagnoses (simplified rule engine)
pub fn analyze_symptoms(report: &SymptomReport) -> Vec<DifferentialDiagnosis> {
    let names: Vec<String> = report.symptoms.iter().map(|s| s.name.to_lowercase()).collect();
    let mut diagnoses = Vec::new();

    if names.iter().any(|n| n.contains("fever")) && names.iter().any(|n| n.contains("cough")) {
        diagnoses.push(DifferentialDiagnosis {
            condition: "Upper Respiratory Infection".into(),
            probability: 0.65,
            supporting_symptoms: vec!["fever".into(), "cough".into()],
            recommended_tests: vec!["CBC".into(), "Chest X-ray".into()],
        });
    }

    if names.iter().any(|n| n.contains("chest pain")) {
        let prob = if report.patient_age > 45 { 0.40 } else { 0.15 };
        diagnoses.push(DifferentialDiagnosis {
            condition: "Acute Coronary Syndrome".into(),
            probability: prob,
            supporting_symptoms: vec!["chest pain".into()],
            recommended_tests: vec!["ECG".into(), "Troponin".into(), "CXR".into()],
        });
    }

    if names.iter().any(|n| n.contains("headache")) && names.iter().any(|n| n.contains("nausea")) {
        diagnoses.push(DifferentialDiagnosis {
            condition: "Migraine".into(),
            probability: 0.55,
            supporting_symptoms: vec!["headache".into(), "nausea".into()],
            recommended_tests: vec!["Neurological exam".into()],
        });
    }

    diagnoses.sort_by(|a, b| b.probability.partial_cmp(&a.probability).unwrap_or(std::cmp::Ordering::Equal));
    diagnoses
}

/// Record vitals for a patient (returns updated patient)
pub fn record_vitals(mut patient: Patient, vitals: Vitals) -> Patient {
    patient.vitals = Some(vitals);
    patient.updated_at = Utc::now();
    patient
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_create_patient() {
        let p = create_patient("Jane Doe", 35, BiologicalSex::Female);
        assert_eq!(p.name, "Jane Doe");
        assert_eq!(p.age, 35);
        assert!(p.conditions.is_empty());
    }

    #[test]
    fn test_drug_interactions() {
        let meds = vec![
            Medication { name: "Warfarin".into(), dosage: "5mg".into(), frequency: "daily".into(), route: "oral".into(), prescribed_at: Utc::now(), active: true },
            Medication { name: "Aspirin".into(), dosage: "81mg".into(), frequency: "daily".into(), route: "oral".into(), prescribed_at: Utc::now(), active: true },
        ];
        let interactions = check_interactions(&meds);
        assert_eq!(interactions.len(), 1);
        assert_eq!(interactions[0].severity, Severity::Severe);
    }

    #[test]
    fn test_symptom_analysis() {
        let report = SymptomReport {
            symptoms: vec![
                Symptom { name: "fever".into(), severity: Severity::Moderate, duration: "3 days".into(), location: None },
                Symptom { name: "cough".into(), severity: Severity::Mild, duration: "5 days".into(), location: Some("chest".into()) },
            ],
            onset: "gradual".into(),
            patient_age: 30,
            patient_sex: BiologicalSex::Male,
        };
        let dx = analyze_symptoms(&report);
        assert!(!dx.is_empty());
        assert!(dx[0].condition.contains("Respiratory"));
    }
}
