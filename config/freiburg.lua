-- Robots with wheel odometry and no IMU, scans at 2-10 Hz with 1 or 0.5 deg beams (the Freiburg benchmark logs).
-- Cartographer's defaults trust the predicted heading as if a gyro gave it; here it comes from the wheels.
PRESET = function()
  -- by default the scan match makes about 1 % of the heading correction these logs need
  TRAJECTORY_BUILDER_2D.ceres_scan_matcher.occupied_space_weight = 20.
  -- the scan matches already used the odometry; as a constraint of its own it only brings its errors back
  POSE_GRAPH.optimization_problem.odometry_translation_weight = 0.
  POSE_GRAPH.optimization_problem.odometry_rotation_weight = 0.
end
return include "carto.lua"
