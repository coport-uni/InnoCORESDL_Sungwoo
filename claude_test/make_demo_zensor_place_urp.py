"""Build the DemoZensorPlace.urp draft for cell7 (UR, Hand-E, wrist cam).

THIS SCRIPT DOES NOT TOUCH THE ROBOT. It reads a backed-up ``.urp``
from the repo and writes a new gzip ``.urp`` next to it.

The draft is a pick-and-place program tree the operator finishes on the
pendant: re-teach every waypoint, insert the Robotiq ``Cam Locate`` node
where the comment says, and move the PICK nodes into its loop. The Cam
Locate node itself is not generated, because its object model is made
by the URCap's teaching wizard against this robot's own camera
calibration.

Node formats are copied from programs PolyScope saved itself:

* ``Gripper Activate`` / ``Gripper`` (Robotiq_Grippers) and the
  ``Cam Locate`` pick layout from
  ``scenarios/URRobot/Cell6_143/Robotq_test.urp``;
* ``Script`` lines (one ``ExpressionChar`` per character) from
  ``scenarios/URRobot/Cell6_143/CreativeFestival1.urp``;
* the kinematics block and the placeholder pose from cell7's own
  ``scenarios/URRobot/Cell7_144/InnoCORE/Test1.urp``.

Every waypoint is a copy of Test1's ``Waypoint_1``, so an untaught step
goes to a pose this arm already runs to. The first node of the main
program is a blocking popup that says the program is a draft.

Usage:
    python claude_test/make_demo_zensor_place_urp.py
"""

import argparse
import copy
import gzip
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CELL7_DIR = REPO_ROOT / "scenarios" / "URRobot" / "Cell7_144" / "InnoCORE"
DEFAULT_TEMPLATE = CELL7_DIR / "Test1.urp"
DEFAULT_OUT = CELL7_DIR / "DemoZensorPlace.urp"

PROGRAM_NAME = "DemoZensorPlace"
#: The waypoint in Test1.urp every placeholder copies.
PLACEHOLDER_WAYPOINT = "Waypoint_1"
POLYSCOPE_VERSION = "5.26.4"
#: cell7's Hand-E is gripper slave 2: the Gripper nodes the operator
#: saved on the pendant in DemoZensorPlace1.urp write
#: ``gripper_slave_ids = [2]``. Not 9, which is only the URCap's default
#: argument in the preamble and what cell6's Robotq_test.urp uses.
GRIPPER_SLAVE_IDS = "[2]"
BASE_FEATURE_NAME = "Joint_0_name"

# Motion, kept slow for the first runs. Units: rad/s, rad/s^2, m/s, m/s^2.
MOVEJ_SPEED = 0.5236  # 30 deg/s
MOVEJ_ACCEL = 0.7854  # 45 deg/s^2
MOVEL_SPEED = 0.10
MOVEL_SLOW_SPEED = 0.05  # the last approach onto the object or the place
MOVEL_ACCEL = 0.5

# Gripper, in the URCap's percent scale (0 = open, 100 = closed).
GRIP_OPEN_POS = 0.0
GRIP_CLOSE_POS = 100.0
GRIP_SPEED_PCT = 50.0
GRIP_CLOSE_SPEED_PCT = 30.0
GRIP_FORCE_PCT = 30.0

DRAFT_POPUP = (
    'popup("DRAFT: teach every waypoint, insert Cam Locate, then delete'
    ' this line", title="DemoZensorPlace", warning=True, blocking=True)'
)

ROBOTIQ = {
    "strategyURCapDeveloper": "Robotiq Inc.",
    "strategyURCapName": "Robotiq_Grippers",
}

MOVE_COMMON = {
    "useActiveTCP": "true",
    "positionType": "CartesianPose",
    "optimoveEnabled": "false",
    "optiMoveSpeed": "0.3",
    "optiMoveAcceleration": "0.09",
}


