# export_engine.py – PDF and Excel report generation
from datetime import datetime
from pathlib import Path
import openpyxl
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, numbers
)
from openpyxl.utils import get_column_letter
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph,
    Spacer, HRFlowable
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT

from helpers import format_vnd, format_quantity

# ── Color palette ──────────────────────────────────────────────────────────────
BLUE_DARK  = colors.HexColor("#0F2D57")
BLUE_MID   = colors.HexColor("#1565C0")
BLUE_LIGHT = colors.HexColor("#DBEAFE")
GREEN      = colors.HexColor("#2E7D32")
ORANGE     = colors.HexColor("#E65100")
GRAY_LIGHT = colors.HexColor("#F8FAFC")
GRAY_MID   = colors.HexColor("#E0E4EA")
WHITE      = colors.white

# ── Font registration (uses DejaVu which ships with reportlab) ─────────────────
def _register_font():
    """Try to register a Unicode font; fall back to Helvetica gracefully."""
    try:
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont
        pdfmetrics.registerFont(UnicodeCIDFont('HeiseiMin-W3'))
        return 'HeiseiMin-W3'
    except Exception:
        pass
    # DejaVu Sans (bundled with many Python installs)
    candidates = [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/dejavu/DejaVuSans.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/tahoma.ttf"),
    ]
    for p in candidates:
        if p.exists():
            try:
                pdfmetrics.registerFont(TTFont("Unicode", str(p)))
                return "Unicode"
            except Exception:
                pass
    return "Helvetica"

_PDF_FONT = _register_font()


def _pdf_style(size=10, bold=False, color=colors.black, align=TA_LEFT):
    return ParagraphStyle(
        name='custom',
        fontName=_PDF_FONT + ('-Bold' if bold and _PDF_FONT == 'Helvetica' else ''),
        fontSize=size,
        textColor=color,
        alignment=align,
        leading=size * 1.4,
    )


