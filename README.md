# Meshtastic Comprehensive Data Logger

A Python-based logging tool that captures and records all data from Meshtastic mesh networks to CSV and JSONL formats for analysis and monitoring.

## Features

- **Comprehensive Data Capture**: Logs all packet types including messages, telemetry, position, node information, and more
- **Dual Output Formats**:
  - **CSV**: Structured, spreadsheet-friendly format with 50+ columns
  - **JSONL**: Raw packet data for deep analysis and debugging
- **Automatic Node Database**: Maps node IDs to human-readable names
- **Rich Telemetry Logging**:
  - Device metrics (battery %, voltage, channel utilization, airtime)
  - Environmental sensors (temperature, humidity, pressure, air quality)
  - Position data (GPS coordinates, altitude)
  - Signal quality (RSSI, SNR, hop counts)
  - Power metrics (current, multi-channel voltage)
  - Weather data (wind speed, direction, gusts)
- **Real-time Console Output**: Live packet reception logs
- **Growing Log Files**: Appends to existing logs without data loss

## Requirements

- Python 3.7+
- Meshtastic device connected via Serial or BLE
- Required Python packages:
  ```bash
  pip install meshtastic pypubsub protobuf
  ```

## Installation

1. Clone this repository:
   ```bash
   git clone https://github.com/yourusername/meshtastic-logger.git
   cd meshtastic-logger
   ```

2. Set up the environment (choose one method):

   **Using Make with virtual environment (recommended):**
   ```bash
   make setup
   ```
   This creates a virtual environment and installs all dependencies.

   **Manual setup with virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

   **System-wide installation (not recommended):**
   ```bash
   pip install -r requirements.txt
   ```

3. Connect your Meshtastic device via USB or Bluetooth

## Usage

### Quick Start

**Using Make (recommended):**
```bash
make run
```
The Makefile automatically detects and uses the virtual environment if it exists.

**Manual activation and run:**
```bash
source venv/bin/activate  # Activate the virtual environment
python log_meshtastic.py
```

**Or run directly (without activating venv):**
```bash
python log_meshtastic.py
```

### Available Make Commands

Run `make help` or just `make` to see all available commands:

**Setup:**
- `make setup` - Create venv and install all dependencies (recommended)
- `make venv` - Create Python virtual environment only
- `make install` - Install required dependencies
- `make install-dev` - Install development dependencies (lint, format tools)

**Running:**
- `make run` - Start the Meshtastic logger

**Data Management:**
- `make archive` - Archive current data files with timestamp
- `make view-csv` - View last 10 CSV entries
- `make view-jsonl` - View last JSONL entry
- `make check-device` - Check for connected Meshtastic devices

**Cleaning:**
- `make clean` - Remove data files and Python cache
- `make clean-data` - Remove only data files (CSV, JSONL)
- `make clean-venv` - Remove virtual environment
- `make clean-all` - Complete cleanup (data + cache + venv)

**Development:**
- `make lint` - Run code quality checks
- `make format` - Format code with black
- `make check` - Run all checks (lint + format)

### Configuration

Edit the connection settings in `log_meshtastic.py`:

**For Serial/USB devices:**
```python
iface = SerialInterface("/dev/ttyACM0")  # Linux
# iface = SerialInterface("/dev/cu.usbmodem")  # macOS
# iface = SerialInterface("COM3")  # Windows
```

**For Bluetooth devices:**
```python
from meshtastic.ble_interface import BLEInterface
iface = BLEInterface("T-Echo-XXXX")  # Your device name
```

### Stopping the Logger

Press `Ctrl+C` to safely stop the logger and close the connection.

## Output Files

### `meshtastic_data.csv`
Structured CSV file with comprehensive columns for analysis in Excel, Google Sheets, or data analysis tools.

**Key Columns:**
- **Metadata**: timestamp, packet_type, from_id, from_name, to_id, to_name
- **Signal Quality**: rssi, snr, hop_limit, hop_start, channel
- **Messages**: message_text
- **Location**: lat, lon, altitude, precision_bits
- **Device Telemetry**: battery_level, voltage, channel_utilization, air_util_tx
- **Environment**: temperature, relative_humidity, barometric_pressure, gas_resistance
- **Sensors**: iaq, distance, lux, white_lux, ir_lux, uv_lux
- **Power**: current, ch1_voltage, ch2_voltage, ch3_voltage
- **Weather**: wind_direction, wind_speed, wind_gust, wind_lull
- **Node Info**: shortname, longname, macaddr, hw_model, role, is_licensed
- **Raw Data**: raw_payload (full decoded packet as JSON)

