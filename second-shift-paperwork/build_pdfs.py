#!/usr/bin/env python3
"""
Second Shift — builds every shop document as a print-ready PDF.

Run:  python3 build_pdfs.py
Out:  pdf/Second-Shift-Paperwork.pdf   (all 19 pages, correct page sizes)
      pdf/*.pdf                        (one file per document, for the print shop)

Design rules carried over from the HTML set:
  * black on white only — no ink-heavy fills, so these duplicate onto carbonless books;
  * every box is ruled, every field has a line, nothing relies on colour;
  * A5 forms, A6 warranty card, A4 labels/flyer, A3 posters and price board.
"""

import os
from fpdf import FPDF
import matplotlib

FONT_DIR = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
REG, BOLD = os.path.join(FONT_DIR, "DejaVuSans.ttf"), os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf")
INK = (17, 17, 17)
GREY = (110, 110, 110)
LIGHT = (150, 150, 150)
RULE = (60, 60, 60)

A5 = (148, 210)
A6 = (105, 148)
A4 = (210, 297)
A3 = (297, 420)

from cover_page import cover_pdf


def cover(pdf):
    cover_pdf(pdf, A4, INK, GREY)


SHOP = ["[Shop address], [Ward], Kathmandu", "[98XXXXXXXX]  ·  PAN [XXXXXXXXX]"]


class Doc(FPDF):
    def __init__(self, size):
        super().__init__(orientation="P", unit="mm", format=size)
        self.set_auto_page_break(False)
        self.set_margins(0, 0, 0)
        self.add_font("DV", "", REG)
        self.add_font("DV", "B", BOLD)
        self.set_font("DV", "", 8)
        self.set_text_color(*INK)
        self.set_draw_color(*INK)

    # ---------- primitives -------------------------------------------------
    def t(self, x, y, s, size=8, bold=False, color=INK, spacing=0.0):
        self.set_font("DV", "B" if bold else "", size)
        self.set_text_color(*color)
        try:
            self.set_char_spacing(spacing)
        except Exception:
            pass
        self.set_xy(x, y)
        self.cell(0, size * 0.42, s)
        try:
            self.set_char_spacing(0)
        except Exception:
            pass

    def wide(self, s, size=8, bold=False, spacing=0.0):
        self.set_font("DV", "B" if bold else "", size)
        try:
            self.set_char_spacing(spacing)
        except Exception:
            pass
        w = self.get_string_width(s)
        try:
            self.set_char_spacing(0)
        except Exception:
            pass
        return w

    def para(self, x, y, w, s, size=7.6, lh=3.5, bold=False, color=INK):
        self.set_font("DV", "B" if bold else "", size)
        self.set_text_color(*color)
        self.set_xy(x, y)
        self.multi_cell(w, lh, s, align="L")
        return self.get_y()

    def rule(self, x, y, w, thick=0.3, color=INK):
        self.set_draw_color(*color)
        self.set_line_width(thick)
        self.line(x, y, x + w, y)

    def box(self, x, y, w, h, thick=0.35):
        self.set_draw_color(*INK)
        self.set_line_width(thick)
        self.rect(x, y, w, h)

    def hline(self, x, y, w, thick=0.15, color=LIGHT):
        self.rule(x, y, w, thick, color)

    # ---------- content blocks --------------------------------------------
    def masthead(self, compact=False):
        m = 9.0 if not compact else 7.0
        w = self.w - 2 * m
        self.t(m, m, "SECOND SHIFT", 15 if not compact else 11, bold=True, spacing=1.5)
        tag_y = m + (6.6 if not compact else 5.0)
        self.t(m, tag_y, "REPAIR · RESTORE · RESELL", 5.4, color=GREY, spacing=1.0)
        yy = m + 1.0
        for line in SHOP:
            self.set_font("DV", "", 5.6)
            self.set_text_color(*INK)
            self.set_xy(m, yy)
            self.cell(w, 2.6, line, align="R")
            yy += 2.7
        ry = m + (11.0 if not compact else 9.0)
        self.rule(m, ry, w, 0.55)
        return ry + 2.4

    def doctitle(self, y, title, right="", size=10.4):
        m = 9.0
        self.t(m, y, title.upper(), size, bold=True, spacing=1.3)
        if right:
            self.set_font("DV", "", 6.4)
            self.set_xy(m, y + 0.6)
            self.cell(self.w - 2 * m, 3, right, align="R")
        return y + size * 0.52

    def section(self, y, label, size=6.6):
        m = 9.0
        w = self.w - 2 * m
        self.t(m, y, label.upper(), size, bold=True, spacing=1.0)
        self.rule(m, y + 3.1, w, 0.35)
        return y + 5.2

    def field(self, x, y, label, w, lw=None, accent=False):
        """A label followed by a ruled writing line."""
        self.set_font("DV", "", 5.5)
        self.set_text_color(*GREY)
        lw = lw if lw is not None else self.get_string_width(label) + 1.6
        self.set_xy(x, y)
        self.cell(lw, 3, label.upper())
        self.set_draw_color(*(INK if accent else RULE))
        self.set_line_width(0.5 if accent else 0.18)
        self.line(x + lw, y + 3.4, x + lw + (w - lw), y + 3.4)
        return y

    def fieldrow(self, y, specs, gap=4.0):
        """specs = [(label, weight), ...] laid out across the content width."""
        m = 9.0
        total = self.w - 2 * m - gap * (len(specs) - 1)
        ws = sum(sp[1] for sp in specs)
        x = m
        for label, wt in specs:
            w = total * wt / ws
            self.field(x, y, label, w)
            x += w + gap
        return y + 5.4

    def checks(self, x, y, w, items, cols=2, size=7.0, lh=4.0):
        """Tick-box list. Row heights are measured, so a wrapped label can never
        run into the row beneath it or into the next section heading."""
        colw = (w - 3.0 * (cols - 1)) / cols
        tw = colw - 3.2
        # measure every label once
        self.set_font("DV", "", size)
        nlines = []
        for item in items:
            lines = self.multi_cell(tw, lh, item, split_only=True)
            nlines.append(max(1, len(lines)))
        rows = (len(items) + cols - 1) // cols
        # height of each row = tallest label in that row
        rh = []
        for r in range(rows):
            rh.append(max(nlines[r * cols + c] for c in range(cols)
                          if r * cols + c < len(items)) * lh)
        tops = []
        acc = y
        for r in range(rows):
            tops.append(acc)
            acc += rh[r]
        for i, item in enumerate(items):
            c, r = i % cols, i // cols
            cx = x + c * (colw + 3.0)
            cy = tops[r]
            self.set_draw_color(*INK)
            self.set_line_width(0.2)
            self.rect(cx, cy + 0.5, 2.3, 2.3)
            self.para(cx + 3.2, cy, tw, item, size=size, lh=lh)
        return acc

    def table(self, x, y, widths, header, rows, rh=7.0, size=7.2, hdr_size=5.6):
        total = sum(widths)
        # header
        self.set_fill_color(242, 242, 242)
        self.rect(x, y, total, 6.0, style="F")
        self.set_draw_color(*INK)
        self.set_line_width(0.35)
        self.rect(x, y, total, 6.0)
        cx = x
        for w, h in zip(widths, header):
            self.set_font("DV", "B", hdr_size)
            self.set_text_color(*INK)
            self.set_xy(cx, y + 1.5)
            self.cell(w, 3.5, h, align="L")
            cx += w
        y2 = y + 6.0
        for row in rows:
            cx = x
            for i, (w, cellv) in enumerate(zip(widths, row)):
                self.set_draw_color(*INK)
                self.set_line_width(0.3)
                self.rect(cx, y2, w, rh)
                if cellv:
                    self.para(cx + 1.4, y2 + 1.4, w - 2.8, cellv, size=size, lh=3.2)
                cx += w
            y2 += rh
        return y2

    def totals(self, x, y, lines, w, total_label="TOTAL (NPR)"):
        for label, val, bold in lines:
            self.set_font("DV", "B" if bold else "", 7.4)
            self.set_text_color(*INK)
            if bold:
                self.set_draw_color(*INK)
                self.set_line_width(0.4)
                self.line(x, y - 1.0, x + w, y - 1.0)
            self.hline(x, y + 4.4, w)
            self.set_xy(x, y)
            self.cell(w * 0.58, 4, label)
            self.set_xy(x + w * 0.58, y)
            self.cell(w * 0.42, 4, val, align="R")
            y += 5.0
        return y

    def sigs(self, y, labels, gap=8.0, height=9.0):
        m = 9.0
        w = self.w - 2 * m
        per = (w - gap * (len(labels) - 1)) / len(labels)
        x = m
        for lab in labels:
            self.rule(x, y + height, per, 0.35)
            self.set_font("DV", "", 5.4)
            self.set_text_color(*GREY)
            self.set_xy(x, y + height + 1.0)
            self.cell(per, 3, lab.upper(), align="L")
            x += per + gap
        return y + height + 4.5

    def foot(self, text, right=""):
        m = 9.0
        w = self.w - 2 * m
        y = self.h - m - 3.0
        self.rule(m, y - 1.4, w, 0.2, LIGHT)
        self.set_font("DV", "", 5.2)
        self.set_text_color(*GREY)
        self.set_xy(m, y)
        self.cell(w, 3, text)
        if right:
            self.set_xy(m, y)
            self.cell(w, 3, right, align="R")


# =========================================================================
# 1–2. WARRANTY CARD (A6, front and back)
# =========================================================================
def warranty_card(pdf):
    pdf.add_page(format=A6)
    m = 7.0
    w = A6[0] - 2 * m
    y = pdf.masthead(compact=True)

    pdf.t(m, y, "WARRANTY CARD", 8.0, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.6)
    pdf.set_xy(m, y + 0.8)
    pdf.cell(w, 3, "Card no. W-______", align="R")
    y += 5.0

    rows = [("Unit ID", "Serial no."), ("Machine", ""), ("Invoice no.", "Sale date"), ("Buyer", "Valid until")]
    for a, b in rows:
        if b:
            pdf.field(m, y, a, (w - 4) * 0.46)
            pdf.field(m + (w - 4) * 0.54, y, b, (w - 4) * 0.46, accent=(b == "Valid until"))
        else:
            pdf.field(m, y, a, w)
        y += 5.2
    y += 1.2

    box_h = 24.0
    pdf.box(m, y, w, box_h, 0.4)
    pdf.t(m + 2, y + 1.8, "OUR PROMISE — THREE MONTHS", 5.8, bold=True, spacing=0.7)
    pdf.para(m + 2, y + 5.4, w - 4,
             "1.  This machine passed a 31-point test and ran 72 hours before it was listed.\n"
             "2.  If it fails on its own, we repair it within 7 working days.\n"
             "3.  If we cannot repair it, we replace it within 15 working days.\n"
             "4.  If we cannot replace it, you get a refund less 2% per month of use.",
             size=6.4, lh=3.6)
    y += box_h + 2.2

    pdf.para(m, y, w,
             "NOT COVERED: drops, cracks, liquid damage, cosmetic wear, software and viruses, "
             "battery runtime after 30 days, fan clogging, surge or lightning damage, theft, and data loss.",
             size=5.6, lh=3.0)
    y = pdf.get_y() + 0.8
    pdf.para(m, y, w,
             "VOID if the serial or seal is altered, if the machine is opened by anyone else, "
             "or if it is used for crypto mining or as a server.",
             size=5.6, lh=3.0, bold=True)
    y = pdf.get_y() + 3.0

    pdf.sigs(y, ["Buyer signature", "For Second Shift"], gap=5.0, height=7.0)
    pdf.foot("Keep this card. No card and no invoice means no warranty.")

    # ---- back ----
    pdf.add_page(format=A6)
    y = pdf.masthead(compact=True)
    y = pdf.doctitle(y, "How to make a claim", size=8.0)
    y += 1.4
    pdf.para(m, y, w,
             "1.  Call or WhatsApp us on the number overleaf. Tell us the unit ID and the fault.\n"
             "2.  Bring the machine and this card to the shop — and the charger.\n"
             "3.  Back up your files first. We may need to wipe the drive to test it.\n"
             "4.  You get a job sheet with a date on it. We call you within 7 working days.",
             size=6.4, lh=3.6)
    y = pdf.get_y() + 2.6

    pdf.t(m, y, "WHAT YOUR WARRANTY COVERS", 5.6, bold=True, spacing=0.7)
    pdf.rule(m, y + 2.8, w, 0.3)
    y += 4.4
    for label, period in [("Refurbished laptop — whole machine", "3 months"),
                          ("Parts we supplied and fitted", "1–3 months"),
                          ("Battery — holds charge only, not hours", "1 month"),
                          ("Screen panel defects — not cracks", "2 weeks")]:
        pdf.set_font("DV", "", 6.2)
        pdf.set_xy(m, y)
        pdf.cell(w * 0.72, 3.6, label)
        pdf.set_font("DV", "B", 6.2)
        pdf.set_xy(m + w * 0.72, y)
        pdf.cell(w * 0.28, 3.6, period, align="R")
        pdf.hline(m, y + 4.0, w, 0.12, LIGHT)
        y += 5.0

    y += 1.6
    pdf.para(m, y, w, "Report within 7 days of a fault appearing. A small fault left for a month "
                      "usually becomes damage we cannot cover.", size=6.0, lh=3.2)
    y = pdf.get_y() + 3.2

    pdf.box(m, y, w, 19.0, 0.3)
    pdf.set_fill_color(244, 244, 244)
    pdf.rect(m, y, w, 19.0, style="F")
    pdf.box(m, y, w, 19.0, 0.3)
    pdf.t(m + 1.8, y + 1.6, "SECOND SHIFT", 5.4, bold=True, spacing=0.6)
    yy = y + 5.0
    for lab in ["address", "phone / WhatsApp", "PAN"]:
        pdf.field(m + 1.8, yy, lab, w - 3.6)
        yy += 4.4
    pdf.foot("Terms issued under Nepal's Consumer Protection Act, 2075.")


# =========================================================================
# 3–4. INVOICES
# =========================================================================
def _invoice_head(pdf, title, right_note):
    y = pdf.masthead()
    m = 9.0
    w = pdf.w - 2 * m
    pdf.t(m, y, title.upper(), 10.0, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.8)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.2)
    pdf.cell(w, 3, right_note)
    y += 7.0
    # VAT line on the masthead
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*INK)
    return y


