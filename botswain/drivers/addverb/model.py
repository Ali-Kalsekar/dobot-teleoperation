"""Fetch the Syncro's URDF and meshes from the bridge, once, into assets/addverb_syncro/ (git-ignored).

    .venv\\Scripts\\python -m botswain.drivers.addverb.model 192.168.0.12

Addverb's description has no licence that lets Botswain ship it, and it is a xacro that needs ROS to expand. The
bridge runs where both are, so it hands over the URDF the controllers really use (with the gripper and FT sensor
from Addverb's payload config) and its meshes. Here the package:// paths become local ones, and every movable
joint that is not joint 1..6 (gripper fingers) is made fixed: the kinematics see the arm, the 3D view still shows
the gripper.
"""

from __future__ import annotations

import argparse
import base64
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from botswain.drivers.addverb.link import BridgeLink
from botswain.drivers.base import DriverError

OUT = Path(__file__).resolve().parents[3] / "assets" / "addverb_syncro"
ARM = {f"joint{i}" for i in range(1, 7)}


def localize(urdf: str, meshes: dict[str, str], out: Path) -> Path:
    """Write the meshes and an arm-only-movable URDF into `out`. Returns the URDF's path."""
    (out / "meshes").mkdir(parents=True, exist_ok=True)
    names = {}
    for uri, data in meshes.items():
        name = uri.replace("\\", "/").rsplit("/", 1)[-1]
        (out / "meshes" / name).write_bytes(base64.b64decode(data))
        names[uri] = f"meshes/{name}"
    root = ET.fromstring(urdf)
    for mesh in root.iter("mesh"):
        mesh.set("filename", names.get(mesh.get("filename"), mesh.get("filename")))
    frozen = []
    for joint in root.iter("joint"):
        if joint.get("type") in ("revolute", "continuous", "prismatic") and \
                joint.get("name", "").lower().replace("_", "") not in ARM:
            joint.set("type", "fixed")
            frozen.append(joint.get("name"))
    path = out / "syncro.urdf"
    path.write_text(ET.tostring(root, encoding="unicode"), encoding="utf-8")
    if frozen:
        print(f"made fixed (not part of the arm): {', '.join(frozen)}")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch the Syncro URDF + meshes from the Botswain bridge")
    parser.add_argument("ip")
    parser.add_argument("--port", type=int, default=47000)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    link = BridgeLink(args.ip, args.port, on_state=lambda _: None)
    try:
        link.connect()
        model = link.call("model", timeout_s=30.0)
    except DriverError as e:
        print(f"failed: {e.message}. {e.hint}")
        return 1
    finally:
        link.close()
    path = localize(model["urdf"], model["meshes"], args.out)
    import yourdfpy

    joints = yourdfpy.URDF.load(str(path), load_meshes=False).actuated_joint_names
    print(f"saved {path} ({len(model['meshes'])} meshes), movable joints: {', '.join(joints)}")
    return 0 if len(joints) == 6 else 1


if __name__ == "__main__":
    sys.exit(main())
