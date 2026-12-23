"""Cartographer on the Freiburg benchmark logs, scored on their relations.

    python3 tools/run_freiburg.py DATA_DIR [intel aces ...] [--config freiburg.lua] [--out DIR] [--jobs 2]

DATA_DIR/<log>/data.npz comes from slam-dev's scripts/freiburg_reader.py, DATA_DIR/raw/<log>.relations from the benchmark.
CARTO_* variables are passed on (src/carto_offline.cc, config/carto.lua). Errors are means over all relations, as
published. The odometry goes through slam-dev's odometry module (cpp_frontend/build/odom_tool): interpolated at the scan stamp
plus the log's time offset, freezes and jumps flagged; --raw-odom: the pose written with each scan instead.
"""

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run_carto import BIN, ROOT, SLAM_DEV, export

sys.path.insert(0, str(SLAM_DEV / "scripts"))
import eval_relations  # noqa: E402

LOGS = ["intel", "aces", "mit-killian", "mit-csail", "fr079"]


ODOM_TOOL = SLAM_DEV / "cpp_frontend" / "build" / "odom_tool"
# s, odometry stamp - scan stamp, as slam-dev's ct_frontend estimates it online from the scans ("odom_stream_tau")
TAU = {"intel": -0.130, "aces": -0.090, "mit-killian": -0.015, "fr079": -0.130, "mit-csail": 0.0}


def run(data, log, config, out, raw_odom=False):
    pre = out / log
    env = {"CARTO_IMU": "0", "CARTO_ODOM": "1", **os.environ}
    if not raw_odom:
        scans = data / log / "scans_odom_imu_bt.bin"  # run_cpp.export of slam-dev
        subprocess.run([str(ODOM_TOOL), str(scans), "--tau", str(TAU.get(log, 0.0)), "--out", f"{pre}.odom"], check=True,
                       capture_output=True)
        env["CARTO_ODOM_FILE"] = f"{pre}.odom"
    t = time.time()
    r = subprocess.run(["micromamba", "run", "-n", "carto", str(BIN), str(export(data / log, "odom_imu")), str(pre),
                        str(ROOT / "config"), config], capture_output=True, text=True, env=env)
    (out / f"{log}.log").write_text(r.stdout + r.stderr)
    if r.returncode:
        return f"{log:12s} failed ({r.returncode}): see {out / (log + '.log')}"
    line = f"{log:12s}"
    for part in ("local", "global"):
        s = eval_relations.score(eval_relations.relations_file(data / log, data / "raw" / f"{log}.relations"), Path(f"{pre}_{part}.tum"))
        line += f" | {part} {summary(s)}"
    return line + f" | {time.time() - t:.0f} s"


def summary(s):
    return "%7.1f cm %6.2f deg" % (100 * s["trans_m_mean_std"][0], s["rot_deg_mean_std"][0]) + (
        "" if s["used"] == s["relations"] else f" ({s['used']}/{s['relations']} relations)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data", type=Path)
    ap.add_argument("logs", nargs="*")
    ap.add_argument("--config", default="freiburg.lua")
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--raw-odom", action="store_true", help="the odometry pose written with each scan, unchecked")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        for line in ex.map(lambda log: run(a.data, log, a.config, a.out, a.raw_odom), a.logs or LOGS):
            print(line, flush=True)


if __name__ == "__main__":
    main()