def sale_invoice(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = _invoice_head(pdf, "Tax invoice — sale of goods", "TAX INVOICE  ·  SALE OF GOODS")
    y += 1.0

    pdf.field(m, y, "Invoice no.", w * 0.30)
    pdf.field(m + w * 0.34, y, "Date (AD)", w * 0.28)
    pdf.field(m + w * 0.66, y, "Date (BS)", w * 0.30)
    y += 5.4
    pdf.field(m, y, "Buyer name", w * 0.44)
    pdf.field(m + w * 0.48, y, "Phone", w * 0.22)
    pdf.field(m + w * 0.74, y, "Buyer PAN", w * 0.24)
    y += 6.4

    rows = [
        ["1", "Used / refurbished laptop — brand, model, CPU / RAM / storage:\n\nSerial no.:                    HST / HS code:", "      ", "      "],
        ["2", "Accessories supplied:  charger ☐   bag ☐   mouse ☐   other:", "", ""],
        ["3", "", "", ""],
    ]
    y = pdf.table(m, y, [8, w - 48, 16, 24], ["S.N.", "Description of goods", "Unit ID", "Amount (NPR)"],
                  rows, rh=17.0)
    y += 3.0

    left_w = w * 0.53
    pdf.box(m, y, left_w, 23.0, 0.3)
    pdf.t(m + 1.8, y + 1.6, "WARRANTY ON THIS SALE", 5.4, bold=True, spacing=0.6)
    pdf.para(m + 1.8, y + 5.0, left_w - 3.6,
             "☐  3 months, per card W-______\n☐  No warranty (sold as-is)", size=6.2, lh=3.2)
    pdf.para(m + 1.8, y + 12.4, left_w - 3.6,
             "Repair → replace → refund less 2% per month. Excludes drops, liquid, software, battery runtime.",
             size=5.4, lh=2.9)

    tx = m + w * 0.58
    y = pdf.totals(tx, y, [("Subtotal", "—", False), ("Less discount", "—", False),
                           ("Taxable value", "—", False), ("VAT 13%", "—", False),
                           ("TOTAL (NPR)", "—", True)], w * 0.42)
    y += 1.6
    pdf.field(m, y, "In words", w)
    y += 6.0
    pdf.checks(m, y, w * 0.55, ["Cash", "eSewa", "Khalti", "Bank", "Fonepay"], cols=3, size=6.4, lh=4.0)
    pdf.sigs(y - 0.5, ["Buyer signature", "For Second Shift"], gap=6.0, height=9.0)
    pdf.foot("Keep this invoice — it is your warranty and your proof of purchase.", "Second Shift · Kathmandu")


def service_invoice(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = _invoice_head(pdf, "Service invoice — repair", "SERVICE INVOICE  ·  REPAIR")
    y += 1.0
    pdf.field(m, y, "Invoice no.", w * 0.30)
    pdf.field(m + w * 0.34, y, "Job no.", w * 0.28)
    pdf.field(m + w * 0.66, y, "Date (AD / BS)", w * 0.30)
    y += 5.4
    pdf.field(m, y, "Customer", w * 0.36)
    pdf.field(m + w * 0.40, y, "Phone", w * 0.22)
    pdf.field(m + w * 0.66, y, "Machine / serial", w * 0.32)
    y += 6.2

    rows = [["1", "", "      ", "      "], ["2", "", "", ""], ["3", "", "", ""], ["4", "", "", ""]]
    y = pdf.table(m, y, [8, w - 52, 20, 24], ["S.N.", "Work done / part supplied", "Part warranty", "Amount"],
                  rows, rh=8.0)
    y += 3.0

    left_w = w * 0.53
    pdf.box(m, y, left_w, 20.0, 0.3)
    pdf.t(m + 1.8, y + 1.6, "DIAGNOSTIC", 5.4, bold=True, spacing=0.6)
    pdf.para(m + 1.8, y + 5.2, left_w - 3.6,
             "NPR 500 charged on intake and waived if you proceed with the repair.\n\nFault found: ______________________",
             size=5.8, lh=3.2)

    tx = m + w * 0.58
    y = pdf.totals(tx, y, [("Parts", "—", False), ("Labour", "—", False),
                           ("Diagnostic (waived)", "—", False), ("VAT 13%", "—", False),
                           ("TOTAL (NPR)", "—", True)], w * 0.42)
    y += 2.4
    pdf.para(m, y, w,
             "Repair warranty: parts we supplied and fitted are covered 1–3 months as noted above; our labour is "
             "covered for the same period. This does not cover a new or unrelated fault, physical damage, liquid, "
             "or software. No invoice means no warranty.", size=5.8, lh=3.1)
    y = pdf.get_y() + 2.6
    pdf.field(m, y, "Collected by", w * 0.44)
    pdf.field(m + w * 0.48, y, "Phone", w * 0.30)
    pdf.field(m + w * 0.80, y, "Date", w * 0.20)
    y += 6.2
    pdf.sigs(y, ["Received by customer — goods in working order", "For Second Shift"], gap=6.0, height=10.0)
    pdf.foot("Uncollected 60 days after completion: written notice, then the stock procedure.",
             "Second Shift · Kathmandu")


# =========================================================================
# 5. INTAKE SLIP
# =========================================================================
def intake_slip(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "DEVICE INTAKE SLIP", 9.6, bold=True, spacing=1.2)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.2)
    pdf.cell(w, 3, "DEVICE RECEIVED FOR SERVICE")
    pdf.set_xy(m, y + 4.2)
    pdf.cell(w, 3, "Part 1 — office copy   |   Part 2 — customer copy", align="R")
    y += 7.2

    pdf.field(m, y, "Job no.", w * 0.22)
    pdf.field(m + w * 0.26, y, "Date in (AD)", w * 0.26)
    pdf.field(m + w * 0.56, y, "Time", w * 0.14)
    pdf.field(m + w * 0.74, y, "Date (BS)", w * 0.26)
    y += 4.7
    pdf.field(m, y, "Customer", w * 0.40)
    pdf.field(m + w * 0.44, y, "Phone", w * 0.26)
    pdf.field(m + w * 0.74, y, "Alt. contact", w * 0.26)
    y += 4.7
    pdf.field(m, y, "ID seen", w * 0.30)
    pdf.field(m + w * 0.34, y, "ID number", w * 0.30)
    pdf.field(m + w * 0.68, y, "Entered by", w * 0.32)
    y += 5.2

    y = pdf.section(y, "1 · The machine")
    pdf.field(m, y, "Brand / model", w * 0.46)
    pdf.field(m + w * 0.50, y, "Serial no.", w * 0.50)
    y += 4.6
    pdf.field(m, y, "CPU / RAM / storage", w * 0.52)
    pdf.field(m + w * 0.56, y, "Accessories left", w * 0.44)
    y += 5.0
    y = pdf.checks(m, y, w, ["Charger", "Bag", "Mouse", "Dongle / adapter", "External drive", "Nothing else"],
                   cols=3, size=6.4, lh=3.8)
    y += 1.0

    y = pdf.section(y, "2 · Fault reported by the customer")
    pdf.box(m, y, w, 9.5, 0.3)
    y += 11.0
    y = pdf.checks(m, y, w, ["No power", "No display", "Slow / hangs", "Overheating", "Keyboard",
                             "Screen damage", "Charging", "Liquid", "Wi-Fi", "Software", "Other"],
                   cols=4, size=6.2, lh=3.7)
    y += 1.1

    y = pdf.section(y, "3 · Condition at intake — mark it, do not describe it")
    # laptop outline
    ox, oy, ow, oh = m, y, 46.0, 25.0
    pdf.set_line_width(0.35)
    pdf.rect(ox, oy, ow, oh * 0.72)
    pdf.set_dash_pattern(dash=1.2, gap=1.2)
    pdf.rect(ox + 3, oy + 3, ow - 6, oh * 0.72 - 6)
    pdf.set_dash_pattern()
    pdf.set_font("DV", "", 5.0)
    pdf.set_text_color(*GREY)
    pdf.set_xy(ox, oy + oh * 0.46)
    pdf.cell(ow, 3, "LID / TOP  —  scratch · dent · crack here", align="C")
    pdf.rect(ox, oy + oh * 0.72 + 1.6, ow, 5.0)
    pdf.set_xy(ox, oy + oh * 0.72 + 1.8)
    pdf.cell(ow, 3, "BASE  —  keyboard · palm rest · ports", align="C")
    pdf.set_text_color(*INK)
    pdf.para(ox, oy + oh + 2.4, ow,
             "D dent · S scratch · C crack · P pressure · W liquid",
             size=4.4, lh=2.4, color=GREY)

    y2 = y + 13.0
    y2 = pdf.checks(m + ow + 5, y2, w - ow - 5,
                    ["Hinges firm / loose", "Screen original / replaced", "Dead pixels seen: ____",
                     "Battery present / missing", "Drive present / missing", "Screws complete / missing",
                     "Warranty seal intact / broken", "Previous repair by others"],
                    cols=2, size=6.2, lh=4.0)
    y = max(y + oh + 9.6, y2) + 0.4

    y = pdf.section(y, "4 · Powers on?")
    y = pdf.checks(m, y, w, ["Boots to OS", "Boots to BIOS only", "No power at all", "Not tested — customer refused"],
                   cols=2, size=6.4, lh=3.8)
    y += 0.8

    y = pdf.section(y, "5 · Terms the customer agrees to by signing")
    y = pdf.para(m, y, w,
                 "1.  A diagnostic fee of NPR 500 applies, waived if the repair proceeds. A quotation is given before "
                 "any paid work; work beyond the quotation needs fresh approval.\n"
                 "2.  Back up your data before handing the device in. We are not responsible for data loss of any kind. "
                 "We may wipe the drive to test it.\n"
                 "3.  We are not responsible for faults not listed above, or for faults that develop in components "
                 "already marked as damaged at intake.\n"
                 "4.  Devices must be collected within 60 days of being notified as ready. After written notice, "
                 "uncollected devices may be sold to recover costs.\n"
                 "5.  The device is insured while in our custody and stored locked, separately from stock.\n"
                 "6.  Our repair warranty is 1–3 months on parts we supplied and on our labour.",
                 size=5.2, lh=2.72)
    y = pdf.get_y() + 3.0
    pdf.sigs(y, ["Customer signature · date · time", "Received by (Second Shift)"], gap=7.0, height=6.5)
    pdf.foot("Photographs at intake:  ☐ front  ☐ back  ☐ lid  ☐ base  ☐ screen on  ☐ serial",
             "Job no. __________")


# =========================================================================
# 6. PURCHASE FORM
# =========================================================================
def purchase_form(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "PURCHASE FORM", 9.6, bold=True, spacing=1.2)
    pdf.set_font("DV", "", 5.8)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.0)
    pdf.cell(w, 3, "PURCHASE NO. P-______  ·  seller declaration of ownership")
    y += 7.8

    y = pdf.section(y, "1 · Seller")
    pdf.field(m, y, "Full name", w * 0.46)
    pdf.field(m + w * 0.50, y, "Phone", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Address", w * 0.98)
    y += 5.0
    pdf.field(m, y, "ID type", w * 0.28)
    pdf.field(m + w * 0.32, y, "ID number", w * 0.32)
    pdf.field(m + w * 0.68, y, "ID photo taken", w * 0.30)
    y += 6.0
    y = pdf.checks(m, y, w, ["Citizenship", "Driving licence", "Passport", "Student ID + guardian phone",
                             "Seller photographed with the device", "Seller is the original owner"],
                   cols=2, size=6.4, lh=4.0)
    y += 1.0

    y = pdf.section(y, "2 · The device")
    pdf.field(m, y, "Brand / model", w * 0.46)
    pdf.field(m + w * 0.50, y, "Serial no.", w * 0.50)
    y += 5.0
    pdf.field(m, y, "CPU / RAM / storage", w * 0.52)
    pdf.field(m + w * 0.56, y, "Age of machine", w * 0.44)
    y += 5.0
    pdf.field(m, y, "Original bill / box", w * 0.46)
    pdf.field(m + w * 0.50, y, "Accessories", w * 0.50)
    y += 6.2

    y = pdf.section(y, "3 · Tested before paying — tick only what you actually did")
    y = pdf.checks(m, y, w, ["Opened the machine", "Booted to OS", "Every key typed", "All ports",
                             "Webcam + mic", "Wi-Fi + Bluetooth", "Speakers", "Battery health ____%",
                             "Charger charges", "Screen: no dead pixels", "Hinges firm", "Drive health (SMART)",
                             "No liquid inside", "MacBook: Activation Lock OFF", "MacBook: Find My OFF",
                             "No MDM enrolment"],
                   cols=3, size=6.2, lh=3.9)
    y += 1.8

    y = pdf.section(y, "4 · Price agreed")
    for label, value in [("Agreed purchase price", "NPR ________________"),
                         ("Paid by", "☐ Cash   ☐ Bank   ☐ eSewa / Khalti"),
                         ("Expected resale (Margin Calc)", "NPR ________________"),
                         ("This price as % of resale (must be ≤55%)", "________ %")]:
        pdf.set_font("DV", "", 6.8)
        pdf.set_xy(m, y)
        pdf.cell(w * 0.55, 4.4, label)
        pdf.set_xy(m + w * 0.55, y)
        pdf.cell(w * 0.45, 4.4, value, align="R")
        pdf.hline(m, y + 5.0, w, 0.12, LIGHT)
        y += 6.2
    y += 1.6

    y = pdf.section(y, "5 · Seller's declaration")
    y = pdf.para(m, y, w,
                 "I declare that this device is my own property, that I am entitled to sell it, that it is not stolen, "
                 "not under hire purchase, not pledged as security, and not subject to any third-party claim. I confirm "
                 "the serial number recorded above is genuine and unaltered. I have been paid the amount stated, in full, "
                 "and I have no further claim on this device.", size=6.2, lh=3.3)
    y = pdf.get_y() + 5.0
    pdf.sigs(y, ["Seller signature · thumbprint · date", "For Second Shift"], gap=7.0, height=10.0)
    pdf.foot("Internal: unit ID assigned SS-______  ·  entered in Stock Register ☐  ·  burn-in started ☐")


# =========================================================================
# 7–8. JOB SHEET & HANDOVER
# =========================================================================
def job_sheet(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead(compact=True)
    pdf.t(m, y, "REPAIR AUTHORISATION & JOB SHEET", 8.4, bold=True, spacing=1.0)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.6)
    pdf.cell(w, 3, "STAYS IN THE SHOP  ·  job no. ________  ·  intake slip no. ________")
    y += 7.0

    pdf.field(m, y, "Customer", w * 0.46)
    pdf.field(m + w * 0.50, y, "Phone", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Machine", w * 0.52)
    pdf.field(m + w * 0.56, y, "Serial", w * 0.44)
    y += 6.0

    y = pdf.section(y, "Diagnosis")
    for label in ["Fault confirmed", "Root cause", "Parts required"]:
        pdf.field(m, y, label, w * 0.98)
        y += 5.2
    pdf.set_font("DV", "", 5.5)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y - 0.6)
    pdf.cell(26, 3, "DATA AT RISK?")
    pdf.set_text_color(*INK)
    pdf.set_font("DV", "", 6.4)
    pdf.set_xy(m + 27, y - 0.6)
    pdf.cell(w - 27, 3, "☐ No    ☐ Yes — customer told to back up    ☐ Drive may need replacing")
    y += 5.8

    y = pdf.section(y, "Quotation approved by the customer")
    pdf.field(m, y, "Parts", w * 0.30)
    pdf.field(m + w * 0.34, y, "Labour", w * 0.30)
    pdf.field(m + w * 0.68, y, "Diagnostic", w * 0.30)
    y += 5.0
    pdf.field(m, y, "Total quoted", w * 0.98, accent=True)
    y += 5.6
    y = pdf.para(m, y, w,
                 "Approved:  ☐ In person   ☐ Phone (time ______)   ☐ WhatsApp (screenshot saved)   "
                 "☐ Message only — NO approval          Date / time ______________", size=6.0, lh=3.4)
    y += 2.0

    y = pdf.section(y, "Bench record")
    for label in ["Work done", "Parts fitted (own warranty)", "Serial / part numbers used", "Fault photos saved"]:
        pdf.field(m, y, label, w * 0.98)
        y += 5.2
    pdf.field(m, y, "Time on bench — started / finished / hours", w * 0.98)
    y += 6.4

    pdf.box(m, y, w * 0.56, 26.0, 0.3)
    pdf.t(m + 1.6, y + 1.6, "BEFORE YOU CALL THE CUSTOMER", 5.2, bold=True, spacing=0.6)
    pdf.checks(m + 1.6, y + 5.0, w * 0.52,
               ["Fault fixed, tested twice", "No new fault introduced", "All screws back, seals applied",
                "Drive wiped or handled as agreed", "Customer files not copied"],
               cols=1, size=6.0, lh=4.2)

    bx = m + w * 0.60
    pdf.box(bx, y, w * 0.40, 26.0, 0.3)
    pdf.set_fill_color(244, 244, 244)
    pdf.rect(bx, y, w * 0.40, 26.0, style="F")
    pdf.box(bx, y, w * 0.40, 26.0, 0.3)
    pdf.t(bx + 1.6, y + 1.6, "MONEY", 5.2, bold=True, spacing=0.6)
    pdf.para(bx + 1.6, y + 5.4, w * 0.36,
             "Parts cost  NPR __________\n\nCharged      NPR __________\n\nGross         NPR __________",
             size=6.0, lh=3.6)
    y += 29.0

    pdf.sigs(y, ["Technician", "Checked by (second pair of eyes)"], gap=7.0, height=8.0)
    pdf.foot("Photograph this sheet for the customer's WhatsApp update.")


def handover(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead(compact=True)
    pdf.t(m, y, "HANDOVER CHECKLIST", 8.6, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, "ONE PER DEVICE  ·  job no. ________  ·  keeps the bench honest")
    y += 7.4

    pdf.field(m, y, "Customer", w * 0.46)
    pdf.field(m + w * 0.50, y, "Phone", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Collected by", w * 0.46)
    pdf.field(m + w * 0.50, y, "Date / time out", w * 0.50)
    y += 6.0

    y = pdf.section(y, "Shown to the customer, working, before payment")
    y = pdf.checks(m, y, w, ["Powers on and boots", "Screen, brightness", "Keyboard, trackpad",
                             "Wi-Fi connected", "Sound", "Charging", "USB / HDMI", "Battery % ______",
                             "Webcam", "Original fault demonstrated fixed"],
                   cols=3, size=6.4, lh=4.0)
    y += 3.2

    y = pdf.section(y, "Paper given to the customer")
    y = pdf.checks(m, y, w, ["Invoice", "Warranty card (number recorded)", "Signed intake slip returned",
                             "Old parts returned or offered", "Charger and accessories back"],
                   cols=2, size=6.4, lh=4.0)
    y += 3.2

    y = pdf.section(y, "Said out loud, every time")
    pdf.box(m, y, w, 22.0, 0.3)
    pdf.para(m + 2.2, y + 2.0, w - 4.4,
             "“This is tested and working. Your warranty runs to ____________. It does not cover drops, spills, "
             "cracked screens or software. Keep the card and the invoice — no card, no warranty. If anything goes "
             "wrong, call this number before anyone else opens it.”", size=6.6, lh=3.6)
    y += 25.0

    y = pdf.checks(m, y, w, ["Asked for a Google review, in person", "Asked if they know anyone selling a laptop",
                             "Added to WhatsApp list (with consent)"], cols=1, size=6.6, lh=4.2)
    y += 3.0
    pdf.sigs(y, ["Customer signature — received in working order", "Handed over by"], gap=7.0, height=10.0)
    pdf.foot("Uncollected after 60 days? Written notice, then the stock procedure.")


# =========================================================================
# 9. QUOTATION & AUTHORISATION
# =========================================================================
def quotation(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead(compact=True)
    pdf.t(m, y, "QUOTATION & AUTHORISATION", 8.6, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.8)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, "QUOTATION NO. Q-________  ·  JOB NO. ________  ·  one signature, no argument")
    y += 7.4

    pdf.field(m, y, "Customer", w * 0.46)
    pdf.field(m + w * 0.50, y, "Phone", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Machine", w * 0.52)
    pdf.field(m + w * 0.56, y, "Serial", w * 0.44)
    y += 6.2

    y = pdf.section(y, "What we found")
    pdf.box(m, y, w, 14.0, 0.3)
    y += 16.0

    y = pdf.section(y, "What it costs")
    rows = [["Part —", "", "      "], ["Part —", "", ""], ["Labour", "", ""],
            ["Diagnostic", "", "waived"]]
    y = pdf.table(m, y, [w - 52, 26, 26], ["Item", "NPR", "Warranty on part"], rows, rh=7.4)
    pdf.set_font("DV", "B", 7.6)
    pdf.set_xy(m, y + 1.0)
    pdf.cell(w * 0.55, 5, "TOTAL QUOTED", align="R")
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.2)
    pdf.line(m + w * 0.57, y + 6.0, m + w, y + 6.0)
    pdf.line(m + w * 0.57, y + 6.6, m + w, y + 6.6)
    y += 9.0

    pdf.box(m, y, w * 0.48, 15.0, 0.3)
    pdf.t(m + 1.6, y + 1.5, "TIME", 5.2, bold=True, spacing=0.6)
    pdf.para(m + 1.6, y + 5.0, w * 0.44,
             "Ready in approximately ____ working days. We call you when it is ready — and if it takes longer.",
             size=5.6, lh=3.0)
    bx = m + w * 0.52
    pdf.box(bx, y, w * 0.48, 15.0, 0.3)
    pdf.t(bx + 1.6, y + 1.5, "IF IT CANNOT BE FIXED", 5.2, bold=True, spacing=0.6)
    pdf.para(bx + 1.6, y + 5.0, w * 0.44,
             "No repair, no labour charge. Diagnostic NPR 500 only. We tell you the truth early rather than late.",
             size=5.6, lh=3.0)
    y += 18.0

    y = pdf.section(y, "The three things you are agreeing to")
    y = pdf.para(m, y, w,
                 "1.  Price. The total above, and nothing more. If we open it and find something worse, we stop and "
                 "ask you again — we do not spend your money without your word.\n"
                 "2.  Data. Back up your files before you leave it. We are not responsible for data loss; we may "
                 "need to wipe or replace the drive to test the repair.\n"
                 "3.  Warranty. Parts we fit and our labour carry the warranty printed on your invoice, 1–3 months. "
                 "It does not cover new or unrelated faults, physical damage, liquid, or software.",
                 size=6.0, lh=3.3)
    y = pdf.get_y() + 3.4

    y = pdf.section(y, "Decision")
    y = pdf.checks(m, y, w, ["GO AHEAD — at the quoted total", "DECLINE — return it as it is, diagnostic only",
                             "SECOND OPINION — hold it, I will call you"], cols=1, size=7.0, lh=5.0)
    y += 3.0
    pdf.sigs(y, ["Customer signature · date", "For Second Shift"], gap=7.0, height=10.0)
    pdf.foot("Approval by phone or WhatsApp is valid if the screenshot is attached: ☐ attached")


# =========================================================================
# 10–11. WARRANTY CLAIM & REFUSAL
# =========================================================================
def warranty_claim(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "WARRANTY CLAIM", 9.6, bold=True, spacing=1.2)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.0)
    pdf.cell(w, 3, "WARRANTY CLAIM  ·  INSPECTION RECORD")
    pdf.set_xy(m, y + 4.0)
    pdf.cell(w, 3, "Claim no. W-________   ·   received by ________   ·   date ________", align="R")
    y += 7.8

    y = pdf.section(y, "1 · Identify the sale")
    pdf.field(m, y, "Customer", w * 0.46)
    pdf.field(m + w * 0.50, y, "Phone", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Unit ID", w * 0.30)
    pdf.field(m + w * 0.34, y, "Serial", w * 0.40)
    pdf.field(m + w * 0.78, y, "Sale date", w * 0.20)
    y += 6.0
    y = pdf.checks(m, y, w, ["Original invoice seen", "Warranty card seen", "Still inside warranty",
                             "Seal intact", "Serial matches register", "MISSING PAPER — NO WARRANTY"],
                   cols=2, size=6.4, lh=4.0)
    y += 1.0

    y = pdf.section(y, "2 · The fault")
    pdf.box(m, y, w, 12.0, 0.3)
    y += 14.0
    y = pdf.checks(m, y, w, ["No power", "No display", "Overheating", "Charging", "Keyboard / trackpad",
                             "Battery", "Wi-Fi", "Storage", "Physical damage claimed"],
                   cols=3, size=6.4, lh=4.0)
    y += 1.2

    y = pdf.section(y, "3 · Inspection — be specific, this is what protects you")
    for label, value in [("Damage seen", "☐ None  ☐ Dents  ☐ Cracks  ☐ Liquid  ☐ Pressure marks  ☐ Opened by others"),
                         ("Seal / serial", "☐ Intact     ☐ Missing     ☐ Altered"),
                         ("Cause assessment", "")]:
        pdf.set_font("DV", "", 5.5)
        pdf.set_text_color(*GREY)
        pdf.set_xy(m, y)
        pdf.cell(30, 4, label.upper())
        pdf.set_text_color(*INK)
        pdf.set_font("DV", "", 6.0)
        pdf.set_xy(m + 31, y)
        pdf.cell(w - 31, 4, value)
        pdf.hline(m, y + 4.6, w, 0.12, LIGHT)
        y += 5.8
    pdf.set_font("DV", "", 5.5)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y)
    pdf.cell(30, 4, "COVERED?")
    pdf.set_text_color(*INK)
    pdf.set_font("DV", "B", 6.4)
    pdf.set_xy(m + 31, y)
    pdf.cell(w - 31, 4, "☐ YES        ☐ NO — reason: ______________________________")
    y += 7.0

    y = pdf.section(y, "4 · Remedy chosen (in this order)")
    y = pdf.checks(m, y, w, ["REPAIR — within 7 working days", "REPLACE — equivalent unit within 15 days",
                             "REFUND — invoice less 2% per month of use", "GOODWILL — borderline, covered once"],
                   cols=2, size=6.4, lh=4.2)
    y += 1.6
    pdf.field(m, y, "Promised by", w * 0.46)
    pdf.field(m + w * 0.50, y, "Actual cost to us", w * 0.50)
    y += 6.6
    pdf.sigs(y, ["Customer · device left for repair", "For Second Shift"], gap=7.0, height=9.0)
    pdf.foot("Log this in the Warranty Register the same day. Refused claims are data, not failures.")


def refusal_note(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "WARRANTY DECISION — NOT COVERED", 8.8, bold=True, spacing=1.0)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.0)
    pdf.cell(w, 3, "Claim no. W-________     ·     date ________")
    y += 9.0

    pdf.set_font("DV", "", 8.0)
    pdf.set_text_color(*INK)
    pdf.set_xy(m, y)
    pdf.cell(w, 5, "Dear ______________________________,")
    y += 8.0

    y = pdf.para(m, y, w,
                 "We have inspected your ________________________ (unit SS-______, serial ____________________) "
                 "against warranty card W-______.", size=7.6, lh=4.0)
    y += 3.0
    pdf.para(m, y, w, "The fault is not covered because:", size=7.8, lh=4.0, bold=True)
    y = pdf.get_y() + 2.2

    y = pdf.checks(m, y, w, ["Physical damage — drop, crack, bent chassis or liquid. Clause 2.1",
                             "Cosmetic wear — scratches, worn keys, paint. Clause 2.2",
                             "Software — virus, corrupted Windows, drivers. Clause 2.3",
                             "Consumables — battery runtime, dust-clogged fan. Clause 2.4",
                             "Opened by a third party — seal or serial broken. Clause 2.5 / 7.1",
                             "Surge or lightning damage. Clause 2.6",
                             "Outside the warranty period — expired on ____________",
                             "No invoice or card presented. Clause 4.1",
                             "Used for mining or as a server. Clause 7.2"],
                   cols=1, size=6.8, lh=5.4)
    y += 3.0

    pdf.box(m, y, w, 20.0, 0.3)
    pdf.set_fill_color(244, 244, 244)
    pdf.rect(m, y, w, 20.0, style="F")
    pdf.box(m, y, w, 20.0, 0.3)
    pdf.t(m + 2, y + 1.8, "WHAT WE CAN STILL DO", 5.4, bold=True, spacing=0.7)
    pdf.para(m + 2, y + 5.6, w - 4,
             "We are happy to repair it as a paid job. The quotation is NPR ______________ and there is no obligation "
             "to accept.\nWe are also not charging you for this inspection.", size=6.4, lh=3.4)
    y += 24.0

    y = pdf.para(m, y, w,
                 "If you believe we have this wrong, please tell us in person — ask for the owner, not the counter. "
                 "We would rather spend an hour than lose your trust.", size=6.6, lh=3.4)
    y += 6.0
    pdf.sigs(y, ["Customer — device collected", "For Second Shift"], gap=7.0, height=10.0)
    pdf.foot("Two copies: one to the customer, one to the Warranty Register file.")


# =========================================================================
# 12. DATA WIPE CERTIFICATE
# =========================================================================
def data_wipe(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "DATA WIPE & RELEASE CERTIFICATE", 8.4, bold=True, spacing=1.0)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.0)
    pdf.cell(w, 3, "CERTIFICATE NO. DP-________  ·  TECHNICIAN ________")
    y += 7.8

    pdf.box(m, y, w, 15.0, 0.3)
    pdf.para(m + 2, y + 2.0, w - 4,
             "A customer's files are not yours to keep. Every device that leaves this shop for resale has its storage "
             "erased, the erase verified, and the fact recorded here.", size=6.4, lh=3.4)
    y += 18.0

    y = pdf.section(y, "1 · The device")
    pdf.field(m, y, "Machine", w * 0.46)
    pdf.field(m + w * 0.50, y, "Serial", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Unit ID", w * 0.30)
    pdf.field(m + w * 0.34, y, "Previous owner ref.", w * 0.40)
    pdf.field(m + w * 0.78, y, "Drive serial", w * 0.20)
    y += 5.0
    pdf.field(m, y, "Drive type", w * 0.34)
    pdf.field(m + w * 0.38, y, "Capacity", w * 0.26)
    pdf.field(m + w * 0.68, y, "Wipe date", w * 0.30)
    y += 6.2

    y = pdf.section(y, "2 · How it was erased")
    y = pdf.checks(m, y, w, ["ATA Secure Erase / NVMe Sanitize — correct method for SSDs",
                             "Full-disk overwrite, single pass — HDD only",
                             "Crypto-erase — BitLocker / FileVault key destroyed, then reinstall",
                             "Drive physically destroyed — cert. no. __________",
                             "Drive replaced — old drive retained ☐  destroyed ☐  returned ☐"],
                   cols=1, size=6.4, lh=5.0)
    y += 2.0

    y = pdf.section(y, "3 · Verified — do not tick without checking")
    for label, value in [("Fresh OS installed and booted from scratch", "☐ Yes   ☐ No"),
                         ("No previous accounts, files, photos or browser data", "☐ Yes   ☐ No"),
                         ("BIOS / firmware passwords cleared", "☐ Yes   ☐ N/A"),
                         ("Apple: Activation Lock and Find My confirmed OFF", "☐ Yes   ☐ N/A"),
                         ("No MDM / school / office enrolment remaining", "☐ Yes   ☐ N/A"),
                         ("Second check by another person", "☐ Yes — name ______________")]:
        pdf.set_font("DV", "", 6.4)
        pdf.set_xy(m, y)
        pdf.cell(w * 0.66, 4.4, label)
        pdf.set_xy(m + w * 0.66, y)
        pdf.cell(w * 0.34, 4.4, value, align="R")
        pdf.hline(m, y + 5.0, w, 0.12, LIGHT)
        y += 6.0

    y += 2.0
    pdf.box(m, y, w, 17.0, 0.3)
    pdf.set_fill_color(244, 244, 244)
    pdf.rect(m, y, w, 17.0, style="F")
    pdf.box(m, y, w, 17.0, 0.3)
    pdf.t(m + 2, y + 1.6, "WHAT WE DO NOT DO — STATED SO IT IS NEVER IN DOUBT", 5.2, bold=True, spacing=0.5)
    pdf.para(m + 2, y + 5.2, w - 4,
             "We do not browse, copy, keep or recover customer files. We do not keep a “just in case” copy. If a "
             "customer wants their files, they get them before the wipe, on their own drive, in front of us.",
             size=5.8, lh=3.1)
    y += 21.0

    pdf.sigs(y, ["Technician who wiped", "Verified by"], gap=7.0, height=9.0)
    pdf.foot("Retain 3 years. Internal record — never given to a customer.", "DP-________")


# =========================================================================
# STICKER ENGINE — one stock size for everything: 63.5 × 38 mm, 3 × 6 = 18 up
# =========================================================================
SW, SH = 63.5, 38.0
S_TOP = 5.0
S_GAPX = (A4[0] - 2 * S_TOP - 3 * SW) / 2
S_COLS, S_ROWS = 3, 6


def _marks(pdf, x, y):
    """Corner crop marks, so a plain-paper sheet can be cut straight."""
    pdf.set_draw_color(*LIGHT)
    pdf.set_line_width(0.12)
    for dx, dy in ((0, 0), (SW, 0), (0, SH), (SW, SH)):
        pdf.line(x + dx - 1.6, y + dy, x + dx, y + dy)
        pdf.line(x + dx, y + dy - 1.6, x + dx, y + dy)
    pdf.set_draw_color(*INK)


def sticker_grid(pdf, top, draw_one, first=0):
    """Faint die-cut outlines + crop marks, then 18 stickers per A4."""
    for i in range(S_COLS * S_ROWS):
        c, r = i % S_COLS, i // S_COLS
        x = S_TOP + c * (SW + S_GAPX)
        y = top + r * SH
        pdf.set_draw_color(225, 225, 225)
        pdf.set_line_width(0.1)
        pdf.set_dash_pattern(dash=0.7, gap=1.1)
        pdf.rect(x, y, SW, SH)
        pdf.set_dash_pattern()
        _marks(pdf, x, y)
        draw_one(pdf, x, y, SW, SH, first + i)


def _brand(pdf, x, y, lw, size=4.2):
    pdf.set_font("DV", "B", size)
    pdf.set_text_color(*GREY)
    pdf.set_xy(x + lw - 24.4, y + 2.6)
    pdf.cell(22.0, 2.6, "SECOND SHIFT", align="R")
    pdf.set_font("DV", "", size - 0.4)
    pdf.set_xy(x + lw - 24.4, y + 4.8)
    pdf.cell(22.0, 2.4, "repair · restore · resell", align="R")
    pdf.set_text_color(*INK)


def unit_tag(pdf, x, y, lw, lh, i):
    """The asset tag: the only sticker that goes on every machine."""
    pdf.t(x + 2.4, y + 1.4, "SS-%03d" % (i + 1), 14.0, bold=True, spacing=0.8)
    _brand(pdf, x, y, lw)
    pdf.field(x + 2.4, y + 8.6, "Serial", lw - 4.8)
    pdf.field(x + 2.4, y + 13.4, "Model", lw - 4.8)
    pdf.field(x + 2.4, y + 18.2, "In", (lw - 4.8) * 0.42)
    pdf.field(x + 2.4 + (lw - 4.8) * 0.52, y + 18.2, "Sold", (lw - 4.8) * 0.48)
    pdf.field(x + 2.4, y + 24.6, "Sold price / invoice", lw - 4.8)
    pdf.t(x + 2.4, y + 31.4, "Property of Second Shift until paid in full.", 4.0, color=GREY)


def warranty_sticker(pdf, x, y, lw, lh, i):
    """Goes on the lid or the base of every refurb sold. The rubber stamp that stops arguments."""
    pdf.set_line_width(0.4)
    pdf.rect(x + 1.8, y + 1.6, lw - 3.6, lh - 3.2)
    pdf.t(x + 3.6, y + 3.0, "WARRANTY", 8.4, bold=True, spacing=1.6)
    pdf.set_font("DV", "", 4.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(x + lw - 24.0, y + 4.2)
    pdf.cell(20.4, 2.4, "DO NOT REMOVE", align="R")
    pdf.set_text_color(*INK)
    pdf.t(x + 3.6, y + 9.0, "3 MONTHS", 13.0, bold=True, spacing=0.6)
    pdf.field(x + 3.6, y + 15.4, "Unit", (lw - 7.2) * 0.44)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.50, y + 15.4, "Card no.", (lw - 7.2) * 0.50)
    pdf.field(x + 3.6, y + 20.4, "Sold on", (lw - 7.2) * 0.40)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.44, y + 20.4, "Valid until", (lw - 7.2) * 0.56)
    pdf.t(x + 3.6, y + 26.4, "Removing or breaking this sticker ends the warranty.", 4.4)
    pdf.t(x + 3.6, y + 30.0, "☎ [98XXXXXXXX]", 6.4, bold=True)
    pdf.set_font("DV", "", 4.2)
    pdf.set_text_color(*GREY)
    pdf.set_xy(x + lw - 22.0, y + 30.4)
    pdf.cell(18.4, 2.4, "SECOND SHIFT", align="R")
    pdf.set_text_color(*INK)


