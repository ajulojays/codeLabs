# codeLabs scientific presentation studio

Open index.html in a modern browser. Choose Upload scripts or drop multiple UTF-8 scripts. Each becomes a local project with an editable outline split at comments, blank lines and section boundaries. Review ranges before presenting. Public GitHub file links can also be imported when network access permits.

Edit a step to add a figure, explanation, equation (x_i, x^{2}), workflow node or speaker notes. Use matching workflow labels across steps to build a clickable sequence. Use the local launcher for direct AI summaries or copy the prompt to an approved assistant.

Use left/right to navigate. Share only the Audience window to keep notes private. Scripts are displayed without execution. Browser storage is local and limited. Check the save indicator after applying changes. Export HTML saves one editable presentation with all source lines and figures but omits notes. Reopened exports are session-only. Review all content before sharing.

## Four-section code walkthrough

Run the local launcher, upload a script, choose Entire script or a line range, then click **Summarize · 4 sections**. Edit the prompt before generating. The prompt is saved locally for future walkthroughs. Reset prompt restores the default. Each section receives your instructions separately, including during synthesis of long sections.

The suggested split favors headings, function definitions and blank lines near quarter points. Check the three start lines before generating, especially around multiline expressions. Changing ranges rebuilds the draft fields. Fewer than four nonblank lines give one explanation.

Choose **Generate 4 sections**, edit the titles and explanations, then **Open four-section presentation**. The original project remains available. Long sections may use multiple calls. Use the full script to retain original line numbering. For an individual slide use One explanation.

## Script to slides

Use the Ubuntu launcher below. Upload a script and choose **Create slides** for the entire file. To narrow the scope, enter From and To, click two line numbers, highlight text, or choose Current step. The estimate shows the provider, range and number of requests before generation. The default is Claude. Check the selected provider before sending lab material.

Each section is summarized in order. The final request combines section summaries into an opening, limitations and takeaways. The generated project contains a copy of only the selected source with line numbering starting at 1. Its steps include bullet points, speaker notes and equations when supported by the code. Review the draft before presenting. No code is executed. The app cannot verify numerical results or guarantee accurate AI output.

Choose **Ask / Compare** to ask a question or get bullets with an empty question. Check additional providers only when approved to share the same selection with each of them. Follow-ups use the same source and each provider's own recent turns. Review as slide lets you edit an answer before applying it. Conversation history is temporary and excluded from HTML exports.

Large files use multiple calls and can consume significant plan allowance. Stop prevents further calls, although a request already sent may finish. Retry continues at the failed section while the dialog is open. A local model's context window may limit long answers. The hosted static page has no direct access to the local CLI tools.

## Quick install for Ubuntu and WSL

With Git installed, run as a normal user in Ubuntu. This downloads and runs the official Claude Code, Codex and Ollama installers for missing tools. Review setup.sh first if required by your organization. System dependencies and Ollama may prompt for sudo.

```bash
cd ~
git clone https://github.com/ajulojays/codeLabs.git && cd codeLabs && bash setup.sh
```

Existing clone? Run this from the repository to update and install missing tools.

```bash
git pull --ff-only && bash setup.sh
```

- Preview without installing with `bash setup.sh --dry-run`.
- Restart your shell after setup or run `export PATH="$HOME/.local/bin:$HOME/.codex/bin:$PATH"`.
- Sign in with `claude`, exit Claude, then run `codex login`. Use your own approved accounts. Sign-in is separate from installation.
- Optional local model download (several GB) with `bash setup.sh --model`. Start `ollama serve` in another Ubuntu terminal if the service is stopped.
- Start with `python3 launch.py`. To check dependencies and launch together use `bash setup.sh --start`.
- No automatic Git hooks are installed. Existing tools are skipped. Python 3.9 or newer is required.

## Ubuntu and WSL

Run `python3 launch.py` from this directory and open http://localhost:8080. Stop any previous server on port 8080 first. Use a trusted single-user machine. The launcher binds to loopback and serves only this interface and its summary endpoints.

Click the first and last line numbers, or highlight code normally. Choose Summarize, review the range and prompt, then Generate summary. Edit and apply the answer. A matching range replaces the explanation. A new range adds a presentation step. Without the launcher use Copy prompt, then paste the result back.

Providers reset to Claude for each request. Switching is manual. No provider retries through another service.

1. Claude Code — install the official CLI and sign in through Claude Code with your approved account. Verify the active account with `claude auth status`.
2. Codex — install the current CLI, run `codex login` and choose ChatGPT.
3. Ollama — start the service in the same environment and run `ollama pull qwen2.5-coder:7b`. To choose an installed local model set CODELABS_MODEL before starting the launcher.

The app passes the reviewed prompt to the chosen CLI or local Ollama endpoint. Claude and Codex normally send data off-device. Your CLI configuration, policies, account permissions and usage charges still apply. Use approved scripts only. Do not store credentials in this repository.
