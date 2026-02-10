"""
Schematron-3B Usage Examples for Fusion Swarms

This file demonstrates various use cases for Schematron-3B integration
in your codebase.
"""

from typing import Optional, List
from pydantic import BaseModel, Field


# =============================================================================
# Example 1: Product Extraction from E-commerce HTML
# =============================================================================

class Product(BaseModel):
    """Schema for extracting product information from e-commerce pages."""
    name: str = Field(description="Product name/title")
    price: Optional[float] = Field(None, description="Current price in USD")
    original_price: Optional[float] = Field(None, description="Original price if on sale")
    currency: str = Field(default="USD", description="Price currency code")
    description: Optional[str] = Field(None, description="Product description")
    brand: Optional[str] = Field(None, description="Product brand/manufacturer")
    sku: Optional[str] = Field(None, description="Stock keeping unit")
    in_stock: Optional[bool] = Field(None, description="Availability status")
    categories: List[str] = Field(default_factory=list, description="Product categories")
    images: List[str] = Field(default_factory=list, description="Image URLs")
    rating: Optional[float] = Field(None, description="Average rating (1-5)")
    review_count: Optional[int] = Field(None, description="Number of reviews")


# Example HTML (simplified)
SAMPLE_PRODUCT_HTML = """
<!DOCTYPE html>
<html>
<head><title>SuperWidget Pro - TechStore</title></head>
<body>
    <div class="product">
        <h1 class="product-title">SuperWidget Pro</h1>
        <span class="brand">TechCorp</span>
        <div class="pricing">
            <span class="price">$199.99</span>
            <span class="original-price">$249.99</span>
        </div>
        <div class="description">
            <p>The ultimate widget for professionals. Features 10x performance improvement.</p>
        </div>
        <div class="availability in-stock">In Stock</div>
        <span class="sku">SW-PRO-2024</span>
        <div class="categories">
            <span>Electronics</span>
            <span>Widgets</span>
            <span>Professional</span>
        </div>
        <img src="https://example.com/product1.jpg" class="main-image"/>
        <img src="https://example.com/product2.jpg" class="gallery-image"/>
        <div class="reviews">
            <span class="rating">4.5</span>
            <span class="count">1,234 reviews</span>
        </div>
    </div>
</body>
</html>
"""


def example_product_extraction():
    """Example: Extract product data from HTML."""
    from python.helpers.schematron_extractor import extract_from_html
    
    print("=" * 60)
    print("Example 1: Product Extraction")
    print("=" * 60)
    
    product = extract_from_html(
        html=SAMPLE_PRODUCT_HTML,
        schema=Product,
        model_name="inference-net/Schematron-3B"
    )
    
    print(f"Extracted: {product}")
    print()
    return product


# =============================================================================
# Example 2: News Article Extraction
# =============================================================================

class NewsArticle(BaseModel):
    """Schema for extracting news article content."""
    title: str
    author: Optional[str] = None
    publication_date: Optional[str] = None
    summary: Optional[str] = None
    content: str
    tags: List[str] = Field(default_factory=list)
    source: Optional[str] = None


SAMPLE_NEWS_HTML = """
<!DOCTYPE html>
<html>
<head><title>AI Breakthrough Announced</title></head>
<body>
    <article>
        <h1>Scientists Announce Major AI Breakthrough in Natural Language Processing</h1>
        <div class="byline">
            By <span class="author">Jane Smith</span> | 
            <time datetime="2024-03-15">March 15, 2024</time>
        </div>
        <div class="summary">
            Researchers have developed a new technique that improves LLM efficiency by 50%.
        </div>
        <div class="article-content">
            <p>In a groundbreaking study published today, researchers from Tech University 
            unveiled a revolutionary approach to transformer architecture optimization.</p>
            <p>The new method, called "Efficient Attention Routing," reduces computational 
            overhead while maintaining output quality across various benchmarks.</p>
        </div>
        <div class="tags">
            <span>Artificial Intelligence</span>
            <span>Machine Learning</span>
            <span>Research</span>
        </div>
        <span class="source">Tech Daily News</span>
    </article>
</body>
</html>
"""


def example_news_extraction():
    """Example: Extract news article from HTML."""
    from python.helpers.schematron_extractor import SchematronExtractor
    
    print("=" * 60)
    print("Example 2: News Article Extraction")
    print("=" * 60)
    
    # Using context manager for automatic cleanup
    with SchematronExtractor("inference-net/Schematron-3B") as extractor:
        article = extractor.extract(SAMPLE_NEWS_HTML, NewsArticle)
    
    print(f"Title: {article.title}")
    print(f"Author: {article.author}")
    print(f"Tags: {article.tags}")
    print()
    return article


# =============================================================================
# Example 3: Search Result Extraction (for Web-Augmented RAG)
# =============================================================================

class SearchResult(BaseModel):
    """Schema for extracting search results."""
    query: str
    results: List[dict] = Field(default_factory=list, description="Top search results")
    answer: Optional[str] = Field(None, description="Direct answer if available")
    sources: List[str] = Field(default_factory=list, description="Source URLs")


SAMPLE_SEARCH_HTML = """
<!DOCTYPE html>
<html>
<body>
    <div class="search-results">
        <h1>Search results for "Python list comprehensions"</h1>
        <div class="result">
            <a href="https://docs.python.org/3/tutorial/datastructures.html">
                <h3>5. Data Structures — Python 3.12.0 documentation</h3>
            </a>
            <p>List comprehensions provide a concise way to create lists...</p>
        </div>
        <div class="result">
            <a href="https://realpython.com/list-comprehension-python/">
                <h3>Python List Comprehensions: Explained Visually</h3>
            </a>
            <p>Comprehensive guide to list comprehensions with examples...</p>
        </div>
        <div class="answer-box">
            <strong>Quick Answer:</strong> List comprehensions are a concise 
            syntax for creating lists in Python: [x for x in iterable if condition]
        </div>
    </div>
</body>
</html>
"""


