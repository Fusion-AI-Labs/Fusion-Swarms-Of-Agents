//! JSON Schema handling for extraction

use super::types::{ExtractionError, ExtractionResult, FieldType};
use regex::Regex;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::HashMap;

/// JSON Schema for extraction
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Schema {
    /// Schema title
    #[serde(skip_serializing_if = "Option::is_none")]
    pub title: Option<String>,
    /// Schema description
    #[serde(skip_serializing_if = "Option::is_none")]
    pub description: Option<String>,
    /// Schema type
    #[serde(rename = "type")]
    pub schema_type: String,
    /// Required fields
    #[serde(skip_serializing_if = "Option::is_none")]
    pub required: Option<Vec<String>>,
    /// Properties for object type
    #[serde(skip_serializing_if = "Option::is_none")]
    pub properties: Option<HashMap<String, SchemaProperty>>,
    /// Additional properties allowed
    #[serde(rename = "additionalProperties", skip_serializing_if = "Option::is_none")]
    pub additional_properties: Option<bool>,
    /// Raw JSON (stored for serialization)
    #[serde(skip)]
    raw_json: String,
}

/// Schema property definition
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SchemaProperty {
    /// Property type
    #[serde(rename = "type")]
    pub property_type: String,
    /// Property description
    #[serde(skip_serializing_if = "Option::is_none")]
    pub description: Option<String>,
    /// Format (date, email, uri, etc.)
    #[serde(skip_serializing_if = "Option::is_none")]
    pub format: Option<String>,
    /// For arrays: item schema
    #[serde(skip_serializing_if = "Option::is_none")]
    pub items: Option<Box<SchemaProperty>>,
    /// For objects: nested properties
    #[serde(skip_serializing_if = "Option::is_none")]
    pub properties: Option<HashMap<String, SchemaProperty>>,
    /// Enum values
    #[serde(rename = "enum", skip_serializing_if = "Option::is_none")]
    pub enum_values: Option<Vec<Value>>,
    /// Default value
    #[serde(skip_serializing_if = "Option::is_none")]
    pub default: Option<Value>,
}

impl Schema {
    /// Create schema from JSON string
    pub fn from_json(json_str: &str) -> ExtractionResult<Self> {
        let schema: Schema = serde_json::from_str(json_str)
            .map_err(|e| ExtractionError::InvalidSchema(e.to_string()))?;
        
        Ok(Schema {
            raw_json: json_str.to_string(),
            ..schema
        })
    }

    /// Create schema from JSON Value
    pub fn from_value(value: Value) -> ExtractionResult<Self> {
        let json_str = value.to_string();
        Self::from_json(&json_str)
    }

    /// Get the raw JSON string
    pub fn to_json(&self) -> String {
        serde_json::to_string_pretty(self).unwrap_or_else(|_| self.raw_json.clone())
    }

    /// Create a simple object schema builder
    pub fn builder() -> SchemaBuilder {
        SchemaBuilder::default()
    }

    /// Get required fields
    pub fn required_fields(&self) -> Vec<String> {
        self.required.clone().unwrap_or_default()
    }

    /// Get all property names
    pub fn property_names(&self) -> Vec<String> {
        self.properties
            .as_ref()
            .map(|p| p.keys().cloned().collect())
            .unwrap_or_default()
    }

    /// Validate a JSON value against this schema (basic validation)
    pub fn validate(&self, value: &Value) -> ExtractionResult<()> {
        // Check type
        match self.schema_type.as_str() {
            "object" => {
                if !value.is_object() {
                    return Err(ExtractionError::ValidationError(
                        format!("Expected object, got {}", value)
                    ));
                }
                
                let obj = value.as_object().unwrap();
                
                // Check required fields
                if let Some(required) = &self.required {
                    for field in required {
                        if !obj.contains_key(field) {
                            return Err(ExtractionError::ValidationError(
                                format!("Missing required field: {}", field)
                            ));
                        }
                    }
                }
            }
            "array" => {
                if !value.is_array() {
                    return Err(ExtractionError::ValidationError(
                        format!("Expected array, got {}", value)
                    ));
                }
            }
            "string" => {
                if !value.is_string() {
                    return Err(ExtractionError::ValidationError(
                        format!("Expected string, got {}", value)
                    ));
                }
            }
            "number" => {
                if !value.is_number() {
                    return Err(ExtractionError::ValidationError(
                        format!("Expected number, got {}", value)
                    ));
                }
            }
            "integer" => {
                if !value.is_i64() && !value.is_u64() {
                    return Err(ExtractionError::ValidationError(
                        format!("Expected integer, got {}", value)
                    ));
                }
            }
            "boolean" => {
                if !value.is_boolean() {
                    return Err(ExtractionError::ValidationError(
                        format!("Expected boolean, got {}", value)
                    ));
                }
            }
            _ => {}
        }
        
        Ok(())
    }

