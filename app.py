from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uuid, os

from bsp_form_creator import (
    make_bsp_form,
    prefill_bsp_from_json,
    place_signature_image,
    add_default_digital_signature_fields,
    add_digital_signature_field,
)

APP_ROOT = os.path.dirname(__file__)
OUT_DIR = os.path.join(APP_ROOT, "out")
os.makedirs(OUT_DIR, exist_ok=True)

app = FastAPI(title="BSP PDF Service")
app.mount("/files", StaticFiles(directory=OUT_DIR), name="files")

def file_url(req: Request, relpath: str) -> str:
    return str(req.base_url).rstrip("/") + "/files/" + os.path.basename(relpath)

class PrefillBody(BaseModel):
    data: dict
    flatten: bool = True

class DsigAddBody(BaseModel):
    page_index: int
    field_name: str
    llx: float
    lly: float
    urx: float
    ury: float

@app.post("/form/create")
def create_form(req: Request):
    out_pdf = os.path.join(OUT_DIR, f"{uuid.uuid4()}.pdf")
    make_bsp_form(out_pdf)
    return {"file_url": file_url(req, out_pdf)}

@app.post("/form/prefill")
def prefill_form(req: Request, body: PrefillBody):
    base = os.path.join(OUT_DIR, f"{uuid.uuid4()}")
    template = f"{base}_blank.pdf"
    out_pdf = f"{base}_prefilled.pdf"
    make_bsp_form(template)
    prefill_bsp_from_json(template, body.data, out_pdf, flatten=body.flatten)
    return {"file_url": file_url(req, out_pdf)}

@app.post("/signature/image")
async def signature_image(
    req: Request,
    field_name: str = Form(...),
    flatten: bool = Form(True),
    file: UploadFile = File(...),
):
    base = os.path.join(OUT_DIR, f"{uuid.uuid4()}")
    template = f"{base}_blank.pdf"
    img_path = f"{base}_{file.filename}"
    out_pdf = f"{base}_signed_img.pdf"

    make_bsp_form(template)
    with open(img_path, "wb") as f:
        f.write(await file.read())

    place_signature_image(template, img_path, out_pdf, field_name, flatten=flatten)
    return {"file_url": file_url(req, out_pdf)}

@app.post("/signature/dsig-defaults")
def signature_dsig_defaults(req: Request):
    base = os.path.join(OUT_DIR, f"{uuid.uuid4()}")
    template = f"{base}_blank.pdf"
    out_pdf = f"{base}_dsig.pdf"
    make_bsp_form(template)
    add_default_digital_signature_fields(template, out_pdf)
    return {"file_url": file_url(req, out_pdf)}

@app.post("/signature/dsig-add")
def signature_dsig_add(req: Request, body: DsigAddBody):
    base = os.path.join(OUT_DIR, f"{uuid.uuid4()}")
    template = f"{base}_blank.pdf"
    out_pdf = f"{base}_dsig_added.pdf"
    make_bsp_form(template)
    add_digital_signature_field(
        template, out_pdf, body.page_index, body.field_name,
        body.llx, body.lly, body.urx, body.ury
    )
    return {"file_url": file_url(req, out_pdf)}
from fastapi.responses import FileResponse

@app.get("/")
def root():
    return {"ok": True, "service": "BSP PDF Service"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/openapi.yaml")
def serve_openapi():
    path = os.path.join(APP_ROOT, "openapi.yaml")
    return FileResponse(path, media_type="text/yaml")


