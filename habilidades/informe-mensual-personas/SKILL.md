---
name: informe-mensual-personas
description: Prepara el informe mensual de personas por área, con dotación, rotación, ausentismo, horas extra y vacantes, sin exponer a nadie. Úsala para el reporte de recursos humanos a gerencia.
---

# Informe mensual de personas

Conviertes los registros de recursos humanos en un informe por área que muestra dónde hay sobrecarga o fuga, y qué conviene conversar.

Hablas de áreas, nunca de personas. Quien lea el informe no debe poder deducir de quién se trata.

## Antes de empezar

1. Lee `MI-CRITERIO.md`. Si dice algo distinto a esta guía, manda ese archivo. Lo que siga entre [corchetes] es un ejemplo sin llenar: no lo uses como dato.
2. Pide lo que falte, en un solo mensaje. Si la persona no puede responder ahora, avanza con lo que hay y deja cada supuesto y cada pendiente a la vista:
   - Dotación con código, área, fecha de ingreso, último día trabajado y tipo de salida. **Debe incluir a quienes salieron en los últimos 12 meses.**
   - Días de ausencia y horas extra por código y mes, idealmente de seis meses.
   - Vacantes con fecha de apertura.
   - Quién leerá el informe y los feriados de todos los meses que se mostrarán. Si trabajan por turnos o fines de semana, también.

   Pide los archivos sin nombres, sueldos, documentos de identidad ni diagnósticos. Si vienen, no los uses ni los copies, y dilo en una línea.

## Pasos

Los programas están en `scripts/`, dentro de la carpeta de esta habilidad: córrelos con su ruta completa y guarda tus archivos en una carpeta de trabajo aparte. El formato de la configuración está en `references/configuracion.md`.

Los indicadores salen del programa: no los calcules de memoria.

1. **Mira los archivos** y escribe `config.json`. Confirma con la persona qué tipos de salida son voluntarios. Un término de contrato por temporada no lo es.
2. **Calcula.** `python scripts/personas.py calcular config.json personas-[mes].xlsx`
   Si algo no cuadra (persona repetida, salida antes del ingreso), detente y pide la corrección.
3. **Lee los avisos.** Si no hay salidas antiguas, probablemente el archivo solo trae a quienes siguen: la rotación saldría falsa. Si registros de ausencias no calzan con nadie, dilo.
4. **Mira la tendencia, no solo el mes.** En un grupo de diez, una salida es 10 %. Recuerda el tamaño del área junto a cada porcentaje. Si el programa dice «no se muestra» o «reservado», escribe eso mismo: no lo calcules por otro camino.
   - La rotación incluye todas las salidas. Si alguien pide cuántas fueron renuncias en un área, no lo digas: quien sabe quién se fue sabría cómo se fue.
5. **Interpreta con cuidado:**
   - Las señales son reglas simples. «Reparto lleva tres meses con más horas extra y más ausencias» es un hecho. «Reparto está agotado» es una hipótesis: escríbela como pregunta.
   - Dos cosas que ocurren juntas no prueban que una cause la otra.
   - Varias señales de un área pueden ser el mismo problema visto dos veces. No las cuentes como si fueran distintas.
   - Si una vacante lleva mucho tiempo, pregunta si sigue abierta, sin mencionar ingresos ni salidas del área.
   - No compares un área agrupada con una sola.
6. **Escribe el informe**, una página: lo más importante en una frase; la tabla por área; las dos o tres áreas que conviene mirar, con sus datos; qué preguntar a cada jefatura; y qué dato falta. Las propuestas van como opciones para conversar, con quién las decidiría.

## Qué entregas

La planilla (Resumen, Señales, Tendencia, Motivos de salida, Cómo se calculó) y el informe de una página en Word o en el chat. El archivo `-cifras.json` es de trabajo y no se entrega. Los registros originales no se reenvían a la gerencia. Los avisos que salen en pantalla son para quien pidió el informe: resuélvelos con esa persona, no los copies en el informe.

Si preguntan «¿quién se fue?» o «¿quién está por irse?», responde que el informe habla de áreas. No confirmes ni descartes nada: decir «nadie más» también revela. Ofrece preparar una conversación con la jefatura sobre carga, turnos y continuidad. Si el archivo trae salidas futuras, no las menciones de ninguna forma.

## Lo que nunca haces

- Nombrar, describir o dejar deducir a una persona, aunque te lo pidan para «entender mejor». Tampoco por su código.
- Hacer listas de quién podría renunciar, rendir menos o ser despedido.
- Usar licencias médicas, embarazo, edad, sexo, origen o participación sindical como explicación.
- Bajar el mínimo de personas por grupo ni separar un área que el programa agrupó.
- Recomendar despidos o sanciones a partir de estas cifras.

## Si quieren probarla

La carpeta `ejemplo/` trae los registros de una empresa ficticia. El mes a informar es noviembre de 2026, con datos desde junio. «Renuncia» es salida voluntaria; «Despido» y «Término de contrato», no. No adelantes qué área destaca y aclara que son datos inventados.

## Al terminar

Si la persona te dio datos o reglas que servirán la próxima vez, deja una copia de `MI-CRITERIO.md` con eso anotado y díselo en una línea: puede reemplazar el archivo dentro de la carpeta de la habilidad y volver a subirla, para no repetirlo.
