# JARVIS — Personal AI Desktop Assistant

JARVIS is a Windows-first personal AI assistant foundation built with Python, PySide6, and SQLite. It is designed as a long-term project: the first version focuses on a coherent desktop application, real provider connections, persistent personal data, restricted local tools, and workspace-scoped code review.

This is an independent implementation. It does not copy or depend on OpenAI SkyDive or the fictional Iron Man JARVIS.

## 1. What is implemented

### Desktop application
- PySide6 desktop window with a dark charcoal interface and cyan accents.
- Conversation panel with message history stored in SQLite.
- Provider status, memory status, settings, and emergency stop control.
- Background worker threads for AI requests, microphone recognition, and speech playback.

### AI providers
- OpenAI Chat Completions API integration.
- Ollama local `/api/chat` integration.
- Provider selection and model settings in the application.
- API keys are read from `.env`; the settings UI never stores or displays the key.
- Clear errors are shown when the provider is not configured or cannot be reached.

### Persistent memory and knowledge
- SQLite-backed personal memories with categories, search, update/upsert, list, and delete.
- Knowledge entries that can be added manually, searched, and retrieved into AI context.
- Text and Markdown import, plus optional PDF text import through `pypdf`.
- Conversation history, standalone notes, and task tracking.
- JARVIS only treats information as permanently saved after the database write succeeds.

### Computer tools and permissions
- Fixed tool registry; there is no arbitrary shell-command execution tool.
- Initial application launch allowlist: VS Code, File Explorer, Notepad, and Calculator.
- Read basic system information.
- List files and open directories inside the authorized workspace.
- Activity log records tool actions.
- Emergency stop blocks new assistant requests.

### Coding workspace
- Select one authorized project directory.
- List and read supported source files inside that directory.
- Create a new file or propose a complete replacement for an existing file.
- Review a unified diff before approving a write.
- Reject paths outside the workspace and reject stale proposals when the original file changes after review.
- Excludes common generated folders such as `.git`, `.venv`, `venv`, `node_modules`, and `__pycache__` from workspace browsing.

## 2. Project structure

```text
JARVIS/
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── config/
│   ├── __init__.py
│   ├── settings.py
│   └── logging_config.py
├── core/
│   ├── __init__.py
│   ├── assistant.py
│   ├── ai_manager.py
│   ├── conversation_manager.py
│   └── tool_registry.py
├── ai/
│   ├── __init__.py
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base_provider.py
│   │   ├── openai_provider.py
│   │   └── ollama_provider.py
│   └── prompts/
│       ├── __init__.py
│       └── system_prompt.py
├── voice/
│   ├── __init__.py
│   ├── speech_to_text.py
│   ├── text_to_speech.py
│   └── voice_manager.py
├── memory/
│   ├── __init__.py
│   ├── database.py
│   ├── memory_manager.py
│   └── knowledge_manager.py
├── automation/
│   ├── __init__.py
│   ├── application_manager.py
│   ├── computer_manager.py
│   └── permission_manager.py
├── coding/
│   ├── __init__.py
│   ├── workspace_manager.py
│   ├── code_reader.py
│   └── code_editor.py
├── assistant_modules/
│   ├── __init__.py
│   ├── notes_manager.py
│   └── task_manager.py
├── interface/
│   ├── __init__.py
│   ├── main_window.py
│   ├── chat_widget.py
│   ├── data_widgets.py
│   ├── workspace_widget.py
│   ├── settings_window.py
│   └── styles.py
├── data/
│   └── .gitkeep
├── logs/
│   └── .gitkeep
└── tests/
    ├── __init__.py
    ├── test_memory.py
    ├── test_tools.py
    └── test_workspace.py
```

## 3. Requirements

- Windows 11.
- Python 3.12 or later. Python 3.14 should work when compatible wheels for the dependencies are available.
- Visual Studio Code (recommended for development).
- An OpenAI API key **or** an installed/running Ollama server with a downloaded model.

The core dependencies are PySide6, Requests, python-dotenv, and psutil. Voice and PDF features are optional.

## 4. Windows PowerShell installation

Open PowerShell in the folder where you want the project to live.

```powershell
# 1. Enter the project folder
cd "C:\Path\To\JARVIS"

# 2. Create a virtual environment
python -m venv .venv

# 3. Activate it
.\.venv\Scripts\Activate.ps1

# 4. Upgrade pip and install core dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 5. Create your local environment file
Copy-Item .env.example .env

# 6. Launch JARVIS
python main.py
```

If PowerShell blocks virtual-environment activation, run this once in the current PowerShell session, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Do not upload `.env` or the `.venv` folder to GitHub.

## 5. Configure an AI provider

### Option A — OpenAI

