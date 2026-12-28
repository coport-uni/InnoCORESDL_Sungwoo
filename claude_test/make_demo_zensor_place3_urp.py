"""Split DemoZensorPlace2.urp into subprograms: DemoZensorPlace3.urp.

THIS SCRIPT DOES NOT TOUCH THE ROBOT. It reads
``scenarios/URRobot/Cell7_144/InnoCORE/DemoZensorPlace2.urp`` (which the
operator ran on cell7, 2026-12-28) and writes ``DemoZensorPlace3.urp``
next to it. DemoZensorPlace2 itself is never changed.

DemoZensorPlace3::

    BeforeStart: Gripper Activate (reset off)          (as in v2)
    Robot Program
      MoveJ HomePosition
      Gripper Open (2)
      Call ZensorZigPick
      Call ZensorHotplatePlace
      MoveL HomePosition
    ZensorZigPick        MoveJ SnapshotPos, Cam Locate (loop + not found)
    ZensorHotplatePlace  MoveL HotplateH, Hotplate, Open, Wait, HotplateH
    ZensorHotplatePick   Open, then MoveL HotplateH, Hotplate, Close,
                         Wait, HotplateH: Place in reverse. Defined, not
                         called.

Every node is a block of DemoZensorPlace2's XML copied byte for byte
(taught joints, kinematics, the Cam Locate model) and re-indented. Each
Move names its feature (``referencedName``) instead of pointing at
another Move by relative path, so moving Moves between subprograms
cannot break a path.

The SubProgram and CallSubProgram format is NOT taken from a file
PolyScope saved: neither the repo nor cell6/cell7 holds one. It follows
the RoboDK URP post-processor (ros-industrial/robodk_postprocessors,
``Universal_Robots_URP.py``, written for PolyScope 3.0). As XStream
writes it, the first Call of a subprogram holds its definition, and
the program's top-level ``SubProgram`` entry points back at that Call.
A subprogram nothing calls is defined at the top level. Whether
PolyScope 5.26.4 accepts this is unverified until the pendant opens it.

Usage:
    python claude_test/make_demo_zensor_place3_urp.py
"""

import argparse
import gzip
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CELL7_DIR = REPO_ROOT / "scenarios" / "URRobot" / "Cell7_144" / "InnoCORE"
DEFAULT_SOURCE = CELL7_DIR / "DemoZensorPlace2.urp"
DEFAULT_OUT = CELL7_DIR / "DemoZensorPlace3.urp"

SOURCE_NAME = "DemoZensorPlace2"
PROGRAM_NAME = "DemoZensorPlace3"
ZIG_PICK = "ZensorZigPick"
PLATE_PLACE = "ZensorHotplatePlace"
PLATE_PICK = "ZensorHotplatePick"

BASE_FEATURE = (
    '<feature class="GeomFeatureReference" referencedName="Joint_0_name"/>'
)
SUB_ATTRS = (
    'keepHidden="false" keepSynchronizedWithDisk="false"'
    ' trackProgramExecution="false"'
)
GRIP_CHECK_NOTE = (
    '<Comment comment="PENDANT: add If not'
    ' rq_is_object_detected(&quot;2&quot;) -&gt; Popup + Halt"/>'
)
STEP = "  "  # PolyScope indents two spaces per level


def lines_of(text: str) -> list[str]:
    """Split keeping line ends."""
    return text.splitlines(keepends=True)


def element_at(lines: list[str], start: int) -> tuple[str, int]:
    """Return the element opening on ``lines[start]`` and the next index.

    A self-closing element is one line. Otherwise the element ends on
    the first later line, at the same indentation, closing the same tag.
    """
    line = lines[start]
    match = re.match(r"( *)<([A-Za-z]+)", line)
    if match is None:
        sys.exit(f"no element on line {start + 1}: {line[:60]!r}")
    indent, tag = match.groups()
    if line.rstrip().endswith("/>"):
        return line, start + 1
    close = f"{indent}</{tag}>"
    for end in range(start + 1, len(lines)):
        if lines[end].rstrip("\n") == close:
            return "".join(lines[start : end + 1]), end + 1
    sys.exit(f"no {close!r} after line {start + 1}")


