"""
Tests for Schematron-3B Integration

Run with: pytest tests/test_schematron_integration.py -v
"""

import pytest
import json
from unittest.mock import MagicMock, patch


def test_html_cleaner_basic():
    """Test HTML cleaning functionality."""
    from python.helpers.schematron_extractor import HTMLCleaner
    
    cleaner = HTMLCleaner()
    
    html_with_script = """
    <html>
    <head><style>body{color:red}</style></head>
    <body>
        <script>alert('xss')</script>
        <h1>Title</h1>
        <p>Content</p>
    </body>
    </html>
    """
    
    cleaned = cleaner.clean(html_with_script)
    
    # Script should be removed
    assert "<script>" not in cleaned.lower() or "alert" not in cleaned
    # Content should remain
    assert "Title" in cleaned or "Content" in cleaned


def test_html_cleaner_empty():
    """Test HTML cleaner with empty input."""
    from python.helpers.schematron_extractor import HTMLCleaner
    
    cleaner = HTMLCleaner()
    assert cleaner.clean("") == ""
    assert cleaner.clean("   ") == ""
    assert cleaner.clean(None) == ""


def test_construct_prompt():
    """Test prompt construction."""
    from python.helpers.schematron_extractor import SchematronExtractor
    
    extractor = SchematronExtractor()
    schema = '{"type": "object", "properties": {"name": {"type": "string"}}}'
    html = "<html><body><h1>Test</h1></body></html>"
    
    messages = extractor._construct_prompt(schema, html)
    
    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    assert schema in messages[1]["content"]
    assert html in messages[1]["content"]
    assert "JSON Schema" in messages[1]["content"]


def test_schema_to_json_pydantic():
    """Test conversion of Pydantic model to JSON schema."""
    from python.helpers.schematron_extractor import SchematronExtractor
    from pydantic import BaseModel
    
    class TestModel(BaseModel):
        name: str
        age: int
    
    extractor = SchematronExtractor()
    schema_json = extractor._schema_to_json(TestModel)
    
    schema = json.loads(schema_json)
    assert "properties" in schema
    assert "name" in schema["properties"]
    assert "age" in schema["properties"]


def test_schema_to_json_dict():
    """Test conversion of dict to JSON schema string."""
    from python.helpers.schematron_extractor import SchematronExtractor
    
    extractor = SchematronExtractor()
    schema_dict = {"type": "object", "properties": {"x": {"type": "string"}}}
    
    schema_json = extractor._schema_to_json(schema_dict)
    
    assert json.loads(schema_json) == schema_dict


def test_schema_to_json_string():
    """Test passthrough of JSON schema string."""
    from python.helpers.schematron_extractor import SchematronExtractor
    
    extractor = SchematronExtractor()
    schema_str = '{"type": "string"}'
    
    result = extractor._schema_to_json(schema_str)
    
    assert result == schema_str


def test_not_loaded_error():
    """Test that using extractor without loading raises error."""
    from python.helpers.schematron_extractor import SchematronExtractor
    
    extractor = SchematronExtractor()
    
    with pytest.raises(RuntimeError, match="Model not loaded"):
        extractor.extract("<html></html>", {"type": "object"})


def test_provider_config():
    """Test provider configuration function."""
    from python.helpers.schematron_extractor import get_schematron_provider_config
    
    config = get_schematron_provider_config()
    
    assert config["name"] == "schematron"
    assert config["model"] == "inference-net/Schematron-3B"
    assert config["context_window"] == 131072
    assert config["supports_schema"] is True


@pytest.mark.skipif(
    not __import__("python.helpers.schematron_extractor", fromlist=["TRANSFORMERS_AVAILABLE"]).TRANSFORMERS_AVAILABLE,
    reason="Transformers not installed"
)
def test_model_loading():
    """Test model loading (requires transformers)."""
    from python.helpers.schematron_extractor import SchematronExtractor
    
    # Use a small model for testing
    extractor = SchematronExtractor("gpt2")  # Small model for testing
    
    # Mock the actual loading to avoid downloading
    with patch("transformers.AutoTokenizer.from_pretrained") as mock_tokenizer, \
         patch("transformers.AutoModelForCausalLM.from_pretrained") as mock_model:
        
        mock_tokenizer.return_value = MagicMock()
        mock_model.return_value = MagicMock()
        
        extractor.load()
        
        assert extractor.tokenizer is not None
        assert extractor.model is not None
        mock_tokenizer.assert_called_once()
        mock_model.assert_called_once()


def test_context_manager():
    """Test context manager functionality."""
    from python.helpers.schematron_extractor import schematron_context
    
    with patch("python.helpers.schematron_extractor.SchematronExtractor") as MockExtractor:
        mock_instance = MagicMock()
        MockExtractor.return_value = mock_instance
        
        with schematron_context("test-model") as extractor:
            pass
        
        mock_instance.load.assert_called_once()
        mock_instance.unload.assert_called_once()


def test_regex_fallback_cleaner():
    """Test regex-based HTML cleaning when lxml unavailable."""
    from python.helpers.schematron_extractor import HTMLCleaner
    
    cleaner = HTMLCleaner()
    
    # Force use regex cleaner
    cleaner.cleaner = None
    
    html = """
    <html>
    <script>malicious_code()</script>
    <style>.hidden{display:none}</style>
    <body onload="hack()">
        <a href="javascript:void(0)">Click</a>
        <h1>Safe Content</h1>
    </body>
    </html>
    """
    
    cleaned = cleaner._regex_clean(html)
    
    assert "malicious_code" not in cleaned
    assert "<script>" not in cleaned.lower()
    assert "<style>" not in cleaned.lower()
    assert "Safe Content" in cleaned


# Integration test markers
integration = pytest.mark.skipif(
    not pytest.config.getoption("--run-integration", default=False) if hasattr(pytest, "config") else True,
    reason="Integration tests disabled. Use --run-integration to enable."
)


@integration
def test_real_extraction():
    """
    Integration test with real model (requires GPU and model download).
    
    Run with: pytest --run-integration tests/test_schematron_integration.py::test_real_extraction
    """
    from python.helpers.schematron_extractor import extract_from_html
    from pydantic import BaseModel
    
    class SimpleResult(BaseModel):
        title: str
        price: float
    
    html = """
    <html>
    <body>
        <h1 class="title">Widget Pro</h1>
        <span class="price">$99.99</span>
    </body>
    </html>
    """
    
    result = extract_from_html(html, SimpleResult)
    
    assert result.title == "Widget Pro"
    assert result.price == 99.99


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
