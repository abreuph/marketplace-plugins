#!/usr/bin/env python3
"""Validate plugin data without importing or executing any plugin resource."""
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import zipfile

MAX_FILES = 2000
MAX_BYTES = 100 * 1024 * 1024
MAX_ZIP_BYTES = 25 * 1024 * 1024
MAX_MANIFEST_BYTES = 1024 * 1024
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def is_link(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def sensitive(name):
    name = name.lower()
    return name.startswith((".env", "id_rsa", "credentials")) or name.endswith((".pem", ".key", ".p12"))


def safe_segment(name):
    return bool(name) and name not in (".", "..") and not any(c in name for c in '\\/:<>"|?*') and not any(ord(c) < 32 for c in name) and name == name.rstrip(" .") and name.split(".")[0].lower() not in RESERVED


def validate_plugin(path):
    require(path.is_dir() and not is_link(path), f"Pasta de plugin inválida: {path.name}")
    files, keys, total = [], set(), 0
    for current, directories, names in os.walk(path, followlinks=False):
        for name in sorted(directories + names):
            item = Path(current) / name
            relative = item.relative_to(path).as_posix()
            require(safe_segment(name), f"Caminho incompatível: {relative}")
            require(not is_link(item), f"Link ou junction recusado: {relative}")
            require(name.lower() not in (".git", "node_modules"), f"Conteúdo excluído: {relative}")
            key = relative.lower()
            require(key not in keys, f"Colisão de nomes: {relative}")
            keys.add(key)
            info = item.stat()
            if stat.S_ISDIR(info.st_mode):
                continue
            require(stat.S_ISREG(info.st_mode), f"Arquivo não regular: {relative}")
            require(not sensitive(name), f"Arquivo sensível: {relative}")
            files.append((item, relative))
            total += info.st_size
            require(len(files) <= MAX_FILES, f"Plugin excede {MAX_FILES} arquivos")
            require(total <= MAX_BYTES, "Plugin excede 100 MiB de conteúdo")
    with tempfile.TemporaryFile() as output:
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for item, relative in files:
                archive.write(item, relative)
                require(output.tell() <= MAX_ZIP_BYTES, "Plugin excede 25 MiB compactados")
        require(output.tell() <= MAX_ZIP_BYTES, "Plugin excede 25 MiB compactados")
    return len(files)


def validate(root):
    root = Path(root).resolve()
    directory = root / ".bithub-plugin"
    manifest_path = directory / "marketplace.json"
    require(directory.is_dir() and not is_link(directory), "Diretório de manifesto inválido")
    require(manifest_path.is_file() and not is_link(manifest_path), "Manifesto inválido")
    require(manifest_path.stat().st_size <= MAX_MANIFEST_BYTES, "Manifesto excede 1 MiB")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    require(isinstance(manifest, dict) and manifest.get("name") == "bithub-plugins", "Nome do catálogo inválido")
    entries = manifest.get("plugins")
    require(isinstance(entries, list), "plugins deve ser uma lista")
    plugins_root = root / "plugins"
    if plugins_root.exists():
        require(plugins_root.is_dir() and not is_link(plugins_root), "Pasta plugins inválida")
    seen, count = set(), 0
    for entry in entries:
        require(isinstance(entry, dict), "Entrada de plugin inválida")
        name = entry.get("name")
        require(isinstance(name, str) and NAME.fullmatch(name) and safe_segment(name), "Nome de plugin inválido")
        require(name.lower() not in seen, f"Plugin duplicado: {name}")
        seen.add(name.lower())
        require(entry.get("source") == f"./plugins/{name}", f"Origem inválida: {name}")
        require(isinstance(entry.get("version"), str) and bool(entry["version"].strip()), f"Versão ausente: {name}")
        count += validate_plugin(plugins_root / name)
    if plugins_root.exists():
        for item in plugins_root.iterdir():
            require(not is_link(item), f"Link recusado: plugins/{item.name}")
            require(item.is_dir() and item.name.lower() in seen, f"Conteúdo sem entrada no catálogo: plugins/{item.name}")
    return len(entries), count


if __name__ == "__main__":
    try:
        plugins, files = validate(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
        print(f"Catálogo válido: {plugins} plugins, {files} arquivos. Nenhum recurso executado.")
    except (ValueError, OSError, TypeError, zipfile.BadZipFile) as error:
        print(f"Catálogo inválido: {error}", file=sys.stderr)
        sys.exit(1)
