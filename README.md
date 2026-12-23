# cartographer-dev

[Cartographer](https://github.com/cartographer-project/cartographer) 2-D (2.0.0, from conda-forge) without ROS: `carto_offline` feeds a
recorded sequence to its `MapBuilder` and writes the trajectories. It is a baseline for [slam-dev](https://github.com/waxz/slam-dev),
from which it was moved in December 2026 (earlier history is there). MIT licence; Cartographer itself is Apache 2.0.

| | |
|---|---|
| `src/carto_offline.cc` | the program; its header describes the input, the outputs and the `CARTO_*` switches |
| `config/carto.lua` | the official defaults, with switches |
| `config/freiburg.lua` | wheel odometry, no IMU (the Freiburg logs) |
| `tools/run_freiburg.py` | runs and scores the Freiburg logs |
| `tools/run_carto.py`, `tune_carto.py` | simulated sequences: run, score, tune |
| `ros/` | the older way through ROS 2 (bags, configurations, `.pbstream` tools) |

## Build and run

```
micromamba create -n carto -f environment.yml
micromamba run -n carto cmake -S . -B build -G Ninja
micromamba run -n carto cmake --build build
python tools/run_freiburg.py /path/to/freiburg --out out      # needs a slam-dev checkout next to this one, or SLAM_DEV
```

## Freiburg logs

Mean relation error (all relations used). "Before" is Cartographer's default configuration with odometry and its motion filter;
"now" is `freiburg.lua`; "with CSM" adds `CARTO_CSM=1` (online correlative scan matching). [H16] is Cartographer's own paper (Hess et
al. 2016), tuned by its authors.

| log | before | **now** | now, with CSM | [H16] |
|---|---|---|---|---|
| intel | not finished | **2.2 cm**, 0.36° | 6.4 cm, 0.33° | 2.3 cm, 0.45° |
| aces | 153 cm, 5.4° | **5.0 cm**, 0.72° | 17.2 cm, 0.48° | 3.7 cm, 0.37° |
| fr079 | 442 cm, 18.8° | 5.8 cm, 0.84° | **4.4 cm**, 0.43° | 4.5 cm, 0.54° |
| mit-killian | 4578 cm, 16.2° | 403 cm, 5.0° | **21.2 cm**, 0.42° | 4.0 cm, 0.35° |
| mit-csail | 150 cm, 4.0° | 72.9 cm, 6.6° | 193 cm, 8.2° | 3.2 cm, 0.37° |

The settings were chosen on these same logs, and no single one is best on all. mit-csail (its odometry freezes while the robot moves)
and mit-killian are still well short of the published results; the median relation error is 2-5 cm on every log, so a few bad
moments make up the mean.

## What was wrong

1. **The predicted heading was one scan late.** Without an IMU, `PoseExtrapolator::AdvanceImuTracker` turns by the angular velocity of
   the *previous* interval and stores the new one afterwards. At 2-5 scans per second these robots turn by up to 15-26°
   between scans, so the error is several degrees whenever the turn rate changes. `carto_offline` now passes
   the odometry's turn rate on as a gyro reading at the start of its interval (`CARTO_ODOM_GYRO=0`: off). aces: 153 -> 4.8 cm.
2. **The scan matcher was tied to the prediction.** With the default weights it made about 1 % of the heading correction needed.
   `occupied_space_weight = 20`, and no odometry constraints in the pose graph (`freiburg.lua`).
3. **The motion filter was off**, to get a pose for every scan. Every scan became a node and the loop search grew out of hand. The
   filter is on again; `carto_offline` derives the poses of the other scans from the nodes.
4. **Use after free at exit** (`CARTO_SKIP_FINAL=1`, used for tuning): the grids' value tables were freed while loop-closure threads
   still read them. This was the "NaN in the probability grids" and the `non_ascending_maxima_` abort. Found with AddressSanitizer.

Two faults of the input remain, both visible as impossible turns between scans:

- **mit-csail: the odometry freezes and then catches up in one step** (0° for four scans, then 85.5° in 0.21 s, while the scans turn by
  about 15° each). As a gyro reading that step is wrong, and fix 1 passes it on.
- **intel: scans out of order.** The log's stamps step back 631 times; slam-dev's `freiburg_reader.py` sorts the scans by stamp and so
  interleaves them (swings of +-50°). In file order no turn exceeds 16°. The intel numbers above are on the sorted scans.

Known limit: intel without odometry (`CARTO_ODOM=0`) still aborts. The pose runs away on the log's bursts of stamps, and the map grows to
51200 x 51200 cells, which overflows `int` in Cartographer's `grid_2d.cc`. `CARTO_MIN_DT=0.05` avoids the abort, not the
bad result.

## Sanitizers

The conda library is not instrumented, so an ASan build of `carto_offline` alone does not see reads inside it. Build Cartographer
2.0.0 from source with conda-forge's patches (cartographer-feedstock) and
`-fsanitize=address,undefined -fno-sanitize=null,nonnull-attribute,returns-nonnull-attribute,vptr -DNDEBUG_SANITIZER -DABSL_LEGACY_THREAD_ANNOTATIONS=1`;
`NDEBUG_SANITIZER` keeps Abseil's hash tables compatible with the installed library. mit-csail runs clean, loop closure and final
optimisation included. Threads were not checked with ThreadSanitizer.