def load_template(path: Path) -> tuple[ET.Element, ET.Element]:
    """Read the template program and its placeholder waypoint.

    Args:
        path: A PolyScope-saved ``.urp`` (gzip XML) from cell7.

    Returns:
        The template's root element and the waypoint to copy.

    Raises:
        SystemExit: The placeholder waypoint is not in the template.
    """
    root = ET.fromstring(gzip.decompress(path.read_bytes()))
    for waypoint in root.iter("Waypoint"):
        if waypoint.get("name") == PLACEHOLDER_WAYPOINT:
            return root, waypoint
    sys.exit(f"{path}: no waypoint named {PLACEHOLDER_WAYPOINT}")


def gripper_activate() -> ET.Element:
    """Return a Robotiq ``Gripper Activate`` node."""
    node = ET.Element(
        "Contributed",
        strategyClass="com.robotiq.urcap.gripper.GripperActivate",
        strategyProgramNodeType="Gripper Activate",
        **ROBOTIQ,
    )
    model = ET.SubElement(node, "dataModel")
    ET.SubElement(model, "data", key="ResetAndActivateKey", value="false")
    return node


def gripper(position: float, speed: float, force: float) -> ET.Element:
    """Return a blocking Robotiq ``Gripper`` move node.

    Args:
        position: Target in percent, 0 = open, 100 = closed.
        speed: Finger speed in percent.
        force: Grip force in percent.
    """
    node = ET.Element(
        "Contributed",
        strategyClass="com.robotiq.urcap.gripper.GripperNode",
        strategyProgramNodeType="Gripper",
        **ROBOTIQ,
    )
    model = ET.SubElement(node, "dataModel")
    for key, value in (
        ("position", position),
        ("force", force),
        ("speed", speed),
        ("positionInDouble", position),
        ("forceInDouble", force),
        ("speedInDouble", speed),
    ):
        ET.SubElement(model, "data", key=key, value=str(value))
    ET.SubElement(model, "data", key="slaveIds", value=GRIPPER_SLAVE_IDS)
    ET.SubElement(model, "data", key="blocking", value="true")
    ET.SubElement(model, "data", key="robotCompliant", value="false")
    return node


def comment(text: str) -> ET.Element:
    """Return a ``Comment`` node."""
    return ET.Element("Comment", comment=text)


def script_line(expression: str) -> ET.Element:
    """Return a one-line ``Script`` node.

    Args:
        expression: One URScript line, ASCII only.
    """
    node = ET.Element("Script", type="Line")
    expr = ET.SubElement(node, "expression")
    for char in expression:
        ET.SubElement(expr, "ExpressionChar", character=char)
    return node


class MoveBuilder:
    """Builds ``Move`` nodes that all use the base feature.

    PolyScope (XStream) writes the feature once, on the first Move, and
    every later sibling Move points back at it with a relative path.
    Every Move here is a child of the main program, so the path is the
    same for all of them.
    """

    def __init__(self, placeholder: ET.Element) -> None:
        """Keep the waypoint every new waypoint is copied from."""
        self._placeholder = placeholder
        self._first = True

    def move(
        self, motion: str, speed: float, accel: float, waypoint: str
    ) -> ET.Element:
        """Return a Move node holding one placeholder waypoint.

        Args:
            motion: ``"MoveJ"`` or ``"MoveL"``.
            speed: Joint speed (rad/s) for MoveJ, tool speed (m/s) for
                MoveL.
            accel: The matching acceleration.
            waypoint: Waypoint name; a repeated name is the same
                waypoint in PolyScope.
        """
        node = ET.Element(
            "Move",
            motionType=motion,
            speed=str(speed),
            acceleration=str(accel),
            **MOVE_COMMON,
        )
        if self._first:
            ET.SubElement(
                node,
                "feature",
                {
                    "class": "GeomFeatureReference",
                    "referencedName": BASE_FEATURE_NAME,
                },
            )
            self._first = False
        else:
            ET.SubElement(
                node,
                "feature",
                {
                    "class": "GeomFeatureReference",
                    "reference": "../../Move/feature",
                },
            )
        children = ET.SubElement(node, "children")
        point = copy.deepcopy(self._placeholder)
        point.set("name", waypoint)
        children.append(point)
        return node


