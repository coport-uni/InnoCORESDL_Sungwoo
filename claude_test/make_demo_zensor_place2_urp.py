"""Derive DemoZensorPlace2.urp from the operator's DemoZensorPlace1.urp.

THIS SCRIPT DOES NOT TOUCH THE ROBOT. It reads the backed-up
``scenarios/URRobot/Cell7_144/InnoCORE/DemoZensorPlace1.urp`` (taught on
cell7's pendant on 2026-12-28) and writes ``DemoZensorPlace2.urp`` next
to it. DemoZensorPlace1 itself is never changed.

The edits are plain text substitutions on the PolyScope XML, each of
which must match exactly once, so every byte the edits do not name -
the taught joint angles, the kinematics blocks and the Cam Locate
object model - is copied unchanged.

Edits (the review of DemoZensorPlace1, 2026-12-28):

1. "If no object found": a non-blocking popup, then ``halt``. The
   original only held a comment, so the program went on to place
   nothing.
2. A comment where the grip check goes. The ``If`` node itself is left
   to the pendant: no PolyScope-saved ``If`` node exists in the repo to
   copy the format from.
3. ``ZensorZigH`` moves into the Cam Locate loop, before and after
   ``ZensorZig``, in the Cam Locate feature. Approach and retreat are
   then straight down and up over the object that was found, instead of
   to a fixed base pose that drags the part sideways when it sits
   elsewhere. ``ZensorZigH`` was taught straight above ``ZensorZig``
   (same x, y to 1e-10 m), so it is given ``ZensorZig``'s feature pose.
4. A slow MoveJ ``SnapshotPos`` before Cam Locate, at the snapshot
   joints the node itself jumps to with a bare ``movej`` (URScript
   default speed).
5. ``OAAT`` true: the loop becomes an ``if``, one object per pass, as
   in cell6's Robotq_test.urp, so the arm never goes for a second
   object while holding the first.
6. The first move to ``HomePosition`` becomes a MoveJ.
7. ``Gripper Activate`` moves to BeforeStart with reset off, so a
   restart does not reset a gripper that may be holding a part.

Usage:
    python claude_test/make_demo_zensor_place2_urp.py
"""

import argparse
import gzip
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CELL7_DIR = REPO_ROOT / "scenarios" / "URRobot" / "Cell7_144" / "InnoCORE"
DEFAULT_SOURCE = CELL7_DIR / "DemoZensorPlace1.urp"
DEFAULT_OUT = CELL7_DIR / "DemoZensorPlace2.urp"

SOURCE_NAME = "DemoZensorPlace1"
PROGRAM_NAME = "DemoZensorPlace2"

#: The joints the Cam Locate node moves to before its capture, read
#: from the ``movej`` in DemoZensorPlace1.script (node 7).
SNAPSHOT_JOINTS = (
    "-1.2915199438678187, -0.9318381112864991, -2.235252857208252, "
    "-1.0618330997279664, 1.4348647594451904, 0.2449427992105484"
)
#: PolyScope's MoveJ defaults (60 deg/s, 80 deg/s^2). They are only
#: used if OptiMove is switched off: the moves keep the operator's
#: OptiMove speed and acceleration.
MOVEJ_SPEED = "1.0471975511965976"
MOVEJ_ACCEL = "1.3962634015954636"

#: cell7's Hand-E answers on gripper socket "2" (LearnedPatterns #64).
NOT_FOUND_POPUP = (
    'popup("Zensor not found - program halted", title="DemoZensorPlace2",'
    " error=True, blocking=False)"
)
GRIP_CHECK_NOTE = (
    "PENDANT: add If not rq_is_object_detected(&quot;2&quot;)"
    " -&gt; Popup + Halt"
)

INDENT_LOOP_EXTRA = " " * 8  # base-level waypoint -> inside the loop Move


def replace_once(text: str, old: str, new: str) -> str:
    """Replace ``old`` with ``new``, insisting it occurs exactly once.

    Raises:
        SystemExit: ``old`` occurs zero or several times.
    """
    count = text.count(old)
    if count != 1:
        sys.exit(f"expected 1 match, found {count}: {old[:70]!r}")
    return text.replace(old, new)


def block(text: str, start: str, end: str) -> str:
    """Return the unique substring from ``start`` through ``end``.

    The block begins at the line holding ``start`` and ends with the
    first ``end`` after it, newline included.
    """
    if text.count(start) != 1:
        sys.exit(f"expected 1 match, found {text.count(start)}: {start!r}")
    begin = text.rindex("\n", 0, text.index(start)) + 1
    stop = text.index(end, begin) + len(end)
    return text[begin:stop]


def script_line(expression: str, indent: str) -> str:
    """Return a one-line Script node, one ExpressionChar per character."""
    chars = "".join(
        f'{indent}    <ExpressionChar character="{escape(c)}"/>\n'
        for c in expression
    )
    return (
        f'{indent}<Script type="Line">\n'
        f"{indent}  <expression>\n{chars}{indent}  </expression>\n"
        f"{indent}</Script>\n"
    )


def escape(char: str) -> str:
    """Escape one character for an XML attribute value."""
    return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}.get(
        char, char
    )


def reindent(text: str, extra: str) -> str:
    """Prefix every line of ``text`` with ``extra``."""
    return "".join(extra + line for line in text.splitlines(keepends=True))


