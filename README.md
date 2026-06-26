# GUI Manifester

Windows desktop app for generating Kubernetes manifests from application configuration.

## Requirements

- Python 3.11+
- Windows (PySide6; may run on Linux/macOS with the same dependencies)

## Setup

```powershell
cd H:\src\gui-manifester
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

## Run

```powershell
gui-manifester
```

Or:

```powershell
python -m gui_manifester.main
```

## What it generates

From tabbed inputs the app can emit a multi-document YAML file containing, as needed:

| Resource | When |
|----------|------|
| ServiceAccount | Optional (default on) |
| ConfigMap | Env vars marked `configmap` |
| Secret | Any secret rows (connection strings, API keys) |
| PersistentVolume | Storage rows with type `pv` |
| PersistentVolumeClaim | Any storage row |
| Deployment | Always |
| Service | When ports are defined |
| CronJob | CronJob tab rows |

## Build portable executable

Single-command build (creates `.venv` if needed, installs deps, runs PyInstaller):

```powershell
.\scripts\build.ps1
```

Output: `dist\GUI-Manifester.exe` — a self-contained Windows GUI binary you can copy to any machine without Python installed.

Options:

```powershell
.\scripts\build.ps1 -Clean    # remove build/ and dist/ before building
.\scripts\build.ps1 -OneDir   # folder layout (faster cold start, not a single file)
```

Manual build:

```powershell
pip install -e ".[build]"
pyinstaller gui-manifester.spec --noconfirm
```

CI: pushing to `main`/`master` or running the **Build portable executable** workflow produces a downloadable artifact. Tagging `v*` also attaches the `.exe` to a GitHub release.

## C# alternative

If you prefer a native WPF app, the same `AppConfig` model and generator logic map cleanly to a C# class library with YamlDotNet and a WPF shell. The Python project structure under `src/gui_manifester/` is the reference design.
