"""Second Shift — page 1 of the pack: what to print, what to keep digital, what goes on a sticker.

Imported by build_pdfs.py. Kept in its own file because it is the page you will edit
most often (shop address, phone, PAN, quantities).
"""


def cover_pdf(pdf, A4, INK, GREY):
    """Draw the guide page onto an fpdf2 Doc instance."""
    pdf.add_page(format=A4)
    m = 14.0
    w = A4[0] - 2 * m

    # ---------- masthead ----------
    pdf.set_fill_color(17, 17, 17)
    pdf.rect(0, 0, A4[0], 44.0, style="F")
    pdf.t(m, 10.5, "SECOND SHIFT", 23.0, bold=True, spacing=3.2, color=(255, 255, 255))
    pdf.t(m, 24.0, "REPAIR · RESTORE · RESELL", 8.0, spacing=3.8, color=(205, 205, 205))
    pdf.set_font("DV", "", 7.4)
    pdf.set_text_color(200, 200, 200)
    pdf.set_xy(m, 32.5)
    pdf.cell(w, 5, "[Shop address], Ward ___, Kathmandu   ·   [98XXXXXXXX]   ·   PAN [XXXXXXXXX]")
    pdf.set_text_color(*INK)

    y = 52.0
    pdf.set_font("DV", "B", 18.0)
    pdf.set_xy(m, y)
    pdf.cell(w, 8, "What to print, what to keep on the phone")
    y += 9.5

    y = pdf.para(m, y, w * 0.94,
                 "Not everything here belongs on paper. Four things must be signed or stuck on a machine. "
                 "Eight fill faster on a phone or a laptop. Five are stickers, all on one stock size.",
                 size=8.4, lh=4.4, color=(55, 55, 55))
    y += 4.5

    # ---------- three columns ----------
    colw = (w - 12) / 3
    xs = [m, m + colw + 6, m + 2 * (colw + 6)]

    def head(x, label, note):
        pdf.set_fill_color(17, 17, 17)
        pdf.rect(x, y, colw, 10.4, style="F")
        pdf.set_font("DV", "B", 8.2)
        pdf.set_text_color(255, 255, 255)
        pdf.set_xy(x + 2.4, y + 1.8)
        pdf.cell(colw - 4.8, 3.8, label)
        pdf.set_font("DV", "", 5.2)
        pdf.set_xy(x + 2.4, y + 6.0)
        pdf.cell(colw - 4.8, 3.0, note)
        pdf.set_text_color(*INK)

    def items(x, yy, pairs):
        for code, name in pairs:
            pdf.set_font("DV", "B", 6.3)
            pdf.set_xy(x + 2.4, yy)
            pdf.cell(7.6, 3.3, code)
            pdf.set_font("DV", "", 6.3)
            pdf.set_xy(x + 10.4, yy)
            pdf.multi_cell(colw - 12.4, 3.2, name)
            yy = pdf.get_y() + 1.7
        return yy + 0.9   # trailing gap so a note never touches the heading below

    def note(x, yy, text):
        pdf.set_font("DV", "B", 5.9)
        pdf.set_xy(x + 2.4, yy)
        pdf.multi_cell(colw - 4.8, 3.1, text)

    head(xs[0], "PRINT ON PAPER", "signed, carbon-copied, or handed over")
    y1 = items(xs[0], y + 12.0, [
        ("01", "Warranty card — A6, one per sale, signed at handover"),
        ("03", "Intake slip — 2-part NCR, both sides sign"),
        ("04", "Purchase form — seller ID, thumbprint, declaration"),
        ("05b", "Handover checklist — the second signature"),
    ])
    note(xs[0], y1, "Print 100–200 of each. Running out of these costs you evidence.")
    y1 = pdf.get_y()

    head(xs[1], "DIGITAL IS FINE", "fill on the phone, send a PDF")
    y2 = items(xs[1], y + 12.0, [
        ("02", "Sale & service invoices"),
        ("05a", "Repair authorisation & job sheet"),
        ("06", "Quotation & authorisation"),
        ("07", "Warranty claim & refusal note"),
        ("08", "Data wipe certificate"),
        ("10", "72-hour burn-in sheet"),
    ])
    note(xs[1], y2, "Two conditions: paper on request, and the yes photographed.")
    y2 = pdf.get_y()

    head(xs[2], "STICKERS", "one stock: 63.5 × 38 mm, 18 up")
    y3 = items(xs[2], y + 12.0, [
        ("09", "Asset tags SS-001 and up — every machine"),
        ("16", "Warranty stickers — on the lid"),
        ("17", "Security seals — over a chassis screw"),
        ("18", "Shelf / price stickers"),
        ("19", "Bench, failed-burn-in, blank"),
    ])
    note(xs[2], y3, "Cut on the marks, or ask a sticker printer for die-cut.")
    y3 = pdf.get_y()

    y = max(y1, y2, y3) + 11.0

    # ---------- file list ----------
    pdf.t(m, y, "WHAT IS IN THIS PACK", 7.2, bold=True, spacing=1.4)
    pdf.rule(m, y + 3.6, w, 0.5)
    y += 6.8
    for name, pages, blurb in [
        ("PRINT-ONLY.pdf", "6 pages", "Print this one. The four paper documents, with this guide in front."),
        ("STICKERS.pdf", "5 pages", "All five sticker sheets. Same stock size, one cutting job."),
        ("DIGITAL-FORMS.pdf", "8 pages", "Your digital tier as printable forms, for when you want a pad anyway."),
        ("Second-Shift-Paperwork-COMPLETE.pdf", "24 pages", "Everything in working order. For the file, not the printer."),
    ]:
        pdf.set_font("DV", "B", 6.9)
        pdf.set_xy(m, y)
        pdf.cell(60.0, 3.6, name)
        pdf.set_font("DV", "", 6.1)
        pdf.set_xy(m + 60.0, y)
        pdf.cell(13.0, 3.6, pages)
        pdf.set_xy(m + 73.0, y)
        pdf.cell(w - 73.0, 3.6, blurb)
        y += 4.5

    # ---------- two footnotes ----------
    y += 4.5
    colw2 = (w - 10) / 2
    pdf.t(m, y, "PRINT SETTINGS, EVERY TIME", 7.2, bold=True, spacing=1.4)
    pdf.rule(m, y + 3.6, colw2, 0.5)
    pdf.para(m, y + 6.8, colw2,
             "Margins: None. Background graphics: ON. Scale: 100%, never “fit to page”. Black and white.\n\n"
             "For NCR: give the printer the original plus one copy, and insist the numbering runs consecutively "
             "across both parts.\n\n"
             "Replace the [bracketed placeholders] — address, ward, phone, PAN — before anything goes to a printer.",
             size=6.9, lh=3.55, color=(55, 55, 55))

    x2 = m + colw2 + 10
    pdf.t(x2, y, "ONE THING TO GET RIGHT", 7.2, bold=True, spacing=1.4)
    pdf.rule(x2, y + 3.6, colw2, 0.5)
    pdf.para(x2, y + 6.8, colw2,
             "A digital job sheet is fine until a customer says “I never approved that price.” Then all you have "
             "is a memory.\n\n"
             "So the quotation can start on the phone — but the approval gets signed on the screen and photographed.\n\n"
             "The warranty card and the intake slip stay on paper. Those two decide disputes.",
             size=6.9, lh=3.55, color=(55, 55, 55))

    # ---------- how the three tiers run together ----------
    y3b = y + 42.0
    pdf.t(m, y3b, "HOW IT RUNS AT THE COUNTER", 7.2, bold=True, spacing=1.4)
    pdf.rule(m, y3b + 3.6, w, 0.5)
    y3b += 7.0
    flow = [("1", "A laptop arrives", "Intake slip on paper. Serial photographed. Condition marked, not described. Signed by both."),
            ("2", "You diagnose", "Job sheet and quotation on the phone or laptop. Photo of the fault into the same file."),
            ("3", "The customer says yes", "Approval signed on the screen and photographed, or on a printed quotation. No verbal approvals."),
            ("4", "It goes back", "Invoice as a PDF on WhatsApp. Warranty sticker on the lid, asset tag on the base, handover checklist signed.")]
    fw = (w - 3 * 6.0) / 4
    for i, (num, title, body_txt) in enumerate(flow):
        x = m + i * (fw + 6.0)
        pdf.set_fill_color(17, 17, 17)
        pdf.rect(x, y3b, 6.6, 6.6, style="F")
        pdf.set_font("DV", "B", 8.0)
        pdf.set_text_color(255, 255, 255)
        pdf.set_xy(x, y3b + 1.0)
        pdf.cell(6.6, 3.2, num, align="C")
        pdf.set_text_color(*INK)
        pdf.set_font("DV", "B", 6.8)
        pdf.set_xy(x + 8.6, y3b + 0.8)
        pdf.cell(fw - 8.6, 3.2, title)
        pdf.para(x, y3b + 8.6, fw, body_txt, size=6.3, lh=3.3, color=(60, 60, 60))

    pdf.foot("Second Shift · counter paperwork · print black on white · keep the originals behind the counter")
