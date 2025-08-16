from pdfrw import PdfReader, PdfWriter, PageMerge
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import io

# Create a blank BSP form with fields
def make_bsp_form(output_path="bsp_form_blank.pdf"):
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfbase import acroform

    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter

    c.setFont("Helvetica", 14)
    c.drawString(200, 750, "Behavior Support Plan Form")

    c.setFont("Helvetica", 10)
    form = c.acroForm

    # Example text fields
    form.textfield(name="ClientName", tooltip="Client Name",
                   x=100, y=700, width=300, height=20,
                   borderStyle="underlined", forceBorder=True)
    form.textfield(name="DOB", tooltip="Date of Birth",
                   x=100, y=670, width=150, height=20,
                   borderStyle="underlined", forceBorder=True)
    form.textfield(name="ClinicianName", tooltip="Clinician Name",
                   x=100, y=640, width=300, height=20,
                   borderStyle="underlined", forceBorder=True)

    # Signature fields
    form.textfield(name="ClientGuardianSignature", tooltip="Client/Guardian Signature",
                   x=100, y=200, width=200, height=30,
                   borderStyle="solid", forceBorder=True)
    form.textfield(name="ClinicianSignature", tooltip="Clinician Signature",
                   x=350, y=200, width=200, height=30,
                   borderStyle="solid", forceBorder=True)

    c.save()


# Prefill form fields from a JSON dict
def prefill_bsp_from_json(input_pdf, data_dict, output_pdf, flatten=False):
    template_pdf = PdfReader(input_pdf)
    for page in template_pdf.pages:
        annotations = page.Annots
        if annotations:
            for annotation in annotations:
                key = annotation.T[1:-1]  # remove parentheses
                if key in data_dict:
                    annotation.V = f"({data_dict[key]})"
                    if flatten:
                        annotation.AP = None
    PdfWriter().write(output_pdf, template_pdf)


# Place a signature image into a field box
def place_signature_image(input_pdf, image_path, output_pdf, field_name, flatten=True):
    from PIL import Image

    template_pdf = PdfReader(input_pdf)
    for page in template_pdf.pages:
        annotations = page.Annots
        if annotations:
            for annotation in annotations:
                key = annotation.T[1:-1]
                if key == field_name:
                    rect = annotation.Rect
                    llx, lly, urx, ury = [float(x) for x in rect]
                    width = urx - llx
                    height = ury - lly

                    # Prepare overlay with ReportLab
                    packet = io.BytesIO()
                    c = canvas.Canvas(packet, pagesize=letter)

                    # Load image and preserve aspect ratio
                    img = Image.open(image_path)
                    iw, ih = img.size
                    aspect = iw / ih
                    if (width / height) > aspect:
                        new_height = height
                        new_width = height * aspect
                    else:
                        new_width = width
                        new_height = width / aspect

                    x = llx + (width - new_width) / 2
                    y = lly + (height - new_height) / 2
                    c.drawImage(image_path, x, y, new_width, new_height, mask='auto')
                    c.save()

                    packet.seek(0)
                    overlay_pdf = PdfReader(packet)
                    PageMerge(page).add(overlay_pdf.pages[0]).render()

                    if flatten:
                        annotation.update(
                            PdfReader(dict=annotation).to_pdfdict()
                        )
    PdfWriter().write(output_pdf, template_pdf)


# Add a default invisible digital signature field
def add_default_signature_fields(input_pdf, output_pdf):
    template_pdf = PdfReader(input_pdf)
    page = template_pdf.pages[0]

    sig_field = {
        '/FT': '/Sig',
        '/Type': '/Annot',
        '/Subtype': '/Widget',
        '/T': '(DigitalSignature)',
        '/F': 4,
        '/Rect': [100, 100, 300, 150]
    }

    if not hasattr(page, "Annots") or page.Annots is None:
        page.Annots = []
    page.Annots.append(sig_field)

    PdfWriter().write(output_pdf, template_pdf)


# Add a digital signature field at a custom location
def add_digital_signature_field(input_pdf, output_pdf, field_name, llx, lly, urx, ury, page_index=0):
    template_pdf = PdfReader(input_pdf)
    page = template_pdf.pages[page_index]

    sig_field = {
        '/FT': '/Sig',
        '/Type': '/Annot',
        '/Subtype': '/Widget',
        '/T': f'({field_name})',
        '/F': 4,
        '/Rect': [llx, lly, urx, ury]
    }

    if not hasattr(page, "Annots") or page.Annots is None:
        page.Annots = []
    page.Annots.append(sig_field)

    PdfWriter().write(output_pdf, template_pdf)


# --- Alias for Render import compatibility ---
add_default_digital_signature_fields = add_default_signature_fields
