"""Build the ZensorZigPlace subprogram file: ZensorZigPick in reverse.

THIS SCRIPT DOES NOT TOUCH THE ROBOT. It reads two subprogram files the
pendant saved on cell7 (copied to
``scenarios/URRobot/Cell7_144/InnoCORE/SubPrograms/``) and writes
``ZensorZigPlace.urp`` next to them::

    ZensorZigPlace
      MoveL ZensorZigPlaceH, ZensorZigPlace, Gripper Open, Wait,
            ZensorZigPlaceH

The camera cannot be reversed: when placing, the Zensor is in the
gripper and there is nothing on the zig to locate. So this is
"method A" (operator choice, 2026-12-28). It places in the base frame
at the poses ZensorZigPick was taught at, and assumes the zig itself
does not move. Six Cam Locate detections that morning agreed within
1 mm in x/y and about 1.5 deg in yaw.

The file is ``ZensorHotplatePlace.urp`` with only its waypoint blocks
changed: header, kinematics, the MoveL (base feature, OptiMove speed),
the Gripper Open and the Wait are kept byte for byte. Its
``ZensorHotplateH`` / ``ZensorHotplate`` blocks (base frame, feature
pose zero) are renamed and take the joints of ZensorZigPick's
``ZensorZigH`` / ``ZensorZig``. The new names differ from
ZensorZigPick's on purpose: PolyScope links same-named waypoints, and
ZensorZigPick's are camera-relative. The separate names also let
``ZensorZigPlace`` be re-taught 1-2 mm higher, to release the part
above the seat.

Usage:
    python claude_test/make_zensor_zig_place_urp.py
"""

import argparse
import gzip
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SUB_DIR = (
    REPO_ROOT
    / "scenarios"
    / "URRobot"
    / "Cell7_144"
    / "InnoCORE"
    / "SubPrograms"
)
DEFAULT_TEMPLATE = SUB_DIR / "ZensorHotplatePlace.urp"
DEFAULT_POSES = SUB_DIR / "ZensorZigPick.urp"
DEFAULT_OUT = SUB_DIR / "ZensorZigPlace.urp"

TEMPLATE_NAME = "ZensorHotplatePlace"
PROGRAM_NAME = "ZensorZigPlace"
#: template waypoint -> (new name, ZensorZigPick waypoint to take joints from)
RENAME = {
    "ZensorHotplateH": ("ZensorZigPlaceH", "ZensorZigH"),
    "ZensorHotplate": ("ZensorZigPlace", "ZensorZig"),
}
EXPECTED = [
    "ZensorZigPlaceH",
    "ZensorZigPlace",
    "Gripper",
    "Wait",
    "ZensorZigPlaceH",
]
ZERO_POSE = "0.0, 0.0, 0.0, 0.0, 0.0, 0.0"


def joints_by_name(xml: str) -> dict:
    """Return each waypoint's joint angles, by name (first occurrence)."""
    out = {}
    for w in ET.fromstring(xml).iter("Waypoint"):
        out.setdefault(
            w.get("name"), w.find("position/JointAngles").get("angles")
        )
    return out


def derive(template: str, pick_joints: dict) -> str:
    """Rename the template's waypoints and give them the zig joints."""

    def rewrite(match: re.Match) -> str:
        block, name = match.group(0), match.group("name")
        new_name, source = RENAME[name]
        block = block.replace(f'name="{name}"', f'name="{new_name}"', 1)
        block, count = re.subn(
            r'<JointAngles angles="[^"]*"/>',
            f'<JointAngles angles="{pick_joints[source]}"/>',
            block,
        )
        if count != 1:
            sys.exit(f"{name}: expected one JointAngles, found {count}")
        return block

    waypoint = re.compile(
        r'^(?P<indent> *)<Waypoint type="Fixed"'
        r' name="(?P<name>ZensorHotplateH?)".*?^(?P=indent)</Waypoint>\n',
        re.MULTILINE | re.DOTALL,
    )
    xml, count = waypoint.subn(rewrite, template)
    if count != len(EXPECTED) - 2:
        sys.exit(f"expected 3 template waypoints, rewrote {count}")
    old = f'<URProgram name="{TEMPLATE_NAME}"'
    if xml.count(old) != 1:
        sys.exit("template program name not found exactly once")
    return xml.replace(old, f'<URProgram name="{PROGRAM_NAME}"')


def check(xml: str, pick_joints: dict) -> None:
    """Assert order, joints, base frame and the Open settings.

    Raises:
        SystemExit: A check failed.
    """
    root = ET.fromstring(xml)
    move = root.find("children/MainProgram/children/Move")
    problems = []
    if move.find("feature").get("referencedName") != "Joint_0_name":
        problems.append("the MoveL is not in the base feature")
    order = []
    for node in move.find("children"):
        if node.tag == "Waypoint":
            order.append(node.get("name"))
            if node.find("BaseToFeature").get("pose") != ZERO_POSE:
                problems.append(f"{node.get('name')} is not base-relative")
        elif node.tag == "Contributed":
            order.append("Gripper")
            pos = node.find(".//data[@key='position']").get("value")
            if pos != "0.0":
                problems.append(f"gripper node is not Open ({pos})")
        else:
            order.append(node.tag)
    if order != EXPECTED:
        problems.append(f"order {order}")
    names = {new: src for new, src in RENAME.values()}
    for name, angles in joints_by_name(xml).items():
        if angles != pick_joints[names[name]]:
            problems.append(f"{name} joints differ from {names[name]}")
    if problems:
        sys.exit("; ".join(problems))
    print("checks passed:", " -> ".join(order))


def main() -> int:
    """Write ZensorZigPlace.urp; refuse to overwrite."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--poses", type=Path, default=DEFAULT_POSES)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    if args.out.exists():
        print(f"refusing to overwrite {args.out}", file=sys.stderr)
        return 1
    template = gzip.decompress(args.template.read_bytes()).decode("utf-8")
    poses = gzip.decompress(args.poses.read_bytes()).decode("utf-8")
    pick_joints = joints_by_name(poses)
    result = derive(template, pick_joints)
    check(result, pick_joints)
    args.out.write_bytes(gzip.compress(result.encode("utf-8")))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
