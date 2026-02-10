"""
Schematron-3B HTML-to-JSON Extraction Helper

Integrates Inference.net's Schematron-3B model for structured data extraction
from HTML pages using JSON Schema validation.

Requirements:
    pip install transformers torch huggingface-hub lxml pydantic

Usage:
    extractor = SchematronExtractor()
    result = extractor.extract(html_content, MyPydanticModel)
"""

import json
import logging
import re
from typing import Type, TypeVar, Optional, Dict, Any, Union
from contextlib import contextmanager

logger = logging.getLogger("SchematronExtractor")

T = TypeVar("T")

# Optional imports with fallbacks
try:
    from lxml.html.clean import Cleaner
    import lxml.html as LH
    LXML_AVAILABLE = True
except ImportError:
    LXML_AVAILABLE = False
    logger.warning("lxml not installed. HTML cleaning will be limited.")

try:
    from transformers import AutoTokenizer, AutoModelForCausalLM
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logger.warning("transformers/torch not installed. SchematronExtractor unavailable.")

try:
    from pydantic import BaseModel
    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False


class HTMLCleaner:
    """HTML cleaning utility matching Schematron training data preprocessing."""
    
    def __init__(self):
        self.cleaner = None
        if LXML_AVAILABLE:
            self.cleaner = Cleaner(
                scripts=True,
                javascript=True,
                style=True,
                inline_style=True,
                safe_attrs_only=False,
            )
    
    def clean(self, html: str) -> str:
        """
        Remove scripts, styles, and JavaScript from HTML.
        
        Args:
            html: Raw HTML string
            
        Returns:
            Cleaned HTML string
        """
        if not html or not html.strip():
            return ""
        
        if not LXML_AVAILABLE or self.cleaner is None:
            # Fallback: basic regex cleaning
            return self._regex_clean(html)
        
        try:
            doc = LH.fromstring(html)
            cleaned = self.cleaner.clean_html(doc)
            return LH.tostring(cleaned, encoding="unicode")
        except Exception as e:
            logger.warning(f"lxml cleaning failed: {e}. Falling back to regex.")
            return self._regex_clean(html)
    
    def _regex_clean(self, html: str) -> str:
        """Basic regex-based HTML cleaning as fallback."""
        # Remove script tags and content
        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        # Remove style tags and content
        html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
        # Remove event handlers
        html = re.sub(r'\s*on\w+="[^"]*"', '', html, flags=re.IGNORECASE)
        # Remove javascript: URLs
        html = re.sub(r'href="javascript:[^"]*"', '', html, flags=re.IGNORECASE)
        return html


