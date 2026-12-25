# Configuración de `trimestral.py`

```json
{
  "cliente": "Nombre", "proveedor": "Tu empresa", "trimestre": "T2 2026", "moneda": "$", "fecha_corte": "30-06-2026",
  "ventas": {"archivo": "ventas.xlsx", "hoja": "2026", "fecha": "Fecha", "producto": "Producto", "unidades": "Unidades", "monto": "Neto", "documento": "Folio"},
  "despachos": {"archivo": "despachos.csv", "pedido": "Pedido", "producto": "Producto", "comprometida": "Prometida", "entregada": "Entregada", "pedidas": "Pedidas", "unidades": "Entregadas"},
  "reclamos": {"archivo": "reclamos.csv", "id": "Caso", "fecha": "Fecha", "tipo": "Motivo", "cerrado": "Cierre"},
  "alias_productos": {"Silla mod. A": "Silla A"},
  "ignorar_duplicados": false,
  "diferencias_aclaradas": {"Silla A": "Se devolvieron 10 en mayo"},
  "palabras_internas": ["margen", "costo"],
  "soluciones": {"Producto dañado": "Embalaje nuevo desde junio"},
  "cifras_externas": {"120": "número de locales, dato del cliente"},
  "propuestas": [
    {"titulo": "...", "detalle": "...", "impacto": {"producto": "Silla A", "pct": 8, "supuesto": "de dónde sale el 8%"}, "necesitamos": "..."},
    {"titulo": "...", "detalle": "...", "sin_impacto": "por qué no se puede estimar", "necesitamos": "..."}
  ],
  "textos": {
    "titulo_resumen": "...", "resumen": ["...", "..."], "titulo_ventas": "...", "titulo_productos": "...", "titulo_servicio": "...", "titulo_reclamos": "...",
    "funciono": ["..."], "no_funciono": ["..."], "titulo_propuestas": "...", "acuerdos": ["..."]
  }
}
```

- Los valores de `ventas`, `despachos` y `reclamos` son los encabezados tal como están en el archivo. `despachos` y `reclamos` son opcionales; `hoja`, `documento`, `pedidas` y `unidades` también.
- `trimestre`: T1 a T4 y el año, según el calendario. La puntualidad cuenta los despachos comprometidos dentro del trimestre; los que no se han entregado cuentan como tarde. Si un pedido ocupa varias filas con el mismo código, cuenta una vez y llega a tiempo solo si llegó todo.
- `ignorar_duplicados`: ponlo en `true` solo cuando la persona confirme que las filas idénticas son un error.
- `impacto`: `pct` se aplica a la venta del `producto` en el trimestre o, si lo omites, a la venta total.
- `cifras_externas`: números de los textos que no salen de los archivos, y su origen.
- Textos opcionales: `titulo_balance`, `nota_ventas`, `nota_productos`, `nota_servicio`.
- Largo que cabe: títulos, 80 caracteres; propuestas, 35 en el título y 110 en el detalle; hasta cinco puntos en `funciono` y `no_funciono`.
