# PySpark Analytics Skill
- All data processing must be done using `pyspark.sql`. 
- Input: `.csv` files representing historical driver logs (Timestamp, DriverID, Zone, Lat, Lng, Status, DelayTime).
- Output required: Zone overload detection metrics, route efficiency scores, and driver utilization %.
- Always write a unit test for Spark transformations using a small mocked DataFrame before integrating.