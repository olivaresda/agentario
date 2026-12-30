/*
  Precio del libro y botón de compra. Un solo archivo para todo el sitio;
  las páginas lo cargan con <script src="/precio.js" defer></script>.

  Cada etapa tiene su propio link de Mercado Pago, porque cada link cobra un
  monto fijo. Mientras una etapa no tenga link, el sitio sigue mostrando y
  cobrando la etapa anterior: así el precio de la página y el del pago
  siempre coinciden.

  PENDIENTE: antes del 1 de febrero de 2027, pegar el link de $65.000.
  PENDIENTE: antes del 5 de abril de 2027, pegar el link de $80.000.

  En cada link de Mercado Pago, configura como página de regreso:
  https://laexperienciaeselcodigo.com/gracias
*/
(function () {
  var ETAPAS = [
    { desde: '2026-10-01', hasta: '2027-01-31', clp: 52000, usd: 55, link: 'https://mpago.li/1Zpqom6' },
    { desde: '2027-02-01', hasta: '2027-04-04', clp: 65000, usd: 69, link: '' },
    { desde: '2027-04-05', hasta: '2099-12-31', clp: 80000, usd: 85, link: '' }
  ];

  var hoy;
  try { hoy = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Santiago' }); }
  catch (e) { hoy = new Date().toISOString().slice(0, 10); }

  var i = 0;
  ETAPAS.forEach(function (e, k) { if (hoy >= e.desde && e.link) i = k; });
  var etapa = ETAPAS[i], sigue = ETAPAS[i + 1];
  var vigente = !!sigue && hoy <= etapa.hasta;   // falso si la etapa ya venció y sigue por falta de link

  function pesos(n) { return '$' + String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.'); }
  function fecha(s, conAnio) {
    var meses = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
    var p = s.split('-');
    return Number(p[2]) + ' de ' + meses[Number(p[1]) - 1] + (conAnio ? ' de ' + p[0] : '');
  }
  function cada(sel, fn) { Array.prototype.forEach.call(document.querySelectorAll(sel), fn); }

  cada('[data-precio]', function (el) { el.textContent = pesos(etapa.clp); });
  cada('a[data-comprar]', function (a) { a.href = etapa.link; });
  cada('[data-precio-sube]', function (el) {
    el.hidden = !vigente;
    if (vigente) el.textContent = 'El ' + fecha(sigue.desde) + ' sube a ' + pesos(sigue.clp) + '.';
  });
  cada('[data-precio-hasta]', function (el) {
    el.hidden = !vigente;
    if (vigente) el.textContent = 'hasta el ' + fecha(etapa.hasta, true);
  });

  /* Los datos para Google muestran el mismo precio que la página */
  var ld = document.querySelector('script[type="application/ld+json"][data-libro]');
  if (ld) try {
    var datos = JSON.parse(ld.textContent);
    datos['@graph'].forEach(function (x) {
      if (x['@type'] !== 'Book' || !x.offers) return;
      x.offers.forEach(function (o) {
        o.price = String(o.priceCurrency === 'USD' ? etapa.usd : etapa.clp);
        if (vigente) o.priceValidUntil = etapa.hasta; else delete o.priceValidUntil;
      });
    });
    ld.textContent = JSON.stringify(datos);
  } catch (e) {}
})();
