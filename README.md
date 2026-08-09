# EasyShell

EasyShell is a local-first natural-language interface for common Windows CMD tasks.
It uses **RAG** to retrieve likely commands from a command reference and an **Ollama** model to select a command and extract structured arguments. The LLM never receives permission to emit and execute arbitrary shell strings.

## Architecture

```text
Natural-language request
        |
        v
Ollama embedding model
        |
        v
Cosine-similarity RAG over command catalog
        |
        v
Top-K command candidates
        |
        v
Ollama chat model + Pydantic JSON schema
        |
        v
Validated {command, arguments}
        |
        v
Risk gate + explicit trusted executor
        |
        v
Windows operation
```

## What is included

- Command catalog generated from `data/easyshell_commands.txt`, extracted from the supplied A-Z Windows CMD reference.
- Local embeddings via Ollama.
- Numpy cosine-similarity vector index (no external vector DB required for a small command catalog).
- Schema-constrained routing with Pydantic.
- Interactive CLI with conversational current-directory state.
- Read-only trusted executors for common commands.
- Mutating commands disabled by default.
- RAG can retrieve the full catalog even when a command has no executor; unsupported commands are reported rather than executed.

## Requirements

- Windows 10/11 recommended for execution.
- Python 3.10+
- Ollama installed and running.

Install Python dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Pull models (defaults):

```powershell
ollama pull qwen3:4b
ollama pull embeddinggemma
```

If you prefer different local models, set environment variables:

```powershell
$env:EASYSHELL_CHAT_MODEL="qwen3:4b"
$env:EASYSHELL_EMBED_MODEL="embeddinggemma"
```

## Build/inspect the command catalog

The project already contains the extracted reference text. Build `commands.json` with:

```powershell
python build_catalog.py
```

## Run

Interactive mode:

```powershell
python main.py
```

One-shot mode:

```powershell
python main.py --explain "show me my active network connections"
```

Examples:

```text
show files here
go to Downloads
what is my IP address
show active network connections
ping google.com
show running programs
who am I
show system information
```

## Safety model

EasyShell deliberately does **not** execute arbitrary strings returned by the LLM.

1. RAG retrieves known commands.
2. The LLM must choose one of those retrieved commands.
3. Pydantic validates its output.
4. The executor has an explicit implementation whitelist.
5. `subprocess.run(..., shell=False)` is used for supported external commands.
6. Medium/high-risk actions require confirmation.
7. Mutating handlers are disabled unless `EASYSHELL_ALLOW_MUTATIONS=true`.

Currently `MD` is the included example mutating handler. Destructive operations such as delete, format, shutdown, registry editing, and process killing are intentionally not implemented by default even though the RAG catalog can identify them.

## Why Numpy instead of Chroma/FAISS?

The source catalog is only around a few hundred commands. A normalized embedding matrix plus a dot product is simpler and has fewer dependencies. If the knowledge base grows to many documents/examples, replace `CommandIndex` with Chroma, FAISS, Qdrant, etc.; the planner/executor architecture can remain unchanged.

## Add a trusted command

1. Ensure it exists in `data/commands.json` or the source reference.
2. Add examples/category metadata if useful in `easyshell/catalog.py`.
3. Implement an explicit handler in `easyshell/executor.py`.
4. Never concatenate model-generated text into a `shell=True` command.
5. Add tests.

## Project layout

```text
easyshell_project/
  main.py
  build_catalog.py
  requirements.txt
  README.md
  data/
    easyshell_commands.txt
    commands.json
  easyshell/
    app.py
    catalog.py
    config.py
    executor.py
    planner.py
    rag.py
    schemas.py
  tests/
    test_catalog.py
```
