//! Context Builder — Generates memory context for agent prompt injection.
//!
//! Implements progressive disclosure with token budgeting:
//! - Recent observations from current project (count from settings)
//! - Latest session summary (if enabled)
//! - Relevant memories from search
//! - Type and concept filtering (from settings)
//! - Token economics display (if enabled)
//! - All constrained within a configurable max token budget

use std::sync::Arc;
use super::db::MemoryDatabase;
use super::models::*;
use super::settings::MemorySettings;
use super::store::MemoryStore;

/// Builds context strings for injection into agent prompts.
pub struct ContextBuilder {
    db: Arc<MemoryDatabase>,
    max_tokens: usize,
}

impl ContextBuilder {
    pub fn new(db: Arc<MemoryDatabase>, max_tokens: usize) -> Self {
        Self { db, max_tokens }
    }

    /// Generate a full memory context for the given project,
    /// using settings to control what gets injected.
    pub fn build_context_with_settings(
        &self,
        project: &str,
        current_session_id: Option<&str>,
        relevant_query: Option<&str>,
        settings: &MemorySettings,
    ) -> Result<MemoryContext, String> {
        let store = MemoryStore::new(Arc::clone(&self.db));
        let max_tokens = settings.max_context_tokens as usize;
        let mut budget_remaining = max_tokens;

        // 1. Header
        let header = format!(
            "# Memory Context (project: {})\n\
             *Unlimited persistent memory across all sessions.*\n",
            project
        );
        budget_remaining = budget_remaining.saturating_sub(Self::estimate_tokens(&header));

        // 2. Recent observations (count from settings)
        let obs_limit = settings.context_observations as i64;
        let recent = store.get_recent_observations(Some(project), obs_limit)?;
        let mut recent_lines: Vec<String> = Vec::new();

        let type_filter: &[String] = &settings.context_observation_types;
        let full_count = settings.context_full_count as usize;
        let full_field = &settings.context_full_field;

        let mut displayed = 0;
        for obs in &recent {
            // Apply type filtering (empty = all types)
            if !type_filter.is_empty() && !type_filter.iter().any(|t| t == &obs.obs_type) {
                continue;
            }

            let line = if displayed < full_count {
                // Full display for first N observations
                let detail = match full_field.as_str() {
                    "facts" => obs.facts.as_deref().unwrap_or(""),
                    _ => obs.narrative.as_deref()
                        .or(obs.text.as_deref())
                        .unwrap_or(""),
                };
                let tokens_display = if settings.show_read_tokens {
                    format!(" (~{}tok)", Self::estimate_tokens(detail))
                } else {
                    String::new()
                };
                format!(
                    "- [{}] **{}**{}\n  {}\n  _{}_",
                    obs.obs_type,
                    obs.title.as_deref().unwrap_or("untitled"),
                    tokens_display,
                    Self::truncate_to_tokens(detail, 200),
                    &obs.created_at[..10],
                )
            } else {
                // Compact display for remaining
                let tokens_display = if settings.show_read_tokens {
                    let content = obs.text.as_deref().unwrap_or("");
                    format!(" (~{}tok)", Self::estimate_tokens(content))
                } else {
                    String::new()
                };
                format!(
                    "- [{}] {}{} ({})",
                    obs.obs_type,
                    obs.title.as_deref().unwrap_or("untitled"),
                    tokens_display,
                    &obs.created_at[..10],
                )
            };

            let tokens = Self::estimate_tokens(&line);
            if tokens > budget_remaining {
                break;
            }
            budget_remaining -= tokens;
            recent_lines.push(line);
            displayed += 1;
        }

        // 3. Latest session summary (if enabled)
        let session_summary = if settings.show_last_summary {
            if let Some(sid) = current_session_id {
                if let Ok(Some(summary)) = store.get_summary(sid) {
                    let mut parts = Vec::new();
                    if let Some(ref r) = summary.request {
                        parts.push(format!("Request: {}", r));
                    }
                    if let Some(ref l) = summary.learned {
                        parts.push(format!("Learned: {}", l));
                    }
                    if let Some(ref c) = summary.completed {
                        parts.push(format!("Completed: {}", c));
                    }
                    if let Some(ref n) = summary.next_steps {
                        parts.push(format!("Next: {}", n));
                    }
                    let text = parts.join("\n");
                    let tokens = Self::estimate_tokens(&text);
                    if tokens <= budget_remaining {
                        budget_remaining -= tokens;
                        Some(text)
                    } else {
                        let truncated = Self::truncate_to_tokens(&text, budget_remaining);
                        budget_remaining = 0;
                        Some(truncated)
                    }
                } else {
                    None
                }
            } else {
                None
            }
        } else {
            None
        };

        // 4. Relevant memories (if query provided, search for related content)
        let mut relevant_memories: Vec<String> = Vec::new();
        if let Some(query) = relevant_query {
            if budget_remaining > 200 {
                let search = super::search::SearchEngine::new(Arc::clone(&self.db), true);
                if let Ok(results) = search.search(&SearchQuery {
                    query: Some(query.to_string()),
                    project: Some(project.to_string()),
                    limit: Some(settings.search_limit as i64),
                    ..Default::default()
                }) {
                    for obs in &results.observations {
                        let line = format!(
                            "- [related #{}] {} ({})",
                            obs.id,
                            obs.title.as_deref().unwrap_or(""),
                            obs.obs_type,
                        );
                        let tokens = Self::estimate_tokens(&line);
                        if tokens > budget_remaining {
                            break;
                        }
                        budget_remaining -= tokens;
                        relevant_memories.push(line);
                    }
                }
            }
        }

        // 5. Token economics (if enabled)
        let savings_line = if settings.show_savings_amount {
            let total_obs_tokens: usize = recent.iter()
                .map(|o| o.discovery_tokens as usize)
                .sum();
            if total_obs_tokens > 0 {
                format!("\n*Saved ~{} tokens by reusing cached observations*", total_obs_tokens)
            } else {
                String::new()
            }
        } else {
            String::new()
        };

        // 6. Footer
        let footer = format!(
            "{}\n*Memory: {} observations | Use `search` for more*",
            savings_line,
            displayed + relevant_memories.len()
        );

        let total_tokens = max_tokens - budget_remaining + Self::estimate_tokens(&footer);

        Ok(MemoryContext {
            header,
            recent_observations: recent_lines,
            session_summary,
            relevant_memories,
            footer,
            total_tokens_estimate: total_tokens,
        })
    }

