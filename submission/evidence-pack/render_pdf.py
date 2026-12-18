"""Render the main evidence report with ReportLab. Run from the repository root."""
from pathlib import Path
import re
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.enums import TA_LEFT

root = Path(__file__).resolve().parent
output = Path('outputs/pdf/CivicLens-Codex-Evidence-Pack.pdf')
output.parent.mkdir(parents=True, exist_ok=True)
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='CivicBody', parent=styles['BodyText'], fontSize=10,
                          leading=14, spaceAfter=5, textColor=colors.HexColor('#20394b')))
styles['Title'].textColor = colors.HexColor('#153449')
styles['Heading2'].textColor = colors.HexColor('#006a68')
styles['Heading2'].keepWithNext = True
doc = SimpleDocTemplate(str(output), pagesize=(8.27*inch, 11.69*inch),
                        rightMargin=0.8*inch, leftMargin=0.8*inch,
                        topMargin=0.8*inch, bottomMargin=0.8*inch,
                        title='CivicLens AI Codex Evidence Pack')
def plain(text):
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1 (\2)', text)
    return escape(text.replace('·',' | ').replace('–','-').replace('°',' degrees'))
story = []
for block in (root/'CODEX-EVIDENCE-PACK.md').read_text().split('\n\n'):
    for line in block.splitlines():
        if not line.strip():
            continue
        if line.startswith('# '):
            story.append(Paragraph(plain(line[2:]), styles['Title']))
            story.append(Spacer(1, 12))
        elif line.startswith('## '):
            story.append(Paragraph(plain(line[3:]), styles['Heading2']))
        else:
            story.append(Paragraph(plain(line.removeprefix('- ')), styles['CivicBody']))
def footer(canvas, document):
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(colors.HexColor('#506878'))
    canvas.drawString(0.8*inch, 0.45*inch, 'CivicLens AI | Evidence Pack')
    canvas.drawRightString(7.47*inch, 0.45*inch, str(document.page))
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(output)
