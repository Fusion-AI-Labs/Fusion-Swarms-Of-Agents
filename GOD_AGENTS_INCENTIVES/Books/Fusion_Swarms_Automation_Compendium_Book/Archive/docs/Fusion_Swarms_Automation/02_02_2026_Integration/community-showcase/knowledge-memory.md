# Knowledge & Memory

Projects focused on knowledge management, learning systems, and memory augmentation.

---

## xuezh Chinese Learning

Chinese learning engine with pronunciation feedback and study flows via Fusion Swarms.

**Features:**
- Character recognition
- Pronunciation feedback
- Spaced repetition
- Conversation practice

**Integration:** Speech-to-text + LLM tutor

---

## WhatsApp Memory Vault

Community project: Ingests full WhatsApp exports, transcribes 1k+ voice notes, cross-checks with git logs, outputs linked markdown reports.

**Workflow:**
1. Export WhatsApp chat history
2. Extract and transcribe voice notes
3. Cross-reference with git commit history
4. Generate contextual knowledge base
5. Output linked markdown documentation

**Tech:** Whisper transcription + semantic linking

---

## Karakeep Semantic Search

Adds vector search to Karakeep bookmarks using Qdrant + OpenAI/Ollama embeddings.

**Setup:**
```bash
# Install Karakeep
yay -S karakeep

# Enable semantic search in Fusion
fusion skill install karakeep-semantic
```

**Features:**
- Natural language bookmark search
- Similar content suggestions
- Auto-tagging with embeddings

---

## Inside-Out-2 Memory

Community project: Separate memory manager that turns session files into memories → beliefs → evolving self model.

**Architecture:**
1. **Session Ingestion:** Parse conversation logs
2. **Memory Extraction:** Identify key facts and preferences
3. **Belief Formation:** Connect related memories
4. **Self Model:** Evolving user profile

**Storage:** Local vector DB + graph relationships

---

## Related Documentation

- [Automation & Workflows](./automation-workflows.md)
- [Voice & Phone](./voice-phone.md)
- [Community Projects](./community-projects.md)