class SchematronExtractor:
    """
    Schematron-3B/8B model wrapper for HTML-to-JSON extraction.
    
    This model specializes in converting HTML to structured JSON that conforms
    to a provided schema. It's particularly useful for web scraping and data
    ingestion tasks.
    
    Model Details:
        - Context window: 128K tokens
        - Input: HTML + JSON Schema
        - Output: Schema-conformant JSON
        - Recommended temperature: 0.0
        - Use JSON mode for deterministic output
    
    Example:
        >>> extractor = SchematronExtractor(model_name="inference-net/Schematron-3B")
        >>> 
        >>> class Product(BaseModel):
        ...     name: str
        ...     price: float
        ...     description: Optional[str]
        ...
        >>> html = "<html><body><h1>Widget</h1><p>Price: $19.99</p></body></html>"
        >>> result = extractor.extract(html, Product)
        >>> print(result)
        Product(name='Widget', price=19.99, description=None)
    """
    
    # Prompt templates as specified in model documentation
    PROMPT_PART_ONE = (
        "You are going to be given a JSON schema following the standardized JSON "
        "Schema format. You are going to be given a HTML page and you are going "
        "to apply the schema to the HTML page however you see it as applicable "
        "and return the results in a JSON object. The schema is as follows:"
    )
    PROMPT_PART_TWO = "Here is the HTML page:"
    PROMPT_PART_THREE = "MAKE SURE ITS VALID JSON."
    
    DEFAULT_SYSTEM_PROMPT = "You are a helpful assistant"
    
    def __init__(
        self,
        model_name: str = "inference-net/Schematron-3B",
        device: Optional[str] = None,
        load_in_8bit: bool = False,
        load_in_4bit: bool = False,
        max_memory: Optional[Dict[str, str]] = None,
        trust_remote_code: bool = False,
    ):
        """
        Initialize Schematron extractor.
        
        Args:
            model_name: HuggingFace model name (Schematron-3B or Schematron-8B)
            device: Device to load model on ('cuda', 'cpu', or None for auto)
            load_in_8bit: Use 8-bit quantization to reduce VRAM
            load_in_4bit: Use 4-bit quantization for minimal VRAM
            max_memory: Per-device memory limits (e.g., {'cuda:0': '14GiB'})
            trust_remote_code: Allow custom model architectures
        """
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError(
                "SchematronExtractor requires transformers and torch. "
                "Install with: pip install transformers torch"
            )
        
        self.model_name = model_name
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.html_cleaner = HTMLCleaner()
        
        self.tokenizer = None
        self.model = None
        self._load_in_8bit = load_in_8bit
        self._load_in_4bit = load_in_4bit
        self._max_memory = max_memory
        self._trust_remote_code = trust_remote_code
        
        logger.info(f"SchematronExtractor initialized (model: {model_name}, device: {self.device})")
    
    def load(self) -> "SchematronExtractor":
        """
        Load the model and tokenizer. Call this before extraction.
        
        Returns:
            Self for method chaining
        """
        if self.model is not None:
            return self
        
        logger.info(f"Loading {self.model_name}...")
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name,
            trust_remote_code=self._trust_remote_code,
        )
        
        # Set up model loading arguments
        model_kwargs = {
            "torch_dtype": torch.float16 if self.device == "cuda" else torch.float32,
            "trust_remote_code": self._trust_remote_code,
        }
        
        if self._load_in_4bit:
            from transformers import BitsAndBytesConfig
            model_kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.float16,
            )
            logger.info("Using 4-bit quantization")
        elif self._load_in_8bit:
            model_kwargs["load_in_8bit"] = True
            logger.info("Using 8-bit quantization")
        elif self._max_memory:
            model_kwargs["max_memory"] = self._max_memory
            model_kwargs["device_map"] = "auto"
        else:
            model_kwargs["device_map"] = self.device
        
        # Load model
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            **model_kwargs
        )
        
        logger.info("Model loaded successfully")
        return self
    
    def unload(self) -> None:
        """Unload model to free GPU memory."""
        if self.model is not None:
            del self.model
            self.model = None
        if self.tokenizer is not None:
            del self.tokenizer
            self.tokenizer = None
        torch.cuda.empty_cache()
        logger.info("Model unloaded")
    
    def _construct_prompt(self, schema: str, html: str) -> list:
        """Construct the prompt messages for the model."""
        user_prompt = (
            self.PROMPT_PART_ONE + "\n\n" +
            schema + "\n\n" +
            self.PROMPT_PART_TWO + "\n\n" +
            html + "\n\n" +
            self.PROMPT_PART_THREE
        )
        
        return [
            {"role": "system", "content": self.DEFAULT_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]
    
    def _schema_to_json(self, schema_obj: Any) -> str:
        """Convert Pydantic model or dict schema to JSON string."""
        if PYDANTIC_AVAILABLE and isinstance(schema_obj, type) and issubclass(schema_obj, BaseModel):
            return json.dumps(schema_obj.model_json_schema())
        elif isinstance(schema_obj, dict):
            return json.dumps(schema_obj)
        elif isinstance(schema_obj, str):
            return schema_obj
        else:
            raise ValueError(f"Schema must be Pydantic model, dict, or JSON string, got {type(schema_obj)}")
    
    def extract(
        self,
        html: str,
        schema: Union[Type[T], Dict[str, Any], str],
        clean_html: bool = True,
        temperature: float = 0.0,
        max_new_tokens: int = 8192,
        do_sample: bool = False,
        return_raw: bool = False,
    ) -> Union[T, Dict[str, Any], str]:
        """
        Extract structured data from HTML using Schematron.
        
        Args:
            html: Raw HTML content to extract from
            schema: Target schema (Pydantic model, dict, or JSON schema string)
            clean_html: Whether to clean HTML (remove scripts/styles)
            temperature: Sampling temperature (0.0 for deterministic)
            max_new_tokens: Maximum tokens to generate
            do_sample: Whether to use sampling (False for deterministic)
            return_raw: Return raw JSON string instead of parsed object
            
        Returns:
            Parsed object matching schema, or raw JSON string if return_raw=True
            
        Raises:
            RuntimeError: If model not loaded
            ValueError: If extraction fails or JSON is invalid
        """
        if self.model is None or self.tokenizer is None:
            raise RuntimeError("Model not loaded. Call load() first.")
        
        # Clean HTML if requested
        if clean_html:
            html = self.html_cleaner.clean(html)
        
        # Convert schema to JSON string
        schema_json = self._schema_to_json(schema)
        
        # Construct prompt
        messages = self._construct_prompt(schema_json, html)
        
        # Apply chat template
        prompt = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )
        
        # Tokenize
        inputs = self.tokenizer(prompt, return_tensors="pt")
        if self.device == "cuda" and not self._load_in_8bit and not self._load_in_4bit:
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Generate
        logger.debug(f"Generating with temperature={temperature}, max_new_tokens={max_new_tokens}")
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                do_sample=do_sample,
                pad_token_id=self.tokenizer.eos_token_id,
            )
        
        # Decode
        generated_text = self.tokenizer.decode(
            outputs[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True
        )
        
        if return_raw:
            return generated_text
        
        # Parse JSON
        try:
            parsed = json.loads(generated_text)
        except json.JSONDecodeError as e:
            # Try to extract JSON from markdown code blocks
            json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', generated_text)
            if json_match:
                try:
                    parsed = json.loads(json_match.group(1))
                except json.JSONDecodeError:
                    raise ValueError(f"Failed to parse extracted JSON: {e}\nRaw output: {generated_text[:500]}")
            else:
                raise ValueError(f"Failed to parse extracted JSON: {e}\nRaw output: {generated_text[:500]}")
        
        # Convert to Pydantic model if provided
        if PYDANTIC_AVAILABLE and isinstance(schema, type) and issubclass(schema, BaseModel):
            return schema(**parsed)
        
        return parsed
    
    def extract_batch(
        self,
        html_items: list,
        schema: Union[Type[T], Dict[str, Any], str],
        clean_html: bool = True,
        temperature: float = 0.0,
        max_new_tokens: int = 8192,
        batch_size: int = 1,
    ) -> list:
        """
        Extract from multiple HTML documents (sequential processing).
        
        Args:
            html_items: List of HTML strings
            schema: Target schema
            clean_html: Whether to clean HTML
            temperature: Sampling temperature
            max_new_tokens: Max tokens per extraction
            batch_size: Number of items to process (currently sequential only)
            
        Returns:
            List of extracted results
        """
        results = []
        for i, html in enumerate(html_items):
            logger.debug(f"Processing batch item {i+1}/{len(html_items)}")
            try:
                result = self.extract(
                    html=html,
                    schema=schema,
                    clean_html=clean_html,
                    temperature=temperature,
                    max_new_tokens=max_new_tokens,
                )
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to extract item {i}: {e}")
                results.append(None)
        return results


@contextmanager
def schematron_context(*args, **kwargs):
    """
    Context manager for SchematronExtractor that auto-loads and unloads.
    
    Example:
        >>> with schematron_context("inference-net/Schematron-3B") as extractor:
        ...     result = extractor.extract(html, schema)
    """
    extractor = SchematronExtractor(*args, **kwargs)
    try:
        extractor.load()
        yield extractor
    finally:
        extractor.unload()


# Convenience function for quick extraction
def extract_from_html(
    html: str,
    schema: Union[Type[T], Dict[str, Any], str],
    model_name: str = "inference-net/Schematron-3B",
    **kwargs
) -> T:
    """
    One-shot extraction function that handles model loading/unloading.
    
    Args:
        html: HTML content
        schema: Target schema
        model_name: Model to use
        **kwargs: Additional arguments for extract()
        
    Returns:
        Extracted data matching schema
    """
    with schematron_context(model_name) as extractor:
        return extractor.extract(html, schema, **kwargs)


# Integration with provider system for Fusion Swarms
def get_schematron_provider_config() -> Dict[str, Any]:
    """
    Get configuration for integrating Schematron into the provider system.
    
    Returns:
        Provider configuration dict
    """
    return {
        "name": "schematron",
        "display_name": "Schematron HTML Extractor",
        "model": "inference-net/Schematron-3B",
        "fallback_model": "inference-net/Schematron-8B",
        "task": "html_to_json_extraction",
        "context_window": 131072,
        "supports_schema": True,
        "requires_cleaning": True,
        "recommended_temp": 0.0,
        "recommended_max_tokens": 8192,
    }
