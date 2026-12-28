"""List, read, create, edit, delete, approve, export and import for every resource."""
import csv
import io
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError, create_model
from sqlalchemy import DateTime, Text, String, cast, func, or_, select

from . import models as m
from .access import scoped
from .pictures import photos
from .resources import MODEL_BY_TABLE, RESOURCES, Resource, visible
from .security import Ctx, get_ctx

router = APIRouter(prefix="/r")
SYSTEM = {"id", "created_at", "school_id"}
MAX_IMPORT = 2000


def columns(model):
    return [c for c in model.__table__.columns if not c.info.get("hidden")]


def writable(model):
    return [c for c in columns(model) if c.name not in SYSTEM and not c.info.get("readonly")]


def target_of(col):
    fk = next(iter(col.foreign_keys), None)
    return MODEL_BY_TABLE[fk.column.table.name] if fk else None


def _py_type(col):
    info = col.info
    if "choices" in info:
        return Literal[tuple(info["choices"])]
    limits = {}
    if isinstance(col.type, String) and not isinstance(col.type, Text):
        limits["max_length"] = col.type.length
    if isinstance(col.type, String) and not col.nullable:
        limits["min_length"] = 1
    if "min" in info:
        limits["ge"] = info["min"]
    kind = col.type.python_type
    if kind is int:
        limits["le"] = 2_147_483_647
        limits.setdefault("ge", -2_147_483_648)
    if kind is Decimal:
        limits |= {"max_digits": col.type.precision, "decimal_places": col.type.scale}
        limits.setdefault("ge", 0)
    from typing import Annotated
    return Annotated[kind, Field(**limits)] if limits else kind


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def _input_model(res: Resource, partial: bool):
    fields: dict[str, Any] = {}
    for c in writable(res.model):
        kind = _py_type(c)
        required = not c.nullable and c.default is None and not partial and not c.info.get("optional")
        if c.nullable:
            kind = kind | None
        fields[c.name] = (kind, ... if required else None)
    return create_model(f"{res.model.__name__}{'Edit' if partial else 'Create'}", __base__=_In, **fields)


CREATE = {r.key: _input_model(r, False) for r in RESOURCES.values()}
EDIT = {r.key: _input_model(r, True) for r in RESOURCES.values()}


def label(row) -> str:
    first, *rest = [str(getattr(row, f) or "") for f in row.__label__]
    extra = " ".join(x for x in rest if x)
    return f"{first} ({extra})" if extra else first


def plain(value):
    if isinstance(value, Decimal):
        return float(value)
    return value


def as_dict(row) -> dict:
    return {c.name: plain(getattr(row, c.name)) for c in columns(type(row))}


def with_labels(db, rows) -> list[dict]:
    """Rows as dicts, plus `_labels` holding a readable name for each foreign key."""
    out = [as_dict(r) for r in rows]
    if not rows:
        return out
    for col in columns(type(rows[0])):
        target = target_of(col)
        if target is None or col.name == "school_id" or not hasattr(target, target.__label__[0]):
            continue
        ids = {d[col.name] for d in out if d[col.name] is not None}
        if not ids:
            continue
        cols = [getattr(target, f) for f in target.__label__]
        names = {}
        for rid, first, *rest in db.execute(select(target.id, *cols).where(target.id.in_(ids))):
            extra = " ".join(str(x) for x in rest if x)
            names[rid] = f"{first} ({extra})" if extra else str(first)
        for d in out:
            if d[col.name] in names:
                d.setdefault("_labels", {})[col.name] = names[d[col.name]]
    if isinstance(rows[0], (m.User, m.Staff, m.Student)):
        owner = "id" if isinstance(rows[0], m.User) else "user_id"
        found = photos(db, {d[owner] for d in out if d[owner] is not None})
        for d in out:
            if d[owner] in found:
                d["_photo"] = found[d[owner]]
    return out


def field_specs(model) -> list[dict]:
    kinds = {bool: "bool", int: "int", float: "decimal", Decimal: "decimal", date: "date", datetime: "datetime",
             time: "time", str: "string", dict: "json"}
    specs = []
    for c in columns(model):
        if c.name in ("id", "school_id", "created_at"):
            continue
        target = target_of(c)
        kind = "file" if target is m.StoredFile else "ref" if target else "choice" if "choices" in c.info else \
            "text" if c.info.get("long") else kinds[c.type.python_type]
        name = c.name.removesuffix("_id") if target else c.name
        default = c.default.arg if c.default is not None and c.default.is_scalar else None
        specs.append({"name": c.name, "label": name.replace("_", " ").capitalize(), "type": kind,
                      "required": not c.nullable and c.default is None and not c.info.get("optional"),
                      "readonly": bool(c.info.get("readonly")),
                      "choices": c.info.get("choices"), "ref": target.__tablename__ if target else None,
                      "default": plain(default), "help": c.info.get("help")})
    return specs


