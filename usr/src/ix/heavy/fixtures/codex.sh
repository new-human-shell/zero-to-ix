#!/bin/sh
mkdir -p /var/lib || exit 1
home=$(mktemp -d /var/lib/ix-codex.XXXXXX) || exit 1
unset OPENAI_API_KEY OPENAI_BASE_URL
export HOME="$home" CODEX_HOME="$home/codex" XDG_CONFIG_HOME="$home/config" RUST_LOG=error NO_COLOR=1
cd "$home" || exit 1
mkdir -p "$CODEX_HOME" || exit 1
cat > "$CODEX_HOME/config.toml" <<'CONFIG' || exit 1
model = "gpt-5.2"
model_provider = "lesson"
approval_policy = "never"
sandbox_mode = "read-only"
check_for_update_on_startup = false
[model_providers.lesson]
name = "Book loopback fixture"
base_url = "http://127.0.0.1:18081/v1"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false
request_max_retries = 0
stream_max_retries = 0
CONFIG
codex --version | grep -Fx 'codex-cli 0.177.3' || exit 1
ix-loopback codex exec --ephemeral --skip-git-repo-check --sandbox read-only --output-last-message "$home/answer" 'VOLUME3-REQUEST' </dev/null > "$home/log" 2>&1 || { cat "$home/log"; exit 1; }
grep -Fx 'received VOLUME3-REQUEST on loopback' "$home/log" || exit 1
grep -Fx 'VOLUME3-ANSWER' "$home/answer"
