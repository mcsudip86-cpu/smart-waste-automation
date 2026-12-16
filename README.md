# Automated Smart Waste Management System

Student: Sudip M C (S24040637)
Module: BCO403 / CYS403 - System Automation

## Project Files
- `bin_settings.json` - Zone name, bin height (100 cm), 85% alert threshold, and 60% moisture rule.
- `sensor_telemetry.csv` - Raw sample sensor readings (read-only).
- `sensor_telemetry_repaired.csv` - Repaired sample CSV for Run 2 check.
- `smart_waste_core.py` - 4-way waste sorting and row validation functions.
- `smart_waste_colab_script.py` - Main pipeline runner, chart generator, and logger.
- `test_smart_waste.py` - 8 `pytest` unit tests.
- `Smart_Waste_Automation_Colab.ipynb` - Self-contained Google Colab notebook.

## Run Pipeline Locally
```powershell
py -m pip install matplotlib pytest
py smart_waste_colab_script.py
```

## Run Unit Tests
```powershell
py -m pytest -v test_smart_waste.py
```

## Change Alert Settings
Open `bin_settings.json` and edit `alert_threshold_pct` (for example from `85` to `75`) without changing Python code.

## Troubleshooting
- `FileNotFoundError`: Make sure your terminal is inside the `smart-waste-automation` folder before running the script.
- `JSONDecodeError`: Check that `bin_settings.json` has valid quotes and commas after editing numbers.
