@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "CODEX_HOME=%LOCALAPPDATA%\Codex-Basalt-CLI\settings"
set "CODEX_WINDOWS_REGISTERED_CORE="
set "CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY="
set "CODEX_PERMISSION_PROFILE="
set "CODEX_POWERSHELL_PATH="
set "CODEX_APP_RUNTIME_CLI_PATH="
set "CODEX_APP_TOOLS_PIPE_PATH="
"%LOCALAPPDATA%\Codex-Basalt-CLI\node_modules\.bin\codex.cmd" --disable plugins -c mcp_servers.node_repl.enabled=false -c mcp_servers.word-document-server.enabled=false -c service_tier=flex -c model_provider=basalt-local -c model_providers.basalt-local.name=Basalt -c model_providers.basalt-local.base_url=http://127.0.0.1:8080/v1 -c model_providers.basalt-local.wire_api=responses -c model_context_window=65536 -c windows.sandbox=unelevated -m swift-qwen4-35b-a3b -a never -s workspace-write %*


