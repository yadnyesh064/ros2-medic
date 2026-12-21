"""Static linter (no running ROS needed): finds ROS packages used by the code but missing
from package.xml, and can generate the fix."""
import re
from pathlib import Path
from typing import List, Optional, Set

from rosmedic.models import WARN, Finding, Fix
from rosmedic.rules import explain, load_rules

BUILTIN_ROS_PACKAGES = {
    'rclpy', 'rclcpp', 'rclcpp_action', 'rclcpp_lifecycle', 'rclcpp_components', 'std_msgs',
    'std_srvs', 'geometry_msgs', 'sensor_msgs', 'nav_msgs', 'visualization_msgs', 'diagnostic_msgs',
    'builtin_interfaces', 'action_msgs', 'lifecycle_msgs', 'rcl_interfaces', 'tf2', 'tf2_ros',
    'tf2_msgs', 'tf2_geometry_msgs', 'tf2_py', 'cv_bridge', 'image_transport', 'sensor_msgs_py',
    'launch', 'launch_ros', 'launch_testing', 'ament_index_python', 'rosbag2_py', 'nav2_msgs',
    'trajectory_msgs', 'control_msgs', 'example_interfaces', 'message_filters', 'pluginlib',
    'rosidl_runtime_py', 'rosgraph_msgs', 'shape_msgs', 'stereo_msgs', 'unique_identifier_msgs',
}
_DEP_TAGS = r'(?:depend|build_depend|exec_depend|build_export_depend|buildtool_depend|' \
            r'buildtool_export_depend|test_depend|doc_depend)'
_DECLARED = re.compile(rf'<\s*{_DEP_TAGS}[^>]*>\s*([^<\s]+)\s*<')
_DEP_LINE = re.compile(r'<\w*depend[ >]')
_PY_IMPORT = re.compile(r'^\s*(?:from|import)\s+([A-Za-z_]\w*)', re.M)
_CPP_INCLUDE = re.compile(r'^\s*#\s*include\s*[<"]([A-Za-z_]\w*)/', re.M)
_SKIP_DIRS = {'build', 'install', 'log', '.git', 'test', 'tests', '__pycache__', 'node_modules'}


def known_ros_packages() -> Set[str]:
    known = set(BUILTIN_ROS_PACKAGES)
    try:
        from ament_index_python.packages import get_packages_with_prefixes
        known |= set(get_packages_with_prefixes())
    except Exception:
        pass
    return known


def _walk(root: Path):
    for p in root.rglob('*'):
        if any(part in _SKIP_DIRS for part in p.relative_to(root).parts[:-1]):
            continue
        if p.is_file():
            yield p


def find_packages(root: Path) -> List[Path]:
    return sorted(p.parent for p in root.rglob('package.xml')
                  if not any(part in _SKIP_DIRS for part in p.relative_to(root).parts[:-1]))


def _pkg_name(xml: str, fallback: str) -> str:
    m = re.search(r'<name>\s*([^<\s]+)\s*</name>', xml)
    return m.group(1) if m else fallback


def insert_deps(xml: str, deps: List[tuple]) -> str:
    """deps: [(tag, name)] -> package.xml text with the entries added in a sensible place."""
    lines = xml.splitlines(keepends=True)
    new = [f'  <{t}>{n}</{t}>\n' for t, n in sorted(deps, key=lambda x: x[1])]
    idx = None
    for i, line in enumerate(lines):
        if _DEP_LINE.search(line):
            idx = i + 1
    if idx is None:
        idx = next((i for i, l in enumerate(lines) if '<export' in l), None)
    if idx is None:
        idx = next((i for i, l in enumerate(lines) if '</package>' in l), None)
    if idx is None:
        return xml
    if idx > 0 and not lines[idx - 1].endswith('\n'):
        lines[idx - 1] += '\n'
    lines[idx:idx] = new
    return ''.join(lines)


def lint_package(pkg_dir: Path, known: Set[str]) -> Optional[Finding]:
    xml_path = pkg_dir / 'package.xml'
    xml = xml_path.read_text(encoding='utf-8')
    name = _pkg_name(xml, pkg_dir.name)
    declared = set(_DECLARED.findall(xml))
    py_used, cpp_used, local = set(), set(), set()
    for f in _walk(pkg_dir):
        local.add(f.stem)
        if f.is_dir():
            local.add(f.name)
        if f.suffix == '.py':
            py_used |= set(_PY_IMPORT.findall(f.read_text(encoding='utf-8', errors='ignore')))
        elif f.suffix in ('.cpp', '.cc', '.cxx', '.hpp', '.h'):
            cpp_used |= set(_CPP_INCLUDE.findall(f.read_text(encoding='utf-8', errors='ignore')))
    for d in pkg_dir.rglob('*'):
        if d.is_dir():
            local.add(d.name)
    ignore = declared | local | {name}
    deps = []
    for m in sorted((cpp_used & known) - ignore):
        deps.append(('depend', m))
    for m in sorted((py_used & known) - ignore - cpp_used):
        deps.append(('exec_depend', m))
    if not deps:
        return None
    names = ', '.join(n for _, n in deps)
    return Finding(
        'PKG_MISSING_DEPEND', WARN,
        detail=f'{xml_path}: missing {names}',
        context={'package': name, 'missing': [n for _, n in deps]},
        fix=Fix(f'Add {names} to {xml_path.name}', kind='file',
                path=str(xml_path), new_content=insert_deps(xml, deps)))


def lint_path(root: str, known: Optional[Set[str]] = None) -> List[Finding]:
    known = known if known is not None else known_ros_packages()
    root_p = Path(root)
    pkgs = find_packages(root_p) if root_p.is_dir() else []
    sibling = set()
    for p in pkgs:
        sibling.add(_pkg_name((p / 'package.xml').read_text(encoding='utf-8'), p.name))
    findings = []
    for p in pkgs:
        f = lint_package(p, known | sibling)
        if f:
            findings.append(f)
    rules = load_rules()
    return [explain(f, rules) for f in findings]
