import subprocess
import tempfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from lxml import html


ROOT = Path(__file__).resolve().parent
SOURCE = html.parse(str(ROOT / 'guide.html'), html.HTMLParser(encoding='utf-8', no_network=True))
INK, BLUE, RUST, GRAY = '142D3E', '14657A', 'A4421C', '405A68'


def line(text, size, height, color=INK, strong=False, before=0):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.line_spacing = Pt(height)
    run = paragraph.add_run(text)
    run.font.name = 'Noto Sans CJK SC'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), run.font.name)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    run.bold = strong
    return paragraph


def content(path):
    return SOURCE.xpath(path)[0].text_content().strip()


document = Document()
document.core_properties.author = ''
document.core_properties.last_modified_by = ''
document.core_properties.comments = ''
page = document.sections[0]
page.page_width, page.page_height = Mm(210), Mm(297)
page.left_margin = page.right_margin = Mm(16)
page.top_margin = page.bottom_margin = Mm(14)
line('　｜　'.join(item.text for item in SOURCE.xpath('//header/span')), 9, 15, BLUE, True)
line(content('//h1'), 20, 32, INK, True, 4)
line(content('//p[1]'), 11, 18, RUST, True, 6)
line(content('//p[2]'), 10.5, 17, INK, before=6)
for block in SOURCE.xpath('//section'):
    title = block.find('h2')
    line(title.text + '　/　' + title.findtext('small'), 11.3, 20, BLUE, True, 9)
    line(block.find('div').text_content(), 10.5, 17)
document.add_picture(str(ROOT / 'assignments.png'), width=Mm(162))
document.paragraphs[-1].alignment = 1
document.paragraphs[-1].paragraph_format.space_before = Pt(9)
document.paragraphs[-1].paragraph_format.space_after = Pt(0)
line(content('//figcaption'), 9.6, 15, GRAY, before=4)
line(content('//aside').replace('复验范围：', '\n复验范围：'), 9.8, 16, INK, before=9)
line('　｜　'.join(item.text for item in SOURCE.xpath('//footer/span')), 8.5, 14, BLUE, before=8)
with tempfile.TemporaryDirectory() as folder:
    work = Path(folder)
    document.save(work / 'guide.docx')
    subprocess.run(['libreoffice', '-env:UserInstallation=' + (work / 'profile').as_uri(), '--headless',
                    '--convert-to', 'pdf', '--outdir', str(work), str(work / 'guide.docx')],
                   check=True, capture_output=True, timeout=60)
    result = subprocess.check_output(['pdfinfo', str(work / 'guide.pdf')]).decode()
    pages = next(row.split()[-1] for row in result.splitlines() if row.startswith('Pages:'))
    assert pages == '1', pages
    (ROOT / 'guide.pdf').write_bytes((work / 'guide.pdf').read_bytes())
