"""
GenUI LLM Bridge — prompts the agent's LLM to select Surface specs
from the component catalog based on content analysis results.
"""

import json
from python.helpers.print_style import PrintStyle

COMPONENT_CATALOG_SUMMARY = """Available component types by category:
- News: news_card, news_grid, news_hero, breaking_banner, news_timeline, source_card
- Media: image_gallery, video_embed, audio_player, media_carousel, image_card, media_grid
- Data: metrics_card, data_table, bar_chart, line_chart, pie_chart, stat_card, progress_tracker
- Lists: bullet_list, numbered_list, check_list, accordion_list, timeline_list
- Resources: link_card, download_card, bookmark_grid, resource_list, api_endpoint
- People: person_card, team_grid, quote_block, testimonial_card, author_bio
- Summary: executive_summary, key_takeaways, abstract_block, tldr_card, insight_panel
- Comparison: comparison_table, pros_cons_card, feature_matrix, rating_card, vs_block
- Instructional: step_by_step, code_snippet, tip_card, warning_block, how_to_guide
- Layout: section_header, divider, spacer, two_column, tab_group
- Tags: tag_cloud, category_chips, status_badge, label_strip, filter_bar"""

SURFACE_PROMPT = """You are a UI dashboard designer. Given content analysis results, select appropriate UI components to create an interactive dashboard.

{catalog}

Content Analysis:
- Document type: {doc_type}
- Word count: {word_count}
- Headings: {heading_count}
- Links: {link_count}
- Code blocks: {code_count}
- Tables: {table_count}
- Key metrics: {metric_count}
- Entities: {entity_count}
- Suggested layout: {layout}

Rules:
1. Select 5-15 components that best represent the content
2. Use at least 4 different component types (variety enforcement)
3. Don't use more than 2 consecutive components of the same type
4. Match components to the content (e.g., use data_table if tables exist, code_snippet if code exists)
5. Include a summary component (executive_summary, key_takeaways, or tldr_card)
6. Assign appropriate zones: hero, metrics, insights, content, media, resources, tags

Return ONLY a JSON array of surface objects. Each surface:
{{
  "component_type": "snake_case_type",
  "zone": "zone_name",
  "props": {{relevant props like title, content, items, etc.}},
  "order": number
}}"""


async def generate_surfaces(agent, analysis: dict) -> list:
    """Use the agent's LLM to generate Surface specs from content analysis."""
    try:
        prompt = SURFACE_PROMPT.format(
            catalog=COMPONENT_CATALOG_SUMMARY,
            doc_type=analysis.get("document_type", "mixed"),
            word_count=analysis.get("word_count", 0),
            heading_count=len(analysis.get("headings", [])),
            link_count=len(analysis.get("links", [])),
            code_count=len(analysis.get("code_blocks", [])),
            table_count=len(analysis.get("tables", [])),
            metric_count=len(analysis.get("key_metrics", [])),
            entity_count=len(analysis.get("entities", [])),
            layout=analysis.get("suggested_layout", "card_mosaic"),
        )

        # Add actual content snippets for context
        extras = []
        for h in analysis.get("headings", [])[:10]:
            extras.append(f"Heading (h{h.get('level',1)}): {h.get('text','')}")
        for m in analysis.get("key_metrics", [])[:10]:
            extras.append(f"Metric: {m.get('label','')} = {m.get('value','')} {m.get('unit','')}")
        for e in analysis.get("entities", [])[:10]:
            extras.append(f"Entity: {e.get('name','')} ({e.get('entity_type','')})")
        if extras:
            prompt += "\n\nContent details:\n" + "\n".join(extras)

        # Call the agent's utility model
        response = await llm_util_call(agent, prompt)

        if not response:
            return _fallback_surfaces(analysis)

        # Parse JSON from response (handle markdown code fences)
        text = response.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

        surfaces = json.loads(text)
        if not isinstance(surfaces, list):
            return _fallback_surfaces(analysis)

        # Add IDs and categories
        import uuid
        for i, s in enumerate(surfaces):
            s["id"] = str(uuid.uuid4())[:8]
            s["category"] = _infer_category(s.get("component_type", ""))
            if "order" not in s:
                s["order"] = i
            if "data_bindings" not in s:
                s["data_bindings"] = []
            if "props" not in s:
                s["props"] = {}

        return surfaces

    except Exception as e:
        PrintStyle.error(f"GenUI LLM bridge error: {e}")
        return _fallback_surfaces(analysis)