def derive(xml: str) -> str:
    """Apply the seven edits to DemoZensorPlace1's XML."""
    xml = replace_once(xml, f'name="{SOURCE_NAME}"', f'name="{PROGRAM_NAME}"')

    # 7. Gripper Activate -> BeforeStart, reset off.
    activate = block(
        xml,
        'strategyClass="com.robotiq.urcap.gripper.GripperActivate"',
        "</Contributed>\n",
    )
    xml = replace_once(xml, activate, "")
    activate = replace_once(
        activate,
        '<data key="ResetAndActivateKey" value="true"/>',
        '<data key="ResetAndActivateKey" value="false"/>',
    )
    before_start = (
        '    <SpecialSequence type="BeforeStart">\n'
        "      <children>\n"
        f"{reindent(activate, '    ')}"
        "      </children>\n"
        "    </SpecialSequence>\n"
    )
    xml = replace_once(
        xml, "    <MainProgram ", before_start + "    <MainProgram "
    )

    # 6. First move -> MoveJ (it is the Move that owns the base feature).
    first_move_tag = re.search(
        r'<Move motionType="MoveL" speed="[^"]*" acceleration="[^"]*"'
        r'(?P<rest>[^>]*)>\n\s*<feature class="GeomFeatureReference"'
        r' referencedName="Joint_0_name"/>',
        xml,
    )
    if first_move_tag is None:
        sys.exit("first Move with the base feature not found")
    old_tag = first_move_tag.group(0)
    new_tag = old_tag.replace(
        old_tag[: old_tag.index(first_move_tag.group("rest"))],
        f'<Move motionType="MoveJ" speed="{MOVEJ_SPEED}"'
        f' acceleration="{MOVEJ_ACCEL}"',
    )
    xml = replace_once(xml, old_tag, new_tag)

    # 4. SnapshotPos MoveJ before Cam Locate, a copy of the home Move.
    home_move = block(xml, new_tag.split("\n")[0], "        </Move>\n")
    snapshot_move = home_move.replace(
        'referencedName="Joint_0_name"', 'reference="../../Move/feature"'
    )
    snapshot_move = replace_once(
        snapshot_move, 'name="HomePosition"', 'name="SnapshotPos"'
    )
    snapshot_move = re.sub(
        r'<JointAngles angles="[^"]*"/>',
        f'<JointAngles angles="{SNAPSHOT_JOINTS}"/>',
        snapshot_move,
        count=1,
    )
    cam_locate = (
        '        <Contributed strategyClass="com.robotiq.'
        'Robotiq_Wrist_Camera.Camera Locate"'
    )
    xml = replace_once(xml, cam_locate, snapshot_move + cam_locate)

    # 5. One object per pass.
    xml = replace_once(
        xml,
        '<data key="OAAT" value="false"/>',
        '<data key="OAAT" value="true"/>',
    )

    # 3. ZensorZigH into the loop, in ZensorZig's feature.
    zig_h = block(
        xml, '<Waypoint type="Fixed" name="ZensorZigH"', "</Waypoint>\n"
    )
    xml = replace_once(xml, zig_h, "")
    zig = block(xml, '<Waypoint type="Fixed" name="ZensorZig"', "</Waypoint>\n")
    feature_pose = re.search(r'<BaseToFeature pose="[^"]*"/>', zig).group(0)
    zig_h_rel = reindent(
        re.sub(r'<BaseToFeature pose="[^"]*"/>', feature_pose, zig_h),
        INDENT_LOOP_EXTRA,
    )
    xml = replace_once(xml, zig, zig_h_rel + zig)

    # 2. + 3. After the grip: the check marker, then the retreat.
    loop_end = (
        "                    </Contributed>\n"
        "                  </children>\n"
        "                </Move>\n"
        "              </children>\n"
        "            </Contributed>\n"
    )
    grip_note = f'                    <Comment comment="{GRIP_CHECK_NOTE}"/>\n'
    xml = replace_once(
        xml,
        loop_end,
        loop_end.replace(
            "                    </Contributed>\n",
            "                    </Contributed>\n" + grip_note + zig_h_rel,
            1,
        ),
    )

    # 1. Not found: popup, then halt.
    not_found = '                <Comment comment="Cannot found Zensor"/>\n'
    xml = replace_once(
        xml,
        not_found,
        not_found
        + script_line(NOT_FOUND_POPUP, " " * 16)
        + script_line("halt", " " * 16),
    )
    return xml


def check(xml: str, source: str) -> None:
    """Parse the result and assert the structure the edits promise.

    Raises:
        SystemExit: A check failed.
    """
    root = ET.fromstring(xml)
    src = ET.fromstring(source)

    def model(r: ET.Element) -> str:
        return next(
            d.get("value") for d in r.iter("data") if d.get("key") == "model"
        )

    problems = []
    if model(root) != model(src):
        problems.append("Cam Locate model changed")
    loop = next(
        c
        for c in root.iter("Contributed")
        if c.get("strategyProgramNodeType") == "Cam Locate Loop"
    )
    names = [w.get("name") for w in loop.iter("Waypoint")]
    if names != ["ZensorZigH", "ZensorZig", "ZensorZigH"]:
        problems.append(f"loop waypoints {names}")
    poses = {w.find("BaseToFeature").get("pose") for w in loop.iter("Waypoint")}
    if len(poses) != 1:
        problems.append("loop waypoints use different feature poses")
    outside = [
        w.get("name")
        for w in root.find("children/MainProgram/children").iter("Waypoint")
        if w not in set(loop.iter("Waypoint"))
    ]
    if "ZensorZigH" in outside:
        problems.append("ZensorZigH still outside the loop")
    if outside[:2] != ["HomePosition", "SnapshotPos"]:
        problems.append(f"outside waypoints start {outside[:2]}")
    before = root.find("children/SpecialSequence[@type='BeforeStart']")
    if before is None or before.find(".//Contributed") is None:
        problems.append("BeforeStart has no Gripper Activate")
    if problems:
        sys.exit("; ".join(problems))
    print("checks passed; outside waypoints:", outside)


def main() -> int:
    """Write DemoZensorPlace2.urp; refuse to overwrite."""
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