def children_of(block: str) -> list[str]:
    """Return the child elements of ``block``'s ``<children>`` list."""
    lines = lines_of(block)
    start = next(
        i for i, line in enumerate(lines) if line.strip() == "<children>"
    )
    depth = len(lines[start]) - len(lines[start].lstrip())
    items, i = [], start + 1
    while lines[i].strip() != "</children>" or (
        len(lines[i]) - len(lines[i].lstrip()) != depth
    ):
        item, i = element_at(lines, i)
        items.append(item)
    return items


def dedent(block: str) -> str:
    """Strip the first line's indentation from every line."""
    width = len(block) - len(block.lstrip(" "))
    return "".join(line[width:] for line in lines_of(block))


def indent(block: str, level: int) -> str:
    """Indent a dedented block by ``level`` steps."""
    pad = STEP * level
    return "".join(pad + line for line in lines_of(block))


def named(items: list[str], needle: str) -> str:
    """Return the only item whose first line contains ``needle``."""
    hits = [item for item in items if needle in item.splitlines()[0]]
    if len(hits) != 1:
        sys.exit(f"expected 1 item with {needle!r}, found {len(hits)}")
    return hits[0]


def move(tag: str, items: list[str]) -> str:
    """Return a dedented Move block with the base feature by name."""
    body = "".join(indent(dedent(item), 2) for item in items)
    return (
        f"{tag}\n{STEP}{BASE_FEATURE}\n{STEP}<children>\n{body}"
        f"{STEP}</children>\n</Move>\n"
    )


def subprogram(element: str, name: str, items: list[str]) -> str:
    """Return a dedented subprogram definition element."""
    body = "".join(indent(dedent(item), 2) for item in items)
    return (
        f'<{element} name="{name}" {SUB_ATTRS}>\n{STEP}<children>\n'
        f"{body}{STEP}</children>\n</{element}>\n"
    )


def call(definition: str) -> str:
    """Return a dedented CallSubProgram holding the definition."""
    return f"<CallSubProgram>\n{indent(definition, 1)}</CallSubProgram>\n"


def build(source: str) -> str:
    """Assemble DemoZensorPlace3's XML from DemoZensorPlace2's."""
    lines = lines_of(source)
    header = lines[0].replace(
        f'name="{SOURCE_NAME}"', f'name="{PROGRAM_NAME}"', 1
    )
    if header == lines[0]:
        sys.exit("source program name not found")
    top_start = next(
        i for i, line in enumerate(lines) if line == "  <children>\n"
    )
    kinematics = "".join(lines[1:top_start])

    top = children_of(source)
    init = named(top, "<InitVariablesNode")
    before = named(top, '<SpecialSequence type="BeforeStart"')
    main = named(top, "<MainProgram ")
    main_tag = main.splitlines()[0].strip()

    items = children_of(main)
    if len(items) != 5:
        sys.exit(f"expected 5 main nodes in {SOURCE_NAME}, found {len(items)}")
    home_move, open_node, snap_move, cam_locate, plate_move = items

    home_tag = home_move.splitlines()[0].strip()
    snap_tag = snap_move.splitlines()[0].strip()
    plate_tag = plate_move.splitlines()[0].strip()
    snap_point = children_of(snap_move)
    plate_items = children_of(plate_move)
    if len(plate_items) != 6:
        sys.exit(f"expected 6 nodes in the last Move, found {len(plate_items)}")
    plate_h, plate, plate_open, plate_wait, _plate_h_again, home_back = (
        plate_items
    )
    for item, name in ((plate_h, "ZensorHotplateH"), (plate, "ZensorHotplate")):
        if f'name="{name}"' not in item.splitlines()[0]:
            sys.exit(f"unexpected node where {name} should be")
    loop = named(children_of(cam_locate), '"Cam Locate Loop"')
    loop_move = named(children_of(loop), "<Move ")
    close_node = named(
        children_of(loop_move), 'strategyProgramNodeType="Gripper"'
    )

    zig_pick = subprogram(
        "subprogram",
        ZIG_PICK,
        [move(snap_tag, snap_point), dedent(cam_locate)],
    )
    plate_place = subprogram(
        "subprogram",
        PLATE_PLACE,
        [move(plate_tag, [plate_h, plate, plate_open, plate_wait, plate_h])],
    )
    plate_pick = subprogram(
        "SubProgram",
        PLATE_PICK,
        [
            dedent(open_node),
            move(
                plate_tag,
                [
                    plate_h,
                    plate,
                    close_node,
                    GRIP_CHECK_NOTE,
                    plate_wait,
                    plate_h,
                ],
            ),
        ],
    )

    main_body = "".join(
        indent(block, 4)
        for block in (
            move(home_tag, children_of(home_move)),
            dedent(open_node),
            call(zig_pick),
            call(plate_place),
            move(plate_tag, [home_back]),
        )
    )
    top_body = (
        init
        + before
        + f"    {main_tag}\n      <children>\n{main_body}"
        + "      </children>\n    </MainProgram>\n"
        + '    <SubProgram reference="../MainProgram/children/'
        'CallSubProgram/subprogram"/>\n'
        + '    <SubProgram reference="../MainProgram/children/'
        'CallSubProgram[2]/subprogram"/>\n' + indent(plate_pick, 2)
    )
    return f"{header}{kinematics}  <children>\n{top_body}  </children>\n</URProgram>\n"