    /// Extract schema example from properties
    pub fn generate_example(&self) -> Value {
        match self.schema_type.as_str() {
            "object" => {
                let mut example = serde_json::Map::new();
                if let Some(props) = &self.properties {
                    for (name, prop) in props.iter() {
                        example.insert(name.clone(), prop.generate_example());
                    }
                }
                Value::Object(example)
            }
            "array" => Value::Array(vec![]),
            "string" => Value::String("example".to_string()),
            "number" => Value::from(0.0),
            "integer" => Value::from(0),
            "boolean" => Value::Bool(false),
            _ => Value::Null,
        }
    }
}

impl SchemaProperty {
    /// Generate example value for this property
    fn generate_example(&self) -> Value {
        match self.property_type.as_str() {
            "string" => {
                if let Some(fmt) = &self.format {
                    match fmt.as_str() {
                        "date" => Value::String("2024-01-01".to_string()),
                        "date-time" => Value::String("2024-01-01T00:00:00Z".to_string()),
                        "email" => Value::String("example@email.com".to_string()),
                        "uri" => Value::String("https://example.com".to_string()),
                        _ => Value::String("example".to_string()),
                    }
                } else {
                    Value::String("example".to_string())
                }
            }
            "number" => Value::from(0.0),
            "integer" => Value::from(0),
            "boolean" => Value::Bool(false),
            "array" => {
                if let Some(items) = &self.items {
                    Value::Array(vec![items.generate_example()])
                } else {
                    Value::Array(vec![])
                }
            }
            "object" => {
                let mut obj = serde_json::Map::new();
                if let Some(props) = &self.properties {
                    for (name, prop) in props.iter() {
                        obj.insert(name.clone(), prop.generate_example());
                    }
                }
                Value::Object(obj)
            }
            _ => Value::Null,
        }
    }
}

/// Schema builder for programmatic construction
#[derive(Default)]
pub struct SchemaBuilder {
    title: Option<String>,
    description: Option<String>,
    required: Vec<String>,
    properties: HashMap<String, SchemaProperty>,
}

impl SchemaBuilder {
    pub fn title(mut self, title: impl Into<String>) -> Self {
        self.title = Some(title.into());
        self
    }

    pub fn description(mut self, description: impl Into<String>) -> Self {
        self.description = Some(description.into());
        self
    }

    pub fn add_property(
        mut self,
        name: impl Into<String>,
        property_type: impl Into<String>,
        description: Option<impl Into<String>>,
    ) -> Self {
        let name = name.into();
        let prop = SchemaProperty {
            property_type: property_type.into(),
            description: description.map(|d| d.into()),
            format: None,
            items: None,
            properties: None,
            enum_values: None,
            default: None,
        };
        self.properties.insert(name, prop);
        self
    }

    pub fn add_required(mut self, name: impl Into<String>) -> Self {
        self.required.push(name.into());
        self
    }

    pub fn build(self) -> Schema {
        Schema {
            title: self.title,
            description: self.description,
            schema_type: "object".to_string(),
            required: if self.required.is_empty() {
                None
            } else {
                Some(self.required)
            },
            properties: if self.properties.is_empty() {
                None
            } else {
                Some(self.properties)
            },
            additional_properties: Some(false),
            raw_json: String::new(),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_schema_from_json() {
        let json = r#"{
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "age": {"type": "integer"}
            },
            "required": ["name"]
        }"#;

        let schema = Schema::from_json(json).unwrap();
        assert_eq!(schema.schema_type, "object");
        assert_eq!(schema.required_fields(), vec!["name"]);
        assert!(schema.property_names().contains(&"name".to_string()));
        assert!(schema.property_names().contains(&"age".to_string()));
    }

    #[test]
    fn test_schema_validation() {
        let json = r#"{
            "type": "object",
            "properties": {
                "name": {"type": "string"}
            },
            "required": ["name"]
        }"#;

        let schema = Schema::from_json(json).unwrap();
        
        // Valid
        let valid = serde_json::json!({"name": "John"});
        assert!(schema.validate(&valid).is_ok());

        // Missing required
        let invalid = serde_json::json!({});
        assert!(schema.validate(&invalid).is_err());

        // Wrong type
        let wrong_type = serde_json::json!("not an object");
        assert!(schema.validate(&wrong_type).is_err());
    }

    #[test]
    fn test_schema_builder() {
        let schema = Schema::builder()
            .title("Product")
            .description("A product schema")
            .add_property("name", "string", Some::<&str>("Product name"))
            .add_property("price", "number", None::<&str>)
            .add_required("name")
            .build();

        assert_eq!(schema.title, Some("Product".to_string()));
        assert!(schema.properties.is_some());
        assert_eq!(schema.required_fields(), vec!["name"]);
    }

    #[test]
    fn test_generate_example() {
        let schema = Schema::builder()
            .add_property("name", "string", None::<&str>)
            .add_property("count", "integer", None::<&str>)
            .build();

        let example = schema.generate_example();
        assert!(example.is_object());
        
        let obj = example.as_object().unwrap();
        assert_eq!(obj.get("name"), Some(&Value::String("example".to_string())));
        assert_eq!(obj.get("count"), Some(&Value::from(0)));
    }
}
