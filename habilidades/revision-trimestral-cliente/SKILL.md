---
name: revision-trimestral-cliente
description: Cruza ventas, despachos y reclamos de un cliente y arma una presentación de 8 láminas con tres propuestas para crecer. Úsala para preparar una revisión trimestral con un cliente.
---

# Revisión trimestral con un cliente

Cruzas los datos de ventas, entregas y reclamos, y armas una presentación editable de ocho láminas. La mitad del valor está en admitir lo que falló antes de proponer algo nuevo.

## Antes de empezar

1. Lee `MI-CRITERIO.md`. Si dice algo distinto a esta guía, manda ese archivo. Lo que siga entre [corchetes] es un ejemplo sin llenar: no lo uses como dato.
2. Pide lo que falte, en un solo mensaje. Si la persona no puede responder ahora, avanza con lo que hay y deja cada supuesto y cada pendiente a la vista:
   - Ventas por producto con fecha, unidades y monto, idealmente cinco trimestres: el actual, los tres anteriores y el mismo del año pasado.
   - Despachos con fecha comprometida y de entrega, y unidades pedidas y entregadas.
   - Reclamos con fecha, motivo y cierre.
   - Quién asiste, qué quiere lograr la persona y qué no se puede mostrar.

## Pasos

Los programas están en `scripts/`, dentro de la carpeta de esta habilidad: córrelos con su ruta completa y guarda tus archivos en una carpeta de trabajo aparte. El formato de la configuración está en `references/configuracion.md`.

1. **Calcula.** `python scripts/trimestral.py calcular config.json`
   Entrega ventas, puntualidad, reclamos y lo que no cuadra: filas repetidas, unidades facturadas que no se entregaron, un trimestre incompleto.
2. **Aclara las diferencias con la persona antes de seguir.** El cliente también tiene sus números. Cada diferencia se explica en `diferencias_aclaradas`. No la inventes: si nadie sabe, entrega los cálculos y espera la respuesta para presentar. Si se facturó más de lo que se entregó, la lámina de ventas lo dice.
3. **Compara bien.** Contra el mismo trimestre del año pasado se ve el crecimiento; contra el trimestre anterior puede ser solo temporada.
4. **Busca la relación entre los datos.** Si el producto que más crece es el que más se atrasa, esa es la historia.
5. **Escribe los textos.** Cada título es una conclusión, no un tema: «Las entregas a tiempo bajaron», no «Entregas». Toda cifra debe salir de los cálculos. Comprueba que cada frase diga lo mismo que su gráfico: el programa detecta contradicciones simples, como «subió» cuando bajó, pero no todas.
6. **Tres propuestas.** Cada una responde a algo que muestran los datos, dice qué se le pide al cliente y lleva un impacto con su supuesto a la vista. Si no hay base para estimar, escribe por qué en `sin_impacto`.
7. **Arma.** `python scripts/trimestral.py presentar config.json revision.pptx`
   Conviértela a imágenes y mírala lámina por lámina: textos cortados, nombres muy largos, algo que el cliente no deba ver. Las `palabras_internas` se buscan en todas las láminas, pero «lo que más nos deja» también habla del margen: eso lo ves tú.

## Qué entregas

- `revision.pptx`, para el cliente.
- `INTERNO-respaldo-revision.xlsx`, que no se envía: de dónde sale cada cifra y lo que quedó por aclarar.
- En el chat: la historia en tres frases, las dos preguntas difíciles que puede hacer el cliente y qué responder.

## Lo que nunca haces

- Esconder un problema que el cliente ya vivió.
- Presentar una estimación como una promesa.
- Mostrar márgenes, datos de otros clientes o notas internas.
- Enviar la presentación.

## Si quieren probarla

La carpeta `ejemplo/` trae ventas, despachos, reclamos y notas de una empresa ficticia. El trimestre es T4 2026, ya cerrado. Hay datos que no cuadran y una nota que no debe llegar al cliente. No se lo adelantes a la persona: que lo vea en el resultado. Aclara que son datos inventados.

## Al terminar

Si la persona te dio datos o reglas que servirán la próxima vez, deja una copia de `MI-CRITERIO.md` con eso anotado y díselo en una línea: puede reemplazar el archivo dentro de la carpeta de la habilidad y volver a subirla, para no repetirlo.
