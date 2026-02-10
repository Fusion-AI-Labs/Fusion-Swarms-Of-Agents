"""
HTML Extractor Tool - Extract structured data from HTML using Ollama LLMs
"""
import asyncio
from typing import Optional
from agent import Agent
from python.helpers.tool import Tool, Response
from python.helpers.print_style import PrintStyle
import json


class HtmlExtractor(Tool):
    """
    Tool for extracting structured data from HTML content using local Ollama LLMs.
    
    This tool uses the Fusion HTML Extractor Rust core with PyO3 bindings
    to clean HTML and extract structured data according to a JSON schema.
    
    Example usage:
    {
        "html": "<html><body><h1>Title</h1><p>Content</p></body></html>",
        "schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "content": {"type": "string"}
            }
        },
        "model": "qwen3-coder:latest"  // optional
    }
    """

    async def execute(self, **kwargs) -> Response:
        try:
            # Import the Rust extension
            try:
                from fusion_core import HtmlExtractor as RustHtmlExtractor
            except ImportError:
                return Response(
                    message="Error: Fusion Core not available. Make sure the Rust extension is built and installed.",
                    break_loop=False
                )

            # Get arguments
            html: str = self.args.get("html", "").strip()
            schema_str: str = self.args.get("schema", "")
            model: Optional[str] = self.args.get("model", None)
            clean_only: bool = self.args.get("clean_only", False)

            if not html:
                return Response(
                    message="Error: No HTML content provided. Please provide HTML content in the 'html' parameter.",
                    break_loop=False
                )

            # Initialize extractor
            extractor = RustHtmlExtractor(model)

            # If clean_only mode, just return cleaned HTML
            if clean_only:
                cleaned = RustHtmlExtractor.clean_html(html)
                return Response(
                    message=f"HTML cleaned successfully.\n\nOriginal length: {len(html)} chars\nCleaned length: {len(cleaned)} chars\n\nCleaned HTML:\n```html\n{cleaned[:2000]}{'...' if len(cleaned) > 2000 else ''}\n```",
                    break_loop=False
                )

            # Validate schema
            if not schema_str:
                return Response(
                    message="Error: No schema provided. Please provide a JSON schema in the 'schema' parameter defining what to extract.",
                    break_loop=False
                )

            try:
                schema = json.loads(schema_str) if isinstance(schema_str, str) else schema_str
            except json.JSONDecodeError as e:
                return Response(
                    message=f"Error: Invalid JSON schema: {e}",
                    break_loop=False
                )

            # Clean HTML first
            self.set_progress("Cleaning HTML...")
            cleaned_html = RustHtmlExtractor.clean_html(html)
            self.set_progress(f"HTML cleaned: {len(html)} -> {len(cleaned_html)} chars. Extracting data with Ollama LLM...")

            # Perform extraction
            try:
                result = await extractor.extract(cleaned_html, schema_str)
                
                if result and "data" in result:
                    extracted_data = result["data"]
                    # Try to parse the inner data string if it's JSON
                    try:
                        if isinstance(extracted_data, str):
                            extracted_data = json.loads(extracted_data)
                    except json.JSONDecodeError:
                        pass
                    
                    formatted_result = json.dumps(extracted_data, indent=2)
                    
                    return Response(
                        message=f"Extraction complete!\n\nExtracted data:\n```json\n{formatted_result}\n```",
                        break_loop=False,
                        additional={"extracted_data": extracted_data}
                    )
                else:
                    return Response(
                        message=f"Extraction returned empty result. The LLM may not have found the requested fields in the HTML.",
                        break_loop=False
                    )
                    
            except Exception as e:
                return Response(
                    message=f"Extraction failed: {str(e)}. Make sure Ollama is running and the model is available.",
                    break_loop=False
                )

        except Exception as e:
            return Response(
                message=f"Error using HTML Extractor: {str(e)}",
                break_loop=False
            )
