-- Flink classifies each observation and keeps the latest value for each segment.
INSERT INTO traffic_segment_state
SELECT
  segment_id,
  segment_name,
  corridor,
  map_x,
  map_y,
  speed_kmph,
  flow_vehicles_hour,
  queue_m,
  CASE
    WHEN speed_kmph < 12 THEN 'severe'
    WHEN speed_kmph < 22 THEN 'heavy'
    WHEN speed_kmph < 35 THEN 'moving'
    ELSE 'clear'
  END,
  event_time_ms
FROM traffic_speed_observations;