def _table_style_base(header_rows=1):
    cmds = [
        ('BACKGROUND',  (0, 0), (-1, header_rows - 1), BLUE_DARK),
        ('TEXTCOLOR',   (0, 0), (-1, header_rows - 1), WHITE),
        ('FONTNAME',    (0, 0), (-1, header_rows - 1), _PDF_FONT),
        ('FONTSIZE',    (0, 0), (-1, header_rows - 1), 9),
        ('ALIGN',       (0, 0), (-1, header_rows - 1), 'CENTER'),
        ('ROWBACKGROUNDS', (0, header_rows), (-1, -1), [WHITE, GRAY_LIGHT]),
        ('FONTNAME',    (0, header_rows), (-1, -1), _PDF_FONT),
        ('FONTSIZE',    (0, header_rows), (-1, -1), 8.5),
        ('GRID',        (0, 0), (-1, -1), 0.4, GRAY_MID),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING',(0, 0), (-1, -1), 6),
        ('TOPPADDING',  (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING',(0,0), (-1, -1), 4),
        ('VALIGN',      (0, 0), (-1, -1), 'MIDDLE'),
    ]
    return TableStyle(cmds)


def _xlsx_header_fill():
    return PatternFill("solid", fgColor="0F2D57")


def _xlsx_alt_fill():
    return PatternFill("solid", fgColor="F8FAFC")


def _xlsx_border():
    thin = Side(style='thin', color='DDE1E7')
    return Border(left=thin, right=thin, top=thin, bottom=thin)


def _xlsx_write_header(ws, headers, row=1, col_start=1):
    hf = _xlsx_header_fill()
    for ci, h in enumerate(headers, col_start):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.font      = Font(bold=True, color="FFFFFF", size=10)
        cell.fill      = hf
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border    = _xlsx_border()
    ws.row_dimensions[row].height = 22


def _xlsx_write_row(ws, values, row, alt=False):
    fill = _xlsx_alt_fill() if alt else PatternFill("solid", fgColor="FFFFFF")
    for ci, v in enumerate(values, 1):
        cell = ws.cell(row=row, column=ci, value=v)
        cell.fill   = fill
        cell.border = _xlsx_border()
        cell.alignment = Alignment(vertical='center')
        if isinstance(v, (int, float)):
            cell.alignment = Alignment(horizontal='right', vertical='center')


def _xlsx_autowidth(ws, min_w=10, max_w=40):
    for col in ws.columns:
        best = min_w
        for cell in col:
            if cell.value:
                best = min(max_w, max(best, len(str(cell.value)) + 2))
        ws.column_dimensions[get_column_letter(col[0].column)].width = best


# ══════════════════════════════════════════════════════════════════════════════
# PDF EXPORTS
# ══════════════════════════════════════════════════════════════════════════════
def _pdf_doc_header(story, title, subtitle, period=None):
    story.append(Paragraph("BIKESHOP PRO", _pdf_style(20, True, BLUE_DARK, TA_CENTER)))
    story.append(Paragraph(title, _pdf_style(14, True, BLUE_MID, TA_CENTER)))
    if subtitle:
        story.append(Paragraph(subtitle, _pdf_style(10, False, colors.gray, TA_CENTER)))
    if period:
        story.append(Paragraph(period, _pdf_style(9, False, colors.gray, TA_CENTER)))
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")
    story.append(Paragraph(f"Xuat bao cao luc: {ts}", _pdf_style(8, False, colors.gray, TA_RIGHT)))
    story.append(HRFlowable(width="100%", thickness=1.5, color=BLUE_DARK, spaceAfter=10))


def export_revenue_pdf(rows_day, rows_month, from_date, to_date, filepath):
    doc   = SimpleDocTemplate(str(filepath), pagesize=A4,
                               leftMargin=1.5*cm, rightMargin=1.5*cm,
                               topMargin=1.5*cm, bottomMargin=1.5*cm)
    story = []
    _pdf_doc_header(story, "BAO CAO DOANH THU",
                    "Tong hop doanh thu theo ngay va thang",
                    f"Tu: {from_date}  Den: {to_date}")

    # Summary total
    total_rev  = sum(r['revenue'] or 0 for r in rows_day)
    total_inv  = sum(r['invoice_count'] or 0 for r in rows_day)
    summary_data = [
        ["Tong so hoa don", "Tong doanh thu"],
        [str(total_inv),    format_vnd(total_rev)],
    ]
    st = Table(summary_data, colWidths=[8*cm, 8*cm])
    st.setStyle(TableStyle([
        ('BACKGROUND', (0,0),(-1,0), BLUE_MID),
        ('TEXTCOLOR',  (0,0),(-1,0), WHITE),
        ('ALIGN',      (0,0),(-1,-1),'CENTER'),
        ('FONTSIZE',   (0,0),(-1,-1), 11),
        ('FONTNAME',   (0,0),(-1,-1), _PDF_FONT),
        ('FONTSIZE',   (0,1),(-1,-1), 14),
        ('BACKGROUND', (0,1),(-1,-1), BLUE_LIGHT),
        ('GRID',       (0,0),(-1,-1), 0.5, GRAY_MID),
        ('TOPPADDING', (0,0),(-1,-1), 8),
        ('BOTTOMPADDING',(0,0),(-1,-1), 8),
    ]))
    story.append(st)
    story.append(Spacer(1, 14))

    # Daily breakdown
    if rows_day:
        story.append(Paragraph("DOANH THU THEO NGAY", _pdf_style(11, True, BLUE_DARK)))
        story.append(Spacer(1, 6))
        data = [["Ngay", "So hoa don", "Doanh thu"]]
        for r in rows_day:
            data.append([r['day'], str(r['invoice_count']), format_vnd(r['revenue'] or 0)])
        t = Table(data, colWidths=[5*cm, 5*cm, 7*cm])
        t.setStyle(_table_style_base())
        t.setStyle(TableStyle([*_table_style_base().getCommands(),
                                ('ALIGN',(1,0),(-1,-1),'RIGHT')]))
        story.append(t)
        story.append(Spacer(1, 14))

    # Monthly breakdown
    if rows_month:
        story.append(Paragraph("DOANH THU THEO THANG", _pdf_style(11, True, BLUE_DARK)))
        story.append(Spacer(1, 6))
        MONTH_VN = {
            "01":"Thang 1","02":"Thang 2","03":"Thang 3","04":"Thang 4",
            "05":"Thang 5","06":"Thang 6","07":"Thang 7","08":"Thang 8",
            "09":"Thang 9","10":"Thang 10","11":"Thang 11","12":"Thang 12",
        }
        data = [["Thang", "So hoa don", "Doanh thu", "Giam gia"]]
        for r in rows_month:
            data.append([
                MONTH_VN.get(r['month'], r['month']),
                str(r['invoice_count']),
                format_vnd(r['revenue'] or 0),
                format_vnd(r['total_discount'] or 0),
            ])
        t = Table(data, colWidths=[4*cm, 4*cm, 6*cm, 4*cm])
        t.setStyle(TableStyle([*_table_style_base().getCommands(),
                                ('ALIGN',(1,0),(-1,-1),'RIGHT')]))
        story.append(t)

    doc.build(story)


def export_top_products_pdf(rows, from_date, to_date, filepath):
    doc   = SimpleDocTemplate(str(filepath), pagesize=A4,
                               leftMargin=1.5*cm, rightMargin=1.5*cm,
                               topMargin=1.5*cm, bottomMargin=1.5*cm)
    story = []
    _pdf_doc_header(story, "BAO CAO SAN PHAM BAN CHAY",
                    "Top san pham theo doanh thu",
                    f"Tu: {from_date}  Den: {to_date}")

    data = [["#", "Ma SP", "Ten san pham", "DVT", "So luong", "Doanh thu"]]
    for i, r in enumerate(rows, 1):
        data.append([
            str(i), r['code'], r['name'], r['unit'] or "",
            format_quantity(r['total_qty']),
            format_vnd(r['total_revenue'] or 0),
        ])
    t = Table(data, colWidths=[1*cm, 2.5*cm, 7*cm, 1.5*cm, 2.5*cm, 4*cm])
    t.setStyle(TableStyle([*_table_style_base().getCommands(),
                            ('ALIGN',(0,0),(0,-1),'CENTER'),
                            ('ALIGN',(4,0),(-1,-1),'RIGHT')]))
    story.append(t)
    doc.build(story)


def export_repair_pdf(summary, by_type, top_services, from_date, to_date, filepath):
    doc   = SimpleDocTemplate(str(filepath), pagesize=A4,
                               leftMargin=1.5*cm, rightMargin=1.5*cm,
                               topMargin=1.5*cm, bottomMargin=1.5*cm)
    story = []
    _pdf_doc_header(story, "BAO CAO SUA CHUA",
                    "Tong hop hoat dong sua chua",
                    f"Tu: {from_date}  Den: {to_date}")

    if summary:
        s = summary
        sum_data = [
            ["Tong phieu", "Da ban giao", "Dang xu ly", "Da huy"],
            [str(s['total_orders']), str(s['delivered']),
             str(s['in_progress']), str(s['cancelled'])],
        ]
        st = Table(sum_data, colWidths=[4.5*cm]*4)
        st.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0), BLUE_MID),
            ('TEXTCOLOR', (0,0),(-1,0), WHITE),
            ('ALIGN',     (0,0),(-1,-1),'CENTER'),
            ('FONTSIZE',  (0,0),(-1,-1), 10),
            ('FONTNAME',  (0,0),(-1,-1), _PDF_FONT),
            ('FONTSIZE',  (0,1),(-1,-1), 13),
            ('BACKGROUND',(0,1),(-1,-1), BLUE_LIGHT),
            ('GRID',      (0,0),(-1,-1), 0.5, GRAY_MID),
            ('TOPPADDING',(0,0),(-1,-1), 8),
            ('BOTTOMPADDING',(0,0),(-1,-1), 8),
        ]))
        story.append(st)
        story.append(Spacer(1, 10))

        rev_data = [
            ["Tong doanh thu", "Tien cong", "Tien linh kien", "Da thu"],
            [format_vnd(s['total_revenue']), format_vnd(s['labor_revenue']),
             format_vnd(s['parts_revenue']),  format_vnd(s['total_paid'])],
        ]
        rt = Table(rev_data, colWidths=[4.5*cm]*4)
        rt.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0), GREEN),
            ('TEXTCOLOR', (0,0),(-1,0), WHITE),
            ('ALIGN',     (0,0),(-1,-1),'CENTER'),
            ('FONTSIZE',  (0,0),(-1,-1), 9),
            ('FONTNAME',  (0,0),(-1,-1), _PDF_FONT),
            ('FONTSIZE',  (0,1),(-1,-1), 10),
            ('BACKGROUND',(0,1),(-1,-1), colors.HexColor("#E8F5E9")),
            ('GRID',      (0,0),(-1,-1), 0.5, GRAY_MID),
            ('TOPPADDING',(0,0),(-1,-1), 8),
            ('BOTTOMPADDING',(0,0),(-1,-1), 8),
        ]))
        story.append(rt)
        story.append(Spacer(1, 14))

    if top_services:
        story.append(Paragraph("DICH VU SUA CHUA PHAT SINH NHIEU NHAT",
                                _pdf_style(11, True, BLUE_DARK)))
        story.append(Spacer(1, 6))
        data = [["#", "Ten dich vu", "So lan", "Tong thu"]]
        for i, r in enumerate(top_services, 1):
            data.append([str(i), r['service_name'],
                         str(r['usage_count']), format_vnd(r['total_revenue'] or 0)])
        t = Table(data, colWidths=[1*cm, 10*cm, 3*cm, 4*cm])
        t.setStyle(TableStyle([*_table_style_base().getCommands(),
                                ('ALIGN',(2,0),(-1,-1),'RIGHT')]))
        story.append(t)

    doc.build(story)


