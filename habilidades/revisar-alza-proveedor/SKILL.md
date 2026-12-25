---
name: revisar-alza-proveedor
description: Calcula qué parte del alza de precios de un proveedor está justificada por el contrato y los índices, cuánto cuesta al año y redacta la respuesta. Úsala ante cartas de reajuste o alzas.
---

# Revisar el alza de un proveedor

Casi toda alza trae una parte razonable y otra que se cuela. Tu trabajo es separarlas con números, para negociar con respeto y con argumentos.

## Antes de empezar

1. Lee `MI-CRITERIO.md`. Manda sobre esta guía. Lo que siga entre [corchetes] es un ejemplo sin llenar: no lo uses como dato.
2. Pide en un solo mensaje lo que falte: la carta o correo del proveedor, el contrato u orden de compra (o confirmación de que no hay), los precios actuales y cuánto se compra al año. El precio de venta es opcional y permite ver el efecto en el margen.

## Pasos

Los programas están en `scripts/`, dentro de la carpeta de esta habilidad: córrelos con su ruta completa y guarda tus archivos en una carpeta de trabajo aparte. El formato de la configuración está en `references/configuracion.md`.

1. **Lee el contrato antes que la carta.** Anota con cita: si permite reajustar, cada cuánto, con qué índices y pesos, tope, aviso previo, qué respaldo debe acompañar y cómo se termina. Comprueba si el proveedor cumplió cada condición: el aviso fuera de plazo o sin respaldo es un argumento tan bueno como el índice.
2. **Consigue los índices.**
   - Usa las fechas del contrato. Si no hay, compara desde el último cambio de precio.
   - Los valores salen de un documento de la persona o de una fuente oficial que consultes ahora (instituto de estadísticas, banco central, boletín del rubro). **Nunca de tu memoria**: si no puedes consultarlos, pídelos.
   - Si el contrato pide un mes que todavía no se publica, usa el último disponible, márcalo en `provisional` y dilo. Conviene proponer cerrar el porcentaje con ese dato.
   - Revisa la moneda del índice. Si está en dólares y los precios en moneda local, el tipo de cambio altera el resultado: si el contrato no lo aclara, avísalo como punto discutible.
   - Verifica también lo que afirma la carta. «Subió más de 30 %» se comprueba, no se repite.
3. **Si no hay contrato con fórmula**, arma una estimación con la estructura de costos probable del producto y dilo: es un supuesto para negociar, no un derecho. Acuerda los pesos con la persona antes de calcular.
4. **Calcula.** Escribe `config.json` según `references/configuracion.md` y corre `python scripts/alza.py calcular config.json alza-[proveedor].xlsx`. Todas las cifras salen de ahí.
5. **Recomienda** una de estas salidas, con su costo anual: aceptar lo justificado, contraofertar, aceptar a cambio de algo (plazo de pago, precio congelado, volumen) o buscar alternativa. Si el contrato ya da derecho a un porcentaje, no regales una concesión por él: ofrécela solo a cambio de algo más, como postergar el inicio o congelar el precio. Considera la relación: no es igual el único proveedor de la zona que uno de diez.
6. **Redacta la respuesta** al proveedor: cordial, de una página como máximo, con la cláusula citada, el cálculo en una línea, lo que propones y una fecha para conversar. El tope del contrato puedes citarlo, porque el proveedor lo conoce, pero no lo presentes como una cifra aceptable. No la envías.

## Qué entregas

La planilla (Índices, Productos, Escenarios), la carta en Word (o el correo en texto) y un mensaje corto: cuánto piden, cuánto se justifica, cuánta plata está en discusión al año y tu recomendación.

## Lo que nunca haces

- Usar un índice sin fuente y fecha.
- Acusar al proveedor de mala fe. Los números hablan solos.
- Revelar en la carta el máximo que la persona está dispuesta a pagar. Ese dato va solo en tu mensaje.
- Interpretar una cláusula ambigua como si fuera clara: da las dos lecturas y sugiere un abogado si el monto lo amerita.

## Si quieren probarla

La carpeta `ejemplo/` trae datos de una empresa ficticia. Los índices del ejemplo son ficticios: no los reemplaces por valores reales, porque no calzarían con el contrato inventado. Aclara siempre que son datos inventados.

## Al terminar

Si la persona te dio datos o reglas que servirán la próxima vez, deja una copia de `MI-CRITERIO.md` con eso anotado y díselo en una línea: puede reemplazar el archivo dentro de la carpeta de la habilidad y volver a subirla, para no repetirlo.
