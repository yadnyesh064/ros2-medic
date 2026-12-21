"""Data model shared by every check, the fixer and the reports."""
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

ERROR, WARN, INFO = 'error', 'warn', 'info'
SEVERITY_ORDER = {ERROR: 0, WARN: 1, INFO: 2}


@dataclass
class Fix:
    """A proposed remedy.

    kind:
      'file'    -> replace/create `path` with `new_content` (backed up, undoable)
      'command' -> run `command` (allow-listed, e.g. `ros2 param set`), with optional `undo_command`
      'advice'  -> text only; a human must apply it (code changes, env vars, hardware)
    """
    description: str
    kind: str = 'advice'
    path: Optional[str] = None
    new_content: Optional[str] = None
    command: Optional[List[str]] = None
    undo_command: Optional[List[str]] = None
    advice: Optional[str] = None

    @property
    def automatic(self) -> bool:
        return self.kind in ('file', 'command')


@dataclass
class Finding:
    rule_id: str
    severity: str
    detail: str = ''
    title: str = ''
    cause: str = ''
    fix_hint: str = ''
    docs: str = ''
    fix: Optional[Fix] = None
    context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
