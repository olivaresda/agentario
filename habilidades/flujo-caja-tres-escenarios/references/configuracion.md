# Configuración de `flujo.py`

```json
{
  "empresa": "Nombre", "moneda": "CLP",
  "inicio": "04-01-2027", "semanas": 13, "saldo_inicial": 7500000, "caja_minima": 3000000,
  "cobros": {"archivo": "por-cobrar.xlsx", "quien": "Cliente", "vence": "Vencimiento", "monto": "Saldo", "documento": "Factura"},
  "pagos": {"archivo": "por-pagar.xlsx", "quien": "Proveedor", "vence": "Vence", "monto": "Monto", "documento": "Documento"},
  "vencidos": {"criterio": "excluir"},
  "ventas_nuevas": [
    {"concepto": "Mostrador", "por_semana": 9000000, "dias_cobro": 0, "dias_abierto": 6},
    {"concepto": "Empresas a crédito", "por_semana": 2000000, "dias_cobro": 30}
  ],
  "atraso_por_cliente": {"Cliente A": 20},
  "recurrentes": [
    {"concepto": "Sueldos", "tipo": "egreso", "monto": 17900000, "cada": "mes", "dia": "último hábil"},
    {"concepto": "Materias primas", "tipo": "egreso", "monto": 4500000, "cada": "semana", "dia": 5, "variable": true, "desde": "05-02-2027"},
    {"concepto": "Cuota camioneta", "tipo": "egreso", "monto": 800000, "cada": "una vez", "fecha": "15-02-2027"}
  ],
  "escenarios": {
    "base": {},
    "pesimista": {"ventas": 0.85, "atraso_dias": 15, "gastos": 0.9},
    "optimista": {"ventas": 1.1, "gastos": 1.08}
  },
  "decisiones": [
    {"nombre": "Molino al 15-02", "mover": [{"documento": "F-88120", "a": "15-02-2027"}]},
    {"nombre": "Vender la vitrina", "una_vez": [{"concepto": "Vitrina", "tipo": "ingreso", "monto": 900000, "fecha": "20-01-2027"}]}
  ],
  "notas": ["De dónde salió cada supuesto"]
}
```

- `inicio`: conviene un lunes. Cada semana corre siete días desde ahí.
- `vencidos`: qué hacer con cobros que vencieron antes del inicio. `{"criterio": "excluir"}` o `{"criterio": "semana", "semana": 4, "porcentaje": 50}`. Si hay vencidos y no está, el programa se detiene para que preguntes.
- Pagos ya vencidos: se cuentan en la semana 1.
- `ventas_nuevas`: ventas que aún no se hacen, una línea por tipo. No incluyas lo que ya está en `cobros`. `por_semana` puede ser una lista con un monto por semana. `dias_abierto` son los días de venta contados desde el inicio de la semana (7 si se omite).
- `atraso_por_cliente`: días que cada uno se demora siempre, en todos los escenarios.
- `recurrentes`: `cada` es «semana» (día 1 lunes a 7 domingo si el inicio es lunes), «mes» o «una vez». Un día 31 se ajusta al último del mes, aunque sea domingo; «último hábil» usa el último lunes a viernes (no conoce feriados). `variable: true` hace que el gasto cambie con el factor `gastos` del escenario. Se aceptan `desde` y `hasta`.
- No repitas un pago en `pagos` y en `recurrentes`. El caso típico: si compra materias primas a 30 días, las facturas pendientes ya cubren el primer mes, y las compras nuevas empiezan a pagarse después: ponles `desde`.
- `decisiones`: cada una se prueba sola contra los tres escenarios. Para probar dos juntas, crea una tercera con ambas. `mover` busca el número de documento en las dos listas.
- Las rutas de archivo se buscan desde la carpeta donde está `config.json`.
- Escenarios: `ventas` y `gastos` son multiplicadores (0.85 es 15% menos). Si los gastos variables siguen a las ventas, usa el mismo número en ambos; `atraso_dias` corre los cobros a crédito.