def export_inventory_pdf(rows, filepath):
    doc   = SimpleDocTemplate(str(filepath), pagesize=A4,
                               leftMargin=1.5*cm, rightMargin=1.5*cm,
                               topMargin=1.5*cm, bottomMargin=1.5*cm)
    story = []
    _pdf_doc_header(story, "BAO CAO TON KHO", "Gia tri hang ton kho hien tai")

    total_cost = sum((r['cost_value'] or 0) for r in rows)
    total_sell = sum((r['sell_value'] or 0) for r in rows)

    data = [["#","Ma","Ten san pham","DVT","Ton kho","Gia nhap","GT Nhap","GT Ban"]]
    for i, r in enumerate(rows, 1):
        data.append([
            str(i), r['code'], r['name'], r['unit'] or "",
            format_quantity(r['quantity']),
            format_vnd(r['purchase_price']),
            format_vnd(r['cost_value'] or 0),
            format_vnd(r['sell_value']  or 0),
        ])
    data.append(["", "", "TONG CONG", "", "", "",
                 format_vnd(total_cost), format_vnd(total_sell)])

    t = Table(data, colWidths=[0.8*cm,2*cm,6.5*cm,1.2*cm,1.8*cm,2.5*cm,2.5*cm,2.5*cm])
    cmds = list(_table_style_base().getCommands())
    cmds += [
        ('ALIGN', (4,0),(-1,-1), 'RIGHT'),
        ('BACKGROUND', (0,-1),(-1,-1), BLUE_LIGHT),
        ('FONTNAME', (0,-1),(-1,-1), _PDF_FONT),
        ('FONTSIZE', (0,-1),(-1,-1), 9),
    ]
    t.setStyle(TableStyle(cmds))
    story.append(t)
    doc.build(story)


