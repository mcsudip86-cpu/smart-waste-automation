import csv
import json
from datetime import datetime
from pathlib import Path
import matplotlib.pyplot as plt

from smart_waste_core import classify_waste, validate_reading

OUTPUT_DIR = Path("output")


def log_event(message):
    OUTPUT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(OUTPUT_DIR / "automation.log", "a", encoding="utf-8") as log_file:
        log_file.write(f"{stamp} | {message}\n")


def run_pipeline(csv_filename="sensor_telemetry.csv", settings_filename="bin_settings.json"):
    OUTPUT_DIR.mkdir(exist_ok=True)
    log_event(f"Pipeline started for {csv_filename}")

    with open(settings_filename, encoding="utf-8") as cfg_file:
        settings = json.load(cfg_file)

    zone = settings["city_zone"]
    bin_height = settings["bin_height_cm"]
    alert_limit = settings["alert_threshold_pct"]
    moisture_min = settings["moisture_organic_min"]

    accepted = []
    rejected = []
    alerts = []

    with open(csv_filename, newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        required = {"bin_id", "inductive", "moisture_pct", "optical_label", "ultrasonic_distance_cm"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("CSV is missing required sensor columns")

        for row in reader:
            cleaned, error = validate_reading(row, bin_height)
            if error:
                raw_id = (row.get("bin_id") or "").strip()
                rejected.append({"bin_id": raw_id, "reason": error})
                log_event(f"{raw_id or '(blank)'} REJECTED: {error}")
                continue

            stream = classify_waste(
                cleaned["inductive"], cleaned["moisture"], cleaned["optical"], moisture_min
            )
            cleaned["stream"] = stream
            accepted.append(cleaned)

            if cleaned["fill_pct"] >= alert_limit:
                alert_msg = f"{cleaned['bin_id']} ({stream}) at {cleaned['fill_pct']}% -> Dispatch {zone} Truck"
                alerts.append(alert_msg)
                log_event(f"ALERT: {alert_msg}")
            else:
                log_event(f"OK: {cleaned['bin_id']} ({stream}) at {cleaned['fill_pct']}% full")

    summary = {
        "zone": zone,
        "alert_threshold_pct": alert_limit,
        "accepted_readings": len(accepted),
        "rejected_readings": len(rejected),
        "truck_dispatch_count": len(alerts),
        "dispatch_alerts": alerts,
    }

    with open(OUTPUT_DIR / "dispatch_summary.json", "w", encoding="utf-8") as out_json:
        json.dump(summary, out_json, indent=2)

    with open(OUTPUT_DIR / "rejected_telemetry.csv", "w", newline="", encoding="utf-8") as out_csv:
        writer = csv.DictWriter(out_csv, fieldnames=["bin_id", "reason"])
        writer.writeheader()
        writer.writerows(rejected)

    log_event("Pipeline finished")
    return summary, accepted, rejected


def save_fill_chart(accepted_rows, alert_limit=85):
    labels = [f"{item['bin_id']}\n({item['stream']})" for item in accepted_rows]
    fills = [item["fill_pct"] for item in accepted_rows]
    colors = ["#dc2626" if pct >= alert_limit else "#059669" for pct in fills]

    fig, ax = plt.subplots(figsize=(8, 4), dpi=140)
    bars = ax.bar(labels, fills, color=colors, width=0.5)
    ax.axhline(alert_limit, color="#d97706", linestyle="--", linewidth=1.8, label=f"{alert_limit}% Dispatch Threshold")

    for bar, pct in zip(bars, fills):
        ax.text(bar.get_x() + bar.get_width() / 2, pct + 2, f"{pct}%", ha="center", va="bottom", fontsize=9)

    ax.set_ylim(0, 108)
    ax.set_ylabel("Fill Level (%)")
    ax.set_title("Smart Bin Fill Levels (Zone-B)")
    ax.legend(loc="upper right")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "bin_fill_chart.png", dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    log_path = OUTPUT_DIR / "automation.log"
    if log_path.exists():
        log_path.unlink()

    summary1, _, _ = run_pipeline("sensor_telemetry.csv")
    print("Run 1 summary:", json.dumps(summary1, indent=2))

    summary2, accepted2, _ = run_pipeline("sensor_telemetry_repaired.csv")
    print("Run 2 summary (after fixing BIN-16):", json.dumps(summary2, indent=2))

    save_fill_chart(accepted2)
    print("Saved chart and output files in output/")