def resolve(root: ET.Element, parents: dict, el: ET.Element, path: str):
    """Follow an XStream relative reference path from ``el``.

    Returns:
        The element the path names, or None.
    """
    node = el
    for part in path.split("/"):
        if part == "..":
            node = parents.get(node)
        else:
            match = re.fullmatch(r"([A-Za-z]+)(?:\[(\d+)\])?", part)
            if match is None or node is None:
                return None
            hits = [c for c in node if c.tag == match.group(1)]
            index = int(match.group(2) or 1) - 1
            node = hits[index] if index < len(hits) else None
        if node is None:
            return None
    return node


def check(xml: str, source: str) -> None:
    """Parse the result and assert what the split promises.

    Raises:
        SystemExit: A check failed.
    """
    root = ET.fromstring(xml)
    src = ET.fromstring(source)
    parents = {c: p for p in root.iter() for c in p}
    problems = []

    def model(r: ET.Element) -> str:
        return next(
            d.get("value") for d in r.iter("data") if d.get("key") == "model"
        )

    if model(root) != model(src):
        problems.append("Cam Locate model changed")
    for el in root.iter():
        ref = el.get("reference")
        if ref is None:
            continue
        target = resolve(root, parents, el, ref)
        if target is None or target.get("name") is None:
            problems.append(f"{el.tag} reference {ref!r} does not resolve")

    def joints(r: ET.Element) -> dict:
        out = {}
        for w in r.iter("Waypoint"):
            angles = w.find("position/JointAngles").get("angles")
            if out.setdefault(w.get("name"), angles) != angles:
                problems.append(f"waypoint {w.get('name')} has two poses")
        return out

    new_points, old_points = joints(root), joints(src)
    if new_points != old_points:
        problems.append("waypoint names or joints differ from the source")
    defs = {
        e.get("name"): e
        for e in root.iter()
        if e.tag in ("subprogram", "SubProgram") and e.get("name")
    }
    if sorted(defs) != sorted([ZIG_PICK, PLATE_PLACE, PLATE_PICK]):
        problems.append(f"subprograms {sorted(defs)}")
    if problems:
        sys.exit("; ".join(problems))
    for name, sub in defs.items():
        points = [w.get("name") for w in sub.iter("Waypoint")]
        print(f"{name}: {points}")
    print("checks passed")


def main() -> int:
    """Write DemoZensorPlace3.urp; refuse to overwrite."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    if args.out.exists():
        print(f"refusing to overwrite {args.out}", file=sys.stderr)
        return 1
    source = gzip.decompress(args.source.read_bytes()).decode("utf-8")
    result = build(source)
    check(result, source)
    args.out.write_bytes(gzip.compress(result.encode("utf-8")))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