# ══════════════════════════════════════════════════════════════════════════════
# EXCEL EXPORTS
# ══════════════════════════════════════════════════════════════════════════════
def _xlsx_new_wb(title):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = title
    return wb, ws


def export_revenue_xlsx(rows_day, rows_month, from_date, to_date, filepath):
    wb = openpyxl.Workbook()

    # ── Sheet 1: Daily ───────────────────────────────────────────
    ws1 = wb.active
    ws1.title = "Theo ngay"
    ws1['A1'] = "BAO CAO DOANH THU THEO NGAY"
    ws1['A1'].font = Font(bold=True, size=14, color="0F2D57")
    ws1['A2'] = f"Tu: {from_date}  Den: {to_date}"
    ws1['A2'].font = Font(italic=True, size=10, color="546E7A")
    ws1.merge_cells('A1:C1')
    ws1.row_dimensions[1].height = 28

    headers = ["Ngay", "So hoa don", "Doanh thu (VND)"]
    _xlsx_write_header(ws1, headers, row=4)
    total_rev = 0; total_inv = 0
    for i, r in enumerate(rows_day):
        row_n = i + 5
        alt   = (i % 2 == 1)
        rev   = r['revenue'] or 0
        total_rev += rev; total_inv += r['invoice_count'] or 0
        _xlsx_write_row(ws1, [r['day'], r['invoice_count'], rev], row_n, alt)
        ws1.cell(row_n, 3).number_format = '#,##0'
    # Total row
    tr = len(rows_day) + 5
    _xlsx_write_row(ws1, ["TONG CONG", total_inv, total_rev], tr)
    ws1.cell(tr, 1).font = Font(bold=True)
    ws1.cell(tr, 3).number_format = '#,##0'
    ws1.cell(tr, 1).fill = PatternFill("solid", fgColor="DBEAFE")
    ws1.cell(tr, 2).fill = PatternFill("solid", fgColor="DBEAFE")
    ws1.cell(tr, 3).fill = PatternFill("solid", fgColor="DBEAFE")
    _xlsx_autowidth(ws1)

    # ── Sheet 2: Monthly ─────────────────────────────────────────
    MONTH_VN = {
        "01":"Thang 1","02":"Thang 2","03":"Thang 3","04":"Thang 4",
        "05":"Thang 5","06":"Thang 6","07":"Thang 7","08":"Thang 8",
        "09":"Thang 9","10":"Thang 10","11":"Thang 11","12":"Thang 12",
    }
    ws2 = wb.create_sheet("Theo thang")
    ws2['A1'] = "BAO CAO DOANH THU THEO THANG"
    ws2['A1'].font = Font(bold=True, size=14, color="0F2D57")
    ws2.merge_cells('A1:D1')
    _xlsx_write_header(ws2, ["Thang","So hoa don","Doanh thu (VND)","Giam gia (VND)"], row=3)
    for i, r in enumerate(rows_month):
        rn  = i + 4
        rev = r['revenue'] or 0
        dis = r['total_discount'] or 0
        _xlsx_write_row(ws2, [MONTH_VN.get(r['month'], r['month']),
                               r['invoice_count'], rev, dis], rn, i%2==1)
        ws2.cell(rn, 3).number_format = '#,##0'
        ws2.cell(rn, 4).number_format = '#,##0'
    _xlsx_autowidth(ws2)

    wb.save(str(filepath))


