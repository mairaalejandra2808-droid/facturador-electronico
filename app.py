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

# --- TUS DATOS COMO EMISOR (FIJOS) ---
st.sidebar.header("👤 Datos del Emisor (Tú)")
emisor_nombre = st.sidebar.text_input("Tu Nombre o Razón Social", "Maira Alejandra S.A.S.")
emisor_nit = st.sidebar.text_input("Tu NIT / Cédula", "108904642-1")
emisor_direccion = st.sidebar.text_input("Dirección", "Calle 24 # 7-38 Barrio San Fernando, Nariño")
emisor_correo = st.sidebar.text_input("Correo Electrónico", "maira.alejandra2808@gmail.com")
prefijo = st.sidebar.text_input("Prefijo Autorizado", "MA-001")
consecutivo = st.sidebar.number_input("Número de Factura", min_value=990000000, value=990000001)

# --- FORMULARIO DE LA FACTURA (EN BLANCO) ---
st.subheader("1. Datos del Cliente")
col1, col2 = st.columns(2)
with col1:
    cliente_nombre = st.text_input("Nombre / Razón Social del Cliente", "")
    cliente_nit = st.text_input("NIT o Cédula del Cliente", "")
with col2:
    cliente_correo = st.text_input("Correo del Cliente", "")
    cliente_ciudad = st.text_input("Ciudad", "")

st.subheader("2. Detalle del Producto o Servicio")
col_desc, col_cant, col_val = st.columns([3, 1, 1.5])
with col_desc:
    descripcion = st.text_input("Descripción del Ítem", "")
with col_cant:
    cantidad = st.number_input("Cantidad", min_value=1, value=1)
with col_val:
    valor_unitario = st.number_input("Valor Unitario ($ COP)", min_value=0, value=0, step=1000)

aplica_iva = st.checkbox("Aplicar IVA (19%)", value=True)

# --- CÁLCULOS ---
subtotal = cantidad * valor_unitario
iva = subtotal * 0.19 if aplica_iva else 0.0
total = subtotal + iva

st.markdown("---")
st.write(f"**Subtotal:** ${subtotal:,.0f} COP")
st.write(f"**IVA (19%):** ${iva:,.0f} COP")
st.subheader(f"Total a Pagar: ${total:,.0f} COP")

