from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import config


@dataclass
class DiscoveredProject:
    name: str
    root_dir: Path
    source_subdir: str  # "edicion" (principal) o "publicaciones" (fallback)
    json_dir: Path
    json_files: List[Path]


def find_project_json_dir(project_root: Path) -> Optional[tuple[str, Path]]:
    """Localiza los JSON técnicos dentro de `edicion/`."""
    edicion_dir = project_root / "edicion"
    if edicion_dir.is_dir() and list(edicion_dir.glob("*.json")):
        return "edicion", edicion_dir
    return None


def discover_projects(generator_output_dir: Optional[Path] = None) -> List[DiscoveredProject]:
    """Escanea Generador Clips/output en busca de proyectos con carpeta edicion/."""
    base = generator_output_dir or config.GENERATOR_OUTPUT_DIR
    if not base.exists():
        return []

    projects: List[DiscoveredProject] = []
    for entry in sorted(base.iterdir()):
        if not entry.is_dir():
            continue
        found = find_project_json_dir(entry)
        if not found:
            continue
        subdir_name, json_dir = found
        jsons = sorted(json_dir.glob("*.json"))
        if jsons:
            projects.append(
                DiscoveredProject(
                    name=entry.name,
                    root_dir=entry,
                    source_subdir=subdir_name,
                    json_dir=json_dir,
                    json_files=jsons,
                )
            )
    return projects


def resolve_project_name_from_json(json_path: Path) -> str:
    """Obtiene el nombre del proyecto a partir de .../output/<proyecto>/edicion/<file>.json."""
    resolved = json_path.resolve()
    if resolved.parent.name.lower() == "edicion":
        return resolved.parent.parent.name
    return resolved.parent.name
