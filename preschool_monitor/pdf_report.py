from typing import Dict, Any


def generate_behaviour_pdf(report: Dict[str, Any], pdf_path: str):
    """Generate a clean per-video PDF behaviour & attendance report using fpdf2."""
    try:
        from fpdf import FPDF
    except ImportError:
        print("[pdf_report] fpdf2 not installed; skipping PDF generation.")
        return

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, f"Classroom Behaviour Report: {report.get('video_file', 'Video')}", ln=True)

    pdf.set_font("Helvetica", "", 11)
    lm = report.get("live_student_metrics", {})
    am = report.get("adult_metrics", {})
    pdf.cell(0, 8, f"Students (Median / P90 / Max): {lm.get('median_frame_count', 0)} / {lm.get('p90_highest_frame_count', 0)} / {lm.get('max_simultaneous_kids', 0)}", ln=True)
    pdf.cell(0, 8, f"Adult Presence: {am.get('active_adult_presence_percent', 0)}% | Auto-Rotated: {report.get('rotation_applied', False)}", ln=True)
    pdf.ln(4)

    beh = report.get("behaviour_summary", {})
    pcts = beh.get("state_percentages", {})
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "Student Behaviour Breakdown", ln=True)
    pdf.set_font("Helvetica", "", 11)
    for k, v in pcts.items():
        pdf.cell(0, 7, f"  - {k}: {v}%", ln=True)
    pdf.ln(4)

    events = beh.get("events", [])
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, f"Timestamped Activity & Exit/Return Log ({len(events)} events)", ln=True)
    pdf.set_font("Helvetica", "", 10)
    if not events:
        pdf.cell(0, 7, "  No abnormal standing, jumping, or room-exit events detected.", ln=True)
    else:
        for ev in events:
            pdf.cell(0, 6, f"  [{ev['time']}] Student #{ev['track_id']}: {ev['event']}", ln=True)

    pdf.output(pdf_path)