# --- GENERACIÓN DE FACTURA (PDF + XML + QR) ---
if st.button("Generar Factura Electrónica", type="primary"):
    if not cliente_nombre or not cliente_nit or not descripcion or valor_unitario <= 0:
        st.warning("Por favor completa los datos del cliente, la descripción y un valor mayor a 0.")
    else:
        fecha_actual = datetime.now().strftime("%Y-%m-%d")
        hora_actual = datetime.now().strftime("%H:%M:%S-05:00")
        numero_factura = f"{prefijo}{consecutivo}"

        # Generar CUFE simulado
        cadena_cufe = f"{numero_factura}{fecha_actual}{hora_actual}{subtotal:.2f}01{iva:.2f}{total:.2f}{emisor_nit}{cliente_nit}clave_tecnica"
        cufe = hashlib.sha384(cadena_cufe.encode("utf-8")).hexdigest()

        # Generar código QR
        datos_qr = f"NumFac: {numero_factura}\nFecFac: {fecha_actual}\nNitFac: {emisor_nit}\nDocAdq: {cliente_nit}\nValFac: {subtotal:.2f}\nValIva: {iva:.2f}\nValTotal: {total:.2f}\nCUFE: {cufe}"
        qr_img = qrcode.make(datos_qr)
        qr_path = "/tmp/qr_factura.png"
        qr_img.save(qr_path)

        # Crear PDF
        def limpiar_texto(texto):
            return str(texto).encode("latin-1", "replace").decode("latin-1")

        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", "B", 16)
        pdf.cell(0, 10, limpiar_texto("FACTURA ELECTRÓNICA DE VENTA"), ln=True, align="C")
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 6, limpiar_texto(f"Número: {numero_factura} | Fecha: {fecha_actual}"), ln=True, align="C")
        pdf.ln(8)

        pdf.set_font("Arial", "B", 11)
        pdf.cell(0, 7, limpiar_texto("DATOS DEL EMISOR"), ln=True)
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 6, limpiar_texto(f"Razón Social: {emisor_nombre}"), ln=True)
        pdf.cell(0, 6, limpiar_texto(f"NIT / Cédula: {emisor_nit}"), ln=True)
        pdf.cell(0, 6, limpiar_texto(f"Dirección: {emisor_direccion}"), ln=True)
        pdf.cell(0, 6, limpiar_texto(f"Correo: {emisor_correo}"), ln=True)
        pdf.ln(5)

        pdf.set_font("Arial", "B", 11)
        pdf.cell(0, 7, limpiar_texto("DATOS DEL CLIENTE"), ln=True)
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 6, limpiar_texto(f"Cliente: {cliente_nombre}"), ln=True)
        pdf.cell(0, 6, limpiar_texto(f"NIT / Cédula: {cliente_nit}"), ln=True)
        pdf.cell(0, 6, limpiar_texto(f"Ciudad: {cliente_ciudad} | Correo: {cliente_correo}"), ln=True)
        pdf.ln(8)

        pdf.set_font("Arial", "B", 10)
        pdf.cell(100, 8, limpiar_texto("Descripción"), border=1)
        pdf.cell(25, 8, limpiar_texto("Cant."), border=1, align="C")
        pdf.cell(32, 8, limpiar_texto("V. Unitario"), border=1, align="R")
        pdf.cell(33, 8, limpiar_texto("Total"), border=1, align="R")
        pdf.ln()

        pdf.set_font("Arial", "", 10)
        pdf.cell(100, 8, limpiar_texto(descripcion[:45]), border=1)
        pdf.cell(25, 8, str(cantidad), border=1, align="C")
        pdf.cell(32, 8, f"${valor_unitario:,.0f}", border=1, align="R")
        pdf.cell(33, 8, f"${subtotal:,.0f}", border=1, align="R")
        pdf.ln(10)

        pdf.set_font("Arial", "B", 10)
        pdf.cell(157, 7, "Subtotal:", align="R")
        pdf.cell(33, 7, f"${subtotal:,.0f}", align="R", ln=True)
        pdf.cell(157, 7, "IVA (19%):", align="R")
        pdf.cell(33, 7, f"${iva:,.0f}", align="R", ln=True)
        pdf.cell(157, 8, "TOTAL A PAGAR:", align="R")
        pdf.cell(33, 8, f"${total:,.0f}", align="R", ln=True)
        pdf.ln(8)

        pdf.set_font("Arial", "B", 9)
        pdf.cell(0, 6, "CUFE:", ln=True)
        pdf.set_font("Arial", "", 8)
        pdf.multi_cell(140, 5, cufe)
        pdf.image(qr_path, x=160, y=pdf.get_y() - 20, w=35)

        pdf_bytes = pdf.output(dest="S").encode("latin-1")

        # Crear XML UBL 2.1 simulado
        xml_contenido = f"""<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2">
    <cbc:UBLVersionID xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">UBL 2.1</cbc:UBLVersionID>
    <cbc:ID xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">{numero_factura}</cbc:ID>
    <cbc:UUID xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">{cufe}</cbc:UUID>
    <cbc:IssueDate xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">{fecha_actual}</cbc:IssueDate>
    <cac:AccountingSupplierParty xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2">
        <cbc:RegistrationName xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">{emisor_nombre}</cbc:RegistrationName>
        <cbc:CompanyID xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">{emisor_nit}</cbc:CompanyID>
    </cac:AccountingSupplierParty>
    <cac:AccountingCustomerParty xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2">
        <cbc:RegistrationName xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">{cliente_nombre}</cbc:RegistrationName>
        <cbc:CompanyID xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">{cliente_nit}</cbc:CompanyID>
    </cac:AccountingCustomerParty>
    <cac:LegalMonetaryTotal xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2">
        <cbc:LineExtensionAmount xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">{subtotal:.2f}</cbc:LineExtensionAmount>
        <cbc:TaxInclusiveAmount xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">{total:.2f}</cbc:TaxInclusiveAmount>
        <cbc:PayableAmount xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">{total:.2f}</cbc:PayableAmount>
    </cac:LegalMonetaryTotal>
</Invoice>"""

        # Empaquetar PDF y XML en ZIP
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f"Factura_{numero_factura}.pdf", pdf_bytes)
            zf.writestr(f"Factura_{numero_factura}.xml", xml_contenido.encode("utf-8"))

        st.success(f"Factura {numero_factura} generada correctamente.")
        st.download_button(
            label="📥 Descargar Factura (PDF + XML en ZIP)",
            data=zip_buffer.getvalue(),
            file_name=f"Factura_{numero_factura}.zip",
            mime="application/zip"
        )



    
   

  
   
