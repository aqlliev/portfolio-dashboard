"""
pattern_fills.py - gives the deck's bar charts the hatched / dotted look of the design reference.

    python slides/pattern_fills.py        (run after: node slides/build_slides.js)

pptxgenjs can only write solid colours, so this script edits the chart XML inside slides.pptx:
  Korea bars -> diagonal hatch, US bars -> dots, white bars -> black outline.
Patterned bars get their value labels on small white tags so the numbers stay readable.
"""
import re
import zipfile
from pathlib import Path

DECK = Path(__file__).parent / "slides.pptx"
PATTERN = {"Korea": "dkUpDiag", "Korea tech": "dkUpDiag", "Others": "dkUpDiag",
           "USA": "pct40", "US tech": "pct40", "Moves less than the market": "pct40"}
OUTLINE_ONLY = {"S&amp;P 500"}
LN = '<a:ln w="9525"><a:solidFill><a:srgbClr val="111111"/></a:solidFill></a:ln>'
TAG = ('<c:spPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill>'
       '<a:ln w="6350"><a:solidFill><a:srgbClr val="111111"/></a:solidFill></a:ln></c:spPr>')


def hide_tiny_labels(ser):
    """On horizontal bar charts, a value tag wider than its bar would cover the axis label: drop that tag."""
    vals = [float(v) for v in re.findall(r"<c:pt idx=\"\d+\"><c:v>(-?[\d.]+)</c:v>", ser.split("<c:val>")[1])]
    top = max(vals) if vals else 0
    tiny = [i for i, v in enumerate(vals) if 0 < v < 0.07 * top]
    if not tiny:
        return ser
    dl = "".join(f'<c:dLbl><c:idx val="{i}"/><c:delete val="1"/></c:dLbl>' for i in tiny)
    return ser.replace("<c:dLbls>", "<c:dLbls>" + dl, 1)


def restyle_series(ser, horizontal=False):
    name = re.search(r"<c:tx>.*?<c:v>(.*?)</c:v>", ser, re.S)
    if not name or "<c:barDir" in ser:
        return ser
    name = name.group(1)
    fill = re.search(r"<c:spPr><a:solidFill><a:srgbClr val=\"[0-9A-F]{6}\"/></a:solidFill>", ser)
    if not fill:
        return ser
    if name in PATTERN:
        new = (f'<c:spPr><a:pattFill prst="{PATTERN[name]}"><a:fgClr><a:srgbClr val="111111"/></a:fgClr>'
               f'<a:bgClr><a:srgbClr val="FFFFFF"/></a:bgClr></a:pattFill>{LN}')
        ser = ser.replace(fill.group(0), new, 1)
        # value labels on white tags, black text
        ser = re.sub(r"(<c:dLbls>.*?)(<c:txPr>)", lambda m: m.group(1) + TAG + m.group(2), ser, count=1, flags=re.S)
        ser = re.sub(r"(<c:dLbls>.*?<c:txPr>.*?)<a:srgbClr val=\"FFFFFF\"/>", r'\1<a:srgbClr val="111111"/>', ser,
                     count=1, flags=re.S)
        if horizontal:
            ser = hide_tiny_labels(ser)
    elif name in OUTLINE_ONLY:
        ser = ser.replace(fill.group(0), fill.group(0) + LN, 1)
    return ser


def main():
    src = zipfile.ZipFile(DECK)
    items = [(i, src.read(i.filename)) for i in src.infolist()]
    src.close()
    changed = 0
    with zipfile.ZipFile(DECK, "w", zipfile.ZIP_DEFLATED) as out:
        for info, data in items:
            if re.match(r"ppt/charts/chart\d+\.xml$", info.filename) and b"<c:barChart>" in data:
                xml = data.decode("utf-8")
                bar = re.search(r"<c:barChart>.*?</c:barChart>", xml, re.S)
                horizontal = '<c:barDir val="bar"/>' in bar.group(0)
                block = re.sub(r"<c:ser>.*?</c:ser>", lambda m: restyle_series(m.group(0), horizontal), bar.group(0),
                               flags=re.S)
                if block != bar.group(0):
                    changed += 1
                data = xml.replace(bar.group(0), block).encode("utf-8")
            out.writestr(info, data)
    print(f"patterned {changed} charts in {DECK.name}")


if __name__ == "__main__":
    main()
