# Stage 9: Browns Harness on AgentCore

This separate deployment uses the same Browns personality, tools, and pain hook
as the local demo. It uses the default Bedrock model, AgentCore Runtime for
hosting, and AgentCore Memory for conversation persistence and extracted
long-term memories. No Mem0, Ollama, or Logfire configuration is included.

## Deploy

With AWS credentials configured, start from the repository root:

```bash
cd stage09-agentcore/BrownsHarness09
```

For a fresh clone, copy the deployment target template and replace
`000000000000` with your own AWS account ID. If you already deployed this
project locally, keep your existing `aws-targets.json`.

```bash
cp agentcore/aws-targets.example.json agentcore/aws-targets.json
```

The real target file, deployment state, logs, caches, and environment files are
ignored by Git. Credentials come from your local AWS credential configuration
and the runtime's IAM role; do not put credentials in source files.

Then deploy:

```bash
agentcore validate
agentcore deploy --yes
```

The deployable entry point is `app/BrownsHarness09/09_agentcore.py`.
The root repository's `09_agentcore.py` is a presentation copy of that file.
After editing the presentation copy, copy it into the deployment directory
before redeploying.

## Invoke

After deployment completes:

```bash
agentcore invoke "How did the Browns do in 2025?"
```

Reuse an explicit session ID to continue a conversation:

```bash
agentcore invoke "My favorite jersey number is 76." \
  --session-id browns-demo-2026-09-24-session-00001
agentcore invoke "What is my favorite jersey number?" \
  --session-id browns-demo-2026-09-24-session-00001
```

AgentCore stores conversation events and extracts long-term memories
asynchronously. The second command above demonstrates conversation persistence;
it does not by itself prove long-term extraction. Allow extraction to finish,
then ask from a new session to demonstrate long-term recall.

## What changed

- `BedrockAgentCoreApp`, `@app.entrypoint`, and `app.run()` expose the agent
  through the Runtime invocation API.
- `AgentCoreMemorySessionManager` replaces local session and Mem0 persistence.
- `create_harness()` still supplies the default Bedrock model and automatic
  context management. `memory=False` disables Harness's local file-memory layer
  because AgentCore handles memory for this example.
- The generated Runtime launch command uses `opentelemetry-instrument` and
  `aws-opentelemetry-distro` for AWS telemetry, without Logfire credentials.

The demo uses one fixed fan identity across sessions. A multi-user product
should derive that identity from authenticated user information. The API
automatically approves fictional bar recommendations, matching the local UI.
Deploying this example is a hosting demonstration, not a full production
security, reliability, or load assessment.
