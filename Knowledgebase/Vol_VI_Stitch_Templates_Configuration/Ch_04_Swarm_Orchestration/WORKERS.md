# Swarm Workers

## Worker Types

### ClaudeWorker (`python/swarms/workers/claude_worker.py`)

Uses the existing agent LLM system via `python/helpers/call_llm.py`.

- **How it works**: Builds a mode-specific system prompt, calls the utility model from settings
- **Best for**: Complex reasoning, code review, architecture decisions, final fixes
- **Model**: Whatever is configured as `util_model` in settings
- **Cost**: Cloud API call (Anthropic)

### OllamaWorker (`python/swarms/workers/ollama_worker.py`)

Calls local or cloud-backed Ollama models via HTTP API.

- **How it works**: POST to `{OLLAMA_HOST}/api/generate` with model name and prompt
- **Best for**: Documentation, boilerplate, simple code generation, summarization
- **Model discovery**: Calls `ollama_list()` to get available models dynamically
- **Default model**: Auto-picks from available models if none specified
- **Cost**: Free (local) or varies (cloud-backed models tagged with `:cloud`)

### GeminiWorker (`python/swarms/workers/gemini_worker.py`)

Runs the Gemini CLI as a subprocess.

- **How it works**: Executes `GEMINI_CLI_NO_SPINNER=1 gemini --model <model> -o json "<prompt>"` and writes output to a temp file, then reads/parses the JSON
- **Best for**: Complex reasoning, architecture, large code generation
- **Models**: `auto` (default), `gemini-3-pro-preview`, `gemini-2.5-pro`, `gemini-2.5-flash`
- **Availability**: Requires `gemini` CLI in PATH
- **Cost**: Google API credits

### OpenCodeWorker (`python/swarms/workers/opencode_worker.py`)

Runs the OpenCode CLI as a subprocess.

- **How it works**: Executes `opencode run -m "<model>" -p "<prompt>"` and captures stdout
- **Best for**: Fast code edits, small refactors, code-focused tasks
- **Model discovery**: Reads `~/opencode-working-models.txt` for available models
- **Preferred models**: `opencode/grok-code`, `opencode/big-pickle`, `openai/gpt-5.1-codex`, `openai/codex-mini-latest`
- **Availability**: Requires `opencode` CLI in PATH
- **Cost**: Varies by model (some free, some API-based)

### ProviderWorker (`python/swarms/workers/provider_worker.py`)

Universal worker wrapping any of 30+ LLM provider adapters.

- **How it works**: Parses `"provider/model"` format from step.model, imports the provider adapter, calls `generate()` via the provider bridge
- **Best for**: Leveraging specific provider strengths (Groq for speed, DeepSeek for code, etc.)
- **Model format**: `"openai/gpt-4.1-mini"`, `"groq/llama-3.3-70b"`, `"deepseek/deepseek-chat"`, etc.
- **Availability**: Requires the provider's API key in environment
- **Cost**: Varies by provider

## Supported Providers (via ProviderWorker)

All providers auto-discovered from `python/providers/*_adapter.py`:

| Provider | Env Var | Strengths |
|----------|---------|-----------|
| OpenAI | `OPENAI_API_KEY` | GPT-4.1, GPT-5, Codex models |
| Anthropic | `ANTHROPIC_API_KEY` | Claude Opus/Sonnet |
| Google | `GOOGLE_API_KEY` | Gemini models (API route) |
| Groq | `GROQ_API_KEY` | Ultra-fast inference |
| DeepSeek | `DEEPSEEK_API_KEY` | Strong code models |
| Mistral | `MISTRAL_API_KEY` | European AI models |
| Cohere | `COHERE_API_KEY` | RAG-optimized |
| xAI | `XAI_API_KEY` | Grok models |
| NVIDIA | `NVIDIA_API_KEY` | NIM endpoints |
| Together | `TOGETHER_API_KEY` | Open-source model hosting |
| OpenRouter | `OPENROUTER_API_KEY` | Model aggregator |
| Cerebras | `CEREBRAS_API_KEY` | Hardware-optimized inference |
| Perplexity | `PERPLEXITY_API_KEY` | Search-augmented |
| SambaNova | `SAMBANOVA_API_KEY` | Enterprise inference |
| HuggingFace | `HUGGINGFACE_API_KEY` | Open model hub |
| AWS Bedrock | `AWS_ACCESS_KEY_ID` | Amazon-hosted models |
| Meta | `META_API_KEY` | Llama models |
| Microsoft | `AZURE_API_KEY` | Azure OpenAI |
| Databricks | `DATABRICKS_API_KEY` | Enterprise ML platform |
| ... | ... | 10+ more auto-discovered |

## Model Selection Logic (Planner)

The `SwarmPlanner` selects workers based on task priority and complexity:

### Priority: low / medium
1. Ollama (local, free) for simple steps
2. OpenCode with cheap models for code tasks
3. Gemini Flash for medium complexity
4. Claude only for review steps

### Priority: high / critical
1. Claude or strong provider models for core logic
2. Gemini Pro for complex reasoning
3. Provider models (OpenAI GPT-5, DeepSeek) for code generation
4. Ollama only for trivial helper steps

### Provider Model Preferences

**Strong models** (for high-priority steps):
- `openai/gpt-5`, `openai/gpt-4.1`
- `anthropic/claude-sonnet-4-20250514`
- `google/gemini-3-pro-preview`
- `deepseek/deepseek-chat`

**Fast/cheap models** (for low-priority or retry steps):
- `groq/llama-3.3-70b-versatile`
- `cerebras/llama-3.3-70b`
- `deepseek/deepseek-chat`
- `openai/gpt-4.1-mini`, `openai/gpt-4.1-nano`

## Worker Interface

All workers follow the same pattern:

```python
class SomeWorker:
    async def execute(self, step: SwarmStep, context: str = "") -> Dict[str, Any]:
        """
        Args:
            step: The SwarmStep with description, model, mode, etc.
            context: Combined output from previous steps.

        Returns:
            {"result": "...", "model_used": "...", "tokens": ...}
            or
            {"error": "...", "model_used": "..."}
        """
```

The executor catches errors and updates step status accordingly. Failed steps are retried up to `MAX_RETRIES` (default 3) before being marked as failed.

## MCP Integration

### Ollama MCP Tools (`python/mcp_hub/ollama_mcp_server.py`)

Registered in the MCP Hub on startup:

- `ollama_list` - GET `/api/tags`, returns available models with metadata
- `ollama_call` - POST `/api/generate`, sends prompt to specific model

### Provider Bridge MCP Tools (`python/mcp_hub/provider_mcp_bridge.py`)

Auto-discovers all 30+ provider adapters and registers:

**Universal tools:**
- `provider_list_all` - Lists all discovered providers with API key status
- `provider_list_models` - Lists models for a specific provider
- `provider_call` - Calls any provider with provider_name + model + prompt
- `provider_health` - Health check for a provider

**Per-provider tools** (registered for each discovered adapter):
- `{provider}_list` - e.g. `openai_list`, `groq_list`
- `{provider}_call` - e.g. `openai_call`, `groq_call`