def export_top_products_xlsx(rows, from_date, to_date, filepath):
    wb, ws = _xlsx_new_wb("San pham ban chay")
    ws['A1'] = "BAO CAO SAN PHAM BAN CHAY"
    ws['A1'].font = Font(bold=True, size=14, color="0F2D57")
    ws.merge_cells('A1:F1')
    ws['A2'] = f"Tu: {from_date}  Den: {to_date}"
    _xlsx_write_header(ws, ["#","Ma SP","Ten san pham","DVT","So luong ban","Doanh thu (VND)"], row=4)
    for i, r in enumerate(rows):
        rn = i + 5
        rev = r['total_revenue'] or 0
        _xlsx_write_row(ws, [i+1, r['code'], r['name'], r['unit'] or "",
                              float(r['total_qty'] or 0), rev], rn, i%2==1)
        ws.cell(rn, 6).number_format = '#,##0'
    _xlsx_autowidth(ws)
    wb.save(str(filepath))


def export_inventory_xlsx(rows, filepath):
    wb, ws = _xlsx_new_wb("Ton kho")
    ws['A1'] = "BAO CAO TON KHO"
    ws['A1'].font = Font(bold=True, size=14, color="0F2D57")
    ws.merge_cells('A1:H1')
    _xlsx_write_header(ws, [
        "#","Ma SP","Ten san pham","Danh muc","DVT",
        "Ton kho","Gia nhap (VND)","GT ton kho (VND)"
    ], row=3)
    total_cost = 0
    for i, r in enumerate(rows):
        rn   = i + 4
        cost = r['cost_value'] or 0; total_cost += cost
        _xlsx_write_row(ws, [
            i+1, r['code'], r['name'], r['category_name'] or "",
            r['unit'] or "", float(r['quantity'] or 0),
            float(r['purchase_price'] or 0), cost
        ], rn, i%2==1)
        ws.cell(rn, 7).number_format = '#,##0'
        ws.cell(rn, 8).number_format = '#,##0'
    tr = len(rows) + 4
    _xlsx_write_row(ws, ["","","TONG CONG","","","","", total_cost], tr)
    ws.cell(tr, 3).font = Font(bold=True)
    ws.cell(tr, 8).number_format = '#,##0'
    for ci in range(1, 9):
        ws.cell(tr, ci).fill = PatternFill("solid", fgColor="DBEAFE")
    _xlsx_autowidth(ws)
    wb.save(str(filepath))


