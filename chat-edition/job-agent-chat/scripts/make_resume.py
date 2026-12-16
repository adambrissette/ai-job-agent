"""Make a one-page resume PDF (and a Word copy) from a JSON file.

    python make_resume.py resume.json [output_folder]

resume.json:
{
  "name": "...", "contact": "phone | email | linkedin | City (open to relocation)",
  "summary": "...",
  "skills": ["Category: item, item"],
  "education": [{"title": "School", "org": "Degree", "location": "City", "dates": "2021 – 2025", "bullets": ["GPA ..."]}],
  "experience": [{"title": "Job title", "org": "Company", "location": "City", "dates": "...", "bullets": ["..."]}],
  "projects":   [{"title": "Project", "org": "Context", "location": "", "dates": "2025", "bullets": ["..."]}],
  "file_name": "Jordan_Lee_Resume_Company"
}
Needs reportlab (PDF) and/or python-docx (Word); makes whichever is available.
"""
import json
import sys
from pathlib import Path


def sections(r):
    return [("Skills", None), ("Education", r.get("education", [])), ("Experience", r.get("experience", [])),
            ("Projects", r.get("projects", []))]


def make_pdf(r, out):
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from xml.sax.saxutils import escape as x

    def build(size):
        st = {
            "name": ParagraphStyle("n", fontName="Times-Bold", fontSize=size * 2.2, leading=size * 2.5, alignment=TA_CENTER),
            "contact": ParagraphStyle("c", fontName="Times-Roman", fontSize=size * 0.9, leading=size * 1.2, alignment=TA_CENTER),
            "h": ParagraphStyle("h", fontName="Times-Roman", fontSize=size * 1.15, leading=size * 1.4, spaceBefore=size * 0.6),
            "b": ParagraphStyle("b", fontName="Times-Roman", fontSize=size, leading=size * 1.25),
            "bi": ParagraphStyle("bi", fontName="Times-Italic", fontSize=size, leading=size * 1.25),
            "bb": ParagraphStyle("bb", fontName="Times-Bold", fontSize=size, leading=size * 1.25),
            "li": ParagraphStyle("li", fontName="Times-Roman", fontSize=size, leading=size * 1.25, leftIndent=12,
                                 bulletIndent=3),
        }
        w = letter[0] - 1.1 * inch
        flow = [Paragraph(x(r["name"]), st["name"]), Paragraph(x(r.get("contact", "")), st["contact"])]
        if r.get("summary"):
            flow += [Spacer(1, 4), Paragraph(x(r["summary"]), st["b"])]

        def row(left, right, ls, rs):
            t = Table([[Paragraph(left, ls), Paragraph(right, ParagraphStyle("r", parent=rs, alignment=2))]],
                      colWidths=[w * 0.72, w * 0.28])
            t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                   ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
            return t

        for title, items in sections(r):
            if title == "Skills":
                if not r.get("skills"):
                    continue
                flow += [Paragraph(title.upper(), st["h"]), HRFlowable(width="100%", thickness=0.7, spaceAfter=2)]
                for s in r["skills"]:
                    label, _, rest = s.partition(":")
                    flow.append(Paragraph(f"<b>{x(label)}</b>:{x(rest)}" if rest else x(s), st["b"]))
                continue
            if not items:
                continue
            flow += [Paragraph(title.upper(), st["h"]), HRFlowable(width="100%", thickness=0.7, spaceAfter=2)]
            for e in items:
                flow.append(row(x(e.get("title", "")), x(e.get("dates", "")), st["bb"], st["b"]))
                if e.get("org") or e.get("location"):
                    flow.append(row(x(e.get("org", "")), x(e.get("location", "")), st["bi"], st["bi"]))
                for b in e.get("bullets", []):
                    flow.append(Paragraph(x(b), st["li"], bulletText="•"))
                flow.append(Spacer(1, size * 0.3))
        return flow

    # shrink the text a little until it fits on one page
    for size in (10.5, 10, 9.6, 9.2, 8.8, 8.4):
        pages = []
        doc = SimpleDocTemplate(str(out), pagesize=letter, leftMargin=0.55 * inch, rightMargin=0.55 * inch,
                                topMargin=0.45 * inch, bottomMargin=0.45 * inch)
        doc.build(build(size), onLaterPages=lambda c, d: pages.append(1))
        if not pages:
            return size
    return size


def make_docx(r, out):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt
    d = Document()
    for s in d.sections:
        s.left_margin = s.right_margin = Inches(0.6)
        s.top_margin = s.bottom_margin = Inches(0.5)
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(10.5)
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(r["name"]); run.bold = True; run.font.size = Pt(22)
    p = d.add_paragraph(r.get("contact", "")); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if r.get("summary"):
        d.add_paragraph(r["summary"])
    for title, items in sections(r):
        if title == "Skills" and r.get("skills"):
            d.add_heading(title, level=2)
            for s in r["skills"]:
                d.add_paragraph(s)
        elif items:
            d.add_heading(title, level=2)
            for e in items:
                p = d.add_paragraph(); p.add_run(f"{e.get('title', '')}").bold = True
                p.add_run(f"\t{e.get('dates', '')}")
                if e.get("org") or e.get("location"):
                    p = d.add_paragraph(); p.add_run(f"{e.get('org', '')}  {e.get('location', '')}").italic = True
                for b in e.get("bullets", []):
                    d.add_paragraph(b, style="List Bullet")
    d.save(str(out))


def main():
    r = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    folder = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(".")
    folder.mkdir(parents=True, exist_ok=True)
    base = folder / (r.get("file_name") or (r["name"].replace(" ", "_") + "_Resume"))
    try:
        size = make_pdf(r, base.with_suffix(".pdf"))
        print(f"PDF: {base.with_suffix('.pdf')} (font {size}pt, one page)")
    except ImportError:
        print("reportlab not available: no PDF")
    try:
        make_docx(r, base.with_suffix(".docx"))
        print(f"Word: {base.with_suffix('.docx')}")
    except ImportError:
        print("python-docx not available: no Word file")


if __name__ == "__main__":
    main()