1. Open `.env` in VS Code.
2. Set `JARVIS_AI_PROVIDER=openai`.
3. Set `OPENAI_API_KEY` to your own API key.
4. Keep `OPENAI_MODEL=gpt-4o-mini` or change it to a model available to your account.
5. Save `.env` and launch JARVIS again.

The key is loaded locally and is not written to `data/settings.json` or the application log. Do not paste the key into the JARVIS chat.

### Option B — Ollama

1. Install Ollama for Windows from the official Ollama website.
2. Start Ollama.
3. In PowerShell, download a model, for example:

```powershell
ollama pull llama3.2
```

4. In `.env`, set:

```env
JARVIS_AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

5. Start JARVIS. The local model must be available and the Ollama server must be running.

The provider and model names can also be changed in **Settings**. Settings saved through the app are stored in `data/settings.json`. Environment variables take priority when the app starts.

## 6. Voice setup (optional)

The initial voice path uses SpeechRecognition's microphone input and pyttsx3 for spoken output. Speech recognition uses its Google recognition service in this implementation, so it needs an internet connection. The packages are not mandatory for typed chat.

Install voice packages separately:

```powershell
python -m pip install SpeechRecognition pyttsx3
```

Microphone capture also requires PyAudio. Install a PyAudio build compatible with your Python version and Windows architecture. If a compatible wheel is not available for Python 3.14, use a supported Python version in a separate virtual environment for voice testing or defer microphone support until a compatible package is available.

In JARVIS, click **Listen**, speak, and the recognized text is sent to the conversation. After a response, use **Speak last response** for text-to-speech.

A wake phrase such as "Hey JARVIS" is not implemented yet.

## 7. PDF knowledge import (optional)

```powershell
python -m pip install pypdf
```

Then use **Knowledge → Import file** and choose a PDF. Only extractable text is imported; scanned-image PDFs require OCR and are not handled by this initial version.

## 8. Memory and knowledge behavior

- Use the **Memory** tab to save facts and preferences that should persist across application restarts.
- Use the **Knowledge** tab to add reference material and import files.
- Conversation messages are saved automatically in SQLite as conversation history, but are not automatically converted into permanent personal memories.
- Relevant saved memory and knowledge snippets are added to AI context when a new request is processed. The initial retrieval uses SQLite text matching, not embeddings or semantic vector search.
- Application data is stored in `data/jarvis.db` and settings in `data/settings.json`.

## 9. Workspace and file permissions

1. Open **Workspace**.
2. Click **Choose workspace** and select a project folder you intentionally authorize.
3. Select a listed source file to read it.
4. Select a file, describe a change in the instruction box, and choose **Generate AI proposal** to ask the selected AI provider for a draft. The response is placed in the editor only; it is not saved.
5. Review or manually edit the draft, then click **Review & apply changes**. JARVIS displays a diff and writes only after you choose **Apply**.
6. To create a new source file, enter a relative path, describe what it should contain, choose **Generate AI proposal** or write the contents yourself, and choose **Propose new file**.

The coding workspace is not a full VS Code extension and does not yet inspect editor tabs or control the VS Code UI. The first version does not run terminal commands, Git operations, or tests on your behalf. It does not permit arbitrary AI-generated computer actions.

## 10. Tests

From the project root, with the virtual environment activated:

```powershell
python -m unittest discover -s tests -v
```

The tests cover SQLite memory/knowledge/notes/tasks, tool registry restrictions, workspace path validation, and the explicit file-approval workflow.

## 11. Security notes and current limits

- Never store `.env` in version control. The `.gitignore` excludes it.
- The tool registry only runs explicitly registered handlers; it is not a shell interface.
- Application launch is limited to a small allowlist.
- Coding file reads/writes are restricted to the selected workspace and supported text/source extensions.
- File modifications are previewed and require explicit approval.
- Knowledge imports are treated as data, not trusted instructions.
- The emergency stop blocks new assistant requests; it does not forcibly terminate an in-flight network request or OS process.
- This is an initial personal-use foundation, not a security-audited product. Review proposed edits and keep backups of important projects.

## 12. Development roadmap

1. **Stabilize the foundation:** test on the target Windows/Python environment, improve settings validation, and add UI tests.
2. **Better memory retrieval:** add embeddings, semantic search, explicit memory extraction proposals, and memory editing from chat.
3. **Voice upgrades:** local speech-to-text, voice activity detection, configurable voices, and eventually optional wake-word detection.
4. **Coding assistant:** AI-generated file proposals, multi-file diffs, project summaries, diagnostics, test execution with approval, and Git-aware workflows.
5. **Desktop integration:** configurable application shortcuts, selected-window context, and permission prompts for each higher-risk operation.
6. **Personal assistant features:** reminders, calendar integration, daily briefings, and configurable automations.
7. **Local-first privacy controls:** model selection, data retention controls, export/import, and granular permissions.

The aim is to extend this foundation incrementally without turning it into one oversized file or granting unrestricted computer control.
