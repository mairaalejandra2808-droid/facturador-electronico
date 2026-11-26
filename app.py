import streamlit as st
import hashlib
import qrcode
from fpdf import FPDF
from datetime import datetime
import zipfile
import io

st.set_page_config(page_title="Facturador Electrónico DIAN", page_icon="🧾", layout="centered")

st.title("🧾 Sistema de Facturación Electrónica")
st.markdown("Generador de Factura Electrónica de Venta (Estándar UBL 2.1 - Simulación DIAN)")

# --- TUS DATOS COMO EMISOR ---
st.sidebar.header("👤 Datos del Emisor (Tú)")
emisor_nombre = st.sidebar.text_input("Tu Nombre o Razón Social", "JUAN PÉREZ S.A.S.")
emisor_nit = st.sidebar.text_input("Tu NIT / Cédula", "1085123456-1")
emisor_direccion = st.sidebar.text_input("Dirección", "Calle 10 # 5-20, Ipiales, Nariño")
emisor_correo = st.sidebar.text_input("Correo Electrónico", "facturacion@juanperez.com")
prefijo = st.sidebar.text_input("Prefijo Autorizado", "SETP")
consecutivo = st.sidebar.number_input("Número de Factura", min_value=990000000, value=990000001)

# --- FORMULARIO DE LA FACTURA ---
st.subheader("1. Datos del Cliente")
col1, col2 = st.columns(2)
with col1:
    cliente_nombre = st.text_input("Nombre / Razón Social del Cliente", "Empresa Cliente Ltda.")
    cliente_nit = st.text_input("NIT o Cédula del Cliente", "900123456-7")
with col2:
    cliente_correo = st.text_input("Correo del Cliente", "contabilidad@cliente.com")
    cliente_ciudad = st.text_input("Ciudad", "Pasto, Nariño")

st.subheader("2. Detalle del Producto o Servicio")
col3, col4, col5 = st.columns([3, 1, 2])
with col3:
    descripcion = st.text_input("Descripción del ítem", "Desarrollo de Software a la medida")
with col4:
    cantidad = st.number_input("Cantidad", min_value=1, value=1)
with col5:
    precio_unitario = st.number_input("Valor Unitario ($ COP)", min_value=1000, value=1500000, step=50000)

aplica_iva = st.checkbox("Aplicar IVA (19%)", value=True)

subtotal = cantidad * precio_unitario
iva = subtotal * 0.19 if aplica_iva else 0
total = subtotal + iva

st.markdown("---")
st.write(f"**Subtotal:** ${subtotal:,.2f} COP | **IVA (19%):** ${iva:,.2f} COP | **TOTAL:** ${total:,.2f} COP")

if st.button("🚀 Generar Factura Electrónica", type="primary"):
    ahora = datetime.now()
    fecha_str = ahora.strftime("%Y-%m-%d")
    hora_str = ahora.strftime("%H:%M:%S-05:00")
    num_factura = f"{prefijo}{consecutivo}"

    # 1. CUFE REAL (SHA-384)
    cadena_cufe = f"{num_factura}{fecha_str}{hora_str}{subtotal:.2f}01{iva:.2f}040.00030.00{total:.2f}{emisor_nit}{cliente_nit}clave_tecnica_prueba_dian1"
    cufe = hashlib.sha384(cadena_cufe.encode('utf-8')).hexdigest()

    # 2. CÓDIGO QR
    datos_qr = f"NumFac: {num_factura}\nFecFac: {fecha_str}\nNitFac: {emisor_nit}\nDocAdq: {cliente_nit}\nValFac: {subtotal:.2f}\nValIva: {iva:.2f}\nValTotal: {total:.2f}\nCUFE: {cufe}"
    qr = qrcode.make(datos_qr)
    qr_buffer = io.BytesIO()
    qr.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    # 3. XML UBL 2.1
    xml_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
    <cbc:UBLVersionID>UBL 2.1</cbc:UBLVersionID>
    <cbc:ProfileID>DIAN 2.1: Factura Electrónica de Venta</cbc:ProfileID>
    <cbc:ID>{num_factura}</cbc:ID>
    <cbc:UUID schemeName="CUFE-SHA384">{cufe}</cbc:UUID>
    <cbc:IssueDate>{fecha_str}</cbc:IssueDate>
    <cbc:IssueTime>{hora_str}</cbc:IssueTime>
    <cac:AccountingSupplierParty>
        <cac:Party>
            <cac:PartyName><cbc:Name>{emisor_nombre}</cbc:Name></cac:PartyName>
            <cac:PartyTaxScheme><cbc:CompanyID>{emisor_nit}</cbc:CompanyID></cac:PartyTaxScheme>
        </cac:Party>
    </cac:AccountingSupplierParty>
    <cac:AccountingCustomerParty>
        <cac:Party>
            <cac:PartyName><cbc:Name>{cliente_nombre}</cbc:Name></cac:PartyName>
            <cac:PartyTaxScheme><cbc:CompanyID>{cliente_nit}</cbc:CompanyID></cac:PartyTaxScheme>
        </cac:Party>
    </cac:AccountingCustomerParty>
    <cac:LegalMonetaryTotal>
        <cbc:LineExtensionAmount currencyID="COP">{subtotal:.2f}</cbc:LineExtensionAmount>
        <cbc:TaxInclusiveAmount currencyID="COP">{total:.2f}</cbc:TaxInclusiveAmount>
        <cbc:PayableAmount currencyID="COP">{total:.2f}</cbc:PayableAmount>
    </cac:LegalMonetaryTotal>
    <cac:InvoiceLine>
        <cbc:ID>1</cbc:ID>
        <cbc:InvoicedQuantity>{cantidad}</cbc:InvoicedQuantity>
        <cbc:LineExtensionAmount currencyID="COP">{subtotal:.2f}</cbc:LineExtensionAmount>
        <cac:Item><cbc:Description>{descripcion}</cbc:Description></cac:Item>
    </cac:InvoiceLine>