### `meshtastic_raw.jsonl`
JSON Lines format containing complete raw packet data. Each line is a complete JSON object representing one packet.

**Advantages:**
- Preserves all original packet structure
- Ideal for programmatic processing
- Can be loaded with `json.loads()` per line
- Useful for debugging and deep analysis

## Packet Types Captured

| Type | Description |
|------|-------------|
| `TEXT` | Text messages sent over the mesh |
| `POSITION` | GPS location data |
| `NODEINFO` | Node information (name, hardware, role) |
| `TELEMETRY` | Device and sensor telemetry |
| `NEIGHBORINFO` | Mesh topology and neighbor data |
| `ROUTING` | Routing protocol packets |
| `ADMIN` | Administrative commands |
| `TRACEROUTE` | Network path tracing |
| `ENCRYPTED` | Encrypted packets (undecoded) |

## Example CSV Data

```csv
timestamp,packet_type,from_id,from_name,battery_level,voltage,temperature,rssi,snr
2025-10-20 06:58:23.756445,TELEMETRY,!6c74054c,,101,3.928,,,,
2025-10-20 06:58:46.558652,ENCRYPTED,!b6231f42,,,,,,-66,10.25
2025-10-20 06:58:51.934521,TEXT_MESSAGE,!4ece81b8,,,,,,-77,12.25
```

## Example Use Cases

### Network Monitoring
Track signal quality (RSSI/SNR) across different nodes to optimize placement.

### Battery Analysis
Monitor battery levels and voltage trends to predict replacement needs.

### Message Archive
Keep a searchable archive of all mesh communications.

### Environmental Monitoring
Log temperature, humidity, and pressure data from sensor-equipped nodes.

### Mesh Topology
Analyze hop counts and routing patterns to understand network structure.

## Console Output

```
[2025-10-20 06:46:34] Starting comprehensive Meshtastic logger
[2025-10-20 06:46:34] CSV output: meshtastic_data.csv
[2025-10-20 06:46:34] Raw JSONL: meshtastic_raw.jsonl
[2025-10-20 06:46:34] Connected to radio
[2025-10-20 06:46:34] Requesting node database...
[2025-10-20 06:46:34] Found 100 nodes in database
[2025-10-20 06:46:34]   Added node: !435bb590 = 🐺-Perrera
[2025-10-20 06:46:34]   Added node: !ba61ff1c = UC-1-Meshtastic ff1c
[2025-10-20 06:46:34] Node DB populated with 100 entries
[2025-10-20 06:46:34] RX: TELEMETRY from !6c74054c
[2025-10-20 06:46:35] RX: POSITION from !da54346c
[2025-10-20 06:46:36] RX: TEXT from !433b03b8
```

## Data Analysis Tips

### Load CSV in Python (pandas)
```python
import pandas as pd
df = pd.read_csv('meshtastic_data.csv')

# Analyze signal quality
print(df[['from_name', 'rssi', 'snr']].describe())

# Plot battery levels over time
df['timestamp'] = pd.to_datetime(df['timestamp'])
df.groupby('from_name')['battery_level'].plot()
```

### Load JSONL in Python
```python
import json

packets = []
with open('meshtastic_raw.jsonl', 'r') as f:
    for line in f:
        packets.append(json.loads(line))

print(f"Total packets: {len(packets)}")
```

### Excel/Google Sheets
Simply open `meshtastic_data.csv` in your spreadsheet application for filtering, sorting, and pivot tables.

## Troubleshooting

### "No such device" error
- Check USB connection
- Verify device path: `ls /dev/tty*` (Linux/macOS) or Device Manager (Windows)
- Update device path in script

### Empty CSV columns
- Ensure nodes are transmitting the expected packet types
- Check `meshtastic_raw.jsonl` to see raw packet structure
- Encrypted packets won't show decoded content

### Node names not appearing
- Nodes must broadcast `NODEINFO` packets for names to populate
- Wait a few minutes after startup for node database to populate
- Check node database in console output

### Permission denied
```bash
sudo usermod -a -G dialout $USER  # Linux
# Then log out and back in
```

## Contributing

Feel free to submit issues or pull requests for improvements.

## License

This project is open source. Use freely for monitoring your Meshtastic networks.

## Resources

- [Meshtastic Documentation](https://meshtastic.org/docs/)
- [Meshtastic Python Library](https://github.com/meshtastic/python)
- [Meshtastic Community](https://meshtastic.org/docs/community)
