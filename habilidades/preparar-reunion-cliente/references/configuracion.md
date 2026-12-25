# Configuración de `reunion.py`

## `ficha.json` (antes)

```json
{
  "cliente": "Nombre", "hoy": "03-05-2026", "dias_dato_viejo": 90,
  "reunion": {"fecha": "05-05-2026", "hora": "10:00", "objetivo": "Qué debe quedar resuelto", "asistentes": [{"nombre": "Ana Paz", "rol": "compras"}]},
  "situacion": [{"texto": "Compró 40 sillas en abril", "fecha": "30-04-2026", "archivo": "correos.txt", "cita": "confirmo las 40 sillas de abril"}],
  "pidio": [{"texto": "...", "fecha": "...", "archivo": "...", "cita": "..."}],
  "temas": [{"texto": "Enviar muestras de tela", "de": "nosotros", "dicho_el": "20-04-2026", "fecha_limite": "24-04-2026", "archivo": "correos.txt", "cita": "te mando las muestras el viernes"}],
  "contradicciones": [{"texto": "Hay dos direcciones de entrega", "a": {"archivo": "...", "cita": "..."}, "b": {"archivo": "...", "cita": "..."}, "preguntar": "¿Cuál es la vigente?"}],
  "oportunidades": [{"texto": "...", "fecha": "...", "archivo": "...", "cita": "...", "interno": true}],
  "preguntas": [{"texto": "¿...?", "porque": "opcional"}],
  "no_sabemos": ["Quién aprueba el presupuesto"],
  "no_usadas": {"catalogo.pdf": "no habla de esta cuenta"}
}
```

- `archivo` es el nombre que muestra `extraer`; `cita`, unas palabras copiadas tal cual de ese documento.
- Las cifras y fechas de un texto deben estar en su cita. Si hiciste una cuenta, explícala en `calculo`, con al menos cuatro palabras.
- `fecha` es la del documento. Pasado `dias_dato_viejo`, la minuta lo marca «confirmar».
- `de`: «nosotros» o «cliente», quien debe cumplir. Si no hay plazo, omite `fecha_limite`. Si la cita dice «mañana», «el lunes» o «en 10 días», el programa calcula la fecha desde `dicho_el`.
- Un tema resuelto lleva `"cerrado": {"archivo": "...", "cita": "..."}` y no sale en la minuta.

## `seguimiento.json` (después)

```json
{
  "cliente": "Nombre", "empresa": "Tu empresa", "fecha": "05-05-2026", "notas": "notas.txt", "asistentes": ["Ana Paz", "Luis Mora"],
  "decisiones": [{"texto": "Compran 10 sillas más", "cita": "van por 10 sillas más"}],
  "acuerdos": [{"que": "Enviar cotización", "lado": "nosotros", "quien": "Luis Mora", "fecha": "06-05-2026", "cita": "Luis manda la cotización mañana"}],
  "propuestas": [{"texto": "Ofrecimos despacho gratis; Ana lo consulta", "cita": "les ofrecí despacho gratis, Ana lo ve"}],
  "internos": [{"texto": "Tope de descuento", "cita": "hasta 12% si insisten", "palabras": ["tope"]}],
  "por_confirmar": ["Dirección de entrega"],
  "descartadas": {"Frase completa de las notas": "por qué no es un acuerdo"},
  "correo": {"para": "Ana Paz", "asunto": "...", "texto": "...", "firma": "..."}
}
```

- `quien` y `fecha` se dejan fuera si las notas no los dicen. Si la cita dice «mañana», «el lunes» o «en 10 días», el programa calcula la fecha desde el día de la reunión.
- Si las notas están en primera persona («yo envío»), pon el nombre y explica en `quien_segun` cómo lo sabes.
- Toda frase de las notas que suene a compromiso debe estar en alguna cita o en `descartadas`.
- `propuestas`: lo ofrecido o pedido sin respuesta. Si una decisión viene de una frase que suena a propuesta, el programa pide `confirmada_por`.
- En el correo no van plazos sin fecha («la próxima semana»). Si citas algo de otro documento, copia ese documento en la carpeta y agrega al correo `"fuentes": [{"archivo": "...", "cita": "..."}]`.
- `internos`: el correo y el acta no pueden llevar sus `palabras` ni sus montos o porcentajes.
