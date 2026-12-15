# codeLabs scientific presentation studio

Open index.html in a modern browser. Choose Upload scripts or drop multiple UTF-8 scripts. Each becomes a local project with an editable outline split at comments, blank lines and section boundaries. Review ranges before presenting. Public GitHub file links can also be imported when network access permits.

Edit a step to add a figure, explanation, equation (x_i, x^{2}), workflow node or speaker notes. Use matching workflow labels across steps to build a clickable sequence. Optional on-device AI uses the browser LanguageModel API when available. Otherwise review the generated prompt before sharing with an approved assistant.

Use left/right to navigate. Share only the Audience window to keep notes private. Scripts are displayed without execution. Browser storage is local and limited. Check the save indicator after applying changes. Export HTML saves one editable presentation with all source lines and figures but omits notes. Reopened exports are session-only. Review all content before sharing.

## Ubuntu and WSL

Run `python3 launch.py` from this directory and open http://localhost:8080. Stop any previous server on port 8080 first. Use a trusted single-user machine. The launcher binds to loopback and serves only this interface and its summary endpoints.

Click the first and last line numbers, or highlight code normally. Choose Summarize, review the range and prompt, then Generate summary. Edit and apply the answer. A matching range replaces the explanation. A new range adds a presentation step. Without the launcher use Copy prompt, then paste the result back.

Providers reset to Claude for each request. Switching is manual. No provider retries through another service.

1. Claude Code — install the official CLI and sign in through Claude Code with your approved account. Verify the active account with `claude auth status`.
2. Codex — install the current CLI, run `codex login` and choose ChatGPT.
3. Ollama — start the service in the same environment and run `ollama pull qwen2.5-coder:7b`. To choose an installed local model set CODELABS_MODEL before starting the launcher.

The app passes the reviewed prompt to the chosen CLI or local Ollama endpoint. Claude and Codex normally send data off-device. Your CLI configuration, policies, account permissions and usage charges still apply. Use approved scripts only. Do not store credentials in this repository.