def seal_sticker(pdf, x, y, lw, lh, i):
    """Tamper seal over a screw or a seam. Broken seal = opened by someone else."""
    pdf.set_line_width(0.4)
    pdf.rect(x + 1.8, y + 1.6, lw - 3.6, lh - 3.2)
    _brand(pdf, x, y, lw, 4.4)
    pdf.t(x + 3.6, y + 3.0, "SECURITY SEAL", 7.6, bold=True, spacing=1.2)
    pdf.t(x + 3.6, y + 9.2, "VOID IF BROKEN", 10.4, bold=True, spacing=0.8)
    pdf.para(x + 3.6, y + 14.4, lw - 7.2,
             "This seal was applied after our repair. If it is cut, torn or missing, "
             "someone else has been inside the machine.",
             size=4.8, lh=2.8, color=(60, 60, 60))
    pdf.field(x + 3.6, y + 23.4, "Unit", (lw - 7.2) * 0.44)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.50, y + 23.4, "Sealed by", (lw - 7.2) * 0.50)
    pdf.field(x + 3.6, y + 28.4, "Date", (lw - 7.2) * 0.40)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.44, y + 28.4, "Job no.", (lw - 7.2) * 0.56)


def tested_sticker(pdf, x, y, lw, lh, i):
    """Shelf sticker that answers the question every walk-in asks."""
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(x, y, lw, 12.4, style="F")
    pdf.t(x + 2.6, y + 2.4, "TESTED", 12.6, bold=True, spacing=1.8, color=(255, 255, 255))
    pdf.set_font("DV", "B", 5.0)
    pdf.set_text_color(230, 230, 230)
    pdf.set_xy(x + 2.6, y + 8.2)
    pdf.cell(lw - 5.2, 2.6, "31 POINTS  ·  72 HOURS  ·  WIPED")
    pdf.set_text_color(*INK)
    pdf.field(x + 2.6, y + 15.4, "Model", lw - 5.2)
    pdf.field(x + 2.6, y + 20.4, "Unit / serial", lw - 5.2)
    pdf.t(x + 2.6, y + 27.4, "NPR", 7.0, bold=True)
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.5)
    pdf.line(x + 12.0, y + 30.6, x + lw - 2.6, y + 30.6)
    pdf.t(x + 2.6, y + 32.2, "3-month warranty included", 4.6, color=GREY)


def doa_sticker(pdf, x, y, lw, lh, i):
    """Never sell a failure quietly. This goes on the machine, not in a drawer."""
    pdf.set_line_width(0.4)
    pdf.rect(x + 1.8, y + 1.6, lw - 3.6, lh - 3.2)
    pdf.t(x + 3.6, y + 3.0, "FAILED BURN-IN", 8.6, bold=True, spacing=1.2)
    _brand(pdf, x, y, lw, 4.4)
    pdf.para(x + 3.6, y + 9.6, lw - 7.2,
             "Do not list. Do not sell. Record the fault and send it back to the bench.",
             size=5.4, lh=3.0, bold=True)
    pdf.field(x + 3.6, y + 18.6, "Unit", (lw - 7.2) * 0.42)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.47, y + 18.6, "Fault", (lw - 7.2) * 0.53)
    pdf.field(x + 3.6, y + 23.6, "Checked by", (lw - 7.2) * 0.52)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.58, y + 23.6, "Date", (lw - 7.2) * 0.42)
    pdf.t(x + 3.6, y + 30.0, "Decision:  ☐ repair   ☐ parts   ☐ reject to owner", 5.4)


def opened_sticker(pdf, x, y, lw, lh, i):
    """For devices waiting on a part or on approval — so nothing gets opened twice."""
    pdf.t(x + 2.6, y + 3.0, "ON THE BENCH", 9.0, bold=True, spacing=1.2)
    _brand(pdf, x, y, lw, 4.4)
    pdf.field(x + 2.6, y + 9.6, "Job no.", (lw - 5.2) * 0.40)
    pdf.field(x + 2.6 + (lw - 5.2) * 0.44, y + 9.6, "Intake slip", (lw - 5.2) * 0.56)
    pdf.field(x + 2.6, y + 14.6, "Customer", lw - 5.2)
    pdf.field(x + 2.6, y + 19.6, "Waiting for", lw - 5.2)
    pdf.t(x + 2.6, y + 26.0, "☐ part ordered   ☐ approval   ☐ customer reply", 5.2)
    pdf.t(x + 2.6, y + 31.0, "Do not release without an invoice.", 4.6, color=GREY)


def blank_form(pdf, x, y, lw, lh, i):
    pdf.field(x + 2.6, y + 4.0, "Model", lw - 5.2)
    pdf.field(x + 2.6, y + 9.4, "Serial", lw - 5.2)
    pdf.field(x + 2.6, y + 14.8, "Unit", (lw - 5.2) * 0.40)
    pdf.field(x + 2.6 + (lw - 5.2) * 0.44, y + 14.8, "Date", (lw - 5.2) * 0.56)
    pdf.field(x + 2.6, y + 20.2, "Note", lw - 5.2)
    pdf.field(x + 2.6, y + 25.6, "Note", lw - 5.2)
    pdf.field(x + 2.6, y + 31.0, "By", (lw - 5.2) * 0.5)



def warranty_stickers(pdf):
    sticker_sheet(pdf, "WARRANTY STICKERS",
                  "On the lid of every machine we sell and every repair we warrant. 18 per sheet.",
                  warranty_sticker)


def seal_stickers(pdf):
    sticker_sheet(pdf, "SECURITY SEAL STICKERS",
                  "Over one chassis screw and one seam. A broken seal is how you prove someone else opened it.",
                  seal_sticker)


def tested_stickers(pdf):
    sticker_sheet(pdf, "SHELF / PRICE STICKERS",
                  "On the shelf edge in front of each machine — the three numbers customers ask for.",
                  tested_sticker)


def bench_stickers(pdf):
    pdf.add_page(format=A4)
    m = 9.0
    w = A4[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "BENCH · FAILURE · BLANK STICKERS", 8.2, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, "Row 1 = on the bench.  Row 2 = failed burn-in, do not list.  Row 3 = write your own.")
    pdf.set_text_color(*INK)
    rows = [opened_sticker] * 6 + [doa_sticker] * 6 + [blank_form] * 6
    def draw(pdf, x, yy, lw, lh, i):
        rows[i](pdf, x, yy, lw, lh, i)
    sticker_grid(pdf, 34.0, draw)
    pdf.foot("Cut on the marks. 18 per sheet. Do not print this sheet in colour — it must photocopy.")


def sticker_sheet(pdf, title, sub, fn, count=18):
    pdf.add_page(format=A4)
    m = 9.0
    w = A4[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, title.upper(), 8.2, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, sub)
    pdf.set_text_color(*INK)
    sticker_grid(pdf, 34.0, fn)
    pdf.foot("Cut on the marks. 18 per sheet.")



# =========================================================================
# 13. UNIT LABELS (A4)
# =========================================================================
def labels(pdf):
    pdf.add_page(format=A4)
    m = 9.0
    w = A4[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "ASSET TAG STICKERS — SS-001 AND UP", 8.2, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, "Stick on the base, beside the serial. One per laptop, from intake to sale. 18 per sheet.")
    pdf.set_text_color(*INK)
    sticker_grid(pdf, 34.0, unit_tag)
    pdf.foot("Cut on the marks. 18 per sheet. Or send this PDF to a sticker printer: 63.5 × 38 mm die-cut.")


# =========================================================================
# 14. BURN-IN SHEET (A4)
# =========================================================================
def burnin(pdf):
    pdf.add_page(format=A4)
    m = 9.0
    w = A4[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "72-HOUR BURN-IN SHEET", 9.0, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.8)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, "One per unit. No burn-in, no listing — this sheet is the evidence that the rule happened.")
    y += 9.0

    pdf.field(m, y, "Unit ID", w * 0.22)
    pdf.field(m + w * 0.25, y, "Serial", w * 0.34)
    pdf.field(m + w * 0.62, y, "Model", w * 0.38)
    y += 5.4
    pdf.field(m, y, "Started (date / time)", w * 0.30)
    pdf.field(m + w * 0.34, y, "Ends (date / time)", w * 0.30)
    pdf.field(m + w * 0.68, y, "Technician", w * 0.32)
    y += 7.0

    cols = ["Check", "Hr 0", "Hr 12", "Hr 24", "Hr 36", "Hr 48", "Hr 60", "Hr 72"]
    cw = [w * 0.36] + [w * 0.64 / 7] * 7
    rows = [["Still running / no freeze"] + [""] * 7,
            ["CPU temp (write °C)"] + [""] * 7,
            ["Battery % (unplugged test)"] + [""] * 7,
            ["No new dead pixels"] + [""] * 7,
            ["No unusual noise or smell"] + [""] * 7,
            ["Wi-Fi still connected"] + [""] * 7,
            ["Screenshots saved to job folder"] + [""] * 7]
    y = pdf.table(m, y, cw, cols, rows, rh=10.0, size=6.4, hdr_size=5.6)
    y += 4.0

    for label in ["Stress test used (what software, what load)", "Faults found during burn-in",
                  "Action taken (repaired / parts / repriced / rejected)"]:
        pdf.field(m, y, label, w)
        y += 6.2
    y += 1.0

    bx = m + w * 0.52
    pdf.box(m, y, w * 0.48, 32.0, 0.3)
    pdf.t(m + 1.8, y + 1.8, "RELEASE TO LISTING", 5.4, bold=True, spacing=0.7)
    pdf.checks(m + 1.8, y + 5.6, w * 0.44,
               ["72 hours completed", "QC checklist 31/31", "Wiped & verified", "Listed on Hamrobazaar",
                "Warranty card numbered"],
               cols=1, size=6.4, lh=4.8)
    y += 36.0
    pdf.sigs(y, ["Technician", "Owner sign-off"], gap=9.0, height=10.0)
    pdf.foot("A unit that fails burn-in is not a loss — it is a warranty claim you avoided.")


# =========================================================================
# 15–16. PRICE BOARD (A3) & COUNTER CARD (A5)
# =========================================================================
PRICES = [
    ("Diagnostic & written quotation", "waived if you go ahead", "NPR 500"),
    ("Windows install + drivers + updates", "your licence, your data kept", "1,200–2,000"),
    ("Full clean, thermal paste, fan service", "best value job in the shop", "1,500–2,500"),
    ("RAM upgrade (fitted)", "part extra", "500–800"),
    ("SSD upgrade + clone your old drive", "part extra", "1,000–1,800"),
    ("Keyboard replacement", "part extra, model dependent", "1,200–3,000"),
    ("Screen replacement", "part extra — quoted before ordering", "1,500–2,500"),
    ("Charging port / DC jack repair", "", "1,500–3,500"),
    ("Hinge repair or rebuild", "the most underpriced job in the trade", "2,000–4,000"),
    ("No-power / no-display board diagnosis", "quoted after diagnosis", "2,000–6,000"),
    ("Liquid damage assessment & clean", "no promise of success, honestly", "1,500–3,000"),
    ("Data recovery attempt", "no recovery, no fee", "3,000–8,000"),
    ("MacBook service (2015–2019)", "ask for a quote — parts are dearer", "from 2,000"),
]


