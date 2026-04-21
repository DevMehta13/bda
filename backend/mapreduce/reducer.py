#!/usr/bin/env python
"""Hadoop Streaming Reducer for delivery logs.

Input:  Zone\tDriverID,Lat,Lng,Status,DelayTime,Timestamp  (sorted by Zone)

Aggregates per zone:
- Total deliveries count
- Sum of delay time
- Flags anomalous records (DelayTime > 60 min) to stderr

Output: Zone,DriverID,Lat,Lng,Status,DelayTime,Timestamp  (cleaned CSV)
        Also prints zone summary lines to stderr prefixed with #SUMMARY

Compatible with Python 2.7+ and Python 3.x.
"""
from __future__ import print_function
import sys

current_zone = None
zone_count = 0
zone_delay_sum = 0
anomaly_count = 0

# Print cleaned CSV header
print("Zone,DriverID,Lat,Lng,Status,DelayTime,Timestamp")

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue

    try:
        zone, value = line.split("\t", 1)
    except ValueError:
        continue

    parts = value.split(",")
    if len(parts) != 6:
        continue

    driver_id, lat, lng, status, delay_time, timestamp = parts

    try:
        dt = int(delay_time)
    except ValueError:
        continue

    # Zone boundary - emit summary for previous zone
    if current_zone is not None and zone != current_zone:
        sys.stderr.write(
            "#SUMMARY|%s|count=%d|total_delay=%d|anomalies=%d\n" % (current_zone, zone_count, zone_delay_sum, anomaly_count)
        )
        zone_count = 0
        zone_delay_sum = 0
        anomaly_count = 0

    current_zone = zone
    zone_count += 1
    zone_delay_sum += dt

    # Flag anomalies
    if dt > 60:
        anomaly_count += 1
        sys.stderr.write("reporter:counter:Anomalies,DelayOver60Min,1\n")

    # Emit cleaned record
    print("%s,%s,%s,%s,%s,%s,%s" % (zone, driver_id, lat, lng, status, delay_time, timestamp))

# Final zone summary
if current_zone is not None:
    sys.stderr.write(
        "#SUMMARY|%s|count=%d|total_delay=%d|anomalies=%d\n" % (current_zone, zone_count, zone_delay_sum, anomaly_count)
    )
