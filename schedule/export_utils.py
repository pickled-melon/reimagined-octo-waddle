from io import BytesIO

from django.http import FileResponse
from django.utils import timezone

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def build_xlsx_response(headers, rows, sheet_title, filename_prefix):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_title
    sheet.append(headers)

    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill('solid', fgColor='D9D9D9')

    for row in rows:
        sheet.append(row)

    for index, column in enumerate(sheet.columns, start=1):
        length = max(len('' if cell.value is None else str(cell.value)) for cell in column)
        sheet.column_dimensions[get_column_letter(index)].width = length + 2

    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)

    return FileResponse(
        buffer,
        as_attachment=True,
        filename=f"{filename_prefix}_{timezone.now().strftime('%Y-%m-%d')}.xlsx",
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )