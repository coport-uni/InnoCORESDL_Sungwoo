"""Build the Vial-head v2 programs and their four subprogram files.

THIS SCRIPT DOES NOT TOUCH THE ROBOT. It reads the operator's
``scenarios/URRobot/Cell7_144/InnoCORE/VialHeadHomePick.urp`` (taught on
cell7, 2026-12-28; never changed) and writes six files next to it:

Subprogram files, in the ``SubPrograms/`` folder (one station
operation each, reusable)::

    PickVialHeadHome   Gripper Open, MoveL VialHeadHomeH, VialHeadHome,
                       Close, Wait, VialHeadHomeH
    PlaceVialHead      MoveL VialHeadH, VialHead, Open, Wait, VialHeadH
    PickVialHead       Gripper Open, MoveL VialHeadH, VialHead, Close,
                       Wait, VialHeadH
    PlaceVialHeadHome  MoveL VialHeadHomeH, VialHeadHome, Open, Wait,
                       VialHeadHomeH

Programs::

    VialHeadHomePick2   BeforeStart: Gripper Activate
                        MoveJ HomePosition, Gripper Open,
                        Call PickVialHeadHome, Call PlaceVialHead,
                        MoveL HomePosition
    VialHeadHomePlace2  the same, with Call PickVialHead,
                        Call PlaceVialHeadHome

Every node is a block of VialHeadHomePick copied byte for byte. The
subprogram XML follows what PolyScope 5.26.4 itself wrote when it
re-saved DemoZensorPlace3 on cell7 (LearnedPatterns #65): the
definition sits in its Call with ``keepSynchronizedWithDisk="true"``
and ``<programFile>``, the top-level ``SubProgram`` points back at it,
and a subprogram file is an ordinary program with
``runOnlyOnce="false"`` and no ``crcValue``. The subprograms are
named Pick/Place first so that saving one from the pendant can never
overwrite the existing VialHeadHomePick/VialHeadHomePlace programs.

Usage:
    python claude_test/make_vialhead_v2_urp.py
"""

