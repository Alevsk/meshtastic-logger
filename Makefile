.PHONY: help setup venv install install-dev run clean clean-data clean-venv lint format check

# Virtual environment settings
VENV := venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
ACTIVATE := . $(VENV)/bin/activate

$(shell ls /dev/ttyACM*)

ifeq ($(shell echo $?),0)
	DEVICE := $(shell ls /dev/ttyACM*)
else
	DEVICE := $(shell ls /dev/ttyUSB*)
endif

# Detect if venv exists and use it, otherwise use system python
ifeq ($(shell test -d $(VENV) && echo 1),1)
	PYTHON_CMD := $(PYTHON)
	PIP_CMD := $(PIP)
else
	PYTHON_CMD := python3
	PIP_CMD := pip3
endif

# Default target
help:
	@echo "Meshtastic Logger - Available Commands"
	@echo "======================================="
	@echo ""
	@echo "Setup (Recommended - uses virtual environment):"
	@echo "  make setup       - Create venv and install all dependencies"
	@echo ""
	@echo "Installation:"
	@echo "  make venv        - Create Python virtual environment"
	@echo "  make install     - Install required dependencies"
	@echo "  make install-dev - Install dev dependencies (lint, format)"
	@echo ""
	@echo "Running:"
	@echo "  make run         - Start the Meshtastic logger"
	@echo ""
	@echo "Cleaning:"
	@echo "  make clean       - Remove data files and Python cache"
	@echo "  make clean-data  - Remove only data files (CSV, JSONL)"
	@echo "  make clean-venv  - Remove virtual environment"
	@echo ""
	@echo "Data Management:"
	@echo "  make archive     - Archive data files with timestamp"
	@echo "  make view-csv    - View last 10 CSV entries"
	@echo "  make view-jsonl  - View last JSONL entry"
	@echo ""
	@echo "Development:"
	@echo "  make lint        - Run code quality checks"
	@echo "  make format      - Format code with black"
	@echo "  make check       - Run all checks (lint + format)"
	@echo "  make check-device - Check for connected devices"

# Complete setup with venv (recommended)
setup: venv
	@echo "Installing dependencies in virtual environment..."
	$(PIP) install -r requirements.txt
	@echo ""
	@echo "✓ Setup complete!"
	@echo ""
	@echo "To activate the virtual environment manually, run:"
	@echo "  source $(VENV)/bin/activate"
	@echo ""
	@echo "To run the logger:"
	@echo "  make run"

# Create virtual environment
venv:
	@if [ ! -d "$(VENV)" ]; then \
		echo "Creating virtual environment..."; \
		python3 -m venv $(VENV); \
		echo "✓ Virtual environment created at ./$(VENV)"; \
	else \
		echo "Virtual environment already exists at ./$(VENV)"; \
	fi

# Install dependencies (will use venv if it exists)
install:
	@if [ -d "$(VENV)" ]; then \
		echo "Installing dependencies in virtual environment..."; \
		$(PIP) install -r requirements.txt; \
	else \
		echo "Installing dependencies (no venv detected, using system Python)..."; \
		echo "Tip: Run 'make setup' to use a virtual environment (recommended)"; \
		$(PIP_CMD) install -r requirements.txt; \
	fi
	@echo "✓ Dependencies installed successfully"

# Install development dependencies (optional)
install-dev: install
	@echo "Installing development dependencies..."
	@if [ -d "$(VENV)" ]; then \
		$(PIP) install pylint black flake8; \
	else \
		$(PIP_CMD) install pylint black flake8; \
	fi
	@echo "✓ Development dependencies installed"

# Run the logger (will use venv if it exists)
run:
	@if [ ! -d "$(VENV)" ]; then \
		echo "Warning: No virtual environment found. Run 'make setup' first (recommended)"; \
		echo "Running with system Python..."; \
		echo ""; \
	fi
	@echo "Starting Meshtastic logger..."
	@echo "Press Ctrl+C to stop"
	@echo ""
	$(PYTHON_CMD) log_meshtastic.py $(DEVICE)

# Clean all generated files
clean: clean-data
	@echo "Cleaning Python cache files..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@echo "✓ Cleanup complete"

# Clean only data files
clean-data:
	@echo "Removing data files..."
	rm -f meshtastic_data.csv meshtastic_raw.jsonl
	@echo "✓ Data files removed"