def export_repair_xlsx(summary, by_type, top_services, from_date, to_date, filepath):
    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = "Tong hop"

    ws['A1'] = "BAO CAO SUA CHUA"
    ws['A1'].font = Font(bold=True, size=14, color="0F2D57")
    ws.merge_cells('A1:D1')
    ws['A2'] = f"Tu: {from_date}  Den: {to_date}"

    if summary:
        s = summary
        _xlsx_write_header(ws, ["Chi so","Gia tri"], row=4)
        metrics = [
            ("Tong so phieu", s['total_orders']),
            ("Da ban giao",   s['delivered']),
            ("Dang xu ly",    s['in_progress']),
            ("Da huy",        s['cancelled']),
            ("Tong doanh thu (VND)", s['total_revenue'] or 0),
            ("Tien cong (VND)",      s['labor_revenue']  or 0),
            ("Tien linh kien (VND)", s['parts_revenue']  or 0),
            ("Da thu (VND)",         s['total_paid']     or 0),
        ]
        for i, (k, v) in enumerate(metrics):
            rn = i + 5
            _xlsx_write_row(ws, [k, v], rn, i%2==1)
            if "VND" in k:
                ws.cell(rn, 2).number_format = '#,##0'

    if top_services:
        ws2 = wb.create_sheet("Dich vu")
        _xlsx_write_header(ws2, ["#","Ten dich vu","So lan su dung","Tong thu (VND)"], row=1)
        for i, r in enumerate(top_services):
            rn = i + 2
            _xlsx_write_row(ws2, [i+1, r['service_name'],
                                   r['usage_count'], r['total_revenue'] or 0], rn, i%2==1)
            ws2.cell(rn, 4).number_format = '#,##0'
        _xlsx_autowidth(ws2)

    _xlsx_autowidth(ws)
    wb.save(str(filepath))
