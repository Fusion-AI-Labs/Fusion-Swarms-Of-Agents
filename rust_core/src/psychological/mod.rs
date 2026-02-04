//! Psychological Simulation Module
//!
//! Persona modeling, behavioral trait analysis, cognitive bias detection,
//! emotion classification, and interaction simulation.

use serde::{Deserialize, Serialize};
use chrono::{DateTime, Utc};
use uuid::Uuid;
use std::collections::HashMap;

// ─── Persona Model ────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Persona {
    pub id: String,
    pub name: String,
    pub traits: BigFiveTraits,
    pub values: Vec<CoreValue>,
    pub cognitive_biases: Vec<CognitiveBias>,
    pub emotional_state: EmotionalState,
    pub communication_style: CommunicationStyle,
    pub memory: Vec<MemoryFragment>,
    pub created_at: DateTime<Utc>,
}

/// Big Five personality traits (OCEAN model), each 0.0–1.0
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BigFiveTraits {
    pub openness: f64,
    pub conscientiousness: f64,
    pub extraversion: f64,
    pub agreeableness: f64,
    pub neuroticism: f64,
}

impl BigFiveTraits {
    pub fn balanced() -> Self {
        Self {
            openness: 0.5,
            conscientiousness: 0.5,
            extraversion: 0.5,
            agreeableness: 0.5,
            neuroticism: 0.5,
        }
    }

    /// Dominant trait name and value
    pub fn dominant(&self) -> (&str, f64) {
        let traits = [
            ("openness", self.openness),
            ("conscientiousness", self.conscientiousness),
            ("extraversion", self.extraversion),
            ("agreeableness", self.agreeableness),
            ("neuroticism", self.neuroticism),
        ];
        traits.iter().copied().max_by(|a, b| a.1.partial_cmp(&b.1).unwrap()).unwrap()
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CoreValue {
    pub name: String,
    pub importance: f64,  // 0.0–1.0
    pub description: String,
}

// ─── Cognitive Biases ─────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CognitiveBias {
    pub name: String,
    pub bias_type: BiasType,
    pub strength: f64,    // 0.0–1.0
    pub description: String,
    pub example: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum BiasType {
    Confirmation,
    Anchoring,
    Availability,
    DunningKruger,
    Sunk,
    Bandwagon,
    Halo,
    Framing,
    Authority,
    Survivorship,
}

// ─── Emotional State ──────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EmotionalState {
    pub primary: Emotion,
    pub secondary: Option<Emotion>,
    pub valence: f64,       // -1.0 (negative) to 1.0 (positive)
    pub arousal: f64,       // 0.0 (calm) to 1.0 (excited)
    pub intensity: f64,     // 0.0 to 1.0
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum Emotion {
    Joy,
    Sadness,
    Anger,
    Fear,
    Surprise,
    Disgust,
    Trust,
    Anticipation,
    Neutral,
}

impl Default for EmotionalState {
    fn default() -> Self {
        Self {
            primary: Emotion::Neutral,
            secondary: None,
            valence: 0.0,
            arousal: 0.3,
            intensity: 0.2,
        }
    }
}

// ─── Communication ────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CommunicationStyle {
    pub formality: f64,       // 0 informal – 1 formal
    pub assertiveness: f64,   // 0 passive – 1 assertive
    pub empathy: f64,         // 0 analytical – 1 empathetic
    pub verbosity: f64,       // 0 terse – 1 verbose
    pub humor: f64,           // 0 serious – 1 humorous
}

impl Default for CommunicationStyle {
    fn default() -> Self {
        Self { formality: 0.5, assertiveness: 0.5, empathy: 0.5, verbosity: 0.5, humor: 0.3 }
    }
}

// ─── Memory ───────────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MemoryFragment {
    pub content: String,
    pub emotion: Emotion,
    pub importance: f64,
    pub timestamp: DateTime<Utc>,
}

// ─── Analysis Results ─────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PersonalityAnalysis {
    pub persona_id: String,
    pub summary: String,
    pub dominant_trait: String,
    pub risk_factors: Vec<String>,
    pub strengths: Vec<String>,
    pub predicted_behavior: HashMap<String, f64>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EmotionClassification {
    pub text: String,
    pub primary_emotion: Emotion,
    pub confidence: f64,
    pub all_scores: HashMap<String, f64>,
}

// ─── Functions ────────────────────────────────────────────

/// Create a persona with Big Five traits
pub fn create_persona(name: &str, traits: BigFiveTraits) -> Persona {
    Persona {
        id: Uuid::new_v4().to_string(),
        name: name.to_string(),
        traits,
        values: Vec::new(),
        cognitive_biases: Vec::new(),
        emotional_state: EmotionalState::default(),
        communication_style: CommunicationStyle::default(),
        memory: Vec::new(),
        created_at: Utc::now(),
    }
}

