"""Closed FILE -> DATA requests. Only the host dispatches and publishes."""
from dataclasses import dataclass
from pathlib import Path
import re


@dataclass(frozen=True)
class Inventory:
    root: Path
    names: tuple[str, ...]
    target: str = ""

    @property
    def heading(self):
        return "Arquivo" if self.target else "Pasta"

    def steps(self, agent):
        if agent == "FILE":
            if self.target:
                return [{"action": "copy_file", "params": {"source": str(self.root / name),
                         "destination": str(self.root / self.target / name)}} for name in self.names]
            return [{"action": "create_folder", "params": {"path": str(self.root / name)}}
                    for name in self.names]
        if agent != "DATA":
            raise ValueError("Agente fora do contrato de inventário.")
        manifest = {"name": "Inventario", "sheets": [{"title": "Inventario",
                    "rows": [[self.heading]] + [[name] for name in self.names]}]}
        return [{"action": "create_workbook", "params": {"manifest": manifest}}]

    def plan(self, goal, *, include_steps=False):
        nodes = [{"agent": "FILE", "task": re.split(" e salve ", goal, maxsplit=1, flags=re.I)[0], "params": {}},
                 {"agent": "DATA", "task": "Criar a planilha Excel do inventário solicitado",
                  "depends_on": 1, "params": {}}]
        for node in nodes:
            node["original_task"] = goal
            if include_steps:
                node["steps"] = self.steps(node["agent"])
        return {"analysis": "Conferir os itens antes de entregar a planilha Excel.",
                "fast_path": "inventory", "subtasks": nodes}

    def check_destination(self):
        from core.artifact_export import check_destination
        check_destination(str(self.root))
        if self.target:
            check_destination(str(self.root / self.target))

    def check_plan(self, nodes):
        if (len(nodes) != 2 or [n.get("agent") for n in nodes] != ["FILE", "DATA"]
                or nodes[1].get("depends_on") != 1
                or any(n.get("steps") != self.steps(n["agent"]) for n in nodes)):
            raise ValueError("Inventário exige todos os itens FILE e a planilha DATA dependente.")


def parse(goal):
    from core.file_contracts import folder_sequence
    from core.paths import is_network_path
    text = (goal or "").strip().rstrip(".!")
    match = re.fullmatch(r'(Na pasta "([^"\r\n]+)", crie as pastas [^\r\n]+?) e salve uma planilha Excel com a lista das pastas', text, re.I)
    if match:
        steps = folder_sequence(match[1])
        if steps:
            return Inventory(Path(match[2]), tuple(Path(step["params"]["path"]).name for step in steps))
        return None
    match = re.fullmatch(r'Na pasta "([^"\r\n]+)", copie os arquivos (.+?) para a subpasta ([\w-]{1,64}) e salve uma planilha Excel com a lista dos arquivos copiados', text, re.I)
    if not match:
        return None
    root, files, target = match.groups()
    names = tuple(re.split(r"\s*,\s*|\s+e\s+", files, flags=re.I))
    if (not re.match(r"[A-Za-z]:[\\/]", root) or is_network_path(root)
            or ".." in re.split(r"[\\/]", root) or any(c in root for c in "{}")
            or not 2 <= len(names) <= 40 or len(set(n.casefold() for n in names)) != len(names)
            or any(not re.fullmatch(r"[\w-]{1,64}\.txt", n, re.I) for n in names)
            or any(re.fullmatch(r"con|prn|aux|nul|(?:com|lpt)[0-9¹²³]", Path(n).stem, re.I)
                   for n in (*names, target))):
        return None
    return Inventory(Path(root), names, target)


def review(spec, workbook, stopped):
    """Independent read-only reviews. No model, executor, ledger or UI in worker threads."""
    from concurrent.futures import ThreadPoolExecutor
    from agents.file_agent import verify_inventory_files
    from agents.data_agent import verify_inventory_sheet

    if stopped():
        return False, False
    with ThreadPoolExecutor(max_workers=2, thread_name_prefix="inventory") as pool:
        files = pool.submit(verify_inventory_files, spec)
        sheet = pool.submit(verify_inventory_sheet, spec, workbook)
        return files.result(), sheet.result()
