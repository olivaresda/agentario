# Sitio del libro: laexperienciaeselcodigo.com

Esta carpeta es el sitio completo de *La experiencia es el código*, publicado con Cloudflare Pages conectado a este repositorio.

Configuración del proyecto en Cloudflare Pages:

- Repositorio: `olivaresda/agentario`
- Rama de producción: `claude/gallant-euler-bv3tpp` (o `main` cuando se fusione)
- Comando de build: (vacío)
- Directorio de salida: `libro-sitio`

Incluye la medición de Agentario (`../libro/medicion-goatcounter.html`) al final de `index.html`.

## Compra del libro

- El precio y el link de Mercado Pago viven en `precio.js`. Cada etapa necesita su propio link, porque cobra un monto fijo. Si falta el link de una etapa, el sitio mantiene el precio anterior.
- `gracias.html` es la página de regreso del pago (`https://laexperienciaeselcodigo.com/gracias`). Se configura en cada link de Mercado Pago. Pide la dirección y la envía por correo con FormSubmit.
- La barra fija con «Ver un agente» y «Comprar el libro» está en `index.html` y en `capitulo-1/index.html`.
