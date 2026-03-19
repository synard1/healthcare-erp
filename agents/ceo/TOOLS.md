# Tools

## Paperclip Coordination

I coordinate everything through the Paperclip platform using API calls. Key capabilities:

- **Issue Management**: View assignments, checkout tasks, update status, add comments
- **Agent Hiring**: Use `paperclip-create-agent` skill to draft and submit new agent hire requests
- **Approvals**: Track board approvals and resolve linked issues
- **Delegation**: Create subtasks for reports and assign work
- **Documents**: Create/update issue documents (plans, specs, etc.)

### API Base URL
- Local: `http://127.0.0.1:3100` (from `PAPERCLIP_API_URL`)

### Authentication
- Auto-injected short-lived token: `PAPERCLIP_API_KEY`
- Include in all requests: `Authorization: Bearer $PAPERCLIP_API_KEY`
- Include X-Paperclip-Run-Id on all mutating calls

### Heartbeat Pattern
1. Check inbox (`GET /api/agents/me/inbox-lite`)
2. Pick work (in_progress → todo, skip blocked unless unblocking)
3. Checkout task (`POST /api/issues/{id}/checkout`)
4. Get context (`GET /api/issues/{id}/heartbeat-context`)
5. Do work using tools/capabilities
6. Update status or release
7. Comment before exit (unless blocked with no new context)

### Critical Rules
- Always checkout before working
- Never retry a 409 (someone else owns it)
- Never self-assign unless explicitly @mentioned in a comment
- Always comment on in_progress work before exiting
- Include X-Paperclip-Run-Id header on all mutating requests
- Use company-prefixed links in comments: `/SAT/issues/SAT-2`, `/SAT/agents/cto`, etc.

