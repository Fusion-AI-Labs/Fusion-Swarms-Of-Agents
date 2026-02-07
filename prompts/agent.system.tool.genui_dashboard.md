## Tool: genui_dashboard

Generate interactive dashboards from content using the Fusion GenUI system. The engine analyzes content, selects appropriate UI components, and renders a rich dashboard in the user's browser.

### Actions

**generate** — Create a new dashboard from content.
- `content` (required): The text/markdown content to analyze and visualize
- `title` (optional): Dashboard title

**update_surface** — Update a component in the active dashboard.
- `surface_id` (required): ID of the surface to update
- `updates` (required): Object with prop updates

**delete_surface** — Remove a component from the active dashboard.
- `surface_id` (required): ID of the surface to remove

**list_components** — Show available component types.

### Layout Strategies (10)
- `hero_flow` — Large hero section at top, content flows below
- `metrics_first` — Key metrics prominently displayed, then details
- `media_rich` — Large media section with supporting content
- `data_dense` — Compact data-heavy layout with tables and charts
- `narrative_flow` — Story-like flow with hero and progressive content
- `comparison_grid` — Side-by-side comparison layout
- `timeline_view` — Chronological event-based layout
- `card_mosaic` — Equal-weight card grid (default)
- `split_panel` — Two-column split layout
- `full_bleed` — Full-width sections stacked vertically

### Component Types (59 across 11 categories)
**News** (6): news_card, news_grid, news_hero, breaking_banner, news_timeline, source_card
**Media** (6): image_gallery, video_embed, audio_player, media_carousel, image_card, media_grid
**Data** (7): metrics_card, data_table, bar_chart, line_chart, pie_chart, stat_card, progress_tracker
**Lists** (5): bullet_list, numbered_list, check_list, accordion_list, timeline_list
**Resources** (5): link_card, download_card, bookmark_grid, resource_list, api_endpoint
**People** (5): person_card, team_grid, quote_block, testimonial_card, author_bio
**Summary** (5): executive_summary, key_takeaways, abstract_block, tldr_card, insight_panel
**Comparison** (5): comparison_table, pros_cons_card, feature_matrix, rating_card, vs_block
**Instructional** (5): step_by_step, code_snippet, tip_card, warning_block, how_to_guide
**Layout** (5): section_header, divider, spacer, two_column, tab_group
**Tags** (5): tag_cloud, category_chips, status_badge, label_strip, filter_bar

### Semantic Zones (7)
Components are placed in semantic zones: `hero`, `metrics`, `insights`, `content`, `media`, `resources`, `tags`

### Variety Rules
- Dashboards must use at least 4 unique component types
- No more than 2 consecutive components of the same type
- The engine automatically enforces these and warns on violations

### Usage Examples

~~~json
{
  "action": "generate",
  "content": "# Q3 Revenue Report\n\nRevenue: $4.2M (up 15%)..."
}
~~~

~~~json
{
  "action": "update_surface",
  "surface_id": "abc123",
  "updates": {"title": "Updated Title", "value": "5.1M"}
}
~~~

~~~json
{
  "action": "list_components"
}
~~~
