from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


class ExcelExporter:
    def export_tickets(self, rows: Iterable[dict[str, Any]], output_path: str | Path) -> Path:
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)

        wb = Workbook()
        ws = wb.active
        ws.title = "Tickets"

        headers = [
            "id",
            "event_name",
            "date",
            "location",
            "price",
            "available_tickets",
            "source_url",
            "scraped_at",
        ]

        ws.append(headers)

        for r in rows:
            ws.append([r.get(h) for h in headers])

        self._format_sheet(ws, len(headers))

        wb.save(output)
        return output

    def _format_sheet(self, ws, num_cols: int) -> None:
        header_fill = PatternFill("solid", fgColor="1F2937")  # slate-ish
        header_font = Font(color="FFFFFF", bold=True)
        header_alignment = Alignment(vertical="center", horizontal="center", wrap_text=True)

        for col_idx in range(1, num_cols + 1):
            c = ws.cell(row=1, column=col_idx)
            c.fill = header_fill
            c.font = header_font
            c.alignment = header_alignment

        # Column widths (best-effort, capped)
        max_width = 60
        for col_idx in range(1, num_cols + 1):
            col_letter = get_column_letter(col_idx)
            max_len = 0
            for cell in ws[col_letter]:
                v = cell.value
                if v is None:
                    continue
                if isinstance(v, datetime):
                    s = v.isoformat()
                else:
                    s = str(v)
                max_len = max(max_len, len(s))
            ws.column_dimensions[col_letter].width = min(max(10, max_len + 2), max_width)

        ws.freeze_panes = "A2"

        # Number formatting
        # price column (E)
        for row in ws.iter_rows(min_row=2, min_col=5, max_col=5):
            for cell in row:
                cell.number_format = '"$"#,##0.00'

        # alignments
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=num_cols):
            for cell in row:
                if cell.column in (2, 4, 7):  # event_name, location, source_url
                    cell.alignment = Alignment(vertical="top", wrap_text=True)
                else:
                    cell.alignment = Alignment(vertical="top")
