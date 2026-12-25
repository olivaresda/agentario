# Configuración de `resultado.py`

`config.json`:

```json
{
  "empresa": "Nombre", "periodo": "noviembre 2026", "moneda": "CLP",
  "resumen": {"archivo": "resultado.xlsx", "hoja": "Nov", "cuenta": "Cuenta", "real": "Real", "presupuesto": "Presupuesto", "anterior": "Octubre"},
  "tipos": {"Ventas": "ingreso", "Costo de ventas": "gasto", "Arriendo": "gasto"},
  "subtotales": {"Margen bruto": {"suma": ["Ventas"], "resta": ["Costo de ventas"]}},
  "detalle": {"archivo": "mayor.xlsx", "cuenta": "Cuenta", "monto": "Monto", "fecha": "Fecha", "glosa": "Glosa", "documento": "Documento"},
  "signo_detalle": {"ingreso": 1, "gasto": 1},
  "umbral": {"monto": 500000, "porcentaje": 5, "regla": "ambos"}
}
```

- Los valores de `resumen` y `detalle` son los encabezados tal como están en el archivo. `hoja` y `anterior` son opcionales.
- Toda fila con nombre debe estar en `tipos` o en `subtotales`. Si el programa avisa de una sin clasificar, pregunta en vez de adivinar.
- Las cifras del resumen se esperan positivas, tanto ingresos como gastos. Un reembolso en el detalle va negativo.
- `signo_detalle`: usa -1 si el libro muestra los ingresos en negativo (como abonos).
- `regla`: «ambos» o «cualquiera».
- `tolerancia` (opcional): diferencia por redondeo que se acepta. Por defecto, 1.
- `diferencias_aceptadas_por`: solo si una persona decidió seguir sin que cuadre. Va su nombre.

`explicaciones.json`:

```json
{
  "Electricidad y gas": {
    "causas": [{"texto": "Cobro atrasado de septiembre, no se repite", "monto": 800000, "fuente": "F-77311 (detalle, fila 13)"}],
    "dudas": "falta saber por qué subió el consumo normal",
    "confirmar_con": "Administración"
  }
}
```

En una cuenta marcada «movimientos que se compensan» anota esos movimientos como causas, con su monto y fuente. Ahí no tienen que sumar la variación.

`confirmar_con` acepta un nombre o un cargo («responsable de ventas»). Las rutas de archivo se buscan desde la carpeta donde está `config.json`.

Los montos de las causas suman hacia la variación (real menos presupuesto): una baja de ventas va en negativo. Lo que falte aparece solo como «saldo sin explicar».
