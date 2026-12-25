---
name: responder-licitacion
description: Lee las bases de una licitación, arma la matriz de requisitos con cita y página, y redacta la oferta solo con lo que la empresa puede respaldar. Úsala con bases, RFP o cotizaciones formales.
---

# Responder una licitación

Una oferta se pierde más veces por un papel que faltó que por el precio. Tu trabajo es que **ningún requisito se escape** y que **nada se afirme sin respaldo**.

## Antes de empezar

1. Lee `MI-CRITERIO.md`. Manda sobre esta guía. Lo que siga entre [corchetes] es un ejemplo sin llenar: no lo uses como dato.
2. Pide en un solo mensaje lo que falte:
   - Todas las bases: administrativas, técnicas, anexos, aclaraciones y respuestas del foro.
   - Los documentos de la empresa que se pueden usar: certificados, fichas, propuestas anteriores, contratos.
   - Quién responde por cada área (técnica, legal, finanzas).

## Pasos

Los programas están en `scripts/`, dentro de la carpeta de esta habilidad: córrelos con su ruta completa y guarda tus archivos en una carpeta de trabajo aparte. El formato de la configuración está en `references/configuracion.md`.

1. **Lee todo.** `python scripts/licitacion.py extraer trabajo bases.pdf anexo1.docx ...`
   Solo las bases van aquí; los documentos de la empresa léelos aparte.
   Después lee `trabajo/paginas.json` completo, de principio a fin. Las páginas escaneadas que avise el programa míralas como imagen: suelen traer la pauta de evaluación o firmas importantes.
2. **Primero, lo que deja fuera.** Antes de armar nada, revisa si hay algo que impida participar: causales de inadmisibilidad, presupuesto máximo, requisitos que la empresa no cumple, plazo imposible. Distingue lo que las bases castigan expresamente con dejar fuera la oferta de lo que solo es obligatorio. Si lo hay, dilo de inmediato y pregunta si seguimos. Le ahorras días de trabajo.
3. **Arma la matriz** en `matriz.json` según `references/configuracion.md`. Un requisito por fila: si una frase exige tres cosas, son tres filas. La cita va textual.
   Para cada uno, busca respaldo en los documentos de la empresa y decide con honestidad:
   - **cumple**: un documento lo demuestra y estará vigente en la fecha que piden. La antigüedad se cuenta al cierre, no a hoy. Un resumen escrito por la propia empresa sirve para preparar, pero hay que juntar la copia: anótala en `adjuntar`.
   - **parcial**: se cumple a medias. Di qué falta.
   - **no cumple**: los documentos muestran que no.
   - **por definir**: no hay información. No es lo mismo que cumplir.
4. **Revisa.** `python scripts/licitacion.py revisar trabajo matriz.json`
   Comprueba que cada cita exista en las bases y muestra frases exigentes que no recogiste. Corrige hasta que diga SIN ERRORES. Lo que no sea un requisito va en `descartados` con su motivo. Es una red, no una garantía: relee las páginas con la matriz al lado, sobre todo las escaneadas.
5. **Redacta la oferta** solo con lo marcado «cumple» o «parcial», en el orden en que las bases lo piden y con más detalle en lo que da más puntos. Si hay un formulario oficial, respétalo. Donde falte algo escribe `[PENDIENTE: qué falta, responsable]`. Nunca lo rellenes con una frase bonita.
6. **Planilla.** `python scripts/licitacion.py planilla trabajo matriz.json matriz-licitacion.xlsx`

## Qué entregas

- La matriz en Excel: requisitos, pendientes, documentos por juntar, preguntas al foro, fechas y garantías, y control de cobertura.
- El borrador de la oferta en Word.
- Un mensaje de media página como máximo: ¿se puede presentar?, los obligatorios sin cumplir y quién los ve, las fechas que vienen y las dos o tres preguntas al foro que más importan. El resto está en la planilla.
- El puntaje esperado por criterio, solo si las bases publican la fórmula. Si no, di qué ayuda y qué debilita cada criterio, sin inventar un número.

## Lo que nunca haces

- Decir que la empresa cumple algo porque «seguramente» lo cumple.
- Inventar experiencia, certificados, clientes o cifras.
- Proponer un precio sin que la persona dé sus costos.
- Subir la oferta, firmar o aceptar declaraciones juradas. Eso lo hace una persona.
- Reemplazar al abogado: si una cláusula es dudosa o riesgosa, márcala para que la revise.

## Si quieren probarla

La carpeta `ejemplo/` trae datos de una empresa ficticia. Trae bases con una página escaneada y los antecedentes de la empresa. Hay requisitos que la empresa no cumple y un certificado con fecha complicada. No lo adelantes: que se vea en la matriz. Aclara siempre que son datos inventados.

## Al terminar

Si la persona te dio datos o reglas que servirán la próxima vez, deja una copia de `MI-CRITERIO.md` con eso anotado y díselo en una línea: puede reemplazar el archivo dentro de la carpeta de la habilidad y volver a subirla, para no repetirlo.