import argparse
import gzip
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from make_demo_zensor_place3_urp import (
    children_of,
    dedent,
    indent,
    lines_of,
    move,
    named,
    resolve,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
CELL7_DIR = REPO_ROOT / "scenarios" / "URRobot" / "Cell7_144" / "InnoCORE"
DEFAULT_SOURCE = CELL7_DIR / "VialHeadHomePick.urp"
ROBOT_DIR = "/programs/InnoCORE"
#: Subprogram files live in their own folder, on the robot and in the
#: repo alike (operator request, 2026-12-28).
SUB_FOLDER = "SubPrograms"
ROBOT_SUB_DIR = f"{ROBOT_DIR}/{SUB_FOLDER}"

SOURCE_NAME = "VialHeadHomePick"
#: PolyScope's MoveJ defaults; OptiMove (kept from the source) governs.
MOVEJ_SPEED = "1.0471975511965976"
MOVEJ_ACCEL = "1.3962634015954636"
#: (program, first call, second call).
PROGRAMS = (
    ("VialHeadHomePick2", "PickVialHeadHome", "PlaceVialHead"),
    ("VialHeadHomePlace2", "PickVialHead", "PlaceVialHeadHome"),
)


def source_nodes(source: str) -> dict:
    """Name the reusable blocks of VialHeadHomePick.

    Returns:
        Mapping of role to its XML block (as indented in the source),
        plus the header pieces.
    """
    lines = lines_of(source)
    top_start = lines.index("  <children>\n")
    main = named(children_of(source), "<MainProgram ")
    activate, move_block = children_of(main)
    if "GripperActivate" not in activate.splitlines()[0]:
        sys.exit("first node of VialHeadHomePick is not Gripper Activate")
    items = children_of(move_block)
    names = [
        item.split('name="')[1].split('"')[0]
        if "<Waypoint" in item.splitlines()[0]
        else item.split()[0]
        for item in items
    ]
    expected = [
        "HomePosition", "VialHeadHomeH", "VialHeadHome", "<Contributed",
        "<Wait", "VialHeadHomeH", "VialHeadH", "VialHead", "<Contributed",
        "<Wait", "VialHeadH", "HomePosition",
    ]  # fmt: skip
    if names != expected:
        sys.exit(f"unexpected VialHeadHomePick layout: {names}")
    close, open_ = items[3], items[8]
    if 'value="100.0"' not in close or 'value="0.0"' not in open_:
        sys.exit("gripper Close/Open not where expected")
    return {
        "header": lines[0],
        "kinematics": "".join(lines[1:top_start]),
        "init": named(children_of(source), "<InitVariablesNode"),
        "main_tag": main.splitlines()[0].strip(),
        "activate": activate,
        "move_tag": move_block.splitlines()[0].strip(),
        "home": items[0],
        "home_end": items[11],
        "station_home_h": items[1],
        "station_home": items[2],
        "station_h": items[6],
        "station": items[7],
        "close": close,
        "open": open_,
        "wait": items[4],
    }


def subprogram_bodies(n: dict) -> dict:
    """Return each subprogram's dedented child blocks, by name."""
    tag = n["move_tag"]

    def pick(high: str, low: str) -> list[str]:
        return [
            dedent(n["open"]),
            move(tag, [n[high], n[low], n["close"], n["wait"], n[high]]),
        ]

    def place(high: str, low: str) -> list[str]:
        return [move(tag, [n[high], n[low], n["open"], n["wait"], n[high]])]

    return {
        "PickVialHeadHome": pick("station_home_h", "station_home"),
        "PlaceVialHead": place("station_h", "station"),
        "PickVialHead": pick("station_h", "station"),
        "PlaceVialHeadHome": place("station_home_h", "station_home"),
    }


def header(n: dict, name: str, sub: bool) -> str:
    """Return the URProgram opening line, renamed.

    A subprogram file loses the ``crcValue`` (as PolyScope writes it)
    and points one folder further up for its installation.
    """
    line = n["header"].replace(f'name="{SOURCE_NAME}"', f'name="{name}"', 1)
    if sub:
        for old, new in (
            (' crcValue="633835311"', ""),
            (f'directory="{ROBOT_DIR}"', f'directory="{ROBOT_SUB_DIR}"'),
            (
                'installationRelativePath="../default"',
                'installationRelativePath="../../default"',
            ),
        ):
            if old not in line:
                sys.exit(f"header has no {old!r}")
            line = line.replace(old, new)
    return line


def subprogram_file(n: dict, name: str, body: list[str]) -> str:
    """Return a subprogram file: an ordinary program, run in a loop."""
    children = "".join(indent(block, 4) for block in body)
    return (
        f"{header(n, name, sub=True)}{n['kinematics']}  <children>\n"
        f"{n['init']}"
        '    <MainProgram runOnlyOnce="false" InitVariablesNode="false">\n'
        f"      <children>\n{children}      </children>\n"
        "    </MainProgram>\n  </children>\n</URProgram>\n"
    )


def call(name: str, body: list[str]) -> str:
    """Return a dedented Call holding the disk-synchronised definition."""
    children = "".join(indent(block, 3) for block in body)
    return (
        "<CallSubProgram>\n"
        f'  <subprogram name="{name}" keepHidden="false"'
        ' keepSynchronizedWithDisk="true">\n'
        f"    <programFile>{ROBOT_SUB_DIR}/{name}.urp</programFile>\n"
        f"    <children>\n{children}    </children>\n"
        "  </subprogram>\n</CallSubProgram>\n"
    )


def program(n: dict, name: str, first: str, second: str, bodies: dict) -> str:
    """Return a main program that calls two subprograms."""
    movej_tag = n["move_tag"].replace(
        'motionType="MoveL" speed="0.25" acceleration="1.2"',
        f'motionType="MoveJ" speed="{MOVEJ_SPEED}"'
        f' acceleration="{MOVEJ_ACCEL}"',
    )
    if movej_tag == n["move_tag"]:
        sys.exit("could not turn the source MoveL into a MoveJ")
    main_body = "".join(
        indent(block, 4)
        for block in (
            move(movej_tag, [n["home"]]),
            dedent(n["open"]),
            call(first, bodies[first]),
            call(second, bodies[second]),
            move(n["move_tag"], [n["home_end"]]),
        )
    )
    before = (
        '    <SpecialSequence type="BeforeStart">\n      <children>\n'
        f"{indent(dedent(n['activate']), 4)}"
        "      </children>\n    </SpecialSequence>\n"
    )
    refs = "".join(
        f'    <SubProgram reference="../MainProgram/children/'
        f'CallSubProgram{suffix}/subprogram"/>\n'
        for suffix in ("", "[2]")
    )
    return (
        f"{header(n, name, sub=False)}{n['kinematics']}  <children>\n"
        f"{n['init']}{before}    {n['main_tag']}\n      <children>\n"
        f"{main_body}      </children>\n    </MainProgram>\n{refs}"
        "  </children>\n</URProgram>\n"
    )


def check(files: dict, source: str) -> None:
    """Parse every file and assert the structure.

    Raises:
        SystemExit: A check failed.
    """
    src_joints = {
        w.get("name"): w.find("position/JointAngles").get("angles")
        for w in ET.fromstring(source).iter("Waypoint")
    }
    problems = []
    for name, xml in files.items():
        root = ET.fromstring(xml)
        parents = {c: p for p in root.iter() for c in p}
        for el in root.iter():
            ref = el.get("reference")
            if ref and resolve(root, parents, el, ref) is None:
                problems.append(f"{name}: {ref!r} does not resolve")
        for w in root.iter("Waypoint"):
            angles = w.find("position/JointAngles").get("angles")
            if src_joints.get(w.get("name")) != angles:
                problems.append(f"{name}: {w.get('name')} joints differ")
        order = [
            c.get("name")
            if c.tag == "Waypoint"
            else c.find(".//data[@key='position']").get("value")
            if c.tag == "Contributed"
            else c.tag
            for c in root.find("children/MainProgram").iter()
            if c.tag in ("Waypoint", "Contributed", "Wait")
        ]
        print(f"{name}: {' '.join(order)}")
    if problems:
        sys.exit("; ".join(problems))
    print("checks passed")


def main() -> int:
    """Write the six files; refuse to overwrite any of them."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--out-dir", type=Path, default=CELL7_DIR)
    args = parser.parse_args()

    source = gzip.decompress(args.source.read_bytes()).decode("utf-8")
    nodes = source_nodes(source)
    bodies = subprogram_bodies(nodes)
    files = {
        name: subprogram_file(nodes, name, body)
        for name, body in bodies.items()
    }
    for name, first, second in PROGRAMS:
        files[name] = program(nodes, name, first, second, bodies)

    def out_path(name: str) -> Path:
        folder = args.out_dir / SUB_FOLDER if name in bodies else args.out_dir
        return folder / f"{name}.urp"

    clashes = [n for n in files if out_path(n).exists()]
    if clashes:
        print(f"refusing to overwrite: {clashes}", file=sys.stderr)
        return 1
    check(files, source)
    for name, xml in files.items():
        path = out_path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(gzip.compress(xml.encode("utf-8")))
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
