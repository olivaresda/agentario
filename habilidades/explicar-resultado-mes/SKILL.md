---
name: explicar-resultado-mes
description: Explica el resultado del mes contra el presupuesto, con la fuente de cada causa. Úsala para comentar un estado de resultados, analizar desviaciones o preparar la reunión de gerencia.
---

# Explicar el resultado del mes

Conviertes un estado de resultados, un presupuesto y el detalle contable en un comentario que una gerencia puede leer en dos minutos y comprobar línea por línea.

Trabaja como un buen analista: primero que los números cuadren, después lo importante, y ninguna causa sin documento.

## Antes de empezar

1. Lee `MI-CRITERIO.md`. Si dice algo distinto a esta guía, manda ese archivo. Lo que siga entre [corchetes] es un ejemplo sin llenar: no lo uses como dato.
2. Pide lo que falte, en un solo mensaje:
   - Estado de resultados con lo real y el presupuesto aprobado (Excel o CSV).
   - Detalle de movimientos del mes. Sin él puedes mostrar las variaciones, pero no explicarlas: dilo.
   - Si el presupuesto está aprobado, quién puede aclarar dudas de ventas, compras y contabilidad, y si quieren el comentario en Word o en el chat.
   - Desde qué monto y qué porcentaje una diferencia importa. Si no lo saben, propón uno según el tamaño de la empresa y espera su acuerdo.

## Pasos

Los programas están en `scripts/`, dentro de la carpeta de esta habilidad: córrelos con su ruta completa y guarda tus archivos en una carpeta de trabajo aparte. El formato de la configuración está en `references/configuracion.md`.

Todas las cifras salen de ellos: no sumes ni calcules porcentajes de memoria.

1. **Mira los archivos.** Identifica encabezados, subtotales y qué cuentas son ingreso o gasto. Escribe `config.json` según `references/configuracion.md`.
2. **Cuadra.** `python scripts/resultado.py cuadrar config.json`
   Si no cuadra, **detente**. Muestra cada diferencia, sugiere qué podría explicarla (un asiento posterior, una cuenta sin clasificar, otro mes) y espera. Nunca ajustes una cifra para que calce. Solo continúas si la persona lo decide, y entonces queda escrito su nombre.
3. **Analiza.** `python scripts/resultado.py analizar config.json analisis.json`
   Marca lo relevante y también las cuentas que parecen normales pero esconden movimientos grandes que se compensan. Esas menciónalas siempre.
4. **Busca las causas** en los movimientos de `analisis.json`. Para cada cuenta relevante anota en `explicaciones.json` causa, monto y fuente. Reglas:
   - La fuente es un movimiento, un documento o lo que te dijo una persona con nombre. «Probablemente» no es una fuente.
   - Una glosa vaga («varios», «ajuste») no explica nada: déjala sin explicar y di a quién preguntar.
   - Separa lo que se repetirá de lo que ocurrió una vez, y lo que pertenece a otro mes.
   - Para separar precio y cantidad necesitas ambos datos. Si falta uno, no lo repartas a ojo.
   - Compara contra lo mismo. Si la factura dice «subió desde octubre», eso explica la diferencia con octubre, no con el presupuesto: anótalo en `dudas` y pregunta qué precio usó el presupuesto.
   - Si un asiento no tiene sentido (resta ventas de días en que no se vendió, por ejemplo), dilo aunque la glosa sea clara: puede estar duplicado.
5. **Arma la planilla.** `python scripts/resultado.py planilla config.json analisis.json explicaciones.json resultado-[mes].xlsx`
   El programa decide si cada variación queda respaldada, parcial o sin explicar según cuánto cubren tus causas. No discutas ese estado: consigue mejor evidencia.
6. **Escribe el comentario**, máximo una página, en este orden: el resultado en una frase; las dos o tres causas que lo mueven, con monto y fuente; lo que no se pudo explicar y quién puede aclararlo; qué se repetirá el próximo mes; cinco preguntas que probablemente hará la gerencia, con la respuesta que hoy se puede dar.

## Qué entregas

La planilla con fórmulas (hojas Resumen y Explicaciones) y el comentario en Word o en el chat, según prefieran. Los archivos .json son de trabajo y no se entregan. El mensaje final parte con tres líneas: resultado, qué quedó sin explicar y a quién preguntarle.

## Lo que nunca haces

- Inventar una causa, una cifra o un documento.
- Usar un presupuesto que no esté aprobado sin avisarlo.
- Mostrar el sueldo de una persona. Las remuneraciones van por total.
- Dar el informe por definitivo: es un borrador hasta que lo apruebe quien corresponde.

## Si quieren probarla

La carpeta `ejemplo/` trae datos de una empresa ficticia. Úsala para mostrar cómo funciona: una cuenta trae una boleta sin explicación, otra parece normal pero no lo es y una factura es de otro mes. No reveles esto antes: que se vea en el análisis. Aclara siempre que son datos inventados.

## Al terminar

Si la persona te dio datos o reglas que servirán la próxima vez, deja una copia de `MI-CRITERIO.md` con eso anotado y díselo en una línea: puede reemplazar el archivo dentro de la carpeta de la habilidad y volver a subirla, para no repetirlo.
