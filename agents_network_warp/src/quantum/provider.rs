//! LLM Provider Selector
//! 
//! Uses quantum optimization to select optimal LLM provider
//! based on: cost, latency, quality, queue depth

use super::annealing::QuantumOptimizer;
use ndarray::Array2;
use serde::{Deserialize, Serialize};

/// Provider information
#[derive(Debug, Clone)]
pub struct ProviderInfo {
    pub name: String,
    pub quality_score: f64,    // 0-100
    pub cost_per_token: f64,   // Normalized
    pub avg_latency_ms: f64,   // Average response time
    pub queue_depth: usize,    // Current pending requests
    pub max_capacity: usize,   // Max concurrent requests
}

/// Provider selection result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProviderSelection {
    pub selected_provider: String,
    pub confidence: f64,
    pub estimated_cost: f64,
    pub estimated_latency_ms: f64,
    pub alternatives: Vec<String>,
}

/// Quantum-inspired provider selector
pub struct ProviderSelector {
    quantum: QuantumOptimizer,
}

impl ProviderSelector {
    pub fn new() -> Self {
        Self {
            quantum: QuantumOptimizer::fast(), // Fast for real-time routing
        }
    }

    /// Build weight matrix for provider selection
    fn build_provider_matrix(
        &self,
        providers: &[ProviderInfo],
        request_complexity: f64, // 0-1 (simple to complex)
        urgency: f64,            // 0-1 (low to high)
    ) -> Array2<f64> {
        let n = providers.len();
        let mut weights = Array2::zeros((n, n));
        
        for (i, provider) in providers.iter().enumerate() {
            // Self-score for this provider
            let mut score = 0.0;
            
            // Quality factor (higher is better)
            score += provider.quality_score * 2.0;
            
            // Cost factor (lower cost = higher score)
            let cost_score = (1.0 - provider.cost_per_token.min(1.0)) * 100.0;
            score += cost_score * (1.0 - urgency); // Less important when urgent
            
            // Latency factor (lower is better)
            let latency_score = (1000.0 / (provider.avg_latency_ms + 1.0)).min(100.0);
            score += latency_score * urgency; // More important when urgent
            
            // Capacity factor (available slots)
            let available = provider.max_capacity.saturating_sub(provider.queue_depth);
            let capacity_score = (available as f64 / provider.max_capacity.max(1) as f64) * 50.0;
            score += capacity_score;
            
            // Complexity match
            if request_complexity > 0.7 {
                // Complex requests need high-quality providers
                score *= provider.quality_score / 100.0;
            }
            
            weights[[i, i]] = score;
            
            // Cross-interactions: penalize selecting multiple providers
            for j in 0..n {
                if i != j {
                    weights[[i, j]] = -50.0; // We only want ONE provider
                }
            }
        }
        
        weights
    }

    /// Select optimal provider for a request
    pub fn select_provider(
        &self,
        providers: &[ProviderInfo],
        request_complexity: f64,
        urgency: f64,
    ) -> ProviderSelection {
        if providers.is_empty() {
            return ProviderSelection {
                selected_provider: "none".to_string(),
                confidence: 0.0,
                estimated_cost: 0.0,
                estimated_latency_ms: 0.0,
                alternatives: vec![],
            };
        }
        
        if providers.len() == 1 {
            let p = &providers[0];
            return ProviderSelection {
                selected_provider: p.name.clone(),
                confidence: 1.0,
                estimated_cost: p.cost_per_token,
                estimated_latency_ms: p.avg_latency_ms,
                alternatives: vec![],
            };
        }
        
        // Build and optimize
        let weights = self.build_provider_matrix(providers, request_complexity, urgency);
        let spins = self.quantum.optimize(&weights);
        
        // Find selected provider (spin = 1)
        let mut selected_idx = 0;
        let mut max_score = f64::MIN;
        
        for (i, &spin) in spins.iter().enumerate() {
            if spin == 1 {
                let score = weights[[i, i]];
                if score > max_score {
                    max_score = score;
                    selected_idx = i;
                }
            }
        }
        
        let selected = &providers[selected_idx];
        
        // Get alternatives (next best providers)
        let mut alternatives: Vec<(String, f64)> = providers
            .iter()
            .enumerate()
            .filter(|(i, _)| *i != selected_idx)
            .map(|(_, p)| (p.name.clone(), weights[[0, 0]])) // Simplified
            .collect();
        alternatives.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap());
        
        ProviderSelection {
            selected_provider: selected.name.clone(),
            confidence: (max_score / 300.0).min(1.0), // Normalize
            estimated_cost: selected.cost_per_token,
            estimated_latency_ms: selected.avg_latency_ms,
            alternatives: alternatives.into_iter().map(|(n, _)| n).take(3).collect(),
        }
    }

    /// Batch select providers for multiple requests
    pub fn select_providers_batch(
        &self,
        providers: &[ProviderInfo],
        requests: &[(f64, f64)], // (complexity, urgency) pairs
    ) -> Vec<ProviderSelection> {
        requests
            .iter()
            .map(|(complexity, urgency)| {
                self.select_provider(providers, *complexity, *urgency)
            })
            .collect()
    }
}

impl Default for ProviderSelector {
    fn default() -> Self {
        Self::new()
    }
}