def price_board(pdf):
    pdf.add_page(format=A3)
    m = 14.0
    w = A3[0] - 2 * m
    # black band
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, 0, A3[0], 52.0, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.t(m, 14, "SECOND SHIFT", 34, bold=True, spacing=3.0, color=(255, 255, 255))
    pdf.t(m, 30, "REPAIR · RESTORE · RESELL", 11, spacing=4.0, color=(215, 215, 215))
    pdf.set_font("DV", "", 9.5)
    pdf.set_text_color(230, 230, 230)
    pdf.set_xy(m, 38)
    pdf.cell(w, 5, "Laptop repair & tested second-hand laptops", align="R")
    pdf.set_text_color(*INK)

    y = 64.0
    colw = (w - 16) / 2

    pdf.t(m, y, "REPAIRS — STARTING PRICES", 10.0, bold=True, spacing=2.4)
    pdf.rule(m, y + 5.0, colw, 0.5)
    y += 9.0
    for name, det, cost in PRICES:
        pdf.set_font("DV", "", 11.6)
        pdf.set_xy(m, y)
        pdf.cell(colw * 0.76, 6, name)
        pdf.set_font("DV", "B", 11.6)
        pdf.set_xy(m + colw * 0.76, y)
        pdf.cell(colw * 0.24, 6, cost, align="R")
        if det:
            pdf.set_font("DV", "", 7.8)
            pdf.set_text_color(*GREY)
            pdf.set_xy(m, y + 6.4)
            pdf.cell(colw, 4, det)
            pdf.set_text_color(*INK)
        pdf.hline(m, y + 11.4, colw, 0.1, (200, 200, 200))
        y += 13.4

    y += 2.0
    pdf.t(m, y, "FOR OFFICES, SCHOOLS & INGOs", 10.0, bold=True, spacing=2.4)
    pdf.rule(m, y + 5.0, colw, 0.5)
    y += 9.0
    for name, det, cost in [("Annual maintenance contract", "per laptop, per year — two visits + priority bench", "1,200–2,000"),
                            ("On-site call-out, Kathmandu valley", "", "800–1,500"),
                            ("Bulk servicing (10+ laptops)", "quoted per batch", "ask us")]:
        pdf.set_font("DV", "", 10.0)
        pdf.set_xy(m, y)
        pdf.cell(colw * 0.76, 6, name)
        pdf.set_font("DV", "B", 10.0)
        pdf.set_xy(m + colw * 0.76, y)
        pdf.cell(colw * 0.24, 6, cost, align="R")
        if det:
            pdf.set_font("DV", "", 7.0)
            pdf.set_text_color(*GREY)
            pdf.set_xy(m, y + 5.6)
            pdf.cell(colw, 4, det)
            pdf.set_text_color(*INK)
        pdf.hline(m, y + 10.4, colw, 0.1, (200, 200, 200))
        y += 12.0

    # right column
    rx = m + colw + 16
    ry = 64.0
    pdf.box(rx, ry, colw, 13.0, 0.7)
    pdf.t(rx + 3, ry + 4.2, "EVERY REPAIR INCLUDES", 9.5, bold=True, spacing=1.6)
    ry += 17.0
    ry = pdf.para(rx, ry, colw,
                  "✓  Written quotation before any work\n"
                  "✓  Intake slip describing the machine as it arrived\n"
                  "✓  Invoice and parts warranty\n"
                  "✓  1–3 months warranty on parts we supply and our labour\n"
                  "✓  Your data never copied, never kept\n"
                  "✓  Callback if we are late — you will not have to chase us",
                  size=9.6, lh=7.6)
    ry += 9.0

    pdf.t(rx, ry, "SECOND-HAND LAPTOPS", 10.0, bold=True, spacing=2.4)
    pdf.rule(rx, ry + 5.0, colw, 0.5)
    ry += 9.0
    ry = pdf.para(rx, ry, colw,
                  "Every machine is opened, tested on 31 points, and run for 72 hours before it goes on the shelf.\n\n"
                  "3-month warranty on the machine. Printed invoice. Serial-numbered warranty card.\n\n"
                  "Current stock and photographs: ask at the counter, or message us — we send the serial number "
                  "and battery health before you come.", size=9.4, lh=6.4)
    ry += 9.0

    pdf.t(rx, ry, "WE BUY LAPTOPS TOO", 10.0, bold=True, spacing=2.4)
    pdf.rule(rx, ry + 5.0, colw, 0.5)
    ry += 9.0
    ry = pdf.para(rx, ry, colw,
                  "Fair price, paid the same day, and we will tell you honestly if it is worth more sold privately. "
                  "Bring the charger and any papers you have.\n\n"
                  "Bought back from us within 18 months? We pay 40–50% of what you paid.",
                  size=9.4, lh=6.4)
    ry += 9.0

    pdf.t(rx, ry, "THREE PROMISES", 10.0, bold=True, spacing=2.4)
    pdf.rule(rx, ry + 5.0, colw, 0.5)
    ry += 9.0
    pdf.para(rx, ry, colw,
             "1.  No invoice, no warranty — and you always get an invoice.\n"
             "2.  We quote before we work. No surprise bills.\n"
             "3.  If it is not worth repairing, we say so and charge you nothing for the opinion.",
             size=9.4, lh=6.4)

    # full-width call-to-action band — the phone number is the most-read thing on a shop wall
    by2 = A3[1] - 92.0
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, by2, A3[0], 34.0, style="F")
    pdf.t(m, by2 + 6.0, "SELLING YOUR LAPTOP?  WE PAY CASH THE SAME DAY.", 15.0, bold=True,
          spacing=1.4, color=(255, 255, 255))
    pdf.t(m, by2 + 15.5, "Bring it in with the charger — we test it in front of you and make an offer on the spot.",
          9.0, color=(200, 200, 200))
    pdf.set_font("DV", "B", 17.0)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(m, by2 + 22.0)
    pdf.cell(w * 0.62, 8, "☎  [98XXXXXXXX]")
    pdf.set_font("DV", "", 12.0)
    pdf.set_xy(m + w * 0.62, by2 + 23.4)
    pdf.cell(w * 0.38, 8, "WhatsApp same number  ·  Sun–Fri 10–19", align="R")
    pdf.set_text_color(*INK)

    # footer
    fy = A3[1] - 52.0
    pdf.rule(m, fy, w, 0.7)
    fy += 4.0
    pdf.para(m, fy, w * 0.72,
             "Prices are starting points, not final quotes. Parts cost more on some models, and we always quote in "
             "writing before ordering anything. The diagnostic fee is NPR 500 and is waived when you go ahead with "
             "the repair. Warranty covers faults that appear on their own; it does not cover drops, liquid, cracked "
             "screens, software or battery runtime. Goods sold are covered by Nepal's Consumer Protection Act, 2075, "
             "and our printed warranty terms.", size=8.0, lh=4.6)
    pdf.set_font("DV", "B", 11.0)
    pdf.set_xy(m + w * 0.74, fy)
    pdf.cell(w * 0.26, 6, "SECOND SHIFT", align="R")
    pdf.set_font("DV", "", 7.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m + w * 0.74, fy + 7.0)
    pdf.multi_cell(w * 0.26, 4.2,
                   "[Shop address], Kathmandu\n[98XXXXXXXX] · WhatsApp same number\nSun–Fri 10:00–19:00 · Sat closed",
                   align="R")
    pdf.set_text_color(*INK)


def counter_card(pdf):
    """A5 card that lives on the counter: prices on one half, promises on the other,
    a QR-sized block and the phone number at eye level."""
    pdf.add_page(format=A5)
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, 0, A5[0], 30.0, style="F")
    pdf.t(10, 7.0, "SECOND SHIFT", 20, bold=True, spacing=2.4, color=(255, 255, 255))
    pdf.t(10, 18.0, "REPAIR · RESTORE · RESELL", 7.8, spacing=3.2, color=(210, 210, 210))
    pdf.set_font("DV", "B", 7.2)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(10, 23.4)
    pdf.cell(A5[0] - 20, 4, "Laptop repair  ·  tested second-hand laptops  ·  we buy laptops", align="R")

    m = 10.0
    w = A5[0] - 2 * m
    y = 37.0

    pdf.t(m, y, "WHAT REPAIRS COST", 7.0, bold=True, spacing=1.3)
    pdf.rule(m, y + 3.6, w, 0.45)
    y += 6.6
    for name, cost in [("Diagnostic — waived if we repair", "500"),
                       ("Windows install, drivers, updates", "1,200–2,000"),
                       ("Full clean, thermal paste, fan", "1,500–2,500"),
                       ("RAM or SSD fitted (part extra)", "500–1,800"),
                       ("Keyboard or screen (part extra)", "1,200–3,000"),
                       ("Charging port / DC jack", "1,500–3,500"),
                       ("Hinge repair or rebuild", "2,000–4,000"),
                       ("Office AMC, per laptop per year", "1,200–2,000")]:
        pdf.set_font("DV", "", 8.6)
        pdf.set_xy(m, y)
        pdf.cell(w * 0.70, 5, name)
        pdf.set_font("DV", "B", 8.6)
        pdf.set_xy(m + w * 0.70, y)
        pdf.cell(w * 0.30, 5, cost, align="R")
        pdf.hline(m, y + 5.3, w, 0.1, (205, 205, 205))
        y += 6.4

    y += 2.0
    # promise block, inverted so it reads from across the counter
    bh = 25.0
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(m, y, w, bh, style="F")
    pdf.t(m + 4.0, y + 3.0, "WHAT YOU ALWAYS GET", 6.6, bold=True, spacing=1.6, color=(255, 255, 255))
    pdf.para(m + 4.0, y + 7.8, w - 8.0,
             "A written quote before any work.\n"
             "An invoice and a warranty on every job.\n"
             "Second-hand machines tested on 31 points and burned in for 72 hours.\n"
             "No invoice, no warranty — and you always get an invoice.",
             size=7.4, lh=3.9, color=(235, 235, 235))
    y += bh + 7.0

    pdf.rule(m, y, w, 0.45)
    y += 3.2
    pdf.set_font("DV", "B", 14.0)
    pdf.set_text_color(*INK)
    pdf.set_xy(m, y)
    pdf.cell(w, 6, "☎  [98XXXXXXXX]")
    pdf.set_font("DV", "", 7.4)
    pdf.set_xy(m, y + 7.4)
    pdf.cell(w, 3.4, "WhatsApp on the same number  ·  [Shop address], Ward ___, Kathmandu")
    pdf.set_xy(m, y + 11.4)
    pdf.cell(w, 3.4, "Sun–Fri 10:00–19:00  ·  Saturday closed  ·  Starting prices only, quoted before ordering.")


# =========================================================================
# 17–18. POSTERS (A3)
# =========================================================================
def poster_tested(pdf):
    pdf.add_page(format=A3)
    m = 0.0
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, 0, A3[0], 40.0, style="F")
    pdf.t(14, 11, "SECOND SHIFT", 22, bold=True, spacing=2.6, color=(255, 255, 255))
    pdf.t(14, 24, "REPAIR · RESTORE · RESELL", 8.4, spacing=3.6, color=(205, 205, 205))
    pdf.set_font("DV", "", 8.0)
    pdf.set_text_color(210, 210, 210)
    pdf.set_xy(14, 22)
    pdf.cell(A3[0] - 28, 5, "[Shop address], Kathmandu   ·   [98XXXXXXXX]", align="R")

    m = 16.0
    w = A3[0] - 2 * m
    y = 56.0
    pdf.set_text_color(*INK)
    pdf.set_font("DV", "B", 30)
    pdf.set_xy(m, y)
    pdf.multi_cell(w * 0.86, 12.6, "Every laptop we sell is opened\nand tested on 31 points.")
    y = pdf.get_y() + 4.0
    y = pdf.para(m, y, w * 0.80,
                 "Then it runs for 72 hours before it goes on the shelf. If it fails, it does not get sold — it goes "
                 "back to the bench. This is the list, and you are welcome to watch us work through it.",
                 size=12.0, lh=6.2, color=(60, 60, 60))
    y += 10.0

    left = ["Screen — dead pixels, bright spots, pressure marks", "Hinges — firm, no cracks at the mounts",
            "Keyboard — every single key typed", "Trackpad and buttons", "Every USB, HDMI, audio and card port",
            "Webcam and microphone", "Speakers at full volume, both channels", "Wi-Fi and Bluetooth, real connection test",
            "Charger — charges under load, correct wattage", "Battery health reported as a percentage",
            "Chassis — no cracks, no missing screws, feet intact", "Insides — no liquid residue, no bulging cells"]
    right = ["Drive health read from SMART, not guessed", "Fresh operating system, clean install",
             "All drivers present and working", "Updates applied before handover", "Sleep, hibernate and wake tested",
             "Reboot loop — five clean restarts", "Thermals under load, no throttling shutdown",
             "Fan noise and airflow checked", "No BIOS or firmware password",
             "MacBooks: Activation Lock and Find My off", "No school or office device management left on",
             "Storage erased and the erase verified"]
    third = ["72 hours of continuous running, logged twice a day", "Eight daylight photographs, including screen on",
             "Serial number photographed and recorded", "Battery percentage and drive health in the listing",
             "Price checked against what it actually sells for", "Warranty card printed and numbered",
             "Entered in the stock register — if it is not there, it is not for sale"]

    colw = (w - 24) / 2
    for head, items in [("Hardware", left), ("Software & storage", right)]:
        x = m if head == "Hardware" else m + colw + 24
        yy = y
        pdf.t(x, yy, head.upper(), 8.6, bold=True, spacing=2.2)
        pdf.rule(x, yy + 4.4, colw, 0.5)
        yy += 8.0
        start = 1 if head == "Hardware" else 13
        for i, item in enumerate(items):
            pdf.set_font("DV", "B", 8.0)
            pdf.set_xy(x, yy)
            pdf.cell(9, 5, "%02d" % (start + i))
            pdf.para(x + 9, yy, colw - 9, item, size=9.0, lh=4.6)
            pdf.hline(x, yy + 6.6, colw, 0.1, (190, 190, 190))
            yy += 8.4
    y = y + 12 * 8.4 + 15.0

    pdf.t(m, y, "BEFORE IT IS LISTED", 8.6, bold=True, spacing=2.2)
    pdf.rule(m, y + 4.4, colw, 0.5)
    y += 8.0
    for i, item in enumerate(third):
        pdf.set_font("DV", "B", 8.0)
        pdf.set_xy(m, y)
        pdf.cell(9, 5, "%02d" % (25 + i))
        pdf.para(m + 9, y, colw - 9, item, size=9.0, lh=4.6)
        pdf.hline(m, y + 6.6, colw, 0.1, (190, 190, 190))
        y += 8.4
    y += 6.0

    bx = m + colw + 24
    by = A3[1] - 118.0
    pdf.box(bx, by, colw, 62.0, 0.9)
    pdf.t(bx + 5, by + 5, "WHAT YOU GET WITH IT", 9.0, bold=True, spacing=1.8)
    pdf.para(bx + 5, by + 13, colw - 10,
             "A printed invoice.\nA serial-numbered 3-month warranty card.\nRepair within 7 days, replacement within "
             "15, refund less 2% a month.\nAnd a shop you can walk back into.", size=9.6, lh=7.0)

    pdf.para(m, A3[1] - 44.0, w,
             "A used machine is a used machine. We show you the scratches, the battery percentage and the age before "
             "you pay — that is why our prices are higher than a phone number in a Facebook group, and why you will "
             "still be using the laptop in a year.", size=8.4, lh=4.8, color=(70, 70, 70))


def poster_data(pdf):
    pdf.add_page(format=A3)
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, 0, A3[0], 40.0, style="F")
    pdf.t(14, 11, "SECOND SHIFT", 22, bold=True, spacing=2.6, color=(255, 255, 255))
    pdf.t(14, 24, "REPAIR · RESTORE · RESELL", 8.4, spacing=3.6, color=(205, 205, 205))
    pdf.set_font("DV", "", 8.0)
    pdf.set_text_color(210, 210, 210)
    pdf.set_xy(14, 22)
    pdf.cell(A3[0] - 28, 5, "[Shop address], Kathmandu   ·   [98XXXXXXXX]", align="R")

    m = 18.0
    w = A3[0] - 2 * m
    pdf.set_text_color(*INK)
    y = 62.0
    pdf.set_font("DV", "B", 36)
    pdf.set_xy(m, y)
    pdf.multi_cell(w * 0.8, 15.0, "Your files are not\nour business.")
    y = pdf.get_y() + 6.0
    y = pdf.para(m, y, w * 0.78,
                 "You are handing us a machine that contains your photographs, your messages, your bank app and "
                 "maybe your thesis. Here is exactly what happens to it.", size=13.0, lh=6.8, color=(60, 60, 60))
    y += 14.0

    colw = (w - 18) / 2
    pdf.set_draw_color(13, 92, 99)
    pdf.set_line_width(1.6)
    pdf.line(m, y, m, y + 62.0)
    pdf.t(m + 7, y, "WHAT WE DO", 10.0, bold=True, spacing=1.8)
    pdf.para(m + 7, y + 8.0, colw - 10,
             "We diagnose the fault and, where possible, fix it without touching your files.\n\n"
             "If the drive must be wiped, we ask you first and tell you what you will lose.\n\n"
             "Every drive that leaves this shop for resale is erased and the erase is verified.\n\n"
             "Every wipe is written on a certificate with the serial number and the method used.",
             size=10.0, lh=5.8)

    x2 = m + colw + 18
    pdf.set_draw_color(*INK)
    pdf.line(x2, y, x2, y + 62.0)
    pdf.t(x2 + 7, y, "WHAT WE NEVER DO", 10.0, bold=True, spacing=1.8)
    pdf.para(x2 + 7, y + 8.0, colw - 10,
             "We never copy your files. Not “just in case”, not to a USB, not to our own machine.\n\n"
             "We never browse your photos, messages or documents.\n\n"
             "We never keep a backup of a customer's data.\n\n"
             "We never discuss what was on a machine — not with you, not with anyone.",
             size=10.0, lh=5.8)

    by = y + 78.0
    pdf.box(m, by, w, 34.0, 0.9)
    pdf.para(m + 6, by + 6.0, w - 12,
             "One thing we ask of you: back up before you hand it in. We are repairers, not a backup service, and no "
             "warranty in the world covers a lost thesis. If you want your files, take them off before the machine "
             "comes to us — or ask us to help you, in front of you, on your own drive.",
             size=11.4, lh=6.6)

    # the wipe walk-through, on the poster, so the promise is not just a claim
    sy = by + 44.0
    pdf.t(m, sy, "WHAT HAPPENS TO THE DRIVE", 9.6, bold=True, spacing=1.8)
    pdf.rule(m, sy + 4.6, w, 0.5)
    sy += 10.0
    steps = [("1", "You tell us what matters", "Photos, a thesis, a client folder — save it first. Or ask us to, together, on your drive."),
             ("2", "We ask before wiping", "Nothing is erased without a yes from you, on paper, on the intake slip."),
             ("3", "The right erase for the drive", "SSDs get ATA Secure Erase; hard drives get a full overwrite pass."),
             ("4", "We check it worked", "It boots clean, with no accounts, no files and no old name left on it."),
             ("5", "We sign a certificate", "Serial number, method, date, technician — kept for three years, given on request.")]
    sw = (w - 4 * 8.0) / 5
    for i, (num, head, body_txt) in enumerate(steps):
        x = m + i * (sw + 8.0)
        pdf.set_fill_color(17, 17, 17)
        pdf.rect(x, sy, 9.0, 9.0, style="F")
        pdf.set_font("DV", "B", 11.0)
        pdf.set_text_color(255, 255, 255)
        pdf.set_xy(x, sy + 1.4)
        pdf.cell(9.0, 4.0, num, align="C")
        pdf.set_text_color(*INK)
        # heading gets its own lines under the number — never beside it
        pdf.para(x, sy + 12.0, sw, head, size=10.4, lh=5.2, color=INK)
        pdf.para(x, sy + 24.0, sw, body_txt, size=8.8, lh=4.9, color=(60, 60, 60))

    # closing band, so a floor-to-ceiling poster ends on the promise
    cy = sy + 46.0
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, cy, A3[0], 30.0, style="F")
    pdf.t(m, cy + 6.0, "Ask us anything about your data. Ask for the owner — not the counter.",
          13.0, bold=True, color=(255, 255, 255), spacing=0.4)
    pdf.t(m, cy + 16.0, "Every wipe is logged. Every log is kept for three years. Every drive we resell is verifiably empty.",
          9.6, color=(195, 195, 195))

    fy = A3[1] - 46.0
    pdf.para(m, fy, w * 0.68,
             "Devices left with us are stored in a locked cupboard, separately from stock, and covered under our shop "
             "insurance while in our custody. If you have any question about your data, ask for the owner — not the "
             "counter.", size=8.4, lh=4.6, color=(70, 70, 70))
    pdf.box(m + w * 0.74, fy, w * 0.26, 14.0, 0.9)
    pdf.t(m + w * 0.74 + 3, fy + 4.6, "SECOND SHIFT", 10.0, bold=True, spacing=1.8)


# =========================================================================
# 19. BUYING GUIDE (A4)
# =========================================================================
def buying_guide(pdf):
    pdf.add_page(format=A4)
    m = 11.0
    w = A4[0] - 2 * m
    y = pdf.masthead()
    y += 1.0
    pdf.set_font("DV", "B", 22)
    pdf.set_xy(m, y)
    pdf.multi_cell(w * 0.78, 9.6, "Selling your old laptop?\nWe pay cash, the same day.")
    y = pdf.get_y() + 3.0
    y = pdf.para(m, y, w * 0.74,
                 "We buy used laptops — working, half-working, or dead. Bring it in, we test it in front of you, and "
                 "we make an offer on the spot. No haggling games, no “come back tomorrow”.",
                 size=9.4, lh=5.0, color=(55, 55, 55))
    y += 5.0

    pdf.set_fill_color(240, 240, 240)
    pdf.rect(m, y, w, 13.0, style="F")
    pdf.para(m + 3, y + 3.0, w - 6,
             "The honest part: if your laptop is worth more sold privately, we tell you so, even though it costs us "
             "the sale. We would rather you come back when you need a repair.", size=8.6, lh=4.6)
    y += 18.0

    steps = [("Message us a photo and the model",
              "The sticker on the bottom, or just the model name. We will tell you roughly what it is worth before you travel."),
             ("Bring the laptop and the charger",
              "A missing charger knocks a real amount off the price. Bring any papers or the box if you have them; it helps, it is not required."),
             ("We test it while you watch — about 20 minutes",
              "Screen, keyboard, battery health, ports, drive, hinge. We show you the results on the screen. Nothing hidden, nothing invented."),
             ("You get an offer, and you can say no",
              "Take it or leave it — no pressure, and the fee for testing is zero."),
             ("Paid before you leave",
              "Cash, bank transfer, or eSewa / Khalti — your choice. We fill in a short purchase form with your ID and signature, so the laptop is cleanly and legally ours. That protects you as much as us.")]
    for i, (title, body) in enumerate(steps, 1):
        pdf.set_fill_color(17, 17, 17)
        pdf.rect(m, y, 9.0, 9.0, style="F")
        pdf.set_font("DV", "B", 11)
        pdf.set_text_color(255, 255, 255)
        pdf.set_xy(m, y + 1.8)
        pdf.cell(9.0, 5, str(i), align="C")
        pdf.set_text_color(*INK)
        pdf.t(m + 13, y + 1.0, title, 9.6, bold=True)
        y = pdf.para(m + 13, y + 5.6, w - 13, body, size=8.2, lh=4.2) + 4.0

    y += 2.0
    pdf.t(m, y, "WHAT WE PAY FOR", 8.0, bold=True, spacing=1.8)
    pdf.rule(m, y + 4.0, w * 0.46, 0.45)
    pdf.t(m + w * 0.52, y, "WHAT DECIDES THE PRICE", 8.0, bold=True, spacing=1.8)
    pdf.rule(m + w * 0.52, y + 4.0, w * 0.48, 0.45)
    y += 8.0
    left_text = ("ThinkPad T and X series · Dell Latitude 5000 and 7000 · HP EliteBook · MacBook Air and Pro "
                 "2015–2019 · most 8th-generation-i5-and-newer business laptops.\n\n"
                 "Not whitebox or no-name brands — we cannot get parts for them, so we cannot support them. We will "
                 "still tell you honestly what to do with it.")
    left_end = pdf.para(m, y, w * 0.46, left_text, size=8.2, lh=4.3)
    ry = y
    for label, note in [("Model and generation", "the biggest factor"), ("Battery health", "above 70% matters"),
                        ("Screen condition", "cracks and marks cost"), ("RAM and storage", "8GB and SSD minimum"),
                        ("Charger included", "yes or no"), ("Physical condition", "hinges, dents, liquid")]:
        pdf.set_font("DV", "", 8.0)
        pdf.set_xy(m + w * 0.52, ry)
        pdf.cell(w * 0.33, 4.4, label)
        pdf.set_font("DV", "", 7.0)
        pdf.set_text_color(*GREY)
        pdf.set_xy(m + w * 0.52 + w * 0.33, ry)
        pdf.cell(w * 0.15, 4.4, note, align="R")
        pdf.set_text_color(*INK)
        pdf.hline(m + w * 0.52, ry + 5.0, w * 0.48, 0.1, (190, 190, 190))
        ry += 6.2

    y = max(left_end, ry) + 6.0
    pdf.set_fill_color(240, 240, 240)
    pdf.rect(m, y, w, 20.0, style="F")
    pdf.para(m + 3, y + 3.4, w - 6,
             "Already bought from us? We buy it back within 18 months at 40–50% of what you paid, because we know "
             "exactly what condition it left in. That is the closest thing to a guaranteed resale value you will "
             "find in Kathmandu.", size=8.8, lh=4.6)
    pdf.foot("Second Shift · we buy, we repair, we resell · [Shop address], Kathmandu · [98XXXXXXXX]")

