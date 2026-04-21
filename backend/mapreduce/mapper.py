#!/usr/bin/env python
"""Hadoop Streaming Mapper for delivery logs.

Input:  CSV lines from /logistics/raw/delivery_logs_YYYYMMDD.csv
Format: Timestamp,DriverID,Zone,Lat,Lng,Status,DelayTime

Validation rules:
- Drop rows with empty/null DriverID
- Drop rows with invalid coordinates (outside Delhi-NCR bounding box)
- Drop rows with negative DelayTime
- Skip the CSV header row

Output: Zone\tDriverID,Lat,Lng,Status,DelayTime,Timestamp

Compatible with Python 2.7+ and Python 3.x.
"""
from __future__ import print_function
import sys

# India bounding box (covers all 10 supported cities)
LAT_MIN, LAT_MAX = 8.0, 37.0
LNG_MIN, LNG_MAX = 68.0, 98.0


def is_valid_coord(lat_str, lng_str):
    try:
        lat = float(lat_str)
        lng = float(lng_str)
        return LAT_MIN <= lat <= LAT_MAX and LNG_MIN <= lng <= LNG_MAX
    except (ValueError, TypeError):
        return False


for line in sys.stdin:
    line = line.strip()
    if not line:
        continue

    # Skip CSV header
    if line.startswith("Timestamp,") or line.startswith("timestamp,"):
        continue

    parts = line.split(",")
    if len(parts) != 7:
        sys.stderr.write("reporter:counter:Validation,MalformedRows,1\n")
        continue

    timestamp, driver_id, zone, lat, lng, status, delay_time = parts

    # Validate DriverID
    if not driver_id or driver_id.lower() == "null" or driver_id.strip() == "":
        sys.stderr.write("reporter:counter:Validation,NullDriverID,1\n")
        continue

    # Validate coordinates
    if not is_valid_coord(lat, lng):
        sys.stderr.write("reporter:counter:Validation,InvalidCoords,1\n")
        continue

    # Validate DelayTime
    try:
        dt = int(delay_time)
        if dt < 0:
            sys.stderr.write("reporter:counter:Validation,NegativeDelay,1\n")
            continue
    except ValueError:
        sys.stderr.write("reporter:counter:Validation,InvalidDelay,1\n")
        continue

    # Emit: Zone as key, rest as value
    print("%s\t%s,%s,%s,%s,%s,%s" % (zone, driver_id, lat, lng, status, delay_time, timestamp))
