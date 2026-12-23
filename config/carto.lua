-- Cartographer 2D for carto_offline: the official defaults, with environment switches. CARTO_NOFILTER=1 turns the motion
-- filter off (every scan a node). That was the default until December 2026, to get a pose for every scan; carto_offline
-- now writes those itself, and without the filter the loop search grows out of hand.
include "map_builder.lua"
include "trajectory_builder.lua"

MAP_BUILDER.use_trajectory_builder_2d = true
TRAJECTORY_BUILDER_2D.use_imu_data = (os.getenv("CARTO_IMU") ~= "0")
if os.getenv("CARTO_NOLOOP") == "1" then POSE_GRAPH.optimize_every_n_nodes = 0 end
if (os.getenv("CARTO_NOFILTER") or "0") == "1" then
  TRAJECTORY_BUILDER_2D.motion_filter.max_distance_meters = 0.
  TRAJECTORY_BUILDER_2D.motion_filter.max_angle_radians = 0.
  TRAJECTORY_BUILDER_2D.motion_filter.max_time_seconds = 0.
end
if os.getenv("CARTO_CSM") == "1" then TRAJECTORY_BUILDER_2D.use_online_correlative_scan_matching = true end
if PRESET then PRESET() end  -- a configuration built on this one (freiburg.lua)
for stmt in string.gmatch(os.getenv("CARTO_SET") or "", "[^;]+") do
  assert(load(stmt))()
end
return {
  map_builder = MAP_BUILDER,
  trajectory_builder = TRAJECTORY_BUILDER,
  use_odometry = (os.getenv("CARTO_ODOM") or "1") == "1",
}
