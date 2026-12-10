"""Build the two-page memo (DOCX, plain Word style) and convert it to PDF with LibreOffice."""
import subprocess
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

import os
DIR = os.path.abspath(os.environ.get("BURNMAP_OUT", "outputs"))   # set BURNMAP_OUT to write somewhere else
os.makedirs(DIR, exist_ok=True)
NAME = "Melesky_Burn_or_Harvest_memo"

TITLE = "Burn or Harvest? Straw burning in Sangrur, Punjab, after the 2025 rice harvest"
SUB = ["Landon Melesky, M.S. Geography, Texas A&M University", "Prepared for Nirvana Carbon Solutions, December 2026"]

SECTIONS = [
    ("Summary", [
        "About 30 % of the rice land in my 10 x 10 km block of Sangrur, roughly 2,650 of its 8,850 hectares, was burned "
        "after the 2025 harvest. The check sample is small, so the true share could reasonably be anywhere from 20 to 47 %.",
        "The satellite record alone shows less. Sentinel-2 imaged fresh char, the black residue left by a straw fire, on "
        "12 % of the rice land (1,028 ha). Char stays visible for only a day or two before the field is tilled, and clear "
        "images come only every few days, so many burns happen between images. The 12 % is therefore a minimum, not the "
        "total.",
        "For straw supply, this means roughly a third of the rice land in this block burned straw that could have been "
        "collected, not an eighth. This is one block in one season, not a district figure. "
        "Percentages are of rice land.",
    ]),
    ("How confident I am", [
        "To test the map, I drew 60 fields at random, 30 the map called burned and 30 it called harvested only, and "
        "judged each by eye without knowing its class. It is a blind check of "
        "the same imagery, not a field survey.",
        "Where the map says burned, it is reliable. All 29 of those fields that I could judge looked burned, which puts "
        "the share of correct burned calls at 88 to 100 % (95 % confidence). If you visited ten fields the map calls "
        "burned, I would expect nine or ten to show signs of burning. The map's weakness is the opposite error: of the 24 "
        "harvested-only fields I could judge, 5 also looked burned. They had darkened, just not past my rule's threshold.",
        "The headline figure adds back the burns the map missed. The "
        "fields the map called harvested only make up 88 % of the rice land, and in my check about one in five of them (5 "
        "of 24) had in fact burned. The 12 % the map caught plus one fifth of the remaining 88 % gives about 30 %. Because "
        "that one-in-five rests on only 24 fields, the true rate could plausibly be anywhere from 9 % to 41 %, and that is "
        "where the range of 20 to 47 % comes from.",
        "Two other satellite signals point the same way. Landsat 8 and 9 pass over on different days from Sentinel-2 and "
        "caught char on 305 more fields, which raises the minimum from 12 % to 14 %. And a burned field keeps a lasting "
        "sign: with its straw gone, it reflects less near-infrared light than other harvested fields for weeks. Two to "
        "six weeks after harvest, 35 % of the rice land passes my cut-off on a burn index built from red and near-infrared. "
        "Baling also clears straw, so some of those "
        "fields were baled rather than burned, and 35 % is best read as an upper limit.",
    ]),
    ("The study block and the map (Figure 1)", [
        "To pick a block, I slid a 10 x 10 km window across Sangrur district (about 2,900 square km) in 5 km steps, giving "
        "50 positions inside it, and counted NASA fire detections in each (Figure 1c). I wanted many detections, so the "
        "fire comparison has enough points, and mostly farmland, so the map is about fields, not villages and roads. The study block has the second-most detections, 60, all between 13 October and 11 November "
        "2025, and the most cropland of the three busiest windows: 93.5 %, against 91 % for the one window with more "
        "detections (72; Esri 2023 land cover).",
    ]),
    ("How the map tells burning from harvest (Figure 2)", [
        "After harvest a field is covered in loose straw, which is bright in the shortwave infrared (SWIR), the part of "
        "the spectrum sensitive to moisture and char. A burned field is covered in dark char that reflects about equally "
        "in Sentinel-2's two SWIR bands. Tilled soil also reflects equally in both bands "
        "but is much brighter, and wet soil is darker in the longer band. The rule therefore looks for a field that is "
        "dark and flat in SWIR after its own harvest.",
        "I used every Sentinel-2 image from 1 September, while the "
        "rice was still green, to 10 December, a month after the last fire detection (Microsoft Planetary Computer; 33 "
        "clear dates; Figure 2). I divided the block into 12,753 field-sized patches (median 0.65 ha). A patch counts "
        "as rice if it was densely green over 10 September to 5 October (median NDVI, a greenness index, of at least 0.65) and bare by 30 "
        "November. It counts as burned if, between its harvest and 25 November, it was bare (NDVI below 0.30), dark (band "
        "11 below 0.15) and flat (NBR2 below 0.05, meaning band 12 is nearly as bright as band 11).",
        "Burns are counted from 15 October to 25 November, the weeks that hold the harvest and every fire detection but "
        "one (fires peaked from 31 October to 4 November). Looking outside that window finds little. Searching every date "
        "after each field's harvest adds no burns before 15 October and 32 fields (0.3 % of rice patches) that first turn "
        "dark between 27 November and 9 December, after the last fire detection. These could be late burns or wet soil, "
        "so I leave them out of the count. Shifting the window two weeks either way moves the "
        "burned share of rice patches only from 11 % to between 10.4 and 11.2 %, so the dates do not drive the result. "
        "The darkness threshold matters more: 0.13 or 0.17 instead of 0.15 gives 5 or 17 %, which is why I checked the "
        "map by eye.",
    ]),
    ("What NASA fire detections can and cannot confirm (Figure 3)", [
        "NASA's VIIRS satellites recorded 60 daytime fire detections in the block. They are useful for timing but too "
        "coarse to confirm individual fields. Each detection is a 375 m pixel touching about 30 of my patches, so "
        "almost any fire point has a burned field nearby: 57 of the 60 do, but so do 93 % of random points in "
        "rice land. From the map's side, 254 of the 1,223 burned fields (21 %) have a fire "
        "point within 375 m, the same rate as harvested fields (20 %). Only 5 of the 60 points fall on a patch "
        "I called burned (54 on harvested, 1 on non-rice), close to the 6 or 7 expected by chance.",
        "Timing is where the two sources agree. Of 339 pairs of a fire point and a nearby burned field, 71 % show "
        "the field turning black 0 to 6 days after the fire, against 51 % (95 % range 42 to 60 %) when the fire dates are "
        "shuffled. VIIRS also misses fires between passes or under smoke, and flags other hot spots."
    ]),
    ("What did not work", [
        "The standard burn index. I began with the Normalized Burn Ratio (NBR) and its before-and-after change (dNBR). "
        "Burned and harvested fields both fell to about -0.2 by mid-November, and the dNBR threshold of 0.1 used by "
        "Arbain and Imasu (2025, Sensors 25:5588) classed 99.7 % of my harvested-only fields as burned. NBR mainly "
        "measures the loss of green plants, which harvest causes too, so I replaced it with the SWIR test above.",
        "Each field's darkest date. For 5,110 fields it was 18 October, before harvest, so I test only later dates.",
        "The standard cloud mask. It missed clouds on 2 November and smoke haze from 23 October to 19 November, so I added "
        "a 1 km buffer around detected cloud and dropped mostly cloudy dates.",
        "Sentinel-1 radar. Radar sees through cloud, and burned fields were 1.5 dB lower in VH on 2 November, but the two "
        "groups already differed before any burning, so it could not be credited to fire.",
    ]),
    ("Where the map is weakest", [
        "The largest gap is in time: no usable Sentinel-2 image exists between 26 October and 1 November, a week that "
        "holds 25 of the 60 fire detections, so fields that burned then and were tilled before the next clear image are "
        "missed. The map is also less reliable for small patches along field edges, roads and villages, where 10 m pixels "
        "mix surfaces, and under the cloud shadow the mask missed on 2 November. In another state the darkness threshold "
        "would need recalibrating for local soil colour and haze, and the rice test and dates assume Punjab's crop calendar.",
        "I am least sure of the burned share, about 30 % (20 to 47 %); field visits or near-daily imagery would narrow it.",
    ]),
    ("Sources and code", [
        "Walker (2024, Remote Sensing 16:342) tested eight indices, including NBR, against 62 burned and 212 "
        "tilled-unburned plots ground-checked in Punjab in 2019: burned and tilled fields looked alike after two or three "
        "days, and with every image mapped by hand Sentinel-2 still missed 72 % of known burns. Liu et al. (2019, "
        "Environ. Res. Commun. 1:011007) used a hybrid MODIS-Landsat NBR method for Punjab and Haryana, tested against a "
        "2016 village survey (r = 0.67; burned share 26 % low), and note that NBR mixes up harvest and burning.",
        "Code: github.com/landon2199/punjab-burn-or-harvest. Time spent: about 5 hours, plus AI tools for code and drafting.",
    ]),
]
REPO = "https://github.com/landon2199/punjab-burn-or-harvest"