# Clean virtual environment
clean-venv:
	@if [ -d "$(VENV)" ]; then \
		echo "Removing virtual environment..."; \
		rm -rf $(VENV); \
		echo "✓ Virtual environment removed"; \
	else \
		echo "No virtual environment found"; \
	fi

# Complete cleanup (data + cache + venv)
clean-all: clean clean-venv
	@echo "✓ Complete cleanup finished"

# Code quality checks
lint:
	@echo "Running code quality checks..."
	@if [ -d "$(VENV)" ]; then \
		if ! $(VENV)/bin/pylint --version >/dev/null 2>&1; then \
			echo "pylint not installed. Run 'make install-dev'"; \
			exit 1; \
		fi; \
		$(VENV)/bin/pylint log_meshtastic.py || true; \
	else \
		if ! command -v pylint >/dev/null 2>&1; then \
			echo "pylint not installed. Run 'make install-dev'"; \
			exit 1; \
		fi; \
		pylint log_meshtastic.py || true; \
	fi

# Format code
format:
	@echo "Formatting code with black..."
	@if [ -d "$(VENV)" ]; then \
		if ! $(VENV)/bin/black --version >/dev/null 2>&1; then \
			echo "black not installed. Run 'make install-dev'"; \
			exit 1; \
		fi; \
		$(VENV)/bin/black log_meshtastic.py; \
	else \
		if ! command -v black >/dev/null 2>&1; then \
			echo "black not installed. Run 'make install-dev'"; \
			exit 1; \
		fi; \
		black log_meshtastic.py; \
	fi

# Format check (don't modify)
format-check:
	@echo "Checking code formatting..."
	@if [ -d "$(VENV)" ]; then \
		if ! $(VENV)/bin/black --version >/dev/null 2>&1; then \
			echo "black not installed. Run 'make install-dev'"; \
			exit 1; \
		fi; \
		$(VENV)/bin/black --check log_meshtastic.py; \
	else \
		if ! command -v black >/dev/null 2>&1; then \
			echo "black not installed. Run 'make install-dev'"; \
			exit 1; \
		fi; \
		black --check log_meshtastic.py; \
	fi

# Run all checks
check: format-check lint
	@echo "✓ All checks passed"

# Quick check if device is connected
check-device:
	@echo "Checking for connected Meshtastic devices..."
	@echo "USB/Serial devices:"
	@ls -l /dev/ttyACM* /dev/ttyUSB* /dev/cu.usbmodem* 2>/dev/null || echo "  No USB devices found"
	@echo ""
	@echo "Note: You may need to adjust the device path in log_meshtastic.py"

# View recent log data
view-csv:
	@if [ -f meshtastic_data.csv ]; then \
		echo "Last 10 entries from CSV:"; \
		tail -n 10 meshtastic_data.csv | column -t -s,; \
	else \
		echo "No CSV file found. Run the logger first."; \
	fi

view-jsonl:
	@if [ -d "$(VENV)" ]; then \
		if [ -f meshtastic_raw.jsonl ]; then \
			echo "Last entry from JSONL:"; \
			tail -n 1 meshtastic_raw.jsonl | $(PYTHON) -m json.tool; \
		else \
			echo "No JSONL file found. Run the logger first."; \
		fi; \
	else \
		if [ -f meshtastic_raw.jsonl ]; then \
			echo "Last entry from JSONL:"; \
			tail -n 1 meshtastic_raw.jsonl | python3 -m json.tool; \
		else \
			echo "No JSONL file found. Run the logger first."; \
		fi; \
	fi

# Archive data files before cleaning
archive:
	@mkdir -p archives
	@timestamp=$$(date +%Y%m%d_%H%M%S); \
	if [ -f meshtastic_data.csv ]; then \
		cp meshtastic_data.csv archives/meshtastic_data_$$timestamp.csv; \
		echo "✓ Archived meshtastic_data.csv"; \
	fi; \
	if [ -f meshtastic_raw.jsonl ]; then \
		cp meshtastic_raw.jsonl archives/meshtastic_raw_$$timestamp.jsonl; \
		echo "✓ Archived meshtastic_raw.jsonl"; \
	fi
	@echo "✓ Data archived to archives/"
