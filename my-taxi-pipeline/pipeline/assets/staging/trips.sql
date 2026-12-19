/* @bruin
name: staging.trips
type: duckdb.sql

depends:
  - ingestion.trips
  - ingestion.payment_lookup

materialization:
  type: table
  strategy: time_interval
  incremental_key: pickup_datetime
  time_granularity: timestamp

columns:
  - name: pickup_datetime
    type: timestamp
    description: When the meter was engaged
    checks:
      - name: not_null
  - name: dropoff_datetime
    type: timestamp
    description: When the meter was disengaged
  - name: pickup_location_id
    type: integer
    description: TLC Taxi Zone ID where the trip began
  - name: dropoff_location_id
    type: integer
    description: TLC Taxi Zone ID where the trip ended
  - name: fare_amount
    type: double
    description: Time-and-distance fare calculated by the meter
    checks:
      - name: non_negative
  - name: payment_type_name
    type: string
    description: Human-readable payment method name
  - name: taxi_type
    type: string
    description: Type of taxi (yellow or green)

@bruin */

SELECT
    t.pickup_datetime,
    t.dropoff_datetime,
    t.pickup_location_id,
    t.dropoff_location_id,
    t.fare_amount,
    p.payment_type_name,
    t.taxi_type
FROM ingestion.trips t
LEFT JOIN ingestion.payment_lookup p
    ON t.payment_type = p.payment_type_id
WHERE t.pickup_datetime >= '{{ start_datetime }}'
  AND t.pickup_datetime < '{{ end_datetime }}'
  AND t.fare_amount >= 0
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY t.pickup_datetime, t.dropoff_datetime, t.pickup_location_id, t.dropoff_location_id, t.fare_amount
    ORDER BY t.extracted_at DESC
) = 1