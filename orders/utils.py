from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from PIL import Image
from tempfile import NamedTemporaryFile
import os


def generar_pdf_pedido(pedido_data: dict, items_data: list, logo_path: str = None) -> BytesIO:
    """Genera un PDF de comprobante de pedido. Devuelve un BytesIO."""
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    y = height - 50

    # Logo
    if logo_path and os.path.exists(logo_path):
        try:
            with Image.open(logo_path) as im:
                if im.mode in ('RGBA', 'LA'):
                    bg = Image.new('RGB', im.size, (255, 255, 255))
                    bg.paste(im, mask=im.split()[3])
                    tmp = NamedTemporaryFile(delete=False, suffix='.jpg')
                    tmp.close()
                    bg.save(tmp.name, format='JPEG')
                    logo_to_use = tmp.name
                else:
                    logo_to_use = logo_path

                logo_w, logo_h = 150, 60
                pdf.drawImage(
                    logo_to_use,
                    width - logo_w - 40, y - logo_h + 10,
                    width=logo_w, height=logo_h,
                    preserveAspectRatio=True, mask='auto'
                )
                if logo_to_use != logo_path:
                    os.unlink(logo_to_use)
        except Exception:
            pass

    # Encabezado
    pdf.setFont('Helvetica-Bold', 14)
    pdf.drawString(40, y, f"Comprobante de Pedido: {pedido_data['codigo_pedido']}")
    y -= 25

    pdf.setFont('Helvetica', 11)
    for campo, etiqueta in [
        ('fecha', 'Fecha'),
        ('estado', 'Estado'),
        ('metodo_retiro', 'Retiro'),
        ('metodo_pago', 'Pago'),
    ]:
        pdf.drawString(40, y, f"{etiqueta}: {pedido_data.get(campo, '—')}")
        y -= 18
    y -= 12

    # Tabla de productos
    pdf.setFont('Helvetica-Bold', 11)
    for x, texto in [(40, 'Producto'), (280, 'Cant.'), (340, 'Precio unit.'), (450, 'Subtotal')]:
        pdf.drawString(x, y, texto)
    y -= 14
    pdf.line(40, y, 560, y)
    y -= 14

    pdf.setFont('Helvetica', 10)
    for item in items_data:
        if y < 80:
            pdf.showPage()
            y = height - 50
        pdf.drawString(40, y, str(item['producto'])[:35])
        pdf.drawString(285, y, str(item['cantidad']))
        pdf.drawString(340, y, f"${item['precio_unitario']:,}")
        pdf.drawString(450, y, f"${item['subtotal']:,}")
        y -= 18

    y -= 14
    pdf.setFont('Helvetica-Bold', 12)
    pdf.drawString(40, y, f"Total: ${pedido_data['total']:,}")

    pdf.showPage()
    pdf.save()
    buffer.seek(0)
    return buffer
