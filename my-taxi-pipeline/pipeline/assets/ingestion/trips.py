"""@bruin
name: ingestion.trips
type: python
image: python:3.11
connection: duckdb-default

materialization:
  type: table
  strategy: append

columns:
  - name: pickup_datetime
    type: timestamp
    description: When the meter was engaged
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
    description: The time-and-distance fare calculated by the meter
  - name: payment_type
    type: integer
    description: Numeric code signifying how the passenger paid
  - name: taxi_type
    type: string
    description: Type of taxi (yellow or green)
  - name: extracted_at
    type: timestamp
    description: Timestamp when the data was extracted

@bruin"""

import os
import json
from datetime import datetime
import pandas as pd
import requests
from io import BytesIO
from dateutil.relativedelta import relativedelta


def materialize():
    start_date_str = os.environ["BRUIN_START_DATE"]
    end_date_str = os.environ["BRUIN_END_DATE"]
    bruin_vars = json.loads(os.environ.get("BRUIN_VARS", "{}"))
    taxi_types = bruin_vars.get("taxi_types", ["yellow"])

    start_date = datetime.strptime(start_date_str, "%Y-%m-%d").replace(day=1)
    end_date = datetime.strptime(end_date_str, "%Y-%m-%d").replace(day=1)

    dfs = []
    current_date = start_date
    base_url = "https://d37ci6vzurychx.cloudfront.net/trip-data"

    while current_date <= end_date:
        year_month = current_date.strftime("%Y-%m")
        for taxi_type in taxi_types:
            url = f"{base_url}/{taxi_type}_tripdata_{year_month}.parquet"
            print(f"Fetching {url}")
            response = requests.get(url, timeout=60)
            if response.status_code == 200:
                df = pd.read_parquet(BytesIO(response.content))
                if taxi_type == "yellow":
                    df = df.rename(columns={
                        "tpep_pickup_datetime": "pickup_datetime",
                        "tpep_dropoff_datetime": "dropoff_datetime",
                        "PULocationID": "pickup_location_id",
                        "DOLocationID": "dropoff_location_id",
                    })
                elif taxi_type == "green":
                    df = df.rename(columns={
                        "lpep_pickup_datetime": "pickup_datetime",
                        "lpep_dropoff_datetime": "dropoff_datetime",
                        "PULocationID": "pickup_location_id",
                        "DOLocationID": "dropoff_location_id",
                    })
                df["taxi_type"] = taxi_type
                df["extracted_at"] = datetime.utcnow()
                cols = [
                    "pickup_datetime",
                    "dropoff_datetime",
                    "pickup_location_id",
                    "dropoff_location_id",
                    "fare_amount",
                    "payment_type",
                    "taxi_type",
                    "extracted_at",
                ]
                dfs.append(df[cols])
            else:
                print(f"Skipping {url} (status {response.status_code})")
        current_date += relativedelta(months=1)

    if not dfs:
        return pd.DataFrame()

    return pd.concat(dfs, ignore_index=True)