def example_search_extraction():
    """Example: Extract structured search results."""
    from python.helpers.schematron_extractor import SchematronExtractor
    
    print("=" * 60)
    print("Example 3: Search Result Extraction (Web-Augmented RAG)")
    print("=" * 60)
    
    extractor = SchematronExtractor("inference-net/Schematron-3B", load_in_8bit=True)
    extractor.load()
    
    try:
        results = extractor.extract(SAMPLE_SEARCH_HTML, SearchResult)
        print(f"Query: {results.query}")
        print(f"Answer: {results.answer}")
        print(f"Sources: {results.sources}")
    finally:
        extractor.unload()  # Explicit cleanup
    
    print()
    return results


# =============================================================================
# Example 4: Batch Processing Multiple Pages
# =============================================================================

def example_batch_processing():
    """Example: Process multiple HTML pages efficiently."""
    from python.helpers.schematron_extractor import SchematronExtractor
    
    print("=" * 60)
    print("Example 4: Batch Processing")
    print("=" * 60)
    
    html_pages = [
        """<html><body><h1>Product A</h1><p>Price: $10</p></body></html>""",
        """<html><body><h1>Product B</h1><p>Price: $20</p></body></html>""",
        """<html><body><h1>Product C</h1><p>Price: $30</p></body></html>""",
    ]
    
    class SimpleProduct(BaseModel):
        name: str
        price: float
    
    with SchematronExtractor("inference-net/Schematron-3B") as extractor:
        results = extractor.extract_batch(
            html_items=html_pages,
            schema=SimpleProduct,
            temperature=0.0
        )
    
    for i, product in enumerate(results):
        if product:
            print(f"Page {i+1}: {product.name} - ${product.price}")
    
    print()
    return results


# =============================================================================
# Example 5: Integration with Web Scraping Pipeline
# =============================================================================

class ScrapedData(BaseModel):
    """Generic schema for web scraping."""
    url: str
    title: str
    content: dict  # Flexible content structure
    metadata: dict = Field(default_factory=dict)


class WebScraperWithSchematron:
    """
    Example integration of Schematron into a web scraping pipeline.
    
    This shows how to use Schematron with the requests library and
    handle common web scraping scenarios.
    """
    
    def __init__(self, model_name: str = "inference-net/Schematron-3B"):
        self.extractor = SchematronExtractor(model_name)
        self.extractor.load()
    
    def scrape_page(self, url: str, schema: type) -> Optional[BaseModel]:
        """Scrape a single page and extract structured data."""
        import requests
        
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            result = self.extractor.extract(
                html=response.text,
                schema=schema,
                clean_html=True
            )
            
            return result
        except Exception as e:
            print(f"Failed to scrape {url}: {e}")
            return None
    
    def close(self):
        """Clean up resources."""
        self.extractor.unload()
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.close()


def example_web_scraping_pipeline():
    """Example: Full web scraping pipeline with Schematron."""
    print("=" * 60)
    print("Example 5: Web Scraping Pipeline (Conceptual)")
    print("=" * 60)
    
    # Note: This example is conceptual - actual scraping requires real URLs
    print("""
    Usage:
        with WebScraperWithSchematron() as scraper:
            # Define schema for the page type
            class BlogPost(BaseModel):
                title: str
                author: str
                content: str
                published_date: str
            
            # Scrape and extract
            post = scraper.scrape_page("https://example.com/blog/post", BlogPost)
            print(post.title)
    """)
    print()


# =============================================================================
# Example 6: Using Raw JSON Schema (without Pydantic)
# =============================================================================

def example_raw_schema():
    """Example: Using raw JSON schema instead of Pydantic models."""
    from python.helpers.schematron_extractor import extract_from_html
    
    print("=" * 60)
    print("Example 6: Raw JSON Schema")
    print("=" * 60)
    
    # Define schema as a Python dict
    raw_schema = {
        "type": "object",
        "properties": {
            "company_name": {"type": "string"},
            "founded_year": {"type": "integer"},
            "employees": {"type": "integer"},
            "headquarters": {"type": "string"},
            "industries": {
                "type": "array",
                "items": {"type": "string"}
            }
        },
        "required": ["company_name"]
    }
    
    html = """
    <html>
    <body>
        <h1>About TechCorp</h1>
        <p>Founded in 2010, TechCorp is a leading technology company.</p>
        <p>Headquarters: San Francisco, CA</p>
        <p>Employees: 5,000+</p>
        <ul class="industries">
            <li>Software</li>
            <li>Cloud Computing</li>
            <li>AI</li>
        </ul>
    </body>
    </html>
    """
    
    result = extract_from_html(html, raw_schema)
    print(f"Extracted: {result}")
    print()
    return result


# =============================================================================
# Run All Examples
# =============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Schematron-3B Usage Examples")
    print("=" * 60 + "\n")
    
    # Note: These examples require the model to be downloaded
    # which may take time and requires sufficient GPU memory.
    
    # Uncomment to run examples:
    
    # example_product_extraction()
    # example_news_extraction()
    # example_search_extraction()
    # example_batch_processing()
    # example_web_scraping_pipeline()
    # example_raw_schema()
    
    print("Examples loaded successfully!")
    print("Uncomment the example functions in __main__ to run them.")
    print("\nNote: First run will download the model (~6GB for 3B, ~16GB for 8B)")
