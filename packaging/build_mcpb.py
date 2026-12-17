"""Build a Claude Desktop extension (.mcpb) for the current platform.

Steps: freeze the stdio server with PyInstaller (Python and PyMuPDF included, so the user
installs nothing else), write manifest.json, pack with the official `mcpb` CLI.

    python packaging/build_mcpb.py --version 0.1.0 --label macos-arm64

Requires: pip install -r requirements.txt pyinstaller ; npm install -g @anthropic-ai/mcpb
"""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGING = ROOT / "packaging"
BUILD = ROOT / "build" / "mcpb"
DIST = ROOT / "dist"


def platform_id() -> str:
    if sys.platform.startswith("win"):
        return "win32"
    if sys.platform == "darwin":
        return "darwin"
    return "linux"


def default_label() -> str:
    machine = platform.machine().lower()
    arch = "arm64" if machine in ("arm64", "aarch64") else "x64"
    name = {"win32": "windows", "darwin": "macos", "linux": "linux"}[platform_id()]
    return f"{name}-{arch}"


def tool_list() -> list[dict[str, str]]:
    sys.path.insert(0, str(ROOT / "src"))
    from suiteai_mcp.app import create_server

    tools = create_server()._tool_manager._tools
    return [{"name": name, "description": (tool.description or "").strip().splitlines()[0]}
            for name, tool in tools.items()]


def freeze(work: Path) -> Path:
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir",
        "--name", "suiteai",
        "--paths", str(ROOT / "src"),
        "--collect-all", "pymupdf",
        "--copy-metadata", "mcp",
        "--distpath", str(work / "dist"),
        "--workpath", str(work / "pyi"),
        "--specpath", str(work),
        str(PACKAGING / "suiteai_stdio.py"),
    ], check=True)
    return work / "dist" / "suiteai"


def manifest(version: str, label: str) -> dict:
    exe = "server/suiteai.exe" if platform_id() == "win32" else "server/suiteai"
    return {
        "manifest_version": "0.3",
        "name": "suiteai",
        "display_name": "SuiteAI - Atti del Comune di Bitonto",
        "version": version,
        "description": "Cerca e analizza delibere, determine, liquidazioni e verbali del Consiglio "
                       "comunale di Bitonto dalle fonti ufficiali.",
        "long_description": (
            "SuiteAI scarica gli atti pubblicati sull'Albo pretorio e sull'Archivio Atti del Comune di "
            "Bitonto, li conserva in una cartella del computer e permette a Claude di cercarli, "
            "confrontarli e citarne le pagine. Distingue sempre dati, evidenze e valutazioni e non "
            "cancella nulla senza autorizzazione. Pacchetto: " + label + "."
        ),
        "author": {"name": "Coraggio Bitonto"},
        "repository": {"type": "git", "url": "https://github.com/CoraggioBitonto/SuiteAI"},
        "license": "MIT",
        "keywords": ["bitonto", "trasparenza", "albo pretorio", "delibere", "determine"],
        "server": {
            "type": "binary",
            "entry_point": exe,
            "mcp_config": {
                "command": "${__dirname}/" + exe,
                "args": ["--stdio"],
                "env": {
                    "SUITEAI_TRANSPORT": "stdio",
                    "SUITEAI_DATA_DIR": "${user_config.data_dir}",
                    "APP_VERSION": version,
                },
            },
        },
        "user_config": {
            "data_dir": {
                "type": "directory",
                "title": "Cartella dei dati",
                "description": "Dove SuiteAI salva gli atti scaricati (PDF) e il suo indice. "
                               "Servono alcune centinaia di MB. Se la lasciate vuota: "
                               "Documenti/SuiteAI.",
                "required": False,
            }
        },
        "tools": tool_list(),
        "compatibility": {"platforms": [platform_id()]},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="0.1.0")
    parser.add_argument("--label", default=default_label())
    args = parser.parse_args()
    version = args.version.removeprefix("v")

    shutil.rmtree(BUILD, ignore_errors=True)
    bundle = BUILD / "bundle"
    (bundle / "server").mkdir(parents=True)
    frozen = freeze(BUILD)
    shutil.copytree(frozen, bundle / "server", dirs_exist_ok=True)
    icon = PACKAGING / "icon.png"
    data = manifest(version, args.label)
    if icon.exists():
        shutil.copy(icon, bundle / "icon.png")
        data["icon"] = "icon.png"
    (bundle / "manifest.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    DIST.mkdir(exist_ok=True)
    out = DIST / f"suiteai-{version}-{args.label}.mcpb"
    mcpb = shutil.which("mcpb") or shutil.which("mcpb.cmd")
    if not mcpb:
        sys.exit("mcpb CLI not found: npm install -g @anthropic-ai/mcpb")
    subprocess.run([mcpb, "validate", str(bundle / "manifest.json")], check=True)
    subprocess.run([mcpb, "pack", str(bundle), str(out)], check=True)
    print(out)


if __name__ == "__main__":
    main()