# =========================================================================
# BUILD
# =========================================================================
# =========================================================================
# 1–2. WARRANTY CARD (A6, front and back)
# =========================================================================
def warranty_card(pdf):
    pdf.add_page(format=A6)
    m = 7.0
    w = A6[0] - 2 * m
    y = pdf.masthead(compact=True)

    pdf.t(m, y, "WARRANTY CARD", 8.0, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.6)
    pdf.set_xy(m, y + 0.8)
    pdf.cell(w, 3, "Card no. W-______", align="R")
    y += 5.0

    rows = [("Unit ID", "Serial no."), ("Machine", ""), ("Invoice no.", "Sale date"), ("Buyer", "Valid until")]
    for a, b in rows:
        if b:
            pdf.field(m, y, a, (w - 4) * 0.46)
            pdf.field(m + (w - 4) * 0.54, y, b, (w - 4) * 0.46, accent=(b == "Valid until"))
        else:
            pdf.field(m, y, a, w)
        y += 5.2
    y += 1.2

    box_h = 24.0
    pdf.box(m, y, w, box_h, 0.4)
    pdf.t(m + 2, y + 1.8, "OUR PROMISE — THREE MONTHS", 5.8, bold=True, spacing=0.7)
    pdf.para(m + 2, y + 5.4, w - 4,
             "1.  This machine passed a 31-point test and ran 72 hours before it was listed.\n"
             "2.  If it fails on its own, we repair it within 7 working days.\n"
             "3.  If we cannot repair it, we replace it within 15 working days.\n"
             "4.  If we cannot replace it, you get a refund less 2% per month of use.",
             size=6.4, lh=3.6)
    y += box_h + 2.2

    pdf.para(m, y, w,
             "NOT COVERED: drops, cracks, liquid damage, cosmetic wear, software and viruses, "
             "battery runtime after 30 days, fan clogging, surge or lightning damage, theft, and data loss.",
             size=5.6, lh=3.0)
    y = pdf.get_y() + 0.8
    pdf.para(m, y, w,
             "VOID if the serial or seal is altered, if the machine is opened by anyone else, "
             "or if it is used for crypto mining or as a server.",
             size=5.6, lh=3.0, bold=True)
    y = pdf.get_y() + 3.0

    pdf.sigs(y, ["Buyer signature", "For Second Shift"], gap=5.0, height=7.0)
    pdf.foot("Keep this card. No card and no invoice means no warranty.")

    # ---- back ----
    pdf.add_page(format=A6)
    y = pdf.masthead(compact=True)
    y = pdf.doctitle(y, "How to make a claim", size=8.0)
    y += 1.4
    pdf.para(m, y, w,
             "1.  Call or WhatsApp us on the number overleaf. Tell us the unit ID and the fault.\n"
             "2.  Bring the machine and this card to the shop — and the charger.\n"
             "3.  Back up your files first. We may need to wipe the drive to test it.\n"
             "4.  You get a job sheet with a date on it. We call you within 7 working days.",
             size=6.4, lh=3.6)
    y = pdf.get_y() + 2.6

    pdf.t(m, y, "WHAT YOUR WARRANTY COVERS", 5.6, bold=True, spacing=0.7)
    pdf.rule(m, y + 2.8, w, 0.3)
    y += 4.4
    for label, period in [("Refurbished laptop — whole machine", "3 months"),
                          ("Parts we supplied and fitted", "1–3 months"),
                          ("Battery — holds charge only, not hours", "1 month"),
                          ("Screen panel defects — not cracks", "2 weeks")]:
        pdf.set_font("DV", "", 6.2)
        pdf.set_xy(m, y)
        pdf.cell(w * 0.72, 3.6, label)
        pdf.set_font("DV", "B", 6.2)
        pdf.set_xy(m + w * 0.72, y)
        pdf.cell(w * 0.28, 3.6, period, align="R")
        pdf.hline(m, y + 4.0, w, 0.12, LIGHT)
        y += 5.0

    y += 1.6
    pdf.para(m, y, w, "Report within 7 days of a fault appearing. A small fault left for a month "
                      "usually becomes damage we cannot cover.", size=6.0, lh=3.2)
    y = pdf.get_y() + 3.2

    pdf.box(m, y, w, 19.0, 0.3)
    pdf.set_fill_color(244, 244, 244)
    pdf.rect(m, y, w, 19.0, style="F")
    pdf.box(m, y, w, 19.0, 0.3)
    pdf.t(m + 1.8, y + 1.6, "SECOND SHIFT", 5.4, bold=True, spacing=0.6)
    yy = y + 5.0
    for lab in ["address", "phone / WhatsApp", "PAN"]:
        pdf.field(m + 1.8, yy, lab, w - 3.6)
        yy += 4.4
    pdf.foot("Terms issued under Nepal's Consumer Protection Act, 2075.")


# =========================================================================
# 3–4. INVOICES
# =========================================================================
def _invoice_head(pdf, title, right_note):
    y = pdf.masthead()
    m = 9.0
    w = pdf.w - 2 * m
    pdf.t(m, y, title.upper(), 10.0, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.8)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.2)
    pdf.cell(w, 3, right_note)
    y += 7.0
    # VAT line on the masthead
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*INK)
    return y


