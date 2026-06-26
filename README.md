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

## Packaging (optional)

```powershell
pip install pyinstaller
pyinstaller --onefile --windowed --name GUI-Manifester src\gui_manifester\main.py
```

## C# alternative

If you prefer a native WPF app, the same `AppConfig` model and generator logic map cleanly to a C# class library with YamlDotNet and a WPF shell. The Python project structure under `src/gui_manifester/` is the reference design.
