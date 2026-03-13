import customtkinter as ctk
import sqlite3
import pandas as pd
from datetime import datetime
from tkinter import messagebox

# Configuración visual para Windows 11
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class AppAsistenciaFabrica(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Control de Asistencia y Reportes - Fábrica")
        self.geometry("550x700")
        self.setup_db()

        # --- Interfaz Gráfica ---
        self.label_titulo = ctk.CTkLabel(self, text="SISTEMA DE ASISTENCIA", font=("Segoe UI", 26, "bold"))
        self.label_titulo.pack(pady=20)

        self.entry_cedula = ctk.CTkEntry(self, placeholder_text="Cédula del Trabajador", width=350, height=45)
        self.entry_cedula.pack(pady=10)

        # Botones Principales
        self.btn_ingreso = ctk.CTkButton(self, text="REGISTRAR INGRESO", fg_color="#27AE60", hover_color="#1E8449", 
                                        command=self.marcar_ingreso, height=50, font=("Segoe UI", 14, "bold"))
        self.btn_ingreso.pack(pady=10, padx=60, fill="x")

        self.btn_salida = ctk.CTkButton(self, text="REGISTRAR SALIDA", fg_color="#E67E22", hover_color="#D35400", 
                                       command=self.marcar_salida, height=50, font=("Segoe UI", 14, "bold"))
        self.btn_salida.pack(pady=10, padx=60, fill="x")

        # Botón de Excel Corregido
        self.btn_excel = ctk.CTkButton(self, text="📊 GENERAR REPORTE EXCEL", fg_color="#2980B9", hover_color="#1F618D", 
                                      command=self.generar_excel, height=45)
        self.btn_excel.pack(pady=20, padx=100, fill="x")

        # Historial visual
        self.label_hist = ctk.CTkLabel(self, text="Últimos movimientos del día:", font=("Segoe UI", 13, "italic"))
        self.label_hist.pack(pady=5)

        self.txt_historial = ctk.CTkTextbox(self, width=450, height=200)
        self.txt_historial.pack(pady=10, padx=20)
        
        self.actualizar_vista()

    def setup_db(self):
        conn = sqlite3.connect("asistencia_fabrica.db")
        cursor = conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS registros 
                          (cedula TEXT, fecha TEXT, hora_ingreso TEXT, 
                           hora_salida TEXT, horas_trabajadas REAL)''')
        conn.commit()
        conn.close()

    def marcar_ingreso(self):
        cedula = self.entry_cedula.get()
        if not cedula:
            messagebox.showwarning("Aviso", "Por favor ingrese la cédula.")
            return
        fecha = datetime.now().strftime("%Y-%m-%d")
        hora = datetime.now().strftime("%H:%M:%S")
        conn = sqlite3.connect("asistencia_fabrica.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM registros WHERE cedula=? AND fecha=? AND hora_salida IS NULL", (cedula, fecha))
        if cursor.fetchone():
            messagebox.showerror("Error", "Ya existe un ingreso activo para esta cédula hoy.")
        else:
            cursor.execute("INSERT INTO registros (cedula, fecha, hora_ingreso) VALUES (?, ?, ?)", (cedula, fecha, hora))
            conn.commit()
            messagebox.showinfo("Éxito", f"Ingreso registrado a las {hora}")
            self.entry_cedula.delete(0, 'end')
        conn.close()
        self.actualizar_vista()

    def marcar_salida(self):
        cedula = self.entry_cedula.get()
        if not cedula: return
        fecha = datetime.now().strftime("%Y-%m-%d")
        hora_s = datetime.now().strftime("%H:%M:%S")
        conn = sqlite3.connect("asistencia_fabrica.db")
        cursor = conn.cursor()
        cursor.execute("SELECT rowid, hora_ingreso FROM registros WHERE cedula=? AND fecha=? AND hora_salida IS NULL", (cedula, fecha))
        res = cursor.fetchone()
        if res:
            h_ent = datetime.strptime(res[1], "%H:%M:%S")
            h_sal = datetime.strptime(hora_s, "%H:%M:%S")
            tiempo = round((h_sal - h_ent).total_seconds() / 3600, 2)
            cursor.execute("UPDATE registros SET hora_salida=?, horas_trabajadas=? WHERE rowid=?", (hora_s, tiempo, res[0]))
            conn.commit()
            messagebox.showinfo("Éxito", f"Salida registrada. Total: {tiempo} horas.")
            self.entry_cedula.delete(0, 'end')
        else:
            messagebox.showerror("Error", "No se encontró un ingreso pendiente para esta cédula.")
        conn.close()
        self.actualizar_vista()

    def generar_excel(self):
        try:
            conn = sqlite3.connect("asistencia_fabrica.db")
            # Consulta SQL para poner nombres bonitos a las columnas
            query = "SELECT cedula AS 'Cédula', fecha AS 'Fecha', hora_ingreso AS 'Entrada', hora_salida AS 'Salida', horas_trabajadas AS 'Total Horas' FROM registros"
            df = pd.read_sql_query(query, conn)
            conn.close()

            if df.empty:
                messagebox.showwarning("Reporte", "No hay datos para exportar.")
                return

            # Creamos el archivo Excel real (.xlsx)
            nombre_archivo = f"Reporte_Asistencia_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
            df.to_excel(nombre_archivo, index=False, engine='openpyxl')
            
            messagebox.showinfo("Reporte Generado", f"Archivo creado correctamente:\n{nombre_archivo}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo generar el Excel. Verifica que tengas instalada la librería openpyxl.\nError: {e}")

    def actualizar_vista(self):
        self.txt_historial.delete("0.0", "end")
        conn = sqlite3.connect("asistencia_fabrica.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM registros ORDER BY rowid DESC LIMIT 10")
        for r in cursor.fetchall():
            estado = f"Salió: {r[3]} ({r[4]}h)" if r[3] else "En planta..."
            self.txt_historial.insert("end", f"[{r[1]}] Cédula: {r[0]} | Entró: {r[2]} | {estado}\n")
        conn.close()

if __name__ == "__main__":
    app = AppAsistenciaFabrica()
    app.mainloop()