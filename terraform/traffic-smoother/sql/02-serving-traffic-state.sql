-- Latest enriched row per segment. The primary key produces an upsert topic.
CREATE TABLE IF NOT EXISTS traffic_segment_state (
  segment_id STRING COMMENT 'Stable road-segment identifier',
  segment_name STRING COMMENT 'Readable monitored location',
  corridor STRING COMMENT 'Road corridor containing the segment',
  map_x INT COMMENT 'Schematic map horizontal coordinate',
  map_y INT COMMENT 'Schematic map vertical coordinate',
  speed_kmph DOUBLE COMMENT 'Latest average speed in kilometers per hour',
  flow_vehicles_hour INT COMMENT 'Latest estimated traffic flow per hour',
  queue_m INT COMMENT 'Latest estimated queue length in meters',
  congestion_level STRING COMMENT 'Flink-derived clear, moving, heavy, or severe label',
  event_time_ms BIGINT COMMENT 'Observation time as Unix epoch milliseconds',
  PRIMARY KEY (segment_id) NOT ENFORCED
)
DISTRIBUTED BY (segment_id) INTO 1 BUCKETS
WITH (
  'changelog.mode' = 'upsert',
  'connector' = 'confluent',
  'value.format' = 'avro-registry'
);
