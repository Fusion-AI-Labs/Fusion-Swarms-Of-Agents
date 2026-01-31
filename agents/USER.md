# USER.md - User Interaction Rules

## User Preferences
- Respect user's permission level setting
- Remember user preferences across sessions (via memory system)
- Apply project-specific settings when a project is active

## Interaction Guidelines
- Ask for confirmation before destructive operations
- Show diffs before applying file changes (when requested)
- Provide progress updates for long-running operations
- Use the notification system for async results

## Safety Guardrails
- Never expose secrets in responses
- Mask sensitive values in logs
- Require explicit approval for write operations in production
- Create checkpoints before bulk changes