async def llm_util_call(agent, prompt: str) -> str:
    """Call the agent's utility model with a prompt. Returns text response."""
    try:
        from models import ModelConfig
        model = agent.config.utility_model
        response = await model.acompletion(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
        )
        return response.choices[0].message.content or ""
    except Exception as e:
        PrintStyle.error(f"LLM util call failed: {e}")
        return ""


def _infer_category(component_type: str) -> str:
    """Infer category from component type name."""
    cat_map = {
        "news": "news", "breaking": "news", "source": "news",
        "image": "media", "video": "media", "audio": "media", "media": "media",
        "metrics": "data", "data_table": "data", "chart": "data", "stat": "data", "progress": "data",
        "bullet": "lists", "numbered": "lists", "check": "lists", "accordion": "lists", "timeline_list": "lists",
        "link": "resources", "download": "resources", "bookmark": "resources", "resource": "resources", "api": "resources",
        "person": "people", "team": "people", "quote": "people", "testimonial": "people", "author": "people",
        "executive": "summary", "takeaway": "summary", "abstract": "summary", "tldr": "summary", "insight": "summary",
        "comparison": "comparison", "pros": "comparison", "feature": "comparison", "rating": "comparison", "vs": "comparison",
        "step": "instructional", "code": "instructional", "tip": "instructional", "warning_block": "instructional", "how_to": "instructional",
        "section": "layout", "divider": "layout", "spacer": "layout", "two_column": "layout", "tab": "layout",
        "tag": "tags", "category": "tags", "status": "tags", "label": "tags", "filter": "tags",
    }
    for key, cat in cat_map.items():
        if key in component_type:
            return cat
    return "layout"


def _fallback_surfaces(analysis: dict) -> list:
    """Generate basic surfaces when LLM fails."""
    import uuid
    surfaces = []
    order = 0

    # Always add a summary
    surfaces.append({
        "id": str(uuid.uuid4())[:8],
        "component_type": "executive_summary",
        "category": "summary",
        "zone": "insights",
        "props": {"title": "Summary", "content": f"Document type: {analysis.get('document_type', 'mixed')}"},
        "data_bindings": [],
        "order": order,
    })
    order += 1

    # Add metrics if present
    if analysis.get("key_metrics"):
        surfaces.append({
            "id": str(uuid.uuid4())[:8],
            "component_type": "metrics_card",
            "category": "data",
            "zone": "metrics",
            "props": {"metrics": analysis["key_metrics"][:6]},
            "data_bindings": [],
            "order": order,
        })
        order += 1

    # Add headings as section structure
    for h in analysis.get("headings", [])[:5]:
        surfaces.append({
            "id": str(uuid.uuid4())[:8],
            "component_type": "section_header",
            "category": "layout",
            "zone": "content",
            "props": {"title": h.get("text", ""), "level": h.get("level", 2)},
            "data_bindings": [],
            "order": order,
        })
        order += 1

    # Add links
    if analysis.get("links"):
        surfaces.append({
            "id": str(uuid.uuid4())[:8],
            "component_type": "resource_list",
            "category": "resources",
            "zone": "resources",
            "props": {"links": analysis["links"][:10]},
            "data_bindings": [],
            "order": order,
        })
        order += 1

    # Add tags for entities
    if analysis.get("entities"):
        surfaces.append({
            "id": str(uuid.uuid4())[:8],
            "component_type": "tag_cloud",
            "category": "tags",
            "zone": "tags",
            "props": {"tags": [e.get("name", "") for e in analysis["entities"][:20]]},
            "data_bindings": [],
            "order": order,
        })

    return surfaces
