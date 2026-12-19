/* @bruin
name: reports.trips_report
type: duckdb.sql

depends:
  - staging.trips

materialization:
  type: table
  strategy: time_interval
  incremental_key: trip_date
  time_granularity: date

columns:
  - name: trip_date
    type: date
    description: Date of the trip pickup
    primary_key: true
  - name: taxi_type
    type: string
    description: Type of taxi (yellow or green)
    primary_key: true
  - name: payment_type_name
    type: string
    description: Payment method name
    primary_key: true
  - name: trip_count
    type: integer
    description: Total number of trips
    checks:
      - name: positive
  - name: total_fare_amount
    type: double
    description: Sum of fare amounts

@bruin */

SELECT
    CAST(pickup_datetime AS DATE) AS trip_date,
    taxi_type,
    COALESCE(payment_type_name, 'Unknown') AS payment_type_name,
    COUNT(*) AS trip_count,
    SUM(fare_amount) AS total_fare_amount
FROM staging.trips
WHERE pickup_datetime >= '{{ start_datetime }}'
  AND pickup_datetime < '{{ end_datetime }}'
GROUP BY 1, 2, 3