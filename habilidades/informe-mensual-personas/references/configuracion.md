# Configuración de `personas.py`

```json
{
  "empresa": "Nombre", "mes": "01-11-2026", "meses_tendencia": 6, "minimo_personas": 5,
  "feriados": ["18-09-2026", "12-10-2026"],
  "dotacion": {"archivo": "dotacion.xlsx", "id": "Código", "area": "Área", "ingreso": "Ingreso", "salida": "Último día", "tipo_salida": "Tipo de salida", "motivo": "Motivo"},
  "tipos_salida": {"Renuncia": "voluntaria", "Despido": "otra"},
  "ausencias": {"archivo": "ausencias.csv", "id": "Código", "mes": "Mes", "dias": "Días ausente"},
  "horas_extra": {"archivo": "horas.csv", "id": "Código", "mes": "Mes", "horas": "Horas extra"},
  "vacantes": {"archivo": "vacantes.csv", "area": "Área", "abierta": "Abierta", "cerrada": "Cerrada"},
  "alertas": {"rotacion_anual_pct": 20, "ausentismo_pct": 5, "horas_extra": 12, "vacante_dias": 60}
}
```

- Los valores son los encabezados de tu archivo. `ausencias`, `horas_extra`, `vacantes` y `motivo` son opcionales.
- Guarda `config.json` en tu carpeta de trabajo. Las rutas se buscan desde ahí. `empresa` puede faltar.
- `feriados`: los de todos los meses de la tendencia, no solo los del mes informado. Si no hubo, deja la lista vacía: `[]`.
- `alertas`: si la persona no te dio las suyas, usa estas y dile que son solo una referencia.
- `mes`: cualquier día del mes que se informa. La columna de mes en ausencias y horas también es una fecha.
- `salida`: último día trabajado. Vacío si la persona sigue.
- `tipos_salida`: todos los que aparezcan, como «voluntaria» u «otra».
- `meses_tendencia`: solo tantos como datos haya. Un mes sin registros se vería como cero ausencias.
- `minimo_personas`: 5 o más. Las áreas bajo ese número, en cualquier mes de la tendencia, se juntan; si queda una sola, se le suma otra para que no se deduzca por resta.
- El ausentismo usa días hábiles de lunes a viernes. Si trabajan en turnos, dilo en el informe: el porcentaje es una referencia.
- Quien cambió de área cuenta en la que figura hoy.