    /// Generate a full memory context (using default settings for backward compatibility).
    pub fn build_context(
        &self,
        project: &str,
        current_session_id: Option<&str>,
        relevant_query: Option<&str>,
    ) -> Result<MemoryContext, String> {
        let settings = MemorySettings::default();
        self.build_context_with_settings(project, current_session_id, relevant_query, &settings)
    }

    /// Generate a compact context string (single block for prompt injection).
    pub fn build_compact_context(
        &self,
        project: &str,
        current_session_id: Option<&str>,
    ) -> Result<String, String> {
        let ctx = self.build_context(project, current_session_id, None)?;

        let mut output = ctx.header;
        if !ctx.recent_observations.is_empty() {
            output.push_str("\n## Recent Activity\n");
            for line in &ctx.recent_observations {
                output.push_str(line);
                output.push('\n');
            }
        }
        if let Some(ref summary) = ctx.session_summary {
            output.push_str("\n## Last Session\n");
            output.push_str(summary);
            output.push('\n');
        }
        if !ctx.relevant_memories.is_empty() {
            output.push_str("\n## Related Memories\n");
            for line in &ctx.relevant_memories {
                output.push_str(line);
                output.push('\n');
            }
        }
        output.push_str(&ctx.footer);

        Ok(output)
    }

    /// Rough token estimation (~4 chars per token for English).
    fn estimate_tokens(text: &str) -> usize {
        (text.len() + 3) / 4
    }

    /// Truncate text to approximately fit within a token budget.
    fn truncate_to_tokens(text: &str, max_tokens: usize) -> String {
        let max_chars = max_tokens * 4;
        if text.len() <= max_chars {
            text.to_string()
        } else {
            format!("{}...", &text[..max_chars.saturating_sub(3)])
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_token_estimation() {
        assert_eq!(ContextBuilder::estimate_tokens("hello"), 2);
        assert_eq!(ContextBuilder::estimate_tokens(""), 0);
    }

    #[test]
    fn test_truncate() {
        let long = "a".repeat(1000);
        let truncated = ContextBuilder::truncate_to_tokens(&long, 50);
        assert!(truncated.len() <= 200 + 3);
        assert!(truncated.ends_with("..."));
    }
}