def sale_invoice(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = _invoice_head(pdf, "Tax invoice — sale of goods", "TAX INVOICE  ·  SALE OF GOODS")
    y += 1.0

    pdf.field(m, y, "Invoice no.", w * 0.30)
    pdf.field(m + w * 0.34, y, "Date (AD)", w * 0.28)
    pdf.field(m + w * 0.66, y, "Date (BS)", w * 0.30)
    y += 5.4
    pdf.field(m, y, "Buyer name", w * 0.44)
    pdf.field(m + w * 0.48, y, "Phone", w * 0.22)
    pdf.field(m + w * 0.74, y, "Buyer PAN", w * 0.24)
    y += 6.4

    rows = [
        ["1", "Used / refurbished laptop — brand, model, CPU / RAM / storage:\n\nSerial no.:                    HST / HS code:", "      ", "      "],
        ["2", "Accessories supplied:  charger ☐   bag ☐   mouse ☐   other:", "", ""],
        ["3", "", "", ""],
    ]
    y = pdf.table(m, y, [8, w - 48, 16, 24], ["S.N.", "Description of goods", "Unit ID", "Amount (NPR)"],
                  rows, rh=17.0)
    y += 3.0

    left_w = w * 0.53
    pdf.box(m, y, left_w, 23.0, 0.3)
    pdf.t(m + 1.8, y + 1.6, "WARRANTY ON THIS SALE", 5.4, bold=True, spacing=0.6)
    pdf.para(m + 1.8, y + 5.0, left_w - 3.6,
             "☐  3 months, per card W-______\n☐  No warranty (sold as-is)", size=6.2, lh=3.2)
    pdf.para(m + 1.8, y + 12.4, left_w - 3.6,
             "Repair → replace → refund less 2% per month. Excludes drops, liquid, software, battery runtime.",
             size=5.4, lh=2.9)

    tx = m + w * 0.58
    y = pdf.totals(tx, y, [("Subtotal", "—", False), ("Less discount", "—", False),
                           ("Taxable value", "—", False), ("VAT 13%", "—", False),
                           ("TOTAL (NPR)", "—", True)], w * 0.42)
    y += 1.6
    pdf.field(m, y, "In words", w)
    y += 6.0
    pdf.checks(m, y, w * 0.55, ["Cash", "eSewa", "Khalti", "Bank", "Fonepay"], cols=3, size=6.4, lh=4.0)
    pdf.sigs(y - 0.5, ["Buyer signature", "For Second Shift"], gap=6.0, height=9.0)
    pdf.foot("Keep this invoice — it is your warranty and your proof of purchase.", "Second Shift · Kathmandu")


def service_invoice(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = _invoice_head(pdf, "Service invoice — repair", "SERVICE INVOICE  ·  REPAIR")
    y += 1.0
    pdf.field(m, y, "Invoice no.", w * 0.30)
    pdf.field(m + w * 0.34, y, "Job no.", w * 0.28)
    pdf.field(m + w * 0.66, y, "Date (AD / BS)", w * 0.30)
    y += 5.4
    pdf.field(m, y, "Customer", w * 0.36)
    pdf.field(m + w * 0.40, y, "Phone", w * 0.22)
    pdf.field(m + w * 0.66, y, "Machine / serial", w * 0.32)
    y += 6.2

    rows = [["1", "", "      ", "      "], ["2", "", "", ""], ["3", "", "", ""], ["4", "", "", ""]]
    y = pdf.table(m, y, [8, w - 52, 20, 24], ["S.N.", "Work done / part supplied", "Part warranty", "Amount"],
                  rows, rh=8.0)
    y += 3.0

    left_w = w * 0.53
    pdf.box(m, y, left_w, 20.0, 0.3)
    pdf.t(m + 1.8, y + 1.6, "DIAGNOSTIC", 5.4, bold=True, spacing=0.6)
    pdf.para(m + 1.8, y + 5.2, left_w - 3.6,
             "NPR 500 charged on intake and waived if you proceed with the repair.\n\nFault found: ______________________",
             size=5.8, lh=3.2)

    tx = m + w * 0.58
    y = pdf.totals(tx, y, [("Parts", "—", False), ("Labour", "—", False),
                           ("Diagnostic (waived)", "—", False), ("VAT 13%", "—", False),
                           ("TOTAL (NPR)", "—", True)], w * 0.42)
    y += 2.4
    pdf.para(m, y, w,
             "Repair warranty: parts we supplied and fitted are covered 1–3 months as noted above; our labour is "
             "covered for the same period. This does not cover a new or unrelated fault, physical damage, liquid, "
             "or software. No invoice means no warranty.", size=5.8, lh=3.1)
    y = pdf.get_y() + 2.6
    pdf.field(m, y, "Collected by", w * 0.44)
    pdf.field(m + w * 0.48, y, "Phone", w * 0.30)
    pdf.field(m + w * 0.80, y, "Date", w * 0.20)
    y += 6.2
    pdf.sigs(y, ["Received by customer — goods in working order", "For Second Shift"], gap=6.0, height=10.0)
    pdf.foot("Uncollected 60 days after completion: written notice, then the stock procedure.",
             "Second Shift · Kathmandu")


# =========================================================================
# 5. INTAKE SLIP
# =========================================================================
def intake_slip(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "DEVICE INTAKE SLIP", 9.6, bold=True, spacing=1.2)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.2)
    pdf.cell(w, 3, "DEVICE RECEIVED FOR SERVICE")
    pdf.set_xy(m, y + 4.2)
    pdf.cell(w, 3, "Part 1 — office copy   |   Part 2 — customer copy", align="R")
    y += 7.2

    pdf.field(m, y, "Job no.", w * 0.22)
    pdf.field(m + w * 0.26, y, "Date in (AD)", w * 0.26)
    pdf.field(m + w * 0.56, y, "Time", w * 0.14)
    pdf.field(m + w * 0.74, y, "Date (BS)", w * 0.26)
    y += 4.7
    pdf.field(m, y, "Customer", w * 0.40)
    pdf.field(m + w * 0.44, y, "Phone", w * 0.26)
    pdf.field(m + w * 0.74, y, "Alt. contact", w * 0.26)
    y += 4.7
    pdf.field(m, y, "ID seen", w * 0.30)
    pdf.field(m + w * 0.34, y, "ID number", w * 0.30)
    pdf.field(m + w * 0.68, y, "Entered by", w * 0.32)
    y += 5.2

    y = pdf.section(y, "1 · The machine")
    pdf.field(m, y, "Brand / model", w * 0.46)
    pdf.field(m + w * 0.50, y, "Serial no.", w * 0.50)
    y += 4.6
    pdf.field(m, y, "CPU / RAM / storage", w * 0.52)
    pdf.field(m + w * 0.56, y, "Accessories left", w * 0.44)
    y += 5.0
    y = pdf.checks(m, y, w, ["Charger", "Bag", "Mouse", "Dongle / adapter", "External drive", "Nothing else"],
                   cols=3, size=6.4, lh=3.8)
    y += 1.0

    y = pdf.section(y, "2 · Fault reported by the customer")
    pdf.box(m, y, w, 9.5, 0.3)
    y += 11.0
    y = pdf.checks(m, y, w, ["No power", "No display", "Slow / hangs", "Overheating", "Keyboard",
                             "Screen damage", "Charging", "Liquid", "Wi-Fi", "Software", "Other"],
                   cols=4, size=6.2, lh=3.7)
    y += 1.1

    y = pdf.section(y, "3 · Condition at intake — mark it, do not describe it")
    # laptop outline
    ox, oy, ow, oh = m, y, 46.0, 25.0
    pdf.set_line_width(0.35)
    pdf.rect(ox, oy, ow, oh * 0.72)
    pdf.set_dash_pattern(dash=1.2, gap=1.2)
    pdf.rect(ox + 3, oy + 3, ow - 6, oh * 0.72 - 6)
    pdf.set_dash_pattern()
    pdf.set_font("DV", "", 5.0)
    pdf.set_text_color(*GREY)
    pdf.set_xy(ox, oy + oh * 0.46)
    pdf.cell(ow, 3, "LID / TOP  —  scratch · dent · crack here", align="C")
    pdf.rect(ox, oy + oh * 0.72 + 1.6, ow, 5.0)
    pdf.set_xy(ox, oy + oh * 0.72 + 1.8)
    pdf.cell(ow, 3, "BASE  —  keyboard · palm rest · ports", align="C")
    pdf.set_text_color(*INK)
    pdf.para(ox, oy + oh + 2.4, ow,
             "D dent · S scratch · C crack · P pressure · W liquid",
             size=4.4, lh=2.4, color=GREY)

    y2 = y + 13.0
    y2 = pdf.checks(m + ow + 5, y2, w - ow - 5,
                    ["Hinges firm / loose", "Screen original / replaced", "Dead pixels seen: ____",
                     "Battery present / missing", "Drive present / missing", "Screws complete / missing",
                     "Warranty seal intact / broken", "Previous repair by others"],
                    cols=2, size=6.2, lh=4.0)
    y = max(y + oh + 9.6, y2) + 0.4

    y = pdf.section(y, "4 · Powers on?")
    y = pdf.checks(m, y, w, ["Boots to OS", "Boots to BIOS only", "No power at all", "Not tested — customer refused"],
                   cols=2, size=6.4, lh=3.8)
    y += 0.8

    y = pdf.section(y, "5 · Terms the customer agrees to by signing")
    y = pdf.para(m, y, w,
                 "1.  A diagnostic fee of NPR 500 applies, waived if the repair proceeds. A quotation is given before "
                 "any paid work; work beyond the quotation needs fresh approval.\n"
                 "2.  Back up your data before handing the device in. We are not responsible for data loss of any kind. "
                 "We may wipe the drive to test it.\n"
                 "3.  We are not responsible for faults not listed above, or for faults that develop in components "
                 "already marked as damaged at intake.\n"
                 "4.  Devices must be collected within 60 days of being notified as ready. After written notice, "
                 "uncollected devices may be sold to recover costs.\n"
                 "5.  The device is insured while in our custody and stored locked, separately from stock.\n"
                 "6.  Our repair warranty is 1–3 months on parts we supplied and on our labour.",
                 size=5.2, lh=2.72)
    y = pdf.get_y() + 3.0
    pdf.sigs(y, ["Customer signature · date · time", "Received by (Second Shift)"], gap=7.0, height=6.5)
    pdf.foot("Photographs at intake:  ☐ front  ☐ back  ☐ lid  ☐ base  ☐ screen on  ☐ serial",
             "Job no. __________")


# =========================================================================
# 6. PURCHASE FORM
# =========================================================================
def purchase_form(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "PURCHASE FORM", 9.6, bold=True, spacing=1.2)
    pdf.set_font("DV", "", 5.8)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.0)
    pdf.cell(w, 3, "PURCHASE NO. P-______  ·  seller declaration of ownership")
    y += 7.8

    y = pdf.section(y, "1 · Seller")
    pdf.field(m, y, "Full name", w * 0.46)
    pdf.field(m + w * 0.50, y, "Phone", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Address", w * 0.98)
    y += 5.0
    pdf.field(m, y, "ID type", w * 0.28)
    pdf.field(m + w * 0.32, y, "ID number", w * 0.32)
    pdf.field(m + w * 0.68, y, "ID photo taken", w * 0.30)
    y += 6.0
    y = pdf.checks(m, y, w, ["Citizenship", "Driving licence", "Passport", "Student ID + guardian phone",
                             "Seller photographed with the device", "Seller is the original owner"],
                   cols=2, size=6.4, lh=4.0)
    y += 1.0

    y = pdf.section(y, "2 · The device")
    pdf.field(m, y, "Brand / model", w * 0.46)
    pdf.field(m + w * 0.50, y, "Serial no.", w * 0.50)
    y += 5.0
    pdf.field(m, y, "CPU / RAM / storage", w * 0.52)
    pdf.field(m + w * 0.56, y, "Age of machine", w * 0.44)
    y += 5.0
    pdf.field(m, y, "Original bill / box", w * 0.46)
    pdf.field(m + w * 0.50, y, "Accessories", w * 0.50)
    y += 6.2

    y = pdf.section(y, "3 · Tested before paying — tick only what you actually did")
    y = pdf.checks(m, y, w, ["Opened the machine", "Booted to OS", "Every key typed", "All ports",
                             "Webcam + mic", "Wi-Fi + Bluetooth", "Speakers", "Battery health ____%",
                             "Charger charges", "Screen: no dead pixels", "Hinges firm", "Drive health (SMART)",
                             "No liquid inside", "MacBook: Activation Lock OFF", "MacBook: Find My OFF",
                             "No MDM enrolment"],
                   cols=3, size=6.2, lh=3.9)
    y += 1.8

    y = pdf.section(y, "4 · Price agreed")
    for label, value in [("Agreed purchase price", "NPR ________________"),
                         ("Paid by", "☐ Cash   ☐ Bank   ☐ eSewa / Khalti"),
                         ("Expected resale (Margin Calc)", "NPR ________________"),
                         ("This price as % of resale (must be ≤55%)", "________ %")]:
        pdf.set_font("DV", "", 6.8)
        pdf.set_xy(m, y)
        pdf.cell(w * 0.55, 4.4, label)
        pdf.set_xy(m + w * 0.55, y)
        pdf.cell(w * 0.45, 4.4, value, align="R")
        pdf.hline(m, y + 5.0, w, 0.12, LIGHT)
        y += 6.2
    y += 1.6

    y = pdf.section(y, "5 · Seller's declaration")
    y = pdf.para(m, y, w,
                 "I declare that this device is my own property, that I am entitled to sell it, that it is not stolen, "
                 "not under hire purchase, not pledged as security, and not subject to any third-party claim. I confirm "
                 "the serial number recorded above is genuine and unaltered. I have been paid the amount stated, in full, "
                 "and I have no further claim on this device.", size=6.2, lh=3.3)
    y = pdf.get_y() + 5.0
    pdf.sigs(y, ["Seller signature · thumbprint · date", "For Second Shift"], gap=7.0, height=10.0)
    pdf.foot("Internal: unit ID assigned SS-______  ·  entered in Stock Register ☐  ·  burn-in started ☐")


# =========================================================================
# 7–8. JOB SHEET & HANDOVER
# =========================================================================
def job_sheet(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead(compact=True)
    pdf.t(m, y, "REPAIR AUTHORISATION & JOB SHEET", 8.4, bold=True, spacing=1.0)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.6)
    pdf.cell(w, 3, "STAYS IN THE SHOP  ·  job no. ________  ·  intake slip no. ________")
    y += 7.0

    pdf.field(m, y, "Customer", w * 0.46)
    pdf.field(m + w * 0.50, y, "Phone", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Machine", w * 0.52)
    pdf.field(m + w * 0.56, y, "Serial", w * 0.44)
    y += 6.0

    y = pdf.section(y, "Diagnosis")
    for label in ["Fault confirmed", "Root cause", "Parts required"]:
        pdf.field(m, y, label, w * 0.98)
        y += 5.2
    pdf.set_font("DV", "", 5.5)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y - 0.6)
    pdf.cell(26, 3, "DATA AT RISK?")
    pdf.set_text_color(*INK)
    pdf.set_font("DV", "", 6.4)
    pdf.set_xy(m + 27, y - 0.6)
    pdf.cell(w - 27, 3, "☐ No    ☐ Yes — customer told to back up    ☐ Drive may need replacing")
    y += 5.8

    y = pdf.section(y, "Quotation approved by the customer")
    pdf.field(m, y, "Parts", w * 0.30)
    pdf.field(m + w * 0.34, y, "Labour", w * 0.30)
    pdf.field(m + w * 0.68, y, "Diagnostic", w * 0.30)
    y += 5.0
    pdf.field(m, y, "Total quoted", w * 0.98, accent=True)
    y += 5.6
    y = pdf.para(m, y, w,
                 "Approved:  ☐ In person   ☐ Phone (time ______)   ☐ WhatsApp (screenshot saved)   "
                 "☐ Message only — NO approval          Date / time ______________", size=6.0, lh=3.4)
    y += 2.0

    y = pdf.section(y, "Bench record")
    for label in ["Work done", "Parts fitted (own warranty)", "Serial / part numbers used", "Fault photos saved"]:
        pdf.field(m, y, label, w * 0.98)
        y += 5.2
    pdf.field(m, y, "Time on bench — started / finished / hours", w * 0.98)
    y += 6.4

    pdf.box(m, y, w * 0.56, 26.0, 0.3)
    pdf.t(m + 1.6, y + 1.6, "BEFORE YOU CALL THE CUSTOMER", 5.2, bold=True, spacing=0.6)
    pdf.checks(m + 1.6, y + 5.0, w * 0.52,
               ["Fault fixed, tested twice", "No new fault introduced", "All screws back, seals applied",
                "Drive wiped or handled as agreed", "Customer files not copied"],
               cols=1, size=6.0, lh=4.2)

    bx = m + w * 0.60
    pdf.box(bx, y, w * 0.40, 26.0, 0.3)
    pdf.set_fill_color(244, 244, 244)
    pdf.rect(bx, y, w * 0.40, 26.0, style="F")
    pdf.box(bx, y, w * 0.40, 26.0, 0.3)
    pdf.t(bx + 1.6, y + 1.6, "MONEY", 5.2, bold=True, spacing=0.6)
    pdf.para(bx + 1.6, y + 5.4, w * 0.36,
             "Parts cost  NPR __________\n\nCharged      NPR __________\n\nGross         NPR __________",
             size=6.0, lh=3.6)
    y += 29.0

    pdf.sigs(y, ["Technician", "Checked by (second pair of eyes)"], gap=7.0, height=8.0)
    pdf.foot("Photograph this sheet for the customer's WhatsApp update.")


def handover(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead(compact=True)
    pdf.t(m, y, "HANDOVER CHECKLIST", 8.6, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, "ONE PER DEVICE  ·  job no. ________  ·  keeps the bench honest")
    y += 7.4

    pdf.field(m, y, "Customer", w * 0.46)
    pdf.field(m + w * 0.50, y, "Phone", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Collected by", w * 0.46)
    pdf.field(m + w * 0.50, y, "Date / time out", w * 0.50)
    y += 6.0

    y = pdf.section(y, "Shown to the customer, working, before payment")
    y = pdf.checks(m, y, w, ["Powers on and boots", "Screen, brightness", "Keyboard, trackpad",
                             "Wi-Fi connected", "Sound", "Charging", "USB / HDMI", "Battery % ______",
                             "Webcam", "Original fault demonstrated fixed"],
                   cols=3, size=6.4, lh=4.0)
    y += 3.2

    y = pdf.section(y, "Paper given to the customer")
    y = pdf.checks(m, y, w, ["Invoice", "Warranty card (number recorded)", "Signed intake slip returned",
                             "Old parts returned or offered", "Charger and accessories back"],
                   cols=2, size=6.4, lh=4.0)
    y += 3.2

    y = pdf.section(y, "Said out loud, every time")
    pdf.box(m, y, w, 22.0, 0.3)
    pdf.para(m + 2.2, y + 2.0, w - 4.4,
             "“This is tested and working. Your warranty runs to ____________. It does not cover drops, spills, "
             "cracked screens or software. Keep the card and the invoice — no card, no warranty. If anything goes "
             "wrong, call this number before anyone else opens it.”", size=6.6, lh=3.6)
    y += 25.0

    y = pdf.checks(m, y, w, ["Asked for a Google review, in person", "Asked if they know anyone selling a laptop",
                             "Added to WhatsApp list (with consent)"], cols=1, size=6.6, lh=4.2)
    y += 3.0
    pdf.sigs(y, ["Customer signature — received in working order", "Handed over by"], gap=7.0, height=10.0)
    pdf.foot("Uncollected after 60 days? Written notice, then the stock procedure.")


# =========================================================================
# 9. QUOTATION & AUTHORISATION
# =========================================================================
def quotation(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead(compact=True)
    pdf.t(m, y, "QUOTATION & AUTHORISATION", 8.6, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.8)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, "QUOTATION NO. Q-________  ·  JOB NO. ________  ·  one signature, no argument")
    y += 7.4

    pdf.field(m, y, "Customer", w * 0.46)
    pdf.field(m + w * 0.50, y, "Phone", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Machine", w * 0.52)
    pdf.field(m + w * 0.56, y, "Serial", w * 0.44)
    y += 6.2

    y = pdf.section(y, "What we found")
    pdf.box(m, y, w, 14.0, 0.3)
    y += 16.0

    y = pdf.section(y, "What it costs")
    rows = [["Part —", "", "      "], ["Part —", "", ""], ["Labour", "", ""],
            ["Diagnostic", "", "waived"]]
    y = pdf.table(m, y, [w - 52, 26, 26], ["Item", "NPR", "Warranty on part"], rows, rh=7.4)
    pdf.set_font("DV", "B", 7.6)
    pdf.set_xy(m, y + 1.0)
    pdf.cell(w * 0.55, 5, "TOTAL QUOTED", align="R")
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.2)
    pdf.line(m + w * 0.57, y + 6.0, m + w, y + 6.0)
    pdf.line(m + w * 0.57, y + 6.6, m + w, y + 6.6)
    y += 9.0

    pdf.box(m, y, w * 0.48, 15.0, 0.3)
    pdf.t(m + 1.6, y + 1.5, "TIME", 5.2, bold=True, spacing=0.6)
    pdf.para(m + 1.6, y + 5.0, w * 0.44,
             "Ready in approximately ____ working days. We call you when it is ready — and if it takes longer.",
             size=5.6, lh=3.0)
    bx = m + w * 0.52
    pdf.box(bx, y, w * 0.48, 15.0, 0.3)
    pdf.t(bx + 1.6, y + 1.5, "IF IT CANNOT BE FIXED", 5.2, bold=True, spacing=0.6)
    pdf.para(bx + 1.6, y + 5.0, w * 0.44,
             "No repair, no labour charge. Diagnostic NPR 500 only. We tell you the truth early rather than late.",
             size=5.6, lh=3.0)
    y += 18.0

    y = pdf.section(y, "The three things you are agreeing to")
    y = pdf.para(m, y, w,
                 "1.  Price. The total above, and nothing more. If we open it and find something worse, we stop and "
                 "ask you again — we do not spend your money without your word.\n"
                 "2.  Data. Back up your files before you leave it. We are not responsible for data loss; we may "
                 "need to wipe or replace the drive to test the repair.\n"
                 "3.  Warranty. Parts we fit and our labour carry the warranty printed on your invoice, 1–3 months. "
                 "It does not cover new or unrelated faults, physical damage, liquid, or software.",
                 size=6.0, lh=3.3)
    y = pdf.get_y() + 3.4

    y = pdf.section(y, "Decision")
    y = pdf.checks(m, y, w, ["GO AHEAD — at the quoted total", "DECLINE — return it as it is, diagnostic only",
                             "SECOND OPINION — hold it, I will call you"], cols=1, size=7.0, lh=5.0)
    y += 3.0
    pdf.sigs(y, ["Customer signature · date", "For Second Shift"], gap=7.0, height=10.0)
    pdf.foot("Approval by phone or WhatsApp is valid if the screenshot is attached: ☐ attached")


# =========================================================================
# 10–11. WARRANTY CLAIM & REFUSAL
# =========================================================================
def warranty_claim(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "WARRANTY CLAIM", 9.6, bold=True, spacing=1.2)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.0)
    pdf.cell(w, 3, "WARRANTY CLAIM  ·  INSPECTION RECORD")
    pdf.set_xy(m, y + 4.0)
    pdf.cell(w, 3, "Claim no. W-________   ·   received by ________   ·   date ________", align="R")
    y += 7.8

    y = pdf.section(y, "1 · Identify the sale")
    pdf.field(m, y, "Customer", w * 0.46)
    pdf.field(m + w * 0.50, y, "Phone", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Unit ID", w * 0.30)
    pdf.field(m + w * 0.34, y, "Serial", w * 0.40)
    pdf.field(m + w * 0.78, y, "Sale date", w * 0.20)
    y += 6.0
    y = pdf.checks(m, y, w, ["Original invoice seen", "Warranty card seen", "Still inside warranty",
                             "Seal intact", "Serial matches register", "MISSING PAPER — NO WARRANTY"],
                   cols=2, size=6.4, lh=4.0)
    y += 1.0

    y = pdf.section(y, "2 · The fault")
    pdf.box(m, y, w, 12.0, 0.3)
    y += 14.0
    y = pdf.checks(m, y, w, ["No power", "No display", "Overheating", "Charging", "Keyboard / trackpad",
                             "Battery", "Wi-Fi", "Storage", "Physical damage claimed"],
                   cols=3, size=6.4, lh=4.0)
    y += 1.2

    y = pdf.section(y, "3 · Inspection — be specific, this is what protects you")
    for label, value in [("Damage seen", "☐ None  ☐ Dents  ☐ Cracks  ☐ Liquid  ☐ Pressure marks  ☐ Opened by others"),
                         ("Seal / serial", "☐ Intact     ☐ Missing     ☐ Altered"),
                         ("Cause assessment", "")]:
        pdf.set_font("DV", "", 5.5)
        pdf.set_text_color(*GREY)
        pdf.set_xy(m, y)
        pdf.cell(30, 4, label.upper())
        pdf.set_text_color(*INK)
        pdf.set_font("DV", "", 6.0)
        pdf.set_xy(m + 31, y)
        pdf.cell(w - 31, 4, value)
        pdf.hline(m, y + 4.6, w, 0.12, LIGHT)
        y += 5.8
    pdf.set_font("DV", "", 5.5)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y)
    pdf.cell(30, 4, "COVERED?")
    pdf.set_text_color(*INK)
    pdf.set_font("DV", "B", 6.4)
    pdf.set_xy(m + 31, y)
    pdf.cell(w - 31, 4, "☐ YES        ☐ NO — reason: ______________________________")
    y += 7.0

    y = pdf.section(y, "4 · Remedy chosen (in this order)")
    y = pdf.checks(m, y, w, ["REPAIR — within 7 working days", "REPLACE — equivalent unit within 15 days",
                             "REFUND — invoice less 2% per month of use", "GOODWILL — borderline, covered once"],
                   cols=2, size=6.4, lh=4.2)
    y += 1.6
    pdf.field(m, y, "Promised by", w * 0.46)
    pdf.field(m + w * 0.50, y, "Actual cost to us", w * 0.50)
    y += 6.6
    pdf.sigs(y, ["Customer · device left for repair", "For Second Shift"], gap=7.0, height=9.0)
    pdf.foot("Log this in the Warranty Register the same day. Refused claims are data, not failures.")


def refusal_note(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "WARRANTY DECISION — NOT COVERED", 8.8, bold=True, spacing=1.0)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.0)
    pdf.cell(w, 3, "Claim no. W-________     ·     date ________")
    y += 9.0

    pdf.set_font("DV", "", 8.0)
    pdf.set_text_color(*INK)
    pdf.set_xy(m, y)
    pdf.cell(w, 5, "Dear ______________________________,")
    y += 8.0

    y = pdf.para(m, y, w,
                 "We have inspected your ________________________ (unit SS-______, serial ____________________) "
                 "against warranty card W-______.", size=7.6, lh=4.0)
    y += 3.0
    pdf.para(m, y, w, "The fault is not covered because:", size=7.8, lh=4.0, bold=True)
    y = pdf.get_y() + 2.2

    y = pdf.checks(m, y, w, ["Physical damage — drop, crack, bent chassis or liquid. Clause 2.1",
                             "Cosmetic wear — scratches, worn keys, paint. Clause 2.2",
                             "Software — virus, corrupted Windows, drivers. Clause 2.3",
                             "Consumables — battery runtime, dust-clogged fan. Clause 2.4",
                             "Opened by a third party — seal or serial broken. Clause 2.5 / 7.1",
                             "Surge or lightning damage. Clause 2.6",
                             "Outside the warranty period — expired on ____________",
                             "No invoice or card presented. Clause 4.1",
                             "Used for mining or as a server. Clause 7.2"],
                   cols=1, size=6.8, lh=5.4)
    y += 3.0

    pdf.box(m, y, w, 20.0, 0.3)
    pdf.set_fill_color(244, 244, 244)
    pdf.rect(m, y, w, 20.0, style="F")
    pdf.box(m, y, w, 20.0, 0.3)
    pdf.t(m + 2, y + 1.8, "WHAT WE CAN STILL DO", 5.4, bold=True, spacing=0.7)
    pdf.para(m + 2, y + 5.6, w - 4,
             "We are happy to repair it as a paid job. The quotation is NPR ______________ and there is no obligation "
             "to accept.\nWe are also not charging you for this inspection.", size=6.4, lh=3.4)
    y += 24.0

    y = pdf.para(m, y, w,
                 "If you believe we have this wrong, please tell us in person — ask for the owner, not the counter. "
                 "We would rather spend an hour than lose your trust.", size=6.6, lh=3.4)
    y += 6.0
    pdf.sigs(y, ["Customer — device collected", "For Second Shift"], gap=7.0, height=10.0)
    pdf.foot("Two copies: one to the customer, one to the Warranty Register file.")


# =========================================================================
# 12. DATA WIPE CERTIFICATE
# =========================================================================
def data_wipe(pdf):
    pdf.add_page(format=A5)
    m = 9.0
    w = A5[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "DATA WIPE & RELEASE CERTIFICATE", 8.4, bold=True, spacing=1.0)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 4.0)
    pdf.cell(w, 3, "CERTIFICATE NO. DP-________  ·  TECHNICIAN ________")
    y += 7.8

    pdf.box(m, y, w, 15.0, 0.3)
    pdf.para(m + 2, y + 2.0, w - 4,
             "A customer's files are not yours to keep. Every device that leaves this shop for resale has its storage "
             "erased, the erase verified, and the fact recorded here.", size=6.4, lh=3.4)
    y += 18.0

    y = pdf.section(y, "1 · The device")
    pdf.field(m, y, "Machine", w * 0.46)
    pdf.field(m + w * 0.50, y, "Serial", w * 0.50)
    y += 5.0
    pdf.field(m, y, "Unit ID", w * 0.30)
    pdf.field(m + w * 0.34, y, "Previous owner ref.", w * 0.40)
    pdf.field(m + w * 0.78, y, "Drive serial", w * 0.20)
    y += 5.0
    pdf.field(m, y, "Drive type", w * 0.34)
    pdf.field(m + w * 0.38, y, "Capacity", w * 0.26)
    pdf.field(m + w * 0.68, y, "Wipe date", w * 0.30)
    y += 6.2

    y = pdf.section(y, "2 · How it was erased")
    y = pdf.checks(m, y, w, ["ATA Secure Erase / NVMe Sanitize — correct method for SSDs",
                             "Full-disk overwrite, single pass — HDD only",
                             "Crypto-erase — BitLocker / FileVault key destroyed, then reinstall",
                             "Drive physically destroyed — cert. no. __________",
                             "Drive replaced — old drive retained ☐  destroyed ☐  returned ☐"],
                   cols=1, size=6.4, lh=5.0)
    y += 2.0

    y = pdf.section(y, "3 · Verified — do not tick without checking")
    for label, value in [("Fresh OS installed and booted from scratch", "☐ Yes   ☐ No"),
                         ("No previous accounts, files, photos or browser data", "☐ Yes   ☐ No"),
                         ("BIOS / firmware passwords cleared", "☐ Yes   ☐ N/A"),
                         ("Apple: Activation Lock and Find My confirmed OFF", "☐ Yes   ☐ N/A"),
                         ("No MDM / school / office enrolment remaining", "☐ Yes   ☐ N/A"),
                         ("Second check by another person", "☐ Yes — name ______________")]:
        pdf.set_font("DV", "", 6.4)
        pdf.set_xy(m, y)
        pdf.cell(w * 0.66, 4.4, label)
        pdf.set_xy(m + w * 0.66, y)
        pdf.cell(w * 0.34, 4.4, value, align="R")
        pdf.hline(m, y + 5.0, w, 0.12, LIGHT)
        y += 6.0

    y += 2.0
    pdf.box(m, y, w, 17.0, 0.3)
    pdf.set_fill_color(244, 244, 244)
    pdf.rect(m, y, w, 17.0, style="F")
    pdf.box(m, y, w, 17.0, 0.3)
    pdf.t(m + 2, y + 1.6, "WHAT WE DO NOT DO — STATED SO IT IS NEVER IN DOUBT", 5.2, bold=True, spacing=0.5)
    pdf.para(m + 2, y + 5.2, w - 4,
             "We do not browse, copy, keep or recover customer files. We do not keep a “just in case” copy. If a "
             "customer wants their files, they get them before the wipe, on their own drive, in front of us.",
             size=5.8, lh=3.1)
    y += 21.0

    pdf.sigs(y, ["Technician who wiped", "Verified by"], gap=7.0, height=9.0)
    pdf.foot("Retain 3 years. Internal record — never given to a customer.", "DP-________")


# =========================================================================
# STICKER ENGINE — one stock size for everything: 63.5 × 38 mm, 3 × 6 = 18 up
# =========================================================================
SW, SH = 63.5, 38.0
S_TOP = 5.0
S_GAPX = (A4[0] - 2 * S_TOP - 3 * SW) / 2
S_COLS, S_ROWS = 3, 6


def _marks(pdf, x, y):
    """Corner crop marks, so a plain-paper sheet can be cut straight."""
    pdf.set_draw_color(*LIGHT)
    pdf.set_line_width(0.12)
    for dx, dy in ((0, 0), (SW, 0), (0, SH), (SW, SH)):
        pdf.line(x + dx - 1.6, y + dy, x + dx, y + dy)
        pdf.line(x + dx, y + dy - 1.6, x + dx, y + dy)
    pdf.set_draw_color(*INK)


def sticker_grid(pdf, top, draw_one, first=0):
    """Faint die-cut outlines + crop marks, then 18 stickers per A4."""
    for i in range(S_COLS * S_ROWS):
        c, r = i % S_COLS, i // S_COLS
        x = S_TOP + c * (SW + S_GAPX)
        y = top + r * SH
        pdf.set_draw_color(225, 225, 225)
        pdf.set_line_width(0.1)
        pdf.set_dash_pattern(dash=0.7, gap=1.1)
        pdf.rect(x, y, SW, SH)
        pdf.set_dash_pattern()
        _marks(pdf, x, y)
        draw_one(pdf, x, y, SW, SH, first + i)


def _brand(pdf, x, y, lw, size=4.2):
    pdf.set_font("DV", "B", size)
    pdf.set_text_color(*GREY)
    pdf.set_xy(x + lw - 24.4, y + 2.6)
    pdf.cell(22.0, 2.6, "SECOND SHIFT", align="R")
    pdf.set_font("DV", "", size - 0.4)
    pdf.set_xy(x + lw - 24.4, y + 4.8)
    pdf.cell(22.0, 2.4, "repair · restore · resell", align="R")
    pdf.set_text_color(*INK)


def unit_tag(pdf, x, y, lw, lh, i):
    """The asset tag: the only sticker that goes on every machine."""
    pdf.t(x + 2.4, y + 1.4, "SS-%03d" % (i + 1), 14.0, bold=True, spacing=0.8)
    _brand(pdf, x, y, lw)
    pdf.field(x + 2.4, y + 8.6, "Serial", lw - 4.8)
    pdf.field(x + 2.4, y + 13.4, "Model", lw - 4.8)
    pdf.field(x + 2.4, y + 18.2, "In", (lw - 4.8) * 0.42)
    pdf.field(x + 2.4 + (lw - 4.8) * 0.52, y + 18.2, "Sold", (lw - 4.8) * 0.48)
    pdf.field(x + 2.4, y + 24.6, "Sold price / invoice", lw - 4.8)
    pdf.t(x + 2.4, y + 31.4, "Property of Second Shift until paid in full.", 4.0, color=GREY)


