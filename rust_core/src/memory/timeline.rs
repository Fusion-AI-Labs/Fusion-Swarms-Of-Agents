//! Timeline Builder — Chronological view around anchor observations.
//!
//! Layer 2 of the progressive disclosure pattern:
//! Given an anchor observation ID, shows what happened before and after.

use std::sync::Arc;
use rusqlite::params;
use tracing::debug;

use super::db::MemoryDatabase;
use super::models::*;

/// Builds chronological timelines around anchor points.
pub struct TimelineBuilder {
    db: Arc<MemoryDatabase>,
}

impl TimelineBuilder {
    pub fn new(db: Arc<MemoryDatabase>) -> Self {
        Self { db }
    }

    /// Get a timeline centered around an anchor observation.
    /// Returns observations before and after the anchor in chronological order.
    pub fn get_timeline(&self, query: &TimelineQuery) -> Result<Vec<TimelineItem>, String> {
        let conn = self.db.conn();

        // Resolve anchor
        let anchor_epoch = if let Some(anchor_id) = query.anchor {
            let epoch: i64 = conn
                .query_row(
                    "SELECT created_at_epoch FROM observations WHERE id = ?1",
                    params![anchor_id],
                    |row| row.get(0),
                )
                .map_err(|e| format!("Anchor observation {} not found: {}", anchor_id, e))?;
            epoch
        } else if let Some(ref anchor_query) = query.anchor_query {
            // Find anchor by search — take top result
            let search = super::search::SearchEngine::new(Arc::clone(&self.db), true);
            let results = search.search(&SearchQuery {
                query: Some(anchor_query.clone()),
                project: query.project.clone(),
                limit: Some(1),
                ..Default::default()
            })?;
            if let Some(first) = results.observations.first() {
                let epoch: i64 = conn
                    .query_row(
                        "SELECT created_at_epoch FROM observations WHERE id = ?1",
                        params![first.id],
                        |row| row.get(0),
                    )
                    .map_err(|e| e.to_string())?;
                epoch
            } else {
                return Err("No observations found matching anchor query".to_string());
            }
        } else {
            return Err("Either anchor ID or anchor_query is required".to_string());
        };

        let depth_before = query.depth_before.unwrap_or(3);
        let depth_after = query.depth_after.unwrap_or(3);

        let mut items = Vec::new();

        // Get observations BEFORE anchor
        let mut conditions = vec!["created_at_epoch <= ?1".to_string()];
        let mut param_values: Vec<Box<dyn rusqlite::types::ToSql>> =
            vec![Box::new(anchor_epoch)];

        if let Some(ref p) = query.project {
            conditions.push("project = ?2".to_string());
            param_values.push(Box::new(p.clone()));
        }

        let before_sql = format!(
            "SELECT id, obs_type, title, subtitle, project, session_id,
                    created_at_epoch, created_at
             FROM observations
             WHERE {}
             ORDER BY created_at_epoch DESC
             LIMIT {}",
            conditions.join(" AND "),
            depth_before + 1 // +1 to include anchor itself
        );

        let mut stmt = conn.prepare(&before_sql).map_err(|e| e.to_string())?;
        let param_refs: Vec<&dyn rusqlite::types::ToSql> =
            param_values.iter().map(|p| &**p).collect();

        let rows = stmt
            .query_map(param_refs.as_slice(), |row| {
                Ok(TimelineItem {
                    id: row.get(0)?,
                    item_type: "observation".to_string(),
                    title: row.get(2)?,
                    subtitle: row.get(3)?,
                    obs_type: Some(row.get::<_, String>(1)?),
                    project: row.get(4)?,
                    session_id: row.get(5)?,
                    created_at_epoch: row.get(6)?,
                    created_at: row.get(7)?,
                    is_anchor: row.get::<_, i64>(6)? == anchor_epoch,
                })
            })
            .map_err(|e| e.to_string())?;

        for row in rows {
            if let Ok(item) = row {
                items.push(item);
            }
        }

        // Get observations AFTER anchor
        let mut after_conditions = vec!["created_at_epoch > ?1".to_string()];
        let mut after_params: Vec<Box<dyn rusqlite::types::ToSql>> =
            vec![Box::new(anchor_epoch)];

        if let Some(ref p) = query.project {
            after_conditions.push("project = ?2".to_string());
            after_params.push(Box::new(p.clone()));
        }

        let after_sql = format!(
            "SELECT id, obs_type, title, subtitle, project, session_id,
                    created_at_epoch, created_at
             FROM observations
             WHERE {}
             ORDER BY created_at_epoch ASC
             LIMIT {}",
            after_conditions.join(" AND "),
            depth_after
        );

        let mut stmt = conn.prepare(&after_sql).map_err(|e| e.to_string())?;
        let after_refs: Vec<&dyn rusqlite::types::ToSql> =
            after_params.iter().map(|p| &**p).collect();

        let rows = stmt
            .query_map(after_refs.as_slice(), |row| {
                Ok(TimelineItem {
                    id: row.get(0)?,
                    item_type: "observation".to_string(),
                    title: row.get(2)?,
                    subtitle: row.get(3)?,
                    obs_type: Some(row.get::<_, String>(1)?),
                    project: row.get(4)?,
                    session_id: row.get(5)?,
                    created_at_epoch: row.get(6)?,
                    created_at: row.get(7)?,
                    is_anchor: false,
                })
            })
            .map_err(|e| e.to_string())?;

        for row in rows {
            if let Ok(item) = row {
                items.push(item);
            }
        }

        // Sort chronologically
        items.sort_by_key(|i| i.created_at_epoch);

        debug!(
            anchor_epoch = anchor_epoch,
            items = items.len(),
            "Timeline built"
        );

        Ok(items)
    }

    /// Format timeline items for display.
    pub fn format_timeline(&self, items: &[TimelineItem]) -> String {
        let mut output = String::from("# Timeline\n\n");

        for item in items {
            let marker = if item.is_anchor { ">>>" } else { "   " };
            let type_badge = item.obs_type.as_deref().unwrap_or("?");
            let title = item.title.as_deref().unwrap_or("untitled");
            let date = if item.created_at.len() >= 10 {
                &item.created_at[..10]
            } else {
                &item.created_at
            };

            output.push_str(&format!(
                "{} [#{}] [{}] {} ({})\n",
                marker, item.id, type_badge, title, date
            ));
        }

        output
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_format_empty_timeline() {
        let db = MemoryDatabase::open_memory().unwrap();
        let builder = TimelineBuilder::new(Arc::new(db));
        let formatted = builder.format_timeline(&[]);
        assert!(formatted.contains("# Timeline"));
    }
}
