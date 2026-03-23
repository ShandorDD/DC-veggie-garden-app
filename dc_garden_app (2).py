#!/usr/bin/env python3
"""
DC Garden Planting Calendar — GUI App
=======================================
A beautiful tile-based web GUI that runs locally in your browser.
Lets you select plants, view planting schedules, and generate a PDF.

Requirements:
    pip install flask reportlab

Usage:
    python3 dc_garden_app.py
    Then open  http://localhost:5050  in your browser.
"""

import os
import sys
import threading
import webbrowser
import io
import json
from datetime import datetime

# ── Dependency check ─────────────────────────────────────────────────────────
missing = []
try:
    from flask import Flask, render_template_string, request, send_file, jsonify
except ImportError:
    missing.append("flask")
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table,
        TableStyle, HRFlowable, KeepTogether,
    )
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
except ImportError:
    missing.append("reportlab")

if missing:
    print(f"\n[ERROR] Missing packages: {', '.join(missing)}")
    print(f"Install with:  pip install {' '.join(missing)}\n")
    sys.exit(1)

# ── Plant database ────────────────────────────────────────────────────────────
PLANTS = [
    {
        "id": "tomato", "name": "Tomatoes", "emoji": "🍅", "category": "fruiting",
        "indoor_start": "Mar 1",  "transplant": "May 10", "outdoor_direct": None,
        "depth": "1/4 inch", "spacing": "24–36 in", "germ": "7–14 days",
        "sun": "Full sun", "water": "Regular",
        "tip": "Start 6–8 weeks before last frost (~Apr 15). Transplant when nights stay above 50°F. Stake or cage plants early."
    },
    {
        "id": "cherry_tomato", "name": "Cherry Tomatoes", "emoji": "🍒", "category": "fruiting",
        "indoor_start": "Mar 1",  "transplant": "May 10", "outdoor_direct": None,
        "depth": "1/4 inch", "spacing": "18–24 in", "germ": "7–14 days",
        "sun": "Full sun", "water": "Regular",
        "tip": "Same schedule as slicing tomatoes. Compact varieties thrive in DC patio containers."
    },
    {
        "id": "pepper", "name": "Peppers", "emoji": "🫑", "category": "fruiting",
        "indoor_start": "Feb 15", "transplant": "May 10", "outdoor_direct": None,
        "depth": "1/4 inch", "spacing": "18–24 in", "germ": "10–21 days",
        "sun": "Full sun", "water": "Regular",
        "tip": "Use a heat mat for germination — keep soil at 80–85°F. Longest lead-time crop in the DC garden."
    },
    {
        "id": "cucumber", "name": "Cucumbers", "emoji": "🥒", "category": "fruiting",
        "indoor_start": None, "transplant": None, "outdoor_direct": "May 10",
        "depth": "1/2 inch", "spacing": "12 in (trellis)", "germ": "7–10 days",
        "sun": "Full sun", "water": "Consistent",
        "tip": "Direct sow only — dislikes root disturbance. Provide a trellis and harvest often."
    },
    {
        "id": "zucchini", "name": "Zucchini", "emoji": "🫛", "category": "fruiting",
        "indoor_start": None, "transplant": None, "outdoor_direct": "May 5",
        "depth": "1 inch", "spacing": "36–48 in", "germ": "7–14 days",
        "sun": "Full sun", "water": "Regular",
        "tip": "Prolific producer — 1 or 2 plants feeds a whole family. Direct sow after last frost."
    },
    {
        "id": "summer_squash", "name": "Summer Squash", "emoji": "🎃", "category": "fruiting",
        "indoor_start": None, "transplant": None, "outdoor_direct": "May 5",
        "depth": "1 inch", "spacing": "24–36 in", "germ": "7–14 days",
        "sun": "Full sun", "water": "Regular",
        "tip": "Give plenty of space — these are sprawling plants. Direct sow after last frost."
    },
    {
        "id": "beans", "name": "Green Beans", "emoji": "🫘", "category": "fruiting",
        "indoor_start": None, "transplant": None, "outdoor_direct": "May 5",
        "depth": "1 inch", "spacing": "4–6 in", "germ": "8–14 days",
        "sun": "Full sun", "water": "Moderate",
        "tip": "Sow every 2–3 weeks for continuous harvest all summer. Always direct sow — never transplant."
    },
    {
        "id": "lettuce", "name": "Lettuce", "emoji": "🥬", "category": "greens",
        "indoor_start": "Feb 20", "transplant": "Mar 25", "outdoor_direct": "Mar 15",
        "depth": "1/8 inch", "spacing": "6–8 in", "germ": "7–10 days",
        "sun": "Part shade", "water": "Regular",
        "tip": "Bolts in summer heat. Sow every 2 weeks for succession harvest from March through May."
    },
    {
        "id": "spinach", "name": "Spinach", "emoji": "🌱", "category": "greens",
        "indoor_start": None, "transplant": None, "outdoor_direct": "Mar 1",
        "depth": "1/2 inch", "spacing": "3–5 in", "germ": "7–14 days",
        "sun": "Part shade", "water": "Regular",
        "tip": "One of DC's earliest outdoor crops — sow as soon as soil can be worked."
    },
    {
        "id": "kale", "name": "Kale", "emoji": "🥦", "category": "greens",
        "indoor_start": "Feb 15", "transplant": "Mar 25", "outdoor_direct": "Mar 10",
        "depth": "1/4 inch", "spacing": "18–24 in", "germ": "5–10 days",
        "sun": "Full sun", "water": "Regular",
        "tip": "Frost-hardy and nutritious. Plant in late summer too for a fall/winter harvest."
    },
    {
        "id": "broccoli", "name": "Broccoli", "emoji": "🥦", "category": "greens",
        "indoor_start": "Feb 15", "transplant": "Mar 25", "outdoor_direct": "Mar 10",
        "depth": "1/4 inch", "spacing": "18 in", "germ": "7–10 days",
        "sun": "Full sun", "water": "Regular",
        "tip": "Cool-season crop. Start indoors or direct sow for spring. Also plant late summer for fall."
    },
    {
        "id": "basil", "name": "Basil", "emoji": "🌿", "category": "herbs",
        "indoor_start": "Mar 15", "transplant": "May 15", "outdoor_direct": "May 20",
        "depth": "1/8 inch", "spacing": "12 in", "germ": "5–10 days",
        "sun": "Full sun", "water": "Moderate",
        "tip": "Very frost sensitive. Wait until soil reaches 60°F before transplanting or direct sowing."
    },
    {
        "id": "carrot", "name": "Carrots", "emoji": "🥕", "category": "roots",
        "indoor_start": None, "transplant": None, "outdoor_direct": "Mar 20",
        "depth": "1/4 inch", "spacing": "2–3 in", "germ": "14–21 days",
        "sun": "Full sun", "water": "Regular",
        "tip": "Direct sow only — hates root disturbance. Thin carefully and keep soil loose and rock-free."
    },
    {
        "id": "radish", "name": "Radishes", "emoji": "🌸", "category": "roots",
        "indoor_start": None, "transplant": None, "outdoor_direct": "Mar 10",
        "depth": "1/2 inch", "spacing": "2 in", "germ": "3–7 days",
        "sun": "Full sun", "water": "Moderate",
        "tip": "Ready in just 25–30 days — the fastest crop! Perfect for filling gaps between slower plants."
    },
    {
        "id": "peas", "name": "Peas (snap)", "emoji": "💚", "category": "legumes",
        "indoor_start": None, "transplant": None, "outdoor_direct": "Mar 5",
        "depth": "1 inch", "spacing": "2–3 in", "germ": "7–14 days",
        "sun": "Full sun", "water": "Moderate",
        "tip": "Loves cool weather and light frost. Provide a trellis. Will fade when DC summer heat arrives."
    },
    {
        "id": "sunflower", "name": "Sunflowers", "emoji": "🌻", "category": "flowers",
        "indoor_start": None, "transplant": None, "outdoor_direct": "Apr 20",
        "depth": "1 inch", "spacing": "12–24 in", "germ": "7–14 days",
        "sun": "Full sun", "water": "Moderate",
        "tip": "Full sun essential. Tall varieties may need staking. Excellent for pollinators and cut flowers."
    },
]