</Invoice>"""

    # 4. PDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "FACTURA ELECTRONICA DE VENTA", ln=True, align="C")
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, f"No. {num_factura}", ln=True, align="C")
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, f"EMISOR: {emisor_nombre} | NIT: {emisor_nit}", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"Direccion: {emisor_direccion} | Correo: {emisor_correo}", ln=True)
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, f"CLIENTE: {cliente_nombre} | NIT/CC: {cliente_nit}", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"Ciudad: {cliente_ciudad} | Correo: {cliente_correo}", ln=True)
    pdf.cell(0, 6, f"Fecha y Hora de Expedicion: {fecha_str} {hora_str}", ln=True)
    pdf.ln(8)

    pdf.set_fill_color(230, 230, 230)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(90, 8, "Descripcion", border=1, fill=True)
    pdf.cell(25, 8, "Cant.", border=1, align="C", fill=True)
    pdf.cell(35, 8, "V. Unitario", border=1, align="R", fill=True)
    pdf.cell(40, 8, "Total", border=1, align="R", fill=True, ln=True)

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(90, 8, descripcion[:40], border=1)
    pdf.cell(25, 8, str(cantidad), border=1, align="C")
    pdf.cell(35, 8, f"${precio_unitario:,.0f}", border=1, align="R")
    pdf.cell(40, 8, f"${subtotal:,.0f}", border=1, align="R", ln=True)
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(150, 6, "Subtotal:", align="R")
    pdf.cell(40, 6, f"${subtotal:,.2f}", align="R", ln=True)
    pdf.cell(150, 6, "IVA (19%):", align="R")
    pdf.cell(40, 6, f"${iva:,.2f}", align="R", ln=True)
    pdf.cell(150, 8, "TOTAL A PAGAR:", align="R")
    pdf.cell(40, 8, f"${total:,.2f}", align="R", ln=True)
    pdf.ln(10)

    pdf.image(qr_buffer, x=10, y=pdf.get_y(), w=35)
    pdf.set_xy(50, pdf.get_y() + 5)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(0, 5, "CUFE (Codigo Unico de Factura Electronica):", ln=True)
    pdf.set_x(50)
    pdf.set_font("Helvetica", "", 7)
    pdf.multi_cell(140, 4, cufe)

    pdf_bytes = bytes(pdf.output())

    # 5. ZIP
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zf:
        zf.writestr(f"{num_factura}.pdf", pdf_bytes)
        zf.writestr(f"{num_factura}.xml", xml_content)
    zip_buffer.seek(0)

    st.success(f"✅ ¡Factura {num_factura} generada con éxito!")
    st.code(f"CUFE Generado: {cufe}", language="text")

    st.download_button(
        label="📥 Descargar Paquete Factura (PDF + XML)",
        data=zip_buffer,
        file_name=f"Factura_{num_factura}.zip",
        mime="application/zip"
    )
