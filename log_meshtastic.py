#!/usr/bin/env python3
"""
Meshtastic Comprehensive Data Logger

A Python-based logging tool that captures and records all data from Meshtastic
mesh networks to CSV and JSONL formats for analysis and monitoring.

This script connects to a Meshtastic device via Serial or BLE and logs all
received packets to both structured CSV and raw JSONL files.
"""

import csv
import json
import time
import sys
import os
import base64
import argparse
from datetime import datetime
from meshtastic.serial_interface import SerialInterface

# from meshtastic.ble_interface import BLEInterface  # use for BLE
from pubsub import pub
from google.protobuf.json_format import MessageToDict

CSV_LOG = "meshtastic_data.csv"
JSONL_LOG = "meshtastic_raw.jsonl"

# Node database to map IDs to names
node_db = {}

# CSV columns for comprehensive logging
CSV_FIELDS = [
    "timestamp",
    "packet_type",
    "from_id",
    "from_name",
    "to_id",
    "to_name",
    "rssi",
    "snr",
    "hop_limit",
    "hop_start",
    "channel",
    "message_text",
    "message_portnum",
    "lat",
    "lon",
    "altitude",
    "precision_bits",
    "battery_level",
    "voltage",
    "channel_utilization",
    "air_util_tx",
    "temperature",
    "relative_humidity",
    "barometric_pressure",
    "gas_resistance",
    "iaq",
    "distance",
    "lux",
    "white_lux",
    "ir_lux",
    "uv_lux",
    "current",
    "ch1_voltage",
    "ch2_voltage",
    "ch3_voltage",
    "wind_direction",
    "wind_speed",
    "wind_gust",
    "wind_lull",
    "shortname",
    "longname",
    "macaddr",
    "hw_model",
    "role",
    "is_licensed",
    "public_key",
    "rx_time",
    "rx_snr",
    "rx_rssi",
    "raw_payload",
]


parser = argparse.ArgumentParser()
parser.add_argument('device')


