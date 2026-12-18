# codeLabs scientific presentation studio

Open index.html in a modern browser. Choose Upload scripts or drop multiple UTF-8 scripts. Each becomes a local project with an editable outline split at comments, blank lines and section boundaries. Review ranges before presenting. Public GitHub file links can also be imported when network access permits.

Edit a step to add a figure, explanation, equation (x_i, x^{2}), workflow node or speaker notes. Use matching workflow labels across steps to build a clickable sequence. Use the local launcher for direct AI summaries or copy the prompt to an approved assistant.

Use left/right to navigate. Share only the Audience window to keep private speaker notes out of sight. **My notes** are visible annotations and appear in the audience window and HTML exports. Scripts are displayed without execution. Browser storage is local and limited. Check the save indicator after applying changes. Export HTML saves one editable presentation with source lines, figures and visible annotations, but omits private speaker notes. Reopened exports are session-only. Review all content before sharing.

## Local project library

The **Projects** sidebar lists browser drafts and projects saved on disk. Click any project to switch to its script, explanations and current review position; hide the sidebar with its **×** button, and reopen it instantly using **Projects** at the left of the toolbar. Closing it expands the script and explanation panes without closing the active project or changing its review position. Your sidebar preference is remembered in that browser; presentation exports start with the sidebar hidden. Use **Rename** to distinguish multiple versions of the same script.

- **Save project** writes a self-contained, editable `.codelabs.json` file to the local launcher’s project folder (by default `~/codeLabs-projects/`). It includes the original script, all sections and operations, quotations, explanation edits, approvals, visible personal notes, private speaker notes, figures and current section/operation. No AI request is involved in saving or reopening.
- The folder is scanned automatically on launch; **Refresh** rescans it. Saved projects remain discoverable after closing the browser or clearing its storage. Copy the intact files to back them up or transfer them.
- **Open file** imports a project from anywhere on your computer; **Open folder** imports matching project files from a selected directory (including subdirectories). **Download file** saves an editable project through your browser, including when the launcher is unavailable. Conflicting imports become separate copies rather than silently overwriting your open work.
- Browser edits are auto-saved when storage is available; click **Save project** again to update the durable folder snapshot after changes. Clicking a project already open in the browser restores that browser version, preserving newer edits. **Close project** removes an open browser copy, not its disk file; if saved, click its remaining sidebar entry to reopen the last folder snapshot.
- Project files are local, unencrypted research files, and contain private speaker notes. Keep them in an approved storage location and do not commit them to GitHub or share them inadvertently. **Export HTML** remains a separate presentation export that omits private speaker notes. Folder writes occur only on explicit save, with atomic replacement and stable unique file names.

Start the launcher with a different persistent folder if desired:

```bash
CODELABS_PROJECT_DIR="$HOME/my-script-reviews" python3 launch.py
```

The project library supports local research scripts up to 15,000 lines and 1.5 million characters, with a 32 MB limit per project file. If a folder was copied from another computer, retain the generated filenames to make the files discoverable automatically; renamed files can still be imported using Open file.

## Technical walkthrough (recommended)

The existing viewer is now review-first. The recommended professor-led walkthrough preserves 4–6 broad sections and adds a sequence of finer, meaningful operations within each. Direct summaries and slide generation remain available under **AI tools**, but are not required.

1. Upload your original script. Select **Technical walkthrough** and choose the explanation depth: Technical (default), Expert methods review, or Accessible.
2. Select Claude Code or Codex and click **Generate explanations**. The local launcher sends the full numbered script to the selected CLI in one isolated session (no separate chunk or synthesis calls; no source execution). No manual JSON handling is required.
3. The agent returns its operation-level annotation JSON, and codeLabs verifies the filename, normalized source fingerprint, line count, consecutive section ranges, and complete nested operation ranges, then opens the technical explanation window automatically. The original project stays unchanged; the new review project has its own annotations.
4. Scroll the source to follow the active operation within its broad section. The first visible code line is the reading point, so small scrolls do not jump to the last slide. Additional scrolling space below the final line lets every operation reach the reading point; scrolling the explanation pane does not navigate the script. Previous/Next and the arrow keys move operation by operation and then across sections. Use the operation dropdown or nested Outline to jump directly to an operation; expand Section overview for context. The active section is highlighted in subdued teal, the current operation in brighter teal, and the exact quoted source lines in gold. Each explanation contains 1–3 short, line-numbered quotations rendered directly from the actual script; click **Show in script** to jump to one. Follow scroll can be turned off to keep an explanation fixed. Approve each section after reading it; **Edit explanation** opens the editor for the active operation, including its What, How, Why and Implications fields and quoted ranges. Editing any operation or its references invalidates the parent section approval. Double-click the explanation directly to edit it in place (each What, How, Why or Implications field is independently editable, as is the section overview). Click Save or press Ctrl/Command+Enter; Escape or Cancel discards the edit. Navigating to another operation or project saves valid pending edits; scroll-follow pauses while an inline editor is open.
5. Click **+ Add note** to add your own lavender annotation to the active operation (or section for older projects). It is stored separately from the generated or revised explanation. Double-click it or click Edit my notes to revise it; saving empty text removes it. Adding/editing a personal note does not invalidate the explanation's approval. **My notes are visible in presented/exported content**; use the private Speaker notes panel for material you do not want the audience to see. Explanations, visible notes, approvals, and the current review section and operation are stored in the same browser. To save the complete editable review for later, use **Save project** in the sidebar. To retain a presentation copy, use **Export HTML**; the exported file includes the script, technical explanations, visible personal notes, and approval states, excluding private speaker notes. To edit the source itself, upload the changed script again and regenerate annotations.

