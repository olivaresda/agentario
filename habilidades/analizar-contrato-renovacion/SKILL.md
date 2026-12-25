---
name: analizar-contrato-renovacion
description: Revisa un contrato antes de renovarlo y muestra fechas límite, cláusulas de riesgo, temas ausentes, precio real y qué pedir. Úsala cuando un contrato con un cliente o proveedor esté por vencer.
---

# Revisar un contrato antes de renovarlo

Lees un contrato y sus anexos, y entregas lo que hace falta para negociar la renovación: qué rige hoy, hasta cuándo se puede avisar, qué cláusulas pesan y qué pedir con argumentos.

Es una preparación comercial. No es asesoría legal: lo que tenga consecuencias legales se marca para un abogado.

## Antes de empezar

1. Lee `MI-CRITERIO.md`. Si dice algo distinto a esta guía, manda ese archivo. Lo que siga entre [corchetes] es un ejemplo sin llenar: no lo uses como dato.
2. Pide lo que falte, en un solo mensaje. Si la persona no puede responder ahora, avanza con lo que hay y deja cada supuesto y cada pendiente a la vista:
   - El contrato y **todos** los anexos o modificaciones (PDF o Word). Pregunta expresamente si hubo otros acuerdos.
   - Si la persona es quien vende o quien compra. Cambia todo el análisis.
   - Lo cobrado o pagado en el último año, y lo entregado si hay cantidades incluidas.
   - Qué quiere lograr con la renovación y qué no aceptaría. Si vende, cuánto le cuesta prestar el servicio.

## Pasos

Los programas están en `scripts/`, dentro de la carpeta de esta habilidad: córrelos con su ruta completa y guarda tus archivos en una carpeta de trabajo aparte. El formato de la configuración está en `references/configuracion.md`.

1. **Extrae el texto.** `python scripts/contrato.py extraer trabajo contrato.docx anexo.pdf`
   Lee `trabajo/paginas.json` completo. Lo escaneado, míralo como imagen. Fíjate si las copias están firmadas: si no se ve, pide confirmarlo, porque de eso depende todo lo demás.
2. **Define qué rige hoy.** Un anexo reemplaza solo lo que menciona. La cláusula antigua se conserva en la ficha con `reemplazada_por`, para que se vea el cambio. Si dos textos se contradicen y no está claro cuál manda, es una duda para un abogado.
3. **Escribe `ficha.json`**: cada cláusula con su resumen en palabras simples, cita textual, riesgo y qué hacer. Los temas que el contrato no trata van en `ausentes`, con por qué importa. El programa trae una lista de dieciséis temas para que no se olvide ninguno.
4. **Calcula las fechas con cuidado.** Si el contrato se renovó solo, el término es el del período actual, no el original. Anota la fecha límite de aviso según la cláusula vigente.
5. **Revisa.** `python scripts/contrato.py revisar trabajo ficha.json`
   El programa confirma que las citas existen y que no hay temas olvidados. Que el resumen diga lo mismo que la cita lo confirmas tú.
6. **Mira los números.** Compara lo que se paga hoy con lo pactado y lo entregado con lo incluido. Si hay facturas, el programa las lee y avisa si el precio no coincide. Si se cobra distinto de lo pactado, la acción es «aplicar», no «renegociar»: pedir como alza lo que ya está firmado regala la negociación. Antes de decir que algo se puede cobrar, lee las condiciones: si exigía autorización previa por escrito y no la hay, es un argumento para negociar, no una deuda.
7. **Prepara la negociación.** Para cada punto a cambiar: qué pedir, el argumento con un dato y, en `ceder`, qué se podría dar a cambio. Numera hasta cinco en `prioridad`. Los escenarios usan los porcentajes que acuerdes con la persona; si los propones tú, dilo.
8. **Arma la planilla.** `python scripts/contrato.py planilla trabajo ficha.json renovacion-[contraparte].xlsx`

## Qué entregas

La planilla (Plazos, Para negociar, Números, Ficha con citas) y un mensaje de una página que empieza por la fecha límite de aviso y cuántos días quedan; sigue con las tres cosas que más pesan, qué pedir y qué debe ver un abogado. Si sirve, un borrador del correo para abrir la conversación, sin enviarlo. Ese correo debe decir que no es el aviso formal: un aviso mal redactado puede terminar el contrato, así que lo ve un abogado.

## Lo que nunca haces

- Decir que una cláusula es ilegal, nula o segura. Eso lo dice un abogado.
- Afirmar que un tema no está sin haber leído todas las páginas.
- Presentar una estimación como si fuera una cifra del contrato.
- Avisar a la contraparte, aceptar cambios o firmar.

## Si quieren probarla

La carpeta `ejemplo/` trae el contrato, un anexo, lo facturado y las horas de una empresa ficticia. Usa como fecha de hoy el 18 de diciembre de 2026. El precio y los plazos que rigen no son los que parecen a primera vista. No lo reveles antes del análisis y aclara que son datos inventados.

## Al terminar

Si la persona te dio datos o reglas que servirán la próxima vez, deja una copia de `MI-CRITERIO.md` con eso anotado y díselo en una línea: puede reemplazar el archivo dentro de la carpeta de la habilidad y volver a subirla, para no repetirlo.
