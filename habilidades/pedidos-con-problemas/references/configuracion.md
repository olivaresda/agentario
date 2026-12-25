# Configuración de `bandeja.py`

```json
{
  "ahora": "16-12-2026 10:00", "horario": {"desde": "09:00", "hasta": "18:00", "dias": [1, 2, 3, 4, 5]}, "feriados": ["25-12-2026"],
  "plazo_horas_general": 8, "escalar_desde_valor": 1000000, "contacto": "Diego Soto, +56 9 5555 0144",
  "avisos": {"archivo": "avisos.csv", "id": "Aviso", "fecha": "Fecha", "hora": "Hora", "de": "De", "asunto": "Asunto", "texto": "Mensaje"},
  "pedidos": {"archivo": "pedidos.xlsx", "pedido": "Pedido", "cliente": "Cliente", "guia": "Guía", "estado": "Estado", "comprometida": "Comprometida", "entregada": "Entregada", "valor": "Valor", "transportista": "Transportista"},
  "politica": {
    "Atraso": {"plazo_horas": 8, "acciones": {"Devolver el envío": {"tope_monto": 6000}}},
    "Dañado": {"plazo_horas": 8, "acciones": {"Reponer unidades": {}}}
  },
  "casos": [{
    "id": "C1", "tipo": "Atraso", "pedido": "8812", "avisos": ["A1", "A2"],
    "hechos": [{"texto": "Sigue en tránsito, guía RS-5477", "fuente": "planilla de pedidos"}],
    "falta": ["Fecha nueva del transportista"],
    "propuesta": {"accion": "Devolver el envío", "monto": 6000},
    "escalar": "", "motivo_escalar": "", "sospechoso": "",
    "compromisos": ["Escribir hoy antes de las 18:00 con la respuesta del transportista"],
    "limite_externo": {"momento": "18-12-2026 12:00", "que": "el transportista devuelve el envío"},
    "borrador": "Texto completo de la respuesta, con el número de pedido",
    "otros_borradores": [{"para": "Distribuidora Oriente", "borrador": "Aviso al cliente afectado"}]
  }],
  "descartados": {"A7": "Publicidad"}
}
```

- En `avisos` y `pedidos`, los valores son los encabezados de tu archivo.
- Guarda `config.json` en tu carpeta de trabajo. Las rutas se buscan desde ahí.
- `escalar_desde_valor` rige para todos los tipos. Un tipo puede llevar el suyo.
- `dias`: 1 es lunes y 7 es domingo.
- `tipo` debe existir en `politica`. Los nombres «Atraso» y «No llegó» activan comparaciones con las fechas del pedido.
- `acciones`: `tope_monto` es un máximo fijo y `tope_pct` un porcentaje del valor del pedido. Si hay ambos, manda el menor. `{}` permite la acción sin dinero. «Informar» siempre está permitida. Las acciones pueden ser gestiones: «Conseguir la ficha técnica».
- `pedir_datos`: true cuando no se sabe qué pedido es. No necesita propuesta ni escalar.
- `compromisos`, `limite_externo` y `otros_borradores` son opcionales. El límite externo adelanta el caso en la lista.
- `escalar`: nombre de quien decide. Vacío si no se escala. Un caso escalado puede ir sin `propuesta`.
- `sospechoso`: qué te llamó la atención. Obliga a escalar y reemplaza el borrador por un acuse de recibo fijo.
- `cliente` (en un caso): úsalo si no hay número de pedido.
- `propuesta`: `monto` si el valor es conocido, o `hasta` si solo se sabe el máximo.
- `hechos`: cada dato del borrador que no esté en la planilla de pedidos debe estar aquí, con su fuente.
- Todo aviso va en un caso o en `descartados`.