def add_link(par, url, text):
    """Append a clickable hyperlink (blue, underlined) to a python-docx paragraph."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    rid = par.part.relate_to(url, RT.HYPERLINK, is_external=True)
    h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid)
    r = OxmlElement("w:r"); pr = OxmlElement("w:rPr")
    c = OxmlElement("w:color"); c.set(qn("w:val"), "0563C1"); pr.append(c)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); pr.append(u)
    r.append(pr); tx = OxmlElement("w:t"); tx.text = text; r.append(tx); h.append(r)
    par._p.append(h)


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Inches(0.75))
    st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
    st.paragraph_format.space_after = Pt(2.5); st.paragraph_format.space_before = Pt(0)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(TITLE); r.bold = True; r.font.size = Pt(14)
    for s in SUB:
        p = doc.add_paragraph(s); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(0)
    doc.paragraphs[-1].paragraph_format.space_after = Pt(6)
    gap = False
    for head, paras in SECTIONS:
        h = doc.add_paragraph(); h.paragraph_format.space_after = Pt(2); h.paragraph_format.keep_with_next = True
        rr = h.add_run(head); rr.bold = True; rr.font.size = Pt(11.5)
        for t in paras:
            if isinstance(t, tuple):   # ("TABLE", rows): plain Table Grid, bold header, 10 pt
                rows = t[1]; tb = doc.add_table(rows=len(rows), cols=len(rows[0])); tb.style = "Table Grid"
                from docx.oxml import OxmlElement; from docx.oxml.ns import qn
                lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tb._tbl.tblPr.append(lay)
                widths = [Inches(3.5), Inches(1.2), Inches(1.0), Inches(1.2)]
                for ci, w in enumerate(widths):
                    tb.columns[ci].width = w
                    for cell in tb.columns[ci].cells: cell.width = w
                for ri, row in enumerate(rows):
                    for ci, val in enumerate(row):
                        cell = tb.cell(ri, ci); cell.text = ""; run = cell.paragraphs[0].add_run(val)
                        run.font.size = Pt(10); run.bold = ri == 0
                        cell.paragraphs[0].paragraph_format.space_after = Pt(0)
                gap = True
            elif t.startswith("Code: "):   # real hyperlink, so the link is clickable in the DOCX and the PDF
                shown = REPO.split("//")[1]
                q = doc.add_paragraph("Code: "); add_link(q, REPO, shown); q.add_run(t[len("Code: " + shown):])
            else:
                q = doc.add_paragraph(t.replace(" %", " %"))   # keep % with its number
                if gap: q.paragraph_format.space_before = Pt(6); gap = False
    # figure pages after the two-page memo: (file, width in inches, page break before)
    from docx.enum.text import WD_BREAK
    FIG = DIR + "/figures/"
    for name, w, brk in [("fig1_map.png", 7.0, True), ("fig2_burned_vs_harvested.png", 7.0, True), ("fig3_firms.png", 7.0, False)]:
        q = doc.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER; q.paragraph_format.space_after = Pt(10)
        if brk: q.add_run().add_break(WD_BREAK.PAGE)
        q.add_run().add_picture(FIG + name, width=Inches(w))
    cp = doc.core_properties
    cp.author = cp.last_modified_by = "Landon Melesky"; cp.title = TITLE
    cp.comments = cp.subject = cp.keywords = cp.category = ""; cp.revision = 1
    path = f"{DIR}\\{NAME}.docx"; doc.save(path)
    import os, tempfile, pymupdf
    tmp = tempfile.mkdtemp()   # convert outside the folder so a PDF left open in a viewer cannot block the build
    subprocess.run([r"C:\Program Files\LibreOffice\program\soffice.exe", "--headless", "--convert-to", "pdf", "--outdir", tmp, path],
                   check=True, capture_output=True)
    pdf = path[:-5] + ".pdf"; d = pymupdf.open(os.path.join(tmp, NAME + ".pdf"))   # author rule: no tool names in the PDF metadata
    d.set_metadata({"title": TITLE, "author": "Landon Melesky", "creator": "Landon Melesky", "producer": "Landon Melesky",
                    "subject": "", "keywords": ""})
    d.save(os.path.join(tmp, "out.pdf"), garbage=3, deflate=True); d.close()
    try:
        os.replace(os.path.join(tmp, "out.pdf"), pdf)
    except PermissionError:
        raise SystemExit("PDF is open in a viewer; close it and rerun. New version waiting at " + os.path.join(tmp, "out.pdf"))
    return path

if __name__ == "__main__":
    print(build())