def build(template: ET.Element, placeholder: ET.Element) -> ET.Element:
    """Assemble the DemoZensorPlace program tree.

    Args:
        template: Root of cell7's Test1.urp (for the header and the
            kinematics block).
        placeholder: The waypoint every new waypoint copies.

    Returns:
        The new ``URProgram`` root.
    """
    root = ET.Element(
        "URProgram",
        name=PROGRAM_NAME,
        installation=template.get("installation"),
        installationRelativePath=template.get("installationRelativePath"),
        directory=template.get("directory"),
        createdIn=POLYSCOPE_VERSION,
        lastSavedIn=POLYSCOPE_VERSION,
        robotSerialNumber=template.get("robotSerialNumber"),
        createdInPolyscopeProgramVersion="2",
        lastSavedInPolycopeProgramVersion="2",
        crcValue=template.get("crcValue"),
    )
    root.append(copy.deepcopy(template.find("kinematics")))
    top = ET.SubElement(root, "children")
    ET.SubElement(top, "InitVariablesNode")

    before = ET.SubElement(top, "SpecialSequence", type="BeforeStart")
    before_children = ET.SubElement(before, "children")
    before_children.append(gripper_activate())
    before_children.append(
        gripper(GRIP_OPEN_POS, GRIP_SPEED_PCT, GRIP_FORCE_PCT)
    )

    main = ET.SubElement(
        top, "MainProgram", runOnlyOnce="true", InitVariablesNode="true"
    )
    body = ET.SubElement(main, "children")
    mv = MoveBuilder(placeholder)
    nodes = [
        comment("DRAFT 2026-12-28: every waypoint is Test1 Waypoint_1"),
        script_line(DRAFT_POPUP),
        mv.move("MoveJ", MOVEJ_SPEED, MOVEJ_ACCEL, "home"),
        gripper(GRIP_OPEN_POS, GRIP_SPEED_PCT, GRIP_FORCE_PCT),
        comment("INSERT Cam Locate HERE, then move PICK into its loop"),
        comment("PICK begin: set each Move's feature to the Cam Locate"),
        mv.move("MoveJ", MOVEJ_SPEED, MOVEJ_ACCEL, "pick_ap"),
        mv.move("MoveL", MOVEL_SLOW_SPEED, MOVEL_ACCEL, "pick"),
        gripper(GRIP_CLOSE_POS, GRIP_CLOSE_SPEED_PCT, GRIP_FORCE_PCT),
        mv.move("MoveL", MOVEL_SPEED, MOVEL_ACCEL, "pick_ap"),
        comment("PICK end"),
        mv.move("MoveJ", MOVEJ_SPEED, MOVEJ_ACCEL, "place_ap"),
        mv.move("MoveL", MOVEL_SLOW_SPEED, MOVEL_ACCEL, "place"),
        gripper(GRIP_OPEN_POS, GRIP_SPEED_PCT, GRIP_FORCE_PCT),
        mv.move("MoveL", MOVEL_SPEED, MOVEL_ACCEL, "place_ap"),
        mv.move("MoveJ", MOVEJ_SPEED, MOVEJ_ACCEL, "home"),
    ]
    body.extend(nodes)
    return root


def main() -> int:
    """Write the draft; refuse to overwrite an existing file."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    if args.out.exists():
        print(f"refusing to overwrite {args.out}", file=sys.stderr)
        return 1
    template, placeholder = load_template(args.template)
    root = build(template, placeholder)
    ET.indent(root, space="  ")
    xml = ET.tostring(root, encoding="unicode").encode("utf-8")
    args.out.write_bytes(gzip.compress(xml))
    print(f"wrote {args.out} ({len(xml)} bytes of XML)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
