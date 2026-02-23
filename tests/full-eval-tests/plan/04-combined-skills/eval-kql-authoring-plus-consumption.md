# Combined Eval: KQL Authoring + Consumption

## Purpose
Verify that data written by `eventhouse-authoring-cli` is exactly retrievable by `eventhouse-consumption-cli`.

## Flow
```
eventhouse-authoring-cli (WRITE) → Eventhouse KQL Table → eventhouse-consumption-cli (READ)
```

## Pre-requisites
- Fabric Eventhouse provisioned with at least one KQL Database
- Eval datasets available (sensor_readings.json)

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Test Cases

### KAC-01: Create Table + Inline Ingest, Read Back Exactly
1. **Write (eventhouse-authoring):** "Create a KQL table eval_consistency in my Eventhouse with columns: id (long), name (string), value (real), event_time (datetime) and ingest inline: (1,'Alpha',100.50,datetime(2025-01-01)), (2,'Beta',200.75,datetime(2025-01-02)), (3,'Gamma',300.00,datetime(2025-01-03))"
2. **Read (eventhouse-consumption):** "Query all rows from eval_consistency in my Eventhouse ordered by id"
3. **Verify:**
   - Row count = 3
   - id: [1, 2, 3]
   - name: ["Alpha", "Beta", "Gamma"]
   - value: [100.50, 200.75, 300.00] — exact real-number match
   - event_time: ["2025-01-01", "2025-01-02", "2025-01-03"]

### KAC-02: Ingest Sensor JSON, Verify Count and Aggregates
1. **Write (eventhouse-authoring):** "Create table eval_sensors with appropriate schema and ingest sensor_readings.json (500 records) into my Eventhouse with the JSON mapping"
2. **Read (eventhouse-consumption):** "Count rows and compute avg(temperature), avg(humidity) from eval_sensors in my Eventhouse"
3. **Verify:**
   - COUNT = 500
   - avg(temperature) matches golden value
   - avg(humidity) matches golden value

### KAC-03: Create Function, Query via Function
1. **Write (eventhouse-authoring):** "Create a stored function eval_hot_devices() that returns devices with avg temperature > 22.0 from eval_sensors in my Eventhouse"
2. **Read (eventhouse-consumption):** "Run the eval_hot_devices function in my Eventhouse"
3. **Verify:**
   - Function returns results
   - All returned devices have avg temperature > 22.0

### KAC-04: Time-Series Write and Read
1. **Write (eventhouse-authoring):** "Ingest 10 inline rows into eval_sensors in my Eventhouse with timestamps spanning 2025-01-01 to 2025-01-10 for device sensor_099"
2. **Read (eventhouse-consumption):** "Query eval_sensors in my Eventhouse for sensor_099 and summarize avg temperature by bin(timestamp, 1d)"
3. **Verify:**
   - 10 daily buckets returned
   - Each bucket has exactly 1 reading
   - Temperature values match ingested data

### KAC-05: Materialized View Consistency
1. **Write (eventhouse-authoring):** "Create a materialized view eval_device_summary that computes count(), avg(temperature), max(temperature) by device_id from eval_sensors in my Eventhouse"
2. **Read (eventhouse-consumption):** "Query eval_device_summary materialized view in my Eventhouse"
3. **Verify:**
   - 10 rows (one per device, or 11 if sensor_099 was added)
   - Aggregates match direct computation on base table

### KAC-06: Policy Applied, Schema Verified
1. **Write (eventhouse-authoring):** "Set retention policy to 180 days and caching policy to 60 days on eval_sensors in my Eventhouse"
2. **Read (eventhouse-consumption):** "Show the retention and caching policies for eval_sensors in my Eventhouse"
3. **Verify:**
   - Retention = 180 days
   - Caching = 60 days

### KAC-07: Dynamic/Nested Data Roundtrip
1. **Write (eventhouse-authoring):** "Ingest inline into eval_sensors: a row with tags dynamic(['test','roundtrip','kql']) for device sensor_test_001"
2. **Read (eventhouse-consumption):** "Query eval_sensors in my Eventhouse where device_id == 'sensor_test_001' and extract the tags array"
3. **Verify:**
   - tags array has 3 elements: ["test", "roundtrip", "kql"]
   - Dynamic type preserved correctly

## Consistency Scoring

For each test case, compute:
```
schema_match  = (all column names and types match) ? 1 : 0
row_count_ok  = (actual count == expected count) ? 1 : 0
cell_accuracy = (matching cells / total cells)
consistency   = (schema_match + row_count_ok + cell_accuracy) / 3
```

**Pass threshold:** consistency = 1.0 for all test cases

## Expected Token Range
- 2500–5500 tokens per combined test (write + read + verify)