def _res(key: str, ctx: Ctx = Depends(get_ctx)) -> tuple[Resource, Ctx]:
    res = RESOURCES.get(key)
    if res is None:
        raise HTTPException(404, "Unknown resource.")
    if not visible(ctx, res):
        raise HTTPException(403, "Your role doesn't have permission to do this.")
    return res, ctx


def _filtered(res: Resource, ctx: Ctx, request: Request, q: str | None):
    M = res.model
    stmt = scoped(ctx, M)
    if q and (terms := [getattr(M, f) for f in res.search]):
        safe = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        conds = [t.ilike(f"%{safe}%", escape="\\") for t in terms]
        stmt = stmt.where(or_(*conds))
    elif q:
        # No text of its own: search the linked student or staff member instead.
        links = []
        for fk, T in (("student_id", m.Student), ("staff_id", m.Staff)):
            if hasattr(M, fk):
                links.append(getattr(M, fk).in_(select(T.id).where(T.full_name.icontains(q, autoescape=True))))
        stmt = stmt.where(or_(*links)) if links else stmt
    names = {c.name: c for c in columns(M)}
    for name, value in request.query_params.items():
        base, _, op = name.partition("__")
        if base not in names or name in ("q",) or value == "":
            continue
        col = getattr(M, base)
        if op in ("from", "to"):
            text_value = cast(value, names[base].type)
            stmt = stmt.where(col >= text_value if op == "from" else col <= text_value)
        else:
            stmt = stmt.where(cast(col, Text) == value)
    return stmt


def _ordered(res: Resource, stmt, sort: str | None):
    sort = sort or res.order
    name = sort.lstrip("-")
    if name not in {c.name for c in columns(res.model)}:
        raise HTTPException(422, "Unknown sort field.")
    col = getattr(res.model, name)
    return stmt.order_by((col.desc() if sort.startswith("-") else col.asc()).nulls_last(), res.model.id.desc())


@router.get("/{key}", tags=["records"])
def list_rows(request: Request, found=Depends(_res), q: str | None = None, sort: str | None = None,
              page: int = Query(1, ge=1), size: int = Query(25, ge=1, le=200)):
    res, ctx = found
    stmt = _filtered(res, ctx, request, q)
    total = ctx.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = ctx.db.scalars(_ordered(res, stmt, sort).offset((page - 1) * size).limit(size)).all()
    return {"total": total, "items": with_labels(ctx.db, rows)}


@router.get("/{key}/options", tags=["records"])
def options(found=Depends(_res), q: str | None = None, id: int | None = None):
    """Choices for a drop-down: id and readable name."""
    res, ctx = found
    M = res.model
    stmt = scoped(ctx, M)
    if id is not None:
        stmt = stmt.where(M.id == id)
    elif q:
        stmt = stmt.where(or_(*[getattr(M, f).icontains(q, autoescape=True) for f in M.__label__]))
    if id is None and M in (m.Student, m.Staff):
        stmt = stmt.where(M.status == "active")
    rows = ctx.db.scalars(stmt.order_by(getattr(M, M.__label__[0])).limit(50))
    return [{"id": r.id, "label": label(r)} for r in rows]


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


@router.get("/{key}/{row_id}", tags=["records"])
def read_row(row_id: int, found=Depends(_res)):
    res, ctx = found
    return with_labels(ctx.db, [ctx.get(res.model, row_id)])[0]


def _jsonable(v):
    return v if v is None or isinstance(v, (bool, int, float, str)) else str(v)


