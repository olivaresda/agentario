# Configuración de `alza.py`

```json
{
  "proveedor": "Nombre", "moneda": "CLP",
  "fecha_base": "enero 2026", "fecha_actual": "noviembre 2026",
  "alza_pedida_pct": 18,
  "productos": {"archivo": "compras.xlsx", "producto": "Producto", "precio_actual": "Precio", "volumen_anual": "Cantidad", "precio_pedido": "Nuevo precio", "precio_venta": "Venta"},
  "formula": {
    "origen": "Contrato 000, cláusula quinta",
    "peso_fijo": 0.10, "tope_pct": 12, "umbral_pct": null,
    "componentes": [
      {"nombre": "Trigo", "peso": 0.55, "base": 245.0, "actual": 274.4, "fuente": "Boletín X, 05-12-2026"}
    ]
  },
  "contraoferta_pct": 9,
  "aviso": {"recibido": "15-12-2026", "rige": "01-01-2027", "dias_exigidos": 30},
  "pago_dias": {"hoy": 30, "propuesto": 15},
  "provisional": "falta el índice de diciembre; usé noviembre, el último publicado",
  "notas": ["El aviso llegó con 17 días, el contrato pide 30"]
}
```

- `alza_pedida_pct` se usa para los productos sin `precio_pedido`. Si el alza es distinta por producto, usa la columna `precio_pedido`.
- Las rutas de archivo se buscan desde la carpeta donde está `config.json`.
- `productos` también puede ser una lista: `[{"producto": "A", "precio_actual": 900, "precio_pedido": 1062, "volumen_anual": 144000}]`.
- `precio_venta` va neto y en la misma unidad que el precio de compra. Omítelo si no calza.
- Los pesos de los componentes más `peso_fijo` suman 1.
- `tope_pct`: máximo que permite el contrato. `umbral_pct`: variación mínima para que proceda un reajuste.
- `fuente` es obligatoria en cada índice.
- `aviso`, `pago_dias` y `provisional` son opcionales. `pago_dias` calcula cuánta caja cuesta ofrecer pagar antes.
- `contraoferta_pct` es opcional. Corre primero sin ella, decide y vuelve a correr.
