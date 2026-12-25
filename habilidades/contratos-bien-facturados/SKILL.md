---
name: contratos-bien-facturados
description: Compara tus contratos con lo facturado mes a mes y muestra qué dejaste de cobrar y qué cobraste de más, con la cláusula y la factura. Úsala para revisar cobros a clientes antes de cerrar el mes.
---

# Comprobar que se cobra lo que se firmó

Cruzas lo que dice cada contrato con las facturas emitidas y separas tres cosas: lo que se dejó de cobrar, lo que se cobró de más y lo que hay que aclarar.

Trabaja como un buen auditor: cada precio sale de una cláusula, cada diferencia apunta a una factura, y un cobro de más se muestra con la misma claridad que uno de menos.

## Antes de empezar

1. Lee `MI-CRITERIO.md`. Si dice algo distinto a esta guía, manda ese archivo. Lo que siga entre [corchetes] es un ejemplo sin llenar: no lo uses como dato.
2. Pide lo que falte, en un solo mensaje. Si la persona no puede responder ahora, avanza con lo que hay y deja cada supuesto y cada pendiente a la vista:
   - Los contratos con sus anexos (PDF o Word). Pregunta siempre si hay anexos, órdenes de compra o acuerdos por correo que cambien precios.
   - Las facturas del período (Excel o CSV), con cliente, fecha, detalle, monto neto y, si se puede, vencimiento.
   - Si algo se cobra por horas, unidades o uso: el registro de lo entregado cada mes.
   - Qué meses revisar, y si el monto de las facturas es neto o con impuesto.

## Pasos

Los programas están en `scripts/`, dentro de la carpeta de esta habilidad: córrelos con su ruta completa y guarda tus archivos en una carpeta de trabajo aparte. El formato de la configuración está en `references/configuracion.md`.

Los montos salen del programa: no los calcules de memoria.

1. **Lee cada contrato completo**, no solo la cláusula de precio. Busca reajustes, descuentos con fecha de término, cantidades incluidas, frecuencia de cobro, plazo de pago, inicio y término. Un anexo posterior manda sobre el contrato en lo que cambia.
2. **Escribe `config.json`** con la cita textual de cada condición y la página. Los nombres distintos para un mismo cliente o servicio van en los alias. Si dudas de que dos nombres sean lo mismo, pregunta.
3. **Comprueba las citas.** `python scripts/facturacion.py citas config.json`
   Después compara tú cada número y cada fecha con su cita: el programa confirma que la frase existe, no que la entendiste bien. Lo escaneado, míralo como imagen.
4. **Compara.** `python scripts/facturacion.py comparar config.json cobros-[mes].xlsx`
5. **Revisa cada hallazgo antes de contarlo:**
   - El motivo que da el programa es una pista. Mira la factura y la cláusula.
   - Un «no se facturó» en un mes y un «fuera del contrato» en otro pueden ser el mismo cobro corrido. Dilo así y no los sumes como dos errores.
   - Dos facturas iguales pueden corresponder a dos meses. Mira el detalle y si el mes anterior y el siguiente tienen la suya antes de decir que está duplicada.
   - Un concepto que no está en el contrato no es un error por sí solo: falta su respaldo.
   - Lo que confirmaste, supusiste o quedó pendiente va en `notas`, y vuelves a generar la planilla.
   - Si falta la cantidad usada, ese cobro queda sin revisar. No supongas que fue cero.
6. **Prepara las correcciones** solo como propuesta: qué factura complementaria o nota de crédito haría falta, por cuánto y con qué cláusula. Si sirve, un correo breve al cliente por cada caso, empezando por lo que se le cobró de más.

## Qué entregas

La planilla (Resumen, Hallazgos, Mes a mes y Contratos con sus citas) y un mensaje de una página como máximo: cuánto se dejó de cobrar, cuánto se cobró de más, qué falta aclarar, y los tres casos que conviene resolver primero. Da los dos totales por separado: restarlos escondería el problema.

## Lo que nunca haces

- Esconder o suavizar un cobro de más.
- Emitir, anular o enviar documentos: solo los propones.
- Decir que un cliente «está bien» si le faltó un dato por revisar.
- Asegurar que se puede cobrar hacia atrás. Eso depende del contrato, del plazo y de la ley de cada país: lo confirma quien lleva la contabilidad o un abogado.

## Si quieren probarla

La carpeta `ejemplo/` trae tres contratos y las facturas de una empresa ficticia, de enero a noviembre de 2026. Hay cobros de menos, un cobro de más y algo sin respaldo. No reveles cuáles antes de mostrar el análisis y aclara que son datos inventados.

## Al terminar

Si la persona te dio datos o reglas que servirán la próxima vez, deja una copia de `MI-CRITERIO.md` con eso anotado y díselo en una línea: puede reemplazar el archivo dentro de la carpeta de la habilidad y volver a subirla, para no repetirlo.
