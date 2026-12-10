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

    # Spatial Safety, Scene Snapshot & System Telemetry (Day 11)
    safety = report.get("safety_alerts", {})
    scene = report.get("scene_snapshot", {})
    ram = report.get("ram_metrics", {})
    cpu = report.get("cpu_metrics", {})
    if safety or scene or ram:
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(15, 118, 110)
        pdf.cell(0, 8, "Spatial Zones, Safety & System Telemetry", ln=True)
        pdf.set_text_color(30, 30, 30)
        pdf.set_font("Helvetica", "", 10)
        if safety:
            pdf.cell(0, 6, f"  Unattended: {safety.get('unattended_percent', 0)}% | Roaming (Stand): {safety.get('roaming_percent', 0)}% | Far Supervision: {safety.get('far_supervision_percent', 0)}% | Ratio: {safety.get('median_ratio', 'N/A')}", ln=True)
        if scene:
            posture = scene.get("posture_breakdown", {})
            zones = scene.get("zone_occupancy_median", {})
            z_str = ", ".join(f"{k}: {v}" for k, v in zones.items())
            pdf.cell(0, 6, f"  Posture (Median): Sit {posture.get('median_sit', 0)} | Stand {posture.get('median_stand', 0)}", ln=True)
            pdf.cell(0, 6, f"  Zone Occupancy (Median): {z_str}", ln=True)
        if cpu or ram:
            pdf.cell(0, 6, f"  CPU: {cpu.get('cpu_time_sec', 0)}s ({cpu.get('actual_fps', 0)} FPS, {cpu.get('avg_static_ignored_percent', 0)}% static ignored) | Peak RAM: {ram.get('peak_rss_mb', 0)} MB ({ram.get('peak_ram_percent', 0)}%)", ln=True)
        pdf.ln(3)

    # Student Exit, Re-Entry & Same-Desk Business Rules
    reentry = report.get("exit_reentry_summary", {})
    if reentry:
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(234, 88, 12)
        pdf.cell(0, 8, "Student Exit, Re-Entry & Same-Desk Summary", ln=True)
        pdf.set_text_color(30, 30, 30)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 6, f"  Went Out: {reentry.get('went_out_count', 0)} | Came Back: {reentry.get('came_back_count', 0)} | Returned to Same Desk: {reentry.get('same_desk_returns', 0)}", ln=True)
        r_ids = reentry.get("returned_ids", [])
        if r_ids:
            pdf.cell(0, 6, f"  Returned Student IDs: {', '.join(f'#{i}' for i in r_ids[:15])}", ln=True)
        for ev in reentry.get("events", [])[:8]:
            same_txt = "Same Desk" if ev.get("same_desk") else f"Moved ({ev.get('home_zone')} -> {ev.get('returned_zone')})"
            pdf.cell(0, 6, f"    - Student #{ev['track_id']}: Out at {ev['exited_sec']}s -> Back at {ev['returned_sec']}s ({same_txt})", ln=True)
        pdf.ln(3)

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