def warranty_sticker(pdf, x, y, lw, lh, i):
    """Goes on the lid or the base of every refurb sold. The rubber stamp that stops arguments."""
    pdf.set_line_width(0.4)
    pdf.rect(x + 1.8, y + 1.6, lw - 3.6, lh - 3.2)
    pdf.t(x + 3.6, y + 3.0, "WARRANTY", 8.4, bold=True, spacing=1.6)
    pdf.set_font("DV", "", 4.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(x + lw - 24.0, y + 4.2)
    pdf.cell(20.4, 2.4, "DO NOT REMOVE", align="R")
    pdf.set_text_color(*INK)
    pdf.t(x + 3.6, y + 9.0, "3 MONTHS", 13.0, bold=True, spacing=0.6)
    pdf.field(x + 3.6, y + 15.4, "Unit", (lw - 7.2) * 0.44)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.50, y + 15.4, "Card no.", (lw - 7.2) * 0.50)
    pdf.field(x + 3.6, y + 20.4, "Sold on", (lw - 7.2) * 0.40)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.44, y + 20.4, "Valid until", (lw - 7.2) * 0.56)
    pdf.t(x + 3.6, y + 26.4, "Removing or breaking this sticker ends the warranty.", 4.4)
    pdf.t(x + 3.6, y + 30.0, "☎ [98XXXXXXXX]", 6.4, bold=True)
    pdf.set_font("DV", "", 4.2)
    pdf.set_text_color(*GREY)
    pdf.set_xy(x + lw - 22.0, y + 30.4)
    pdf.cell(18.4, 2.4, "SECOND SHIFT", align="R")
    pdf.set_text_color(*INK)


def seal_sticker(pdf, x, y, lw, lh, i):
    """Tamper seal over a screw or a seam. Broken seal = opened by someone else."""
    pdf.set_line_width(0.4)
    pdf.rect(x + 1.8, y + 1.6, lw - 3.6, lh - 3.2)
    _brand(pdf, x, y, lw, 4.4)
    pdf.t(x + 3.6, y + 3.0, "SECURITY SEAL", 7.6, bold=True, spacing=1.2)
    pdf.t(x + 3.6, y + 9.2, "VOID IF BROKEN", 10.4, bold=True, spacing=0.8)
    pdf.para(x + 3.6, y + 14.4, lw - 7.2,
             "This seal was applied after our repair. If it is cut, torn or missing, "
             "someone else has been inside the machine.",
             size=4.8, lh=2.8, color=(60, 60, 60))
    pdf.field(x + 3.6, y + 23.4, "Unit", (lw - 7.2) * 0.44)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.50, y + 23.4, "Sealed by", (lw - 7.2) * 0.50)
    pdf.field(x + 3.6, y + 28.4, "Date", (lw - 7.2) * 0.40)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.44, y + 28.4, "Job no.", (lw - 7.2) * 0.56)


def tested_sticker(pdf, x, y, lw, lh, i):
    """Shelf sticker that answers the question every walk-in asks."""
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(x, y, lw, 12.4, style="F")
    pdf.t(x + 2.6, y + 2.4, "TESTED", 12.6, bold=True, spacing=1.8, color=(255, 255, 255))
    pdf.set_font("DV", "B", 5.0)
    pdf.set_text_color(230, 230, 230)
    pdf.set_xy(x + 2.6, y + 8.2)
    pdf.cell(lw - 5.2, 2.6, "31 POINTS  ·  72 HOURS  ·  WIPED")
    pdf.set_text_color(*INK)
    pdf.field(x + 2.6, y + 15.4, "Model", lw - 5.2)
    pdf.field(x + 2.6, y + 20.4, "Unit / serial", lw - 5.2)
    pdf.t(x + 2.6, y + 27.4, "NPR", 7.0, bold=True)
    pdf.set_draw_color(*INK)
    pdf.set_line_width(0.5)
    pdf.line(x + 12.0, y + 30.6, x + lw - 2.6, y + 30.6)
    pdf.t(x + 2.6, y + 32.2, "3-month warranty included", 4.6, color=GREY)


def doa_sticker(pdf, x, y, lw, lh, i):
    """Never sell a failure quietly. This goes on the machine, not in a drawer."""
    pdf.set_line_width(0.4)
    pdf.rect(x + 1.8, y + 1.6, lw - 3.6, lh - 3.2)
    pdf.t(x + 3.6, y + 3.0, "FAILED BURN-IN", 8.6, bold=True, spacing=1.2)
    _brand(pdf, x, y, lw, 4.4)
    pdf.para(x + 3.6, y + 9.6, lw - 7.2,
             "Do not list. Do not sell. Record the fault and send it back to the bench.",
             size=5.4, lh=3.0, bold=True)
    pdf.field(x + 3.6, y + 18.6, "Unit", (lw - 7.2) * 0.42)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.47, y + 18.6, "Fault", (lw - 7.2) * 0.53)
    pdf.field(x + 3.6, y + 23.6, "Checked by", (lw - 7.2) * 0.52)
    pdf.field(x + 3.6 + (lw - 7.2) * 0.58, y + 23.6, "Date", (lw - 7.2) * 0.42)
    pdf.t(x + 3.6, y + 30.0, "Decision:  ☐ repair   ☐ parts   ☐ reject to owner", 5.4)


def opened_sticker(pdf, x, y, lw, lh, i):
    """For devices waiting on a part or on approval — so nothing gets opened twice."""
    pdf.t(x + 2.6, y + 3.0, "ON THE BENCH", 9.0, bold=True, spacing=1.2)
    _brand(pdf, x, y, lw, 4.4)
    pdf.field(x + 2.6, y + 9.6, "Job no.", (lw - 5.2) * 0.40)
    pdf.field(x + 2.6 + (lw - 5.2) * 0.44, y + 9.6, "Intake slip", (lw - 5.2) * 0.56)
    pdf.field(x + 2.6, y + 14.6, "Customer", lw - 5.2)
    pdf.field(x + 2.6, y + 19.6, "Waiting for", lw - 5.2)
    pdf.t(x + 2.6, y + 26.0, "☐ part ordered   ☐ approval   ☐ customer reply", 5.2)
    pdf.t(x + 2.6, y + 31.0, "Do not release without an invoice.", 4.6, color=GREY)


def blank_form(pdf, x, y, lw, lh, i):
    pdf.field(x + 2.6, y + 4.0, "Model", lw - 5.2)
    pdf.field(x + 2.6, y + 9.4, "Serial", lw - 5.2)
    pdf.field(x + 2.6, y + 14.8, "Unit", (lw - 5.2) * 0.40)
    pdf.field(x + 2.6 + (lw - 5.2) * 0.44, y + 14.8, "Date", (lw - 5.2) * 0.56)
    pdf.field(x + 2.6, y + 20.2, "Note", lw - 5.2)
    pdf.field(x + 2.6, y + 25.6, "Note", lw - 5.2)
    pdf.field(x + 2.6, y + 31.0, "By", (lw - 5.2) * 0.5)



def warranty_stickers(pdf):
    sticker_sheet(pdf, "WARRANTY STICKERS",
                  "On the lid of every machine we sell and every repair we warrant. 18 per sheet.",
                  warranty_sticker)


def seal_stickers(pdf):
    sticker_sheet(pdf, "SECURITY SEAL STICKERS",
                  "Over one chassis screw and one seam. A broken seal is how you prove someone else opened it.",
                  seal_sticker)


def tested_stickers(pdf):
    sticker_sheet(pdf, "SHELF / PRICE STICKERS",
                  "On the shelf edge in front of each machine — the three numbers customers ask for.",
                  tested_sticker)


def bench_stickers(pdf):
    pdf.add_page(format=A4)
    m = 9.0
    w = A4[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "BENCH · FAILURE · BLANK STICKERS", 8.2, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, "Row 1 = on the bench.  Row 2 = failed burn-in, do not list.  Row 3 = write your own.")
    pdf.set_text_color(*INK)
    rows = [opened_sticker] * 6 + [doa_sticker] * 6 + [blank_form] * 6
    def draw(pdf, x, yy, lw, lh, i):
        rows[i](pdf, x, yy, lw, lh, i)
    sticker_grid(pdf, 34.0, draw)
    pdf.foot("Cut on the marks. 18 per sheet. Do not print this sheet in colour — it must photocopy.")


def sticker_sheet(pdf, title, sub, fn, count=18):
    pdf.add_page(format=A4)
    m = 9.0
    w = A4[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, title.upper(), 8.2, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, sub)
    pdf.set_text_color(*INK)
    sticker_grid(pdf, 34.0, fn)
    pdf.foot("Cut on the marks. 18 per sheet.")



# =========================================================================
# 13. UNIT LABELS (A4)
# =========================================================================
def labels(pdf):
    pdf.add_page(format=A4)
    m = 9.0
    w = A4[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "ASSET TAG STICKERS — SS-001 AND UP", 8.2, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, "Stick on the base, beside the serial. One per laptop, from intake to sale. 18 per sheet.")
    pdf.set_text_color(*INK)
    sticker_grid(pdf, 34.0, unit_tag)
    pdf.foot("Cut on the marks. 18 per sheet. Or send this PDF to a sticker printer: 63.5 × 38 mm die-cut.")


# =========================================================================
# 14. BURN-IN SHEET (A4)
# =========================================================================
def burnin(pdf):
    pdf.add_page(format=A4)
    m = 9.0
    w = A4[0] - 2 * m
    y = pdf.masthead()
    pdf.t(m, y, "72-HOUR BURN-IN SHEET", 9.0, bold=True, spacing=1.1)
    pdf.set_font("DV", "", 5.8)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m, y + 3.8)
    pdf.cell(w, 3, "One per unit. No burn-in, no listing — this sheet is the evidence that the rule happened.")
    y += 9.0

    pdf.field(m, y, "Unit ID", w * 0.22)
    pdf.field(m + w * 0.25, y, "Serial", w * 0.34)
    pdf.field(m + w * 0.62, y, "Model", w * 0.38)
    y += 5.4
    pdf.field(m, y, "Started (date / time)", w * 0.30)
    pdf.field(m + w * 0.34, y, "Ends (date / time)", w * 0.30)
    pdf.field(m + w * 0.68, y, "Technician", w * 0.32)
    y += 7.0

    cols = ["Check", "Hr 0", "Hr 12", "Hr 24", "Hr 36", "Hr 48", "Hr 60", "Hr 72"]
    cw = [w * 0.36] + [w * 0.64 / 7] * 7
    rows = [["Still running / no freeze"] + [""] * 7,
            ["CPU temp (write °C)"] + [""] * 7,
            ["Battery % (unplugged test)"] + [""] * 7,
            ["No new dead pixels"] + [""] * 7,
            ["No unusual noise or smell"] + [""] * 7,
            ["Wi-Fi still connected"] + [""] * 7,
            ["Screenshots saved to job folder"] + [""] * 7]
    y = pdf.table(m, y, cw, cols, rows, rh=10.0, size=6.4, hdr_size=5.6)
    y += 4.0

    for label in ["Stress test used (what software, what load)", "Faults found during burn-in",
                  "Action taken (repaired / parts / repriced / rejected)"]:
        pdf.field(m, y, label, w)
        y += 6.2
    y += 1.0

    bx = m + w * 0.52
    pdf.box(m, y, w * 0.48, 32.0, 0.3)
    pdf.t(m + 1.8, y + 1.8, "RELEASE TO LISTING", 5.4, bold=True, spacing=0.7)
    pdf.checks(m + 1.8, y + 5.6, w * 0.44,
               ["72 hours completed", "QC checklist 31/31", "Wiped & verified", "Listed on Hamrobazaar",
                "Warranty card numbered"],
               cols=1, size=6.4, lh=4.8)
    y += 36.0
    pdf.sigs(y, ["Technician", "Owner sign-off"], gap=9.0, height=10.0)
    pdf.foot("A unit that fails burn-in is not a loss — it is a warranty claim you avoided.")


# =========================================================================
# 15–16. PRICE BOARD (A3) & COUNTER CARD (A5)
# =========================================================================
PRICES = [
    ("Diagnostic & written quotation", "waived if you go ahead", "NPR 500"),
    ("Windows install + drivers + updates", "your licence, your data kept", "1,200–2,000"),
    ("Full clean, thermal paste, fan service", "best value job in the shop", "1,500–2,500"),
    ("RAM upgrade (fitted)", "part extra", "500–800"),
    ("SSD upgrade + clone your old drive", "part extra", "1,000–1,800"),
    ("Keyboard replacement", "part extra, model dependent", "1,200–3,000"),
    ("Screen replacement", "part extra — quoted before ordering", "1,500–2,500"),
    ("Charging port / DC jack repair", "", "1,500–3,500"),
    ("Hinge repair or rebuild", "the most underpriced job in the trade", "2,000–4,000"),
    ("No-power / no-display board diagnosis", "quoted after diagnosis", "2,000–6,000"),
    ("Liquid damage assessment & clean", "no promise of success, honestly", "1,500–3,000"),
    ("Data recovery attempt", "no recovery, no fee", "3,000–8,000"),
    ("MacBook service (2015–2019)", "ask for a quote — parts are dearer", "from 2,000"),
]


def price_board(pdf):
    pdf.add_page(format=A3)
    m = 14.0
    w = A3[0] - 2 * m
    # black band
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, 0, A3[0], 52.0, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.t(m, 14, "SECOND SHIFT", 34, bold=True, spacing=3.0, color=(255, 255, 255))
    pdf.t(m, 30, "REPAIR · RESTORE · RESELL", 11, spacing=4.0, color=(215, 215, 215))
    pdf.set_font("DV", "", 9.5)
    pdf.set_text_color(230, 230, 230)
    pdf.set_xy(m, 38)
    pdf.cell(w, 5, "Laptop repair & tested second-hand laptops", align="R")
    pdf.set_text_color(*INK)

    y = 64.0
    colw = (w - 16) / 2

    pdf.t(m, y, "REPAIRS — STARTING PRICES", 10.0, bold=True, spacing=2.4)
    pdf.rule(m, y + 5.0, colw, 0.5)
    y += 9.0
    for name, det, cost in PRICES:
        pdf.set_font("DV", "", 11.6)
        pdf.set_xy(m, y)
        pdf.cell(colw * 0.76, 6, name)
        pdf.set_font("DV", "B", 11.6)
        pdf.set_xy(m + colw * 0.76, y)
        pdf.cell(colw * 0.24, 6, cost, align="R")
        if det:
            pdf.set_font("DV", "", 7.8)
            pdf.set_text_color(*GREY)
            pdf.set_xy(m, y + 6.4)
            pdf.cell(colw, 4, det)
            pdf.set_text_color(*INK)
        pdf.hline(m, y + 11.4, colw, 0.1, (200, 200, 200))
        y += 13.4

    y += 2.0
    pdf.t(m, y, "FOR OFFICES, SCHOOLS & INGOs", 10.0, bold=True, spacing=2.4)
    pdf.rule(m, y + 5.0, colw, 0.5)
    y += 9.0
    for name, det, cost in [("Annual maintenance contract", "per laptop, per year — two visits + priority bench", "1,200–2,000"),
                            ("On-site call-out, Kathmandu valley", "", "800–1,500"),
                            ("Bulk servicing (10+ laptops)", "quoted per batch", "ask us")]:
        pdf.set_font("DV", "", 10.0)
        pdf.set_xy(m, y)
        pdf.cell(colw * 0.76, 6, name)
        pdf.set_font("DV", "B", 10.0)
        pdf.set_xy(m + colw * 0.76, y)
        pdf.cell(colw * 0.24, 6, cost, align="R")
        if det:
            pdf.set_font("DV", "", 7.0)
            pdf.set_text_color(*GREY)
            pdf.set_xy(m, y + 5.6)
            pdf.cell(colw, 4, det)
            pdf.set_text_color(*INK)
        pdf.hline(m, y + 10.4, colw, 0.1, (200, 200, 200))
        y += 12.0

    # right column
    rx = m + colw + 16
    ry = 64.0
    pdf.box(rx, ry, colw, 13.0, 0.7)
    pdf.t(rx + 3, ry + 4.2, "EVERY REPAIR INCLUDES", 9.5, bold=True, spacing=1.6)
    ry += 17.0
    ry = pdf.para(rx, ry, colw,
                  "✓  Written quotation before any work\n"
                  "✓  Intake slip describing the machine as it arrived\n"
                  "✓  Invoice and parts warranty\n"
                  "✓  1–3 months warranty on parts we supply and our labour\n"
                  "✓  Your data never copied, never kept\n"
                  "✓  Callback if we are late — you will not have to chase us",
                  size=9.6, lh=7.6)
    ry += 9.0

    pdf.t(rx, ry, "SECOND-HAND LAPTOPS", 10.0, bold=True, spacing=2.4)
    pdf.rule(rx, ry + 5.0, colw, 0.5)
    ry += 9.0
    ry = pdf.para(rx, ry, colw,
                  "Every machine is opened, tested on 31 points, and run for 72 hours before it goes on the shelf.\n\n"
                  "3-month warranty on the machine. Printed invoice. Serial-numbered warranty card.\n\n"
                  "Current stock and photographs: ask at the counter, or message us — we send the serial number "
                  "and battery health before you come.", size=9.4, lh=6.4)
    ry += 9.0

    pdf.t(rx, ry, "WE BUY LAPTOPS TOO", 10.0, bold=True, spacing=2.4)
    pdf.rule(rx, ry + 5.0, colw, 0.5)
    ry += 9.0
    ry = pdf.para(rx, ry, colw,
                  "Fair price, paid the same day, and we will tell you honestly if it is worth more sold privately. "
                  "Bring the charger and any papers you have.\n\n"
                  "Bought back from us within 18 months? We pay 40–50% of what you paid.",
                  size=9.4, lh=6.4)
    ry += 9.0

    pdf.t(rx, ry, "THREE PROMISES", 10.0, bold=True, spacing=2.4)
    pdf.rule(rx, ry + 5.0, colw, 0.5)
    ry += 9.0
    pdf.para(rx, ry, colw,
             "1.  No invoice, no warranty — and you always get an invoice.\n"
             "2.  We quote before we work. No surprise bills.\n"
             "3.  If it is not worth repairing, we say so and charge you nothing for the opinion.",
             size=9.4, lh=6.4)

    # full-width call-to-action band — the phone number is the most-read thing on a shop wall
    by2 = A3[1] - 92.0
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, by2, A3[0], 34.0, style="F")
    pdf.t(m, by2 + 6.0, "SELLING YOUR LAPTOP?  WE PAY CASH THE SAME DAY.", 15.0, bold=True,
          spacing=1.4, color=(255, 255, 255))
    pdf.t(m, by2 + 15.5, "Bring it in with the charger — we test it in front of you and make an offer on the spot.",
          9.0, color=(200, 200, 200))
    pdf.set_font("DV", "B", 17.0)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(m, by2 + 22.0)
    pdf.cell(w * 0.62, 8, "☎  [98XXXXXXXX]")
    pdf.set_font("DV", "", 12.0)
    pdf.set_xy(m + w * 0.62, by2 + 23.4)
    pdf.cell(w * 0.38, 8, "WhatsApp same number  ·  Sun–Fri 10–19", align="R")
    pdf.set_text_color(*INK)

    # footer
    fy = A3[1] - 52.0
    pdf.rule(m, fy, w, 0.7)
    fy += 4.0
    pdf.para(m, fy, w * 0.72,
             "Prices are starting points, not final quotes. Parts cost more on some models, and we always quote in "
             "writing before ordering anything. The diagnostic fee is NPR 500 and is waived when you go ahead with "
             "the repair. Warranty covers faults that appear on their own; it does not cover drops, liquid, cracked "
             "screens, software or battery runtime. Goods sold are covered by Nepal's Consumer Protection Act, 2075, "
             "and our printed warranty terms.", size=8.0, lh=4.6)
    pdf.set_font("DV", "B", 11.0)
    pdf.set_xy(m + w * 0.74, fy)
    pdf.cell(w * 0.26, 6, "SECOND SHIFT", align="R")
    pdf.set_font("DV", "", 7.6)
    pdf.set_text_color(*GREY)
    pdf.set_xy(m + w * 0.74, fy + 7.0)
    pdf.multi_cell(w * 0.26, 4.2,
                   "[Shop address], Kathmandu\n[98XXXXXXXX] · WhatsApp same number\nSun–Fri 10:00–19:00 · Sat closed",
                   align="R")
    pdf.set_text_color(*INK)


