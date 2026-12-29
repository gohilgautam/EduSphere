"""Export to and import from CSV files."""
import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import ValidationError

from .fields import columns, with_labels, writable
from .queries import _filtered, _ordered, _res
from .saving import save
from .schemas import CREATE

router = APIRouter(prefix="/r")


MAX_IMPORT = 2000


def _safe_cell(value) -> str:
    text = "" if value is None else str(value)
    # Stop spreadsheet apps from running exported text as a formula.
    return "'" + text if text[:1] in "=+-@\t\r" and isinstance(value, str) and text else text


@router.get("/{key}/export", tags=["records"])
def export_rows(request: Request, found=Depends(_res), q: str | None = None):
    res, ctx = found
    ctx.need(res.module, "export")
    rows = with_labels(ctx.db, ctx.db.scalars(_ordered(res, _filtered(res, ctx, request, q), None).limit(20000)).all())
    names = [c.name for c in columns(res.model) if c.name != "school_id"]
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(names)
    for r in rows:
        writer.writerow([_safe_cell(r.get("_labels", {}).get(n, r[n])) for n in names])
    ctx.log("export", res.key, changes={"rows": len(rows)})
    ctx.db.commit()
    return Response("\ufeff" + out.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{res.key}.csv"'})


@router.post("/{key}/import", tags=["records"])
def import_rows(file: UploadFile, found=Depends(_res)):
    """Create rows from a CSV whose headings are field names. Either every row is saved or none is."""
    res, ctx = found
    if "c" not in res.write:
        raise HTTPException(405, "These records can't be imported.")
    ctx.need(res.module, "import")
    ctx.need(res.module, res.create_needs)
    raw = file.file.read(2_000_001)
    if len(raw) > 2_000_000:
        raise HTTPException(413, "The file is larger than 2 MB.")
    try:
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    except (UnicodeDecodeError, csv.Error):
        raise HTTPException(422, "Save the file as CSV (UTF-8) and try again.")
    if not rows or len(rows) > MAX_IMPORT:
        raise HTTPException(422, f"The file must have between 1 and {MAX_IMPORT} rows.")
    allowed = {c.name for c in writable(res.model)}
    unknown = [h for h in rows[0] if h not in allowed]
    if unknown:
        raise HTTPException(422, f"Unknown column: {unknown[0]}. Allowed: {', '.join(sorted(allowed))}.")
    for number, raw_row in enumerate(rows, start=2):
        try:
            data = CREATE[res.key](**{k: v for k, v in raw_row.items() if v not in ("", None)})
            save(ctx, res, res.model(), data.model_dump(exclude_unset=True))
        except ValidationError as e:
            err = e.errors()[0]
            ctx.db.rollback()
            raise HTTPException(422, f"Row {number}, {err['loc'][0] if err['loc'] else 'row'}: {err['msg']}")
        except HTTPException as e:
            ctx.db.rollback()
            raise HTTPException(e.status_code, f"Row {number}: {e.detail}")
    ctx.db.commit()
    return {"created": len(rows)}
