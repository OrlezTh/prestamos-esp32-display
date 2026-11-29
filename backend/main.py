"""API de préstamos: la usan el panel web y el display del ESP32."""
import os
import sqlite3
import unicodedata
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("DB_PATH", ROOT / "data" / "prestamos.db"))
WEB_DIR = ROOT / "web"

app = FastAPI(title="Préstamos API")


def db() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db() as con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS prestamos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente TEXT NOT NULL,
                monto REAL NOT NULL CHECK (monto > 0),
                vencimiento TEXT NOT NULL,
                pagado INTEGER NOT NULL DEFAULT 0
            )"""
        )


init_db()


class PrestamoIn(BaseModel):
    cliente: str = Field(min_length=1, max_length=80)
    monto: float = Field(gt=0)
    vencimiento: date


class Prestamo(PrestamoIn):
    id: int
    pagado: bool


def to_prestamo(row: sqlite3.Row) -> Prestamo:
    return Prestamo(
        id=row["id"],
        cliente=row["cliente"],
        monto=row["monto"],
        vencimiento=row["vencimiento"],
        pagado=bool(row["pagado"]),
    )


def ascii_corto(texto: str, largo: int) -> str:
    """El display OLED no dibuja acentos: se normaliza y se recorta."""
    limpio = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return limpio[:largo]


@app.get("/prestamos", response_model=list[Prestamo])
def listar():
    with db() as con:
        rows = con.execute(
            "SELECT * FROM prestamos ORDER BY pagado, vencimiento, id"
        ).fetchall()
    return [to_prestamo(r) for r in rows]


@app.post("/prestamos", response_model=Prestamo, status_code=201)
def crear(data: PrestamoIn):
    with db() as con:
        cur = con.execute(
            "INSERT INTO prestamos (cliente, monto, vencimiento) VALUES (?, ?, ?)",
            (data.cliente.strip(), data.monto, data.vencimiento.isoformat()),
        )
        row = con.execute("SELECT * FROM prestamos WHERE id = ?", (cur.lastrowid,)).fetchone()
    return to_prestamo(row)


@app.put("/prestamos/{prestamo_id}", response_model=Prestamo)
def editar(prestamo_id: int, data: PrestamoIn):
    with db() as con:
        cur = con.execute(
            "UPDATE prestamos SET cliente = ?, monto = ?, vencimiento = ? WHERE id = ?",
            (data.cliente.strip(), data.monto, data.vencimiento.isoformat(), prestamo_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(404, "Préstamo no encontrado")
        row = con.execute("SELECT * FROM prestamos WHERE id = ?", (prestamo_id,)).fetchone()
    return to_prestamo(row)


@app.patch("/prestamos/{prestamo_id}/pagar", response_model=Prestamo)
def pagar(prestamo_id: int):
    with db() as con:
        cur = con.execute("UPDATE prestamos SET pagado = 1 WHERE id = ?", (prestamo_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Préstamo no encontrado")
        row = con.execute("SELECT * FROM prestamos WHERE id = ?", (prestamo_id,)).fetchone()
    return to_prestamo(row)


@app.delete("/prestamos/{prestamo_id}", status_code=204)
def borrar(prestamo_id: int):
    with db() as con:
        cur = con.execute("DELETE FROM prestamos WHERE id = ?", (prestamo_id,))
    if cur.rowcount == 0:
        raise HTTPException(404, "Préstamo no encontrado")


@app.get("/resumen")
def resumen():
    """Lo que dibuja el ESP32. Texto en ASCII y fechas ya formateadas."""
    hoy = date.today().isoformat()
    with db() as con:
        activos = con.execute(
            "SELECT COUNT(*) AS c, COALESCE(SUM(monto), 0) AS t FROM prestamos WHERE pagado = 0"
        ).fetchone()
        vencidos = con.execute(
            "SELECT COUNT(*) AS c FROM prestamos WHERE pagado = 0 AND vencimiento < ?", (hoy,)
        ).fetchone()
        prox = con.execute(
            "SELECT cliente, vencimiento FROM prestamos "
            "WHERE pagado = 0 AND vencimiento >= ? ORDER BY vencimiento, id LIMIT 1",
            (hoy,),
        ).fetchone()

    proximo = None
    if prox:
        anio, mes, dia = prox["vencimiento"].split("-")
        proximo = {
            "cliente": ascii_corto(prox["cliente"], 15),
            "vencimiento": f"{dia}/{mes}/{anio}",
        }
    return {
        "activos": activos["c"],
        "total": round(activos["t"]),
        "vencidos": vencidos["c"],
        "proximo": proximo,
    }


# Último: sirve el panel web en "/"
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
