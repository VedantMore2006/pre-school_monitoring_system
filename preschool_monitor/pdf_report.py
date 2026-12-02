import os
from typing import Dict, Any


def generate_behaviour_pdf(report: Dict[str, Any], pdf_path: str):
    """Generate a colorful, visual per-video PDF behaviour & attendance report using fpdf2."""
    try:
        from fpdf import FPDF
    except ImportError:
        print("[pdf_report] fpdf2 not installed; skipping PDF generation.")
        return

    pdf = FPDF()
    pdf.add_page()

    # Colorful Header Banner
    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 14, f"  Preschool Spatial AI - Behaviour Report: {report.get('video_file', 'Video')}", ln=True, fill=True)
    pdf.ln(4)

    # Summary Metrics Box
    pdf.set_text_color(20, 20, 20)
    pdf.set_fill_color(239, 246, 255)
    lm = report.get("live_student_metrics", {})
    am = report.get("adult_metrics", {})
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, f"  Students (Median / P90 / Max): {lm.get('median_frame_count', 0)} / {lm.get('p90_highest_frame_count', 0)} / {lm.get('max_simultaneous_kids', 0)}", ln=True, fill=True)
    pdf.cell(0, 8, f"  Adult Presence: {am.get('active_adult_presence_percent', 0)}%  |  Auto-Rotated: {report.get('rotation_applied', False)}", ln=True, fill=True)
    safety = report.get("safety_alerts", {})
    if safety:
        pdf.cell(0, 8, f"  Supervision Ratio (Median): {safety.get('median_ratio', 'N/A')}  |  Unattended Frames: {safety.get('unattended_percent', 0)}%", ln=True, fill=True)
    cpu = report.get("cpu_metrics", {})
    if cpu:
        pdf.cell(0, 8, f"  CPU Time: {cpu.get('cpu_time_sec', 0)}s  |  Wall Time: {cpu.get('wall_time_sec', 0)}s  |  Avg CPU: {cpu.get('avg_cpu_percent', 0)}%", ln=True, fill=True)
    pdf.ln(4)

    # Behaviour Breakdown
    beh = report.get("behaviour_summary", {})
    pcts = beh.get("state_percentages", {})
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(30, 64, 175)
    pdf.cell(0, 8, "Student Behaviour Breakdown", ln=True)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "", 11)
    for k, v in pcts.items():
        pdf.cell(0, 7, f"  - {k}: {v}%", ln=True)
    pdf.ln(4)

    # Timestamped Events with Snapshot Crops
    events = beh.get("events", [])
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(180, 83, 9)
    pdf.cell(0, 8, f"Timestamped Activity & Exit/Return Log ({len(events)} events)", ln=True)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "", 10)
    if not events:
        pdf.cell(0, 7, "  No abnormal standing, jumping, or room-exit events detected.", ln=True)
    else:
        for ev in events[:20]:
            pdf.cell(0, 6, f"  [{ev['time']}] Student #{ev['track_id']}: {ev['event']}", ln=True)
            crop_p = ev.get("crop_path")
            if crop_p and os.path.exists(crop_p):
                if pdf.get_y() > 250:
                    pdf.add_page()
                pdf.image(crop_p, x=20, w=28)
                pdf.ln(2)

    pdf.output(pdf_path)