def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def init_csv():
    """Initialize CSV file with headers if it doesn't exist"""
    if not os.path.exists(CSV_LOG):
        with open(CSV_LOG, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            writer.writeheader()
        log(f"Created CSV log: {CSV_LOG}")


def node_id_to_hex(node_id):
    """Convert node ID to hex string"""
    if isinstance(node_id, int):
        return f"!{node_id:08x}"
    return str(node_id)


def packet_to_dict(packet):
    """Convert packet (protobuf or dict) to a JSON-serializable dict"""
    # Handle basic types
    if packet is None:
        return None
    if isinstance(packet, (str, int, float, bool)):
        return packet
    if isinstance(packet, bytes):
        return base64.b64encode(packet).decode("utf-8")
    if isinstance(packet, dict):
        return {k: packet_to_dict(v) for k, v in packet.items()}
    if isinstance(packet, (list, tuple)):
        return [packet_to_dict(item) for item in packet]

    # Try to convert protobuf message
    try:
        from google.protobuf.message import Message

        if isinstance(packet, Message):
            return MessageToDict(packet, preserving_proto_field_name=True)
    except:
        pass

    # Fallback: manually convert object attributes to dict
    packet_dict = {}
    for attr in dir(packet):
        if not attr.startswith("_") and attr not in [
            "DESCRIPTOR",
            "ListFields",
            "SerializeToString",
        ]:
            try:
                val = getattr(packet, attr)
                # Skip methods and classes
                if callable(val) or isinstance(val, type):
                    continue
                # Recursively convert
                packet_dict[attr] = packet_to_dict(val)
            except:
                pass

    return packet_dict


def extract_packet_data(packet):
    """Extract all available data from packet into a flat dict"""
    data = {field: None for field in CSV_FIELDS}

    # Timestamp
    data["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")

    # Basic packet info
    data["from_id"] = node_id_to_hex(packet.get("from"))
    data["to_id"] = node_id_to_hex(packet.get("to"))

    # Determine packet type from multiple sources
    pkt_type = packet.get("type", "unknown")
    decoded = packet.get("decoded", {})

    if pkt_type == "unknown":
        # Try to get from decoded.portnum
        portnum = decoded.get("portnum", decoded.get("port_num"))
        if portnum:
            # Handle both string names (TELEMETRY_APP) and numeric values
            if isinstance(portnum, str):
                # Remove _APP suffix if present
                pkt_type = portnum.replace("_APP", "").replace("portnum_", "")
            else:
                # Map numeric portnums to human-readable names
                portnum_map = {
                    0: "UNKNOWN",
                    1: "TEXT",
                    3: "POSITION",
                    4: "NODEINFO",
                    7: "ROUTING",
                    8: "ADMIN",
                    10: "TEXT_MESSAGE_COMPRESSED",
                    32: "REPLY",
                    33: "IP_TUNNEL",
                    64: "SERIAL",
                    65: "STORE_FORWARD",
                    66: "RANGE_TEST",
                    67: "TELEMETRY",
                    68: "ZPS",
                    69: "SIMULATOR",
                    71: "TRACEROUTE",
                    72: "NEIGHBORINFO",
                    73: "ATAK",
                    74: "MAP_REPORT",
                    256: "PRIVATE",
                    257: "ATAKFORWARDER",
                }
                pkt_type = portnum_map.get(portnum, f"portnum_{portnum}")
        elif "encrypted" in packet:
            pkt_type = "ENCRYPTED"

    data["packet_type"] = pkt_type

    # Node names from database
    from_id = packet.get("from")
    to_id = packet.get("to")
    data["from_name"] = node_db.get(from_id)
    data["to_name"] = node_db.get(to_id)

    # Signal quality
    data["rssi"] = packet.get("rssi")
    data["snr"] = packet.get("snr")
    data["hop_limit"] = packet.get("hopLimit", packet.get("hop_limit"))
    data["hop_start"] = packet.get("hopStart", packet.get("hop_start"))
    data["channel"] = packet.get("channel")
    data["rx_time"] = packet.get("rxTime", packet.get("rx_time"))
    data["rx_snr"] = packet.get("rxSnr", packet.get("rx_snr"))
    data["rx_rssi"] = packet.get("rxRssi", packet.get("rx_rssi"))

    # Process based on packet type and decoded content
    # Text messages
    if pkt_type == "TEXT" or pkt_type == "TEXT_MESSAGE":
        text_data = decoded.get("text", decoded.get("payload"))
        if isinstance(text_data, str):
            data["message_text"] = text_data

    # Position data
    if pkt_type == "POSITION":
        position = decoded.get("position", {})
        data["lat"] = position.get(
            "latitude_i", position.get("latitude", position.get("latitudeI"))
        )
        if data["lat"] and isinstance(data["lat"], int):
            data["lat"] = data["lat"] / 10000000
        data["lon"] = position.get(
            "longitude_i", position.get("longitude", position.get("longitudeI"))
        )
        if data["lon"] and isinstance(data["lon"], int):
            data["lon"] = data["lon"] / 10000000
        data["altitude"] = position.get("altitude")
        data["precision_bits"] = position.get(
            "precisionBits", position.get("precision_bits")
        )

    # Node info
    if pkt_type == "NODEINFO":
        user = decoded.get("user", {})
        data["shortname"] = user.get("shortName", user.get("short_name"))
        data["longname"] = user.get("longName", user.get("long_name"))
        data["macaddr"] = user.get("macaddr")
        data["hw_model"] = user.get("hwModel", user.get("hw_model"))
        data["role"] = user.get("role")
        data["is_licensed"] = user.get("isLicensed", user.get("is_licensed"))
        data["public_key"] = user.get("publicKey", user.get("public_key"))

        # Update node database
        if from_id and (data["shortname"] or data["longname"]):
            node_db[from_id] = f"{data['shortname']}-{data['longname']}"
            log(f"Node DB updated: {node_id_to_hex(from_id)} = {node_db[from_id]}")

    # Telemetry - Device and environment metrics
    if pkt_type == "TELEMETRY":
        telemetry = decoded.get("telemetry", {})

        # Device metrics
        device_metrics = telemetry.get(
            "deviceMetrics", telemetry.get("device_metrics", {})
        )
        data["battery_level"] = device_metrics.get(
            "batteryLevel", device_metrics.get("battery_level")
        )
        data["voltage"] = device_metrics.get("voltage")
        data["channel_utilization"] = device_metrics.get(
            "channelUtilization", device_metrics.get("channel_utilization")
        )
        data["air_util_tx"] = device_metrics.get(
            "airUtilTx", device_metrics.get("air_util_tx")
        )

        # Environment metrics
        env_metrics = telemetry.get(
            "environmentMetrics", telemetry.get("environment_metrics", {})
        )
        data["temperature"] = env_metrics.get("temperature")
        data["relative_humidity"] = env_metrics.get(
            "relativeHumidity", env_metrics.get("relative_humidity")
        )
        data["barometric_pressure"] = env_metrics.get(
            "barometricPressure", env_metrics.get("barometric_pressure")
        )
        data["gas_resistance"] = env_metrics.get(
            "gasResistance", env_metrics.get("gas_resistance")
        )
        data["iaq"] = env_metrics.get("iaq")
        data["distance"] = env_metrics.get("distance")
        data["lux"] = env_metrics.get("lux")
        data["white_lux"] = env_metrics.get("whiteLux", env_metrics.get("white_lux"))
        data["ir_lux"] = env_metrics.get("irLux", env_metrics.get("ir_lux"))
        data["uv_lux"] = env_metrics.get("uvLux", env_metrics.get("uv_lux"))

        # Power metrics
        power_metrics = telemetry.get(
            "powerMetrics", telemetry.get("power_metrics", {})
        )
        data["current"] = power_metrics.get("current")
        data["ch1_voltage"] = power_metrics.get(
            "ch1Voltage", power_metrics.get("ch1_voltage")
        )
        data["ch2_voltage"] = power_metrics.get(
            "ch2Voltage", power_metrics.get("ch2_voltage")
        )
        data["ch3_voltage"] = power_metrics.get(
            "ch3Voltage", power_metrics.get("ch3_voltage")
        )

        # Air quality metrics
        air_quality = telemetry.get(
            "airQualityMetrics", telemetry.get("air_quality_metrics", {})
        )
        if air_quality:
            data["iaq"] = air_quality.get("iaq")

    # Store raw decoded data for reference
    data["raw_payload"] = json.dumps(decoded) if decoded else None

    return data


def on_rx(packet, interface):
    """Callback for received packets"""
    try:
        # Convert packet to dict
        packet_dict = packet_to_dict(packet)

        from_id = node_id_to_hex(packet_dict.get("from", "unknown"))
        pkt_type = packet_dict.get("type", "unknown")
        log(f"RX: {pkt_type} from {from_id}")

        # Log raw packet to JSONL
        with open(JSONL_LOG, "a") as f:
            f.write(json.dumps(packet_dict) + "\n")

        # Extract and log to CSV
        data = extract_packet_data(packet_dict)
        with open(CSV_LOG, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            writer.writerow(data)

    except Exception as e:
        log(f"Write error: {e}")
        import traceback

        traceback.print_exc()


def on_connection(interface, topic=pub.AUTO_TOPIC):
    """Callback when connected to radio"""
    log("Connected to radio")

    # Request node info from all nodes
    try:
        log("Requesting node database...")
        nodes = interface.nodes
        if nodes:
            log(f"Found {len(nodes)} nodes in database")
            for node_id, node in nodes.items():
                try:
                    # Try different attribute access patterns
                    user = None
                    if hasattr(node, "user"):
                        user = node.user
                    elif isinstance(node, dict) and "user" in node:
                        user = node["user"]

                    if user:
                        # Try different naming conventions
                        shortname = ""
                        longname = ""

                        if hasattr(user, "shortName"):
                            shortname = user.shortName
                        elif hasattr(user, "short_name"):
                            shortname = user.short_name
                        elif isinstance(user, dict):
                            shortname = user.get(
                                "shortName", user.get("short_name", "")
                            )

                        if hasattr(user, "longName"):
                            longname = user.longName
                        elif hasattr(user, "long_name"):
                            longname = user.long_name
                        elif isinstance(user, dict):
                            longname = user.get("longName", user.get("long_name", ""))

                        if shortname or longname:
                            node_db[node_id] = f"{shortname}-{longname}"
                            log(
                                f"  Added node: {node_id_to_hex(node_id)} = {shortname}-{longname}"
                            )
                except Exception as e:
                    pass  # Skip nodes we can't parse

            log(f"Node DB populated with {len(node_db)} entries")
    except Exception as e:
        log(f"Error reading node DB: {e}")
        import traceback

        traceback.print_exc()


def main():
    args = parser.parse_args()

    log("Starting comprehensive Meshtastic logger")
    log(f"CSV output: {CSV_LOG}")
    log(f"Raw JSONL: {JSONL_LOG}")

    init_csv()

    try:
        # Subscribe to pubsub events
        pub.subscribe(on_rx, "meshtastic.receive")
        pub.subscribe(on_connection, "meshtastic.connection.established")

        iface = SerialInterface(args.device)  # or BLEInterface("T-Echo-XXXX")
        log("Interface initialized, logging all data...")

        # Keep alive
        while True:
            time.sleep(5)
            sys.stdout.write(".")
            sys.stdout.flush()

    except KeyboardInterrupt:
        log("\nExiting on user interrupt")
    except Exception as e:
        log(f"Fatal error: {e}")
        import traceback

        traceback.print_exc()
    finally:
        try:
            iface.close()
            log("Interface closed")
        except:
            pass


if __name__ == "__main__":
    main()
