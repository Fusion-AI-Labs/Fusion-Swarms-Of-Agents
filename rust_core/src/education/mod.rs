//! Education Module
//!
//! Student modeling, adaptive lesson planning, curriculum generation,
//! assessment scoring, and learning path optimization.

use serde::{Deserialize, Serialize};
use chrono::{DateTime, Utc};
use uuid::Uuid;

// ─── Student Model ────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Student {
    pub id: String,
    pub name: String,
    pub grade_level: u8,
    pub subjects: Vec<SubjectProgress>,
    pub learning_style: LearningStyle,
    pub streak_days: u32,
    pub total_xp: u64,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum LearningStyle {
    Visual,
    Auditory,
    ReadWrite,
    Kinesthetic,
    Mixed,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SubjectProgress {
    pub subject: String,
    pub mastery: f64,           // 0.0 – 1.0
    pub lessons_completed: u32,
    pub assessments_passed: u32,
    pub weak_topics: Vec<String>,
    pub strong_topics: Vec<String>,
}

// ─── Curriculum & Lessons ─────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Curriculum {
    pub id: String,
    pub name: String,
    pub subject: String,
    pub grade_level: u8,
    pub modules: Vec<CurriculumModule>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CurriculumModule {
    pub order: u32,
    pub title: String,
    pub topics: Vec<String>,
    pub lessons: Vec<Lesson>,
    pub assessment: Option<Assessment>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Lesson {
    pub id: String,
    pub title: String,
    pub content_type: ContentType,
    pub difficulty: Difficulty,
    pub estimated_minutes: u16,
    pub prerequisites: Vec<String>,
    pub content: String,
    pub exercises: Vec<Exercise>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum ContentType {
    Lecture,
    Interactive,
    Video,
    Reading,
    Lab,
    Discussion,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, PartialOrd)]
#[serde(rename_all = "snake_case")]
pub enum Difficulty {
    Beginner,
    Intermediate,
    Advanced,
    Expert,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Exercise {
    pub question: String,
    pub exercise_type: ExerciseType,
    pub correct_answer: String,
    pub hints: Vec<String>,
    pub points: u32,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum ExerciseType {
    MultipleChoice,
    FreeResponse,
    TrueFalse,
    FillBlank,
    Coding,
    Matching,
}

// ─── Assessment ───────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Assessment {
    pub id: String,
    pub title: String,
    pub questions: Vec<Exercise>,
    pub passing_score: f64,
    pub time_limit_minutes: Option<u16>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AssessmentResult {
    pub student_id: String,
    pub assessment_id: String,
    pub score: f64,
    pub passed: bool,
    pub answers: Vec<AnswerRecord>,
    pub completed_at: DateTime<Utc>,
    pub duration_secs: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AnswerRecord {
    pub question_index: usize,
    pub student_answer: String,
    pub correct: bool,
    pub points_earned: u32,
}

// ─── Learning Path ────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LearningPath {
    pub student_id: String,
    pub subject: String,
    pub recommended_lessons: Vec<String>,
    pub estimated_hours: f64,
    pub reason: String,
}

// ─── Functions ────────────────────────────────────────────

/// Create a new student record
pub fn create_student(name: &str, grade_level: u8, style: LearningStyle) -> Student {
    Student {
        id: Uuid::new_v4().to_string(),
        name: name.to_string(),
        grade_level,
        subjects: Vec::new(),
        learning_style: style,
        streak_days: 0,
        total_xp: 0,
        created_at: Utc::now(),
    }
}

/// Generate a lesson for a topic at a given difficulty
pub fn generate_lesson(title: &str, topic: &str, difficulty: Difficulty) -> Lesson {
    Lesson {
        id: Uuid::new_v4().to_string(),
        title: title.to_string(),
        content_type: ContentType::Interactive,
        difficulty,
        estimated_minutes: 30,
        prerequisites: Vec::new(),
        content: format!("Lesson content for topic: {}", topic),
        exercises: vec![
            Exercise {
                question: format!("What is the key concept of {}?", topic),
                exercise_type: ExerciseType::FreeResponse,
                correct_answer: String::new(),
                hints: vec![format!("Review the definition of {}", topic)],
                points: 10,
            },
        ],
    }
}

/// Score an assessment and return the result
pub fn score_assessment(
    student_id: &str,
    assessment: &Assessment,
    answers: Vec<String>,
    duration_secs: u64,
) -> AssessmentResult {
    let mut records = Vec::new();
    let mut total_points = 0u32;
    let mut earned_points = 0u32;

    for (i, question) in assessment.questions.iter().enumerate() {
        total_points += question.points;
        let student_answer = answers.get(i).cloned().unwrap_or_default();
        let correct = student_answer.trim().eq_ignore_ascii_case(question.correct_answer.trim());
        let pts = if correct { question.points } else { 0 };
        earned_points += pts;

        records.push(AnswerRecord {
            question_index: i,
            student_answer,
            correct,
            points_earned: pts,
        });
    }

    let score = if total_points > 0 {
        earned_points as f64 / total_points as f64
    } else {
        0.0
    };

    AssessmentResult {
        student_id: student_id.to_string(),
        assessment_id: assessment.id.clone(),
        score,
        passed: score >= assessment.passing_score,
        answers: records,
        completed_at: Utc::now(),
        duration_secs,
    }
}

/// Recommend a learning path based on student weaknesses
pub fn recommend_path(student: &Student, subject: &str) -> LearningPath {
    let progress = student.subjects.iter().find(|s| s.subject == subject);

    let (lessons, hours, reason) = match progress {
        Some(p) if p.mastery < 0.3 => (
            p.weak_topics.iter().map(|t| format!("Fundamentals: {}", t)).collect(),
            (p.weak_topics.len() as f64) * 1.5,
            "Low mastery — focus on fundamentals".to_string(),
        ),
        Some(p) if p.mastery < 0.7 => (
            p.weak_topics.iter().map(|t| format!("Practice: {}", t)).collect(),
            (p.weak_topics.len() as f64) * 1.0,
            "Moderate mastery — targeted practice".to_string(),
        ),
        Some(_) => (
            vec![format!("Advanced {} topics", subject)],
            2.0,
            "High mastery — advanced enrichment".to_string(),
        ),
        None => (
            vec![format!("Introduction to {}", subject)],
            3.0,
            "No progress data — start from introduction".to_string(),
        ),
    };

    LearningPath {
        student_id: student.id.clone(),
        subject: subject.to_string(),
        recommended_lessons: lessons,
        estimated_hours: hours,
        reason,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_create_student() {
        let s = create_student("Alice", 10, LearningStyle::Visual);
        assert_eq!(s.grade_level, 10);
        assert_eq!(s.total_xp, 0);
    }

    #[test]
    fn test_score_assessment() {
        let assessment = Assessment {
            id: "a1".into(),
            title: "Math Quiz".into(),
            questions: vec![
                Exercise { question: "2+2?".into(), exercise_type: ExerciseType::FreeResponse, correct_answer: "4".into(), hints: vec![], points: 10 },
                Exercise { question: "3*3?".into(), exercise_type: ExerciseType::FreeResponse, correct_answer: "9".into(), hints: vec![], points: 10 },
            ],
            passing_score: 0.5,
            time_limit_minutes: Some(10),
        };
        let result = score_assessment("s1", &assessment, vec!["4".into(), "8".into()], 120);
        assert_eq!(result.score, 0.5);
        assert!(result.passed);
    }

    #[test]
    fn test_recommend_path_no_progress() {
        let student = create_student("Bob", 8, LearningStyle::ReadWrite);
        let path = recommend_path(&student, "Math");
        assert!(path.reason.contains("No progress"));
    }
}
