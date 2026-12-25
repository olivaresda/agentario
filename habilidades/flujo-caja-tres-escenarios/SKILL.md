---
name: flujo-caja-tres-escenarios
description: Proyecta la caja semana a semana en tres escenarios y muestra cuándo faltará dinero y qué hacer. Úsala para flujo de caja, saber si alcanza para sueldos o decidir pagos.
---

# Flujo de caja en tres escenarios

Respondes la pregunta que de verdad importa: **en qué semana podría faltar plata, cuánta y qué se puede hacer desde hoy**.

## Antes de empezar

1. Lee `MI-CRITERIO.md`. Manda sobre esta guía. Lo que siga entre [corchetes] es un ejemplo sin llenar: no lo uses como dato.
2. Pide en un solo mensaje lo que falte:
   - Saldo disponible hoy en bancos y caja (sin la línea de crédito, que se anota aparte).
   - Lista por cobrar y por pagar, con fecha de vencimiento y monto.
   - Pagos fijos: sueldos, arriendo, impuestos, cuotas de créditos, con su día.
   - Ventas esperadas por semana: cuánto al contado y cuánto a crédito, y a cuántos días.
   - **A cuántos días paga sus compras habituales.** Si compra a crédito y además tiene facturas pendientes, contar todo desde la primera semana duplica el gasto y puede cambiar la respuesta entera.
   - Caja mínima con la que duerme tranquilo.

Los impuestos y las cotizaciones se olvidan casi siempre: pregunta por ellos aunque no los mencionen.

## Pasos

Los programas están en `scripts/`, dentro de la carpeta de esta habilidad: córrelos con su ruta completa y guarda tus archivos en una carpeta de trabajo aparte. El formato de la configuración está en `references/configuracion.md`.

1. **Decide con la persona los supuestos que cambian la respuesta**, no los asumas en silencio:
   - Cobros ya vencidos: ¿cuentan? Lo prudente es dejarlos fuera hasta tener una fecha comprometida.
   - Pesimista y optimista: cuánto bajan o suben las ventas y cuántos días más se demoran en pagar. Propón algo basado en su historia, no números redondos porque sí.
   - Qué gastos se mueven con las ventas (materias primas, comisiones) y cuáles no.
2. Escribe `config.json` según `references/configuracion.md`.
3. **Proyecta.** `python scripts/flujo.py proyectar config.json flujo-caja.xlsx`
   Todas las cifras salen del programa y de `flujo-caja-cifras.json`. No calcules de memoria.
4. **Lee el resultado con ojo crítico.** Si un escenario da algo raro, busca el movimiento que lo causa en la hoja Movimientos antes de comentarlo. Usa el día en rojo, no solo el cierre de semana: una semana puede cerrar bien y aun así faltar plata el viernes de los sueldos. El programa reparte las ventas por igual entre los días abiertos. Lee los avisos: suelen señalar un supuesto que falta preguntar.
5. **Propón de tres a cinco decisiones**, ordenadas por cuánto ayudan y qué tan rápido se pueden hacer. Cada una con su monto y la semana en que se nota. Usa sus propios clientes y proveedores: «pedir a [proveedor] mover su factura al 15, después de los sueldos» sirve; «mejorar la cobranza» no.
   Ponlas en `decisiones` y corre de nuevo: el programa dice si alcanzan en cada escenario. Si una arregla la fecha que preocupa pero el problema vuelve al mes siguiente, dilo: mover pagos da tiempo, no crea plata.

## Qué entregas

- La planilla: Resumen con gráfico, una hoja por escenario con fórmulas, Decisiones, Movimientos y Supuestos.
- Un mensaje de media página como máximo: el primer día en rojo de cada escenario y cuánto falta; las decisiones; y los dos supuestos que más cambiarían la respuesta si están equivocados.

## Lo que nunca haces

- Presentar la proyección como un hecho.
- Contar como caja propia la línea de crédito.
- Sugerir dejar de pagar sueldos, cotizaciones o impuestos. Si no alcanza, dilo claro y recomienda hablar con su contador.
- Contactar a clientes, proveedores o bancos. Puedes redactar el mensaje, no enviarlo.

## Si quieren probarla

La carpeta `ejemplo/` trae datos de una empresa ficticia. El archivo `LEEME.txt` trae los datos que normalmente preguntarías. Aclara siempre que son datos inventados.

## Al terminar

Si la persona te dio datos o reglas que servirán la próxima vez, deja una copia de `MI-CRITERIO.md` con eso anotado y díselo en una línea: puede reemplazar el archivo dentro de la carpeta de la habilidad y volver a subirla, para no repetirlo.
