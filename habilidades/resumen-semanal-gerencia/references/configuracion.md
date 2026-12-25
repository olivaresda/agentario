# Configuración de `gerencia.py`

```json
{
  "area": "Empresa o área", "para": "Nombre", "desde": "04-05-2026", "hasta": "08-05-2026", "tolerancia_pct": 5,
  "indicadores": {"archivo": "indicadores.xlsx", "indicador": "Indicador", "real": "Real", "meta": "Meta", "anterior": "Anterior", "unidad": "Unidad", "mejor": "Mejor", "corte": "Fecha del dato"},
  "registro": {"archivo": "registro.xlsx", "hoja": "Decisiones", "id": "Código", "decision": "Decisión", "fecha": "Fecha", "responsable": "Responsable", "plazo": "Plazo", "estado": "Estado"},
  "puntos": [
    {"texto": "Las visitas llegaron a 320, sobre la meta", "indicador": "Visitas"},
    {"texto": "El local 2 abre el 1 de junio", "archivo": "correos.txt", "cita": "abrimos el local 2 el 1 de junio"}
  ],
  "riesgos": [{"texto": "...", "archivo": "...", "cita": "..."}],
  "rojos_explicados": {"Indicador": "por qué no va en los puntos"},
  "decisiones": [{
    "tema": "Cambiar la caldera", "contexto": "Falló dos veces", "archivo": "correos.txt", "cita": "la caldera falló dos veces",
    "fuentes": [{"archivo": "cotizacion.pdf", "cita": "Total $900.000"}],
    "opciones": [{"nombre": "Cambiarla", "a_favor": "...", "en_contra": "cuesta $900.000"}, {"nombre": "Repararla", "a_favor": "...", "en_contra": "...", "supuesto": true}],
    "recomendacion": "Cambiarla", "por_que": "...", "si_no_se_decide": "...", "decide": "Nombre", "antes_de": "15-05-2026"
  }],
  "cambios_registro": [
    {"id": "D-03", "estado": "Cumplida", "archivo": "correos.txt", "cita": "ya quedó instalado"},
    {"id": "D-04", "plazo": "20-05-2026", "archivo": "minuta.docx", "cita": "se aprueba extender al 20 de mayo"}
  ],
  "decisiones_nuevas": [{"decision": "...", "fecha": "06-05-2026", "responsable": "Ana Paz", "plazo": "13-05-2026", "archivo": "minuta.docx", "cita": "se acuerda ... lo ve Ana, en una semana"}],
  "preguntas": ["¿...?"]
}
```

- Indicadores: la columna `mejor` del archivo dice «mayor» o «menor», según si es bueno que suba o que baje. Verde, cumple la meta; amarillo, se aleja hasta `tolerancia_pct`; rojo, más; gris, falta el dato o no es de la semana. `corte` es opcional.
- Sin registro anterior, omite `registro`.
- Son tres `puntos`. Cada uno se apoya en un `indicador` o en una cita. Con `indicador` puedes sumar `fuentes`.
- `archivo` es el nombre que muestra `extraer`; `cita`, unas palabras copiadas tal cual de ese documento.
- Las cifras y fechas de un texto deben estar en su cita. Si hiciste una cuenta, explícala en `calculo`, con al menos cuatro palabras.
- Todo indicador en rojo debe aparecer en los puntos o en los riesgos, o en `rojos_explicados`.
- `estado` de cierre: «Cumplida» o «Anulada». `responsable` y `plazo` se omiten si nadie los dijo. Si la cita dice «mañana», «el lunes» o «en 10 días», el programa calcula la fecha desde `dicho_el` o, si falta, desde la fecha de la decisión.
- `antes_de` debe salir de una cita; si no, explica en `antes_de_segun` por qué ese día. `rojos_explicados` sale en el resumen.
- El vencimiento de algo (un seguro, un contrato) no es el plazo de una decisión si nadie lo dijo: va en los riesgos.
- Un cierre cuya frase dice «rechazó», «falta» o «propongo» pide `confirmada_por`.
- Si la cita suena a propuesta, el programa pide `confirmada_por`: quién confirmó que se decidió.
