"""
Fusion Swarms Of Agents - HTML to JSON Extractor

Rust-powered HTML extraction module with Ollama integration.

This module provides high-performance structured data extraction from HTML
using locally-hosted LLM models via Ollama.

Requirements:
    - Ollama running locally (http://localhost:11434)
    - Recommended model: qwen3-coder:latest (18GB)
    - Alternative models: glm-4.7-flash:latest, llama3.2:latest

Example:
    >>> from python.helpers.fusion_html_extractor import FusionHtmlExtractor
    >>> 
    >>> extractor = FusionHtmlExtractor()
    >>> result = extractor.extract("<html>...</html>", {"type": "object", ...})
"""

import json
import logging
import os
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass

# Try to import Rust extension
# If not available, fall back to pure Python implementation
try:
    from fusion_core import HtmlExtractor as _RustHtmlExtractor
    from fusion_core import extract_from_html as _rust_extract
    from fusion_core import clean_html as _rust_clean
    from fusion_core import get_extraction_provider_config as _rust_get_config
    _RUST_AVAILABLE = True
except ImportError:
    _RUST_AVAILABLE = False
    logging.warning(
        "Rust extension not available. Falling back to pure Python implementation. "
        "Install with: cd rust_core && maturin develop"
    )

logger = logging.getLogger("FusionHtmlExtractor")


@dataclass
class ExtractionConfig:
    """Configuration for HTML extraction."""
    model: str = "qwen3-coder:latest"
    temperature: float = 0.0
    max_tokens: int = 8192
    clean_html: bool = True
    validate_output: bool = True
    ollama_url: str = "http://localhost:11434"


