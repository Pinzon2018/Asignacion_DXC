# import pandas as pd
# import tkinter as tk
# from tkinter import filedialog, messagebox
# import traceback
# from decimal import Decimal

# def procesar_archivo(ruta_entrada, ruta_salida):
#     try:
#         hojas_posibles = ["APORTES", "FIC", "MONETIZACION", "DIRECCION GENERAL"]
#         todas_hojas = pd.ExcelFile(ruta_entrada).sheet_names
#         hoja_a_leer = next((h for h in hojas_posibles if h in todas_hojas), None)

#         if hoja_a_leer is None:
#             raise ValueError("No se encontró ninguna hoja válida en el archivo.")

#         df = pd.read_excel(ruta_entrada, sheet_name=hoja_a_leer)
#         df.columns = df.columns.str.strip()

#         pse = df[df["Código Sistema de Pago"] == 0].copy()
#         trans = df[df["Código Sistema de Pago"] == 22].copy()
#         tarjetas = df[df["Código Sistema de Pago"] == 1].copy()
#         master = tarjetas[tarjetas["Entidad Financiera"].str.contains("MASTER", case=False, na=False)].copy()
#         visa = tarjetas[tarjetas["Entidad Financiera"].str.contains("VISA", case=False, na=False)].copy()
#         amex = tarjetas[tarjetas["Entidad Financiera"].str.contains("AMERICAN EXPRESS", case=False, na=False)].copy()
#         mon = df[df["Código Sistema de Pago"] == 100].copy()

#         con = pd.read_excel(ruta_entrada, sheet_name="CON")
#         con.columns = con.columns.str.strip()

#         def limpiar_columnas(df):
#             df.columns = df.columns.str.strip()
#             return df

#         for d in [pse, trans, master, visa, amex, mon, con]:
#             limpiar_columnas(d)

#         col_fecha = "Fecha pago"
#         col_valor = "Valor pago"
#         col_ciclo = "Ciclo bancario"
#         con_valor = "VALOR"
#         con_concepto = "CONCEPTO"

#         def limpiar_num(x):
#             if pd.isna(x):
#                 return 0
#             s = str(x).replace("$", "").replace(" ", "").replace(".", "").replace(",", "")
#             try:
#                 return int(Decimal(s))
#             except:
#                 return 0

#         for df_sec in [pse, trans, master, visa, amex, mon]:
#             df_sec[col_valor] = df_sec[col_valor].apply(limpiar_num)

#         con[con_valor] = con[con_valor].apply(limpiar_num)

#         # if hoja_a_leer.upper() == "MONETIZACION":
#         #     for df_sec in [pse, trans, master, visa, amex, mon]:
#         #         df_sec[col_valor] = df_sec[col_valor].apply(lambda x: int(str(x)[:-1]) if x != 0 else 0)

#         for df_sec in [pse, trans, master, visa, amex, mon]:
#             df_sec[col_fecha] = pd.to_datetime(df_sec[col_fecha], dayfirst=True, errors="coerce").dt.date

#         con["FECHA"] = pd.to_datetime(con["FECHA"], dayfirst=True, errors="coerce").dt.date

#         con_mon = con[con[con_concepto].isin(["RECAUDO VALIDACION EFECTIVO", "RECAUDO VALIDACION CHEQUE"])].copy()

#         mapa_unico_dxc = {}
#         for _, row in con_mon.iterrows():
#             valor = row[con_valor]
#             dxc = row["DXC"]
#             if valor not in mapa_unico_dxc:
#                 mapa_unico_dxc[valor] = []
#             mapa_unico_dxc[valor].append(dxc)

#         def obtener_dxc_unico(valor):
#             if valor not in mapa_unico_dxc:
#                 return "N/D"
#             if len(mapa_unico_dxc[valor]) == 0:
#                 return "N/D"
#             return mapa_unico_dxc[valor].pop(0)

#         mon["DXC"] = mon[col_valor].apply(lambda v: obtener_dxc_unico(v))

#         pse = pse[pse[col_ciclo].isin([0, 1, 2, 3, 4, 5])]
#         suma_pse = pse.groupby([col_fecha, col_ciclo])[col_valor].sum().reset_index()
#         suma_pse.rename(columns={col_valor: "TOTAL_SUMADO"}, inplace=True)

#         con_filtro_pse = con[con[con_concepto] == "PAGO VIRTUAL PSE"]
#         comparacion_pse = pd.merge(
#             suma_pse, con_filtro_pse[[con_valor, "DXC"]],
#             left_on="TOTAL_SUMADO", right_on=con_valor, how="left"
#         )

