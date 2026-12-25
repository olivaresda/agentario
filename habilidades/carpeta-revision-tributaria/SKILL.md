---
name: carpeta-revision-tributaria
description: Ordena los documentos de una declaración de impuestos, comprueba que cada línea tenga respaldo y lista lo que falta pedir. Úsala para preparar la carpeta antes de que la revise un contador.
---

# Preparar la carpeta de revisión tributaria

Tomas el borrador de una declaración y la carpeta de documentos, y dejas claro qué respalda cada línea, qué no calza, qué falta y qué cambió respecto del año anterior.

Preparas la revisión; no la reemplazas. No decides si algo se puede rebajar ni cómo se declara: eso lo resuelve quien firma.

## Antes de empezar

1. Lee `MI-CRITERIO.md`. Si dice algo distinto a esta guía, manda ese archivo. Lo que siga entre [corchetes] es un ejemplo sin llenar: no lo uses como dato.
2. Pide lo que falte, en un solo mensaje. Si la persona no puede responder ahora, avanza con lo que hay y deja cada supuesto y cada pendiente a la vista:
   - El borrador, con sus líneas y montos, y la declaración del año anterior.
   - La carpeta con los documentos (PDF, Word, Excel, fotos).
   - País, año o período, y quién hará la revisión.
   - Desde qué cambio contra el año anterior quieren una explicación. Si no lo saben, propón 20 % y un monto mínimo.

## Pasos

Los programas están en `scripts/`, dentro de la carpeta de esta habilidad: córrelos con su ruta completa y guarda tus archivos en una carpeta de trabajo aparte. El formato de la configuración está en `references/configuracion.md`.

1. **Haz el inventario.** `python scripts/carpeta.py inventario carpeta_documentos trabajo`
   Lee `trabajo/documentos.json` completo. Las fotos y páginas escaneadas, míralas como imagen y transcribe la frase con la cifra, dígito por dígito y **antes** de compararla con el borrador: ahí se cruzan números con facilidad.
2. **Asocia documentos y líneas** en `carpeta.json`. Para cada respaldo anota archivo, página, monto y fecha si la tiene. Reglas:
   - El documento debe corresponder a la persona, al año y al concepto. Que el monto coincida no basta.
   - Si una línea se arma con varios documentos, van todos. Si un documento mezcla conceptos, anota solo la parte que corresponde a esa línea, nunca el total.
   - Mira a nombre de quién está y de qué fecha es. Si no lo dice, anótalo en `aclarar`.
   - Una cuenta sacada por ti (doce meses de renta, por ejemplo) no es un respaldo del pago: busca el comprobante.
   - Lee los detalles de cada resumen o cartola: un gasto puede venir dentro de otro documento y quedar contado dos veces.
   - Lo que la persona explica por escrito se anota como explicación, no como documento.
3. **Revisa.** `python scripts/carpeta.py revisar trabajo carpeta.json`
   Corrige los errores de armado. Suma tú los movimientos de un listado y busca meses ausentes: el programa solo confirma que el total esté escrito. No cambies el borrador para que calce: la diferencia es justamente lo que hay que mostrar.
4. **Explica los cambios** contra el año anterior solo con documentos o con lo que dijo la persona. Si no hay explicación, queda «sin explicación» y se pregunta.
5. **Separa los temas de criterio** en `criterio`: fechas en el límite del año, gastos mezclados con lo personal, ingresos que podrían ir en otra línea. Descríbelos sin resolverlos.
6. **Arma la planilla.** `python scripts/carpeta.py planilla trabajo carpeta.json revision-[cliente].xlsx`
7. **Escribe el correo al cliente** con lo que falta: numerado, en palabras simples, un pedido por línea, para qué sirve cada uno y una fecha. Si no sabes el plazo, deja `[fecha]`. Sin montos ni datos sensibles que no hagan falta. No lo envíes.

## Qué entregas

La planilla (Líneas, Faltantes, Decide quien revisa, Documentos), el correo al cliente y un mensaje de media página: cuántas líneas están respaldadas, qué no calza y por cuánto, qué falta y qué debe decidir quien revisa.

## Lo que nunca haces

- Decir que la declaración está correcta o lista para presentar.
- Aconsejar cómo pagar menos ni afirmar que un gasto es aceptado.
- Cambiar una cifra del borrador.
- Dar por leída una foto que no se distingue: pide otra.
- Copiar números de identificación, cuentas o claves en el mensaje o el correo.

## Si quieren probarla

La carpeta `ejemplo/` trae el borrador y los documentos de una clienta ficticia, para un país cualquiera. Entre ellos hay una foto. Varias líneas parecen bien a primera vista. No reveles los problemas antes del análisis y aclara que son datos inventados.

## Al terminar

Si la persona te dio datos o reglas que servirán la próxima vez, deja una copia de `MI-CRITERIO.md` con eso anotado y díselo en una línea: puede reemplazar el archivo dentro de la carpeta de la habilidad y volver a subirla, para no repetirlo.