def save(ctx: Ctx, res: Resource, row, data: dict):
    """Apply `data`, run the resource's rules, and confirm the result is still inside the user's scope."""
    db, M, is_new = ctx.db, res.model, row.id is None
    if is_new and "school_id" in M.__table__.c:
        row.school_id = None if M is m.User and data.get("role") == "super_admin" else ctx.need_school()
    cols = {c.name: c for c in writable(M)}
    changed = {}
    for name, value in data.items():
        col = cols[name]
        if value is None and not col.nullable:
            raise HTTPException(422, f"{name.replace('_', ' ').capitalize()} is required.")
        if isinstance(col.type, DateTime) and value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=ctx.now_local.tzinfo)
        old = getattr(row, name)
        if old != value or is_new:
            changed[name] = old
            setattr(row, name, value)
        target = target_of(col)
        if target is not None and value is not None and name in changed:
            linked = db.get(target, value)
            if linked is None or getattr(linked, "school_id", row.school_id) != row.school_id:
                raise HTTPException(422, f"{name.removesuffix('_id').replace('_', ' ').capitalize()} was not found.")
    if is_new:
        for c in M.__table__.columns:  # rules below need the defaults before the insert happens
            if getattr(row, c.name) is None and c.default is not None and c.default.is_scalar:
                setattr(row, c.name, c.default.arg)
    for a, b in (("start_date", "end_date"), ("starts_at", "ends_at"), ("issued_on", "valid_until")):
        x, y = getattr(row, a, None), getattr(row, b, None)
        if x and y and y < x:
            raise HTTPException(422, "The end can't be before the start.")
    with db.no_autoflush:
        for rule in res.before:
            rule(ctx, row, changed)
    db.add(row)
    db.flush()
    if is_new and res.after_create:
        res.after_create(ctx, row)
        db.flush()
    stmt = scoped(ctx, M).where(M.id == row.id)
    if db.scalar(stmt.with_only_columns(M.id)) is None:
        db.rollback()
        raise HTTPException(403, "That record is outside the classes or people assigned to you.")
    ctx.log("create" if is_new else "edit", res.key, row.id,
            {k: [None if is_new else _jsonable(old), _jsonable(getattr(row, k))] for k, old in changed.items()})
    return row


@router.post("/{key}/{row_id}/{decision}", tags=["records"])
def decide(row_id: int, decision: Literal["approve", "reject"], found=Depends(_res)):
    res, ctx = found
    if res.approval is None:
        raise HTTPException(404, "This record doesn't need approval.")
    ctx.need(res.module, decision)
    row = ctx.get(res.model, row_id, lock=True)
    if row.status != res.approval.waiting:
        raise HTTPException(409, f"This record is already {row.status}.")
    if res.approval.check:
        res.approval.check(ctx, row, decision == "approve")
    row.status = res.approval.approved if decision == "approve" else "rejected"
    ctx.log(decision, res.key, row.id)
    ctx.db.commit()
    return with_labels(ctx.db, [row])[0]


@router.delete("/{key}/{row_id}", status_code=204, tags=["records"])
def delete_row(row_id: int, found=Depends(_res)):
    res, ctx = found
    if "d" not in res.write:
        raise HTTPException(405, "These records can't be deleted.")
    ctx.need(res.module, "delete")
    row = ctx.get(res.model, row_id, lock=True)
    if isinstance(row, m.User):
        if row.id == ctx.user.id:
            raise HTTPException(409, "You can't delete your own account.")
        next(iter(res.before))(ctx, row, {})
    if isinstance(row, (m.LeaveRequest, m.ExamPaper)) and row.status not in ("pending", "draft", "rejected"):
        raise HTTPException(409, f"This record is {row.status}, so it can't be deleted.")
    if isinstance(row, m.Loan) and row.returned_on is None:
        raise HTTPException(409, "Return the book before deleting this loan.")
    for rule in res.before_delete:
        rule(ctx, row, {})
    ctx.log("delete", res.key, row.id, {k: [_jsonable(v), None] for k, v in as_dict(row).items()})
    ctx.db.delete(row)
    ctx.db.commit()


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


def _add_writes(res: Resource):
    """Typed create and edit endpoints, so /docs shows the exact fields."""
    Create, Edit = CREATE[res.key], EDIT[res.key]
    # The guard needs the key as a constant because these paths are fixed.
    def guard(ctx: Ctx = Depends(get_ctx)):
        return _res(res.key, ctx)[1]

    if "c" in res.write:
        def create(body: Create, ctx: Ctx = Depends(guard)):  # type: ignore[valid-type]
            ctx.need(res.module, res.create_needs)
            row = save(ctx, res, res.model(), body.model_dump(exclude_unset=True))
            ctx.db.commit()
            return with_labels(ctx.db, [row])[0]
        router.add_api_route(f"/{res.key}", create, methods=["POST"], status_code=201, tags=[res.module],
                             name=f"Create in {res.title}")
    if "e" in res.write:
        def edit(row_id: int, body: Edit, ctx: Ctx = Depends(guard)):  # type: ignore[valid-type]
            ctx.need(res.module, "edit")
            row = save(ctx, res, ctx.get(res.model, row_id, lock=True), body.model_dump(exclude_unset=True))
            ctx.db.commit()
            return with_labels(ctx.db, [row])[0]
        router.add_api_route(f"/{res.key}/{{row_id}}", edit, methods=["PATCH"], tags=[res.module],
                             name=f"Edit {res.title}")


for _r in RESOURCES.values():
    _add_writes(_r)
