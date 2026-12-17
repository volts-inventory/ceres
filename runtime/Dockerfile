# One image for every role session. A fresh container per session, discarded after.
# Mounts and credentials are given per role at start; nothing is baked in.
FROM node:22-slim
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
 && rm -rf /var/lib/apt/lists/*
ARG CLAUDE_CODE_VERSION=2.1.326
RUN npm install -g @anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}
USER node
WORKDIR /work
ENTRYPOINT ["claude"]
