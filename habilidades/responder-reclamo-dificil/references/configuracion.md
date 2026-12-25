# Formato de `caso.json`

```json
{
  "hechos": [
    {"id": "H1", "texto": "Pedido 4471 por $185.000, entrega pactada el 05-12-2026 a las 17:00", "fuente": "Sistema de pedidos"},
    {"id": "H2", "texto": "Llegó con 70 minutos de atraso", "fuente": "Guía 902 contra hora pactada"},
    {"id": "H3", "texto": "Dice que llamó tres veces", "fuente": "Reclamo", "estado": "solo lo dice el cliente"}
  ],
  "decision": {
    "texto": "Devolver $74.000 (40%) en 5 días hábiles desde que acepte",
    "motivo": "La torta se entregó y se consumió en parte",
    "aprobada_por": "Paula Méndez, administradora",
    "autorizado": ["Devolución de $74.000 a la misma tarjeta", "Disculpas por el atraso"]
  },
  "contacto": "Paula Méndez, +56 9 0000 0000",
  "puntos": [
    {"id": "P1", "texto": "Quiere la devolución total", "respuesta_en_borrador": "no podemos devolver el total"}
  ]
}
```

- `hechos`: un dato por hecho, con su fuente. `estado` se omite si está comprobado; si no, «solo lo dice el cliente», «contradicho» o «sin comprobar». El borrador no puede afirmar un dato que solo aparece en hechos sin comprobar.
- Las duraciones que calcules (como los 70 minutos) van como hecho, con la cuenta en la fuente.
- `puntos`: todo lo que el cliente pide o pregunta. `respuesta_en_borrador` es un trozo textual de la respuesta donde se contesta.
- `contacto`: nombre, teléfono y correo que irán en la firma.
- `decision.motivo`: por qué no se da todo lo que pidió. Si nadie te lo dijo, pregúntalo: no lo inventes.
- El programa compara fechas, días de la semana, horas, montos, porcentajes, plazos, teléfonos y números de tres o más cifras. Las cantidades («dos llamadas») las marca con REVISA si no están en los hechos. Un dato que da el cliente y no está comprobado puede ir si se presenta como suyo: «usted menciona dos horas».
- No entiende el sentido. Un número correcto en una frase equivocada pasa, y puede haber promesas que no reconozca: relee el texto completo.