#         mapa_pse = comparacion_pse.set_index([col_fecha, col_ciclo])["DXC"].to_dict()
#         pse["DXC"] = pse.apply(lambda f: mapa_pse.get((f[col_fecha], f[col_ciclo]), "N/D"), axis=1)

#         suma_trans = trans.groupby(col_fecha)[col_valor].sum().reset_index()
#         suma_trans.rename(columns={col_valor: "TOTAL_FECHA"}, inplace=True)

#         con_filtro_trans = con[con[con_concepto] == "TRANSF BOTON"]
#         comparacion_trans = pd.merge(
#             suma_trans, con_filtro_trans[[con_valor, "DXC"]],
#             left_on="TOTAL_FECHA", right_on=con_valor, how="left"
#         )

#         mapa_trans = dict(zip(comparacion_trans[col_fecha], comparacion_trans["DXC"]))
#         trans["DXC"] = trans[col_fecha].map(mapa_trans).fillna("N/D")

#         def procesar_tarjeta(df_t, concepto):
#             suma = df_t.groupby(col_fecha)[col_valor].sum().reset_index()
#             suma.rename(columns={col_valor: "TOTAL_FECHA"}, inplace=True)

#             con_filtro = con[con[con_concepto] == concepto]
#             comparacion = pd.merge(
#                 suma, con_filtro[[con_valor, "DXC"]],
#                 left_on="TOTAL_FECHA", right_on=con_valor, how="left"
#             )

#             mapa = dict(zip(comparacion[col_fecha], comparacion["DXC"]))
#             df_t["DXC"] = df_t[col_fecha].map(mapa).fillna("N/D")
#             return df_t

#         master = procesar_tarjeta(master, "ABONO BRUTO MASTER")
#         visa = procesar_tarjeta(visa, "ABONO BRUTO VISA")
#         amex = procesar_tarjeta(amex, "ABONO BRUTO AMEX")

#         for df_sec in [pse, trans, master, visa, amex, mon]:
#             df_sec[col_fecha] = df_sec[col_fecha].apply(lambda x: x.strftime("%d/%m/%Y") if pd.notna(x) else "")

#         con["FECHA"] = con["FECHA"].apply(lambda x: x.strftime("%d/%m/%Y") if pd.notna(x) else "")

#         def agregar_origen(df, origen):
#             df_copy = df.copy()
#             df_copy["ORIGEN"] = origen
#             return df_copy

#         consolidado = pd.concat([
#             agregar_origen(pse, "PSE"),
#             agregar_origen(trans, "TRANS"),
#             agregar_origen(master, "MASTER"),
#             agregar_origen(visa, "VISA"),
#             agregar_origen(amex, "AMERICAN EXPRESS"),
#             agregar_origen(mon, "EFECTIVO")
#         ], ignore_index=True)

#         with pd.ExcelWriter(ruta_salida, engine="openpyxl") as writer:
#             pse.to_excel(writer, sheet_name="PSE", index=False)
#             trans.to_excel(writer, sheet_name="TRANS", index=False)
#             master.to_excel(writer, sheet_name="Master", index=False)
#             visa.to_excel(writer, sheet_name="Visa", index=False)
#             amex.to_excel(writer, sheet_name="AMERICAN EXPRESS", index=False)
#             mon.to_excel(writer, sheet_name="Efectivo", index=False)
#             con.to_excel(writer, sheet_name="CON", index=False)
#             consolidado.to_excel(writer, sheet_name="Consolidado", index=False)

#         return True

#     except Exception as e:
#         print(traceback.format_exc())
#         return False

# def seleccionar_archivo():
#     ruta_entrada = filedialog.askopenfilename(
#         title="Seleccionar archivo de entrada (.xlsx)",
#         filetypes=[("Archivos Excel", "*.xlsx")]
#     )

#     if ruta_entrada:
#         lbl_ruta.config(text=ruta_entrada)

#         ruta_salida = filedialog.asksaveasfilename(
#             title="Guardar archivo procesado como",
#             defaultextension=".xlsx",
#             filetypes=[("Archivos Excel", "*.xlsx")],
#             initialfile="monetizacion_generada.xlsx"
#         )

#         if ruta_salida:
#             ok = procesar_archivo(ruta_entrada, ruta_salida)
#             if ok:
#                 messagebox.showinfo("Éxito", f"Archivo procesado correctamente.\nGuardado en:\n{ruta_salida}")
#             else:
#                 messagebox.showerror("Error", "Ocurrió un error al procesar el archivo.")


# ventana = tk.Tk()
# ventana.title("Sistema Local de Monetización")
# ventana.geometry("520x200")

