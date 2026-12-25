# Configuración de `avance.py`

```json
{
  "proyecto": "Mudanza de oficina", "hoy": "08-05-2026",
  "plan": {"archivo": "plan-hoy.xlsx", "hoja": "Plan", "id": "N°", "hito": "Hito", "responsable": "Encargado", "inicio": "Inicio", "base": "Fecha comprometida", "actual": "Fecha estimada", "avance": "%", "estado": "Color", "depende": "Depende de", "actualizado": "Última actualización"},
  "plan_anterior": {"archivo": "plan-semana-pasada.xlsx", "id": "N°", "hito": "Hito", "responsable": "Encargado", "base": "Fecha comprometida", "actual": "Fecha estimada", "avance": "%"},
  "reglas": {"dias_rojo": 5, "dias_sin_noticia": 7, "puntos_atraso": 20},
  "hechos": [
    {"hito": "3", "texto": "El cableado termina el 20 de mayo", "dice_fecha": "20-05-2026", "archivo": "correos.txt", "cita": "el cableado queda listo el 20 de mayo"},
    {"hito": "5", "tipo": "bloqueo", "texto": "Falta la firma del arriendo", "archivo": "minuta.docx", "cita": "sin la firma no entregan las llaves"}
  ],
  "escalar": [{"hito": "5", "a_quien": "Nombre", "que_se_pide": "Firmar el arriendo", "antes_de": "11-05-2026"}],
  "sin_escalar": {"3": "por qué no hace falta"},
  "decisiones": [{"texto": "Elegir proveedor de mudanza", "archivo": "correos.txt", "cita": "falta elegir entre los dos"}],
  "preguntas": [{"a": "Nombre", "hito": "3", "texto": "¿...?"}],
  "resumen": "Hasta 70 palabras. Nombra al menos un hito en rojo."
}
```

- En `plan`, los valores son los encabezados del archivo. Obligatorios: `id`, `hito`, `responsable`, `base` y `avance`. Si el avance viene como 0,8 en vez de 80, agrega `"avance_en": "fraccion"`.
- `base` es la fecha comprometida al comienzo; `actual`, la que se espera hoy.
- Si la planilla cambió la fecha original respecto de la semana anterior, el atraso se mide contra la antigua. Si alguien lo aprobó, anótalo: `"base_aprobada": {"3": "Nombre, 4 de mayo"}`.
- `depende`: códigos separados por coma.
- Un hecho puede hablar de un hito que salió del plan esta semana.
- `sin_escalar` aparece en el informe: explica el motivo.
- `archivo` es el nombre que muestra `extraer`; `cita`, unas palabras copiadas tal cual de ese documento.
- Las cifras y fechas de un texto deben estar en su cita. Si hiciste una cuenta, explícala en `calculo`, con al menos cuatro palabras.
- `tipo` de un hecho: «bloqueo» (rojo) o «contradice» (amarillo; rojo si el hito figura terminado). Sin tipo, solo informa. Si la cita dice «mañana», «el lunes» o «en 10 días», el programa calcula la fecha desde `dicho_el` o, si falta, desde `hoy`.
- Rojo: fecha vencida, más de `dias_rojo` días tarde o bloqueado. Amarillo: menos días tarde, sin noticias, avance bajo o depende de algo en riesgo.
