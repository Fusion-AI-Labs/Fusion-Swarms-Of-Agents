//! Law & Intelligence Module
//!
//! Legal case management, statute research, case-law matching,
//! contract clause analysis, and compliance checking.

use serde::{Deserialize, Serialize};
use chrono::{DateTime, Utc};
use uuid::Uuid;

// ─── Core Types ───────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Case {
    pub id: String,
    pub title: String,
    pub docket_number: Option<String>,
    pub jurisdiction: String,
    pub case_type: CaseType,
    pub status: CaseStatus,
    pub parties: Vec<Party>,
    pub facts: Vec<String>,
    pub legal_issues: Vec<LegalIssue>,
    pub precedents: Vec<Precedent>,
    pub filings: Vec<Filing>,
    pub created_at: DateTime<Utc>,
    pub updated_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum CaseType {
    Civil,
    Criminal,
    Administrative,
    Constitutional,
    Corporate,
    Intellectual,
    Family,
    Tax,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum CaseStatus {
    Open,
    Discovery,
    Trial,
    Appeal,
    Settled,
    Dismissed,
    Closed,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Party {
    pub name: String,
    pub role: PartyRole,
    pub counsel: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum PartyRole {
    Plaintiff,
    Defendant,
    Petitioner,
    Respondent,
    Intervenor,
    Witness,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LegalIssue {
    pub description: String,
    pub area_of_law: String,
    pub statutes: Vec<Statute>,
    pub resolved: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Statute {
    pub code: String,          // e.g. "18 U.S.C. 1341"
    pub title: String,
    pub jurisdiction: String,
    pub text_excerpt: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Precedent {
    pub case_name: String,     // e.g. "Miranda v. Arizona"
    pub citation: String,      // e.g. "384 U.S. 436 (1966)"
    pub relevance: String,
    pub holding: String,
    pub strength: PrecedentStrength,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum PrecedentStrength {
    Binding,
    Persuasive,
    Distinguishable,
    Overruled,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Filing {
    pub id: String,
    pub title: String,
    pub filing_type: FilingType,
    pub content_ref: String,
    pub filed_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum FilingType {
    Complaint,
    Answer,
    Motion,
    Brief,
    Order,
    Judgment,
    Notice,
    Exhibit,
}

// ─── Contract Analysis ────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ContractClause {
    pub section: String,
    pub title: String,
    pub text: String,
    pub risk_level: RiskLevel,
    pub notes: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum RiskLevel {
    Low,
    Medium,
    High,
    Critical,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ContractAnalysis {
    pub document_title: String,
    pub clauses: Vec<ContractClause>,
    pub risk_summary: String,
    pub high_risk_count: usize,
    pub recommendations: Vec<String>,
}

// ─── Compliance ───────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ComplianceCheck {
    pub regulation: String,
    pub description: String,
    pub findings: Vec<ComplianceFinding>,
    pub overall_status: ComplianceStatus,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ComplianceFinding {
    pub requirement: String,
    pub status: ComplianceStatus,
    pub evidence: String,
    pub remediation: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum ComplianceStatus {
    Compliant,
    NonCompliant,
    PartiallyCompliant,
    NotApplicable,
}

// ─── Functions ────────────────────────────────────────────

/// Create a new legal case
pub fn create_case(title: &str, jurisdiction: &str, case_type: CaseType) -> Case {
    let now = Utc::now();
    Case {
        id: Uuid::new_v4().to_string(),
        title: title.to_string(),
        docket_number: None,
        jurisdiction: jurisdiction.to_string(),
        case_type,
        status: CaseStatus::Open,
        parties: Vec::new(),
        facts: Vec::new(),
        legal_issues: Vec::new(),
        precedents: Vec::new(),
        filings: Vec::new(),
        created_at: now,
        updated_at: now,
    }
}

/// Research relevant statutes for a legal issue (simplified keyword match)
pub fn research_statutes(issue: &str, jurisdiction: &str) -> Vec<Statute> {
    let issue_lower = issue.to_lowercase();
    let mut statutes = Vec::new();

    let known_statutes: Vec<(&str, &str, &str, &str)> = vec![
        ("fraud", "18 U.S.C. 1341", "Mail Fraud", "Whoever, having devised a scheme to defraud..."),
        ("privacy", "5 U.S.C. 552a", "Privacy Act", "No agency shall disclose any record..."),
        ("copyright", "17 U.S.C. 106", "Exclusive Rights", "The owner of copyright has the exclusive rights..."),
        ("antitrust", "15 U.S.C. 1", "Sherman Act", "Every contract in restraint of trade or commerce..."),
        ("employment", "29 U.S.C. 206", "Fair Labor Standards", "Every employer shall pay to each employee..."),
        ("securities", "15 U.S.C. 78j", "Securities Exchange Act", "Manipulative and deceptive devices..."),
    ];

    for (keyword, code, title, text) in known_statutes {
        if issue_lower.contains(keyword) {
            statutes.push(Statute {
                code: code.to_string(),
                title: title.to_string(),
                jurisdiction: jurisdiction.to_string(),
                text_excerpt: text.to_string(),
            });
        }
    }
    statutes
}

/// Search for relevant case precedents
pub fn find_precedents(issue: &str) -> Vec<Precedent> {
    let issue_lower = issue.to_lowercase();
    let mut precedents = Vec::new();

    let db: Vec<(&str, &str, &str, &str, &str)> = vec![
        ("rights", "Miranda v. Arizona", "384 U.S. 436 (1966)", "Established requirement for Miranda warnings", "Fifth Amendment rights during custodial interrogation"),
        ("speech", "Brandenburg v. Ohio", "395 U.S. 444 (1969)", "Speech may only be restricted if directed to inciting imminent lawless action", "Free speech protections under the First Amendment"),
        ("search", "Mapp v. Ohio", "367 U.S. 643 (1961)", "Exclusionary rule applies to states", "Fourth Amendment search and seizure"),
        ("discrimination", "Brown v. Board of Education", "347 U.S. 483 (1954)", "Separate educational facilities are inherently unequal", "Equal protection under the Fourteenth Amendment"),
        ("contract", "Hadley v. Baxendale", "9 Exch. 341 (1854)", "Damages limited to those reasonably foreseeable", "Contract damages foreseeability rule"),
    ];

    for (keyword, name, citation, holding, relevance) in db {
        if issue_lower.contains(keyword) {
            precedents.push(Precedent {
                case_name: name.to_string(),
                citation: citation.to_string(),
                relevance: relevance.to_string(),
                holding: holding.to_string(),
                strength: PrecedentStrength::Persuasive,
            });
        }
    }
    precedents
}

/// Analyze contract clauses for risk
pub fn analyze_contract(title: &str, clauses: Vec<ContractClause>) -> ContractAnalysis {
    let high_risk_count = clauses.iter()
        .filter(|c| c.risk_level == RiskLevel::High || c.risk_level == RiskLevel::Critical)
        .count();

    let mut recommendations = Vec::new();
    for clause in &clauses {
        if clause.risk_level == RiskLevel::Critical {
            recommendations.push(format!("URGENT: Review clause '{}' — critical risk identified", clause.title));
        } else if clause.risk_level == RiskLevel::High {
            recommendations.push(format!("Negotiate clause '{}' — high risk", clause.title));
        }
    }

    let risk_summary = if high_risk_count == 0 {
        "Low overall risk".to_string()
    } else if high_risk_count <= 2 {
        format!("{} high-risk clauses identified — review recommended", high_risk_count)
    } else {
        format!("{} high-risk clauses — significant legal exposure", high_risk_count)
    };

    ContractAnalysis {
        document_title: title.to_string(),
        clauses,
        risk_summary,
        high_risk_count,
        recommendations,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_create_case() {
        let c = create_case("Doe v. Smith", "Federal", CaseType::Civil);
        assert_eq!(c.status, CaseStatus::Open);
        assert_eq!(c.case_type, CaseType::Civil);
    }

    #[test]
    fn test_research_statutes() {
        let statutes = research_statutes("mail fraud scheme", "Federal");
        assert!(!statutes.is_empty());
        assert!(statutes[0].code.contains("1341"));
    }

    #[test]
    fn test_find_precedents() {
        let prec = find_precedents("free speech rights");
        assert!(prec.iter().any(|p| p.case_name.contains("Brandenburg")));
    }

    #[test]
    fn test_contract_analysis() {
        let clauses = vec![
            ContractClause { section: "3.1".into(), title: "Indemnification".into(), text: "...".into(), risk_level: RiskLevel::High, notes: vec![] },
            ContractClause { section: "5.2".into(), title: "Payment Terms".into(), text: "...".into(), risk_level: RiskLevel::Low, notes: vec![] },
        ];
        let analysis = analyze_contract("Service Agreement", clauses);
        assert_eq!(analysis.high_risk_count, 1);
        assert!(!analysis.recommendations.is_empty());
    }
}