# btn_seleccionar = tk.Button(ventana, text="Seleccionar archivo .xlsx", command=seleccionar_archivo, width=30)
# btn_seleccionar.pack(pady=20)

# lbl_ruta = tk.Label(ventana, text="Ningún archivo seleccionado", wraplength=500)
# lbl_ruta.pack(pady=5)

# ventana.mainloop()


import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox
import traceback
from decimal import Decimal


def procesar_archivo(ruta_entrada, ruta_salida):
    try:
        hojas_posibles = ["APORTES", "FIC", "MONETIZACION", "DIRECCION GENERAL"]
        todas_hojas = pd.ExcelFile(ruta_entrada).sheet_names
        hoja_a_leer = next((h for h in hojas_posibles if h in todas_hojas), None)

        if hoja_a_leer is None:
            raise ValueError("No se encontró ninguna hoja válida en el archivo.")

        if "CON" not in todas_hojas:
            raise ValueError("El archivo no contiene la hoja 'CON'.")

        df = pd.read_excel(ruta_entrada, sheet_name=hoja_a_leer)
        df.columns = df.columns.str.strip()

        pse = df[df["Código Sistema de Pago"] == 0].copy()
        trans = df[df["Código Sistema de Pago"] == 22].copy()
        tarjetas = df[df["Código Sistema de Pago"] == 1].copy()
        master = tarjetas[tarjetas["Entidad Financiera"].str.contains("MASTER", case=False, na=False)].copy()
        visa = tarjetas[tarjetas["Entidad Financiera"].str.contains("VISA", case=False, na=False)].copy()
        amex = tarjetas[tarjetas["Entidad Financiera"].str.contains("AMERICAN EXPRESS", case=False, na=False)].copy()
        mon = df[df["Código Sistema de Pago"] == 100].copy()

        con = pd.read_excel(ruta_entrada, sheet_name="CON")
        con.columns = con.columns.str.strip()

        col_fecha = "Fecha pago"
        col_valor = "Valor pago"
        col_ciclo = "Ciclo bancario"
        con_valor = "VALOR"
        con_concepto = "CONCEPTO"

        columnas_obligatorias = [
            col_fecha, col_valor, "Código Sistema de Pago"
        ]
        for col in columnas_obligatorias:
            if col not in df.columns:
                raise ValueError(f"Falta la columna obligatoria: {col}")

        def limpiar_num(x):
            if pd.isna(x):
                return 0
            s = str(x).replace("$", "").replace(" ", "").replace(".", "").replace(",", "")
            try:
                return int(Decimal(s))
            except:
                return 0

        for df_sec in [pse, trans, master, visa, amex, mon]:
            df_sec[col_valor] = df_sec[col_valor].apply(limpiar_num)

        con[con_valor] = con[con_valor].apply(limpiar_num)

        for df_sec in [pse, trans, master, visa, amex, mon]:
            df_sec[col_fecha] = pd.to_datetime(df_sec[col_fecha], dayfirst=True, errors="coerce").dt.date

        con["FECHA"] = pd.to_datetime(con["FECHA"], dayfirst=True, errors="coerce").dt.date

        con_mon = con[con[con_concepto].isin(
            ["RECAUDO VALIDACION EFECTIVO", "RECAUDO VALIDACION CHEQUE"]
        )].copy()

        mapa_unico_dxc = {}
        for _, row in con_mon.iterrows():
            mapa_unico_dxc.setdefault(row[con_valor], []).append(row["DXC"])

        def obtener_dxc_unico(valor):
            if valor not in mapa_unico_dxc or not mapa_unico_dxc[valor]:
                return "N/D"
            return mapa_unico_dxc[valor].pop(0)

        mon["DXC"] = mon[col_valor].apply(obtener_dxc_unico)

        pse = pse[pse[col_ciclo].isin([0, 1, 2, 3, 4, 5])]
        suma_pse = pse.groupby([col_fecha, col_ciclo])[col_valor].sum().reset_index()
        suma_pse.rename(columns={col_valor: "TOTAL_SUMADO"}, inplace=True)

        con_filtro_pse = con[con[con_concepto] == "PAGO VIRTUAL PSE"]
        comparacion_pse = pd.merge(
            suma_pse, con_filtro_pse[[con_valor, "DXC"]],
            left_on="TOTAL_SUMADO", right_on=con_valor, how="left"
        )

        mapa_pse = comparacion_pse.set_index([col_fecha, col_ciclo])["DXC"].to_dict()
        pse["DXC"] = pse.apply(
            lambda f: mapa_pse.get((f[col_fecha], f[col_ciclo]), "N/D"),
            axis=1
        )

        suma_trans = trans.groupby(col_fecha)[col_valor].sum().reset_index()
        suma_trans.rename(columns={col_valor: "TOTAL_FECHA"}, inplace=True)

        con_filtro_trans = con[con[con_concepto] == "TRANSF BOTON"]
        comparacion_trans = pd.merge(
            suma_trans, con_filtro_trans[[con_valor, "DXC"]],
            left_on="TOTAL_FECHA", right_on=con_valor, how="left"
        )

        mapa_trans = dict(zip(comparacion_trans[col_fecha], comparacion_trans["DXC"]))
        trans["DXC"] = trans[col_fecha].map(mapa_trans).fillna("N/D")

        def procesar_tarjeta(df_t, concepto):
            suma = df_t.groupby(col_fecha)[col_valor].sum().reset_index()
            suma.rename(columns={col_valor: "TOTAL_FECHA"}, inplace=True)
            con_filtro = con[con[con_concepto] == concepto]
            comparacion = pd.merge(
                suma, con_filtro[[con_valor, "DXC"]],
                left_on="TOTAL_FECHA", right_on=con_valor, how="left"
            )
            mapa = dict(zip(comparacion[col_fecha], comparacion["DXC"]))
            df_t["DXC"] = df_t[col_fecha].map(mapa).fillna("N/D")
            return df_t

        master = procesar_tarjeta(master, "ABONO BRUTO MASTER")
        visa = procesar_tarjeta(visa, "ABONO BRUTO VISA")
        amex = procesar_tarjeta(amex, "ABONO BRUTO AMEX")

        for df_sec in [pse, trans, master, visa, amex, mon]:
            df_sec[col_fecha] = df_sec[col_fecha].apply(
                lambda x: x.strftime("%d/%m/%Y") if pd.notna(x) else ""
            )

        con["FECHA"] = con["FECHA"].apply(
            lambda x: x.strftime("%d/%m/%Y") if pd.notna(x) else ""
        )

        def agregar_origen(df, origen):
            df2 = df.copy()
            df2["ORIGEN"] = origen
            return df2

        consolidado = pd.concat([
            agregar_origen(pse, "PSE"),
            agregar_origen(trans, "TRANS"),
            agregar_origen(master, "MASTER"),
            agregar_origen(visa, "VISA"),
            agregar_origen(amex, "AMERICAN EXPRESS"),
            agregar_origen(mon, "EFECTIVO")
        ], ignore_index=True)

        with pd.ExcelWriter(ruta_salida, engine="openpyxl") as writer:
            pse.to_excel(writer, sheet_name="PSE", index=False)
            trans.to_excel(writer, sheet_name="TRANS", index=False)
            master.to_excel(writer, sheet_name="Master", index=False)
            visa.to_excel(writer, sheet_name="Visa", index=False)
            amex.to_excel(writer, sheet_name="AMERICAN EXPRESS", index=False)
            mon.to_excel(writer, sheet_name="Efectivo", index=False)
            con.to_excel(writer, sheet_name="CON", index=False)
            consolidado.to_excel(writer, sheet_name="Consolidado", index=False)

        return True

    except Exception as e:
        detalle = traceback.format_exc()
        messagebox.showerror(
            "Error al procesar el archivo",
            f"Se produjo el siguiente error:\n\n{str(e)}"
        )
        print(detalle)
        return False


