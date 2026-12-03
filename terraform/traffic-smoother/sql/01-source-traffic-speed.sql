-- Synthetic or connected road-segment observations written by traffic_datagen.py.
CREATE TABLE IF NOT EXISTS traffic_speed_observations (
  segment_id STRING COMMENT 'Stable road-segment identifier',
  segment_name STRING COMMENT 'Readable monitored location',
  corridor STRING COMMENT 'Road corridor containing the segment',
  map_x INT COMMENT 'Schematic map horizontal coordinate',
  map_y INT COMMENT 'Schematic map vertical coordinate',
  speed_kmph DOUBLE COMMENT 'Observed average speed in kilometers per hour',
  flow_vehicles_hour INT COMMENT 'Estimated traffic flow in vehicles per hour',
  queue_m INT COMMENT 'Estimated queue length in meters',
  event_time_ms BIGINT COMMENT 'Observation time as Unix epoch milliseconds'
)
DISTRIBUTED INTO 1 BUCKETS
WITH (
  'changelog.mode' = 'append',
  'connector' = 'confluent',
  'kafka.cleanup-policy' = 'delete',
  'scan.bounded.mode' = 'unbounded',
  'scan.startup.mode' = 'earliest-offset',
  'value.format' = 'avro-registry'
);
