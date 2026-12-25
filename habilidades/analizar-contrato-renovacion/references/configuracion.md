# Configuración de `contrato.py`

`ficha.json`:

```json
{
  "contraparte": "Nombre", "somos": "proveedor", "hoy": "18-12-2026", "moneda": "CLP",
  "termino": "31-03-2027", "termino_clausula": "5",
  "aviso_no_renovar": {"dias": 60, "clausula": "A2"},
  "renovacion_automatica": {"meses": 12, "clausula": "5"},
  "otras_fechas": [{"fecha": "01-01-2027", "que": "Reajuste anual", "clausula": "3"}],
  "clausulas": [
    {"id": "2", "tema": "precio", "resumen": "1.500.000 al mes", "cita": "pagará $1.500.000 netos mensuales", "archivo": "contrato.docx", "lugar": "párrafos 1-14", "reemplazada_por": "A1"},
    {"id": "8", "tema": "multas", "resumen": "5 % por cada falla, sin tope", "cita": "sin límite de cantidad", "archivo": "contrato.docx", "lugar": "párrafos 1-14", "riesgo": "alto", "accion": "renegociar", "pedir": "Tope de 10 % mensual", "argumento": "Ninguna multa en 2026", "ceder": "Tiempo de respuesta más corto", "prioridad": 2}
  ],
  "ausentes": {"cesión": {"importa": "No se sabe si pueden traspasar el contrato", "pedir": "Exigir acuerdo escrito", "riesgo": "medio"}},
  "numeros": {
    "conceptos": [{"concepto": "Soporte", "precio_actual": 1500000, "precio_pactado": 1620000, "cantidad_anual": 12, "clausula": "A1", "costo_unitario": 980000}],
    "facturas": {"archivo": "facturado.csv", "fecha": "Fecha", "concepto": "Concepto", "neto": "Neto"},
    "entregado": {"archivo": "horas.csv", "mes": "Mes", "concepto": "Servicio", "cantidad": "Horas",
      "incluido": {"Visita en terreno": {"por_mes": 20, "clausula": "1", "valor_adicional": 32000, "origen_valor": "cláusula tercera", "condicion": "pide autorización previa por escrito y no la hay: sirve para negociar"}}},
    "escenarios": [{"nombre": "Reajuste de 5 %", "sobre": "pactado", "precio_pct": 5, "volumen_pct": 0, "ingreso_extra_anual": 0, "costo_extra_anual": 0}]
  },
  "notas": ["Texto que debe quedar en la primera hoja"]
}
```

- `archivo` y `lugar` deben ser los de `trabajo/paginas.json`.
- Temas: alcance, precio, reajuste, pago, duración, renovación, término anticipado, niveles de servicio, multas, adicionales, exclusividad, responsabilidad, datos y confidencialidad, propiedad intelectual, cesión, disputas. También «otro». Cada uno va en `clausulas` o en `ausentes`.
- Si el programa encuentra palabras de un tema que anotaste como ausente, léelas. Si de verdad no lo trata, agrega `"revisado": true`.
- `riesgo`: alto, medio o bajo, para quien pide el análisis. `accion`: aplicar (ya está pactado y no se cumple), renegociar, aclarar, abogado o mantener. Los `ausentes` también aceptan `prioridad` y `ceder`.
- `id`: usa el nombre de la cláusula en el contrato («OCTAVA», «Anexo 1, punto 2»), para que se encuentre rápido.
- `conviven`: true si dos documentos tratan el mismo tema y ambos rigen.
- `termino` es el del período que corre hoy. Si ya pasó, el programa te sugiere la fecha.
- `aviso_no_renovar` acepta `dias` corridos o `meses`. Si el contrato habla de días hábiles, calcula la fecha con los feriados del país y anótala en `otras_fechas`.
- `numeros`, `facturas` y `costo_unitario` son opcionales. `en_facturas` (lista, en un concepto): cómo se llama en las facturas si es distinto.
- `sobre`: «pactado» (por defecto) o «actual», la base a la que se suma el alza. `cantidad_anual` va en la misma unidad que el precio (12 si es mensual).
- `cantidad` de `entregado`: una fila por mes.
