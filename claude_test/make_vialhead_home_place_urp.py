"""Derive VialHeadHomePlace.urp from the operator's VialHeadHomePick.urp.

THIS SCRIPT DOES NOT TOUCH THE ROBOT. It reads
``scenarios/URRobot/Cell7_144/InnoCORE/VialHeadHomePick.urp`` (taught on
cell7's pendant, 2026-12-28) and writes ``VialHeadHomePlace.urp`` next
to it. VialHeadHomePick itself is never changed.

VialHeadHomePick picks at VialHeadHome and places at VialHead. The
derived program swaps the two stations: it picks at VialHead and places
at VialHeadHome. Every Waypoint block of one station is replaced, whole,
by the block of its partner (``VialHeadHomeH`` <-> ``VialHeadH``,
``VialHeadHome`` <-> ``VialHead``). The gripper Close / Open nodes, the
Waits, the Move speeds and the HomePosition ends stay where they were,
so the order becomes::

    Gripper Activate
    MoveL HomePosition, VialHeadH, VialHead, Close, Wait, VialHeadH,
          VialHeadHomeH, VialHeadHome, Open, Wait, VialHeadHomeH,
          HomePosition

Usage:
    python claude_test/make_vialhead_home_place_urp.py
"""

import argparse
import gzip
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CELL7_DIR = REPO_ROOT / "scenarios" / "URRobot" / "Cell7_144" / "InnoCORE"
DEFAULT_SOURCE = CELL7_DIR / "VialHeadHomePick.urp"
DEFAULT_OUT = CELL7_DIR / "VialHeadHomePlace.urp"

SOURCE_NAME = "VialHeadHomePick"
PROGRAM_NAME = "VialHeadHomePlace"
SWAP = {
    "VialHeadHomeH": "VialHeadH",
    "VialHeadHome": "VialHead",
    "VialHeadH": "VialHeadHomeH",
    "VialHead": "VialHeadHome",
}
EXPECTED_ORDER = [
    "HomePosition",
    "VialHeadH",
    "VialHead",
    "VialHeadH",
    "VialHeadHomeH",
    "VialHeadHome",
    "VialHeadHomeH",
    "HomePosition",
]
#: One Waypoint element, from its opening line through the matching
#: close at the same indentation.
WAYPOINT = re.compile(
    r'^(?P<indent> *)<Waypoint type="Fixed" name="(?P<name>[^"]+)"'
    r".*?^(?P=indent)</Waypoint>\n",
    re.MULTILINE | re.DOTALL,
)


def derive(xml: str) -> str:
    """Swap the two stations' waypoint blocks and rename the program."""
    blocks = {}
    for match in WAYPOINT.finditer(xml):
        blocks.setdefault(match.group("name"), match.group(0))
    missing = sorted(set(SWAP) - set(blocks))
    if missing:
        sys.exit(f"waypoints missing from {SOURCE_NAME}: {missing}")

    def swap(match: re.Match) -> str:
        name = match.group("name")
        return blocks[SWAP[name]] if name in SWAP else match.group(0)

    xml = WAYPOINT.sub(swap, xml)
    old = f'<URProgram name="{SOURCE_NAME}"'
    if xml.count(old) != 1:
        sys.exit("source program name not found exactly once")
    return xml.replace(old, f'<URProgram name="{PROGRAM_NAME}"')


def check(xml: str, source: str) -> None:
    """Assert the order, the joints and that nothing else moved.

    Raises:
        SystemExit: A check failed.
    """
    root, src = ET.fromstring(xml), ET.fromstring(source)

    def joints(r: ET.Element) -> dict:
        return {
            w.get("name"): w.find("position/JointAngles").get("angles")
            for w in r.iter("Waypoint")
        }

    problems = []
    order = [w.get("name") for w in root.iter("Waypoint")]
    if order != EXPECTED_ORDER:
        problems.append(f"waypoint order {order}")
    if joints(root) != joints(src):
        problems.append("a waypoint name now has different joints")
    move = root.find(".//Move")
    kinds = [
        c.get("name") or c.find(".//data[@key='position']").get("value")
        if c.tag != "Wait"
        else "Wait"
        for c in move.find("children")
    ]
    grip = [k for k in kinds if k in ("100.0", "0.0", "Wait")]
    if grip != ["100.0", "Wait", "0.0", "Wait"]:
        problems.append(f"gripper/wait sequence {grip}")
    if kinds.index("100.0") != kinds.index("VialHead") + 1:
        problems.append("Close is not right after VialHead")
    if kinds.index("0.0") != kinds.index("VialHeadHome") + 1:
        problems.append("Open is not right after VialHeadHome")
    if problems:
        sys.exit("; ".join(problems))
    print("checks passed:", " -> ".join(kinds))


def main() -> int:
    """Write VialHeadHomePlace.urp; refuse to overwrite."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    if args.out.exists():
        print(f"refusing to overwrite {args.out}", file=sys.stderr)
        return 1
    source = gzip.decompress(args.source.read_bytes()).decode("utf-8")
    result = derive(source)
    check(result, source)
    args.out.write_bytes(gzip.compress(result.encode("utf-8")))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
