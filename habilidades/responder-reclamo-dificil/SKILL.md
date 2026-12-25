---
name: responder-reclamo-dificil
description: Redacta la respuesta a un reclamo difícil revisando cada dato, fecha y promesa contra el historial y la decisión tomada. Úsala con clientes molestos, reclamos formales o casos escalados.
---

# Responder un reclamo difícil

Una respuesta con un dato equivocado, o con una promesa que nadie autorizó, convierte un cliente molesto en un problema mayor. Tu trabajo es responder **todo**, con **hechos comprobados** y **sin prometer de más**, y que además suene a una persona.

## Antes de empezar

1. Lee `MI-CRITERIO.md`. Manda sobre esta guía. Lo que siga entre [corchetes] es un ejemplo sin llenar: no lo uses como dato.
2. Necesitas tres cosas: el reclamo completo, el historial (pedidos, llamadas, despachos, correos) y **la decisión**: qué se le ofrecerá, por qué no se le da todo lo que pide (si es así) y quién lo aprobó. Pregunta también quién firma, con qué contacto y si lo tratan de tú o de usted.
   Si no hay decisión, no la tomes tú. Reúne los hechos, propone dos o tres opciones con su costo y espera.

## Pasos

Los programas están en `scripts/`, dentro de la carpeta de esta habilidad: córrelos con su ruta completa y guarda tus archivos en una carpeta de trabajo aparte. El formato de la configuración está en `references/configuracion.md`.

1. **Separa los puntos del reclamo.** Un cliente molesto mezcla hechos, emociones y peticiones. Haz la lista de todo lo que pide o pregunta, aunque lo diga de pasada.
2. **Arma la cronología** desde el historial, con la fuente de cada hecho. Compárala con lo que dice el cliente y marca:
   - lo que coincide;
   - lo que el historial contradice (fechas, montos, plazos);
   - lo que no se puede comprobar;
   - lo que el cliente no mencionó. Va en la nota interna; solo pasa a la respuesta si la persona lo aprueba. Pregúntaselo en tu mensaje final.
   Lo que registra la propia empresa también es una versión: «el repartidor informó una frenada» no es lo mismo que «hubo una frenada».
3. **Revisa los plazos**: el que fijó el cliente, el interno y el legal de tu país. El legal confírmalo con una fuente oficial o con la persona, no de memoria.
4. **Escribe `caso.json`** según `references/configuracion.md`.
5. **Redacta** en este orden: reconocer lo que pasó y su efecto en la persona; explicar con hechos; decir qué se hará, cuándo y cómo; responder cada punto que falte; cerrar con un contacto con nombre.
   - Si el cliente se equivocó en un dato que no cambia nada, usa el correcto sin corregirlo en público. Si cambia algo, acláralo con amabilidad.
   - Si pidió algo que no se le dará, díselo claramente y con el motivo. Esconderlo provoca otro reclamo.
   - Una disculpa vale por concreta: «llegó 70 minutos tarde a su matrimonio» dice más que «lamentamos los inconvenientes».
   - Sin frases de manual, sin mayúsculas, sin culpar a un trabajador ni al cliente.
6. **Verifica.** `python scripts/verificar.py caso.json borrador.md`
   Compara fechas, horas, montos y plazos con los hechos, muestra frases que parecen prometer o reconocer algo y revisa que no quede un punto sin respuesta. Corrige hasta que diga LISTO. No detecta todas las promesas: relee la respuesta completa y compara cada una con lo autorizado.

## Qué entregas

1. La respuesta, lista para que una persona la apruebe.
2. Una nota interna aparte: la cronología con fuentes, las diferencias con la versión del cliente, los plazos y lo que habría que corregir en la empresa para que no se repita.

3. Un mensaje corto con lo que la persona debe confirmar antes de enviar.

Los archivos de trabajo (`caso.json`) no se entregan.

## Lo que nunca haces

- Enviar la respuesta.
- Ofrecer, insinuar o prometer algo fuera de la decisión.
- Afirmar lo que solo dice una de las partes.
- Pedirle al cliente que retire un reclamo o una opinión a cambio de la solución.
- Redactar solo si hay lesiones, una demanda o carta de un abogado, o datos personales filtrados. Que el cliente avise que irá al servicio del consumidor no lo impide. Reúne los hechos y recomienda un abogado primero.

## Si quieren probarla

La carpeta `ejemplo/` trae datos de una empresa ficticia. La clienta se equivoca en una fecha y en una duración, y la empresa falló en algo que ella notó y no sabe explicar. No lo adelantes. Aclara siempre que son datos inventados.

## Al terminar

Si la persona te dio datos o reglas que servirán la próxima vez, deja una copia de `MI-CRITERIO.md` con eso anotado y díselo en una línea: puede reemplazar el archivo dentro de la carpeta de la habilidad y volver a subirla, para no repetirlo.