def seleccionar_archivo():
    ruta_entrada = filedialog.askopenfilename(
        title="Seleccionar archivo de entrada (.xlsx)",
        filetypes=[("Archivos Excel", "*.xlsx")]
    )

    if ruta_entrada:
        lbl_ruta.config(text=ruta_entrada)

        ruta_salida = filedialog.asksaveasfilename(
            title="Guardar archivo procesado como",
            defaultextension=".xlsx",
            filetypes=[("Archivos Excel", "*.xlsx")],
            initialfile="monetizacion_generada.xlsx"
        )

        if ruta_salida:
            ok = procesar_archivo(ruta_entrada, ruta_salida)
            if ok:
                messagebox.showinfo(
                    "Éxito",
                    f"Archivo procesado correctamente.\n\nGuardado en:\n{ruta_salida}"
                )


ventana = tk.Tk()
ventana.title("Sistema Local de Monetización")
ventana.geometry("520x200")

btn_seleccionar = tk.Button(
    ventana,
    text="Seleccionar archivo .xlsx",
    command=seleccionar_archivo,
    width=30
)
btn_seleccionar.pack(pady=20)

lbl_ruta = tk.Label(
    ventana,
    text="Ningún archivo seleccionado",
    wraplength=500
)
lbl_ruta.pack(pady=5)

ventana.mainloop()

