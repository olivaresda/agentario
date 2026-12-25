# Configuración de `comparar.py`

```json
{
  "titulo": "Renovación de hornos", "moneda": "CLP", "iva_pct": 19, "tasa_anual_pct": 12, "entrega_maxima_dias": 60,
  "tipo_cambio": {"USD": {"valor": 950, "fuente": "Banco central, 11-12-2026"}},
  "items": [{"id": "1", "descripcion": "Horno 15 bandejas", "cantidad": 2}],
  "ofertas": [
    {
      "proveedor": "Nombre", "moneda": "USD", "precios_incluyen_iva": false,
      "precios": {"1": 8100},
      "flete_incluido": true,
      "otros_costos": [{"concepto": "Flete", "monto": 600}],
      "pago": [{"pct": 50, "dias": 0}, {"pct": 50, "dias": 75}],
      "plazo_entrega_dias": 45, "garantia_meses": 12, "validez": "09-01-2027"
    }
  ],
  "requisitos": [
    {"id": "R1", "texto": "Garantía de 12 meses", "obligatorio": true,
     "cumplimiento": {"Nombre": {"estado": "cumple", "cita": "Garantía: 12 meses"}}}
  ],
  "pesos": {"precio": 50, "plazo": 15, "garantia": 15, "tecnico": 20},
  "aclaraciones": [{"proveedor": "Nombre", "requisito": "R2", "pregunta": "¿Cuentan con servicio técnico en la ciudad?"}],
  "notas": ["Pesos acordados con Paula el 12-12-2026"]
}
```

- `precios`: unitarios, con o sin IVA según `precios_incluyen_iva`. Un ítem que no cotizó va en `null`, nunca en 0.
- `otros_costos`: en la misma moneda y condición de IVA que los precios.
- `flete_incluido`: true si la oferta lo dice o si va en `otros_costos`. Omítelo si no lo menciona: el programa te lo recordará como pregunta.
- `entrega_maxima_dias` (opcional): el plazo máximo pedido. No lo repitas como requisito, o contaría dos veces. Pasa lo mismo con la garantía: si solo importa el mínimo, déjala como requisito y dale peso 0 en `garantia`.
- `pago`: los porcentajes suman 100; tres cuotas iguales son 33.33, 33.33 y 33.34.
- `pago.dias`: días desde la **orden de compra**. «30 días contra entrega» con entrega a 45 son 75.
- `moneda` de la oferta: solo si es distinta de la general.
- `estado`: cumple, parcial, no responde o no cumple. Todos, salvo «no responde», llevan `cita`.
- `aclaraciones.requisito`: el id del requisito o del ítem sin cotizar. El programa avisa si falta la de un requisito sin respuesta, parcial o de un ítem sin cotizar.
- `pesos`: suman 100. Si no hay requisitos, `tecnico` va en 0.