def counter_card(pdf):
    """A5 card that lives on the counter: prices on one half, promises on the other,
    a QR-sized block and the phone number at eye level."""
    pdf.add_page(format=A5)
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, 0, A5[0], 30.0, style="F")
    pdf.t(10, 7.0, "SECOND SHIFT", 20, bold=True, spacing=2.4, color=(255, 255, 255))
    pdf.t(10, 18.0, "REPAIR · RESTORE · RESELL", 7.8, spacing=3.2, color=(210, 210, 210))
    pdf.set_font("DV", "B", 7.2)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(10, 23.4)
    pdf.cell(A5[0] - 20, 4, "Laptop repair  ·  tested second-hand laptops  ·  we buy laptops", align="R")

    m = 10.0
    w = A5[0] - 2 * m
    y = 37.0

    pdf.t(m, y, "WHAT REPAIRS COST", 7.0, bold=True, spacing=1.3)
    pdf.rule(m, y + 3.6, w, 0.45)
    y += 6.6
    for name, cost in [("Diagnostic — waived if we repair", "500"),
                       ("Windows install, drivers, updates", "1,200–2,000"),
                       ("Full clean, thermal paste, fan", "1,500–2,500"),
                       ("RAM or SSD fitted (part extra)", "500–1,800"),
                       ("Keyboard or screen (part extra)", "1,200–3,000"),
                       ("Charging port / DC jack", "1,500–3,500"),
                       ("Hinge repair or rebuild", "2,000–4,000"),
                       ("Office AMC, per laptop per year", "1,200–2,000")]:
        pdf.set_font("DV", "", 8.6)
        pdf.set_xy(m, y)
        pdf.cell(w * 0.70, 5, name)
        pdf.set_font("DV", "B", 8.6)
        pdf.set_xy(m + w * 0.70, y)
        pdf.cell(w * 0.30, 5, cost, align="R")
        pdf.hline(m, y + 5.3, w, 0.1, (205, 205, 205))
        y += 6.4

    y += 2.0
    # promise block, inverted so it reads from across the counter
    bh = 25.0
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(m, y, w, bh, style="F")
    pdf.t(m + 4.0, y + 3.0, "WHAT YOU ALWAYS GET", 6.6, bold=True, spacing=1.6, color=(255, 255, 255))
    pdf.para(m + 4.0, y + 7.8, w - 8.0,
             "A written quote before any work.\n"
             "An invoice and a warranty on every job.\n"
             "Second-hand machines tested on 31 points and burned in for 72 hours.\n"
             "No invoice, no warranty — and you always get an invoice.",
             size=7.4, lh=3.9, color=(235, 235, 235))
    y += bh + 7.0

    pdf.rule(m, y, w, 0.45)
    y += 3.2
    pdf.set_font("DV", "B", 14.0)
    pdf.set_text_color(*INK)
    pdf.set_xy(m, y)
    pdf.cell(w, 6, "☎  [98XXXXXXXX]")
    pdf.set_font("DV", "", 7.4)
    pdf.set_xy(m, y + 7.4)
    pdf.cell(w, 3.4, "WhatsApp on the same number  ·  [Shop address], Ward ___, Kathmandu")
    pdf.set_xy(m, y + 11.4)
    pdf.cell(w, 3.4, "Sun–Fri 10:00–19:00  ·  Saturday closed  ·  Starting prices only, quoted before ordering.")


# =========================================================================
# 17–18. POSTERS (A3)
# =========================================================================
def poster_tested(pdf):
    pdf.add_page(format=A3)
    m = 0.0
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, 0, A3[0], 40.0, style="F")
    pdf.t(14, 11, "SECOND SHIFT", 22, bold=True, spacing=2.6, color=(255, 255, 255))
    pdf.t(14, 24, "REPAIR · RESTORE · RESELL", 8.4, spacing=3.6, color=(205, 205, 205))
    pdf.set_font("DV", "", 8.0)
    pdf.set_text_color(210, 210, 210)
    pdf.set_xy(14, 22)
    pdf.cell(A3[0] - 28, 5, "[Shop address], Kathmandu   ·   [98XXXXXXXX]", align="R")

    m = 16.0
    w = A3[0] - 2 * m
    y = 56.0
    pdf.set_text_color(*INK)
    pdf.set_font("DV", "B", 30)
    pdf.set_xy(m, y)
    pdf.multi_cell(w * 0.86, 12.6, "Every laptop we sell is opened\nand tested on 31 points.")
    y = pdf.get_y() + 4.0
    y = pdf.para(m, y, w * 0.80,
                 "Then it runs for 72 hours before it goes on the shelf. If it fails, it does not get sold — it goes "
                 "back to the bench. This is the list, and you are welcome to watch us work through it.",
                 size=12.0, lh=6.2, color=(60, 60, 60))
    y += 10.0

    left = ["Screen — dead pixels, bright spots, pressure marks", "Hinges — firm, no cracks at the mounts",
            "Keyboard — every single key typed", "Trackpad and buttons", "Every USB, HDMI, audio and card port",
            "Webcam and microphone", "Speakers at full volume, both channels", "Wi-Fi and Bluetooth, real connection test",
            "Charger — charges under load, correct wattage", "Battery health reported as a percentage",
            "Chassis — no cracks, no missing screws, feet intact", "Insides — no liquid residue, no bulging cells"]
    right = ["Drive health read from SMART, not guessed", "Fresh operating system, clean install",
             "All drivers present and working", "Updates applied before handover", "Sleep, hibernate and wake tested",
             "Reboot loop — five clean restarts", "Thermals under load, no throttling shutdown",
             "Fan noise and airflow checked", "No BIOS or firmware password",
             "MacBooks: Activation Lock and Find My off", "No school or office device management left on",
             "Storage erased and the erase verified"]
    third = ["72 hours of continuous running, logged twice a day", "Eight daylight photographs, including screen on",
             "Serial number photographed and recorded", "Battery percentage and drive health in the listing",
             "Price checked against what it actually sells for", "Warranty card printed and numbered",
             "Entered in the stock register — if it is not there, it is not for sale"]

    colw = (w - 24) / 2
    for head, items in [("Hardware", left), ("Software & storage", right)]:
        x = m if head == "Hardware" else m + colw + 24
        yy = y
        pdf.t(x, yy, head.upper(), 8.6, bold=True, spacing=2.2)
        pdf.rule(x, yy + 4.4, colw, 0.5)
        yy += 8.0
        start = 1 if head == "Hardware" else 13
        for i, item in enumerate(items):
            pdf.set_font("DV", "B", 8.0)
            pdf.set_xy(x, yy)
            pdf.cell(9, 5, "%02d" % (start + i))
            pdf.para(x + 9, yy, colw - 9, item, size=9.0, lh=4.6)
            pdf.hline(x, yy + 6.6, colw, 0.1, (190, 190, 190))
            yy += 8.4
    y = y + 12 * 8.4 + 15.0

    pdf.t(m, y, "BEFORE IT IS LISTED", 8.6, bold=True, spacing=2.2)
    pdf.rule(m, y + 4.4, colw, 0.5)
    y += 8.0
    for i, item in enumerate(third):
        pdf.set_font("DV", "B", 8.0)
        pdf.set_xy(m, y)
        pdf.cell(9, 5, "%02d" % (25 + i))
        pdf.para(m + 9, y, colw - 9, item, size=9.0, lh=4.6)
        pdf.hline(m, y + 6.6, colw, 0.1, (190, 190, 190))
        y += 8.4
    y += 6.0

    bx = m + colw + 24
    by = A3[1] - 118.0
    pdf.box(bx, by, colw, 62.0, 0.9)
    pdf.t(bx + 5, by + 5, "WHAT YOU GET WITH IT", 9.0, bold=True, spacing=1.8)
    pdf.para(bx + 5, by + 13, colw - 10,
             "A printed invoice.\nA serial-numbered 3-month warranty card.\nRepair within 7 days, replacement within "
             "15, refund less 2% a month.\nAnd a shop you can walk back into.", size=9.6, lh=7.0)

    pdf.para(m, A3[1] - 44.0, w,
             "A used machine is a used machine. We show you the scratches, the battery percentage and the age before "
             "you pay — that is why our prices are higher than a phone number in a Facebook group, and why you will "
             "still be using the laptop in a year.", size=8.4, lh=4.8, color=(70, 70, 70))


def poster_data(pdf):
    pdf.add_page(format=A3)
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, 0, A3[0], 40.0, style="F")
    pdf.t(14, 11, "SECOND SHIFT", 22, bold=True, spacing=2.6, color=(255, 255, 255))
    pdf.t(14, 24, "REPAIR · RESTORE · RESELL", 8.4, spacing=3.6, color=(205, 205, 205))
    pdf.set_font("DV", "", 8.0)
    pdf.set_text_color(210, 210, 210)
    pdf.set_xy(14, 22)
    pdf.cell(A3[0] - 28, 5, "[Shop address], Kathmandu   ·   [98XXXXXXXX]", align="R")

    m = 18.0
    w = A3[0] - 2 * m
    pdf.set_text_color(*INK)
    y = 62.0
    pdf.set_font("DV", "B", 36)
    pdf.set_xy(m, y)
    pdf.multi_cell(w * 0.8, 15.0, "Your files are not\nour business.")
    y = pdf.get_y() + 6.0
    y = pdf.para(m, y, w * 0.78,
                 "You are handing us a machine that contains your photographs, your messages, your bank app and "
                 "maybe your thesis. Here is exactly what happens to it.", size=13.0, lh=6.8, color=(60, 60, 60))
    y += 14.0

    colw = (w - 18) / 2
    pdf.set_draw_color(13, 92, 99)
    pdf.set_line_width(1.6)
    pdf.line(m, y, m, y + 62.0)
    pdf.t(m + 7, y, "WHAT WE DO", 10.0, bold=True, spacing=1.8)
    pdf.para(m + 7, y + 8.0, colw - 10,
             "We diagnose the fault and, where possible, fix it without touching your files.\n\n"
             "If the drive must be wiped, we ask you first and tell you what you will lose.\n\n"
             "Every drive that leaves this shop for resale is erased and the erase is verified.\n\n"
             "Every wipe is written on a certificate with the serial number and the method used.",
             size=10.0, lh=5.8)

    x2 = m + colw + 18
    pdf.set_draw_color(*INK)
    pdf.line(x2, y, x2, y + 62.0)
    pdf.t(x2 + 7, y, "WHAT WE NEVER DO", 10.0, bold=True, spacing=1.8)
    pdf.para(x2 + 7, y + 8.0, colw - 10,
             "We never copy your files. Not “just in case”, not to a USB, not to our own machine.\n\n"
             "We never browse your photos, messages or documents.\n\n"
             "We never keep a backup of a customer's data.\n\n"
             "We never discuss what was on a machine — not with you, not with anyone.",
             size=10.0, lh=5.8)

    by = y + 78.0
    pdf.box(m, by, w, 34.0, 0.9)
    pdf.para(m + 6, by + 6.0, w - 12,
             "One thing we ask of you: back up before you hand it in. We are repairers, not a backup service, and no "
             "warranty in the world covers a lost thesis. If you want your files, take them off before the machine "
             "comes to us — or ask us to help you, in front of you, on your own drive.",
             size=11.4, lh=6.6)

    # the wipe walk-through, on the poster, so the promise is not just a claim
    sy = by + 44.0
    pdf.t(m, sy, "WHAT HAPPENS TO THE DRIVE", 9.6, bold=True, spacing=1.8)
    pdf.rule(m, sy + 4.6, w, 0.5)
    sy += 10.0
    steps = [("1", "You tell us what matters", "Photos, a thesis, a client folder — save it first. Or ask us to, together, on your drive."),
             ("2", "We ask before wiping", "Nothing is erased without a yes from you, on paper, on the intake slip."),
             ("3", "The right erase for the drive", "SSDs get ATA Secure Erase; hard drives get a full overwrite pass."),
             ("4", "We check it worked", "It boots clean, with no accounts, no files and no old name left on it."),
             ("5", "We sign a certificate", "Serial number, method, date, technician — kept for three years, given on request.")]
    sw = (w - 4 * 8.0) / 5
    for i, (num, head, body_txt) in enumerate(steps):
        x = m + i * (sw + 8.0)
        pdf.set_fill_color(17, 17, 17)
        pdf.rect(x, sy, 9.0, 9.0, style="F")
        pdf.set_font("DV", "B", 11.0)
        pdf.set_text_color(255, 255, 255)
        pdf.set_xy(x, sy + 1.4)
        pdf.cell(9.0, 4.0, num, align="C")
        pdf.set_text_color(*INK)
        # heading gets its own lines under the number — never beside it
        pdf.para(x, sy + 12.0, sw, head, size=10.4, lh=5.2, color=INK)
        pdf.para(x, sy + 24.0, sw, body_txt, size=8.8, lh=4.9, color=(60, 60, 60))

    # closing band, so a floor-to-ceiling poster ends on the promise
    cy = sy + 46.0
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, cy, A3[0], 30.0, style="F")
    pdf.t(m, cy + 6.0, "Ask us anything about your data. Ask for the owner — not the counter.",
          13.0, bold=True, color=(255, 255, 255), spacing=0.4)
    pdf.t(m, cy + 16.0, "Every wipe is logged. Every log is kept for three years. Every drive we resell is verifiably empty.",
          9.6, color=(195, 195, 195))

    fy = A3[1] - 46.0
    pdf.para(m, fy, w * 0.68,
             "Devices left with us are stored in a locked cupboard, separately from stock, and covered under our shop "
             "insurance while in our custody. If you have any question about your data, ask for the owner — not the "
             "counter.", size=8.4, lh=4.6, color=(70, 70, 70))
    pdf.box(m + w * 0.74, fy, w * 0.26, 14.0, 0.9)
    pdf.t(m + w * 0.74 + 3, fy + 4.6, "SECOND SHIFT", 10.0, bold=True, spacing=1.8)


# =========================================================================
# 19. BUYING GUIDE (A4)
# =========================================================================
def buying_guide(pdf):
    pdf.add_page(format=A4)
    m = 11.0
    w = A4[0] - 2 * m
    y = pdf.masthead()
    y += 1.0
    pdf.set_font("DV", "B", 22)
    pdf.set_xy(m, y)
    pdf.multi_cell(w * 0.78, 9.6, "Selling your old laptop?\nWe pay cash, the same day.")
    y = pdf.get_y() + 3.0
    y = pdf.para(m, y, w * 0.74,
                 "We buy used laptops — working, half-working, or dead. Bring it in, we test it in front of you, and "
                 "we make an offer on the spot. No haggling games, no “come back tomorrow”.",
                 size=9.4, lh=5.0, color=(55, 55, 55))
    y += 5.0

    pdf.set_fill_color(240, 240, 240)
    pdf.rect(m, y, w, 13.0, style="F")
    pdf.para(m + 3, y + 3.0, w - 6,
             "The honest part: if your laptop is worth more sold privately, we tell you so, even though it costs us "
             "the sale. We would rather you come back when you need a repair.", size=8.6, lh=4.6)
    y += 18.0

    steps = [("Message us a photo and the model",
              "The sticker on the bottom, or just the model name. We will tell you roughly what it is worth before you travel."),
             ("Bring the laptop and the charger",
              "A missing charger knocks a real amount off the price. Bring any papers or the box if you have them; it helps, it is not required."),
             ("We test it while you watch — about 20 minutes",
              "Screen, keyboard, battery health, ports, drive, hinge. We show you the results on the screen. Nothing hidden, nothing invented."),
             ("You get an offer, and you can say no",
              "Take it or leave it — no pressure, and the fee for testing is zero."),
             ("Paid before you leave",
              "Cash, bank transfer, or eSewa / Khalti — your choice. We fill in a short purchase form with your ID and signature, so the laptop is cleanly and legally ours. That protects you as much as us.")]
    for i, (title, body) in enumerate(steps, 1):
        pdf.set_fill_color(17, 17, 17)
        pdf.rect(m, y, 9.0, 9.0, style="F")
        pdf.set_font("DV", "B", 11)
        pdf.set_text_color(255, 255, 255)
        pdf.set_xy(m, y + 1.8)
        pdf.cell(9.0, 5, str(i), align="C")
        pdf.set_text_color(*INK)
        pdf.t(m + 13, y + 1.0, title, 9.6, bold=True)
        y = pdf.para(m + 13, y + 5.6, w - 13, body, size=8.2, lh=4.2) + 4.0

    y += 2.0
    pdf.t(m, y, "WHAT WE PAY FOR", 8.0, bold=True, spacing=1.8)
    pdf.rule(m, y + 4.0, w * 0.46, 0.45)
    pdf.t(m + w * 0.52, y, "WHAT DECIDES THE PRICE", 8.0, bold=True, spacing=1.8)
    pdf.rule(m + w * 0.52, y + 4.0, w * 0.48, 0.45)
    y += 8.0
    left_text = ("ThinkPad T and X series · Dell Latitude 5000 and 7000 · HP EliteBook · MacBook Air and Pro "
                 "2015–2019 · most 8th-generation-i5-and-newer business laptops.\n\n"
                 "Not whitebox or no-name brands — we cannot get parts for them, so we cannot support them. We will "
                 "still tell you honestly what to do with it.")
    left_end = pdf.para(m, y, w * 0.46, left_text, size=8.2, lh=4.3)
    ry = y
    for label, note in [("Model and generation", "the biggest factor"), ("Battery health", "above 70% matters"),
                        ("Screen condition", "cracks and marks cost"), ("RAM and storage", "8GB and SSD minimum"),
                        ("Charger included", "yes or no"), ("Physical condition", "hinges, dents, liquid")]:
        pdf.set_font("DV", "", 8.0)
        pdf.set_xy(m + w * 0.52, ry)
        pdf.cell(w * 0.33, 4.4, label)
        pdf.set_font("DV", "", 7.0)
        pdf.set_text_color(*GREY)
        pdf.set_xy(m + w * 0.52 + w * 0.33, ry)
        pdf.cell(w * 0.15, 4.4, note, align="R")
        pdf.set_text_color(*INK)
        pdf.hline(m + w * 0.52, ry + 5.0, w * 0.48, 0.1, (190, 190, 190))
        ry += 6.2

    y = max(left_end, ry) + 6.0
    pdf.set_fill_color(240, 240, 240)
    pdf.rect(m, y, w, 20.0, style="F")
    pdf.para(m + 3, y + 3.4, w - 6,
             "Already bought from us? We buy it back within 18 months at 40–50% of what you paid, because we know "
             "exactly what condition it left in. That is the closest thing to a guaranteed resale value you will "
             "find in Kathmandu.", size=8.8, lh=4.6)
    pdf.foot("Second Shift · we buy, we repair, we resell · [Shop address], Kathmandu · [98XXXXXXXX]")

# =========================================================================
# BUILD
# =========================================================================


# =========================================================================
# TIERS — what gets printed, what stays on the phone, what goes on a sticker
# =========================================================================
# PRINT: must be on paper. A signature, a carbon copy, or stuck to a machine.
PRINT = [
    ("01-warranty-card",   "Warranty card, front & back",      "A6", warranty_card),
    ("03-intake-slip",     "Device intake slip (2-part)",      "A5", intake_slip),
    ("04-purchase-form",   "Purchase form — we buy",           "A5", purchase_form),
    ("05b-handover",       "Handover checklist",               "A5", handover),
]

# DIGITAL: fills on a phone or laptop. Screenshot, PDF, or WhatsApp to the customer.
DIGITAL = [
    ("02a-sale-invoice",    "Sale invoice",                       "A5", sale_invoice),
    ("02b-service-invoice", "Service invoice",                    "A5", service_invoice),
    ("05a-job-sheet",       "Repair authorisation & job sheet",   "A5", job_sheet),
    ("06-quotation",        "Quotation & authorisation",          "A5", quotation),
    ("07a-warranty-claim",  "Warranty claim record",              "A5", warranty_claim),
    ("07b-refusal-note",    "Warranty decision — not covered",    "A5", refusal_note),
    ("08-data-wipe",        "Data wipe certificate",              "A5", data_wipe),
    ("10-burn-in",          "72-hour burn-in sheet",              "A4", burnin),
]

# STICKERS: one stock size (63.5 × 38 mm), one cutting job.
STICKER = [
    ("09-unit-tags",         "Asset tags, SS-001 and up",          labels),
    ("16-warranty-stickers", "Warranty stickers",                   warranty_stickers),
    ("17-seal-stickers",     "Security seal stickers",              seal_stickers),
    ("18-shelf-stickers",    "Shelf / price stickers",              tested_stickers),
    ("19-bench-stickers",    "Bench, failure & blank stickers",     bench_stickers),
]

# WALL: printed once, laminated, never written on.
WALL = [
    ("11-price-board",   "Price list board",                "A3", price_board),
    ("12-counter-card",  "Counter card",                    "A5", counter_card),
    ("13-poster-tested", "Poster — 31 points",              "A3", poster_tested),
    ("14-poster-data",   "Poster — your files",             "A3", poster_data),
    ("15-buying-guide",  "Selling us your laptop (flyer)",   "A4", buying_guide),
]

DOCS = [("00-print-guide", "Printing guide", cover)] \
     + [(n, l, f) for n, l, sz, f in PRINT] \
     + [(n, l, f) for n, l, sz, f in DIGITAL] \
     + [(n, l, f) for n, l, f in STICKER] \
     + [(n, l, f) for n, l, sz, f in WALL]


def build():
    os.makedirs(OUT, exist_ok=True)
    made = []

    def one(name, fn):
        pdf = Doc(A5)
        fn(pdf)
        path = os.path.join(OUT, name + ".pdf")
        pdf.output(path)
        made.append((name, path, pdf.pages_count))

    for name, label, fn in DOCS:
        one(name, fn)

    def bundle(fname, first, fns):
        pdf = Doc(A5)
        if first:
            first(pdf)
        for fn in fns:
            fn(pdf)
        path = os.path.join(OUT, fname)
        pdf.output(path)
        made.append((fname, path, pdf.pages_count))

    bundle("PRINT-ONLY.pdf", cover, [f for _, _, _, f in PRINT])
    bundle("STICKERS.pdf", None, [f for _, _, f in STICKER])
    bundle("DIGITAL-FORMS.pdf", None, [f for _, _, _, f in DIGITAL])
    bundle("Second-Shift-Paperwork-COMPLETE.pdf", cover,
           [f for _, _, _, f in PRINT] + [f for _, _, f in STICKER]
           + [f for _, _, _, f in DIGITAL] + [f for _, _, _, f in WALL])

    for name, path, n in made:
        print("%-38s %2d page(s)  %7.1f KB" % (name, n, os.path.getsize(path) / 1024))


if __name__ == "__main__":
    build()
