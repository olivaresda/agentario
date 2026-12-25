# Configuración de `facturacion.py`

```json
{
  "empresa": "Nombre", "moneda": "CLP", "desde": "01-01-2026", "hasta": "30-11-2026",
  "facturas": {"archivo": "facturas.xlsx", "hoja": "2026", "cliente": "Cliente", "fecha": "Fecha", "concepto": "Detalle", "cantidad": "Cantidad", "neto": "Neto", "documento": "Folio", "vence": "Vence"},
  "cantidades": {"archivo": "horas.csv", "cliente": "Cliente", "mes": "Mes", "concepto": "Servicio", "cantidad": "Horas"},
  "alias_clientes": {"Inversiones Río Claro": "Café Río Claro"},
  "alias_conceptos": {"Aseo semanal": "Aseo"},
  "contratos": [{
    "cliente": "Café Río Claro", "inicio": "01-05-2025", "termino": "30-04-2027", "plazo_pago_dias": 20,
    "vigencia": {"archivo": "contrato.pdf", "cita_lugar": "p. 1", "cita": "por dos años desde el 1 de mayo de 2025"},
    "pago": {"archivo": "contrato.pdf", "cita_lugar": "p. 3", "cita": "dentro de 20 días"},
    "conceptos": [
      {"concepto": "Aseo", "precio": 240000, "archivo": "contrato.pdf", "cita_lugar": "p. 1", "cita": "$240.000 netos al mes"},
      {"concepto": "Lavado de alfombra", "tipo": "por unidad", "precio": 9000, "incluidas": 2, "archivo": "contrato.pdf", "cita_lugar": "p. 2", "cita": "sobre 2 al mes, $9.000 cada una"}
    ],
    "reajustes": [{"desde": "01-05-2026", "pct": 3, "archivo": "anexo.pdf", "cita_lugar": "p. 1", "cita": "un alza de 3%"}],
    "descuentos": [{"desde": "01-05-2025", "hasta": "31-07-2025", "pct": 10, "conceptos": ["Aseo"], "archivo": "contrato.pdf", "cita_lugar": "p. 2", "cita": "10% menos los tres primeros meses"}],
    "otras_clausulas": [{"tema": "aumento de superficie", "archivo": "contrato.pdf", "cita_lugar": "p. 3", "cita": "todo aumento se cobrará aparte"}]
  }],
  "notas": ["Lo que comprobaste o quedó pendiente, para la primera hoja"]
}
```

- `vigencia` y `pago` son las citas que respaldan el inicio, el término y el plazo de pago. `otras_clausulas` es opcional: condiciones que quieres dejar a la vista.
- En `facturas` y `cantidades`, los valores son los encabezados tal como están en el archivo. `hoja`, `documento` y `vence` son opcionales.
- `periodo` (opcional, en `facturas`): columna con el mes que se cobra, si es distinto al de la fecha de la factura.
- Notas de crédito: en la misma lista, con monto negativo y el mismo concepto.
- `tipo`: «fijo» (por defecto; acepta `cantidad`) o «por unidad» (usa `cantidades` y descuenta `incluidas`).
- `cada`: «mes» (por defecto), «trimestre», «semestre», «año» o «una vez». Cuenta desde `desde` del concepto o, si no hay, desde el inicio del contrato.
- `desde` y `hasta` sirven en conceptos y descuentos. Si un anexo fija un precio nuevo en dinero, agrega `"precio"` a ese reajuste en vez de `"pct"`: reemplaza el anterior desde esa fecha.
- Sin `conceptos`, un reajuste o descuento rige para todos los del contrato.
- `cita_lugar`: «p. 3» en PDF; en Word, el tramo («párrafos 1-14»). Si no lo sabes, pon cualquiera y el programa te dirá los que existen.
- `alias_conceptos` vale para todos los clientes.
- Un contrato indefinido va sin `termino`.
- `tolerancia` (opcional): diferencia que se ignora. Por defecto, 1.