For the manual workflow, expand **Manual agent workflow**, copy the instructions to an approved agent with access to the original script, and import its annotation JSON. This works without the local launcher. Direct generation supports up to 300,000 source characters and 15,000 lines; actual model context/output limits may be smaller. The whole-session timeout is ten minutes. There are no automatic retries or alternate-provider fallbacks. Stop waiting discards the result in the browser but an already-started local CLI may continue until it finishes or times out.

Each operation explicitly explains **What** it does, **How** the actual implementation works, **Why** it is functionally or statistically necessary (without inventing undocumented author intent), and **Implications** for downstream results and inference. The agent instructions request exact operations, inputs and outputs, model definitions, exposure timing, eligibility, thresholds, effect measures and relevant assumptions when applicable. The entire script is still sent in one session; the finer-grained explanations require more output but no per-operation requests. All sections use original 1-based line numbers. The app validates structure, quotation ranges and source identity, not scientific correctness: review the content yourself. Keep lab material private and use only approved agents/accounts.

Previously approved walkthroughs remain unchanged; generate a fresh Technical walkthrough to obtain detailed operations. The new annotation format is codelabs.annotations.v2; manual import still accepts older v1 annotations. Older walkthroughs without structured quotation ranges use line references already in their explanation where possible; otherwise a labeled automatic section excerpt is shown. To select a different excerpt, use Edit and enter up to three quoted ranges of 1–6 lines within the current section.

For the browser smoke test, install Playwright and its Chromium browser, then run `python tests/test_walkthrough.py` from the repository. Stop other codeLabs servers on port 8080 first.

## Four-section code walkthrough (legacy AI tools)

Run the local launcher, upload a script, choose Entire script or a line range, then enable **AI tools** and click **Legacy summary**. Edit the prompt before generating. The prompt is saved locally for future walkthroughs. Reset prompt restores the default. Each section receives your instructions separately, including during synthesis of long sections.

The suggested split favors headings, function definitions and blank lines near quarter points. Check the three start lines before generating, especially around multiline expressions. Changing ranges rebuilds the draft fields. Fewer than four nonblank lines give one explanation.

Choose **Generate 4 sections**, edit the titles and explanations, then **Open four-section presentation**. The original project remains available. Long sections may use multiple calls. Use the full script to retain original line numbering. For an individual slide use One explanation.

## Script to slides

Use the Ubuntu launcher below. Upload a script and choose **Create slides** for the entire file. To narrow the scope, enter From and To, click two line numbers, highlight text, or choose Current step. The estimate shows the provider and range before generation; Create slides uses one session. The default is Claude. Check the selected provider before sending lab material.

One agent session receives the entire selected source and returns a coherent presentation, including an opening and takeaways. No chunk or separate synthesis requests are made. The generated project contains a copy of only the selected source with line numbering starting at 1; the agent receives those same numbers, so the explanations, quotations and displayed code agree. Its steps have consecutive non-overlapping ranges and include bullet points, source quotations, speaker notes and equations when supported by the code. Scrolling the source automatically advances the presentation. Review the draft before presenting. No code is executed. The app cannot verify numerical results or guarantee accurate AI output.

Choose **Ask / Compare** to ask a question or get bullets with an empty question. Check additional providers only when approved to share the same selection with each of them. Follow-ups use the same source and each provider's own recent turns. Review as slide lets you edit an answer before applying it. Conversation history is temporary and excluded from HTML exports.

Legacy summary and Ask / Compare may still use multiple calls. Create slides and Technical walkthrough use one session and can consume plan allowance depending on source length and model. Stop prevents applying the current result, although a request already sent may finish. Retry for Create slides starts a new full session. A local model's context window may limit long answers. The hosted static page has no direct access to local CLI tools.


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

Run `python3 launch.py` from this directory and open http://localhost:8080. Stop any previous server on port 8080 first. Use a trusted single-user machine. The launcher binds to loopback and serves only this interface and its AI endpoints.

Click the first and last line numbers, or highlight code normally. Enable AI tools and choose Legacy summary, review the range and prompt, then Generate explanation. Edit and apply the answer. A matching range replaces the explanation. A new range adds a presentation step. Without the launcher use Copy prompt, then paste the result back.

Providers reset to Claude for each request. Switching is manual. No provider retries through another service.

1. Claude Code — install the official CLI and sign in through Claude Code with your approved account. Verify the active account with `claude auth status`.
2. Codex — install the current CLI, run `codex login` and choose ChatGPT.
3. Ollama — start the service in the same environment and run `ollama pull qwen2.5-coder:7b`. To choose an installed local model set CODELABS_MODEL before starting the launcher.

The app passes the reviewed prompt to the chosen CLI or local Ollama endpoint. Claude and Codex normally send data off-device. Your CLI configuration, policies, account permissions and usage charges still apply. Use approved scripts only. Do not store credentials in this repository.