class FusionHtmlExtractor:
    """
    High-performance HTML to JSON extractor powered by Rust.
    
    This extractor uses locally-hosted LLM models via Ollama to convert
    HTML content into structured JSON that conforms to a provided schema.
    
    Recommended models from your Ollama installation:
        - qwen3-coder:latest (18GB) - Best for extraction, 262K context
        - glm-4.7-flash:latest (19GB) - Fast inference
        - llama3.2:latest (2GB) - Small, fast, good for simple tasks
    
    Example:
        >>> extractor = FusionHtmlExtractor("qwen3-coder:latest")
        >>> schema = {
        ...     "type": "object",
        ...     "properties": {
        ...         "title": {"type": "string"},
        ...         "price": {"type": "number"}
        ...     }
        ... }
        >>> html = "<html><body><h1>Widget</h1><p>Price: $29.99</p></body></html>"
        >>> result = extractor.extract(html, schema)
        >>> print(result)
        {'title': 'Widget', 'price': 29.99}
    """
    
    # Prompt templates
    PROMPT_INTRO = (
        "You are going to be given a JSON schema following the standardized JSON "
        "Schema format. You are going to be given an HTML page and you are going "
        "to apply the schema to the HTML page however you see it as applicable "
        "and return the results in a JSON object. The schema is as follows:"
    )
    PROMPT_HTML = "Here is the HTML page:"
    PROMPT_OUTRO = "Return ONLY valid JSON conforming to the schema. No explanation."
    
    def __init__(
        self,
        model: str = "qwen3-coder:latest",
        temperature: float = 0.0,
        max_tokens: int = 8192,
        clean_html: bool = True,
    ):
        """
        Initialize the extractor.
        
        Args:
            model: Ollama model name to use
            temperature: Sampling temperature (0.0 for deterministic)
            max_tokens: Maximum tokens to generate
            clean_html: Whether to pre-clean HTML
        """
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.clean_html = clean_html
        
        # Initialize Rust extractor if available
        if _RUST_AVAILABLE:
            self._rust = _RustHtmlExtractor(model)
        else:
            self._rust = None
            self._ensure_ollama()
    
    def _ensure_ollama(self):
        """Check Ollama availability for Python fallback."""
        import requests
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=5)
            if response.status_code == 200:
                logger.info("Ollama is available")
            else:
                logger.warning(f"Ollama returned status {response.status_code}")
        except Exception as e:
            logger.warning(f"Ollama not available: {e}")
    
    def extract(
        self,
        html: str,
        schema: Union[Dict[str, Any], str],
        clean_html: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Extract structured data from HTML.
        
        Args:
            html: HTML content to extract from
            schema: JSON schema as dict or string
            clean_html: Override default cleaning behavior
            
        Returns:
            Extracted data as dictionary
        """
        should_clean = clean_html if clean_html is not None else self.clean_html
        
        # Clean HTML if requested
        if should_clean:
            html = self._clean_html(html)
        
        # Use Rust implementation if available
        if self._rust is not None:
            if isinstance(schema, str):
                schema = json.loads(schema)
            return self._rust.extract(html, schema)
        
        # Fall back to Python implementation
        return self._extract_python(html, schema)
    
    def _extract_python(self, html: str, schema: Union[Dict[str, Any], str]) -> Dict[str, Any]:
        """Pure Python extraction fallback using Ollama API."""
        import requests
        
        if isinstance(schema, dict):
            schema_str = json.dumps(schema, indent=2)
        else:
            schema_str = schema
            schema = json.loads(schema)
        
        # Build prompt
        prompt = f"""{self.PROMPT_INTRO}

{schema_str}

{self.PROMPT_HTML}

{html}

{self.PROMPT_OUTRO}"""

        # Call Ollama
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "format": "json",
                "stream": False,
                "options": {
                    "temperature": self.temperature,
                    "num_predict": self.max_tokens,
                }
            },
            timeout=300
        )
        response.raise_for_status()
        
        result = response.json()
        raw_output = result.get("response", "")
        
        # Parse JSON
        try:
            return json.loads(raw_output)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown
            import re
            json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw_output)
            if json_match:
                return json.loads(json_match.group(1))
            raise
    
    def _clean_html(self, html: str) -> str:
        """Clean HTML by removing scripts, styles, etc."""
        if self._rust is not None:
            return _rust_clean(html)
        
        # Python fallback
        import re
        
        # Remove scripts
        html = re.sub(r'<script[^>]*>[\s\S]*?</script>', '', html, flags=re.IGNORECASE)
        # Remove styles
        html = re.sub(r'<style[^>]*>[\s\S]*?</style>', '', html, flags=re.IGNORECASE)
        # Remove comments
        html = re.sub(r'<!--[\s\S]*?-->', '', html)
        # Remove event handlers
        html = re.sub(r'\s*on\w+="[^"]*"', '', html, flags=re.IGNORECASE)
        
        return html
    
    def is_ready(self) -> bool:
        """Check if extractor is ready (Ollama available)."""
        if self._rust is not None:
            # Note: This would need async handling
            return True
        
        import requests
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def available_models(self) -> List[str]:
        """Get list of available Ollama models."""
        import requests
        
        response = requests.get("http://localhost:11434/api/tags", timeout=10)
        response.raise_for_status()
        
        data = response.json()
        return [m["name"] for m in data.get("models", [])]


class SchemaBuilder:
    """Builder for creating JSON schemas programmatically."""
    
    def __init__(self, title: Optional[str] = None):
        self.schema = {
            "type": "object",
            "properties": {},
        }
        if title:
            self.schema["title"] = title
        self._required = []
    
    def add_string(self, name: str, description: Optional[str] = None, required: bool = False):
        """Add a string property."""
        prop = {"type": "string"}
        if description:
            prop["description"] = description
        self.schema["properties"][name] = prop
        if required:
            self._required.append(name)
        return self
    
    def add_number(self, name: str, description: Optional[str] = None, required: bool = False):
        """Add a number property."""
        prop = {"type": "number"}
        if description:
            prop["description"] = description
        self.schema["properties"][name] = prop
        if required:
            self._required.append(name)
        return self
    
    def add_integer(self, name: str, description: Optional[str] = None, required: bool = False):
        """Add an integer property."""
        prop = {"type": "integer"}
        if description:
            prop["description"] = description
        self.schema["properties"][name] = prop
        if required:
            self._required.append(name)
        return self
    
    def add_boolean(self, name: str, description: Optional[str] = None, required: bool = False):
        """Add a boolean property."""
        prop = {"type": "boolean"}
        if description:
            prop["description"] = description
        self.schema["properties"][name] = prop
        if required:
            self._required.append(name)
        return self
    
    def add_array(self, name: str, item_type: str, description: Optional[str] = None, required: bool = False):
        """Add an array property."""
        prop = {
            "type": "array",
            "items": {"type": item_type}
        }
        if description:
            prop["description"] = description
        self.schema["properties"][name] = prop
        if required:
            self._required.append(name)
        return self
    
    def add_object(self, name: str, properties: Dict[str, Any], description: Optional[str] = None, required: bool = False):
        """Add a nested object property."""
        prop = {
            "type": "object",
            "properties": properties
        }
        if description:
            prop["description"] = description
        self.schema["properties"][name] = prop
        if required:
            self._required.append(name)
        return self
    
    def build(self) -> Dict[str, Any]:
        """Build and return the schema."""
        if self._required:
            self.schema["required"] = self._required
        return self.schema


# Convenience functions

def extract_from_html(
    html: str,
    schema: Union[Dict[str, Any], str],
    model: str = "qwen3-coder:latest",
) -> Dict[str, Any]:
    """
    One-shot extraction function.
    
    Args:
        html: HTML content
        schema: JSON schema
        model: Ollama model to use
        
    Returns:
        Extracted data
    """
    extractor = FusionHtmlExtractor(model=model)
    return extractor.extract(html, schema)


def clean_html(html: str) -> str:
    """
    Clean HTML by removing scripts, styles, etc.
    
    Args:
        html: Raw HTML
        
    Returns:
        Cleaned HTML
    """
    if _RUST_AVAILABLE:
        return _rust_clean(html)
    
    extractor = FusionHtmlExtractor()
    return extractor._clean_html(html)


def get_provider_config() -> Dict[str, Any]:
    """Get default provider configuration."""
    if _RUST_AVAILABLE:
        return _rust_get_config()
    
    return {
        "name": "fusion_html_extractor",
        "display_name": "Fusion Swarms HTML Extractor",
        "default_model": "qwen3-coder:latest",
        "fallback_model": "glm-4.7-flash:latest",
        "task": "html_to_json_extraction",
        "context_window": 131072,
        "supports_schema": True,
        "requires_cleaning": True,
        "recommended_temp": 0.0,
        "recommended_max_tokens": 8192,
    }


# Example usage
if __name__ == "__main__":
    # Example: Extract product information
    html = """
    <html>
    <body>
        <h1 class="product-title">Super Widget Pro</h1>
        <span class="price">$199.99</span>
        <p class="description">The ultimate widget for professionals.</p>
    </body>
    </html>
    """
    
    schema = SchemaBuilder("Product")\
        .add_string("name", "Product name", required=True)\
        .add_number("price", "Price in USD")\
        .add_string("description", "Product description")\
        .build()
    
    print("Schema:", json.dumps(schema, indent=2))
    
    # Note: This would require Ollama to be running
    # result = extract_from_html(html, schema)
    # print("Result:", result)
