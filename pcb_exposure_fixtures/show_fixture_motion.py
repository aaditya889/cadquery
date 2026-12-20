"""Shows a fixture's moving parts moving: starts OCP CAD Viewer in the browser (if it is not running already), then has
the fixture's script build, check and send its parts with their motion. Use the play button and the slider at the
bottom right of the viewer; drag with the mouse to turn the view.

The viewer keeps running after this ends, so the page stays live; it stops when you log out (or: pkill -f ocp_vscode).
Run:  python3 show_fixture_motion.py sliding_microscope_holder     (or sliding_drill_template)
"""
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 3939
MOVING_FIXTURES = ("sliding_microscope_holder", "sliding_drill_template")


def viewer_running() -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in MOVING_FIXTURES:
        raise SystemExit(f"usage: python3 show_fixture_motion.py {{{','.join(MOVING_FIXTURES)}}}")
    if not viewer_running():
        subprocess.Popen([sys.executable, "-m", "ocp_vscode", "--port", str(PORT)], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(40):
            if viewer_running():
                break
            time.sleep(0.25)
        else:
            raise SystemExit("OCP CAD Viewer did not start")
        subprocess.run(["xdg-open", f"http://localhost:{PORT}/viewer"], check=False)
        time.sleep(4)                                     # the page must be open before the parts are sent
    print(f"viewer: http://localhost:{PORT}/viewer", flush=True)
    os.chdir(HERE)                                        # become the fixture's script (not a child of this one),
    os.execv(sys.executable, [sys.executable, f"{sys.argv[1]}.py", "--show"])   # so stopping it really stops it
