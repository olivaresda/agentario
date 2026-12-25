# Formato de `matriz.json`

```json
{
  "titulo": "Licitación 000-00: nombre", "cierre": "22-01-2027",
  "requisitos": [
    {
      "id": "1", "archivo": "bases.pdf", "lugar": "p. 3",
      "cita": "El oferente deberá contar con resolución sanitaria vigente.",
      "tipo": "obligatorio", "estado": "cumple",
      "respuesta": "Contamos con la resolución N.º 000, vigente hasta 00-00-0000.",
      "fuente": "antecedentes.pdf, p. 2",
      "deja_fuera": false,
      "vigencia": {"vence": "30-06-2028"},
      "adjuntar": ["Copia de la resolución sanitaria"],
      "responsable": "", "plazo": "", "falta": ""
    }
  ],
  "claves": [{"tema": "Cierre de ofertas", "detalle": "22-01-2027, 15:00", "lugar": "p. 1"}],
  "preguntas": [{"pregunta": "¿Cuántos días de servicio se consideran?", "requisitos": "1, 10"}],
  "descartados": {"6": "Es el título de la sección"}
}
```

- `archivo` y `lugar`: iguales a los de `paginas.json`. En Word el lugar es un rango de párrafos, porque el archivo no guarda páginas.
- `cita`: textual. El programa ignora mayúsculas, tildes, signos y saltos de línea, pero no acepta paráfrasis. En páginas escaneadas no puede comprobarla y te las lista para que las revises a ojo.
- `tipo`: obligatorio, puntuable, administrativo o informativo. Una obligación del contrato futuro (multas, forma de pago) es informativa si no hay que responder nada ahora, pero anótala en `claves` si afecta el precio.
- `deja_fuera`: true solo si las bases dicen expresamente que incumplirlo hace inadmisible la oferta. No lo pongas por intuición: si crees que podría, dilo aparte.
- `vigencia`: `vence`, o bien `emitido` y `max_dias` si aceptan una antigüedad máxima. Se compara con el cierre, no con hoy.
- `adjuntar`: copias que hay que juntar, también de lo que ya se cumple.
- Las filas informativas no llevan estado.
- `estado`: cumple, parcial, no cumple o por definir. «cumple» y «parcial» exigen `fuente`; todo lo que no sea «cumple» exige `responsable`. Si no sabes el nombre, usa el cargo.
- `claves`: fechas, garantías, multas, presupuesto máximo y causales de exclusión.
- `descartados`: el número de la frase en `candidatos.json` y por qué no es un requisito. Para una página escaneada en blanco, usa «archivo.pdf, p. 7».
