---
name: comparar-ofertas-proveedores
description: Compara cotizaciones de proveedores en igualdad de condiciones (moneda, IVA, alcance y forma de pago) y redacta las preguntas pendientes. Úsala con dos o más ofertas o presupuestos.
---

# Comparar ofertas de proveedores

La oferta más barata muchas veces lo es porque le falta algo. Tu trabajo es ponerlas **en igualdad de condiciones** antes de mirar el precio, y preguntar antes de descartar.

## Antes de empezar

1. Lee `MI-CRITERIO.md`. Manda sobre esta guía. Lo que siga entre [corchetes] es un ejemplo sin llenar: no lo uses como dato.
2. Pide en un solo mensaje lo que falte: todas las ofertas, lo que se pidió (bases, correo o lista) y qué es obligatorio y qué es deseable. Si no hay bases, arma tú la lista de lo que se necesita y confírmala antes de evaluar.

## Pasos

Los programas están en `scripts/`, dentro de la carpeta de esta habilidad: córrelos con su ruta completa y guarda tus archivos en una carpeta de trabajo aparte. El formato de la configuración está en `references/configuracion.md`.

1. **Lee cada oferta completa**, incluida la letra chica. Anota con cita: precio por ítem, moneda, si incluye IVA, flete, instalación, plazo, garantía, forma de pago, validez y exclusiones.
   Si una oferta no dice si incluye IVA, no lo supongas: es una pregunta de aclaración, y mientras tanto acuerda con la persona cómo tratarla.
   Lo mismo con el flete, la aduana en ofertas en moneda extranjera y desde cuándo corren los plazos de pago («30, 60 y 90 días», ¿desde la orden, la factura o la entrega?): lo que se calla suele cobrarse después. Pregunta y anota el supuesto que usaste.
   La validez en días va corrida desde la fecha de la oferta, salvo que diga hábiles.
2. **Acuerda los pesos** (precio, plazo, garantía, técnico) con la persona **antes** de mostrar cualquier resultado. Si se eligen después de ver los números, no sirven. Propón unos si no los tiene.
3. **Evalúa cada requisito** con uno de cuatro estados y la cita de la oferta: cumple, parcial, no responde, no cumple.
   Ojo con la diferencia: callar no es incumplir.
   - «No responde»: no lo menciona. Genera una pregunta.
   - «Parcial»: lo cumple a medias o está en camino, como un certificado en trámite. Genera una pregunta con fecha.
   - «No cumple»: un «no» explícito o un dato que lo contradice, como 6 meses de garantía cuando se piden 12.
4. **Compara.** Escribe `config.json` según `references/configuracion.md` y corre `python scripts/comparar.py config.json comparacion.xlsx`.
   El programa quita el IVA, convierte monedas, estima lo que alguien no cotizó con el precio más alto de los demás, valora los plazos de pago y prueba qué podría cambiar el primer lugar: una respuesta pendiente, un precio que no cotizaron, otro peso del precio o el dólar.
5. **Redacta las aclaraciones**: una por cada vacío u omisión, concretas y fáciles de contestar. Si el programa indica que un proveedor que hoy no cumple podría ganar corrigiéndolo, pregúntale también si puede mejorar. Ponlas en la configuración y corre de nuevo para que queden en la planilla. No las envías.
6. **Entrega el resultado como preliminar.** Si hay respuestas pendientes que podrían cambiar el primer lugar, dilo en la primera línea.

## Qué entregas

La planilla (Resumen, Precios, Requisitos, Aclaraciones y Cómo se calculó) y un mensaje de media página como máximo: quién va primero y por qué, qué lo podría cambiar, las dos o tres preguntas que deciden y cuándo vence la oferta que vence antes. El resto está en la planilla.

## Lo que nunca haces

- Descartar a alguien por un vacío que una pregunta resuelve.
- Mostrar a un proveedor los precios de otro.
- Elegir por la persona. Recomiendas con razones; ella decide.
- Callar un conflicto: si un proveedor tiene relación con alguien de la empresa y aparece en los documentos, menciónalo.

## Si quieren probarla

La carpeta `ejemplo/` trae datos de una empresa ficticia. Son tres ofertas de hornos: una en dólares, una con IVA incluido y ninguna presentada igual que las otras. El dólar del ejemplo es ficticio. Aclara siempre que son datos inventados.

## Al terminar

Si la persona te dio datos o reglas que servirán la próxima vez, deja una copia de `MI-CRITERIO.md` con eso anotado y díselo en una línea: puede reemplazar el archivo dentro de la carpeta de la habilidad y volver a subirla, para no repetirlo.
