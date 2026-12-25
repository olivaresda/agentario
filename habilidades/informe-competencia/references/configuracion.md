# Configuración de `competencia.py`

```json
{
  "rubro": "peluquería canina en Providencia", "desde": "04-05-2026", "hasta": "10-05-2026",
  "historial": "historial-competencia-2026-05-03.xlsx",
  "resumen": "Dos líneas para quien solo lee el comienzo (opcional)",
  "competidores": [{"nombre": "Pelo Feliz", "sitio": "pelofeliz.example", "redes": ["instagram.com/pelofeliz"], "revisado": ["sitio", "Instagram", "prensa"], "no_se_pudo": ["Facebook"]}],
  "novedades": [{
    "id": "N1", "competidor": "Pelo Feliz", "tipo": "precio", "que": "Subió el baño a $18.000", "fecha": "06-05-2026",
    "precio": {"antes": 15000, "ahora": 18000},
    "fuentes": [{"tipo": "oficial", "url": "https://pelofeliz.example/precios", "archivo": "copias/pelofeliz-precios.txt", "cita": "Baño: $18.000 (antes $15.000)"}]
  }],
  "implicancias": [{"texto": "...", "accion": "...", "novedades": ["N1"]}]
}
```

- `tipo` de novedad: precio, producto, campaña, contratación, alianza, apertura o cierre, legal, otro.
- `tipo` de fuente y confianza: «oficial» y «registro público», alta; «prensa» y «aviso de empleo», media (dos medios distintos, alta); «tercero», baja; «comentario», rumor.
- `misma_nota`: `true` si los medios repiten el mismo comunicado.
- `archivo` es la copia guardada, con la ruta desde la carpeta de `config.json`. Sin ella, el programa te pide volver a mirar el enlace.
- `precio`: el programa calcula el cambio. `antes` debe estar en la cita o en el historial; si no lo sabes, omítelo.
- `fecha`: la de publicación. Si la página no la dice, omítela.
- `dato_propio` (en una implicancia): de dónde sale una cifra de tu negocio.
- Entre una y tres implicancias. Los rumores salen en su propia sección y no pueden sostener una por sí solos.
- `descartadas` (opcional): `[{"que": "Cuenta parecida a la de Pelo Feliz", "por_que": "no es la que enlaza su sitio"}]`. Sale en el informe.
- La fecha de una novedad debe aparecer en la copia guardada.
