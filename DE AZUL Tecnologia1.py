import streamlit as st
import pandas as pd
import urllib.parse
from datetime import datetime
import os

# Configuración de la página
st.set_page_config(page_title="Control de Ventas", layout="centered", page_icon="💰")
st.title("🚀 Sistema de Ventas y Cobranza")

ARCHIVO = "ventas_db.csv"

# --- FUNCIONES DE DATOS ---
def cargar_datos():
    if os.path.exists(ARCHIVO):
        df = pd.read_csv(ARCHIVO)
        # Asegurar tipos de datos numéricos
        df[["Total", "Abonado", "Saldo"]] = df[["Total", "Abonado", "Saldo"]].apply(pd.to_numeric)
        return df
    return pd.DataFrame(columns=["Fecha", "Cliente", "Telefono", "Producto", "Total", "Abonado", "Saldo", "Esquema"])

df = cargar_datos()

# --- MENÚ LATERAL ---
menu = st.sidebar.selectbox("Seleccione una opción", 
    ["Nueva Venta", "Registrar Abono", "Ver Inventario/Saldos", "Eliminar Registro"])

# --- OPCIÓN 1: NUEVA VENTA ---
if menu == "Nueva Venta":
    st.subheader("📝 Registrar Nueva Venta")
    with st.form("form_venta", clear_on_submit=True):
        cliente = st.text_input("Nombre del Cliente")
        tel = st.text_input("WhatsApp (ej: 521...)")
        prod = st.text_input("Producto")
        total = st.number_input("Precio Total", min_value=0.0)
        pago = st.number_input("Anticipo", min_value=0.0)
        esquema = st.selectbox("Plan de pagos", ["Exhibición", "Semanal", "Quincenal", "Mensual"])
        btn_guardar = st.form_submit_button("Guardar Venta")
        
    if btn_guardar:
        saldo = total - pago
        nueva_fila = pd.DataFrame([[datetime.now().strftime("%d/%m/%Y"), cliente, tel, prod, total, pago, saldo, esquema]], 
                                  columns=df.columns)
        df = pd.concat([df, nueva_fila], ignore_index=True)
        df.to_csv(ARCHIVO, index=False)
        
        msg = f"*🧾 COMPROBANTE DE VENTA*\n*Cliente:* {cliente}\n*Producto:* {prod}\n*Total:* ${total}\n*Abono inicial:* ${pago}\n*Saldo pendiente:* ${saldo}"
        url = f"https://wa.me/{tel}?text={urllib.parse.quote(msg)}"
        st.success(f"Venta guardada. Saldo: ${saldo}")
        st.link_button("Enviar Comprobante 📲", url)

# --- OPCIÓN 2: REGISTRAR ABONO (CON WHATSAPP) ---
elif menu == "Registrar Abono":
    st.subheader("💵 Registrar Abono")
    clientes_deuda = df[df['Saldo'] > 0]
    
    if not clientes_deuda.empty:
        opciones = clientes_deuda.apply(lambda x: f"{x['Cliente']} - {x['Producto']} (Saldo: ${x['Saldo']})", axis=1).tolist()
        seleccion = st.selectbox("Seleccione la cuenta a abonar", opciones)
        idx_original = clientes_deuda.index[opciones.index(seleccion)]
        
        monto_abono = st.number_input("Monto del Abono", min_value=0.0, max_value=float(df.at[idx_original, 'Saldo']))
        
        if st.button("Aplicar Abono y Notificar"):
            # Actualizar datos
            df.at[idx_original, 'Abonado'] += monto_abono
            df.at[idx_original, 'Saldo'] -= monto_abono
            df.to_csv(ARCHIVO, index=False)
            
            # Datos para el mensaje
            cliente_nom = df.at[idx_original, 'Cliente']
            tel_cliente = df.at[idx_original, 'Telefono']
            nuevo_saldo = df.at[idx_original, 'Saldo']
            
            # Generar link de WhatsApp para el ABONO
            msg_abono = f"*💰 RECIBO DE ABONO*\n\nHola *{cliente_nom}*, hemos registrado tu abono de *${monto_abono}*.\n\n*Saldo anterior:* ${nuevo_saldo + monto_abono}\n*Nuevo saldo:* ${nuevo_saldo}\n\n¡Gracias por tu pago! 🙏"
            url_abono = f"https://wa.me/{tel_cliente}?text={urllib.parse.quote(msg_abono)}"
            
            st.success("Abono registrado correctamente.")
            st.link_button("Enviar Recibo de Abono 📲", url_abono)
    else:
        st.info("No hay saldos pendientes.")

# --- OPCIÓN 3: VER DATOS ---
elif menu == "Ver Inventario/Saldos":
    st.subheader("📊 Resumen General")
    st.dataframe(df, use_container_width=True)

# --- OPCIÓN 4: ELIMINAR REGISTRO ---
elif menu == "Eliminar Registro":
    st.subheader("🗑️ Eliminar Venta o Registro")
    st.warning("Atención: Esta acción no se puede deshacer.")
    
    if not df.empty:
        # Creamos una lista de opciones para identificar qué borrar
        opciones_borrar = df.apply(lambda x: f"{x['Fecha']} | {x['Cliente']} - {x['Producto']}", axis=1).tolist()
        seleccion_borrar = st.selectbox("Seleccione el registro que desea eliminar", opciones_borrar)
        idx_borrar = opciones_borrar.index(seleccion_borrar)
        
        if st.button("Confirmar Eliminación Permanente"):
            df = df.drop(df.index[idx_borrar])
            df.to_csv(ARCHIVO, index=False)
            st.success("Registro eliminado con éxito.")
            st.rerun() # Recarga la página para actualizar la tabla
    else:
        st.info("No hay registros para eliminar.")