CATEGORIES = {
    "fruiting": {"label": "Fruiting Vegetables", "color": "#e74c3c"},
    "greens":   {"label": "Greens & Brassicas",  "color": "#27ae60"},
    "herbs":    {"label": "Herbs",                "color": "#8e44ad"},
    "roots":    {"label": "Root Vegetables",      "color": "#e67e22"},
    "legumes":  {"label": "Legumes",              "color": "#2980b9"},
    "flowers":  {"label": "Flowers",              "color": "#f39c12"},
}

MONTH_ORDER = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
MONTH_FULL  = ["January","February","March","April","May","June",
               "July","August","September","October","November","December"]

def month_num(s):
    if not s: return 99
    try: return MONTH_ORDER.index(s[:3]) + 1
    except: return 99

# ── PDF generation ────────────────────────────────────────────────────────────
def generate_pdf(selected_ids):
    plants = [p for p in PLANTS if p["id"] in selected_ids]
    if not plants:
        plants = PLANTS

    G       = colors.HexColor("#1D9E75")
    G_LIGHT = colors.HexColor("#E1F5EE")
    G_DARK  = colors.HexColor("#0F6E56")
    B       = colors.HexColor("#378ADD")
    B_LIGHT = colors.HexColor("#E6F1FB")
    B_DARK  = colors.HexColor("#185FA5")
    GRAY_BG = colors.HexColor("#F5F5F2")
    GRAY_BR = colors.HexColor("#DDDDD8")
    T_PRI   = colors.HexColor("#1A1A18")
    T_SEC   = colors.HexColor("#6B6B68")
    WHITE   = colors.white

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter,
        leftMargin=0.75*inch, rightMargin=0.75*inch,
        topMargin=0.65*inch,  bottomMargin=0.65*inch)

    def ps(**kw):
        return ParagraphStyle(kw.pop("name","_"), **kw)

    s_title  = ps(name="t",  fontName="Helvetica-Bold",   fontSize=22, textColor=T_PRI, alignment=TA_CENTER, spaceAfter=4)
    s_sub    = ps(name="s",  fontName="Helvetica",        fontSize=11, textColor=T_SEC, alignment=TA_CENTER, spaceAfter=2)
    s_zone   = ps(name="z",  fontName="Helvetica",        fontSize=10, textColor=T_SEC, alignment=TA_CENTER, spaceAfter=14)
    s_mth    = ps(name="m",  fontName="Helvetica-Bold",   fontSize=13, textColor=WHITE)
    s_leg    = ps(name="l",  fontName="Helvetica",        fontSize=9,  textColor=T_SEC)
    s_sec    = ps(name="sc", fontName="Helvetica-Bold",   fontSize=11, textColor=T_PRI, spaceBefore=14, spaceAfter=4)
    s_ft     = ps(name="ft", fontName="Helvetica",        fontSize=8,  textColor=T_SEC, alignment=TA_CENTER)
    s_rh     = ps(name="rh", fontName="Helvetica-Bold",   fontSize=8,  textColor=WHITE, alignment=TA_CENTER)
    s_rb     = ps(name="rb", fontName="Helvetica",        fontSize=8,  textColor=T_PRI, alignment=TA_CENTER)
    s_rl     = ps(name="rl", fontName="Helvetica",        fontSize=8,  textColor=T_PRI, alignment=TA_LEFT)

    story = []
    story.append(Paragraph("DC Garden Planting Calendar", s_title))
    story.append(Paragraph("Washington DC  |  Growing Zone 7a", s_sub))
    story.append(Paragraph("Last frost: ~April 15  |  First frost: ~November 1  |  ~198 frost-free days", s_zone))

    def swatch(c):
        t = Table([[""]], colWidths=[0.18*inch])
        t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),c),("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
        return t

    leg = Table([[swatch(G), Paragraph("Start indoors",s_leg), swatch(B), Paragraph("Direct sow outdoors",s_leg),
                  Paragraph("Depth / Spacing / Germination listed per card",s_leg)]],
                colWidths=[0.22*inch,1.25*inch,0.22*inch,1.55*inch,3.1*inch])
    leg.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),4),
                              ("RIGHTPADDING",(0,0),(-1,-1),4),("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0)]))
    story += [leg, Spacer(1,10), HRFlowable(width="100%",thickness=0.5,color=GRAY_BR), Spacer(1,8)]

    events = {}
    for p in plants:
        if p["indoor_start"]:
            m = month_num(p["indoor_start"])
            events.setdefault(m,[]).append({"plant":p,"type":"indoor"})
        if p["outdoor_direct"]:
            m = month_num(p["outdoor_direct"])
            events.setdefault(m,[]).append({"plant":p,"type":"outdoor"})

    for mn in sorted(k for k in events if 1<=k<=7):
        mname = MONTH_FULL[mn-1]
        evs   = sorted(events[mn], key=lambda e: (month_num(e["plant"]["indoor_start"] if e["type"]=="indoor" else e["plant"]["outdoor_direct"]), e["plant"]["name"]))

        hdr = Table([[Paragraph(mname.upper(), s_mth)]], colWidths=[6.5*inch])
        hdr.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),G_DARK),
            ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),
            ("LEFTPADDING",(0,0),(-1,-1),8),("RIGHTPADDING",(0,0),(-1,-1),0)]))

        block = [hdr, Spacer(1,6)]
        for ev in evs:
            p2         = ev["plant"]
            is_in      = ev["type"]=="indoor"
            date_str   = p2["indoor_start"] if is_in else p2["outdoor_direct"]
            transplant = f"Transplant outdoors: {p2['transplant']}" if is_in and p2["transplant"] else ""
            badge_txt  = "INDOORS" if is_in else "DIRECT SOW OUTDOORS"
            badge_bg   = G_LIGHT if is_in else B_LIGHT
            badge_col  = G_DARK  if is_in else B_DARK
            left_col   = G       if is_in else B

            sb = ps(name="sb",fontName="Helvetica-Bold",fontSize=7.5,textColor=badge_col)
            sn = ps(name="sn",fontName="Helvetica-Bold",fontSize=10,textColor=T_PRI)
            sd = ps(name="sd",fontName="Helvetica",fontSize=8.5,textColor=T_SEC,leading=12)
            st = ps(name="st",fontName="Helvetica-Oblique",fontSize=8,textColor=T_SEC,leading=11)

            detail = f"Sow: <b>{date_str}</b>  |  Depth: {p2['depth']}  |  Spacing: {p2['spacing']}  |  Germ: {p2['germ']}"
            if transplant: detail += f"<br/>{transplant}"

            bt = Table([[Paragraph(f"  {badge_txt}  ",sb)]], colWidths=[1.6*inch])
            bt.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),badge_bg),
                ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
                ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4)]))

            ct = Table([[bt],[Paragraph(p2["name"],sn)],[Paragraph(detail,sd)],[Paragraph(f"Tip: {p2['tip']}",st)]], colWidths=[5.8*inch])
            ct.setStyle(TableStyle([("LEFTPADDING",(0,0),(-1,-1),10),("RIGHTPADDING",(0,0),(-1,-1),8),
                ("TOPPADDING",(0,0),(0,0),6),("TOPPADDING",(0,1),(-1,-1),3),
                ("BOTTOMPADDING",(0,3),(0,3),7),("BOTTOMPADDING",(0,0),(0,2),1)]))

            ot = Table([[ct]], colWidths=[6.0*inch])
            ot.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),WHITE),
                ("BOX",(0,0),(-1,-1),0.5,GRAY_BR),("LINEBEFORE",(0,0),(0,-1),3,left_col),
                ("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0),
                ("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0)]))

            block += [ot, Spacer(1,6)]
        block.append(Spacer(1,4))
        story.append(KeepTogether(block[:4]))
        for item in block[4:]: story.append(item)

    story += [HRFlowable(width="100%",thickness=0.5,color=GRAY_BR), Paragraph("Quick Reference: All Selected Plants", s_sec)]
    hdrs = ["Plant","Start Indoors","Transplant","Direct Sow","Depth","Spacing","Germ"]
    cws  = [1.35*inch,0.85*inch,0.85*inch,0.8*inch,0.65*inch,1.05*inch,0.85*inch]
    ref  = [[Paragraph(h,s_rh) for h in hdrs]]
    for p3 in plants:
        ref.append([Paragraph(p3["name"],s_rl),
                    Paragraph(p3["indoor_start"] or "–",s_rb),
                    Paragraph(p3["transplant"]   or "–",s_rb),
                    Paragraph(p3["outdoor_direct"] or "–",s_rb),
                    Paragraph(p3["depth"],s_rb), Paragraph(p3["spacing"],s_rb), Paragraph(p3["germ"],s_rb)])
    rt = Table(ref,colWidths=cws,repeatRows=1)
    rt.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),G_DARK),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[WHITE,GRAY_BG]),
        ("BOX",(0,0),(-1,-1),0.5,GRAY_BR),("INNERGRID",(0,0),(-1,-1),0.3,GRAY_BR),
        ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
        ("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
    story += [rt, Spacer(1,14), HRFlowable(width="100%",thickness=0.5,color=GRAY_BR), Spacer(1,5),
              Paragraph("DC Garden Planting Calendar  |  Zone 7a  |  Last frost ~Apr 15  |  First frost ~Nov 1", s_ft)]

    doc.build(story)
    buf.seek(0)
    return buf

# ── HTML template ─────────────────────────────────────────────────────────────
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DC Garden Planting Calendar</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;600&family=DM+Sans:wght@300;400;500;600&display=swap');

  :root {
    --green:       #1D9E75;
    --green-light: #E1F5EE;
    --green-dark:  #0F6E56;
    --blue:        #378ADD;
    --blue-light:  #E6F1FB;
    --amber:       #EF9F27;
    --amber-light: #FAEEDA;
    --bg:          #F7F6F2;
    --card-bg:     #FFFFFF;
    --border:      rgba(0,0,0,0.08);
    --text:        #1A1A18;
    --text2:       #6B6B68;
    --text3:       #9B9B98;
    --radius:      14px;
    --shadow:      0 2px 12px rgba(0,0,0,0.07);
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    font-family: 'DM Sans', sans-serif;
    background: var(--bg);
    color: var(--text);
    min-height: 100vh;
  }

  /* ── Sidebar ── */
  .layout { display: flex; min-height: 100vh; }

  .sidebar {
    width: 260px; min-width: 260px;
    background: var(--green-dark);
    color: white;
    display: flex; flex-direction: column;
    padding: 0;
    position: sticky; top: 0; height: 100vh;
    overflow-y: auto;
  }

  .sidebar-header {
    padding: 28px 22px 20px;
    border-bottom: 1px solid rgba(255,255,255,0.12);
  }
  .sidebar-logo {
    font-family: 'Playfair Display', serif;
    font-size: 20px; font-weight: 600;
    line-height: 1.3; color: white;
    margin-bottom: 4px;
  }
  .sidebar-sub { font-size: 12px; color: rgba(255,255,255,0.6); font-weight: 300; }

  .sidebar-nav { padding: 12px 0; flex: 1; }
  .nav-section { padding: 8px 22px 4px; font-size: 10px; font-weight: 600;
                 color: rgba(255,255,255,0.4); text-transform: uppercase; letter-spacing: 0.1em; }
  .nav-item {
    display: flex; align-items: center; gap: 10px;
    padding: 10px 22px; cursor: pointer;
    font-size: 14px; font-weight: 400; color: rgba(255,255,255,0.75);
    transition: all 0.15s; border: none; background: none; width: 100%; text-align: left;
  }
  .nav-item:hover { background: rgba(255,255,255,0.08); color: white; }
  .nav-item.active { background: rgba(255,255,255,0.15); color: white; font-weight: 500; }
  .nav-icon { font-size: 16px; width: 20px; text-align: center; }

  .sidebar-footer {
    padding: 16px 22px;
    border-top: 1px solid rgba(255,255,255,0.12);
  }
  .zone-badge {
    background: rgba(255,255,255,0.12);
    border-radius: 8px; padding: 10px 14px;
    font-size: 12px; color: rgba(255,255,255,0.8);
    line-height: 1.6;
  }
  .zone-badge strong { color: white; font-weight: 500; display: block; margin-bottom: 2px; }

  /* ── Main content ── */
  .main { flex: 1; padding: 32px 36px; overflow-y: auto; }

  .page { display: none; }
  .page.active { display: block; }

  /* ── Page header ── */
  .page-header { margin-bottom: 28px; }
  .page-title {
    font-family: 'Playfair Display', serif;
    font-size: 30px; font-weight: 600; color: var(--text);
    margin-bottom: 6px;
  }
  .page-desc { font-size: 14px; color: var(--text2); font-weight: 300; }

  /* ── Stats row ── */
  .stats-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 28px; }
  .stat-card {
    background: var(--card-bg); border-radius: var(--radius);
    border: 1px solid var(--border); padding: 16px 18px;
    box-shadow: var(--shadow);
  }
  .stat-label { font-size: 11px; color: var(--text3); text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 6px; }
  .stat-value { font-size: 26px; font-weight: 600; color: var(--text); line-height: 1; }
  .stat-sub   { font-size: 12px; color: var(--text2); margin-top: 4px; }

  /* ── Plant selection ── */
  .filter-row { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 20px; align-items: center; }
  .filter-btn {
    padding: 6px 14px; border-radius: 20px; font-size: 13px; font-weight: 400;
    border: 1px solid var(--border); background: var(--card-bg);
    cursor: pointer; transition: all 0.15s; color: var(--text2);
  }
  .filter-btn:hover { border-color: var(--green); color: var(--green); }
  .filter-btn.active { background: var(--green); border-color: var(--green); color: white; font-weight: 500; }
  .select-actions { margin-left: auto; display: flex; gap: 8px; }
  .link-btn { font-size: 13px; color: var(--green); cursor: pointer; background: none; border: none;
              font-family: inherit; font-weight: 400; text-decoration: underline; text-underline-offset: 2px; }

  .plants-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(175px, 1fr)); gap: 12px; }

  .plant-tile {
    background: var(--card-bg);
    border: 1.5px solid var(--border);
    border-radius: var(--radius);
    padding: 16px 14px 14px;
    cursor: pointer;
    transition: all 0.15s;
    position: relative;
    user-select: none;
    box-shadow: var(--shadow);
  }
  .plant-tile:hover { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(0,0,0,0.1); }
  .plant-tile.selected {
    border-color: var(--green);
    background: var(--green-light);
    box-shadow: 0 0 0 3px rgba(29,158,117,0.12), var(--shadow);
  }
  .tile-check {
    position: absolute; top: 10px; right: 10px;
    width: 20px; height: 20px; border-radius: 50%;
    border: 1.5px solid var(--border);
    background: white;
    display: flex; align-items: center; justify-content: center;
    font-size: 11px; color: transparent;
    transition: all 0.15s;
  }
  .plant-tile.selected .tile-check {
    background: var(--green); border-color: var(--green); color: white;
  }
  .tile-emoji { font-size: 32px; margin-bottom: 10px; display: block; }
  .tile-name  { font-size: 14px; font-weight: 500; color: var(--text); margin-bottom: 4px; }
  .tile-cat   { font-size: 11px; color: var(--text3); text-transform: capitalize; margin-bottom: 8px; }
  .tile-badges { display: flex; gap: 4px; flex-wrap: wrap; }
  .tile-badge {
    font-size: 10px; font-weight: 500; padding: 2px 7px; border-radius: 10px;
  }
  .badge-indoor  { background: var(--green-light); color: var(--green-dark); }
  .badge-outdoor { background: var(--blue-light);  color: #185FA5; }

  /* ── Calendar view ── */
  .month-section { margin-bottom: 32px; }
  .month-header {
    display: flex; align-items: center; gap: 14px;
    margin-bottom: 14px;
  }
  .month-name {
    font-family: 'Playfair Display', serif;
    font-size: 22px; font-weight: 600; color: var(--text);
  }
  .month-line { flex: 1; height: 1px; background: var(--border); }
  .month-count { font-size: 12px; color: var(--text3); }

  .events-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; }

  .event-card {
    background: var(--card-bg);
    border-radius: var(--radius);
    border: 1px solid var(--border);
    border-left: 4px solid var(--green);
    padding: 14px 16px;
    box-shadow: var(--shadow);
    transition: transform 0.12s;
    cursor: pointer;
  }
  .event-card.outdoor { border-left-color: var(--blue); }
  .event-card:hover { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(0,0,0,0.1); }
  .event-card.this-month { box-shadow: 0 0 0 2px var(--amber), var(--shadow); }

  .event-type-badge {
    display: inline-block; font-size: 10px; font-weight: 600;
    padding: 2px 8px; border-radius: 10px; margin-bottom: 8px;
    text-transform: uppercase; letter-spacing: 0.04em;
  }
  .badge-in  { background: var(--green-light); color: var(--green-dark); }
  .badge-out { background: var(--blue-light);  color: #185FA5; }
  .badge-now { background: var(--amber-light); color: #854F0B; margin-left: 4px; }

  .event-plant { font-size: 15px; font-weight: 500; color: var(--text); margin-bottom: 2px; }
  .event-date  { font-size: 12px; color: var(--text2); margin-bottom: 8px; }
  .event-meta  {
    display: grid; grid-template-columns: 1fr 1fr; gap: 4px 8px;
    font-size: 11px; color: var(--text3);
  }
  .event-meta span { display: flex; align-items: center; gap: 4px; }

  /* ── Detail modal ── */
  .modal-overlay {
    display: none; position: fixed; inset: 0;
    background: rgba(0,0,0,0.4); z-index: 1000;
    align-items: center; justify-content: center; padding: 20px;
  }
  .modal-overlay.open { display: flex; }
  .modal {
    background: white; border-radius: 18px;
    width: 100%; max-width: 460px;
    padding: 28px; position: relative;
    box-shadow: 0 20px 60px rgba(0,0,0,0.2);
    animation: modalIn 0.18s ease;
  }
  @keyframes modalIn { from { transform: scale(0.95); opacity: 0; } to { transform: scale(1); opacity: 1; } }
  .modal-close {
    position: absolute; top: 18px; right: 18px;
    width: 30px; height: 30px; border-radius: 50%;
    border: 1px solid var(--border); background: var(--bg);
    cursor: pointer; font-size: 16px; display: flex; align-items: center; justify-content: center;
    color: var(--text2); transition: background 0.12s;
  }
  .modal-close:hover { background: #eee; }
  .modal-emoji { font-size: 44px; margin-bottom: 10px; display: block; }
  .modal-name  { font-family: 'Playfair Display', serif; font-size: 24px; font-weight: 600; margin-bottom: 4px; }
  .modal-type  { font-size: 13px; color: var(--text2); margin-bottom: 16px; }
  .detail-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 16px; }
  .detail-box  {
    background: var(--bg); border-radius: 10px; padding: 12px;
  }
  .detail-box-label { font-size: 10px; color: var(--text3); text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px; }
  .detail-box-value { font-size: 15px; font-weight: 500; color: var(--text); }
  .detail-box-sub   { font-size: 11px; color: var(--text2); margin-top: 2px; }
  .modal-tip {
    background: var(--amber-light);
    border-left: 3px solid var(--amber);
    border-radius: 0 10px 10px 0;
    padding: 10px 14px;
    font-size: 13px; color: #6B4C0A; line-height: 1.6;
  }

  /* ── Generate page ── */
  .generate-card {
    background: var(--card-bg); border-radius: var(--radius);
    border: 1px solid var(--border); padding: 32px;
    max-width: 600px; box-shadow: var(--shadow);
    margin-bottom: 24px;
  }
  .generate-title { font-family: 'Playfair Display', serif; font-size: 22px; font-weight: 600; margin-bottom: 8px; }
  .generate-desc  { font-size: 14px; color: var(--text2); line-height: 1.6; margin-bottom: 24px; }
  .selected-list  { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 24px; }
  .selected-pill  {
    background: var(--green-light); color: var(--green-dark);
    border-radius: 20px; padding: 4px 12px; font-size: 13px; font-weight: 500;
    display: flex; align-items: center; gap: 6px;
  }
  .gen-btn {
    display: inline-flex; align-items: center; gap: 10px;
    padding: 14px 28px; background: var(--green);
    color: white; border: none; border-radius: 10px;
    font-size: 15px; font-weight: 500; cursor: pointer;
    transition: background 0.15s; font-family: inherit;
  }
  .gen-btn:hover { background: var(--green-dark); }
  .gen-btn:disabled { background: #ccc; cursor: not-allowed; }
  .gen-btn .spinner { display: none; width: 16px; height: 16px; border: 2px solid rgba(255,255,255,0.4);
                      border-top-color: white; border-radius: 50%; animation: spin 0.7s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }

  .legend-row { display: flex; gap: 20px; flex-wrap: wrap; margin-bottom: 24px; }
  .legend-item { display: flex; align-items: center; gap: 7px; font-size: 13px; color: var(--text2); }
  .legend-dot  { width: 12px; height: 12px; border-radius: 3px; flex-shrink: 0; }

  .toast {
    position: fixed; bottom: 28px; right: 28px;
    background: var(--text); color: white;
    padding: 12px 20px; border-radius: 10px;
    font-size: 14px; opacity: 0; pointer-events: none;
    transition: opacity 0.2s; z-index: 9999;
  }
  .toast.show { opacity: 1; }

  .empty-state { text-align: center; padding: 60px 20px; color: var(--text3); }
  .empty-state .empty-icon { font-size: 48px; margin-bottom: 12px; }
  .empty-state p { font-size: 15px; }
</style>
</head>
<body>

<div class="layout">

  <!-- Sidebar -->
  <aside class="sidebar">
    <div class="sidebar-header">
      <div class="sidebar-logo">🌱 DC Garden<br>Planting Calendar</div>
      <div class="sidebar-sub">Zone 7a · Washington DC</div>
    </div>
    <nav class="sidebar-nav">
      <div class="nav-section">Views</div>
      <button class="nav-item active" onclick="showPage('plants')" id="nav-plants">
        <span class="nav-icon">🪴</span> Select Plants
      </button>
      <button class="nav-item" onclick="showPage('calendar')" id="nav-calendar">
        <span class="nav-icon">📅</span> Planting Calendar
      </button>
      <div class="nav-section" style="margin-top:8px">Export</div>
      <button class="nav-item" onclick="showPage('generate')" id="nav-generate">
        <span class="nav-icon">📄</span> Generate PDF
      </button>
    </nav>
    <div class="sidebar-footer">
      <div class="zone-badge">
        <strong>DC Growing Info</strong>
        Last frost: ~Apr 15<br>
        First frost: ~Nov 1<br>
        ~198 frost-free days
      </div>
    </div>
  </aside>

  <!-- Main -->
  <main class="main">

    <!-- ── Plants page ── -->
    <div class="page active" id="page-plants">
      <div class="page-header">
        <div class="page-title">Select Your Plants</div>
        <div class="page-desc">Click tiles to add or remove plants from your garden calendar.</div>
      </div>

      <div class="stats-row">
        <div class="stat-card">
          <div class="stat-label">Selected</div>
          <div class="stat-value" id="stat-selected">8</div>
          <div class="stat-sub">of {{ plants|length }} plants</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">Indoor starts</div>
          <div class="stat-value" id="stat-indoor">—</div>
          <div class="stat-sub">events</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">Direct sow</div>
          <div class="stat-value" id="stat-outdoor">—</div>
          <div class="stat-sub">events</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">Season span</div>
          <div class="stat-value" id="stat-span">—</div>
          <div class="stat-sub">months active</div>
        </div>
      </div>

      <div class="filter-row">
        <button class="filter-btn active" onclick="filterCat(this,'all')">All</button>
        {% for cat_id, cat in categories.items() %}
        <button class="filter-btn" onclick="filterCat(this,'{{ cat_id }}')">{{ cat.label }}</button>
        {% endfor %}
        <div class="select-actions">
          <button class="link-btn" onclick="selectAll()">Select all</button>
          <button class="link-btn" onclick="selectNone()">Clear all</button>
        </div>
      </div>

      <div class="plants-grid" id="plants-grid">
        {% for p in plants %}
        <div class="plant-tile {% if loop.index <= 8 %}selected{% endif %}"
             id="tile-{{ p.id }}" data-id="{{ p.id }}" data-cat="{{ p.category }}"
             onclick="togglePlant('{{ p.id }}')">
          <div class="tile-check">✓</div>
          <span class="tile-emoji">{{ p.emoji }}</span>
          <div class="tile-name">{{ p.name }}</div>
          <div class="tile-cat">{{ categories[p.category].label }}</div>
          <div class="tile-badges">
            {% if p.indoor_start %}<span class="tile-badge badge-indoor">🏠 {{ p.indoor_start }}</span>{% endif %}
            {% if p.outdoor_direct %}<span class="tile-badge badge-outdoor">🌤 {{ p.outdoor_direct }}</span>{% endif %}
          </div>
        </div>
        {% endfor %}
      </div>
    </div>

    <!-- ── Calendar page ── -->
    <div class="page" id="page-calendar">
      <div class="page-header">
        <div class="page-title">Planting Calendar</div>
        <div class="page-desc">Your personalized month-by-month planting schedule.</div>
      </div>

      <div class="legend-row">
        <div class="legend-item"><div class="legend-dot" style="background:var(--green)"></div> Start indoors</div>
        <div class="legend-item"><div class="legend-dot" style="background:var(--blue)"></div> Direct sow outdoors</div>
        <div class="legend-item"><div class="legend-dot" style="background:var(--amber)"></div> This month</div>
      </div>

      <div id="calendar-content"></div>
    </div>

    <!-- ── Generate page ── -->
    <div class="page" id="page-generate">
      <div class="page-header">
        <div class="page-title">Generate PDF Calendar</div>
        <div class="page-desc">Download a beautifully formatted, printable PDF of your planting calendar.</div>
      </div>

      <div class="generate-card">
        <div class="generate-title">Your selected plants</div>
        <div class="generate-desc">
          The PDF will include month-by-month planting cards with sowing dates, depth,
          spacing, germination times, and growing tips — plus a full quick-reference table.
        </div>
        <div class="selected-list" id="gen-plant-list"></div>
        <button class="gen-btn" id="gen-btn" onclick="downloadPDF()">
          <span>📄</span>
          <span id="gen-btn-text">Download PDF Calendar</span>
          <div class="spinner" id="gen-spinner"></div>
        </button>
      </div>

      <div class="generate-card" style="background:var(--green-light); border-color: rgba(29,158,117,0.2)">
        <div class="generate-title" style="font-size:16px">What's included in the PDF</div>
        <div style="margin-top:12px; display:flex; flex-direction:column; gap:8px; font-size:14px; color:var(--green-dark)">
          <div>📅 Month-by-month planting cards (February – June)</div>
          <div>🏠 Indoor start dates with transplant schedule</div>
          <div>🌤 Direct sow outdoor dates</div>
          <div>📏 Planting depth &amp; spacing for each plant</div>
          <div>🌱 Germination time ranges</div>
          <div>💡 DC-specific growing tips per plant</div>
          <div>📋 Full quick-reference table at the end</div>
        </div>
      </div>
    </div>

  </main>
</div>

<!-- Modal -->
<div class="modal-overlay" id="modal" onclick="closeModal(event)">
  <div class="modal">
    <button class="modal-close" onclick="closeModal()">×</button>
    <span class="modal-emoji" id="m-emoji"></span>
    <div class="modal-name"  id="m-name"></div>
    <div class="modal-type"  id="m-type"></div>
    <div class="detail-grid" id="m-grid"></div>
    <div class="modal-tip"   id="m-tip"></div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script>
const PLANTS = {{ plants_json|safe }};
const MONTHS_FULL = ["January","February","March","April","May","June",
                     "July","August","September","October","November","December"];
const MONTH_ABBR  = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const TODAY_M     = {{ today_month }};

let selected = new Set(PLANTS.slice(0,8).map(p=>p.id));
let currentFilter = 'all';

function monthNum(s) {
  if (!s) return 99;
  const i = MONTH_ABBR.indexOf(s.substring(0,3));
  return i >= 0 ? i+1 : 99;
}

function updateStats() {
  const sel = PLANTS.filter(p=>selected.has(p.id));
  let indoor=0, outdoor=0, months=new Set();
  sel.forEach(p=>{
    if(p.indoor_start){indoor++; months.add(monthNum(p.indoor_start));}
    if(p.outdoor_direct){outdoor++; months.add(monthNum(p.outdoor_direct));}
  });
  document.getElementById('stat-selected').textContent = sel.length;
  document.getElementById('stat-indoor').textContent   = indoor;
  document.getElementById('stat-outdoor').textContent  = outdoor;
  document.getElementById('stat-span').textContent     = months.size || '—';
}

function togglePlant(id) {
  const tile = document.getElementById('tile-'+id);
  if (selected.has(id)) { selected.delete(id); tile.classList.remove('selected'); }
  else                   { selected.add(id);    tile.classList.add('selected'); }
  updateStats();
}

function filterCat(btn, cat) {
  document.querySelectorAll('.filter-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  currentFilter = cat;
  document.querySelectorAll('.plant-tile').forEach(tile=>{
    tile.style.display = (cat==='all' || tile.dataset.cat===cat) ? '' : 'none';
  });
}

function selectAll() {
  PLANTS.forEach(p=>{
    if(currentFilter==='all'||p.category===currentFilter){
      selected.add(p.id);
      document.getElementById('tile-'+p.id).classList.add('selected');
    }
  });
  updateStats();
}

function selectNone() {
  PLANTS.forEach(p=>{
    if(currentFilter==='all'||p.category===currentFilter){
      selected.delete(p.id);
      document.getElementById('tile-'+p.id).classList.remove('selected');
    }
  });
  updateStats();
}

function buildCalendar() {
  const sel = PLANTS.filter(p=>selected.has(p.id));
  const events = {};
  sel.forEach(p=>{
    if(p.indoor_start){const m=monthNum(p.indoor_start);(events[m]=events[m]||[]).push({plant:p,type:'indoor'});}
    if(p.outdoor_direct){const m=monthNum(p.outdoor_direct);(events[m]=events[m]||[]).push({plant:p,type:'outdoor'});}
  });

  const months = Object.keys(events).map(Number).filter(m=>m<=7).sort((a,b)=>a-b);
  let html='';
  if(months.length===0){
    html='<div class="empty-state"><div class="empty-icon">🌿</div><p>No plants selected.<br>Go to "Select Plants" to add some!</p></div>';
  } else {
    months.forEach(mn=>{
      const evs = events[mn].sort((a,b)=>{
        const da = monthNum(a.type==='indoor'?a.plant.indoor_start:a.plant.outdoor_direct);
        const db = monthNum(b.type==='indoor'?b.plant.indoor_start:b.plant.outdoor_direct);
        return da-db || a.plant.name.localeCompare(b.plant.name);
      });
      html += `<div class="month-section">
        <div class="month-header">
          <div class="month-name">${MONTHS_FULL[mn-1]}</div>
          <div class="month-line"></div>
          <div class="month-count">${evs.length} event${evs.length!==1?'s':''}</div>
        </div>
        <div class="events-grid">`;
      evs.forEach(ev=>{
        const p=ev.plant, isIn=ev.type==='indoor';
        const dateStr=isIn?p.indoor_start:p.outdoor_direct;
        const isNow = mn===TODAY_M;
        html+=`<div class="event-card ${isIn?'':'outdoor'} ${isNow?'this-month':''}" onclick="showDetail('${p.id}','${ev.type}')">
          <div>
            <span class="event-type-badge ${isIn?'badge-in':'badge-out'}">${isIn?'🏠 Indoors':'🌤 Direct sow'}</span>
            ${isNow?'<span class="event-type-badge badge-now">This month</span>':''}
          </div>
          <div class="event-plant">${p.emoji} ${p.name}</div>
          <div class="event-date">Sow: <strong>${dateStr}</strong>${isIn&&p.transplant?' · Transplant: '+p.transplant:''}</div>
          <div class="event-meta">
            <span>📏 ${p.depth}</span>
            <span>↔ ${p.spacing}</span>
            <span>🌱 ${p.germ}</span>
            <span>☀ ${p.sun}</span>
          </div>
        </div>`;
      });
      html+='</div></div>';
    });
  }
  document.getElementById('calendar-content').innerHTML = html;
}

function buildGenPage() {
  const sel = PLANTS.filter(p=>selected.has(p.id));
  const list = sel.map(p=>`<div class="selected-pill">${p.emoji} ${p.name}</div>`).join('');
  document.getElementById('gen-plant-list').innerHTML = list||'<span style="color:var(--text3);font-size:14px">No plants selected</span>';
}

function showPage(name) {
  document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n=>n.classList.remove('active'));
  document.getElementById('page-'+name).classList.add('active');
  document.getElementById('nav-'+name).classList.add('active');
  if(name==='calendar') buildCalendar();
  if(name==='generate') buildGenPage();
}

function showDetail(plantId, type) {
  const p = PLANTS.find(x=>x.id===plantId);
  if(!p) return;
  const isIn  = type==='indoor';
  const date  = isIn ? p.indoor_start : p.outdoor_direct;
  document.getElementById('m-emoji').textContent = p.emoji;
  document.getElementById('m-name').textContent  = p.name;
  document.getElementById('m-type').innerHTML    = `<span class="event-type-badge ${isIn?'badge-in':'badge-out'}">${isIn?'🏠 Start indoors':'🌤 Direct sow outdoors'}</span>`;
  document.getElementById('m-tip').innerHTML     = `<strong>Tip:</strong> ${p.tip}`;
  const transplantRow = isIn && p.transplant
    ? `<div class="detail-box"><div class="detail-box-label">Transplant</div><div class="detail-box-value">${p.transplant}</div></div>`
    : `<div class="detail-box"><div class="detail-box-label">Sun</div><div class="detail-box-value">${p.sun}</div><div class="detail-box-sub">${p.water} water</div></div>`;
  document.getElementById('m-grid').innerHTML = `
    <div class="detail-box"><div class="detail-box-label">Sow date</div><div class="detail-box-value">${date}</div></div>
    <div class="detail-box"><div class="detail-box-label">Germination</div><div class="detail-box-value">${p.germ}</div><div class="detail-box-sub">after planting</div></div>
    <div class="detail-box"><div class="detail-box-label">Depth</div><div class="detail-box-value">${p.depth}</div></div>
    <div class="detail-box"><div class="detail-box-label">Spacing</div><div class="detail-box-value" style="font-size:13px">${p.spacing}</div></div>
    ${transplantRow}
  `;
  document.getElementById('modal').classList.add('open');
}

function closeModal(e) {
  if(!e || e.target.id==='modal') document.getElementById('modal').classList.remove('open');
}

function showToast(msg) {
  const t=document.getElementById('toast');
  t.textContent=msg; t.classList.add('show');
  setTimeout(()=>t.classList.remove('show'), 2800);
}

async function downloadPDF() {
  if(selected.size===0){ showToast('Please select at least one plant first.'); return; }
  const btn=document.getElementById('gen-btn');
  const txt=document.getElementById('gen-btn-text');
  const spin=document.getElementById('gen-spinner');
  btn.disabled=true; txt.textContent='Generating...'; spin.style.display='block';
  try {
    const resp = await fetch('/generate_pdf', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({ids: [...selected]})
    });
    if(!resp.ok) throw new Error('Server error');
    const blob = await resp.blob();
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href=url; a.download='DC_Garden_Calendar.pdf'; a.click();
    URL.revokeObjectURL(url);
    showToast('✅ PDF downloaded successfully!');
  } catch(err) {
    showToast('❌ Error generating PDF. Please try again.');
  } finally {
    btn.disabled=false; txt.textContent='Download PDF Calendar'; spin.style.display='none';
  }
}

// Init
updateStats();
</script>
</body>
</html>
"""

# ── Flask app ─────────────────────────────────────────────────────────────────
app = Flask(__name__)

@app.route("/")
def index():
    return render_template_string(
        HTML,
        plants=PLANTS,
        plants_json=json.dumps(PLANTS),
        categories=CATEGORIES,
        today_month=datetime.now().month,
    )

@app.route("/generate_pdf", methods=["POST"])
def generate_pdf_route():
    data = request.get_json(force=True)
    ids  = data.get("ids", [p["id"] for p in PLANTS])
    buf  = generate_pdf(ids)
    return send_file(
        buf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="DC_Garden_Calendar.pdf",
    )

# ── Main ──────────────────────────────────────────────────────────────────────
def open_browser():
    import time
    time.sleep(0.9)
    webbrowser.open("http://localhost:5050")

if __name__ == "__main__":
    port = 5050
    print()
    print("  🌱  DC Garden Planting Calendar")
    print("  ─────────────────────────────────────")
    print(f"  Open your browser to:  http://localhost:{port}")
    print("  Press Ctrl+C to quit.")
    print()
    threading.Thread(target=open_browser, daemon=True).start()
    app.run(host="0.0.0.0", port=port, debug=False)
