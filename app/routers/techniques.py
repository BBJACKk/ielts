from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, Response

from app.services.technique_service import (
    get_technique_pdf,
    list_technique_pdfs,
    render_technique_page,
)

router = APIRouter(prefix="/techniques", tags=["Techniques"])


@router.get("/sources")
def technique_sources():
    return {"sources": list_technique_pdfs()}


@router.get("/pdfs/{source_id}")
def technique_pdf(source_id: str):
    pdf = get_technique_pdf(source_id)
    if pdf is None:
        raise HTTPException(status_code=404, detail="Technique PDF not found.")
    path, download_name = pdf
    return FileResponse(
        path,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{download_name}"'},
    )


@router.get("/pdfs/{source_id}/pages/{page_no}")
def technique_pdf_page(source_id: str, page_no: int):
    image = render_technique_page(source_id, page_no)
    if image is None:
        raise HTTPException(status_code=404, detail="Technique PDF page not found.")
    return Response(
        content=image,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=3600"},
    )