/// Analyze a persona and produce a psychological profile
pub fn analyze_personality(persona: &Persona) -> PersonalityAnalysis {
    let (dominant_name, dominant_val) = persona.traits.dominant();
    let mut strengths = Vec::new();
    let mut risks = Vec::new();

    if persona.traits.conscientiousness > 0.7 {
        strengths.push("Highly organized and reliable".to_string());
    }
    if persona.traits.openness > 0.7 {
        strengths.push("Creative and intellectually curious".to_string());
    }
    if persona.traits.agreeableness > 0.7 {
        strengths.push("Cooperative and empathetic".to_string());
    }
    if persona.traits.extraversion > 0.7 {
        strengths.push("Socially confident and energetic".to_string());
    }

    if persona.traits.neuroticism > 0.7 {
        risks.push("Prone to anxiety and stress".to_string());
    }
    if persona.traits.agreeableness < 0.3 {
        risks.push("May appear confrontational or uncooperative".to_string());
    }
    if persona.traits.conscientiousness < 0.3 {
        risks.push("Risk of disorganization and missed commitments".to_string());
    }

    let summary = format!(
        "{} shows dominant {} ({:.0}%). {}",
        persona.name,
        dominant_name,
        dominant_val * 100.0,
        if risks.is_empty() { "No significant risk factors." } else { "See risk factors." },
    );

    let mut predicted = HashMap::new();
    predicted.insert("task_completion".into(), persona.traits.conscientiousness * 0.8 + 0.2);
    predicted.insert("team_collaboration".into(), (persona.traits.agreeableness + persona.traits.extraversion) / 2.0);
    predicted.insert("creative_output".into(), persona.traits.openness * 0.7 + 0.15);
    predicted.insert("stress_resilience".into(), 1.0 - persona.traits.neuroticism * 0.8);

    PersonalityAnalysis {
        persona_id: persona.id.clone(),
        summary,
        dominant_trait: dominant_name.to_string(),
        risk_factors: risks,
        strengths,
        predicted_behavior: predicted,
    }
}

/// Classify the emotion in a text string (keyword-based heuristic)
pub fn classify_emotion(text: &str) -> EmotionClassification {
    let lower = text.to_lowercase();
    let mut scores: HashMap<String, f64> = HashMap::new();

    let keywords: Vec<(Emotion, &[&str])> = vec![
        (Emotion::Joy, &["happy", "excited", "great", "love", "wonderful", "amazing", "joy"]),
        (Emotion::Sadness, &["sad", "depressed", "hurt", "lonely", "grief", "miss", "cry"]),
        (Emotion::Anger, &["angry", "furious", "rage", "hate", "annoyed", "frustrated"]),
        (Emotion::Fear, &["afraid", "scared", "terrified", "anxious", "worried", "panic"]),
        (Emotion::Surprise, &["surprised", "shocked", "unexpected", "amazed", "wow"]),
        (Emotion::Disgust, &["disgusting", "gross", "repulsive", "sick", "horrible"]),
        (Emotion::Trust, &["trust", "reliable", "honest", "safe", "confident"]),
        (Emotion::Anticipation, &["expecting", "looking forward", "hope", "eager", "waiting"]),
    ];

    let word_count = lower.split_whitespace().count().max(1) as f64;

    for (emotion, kws) in &keywords {
        let hits = kws.iter().filter(|kw| lower.contains(**kw)).count() as f64;
        let score = (hits / word_count).min(1.0);
        scores.insert(format!("{:?}", emotion).to_lowercase(), score);
    }

    let (best_name, best_score) = scores.iter()
        .max_by(|a, b| a.1.partial_cmp(b.1).unwrap())
        .map(|(k, v)| (k.clone(), *v))
        .unwrap_or(("neutral".into(), 0.0));

    let primary = if best_score > 0.0 {
        match best_name.as_str() {
            "joy" => Emotion::Joy,
            "sadness" => Emotion::Sadness,
            "anger" => Emotion::Anger,
            "fear" => Emotion::Fear,
            "surprise" => Emotion::Surprise,
            "disgust" => Emotion::Disgust,
            "trust" => Emotion::Trust,
            "anticipation" => Emotion::Anticipation,
            _ => Emotion::Neutral,
        }
    } else {
        Emotion::Neutral
    };

    EmotionClassification {
        text: text.to_string(),
        primary_emotion: primary,
        confidence: if best_score > 0.0 { (best_score * 5.0).min(0.95) } else { 0.5 },
        all_scores: scores,
    }
}

/// Detect cognitive biases in a statement
pub fn detect_biases(statement: &str) -> Vec<CognitiveBias> {
    let lower = statement.to_lowercase();
    let mut biases = Vec::new();

    if lower.contains("everyone") || lower.contains("nobody") || lower.contains("always") || lower.contains("never") {
        biases.push(CognitiveBias {
            name: "Overgeneralization".into(),
            bias_type: BiasType::Availability,
            strength: 0.6,
            description: "Absolute language suggests availability or confirmation bias".into(),
            example: "Detected absolute terms in the statement".into(),
        });
    }

    if lower.contains("i knew it") || lower.contains("i told you") || lower.contains("obvious") {
        biases.push(CognitiveBias {
            name: "Hindsight Bias".into(),
            bias_type: BiasType::Confirmation,
            strength: 0.5,
            description: "Belief that the outcome was predictable after the fact".into(),
            example: "Post-hoc rationalization detected".into(),
        });
    }

    if lower.contains("expert") || lower.contains("authority") || lower.contains("they say") {
        biases.push(CognitiveBias {
            name: "Appeal to Authority".into(),
            bias_type: BiasType::Authority,
            strength: 0.4,
            description: "Reliance on authority rather than evidence".into(),
            example: "Authority reference without supporting evidence".into(),
        });
    }

    biases
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_create_persona() {
        let p = create_persona("Agent Smith", BigFiveTraits::balanced());
        assert_eq!(p.emotional_state.primary, Emotion::Neutral);
    }

    #[test]
    fn test_personality_analysis() {
        let mut traits = BigFiveTraits::balanced();
        traits.neuroticism = 0.85;
        let p = create_persona("Test", traits);
        let analysis = analyze_personality(&p);
        assert!(analysis.risk_factors.iter().any(|r| r.contains("anxiety")));
    }

    #[test]
    fn test_classify_emotion() {
        let result = classify_emotion("I am so happy and excited about this wonderful day!");
        assert_eq!(result.primary_emotion, Emotion::Joy);
        assert!(result.confidence > 0.3);
    }

    #[test]
    fn test_detect_biases() {
        let biases = detect_biases("Everyone always does this, I knew it would happen");
        assert!(biases.len() >= 2);
    }
}
