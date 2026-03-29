from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import ScanRecord
from app.schemas import DiffScanRequest, DiffScanResponse, Finding, ScanRecordOut
from app.scanner import diff_hash, scan_diff_text

router = APIRouter(prefix="/api/v1", tags=["scan"])


@router.post("/diff/scan", response_model=DiffScanResponse)
async def scan_diff(
    body: DiffScanRequest,
    db: AsyncSession = Depends(get_db),
) -> DiffScanResponse:
    findings_raw = scan_diff_text(body.diff)
    findings = [Finding(**f) for f in findings_raw]
    passed = len(findings) == 0

    should_persist = settings.persist_scans if body.persist is None else body.persist
    scan_id: int | None = None

    if should_persist:
        h = diff_hash(body.diff)
        preview = body.diff[:8000] if len(body.diff) > 8000 else body.diff
        record = ScanRecord(
            diff_hash=h,
            passed=passed,
            findings=[f.model_dump() for f in findings],
            repository_hint=body.repository_id,
            commit_hint=body.commit_sha,
            raw_diff_preview=preview,
        )
        db.add(record)
        await db.flush()
        scan_id = record.id

    return DiffScanResponse(passed=passed, findings=findings, scan_id=scan_id)


@router.get("/scans", response_model=list[ScanRecordOut])
async def list_scans(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[ScanRecordOut]:
    if limit > 200:
        limit = 200
    if offset < 0:
        offset = 0
    result = await db.execute(
        select(ScanRecord)
        .order_by(ScanRecord.id.desc())
        .offset(offset)
        .limit(limit)
    )
    rows = result.scalars().all()
    return [ScanRecordOut.model_validate(r) for r in rows]


@router.get("/scans/{scan_id}", response_model=ScanRecordOut)
async def get_scan(
    scan_id: int,
    db: AsyncSession = Depends(get_db),
) -> ScanRecordOut:
    result = await db.execute(select(ScanRecord).where(ScanRecord.id == scan_id))
    row = result.scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Scan not found")
    return ScanRecordOut.model_validate(row)
