# Configuración de `carpeta.py`

`carpeta.json`:

```json
{
  "cliente": "Nombre", "periodo": {"nombre": "año 2025", "desde": "01-01-2025", "hasta": "31-12-2025"},
  "cambio_relevante": {"monto": 200000, "porcentaje": 20}, "tolerancia": 1,
  "borrador": {"archivo": "borrador.xlsx", "linea": "Línea", "monto": "Año 2025", "anterior": "Año 2024"},
  "lineas": [
    {"linea": "10", "concepto": "Honorarios recibidos", "monto": 5000000, "anterior": 4800000,
     "respaldos": [{"archivo": "certificado.pdf", "lugar": "p. 1", "monto": 5000000, "anual": true, "cita": "total bruto de $5.000.000"}]},
    {"linea": "60", "concepto": "Intereses de crédito", "monto": 120000, "anterior": 130000, "aclarar": "El certificado dice 102.000: posible error al copiar",
     "respaldos": [{"archivo": "foto.jpg", "lugar": "imagen", "monto": 102000, "anual": true, "transcripcion": "Intereses pagados: $102.000"}], "contexto": {"contrato.docx": "condiciones del crédito"}},
    {"linea": "70", "concepto": "Donaciones", "monto": 300000, "anterior": 0, "respaldos": [], "pedir": "Certificado de la fundación", "explicacion_cambio": "El cliente informó una donación nueva (nota del cliente)"}
  ],
  "documentos_apartados": {"seguro-auto.pdf": "Gasto personal sin línea en el borrador"},
  "pedir_general": ["Certificado de residencia"],
  "criterio": [{"tema": "La factura es de enero, pero el curso fue en diciembre", "linea": "40"}]
}
```

- `archivo` y `lugar` deben ser los de `trabajo/documentos.json`.
- `borrador` coteja tus líneas y montos con el archivo original. Úsalo siempre que esté en Excel o CSV.
- Todo respaldo lleva `fecha` (la del gasto o ingreso) o `"anual": true` si es un certificado o resumen del período completo.
- `transcripcion`: obligatoria en fotos y páginas escaneadas.
- `contexto`: documentos que ayudan a entender la línea, pero no respaldan un monto.
- `signo`: -1 si ese documento resta. `calculo`: explica la cuenta cuando la cifra no aparece tal cual en la página.
- Toda línea sin respaldo o que no calza lleva `pedir` (lo que debe enviar el cliente) o `aclarar` (lo que resuelve quien revisa). Ambos aceptan un texto o una lista; usa un texto por pedido.
- Cada documento queda en una línea, en su `contexto` o en `documentos_apartados` con su motivo. Las copias idénticas se apartan solas.
- `cambio_relevante` exige que se cumplan los dos, monto y porcentaje, y cuenta desde el valor indicado, inclusive.
