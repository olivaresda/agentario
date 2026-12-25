"""Ordena los avisos de despachos con problemas por plazo y revisa que cada respuesta respete la política.

  python bandeja.py revisar  config.json
  python bandeja.py planilla config.json salida.xlsx
"""
import datetime as dt
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal

from planillas import Libro, Problema, corre, fecha, lee_config, normal, pesos, tabla
from textos import coincide, datos

D = lambda x: Decimal(str(x))
CERO = Decimal(0)
DINERO = r"devolv\w+|devuelv\w+|devoluci\w+|reembols\w+|reintegr\w+|descuent\w+|compens\w+|bonific\w+|gratis|sin (?:costo|cargo)|rep(?:on|us|os)\w+|nota de credito|dinero|plata|pag(?:o|ar|amos|aremos)|transferi\w+|transferenc\w+|deposit\w+|abon\w+"
FUERTE = re.compile(rf"\b(?:{DINERO})\b")
OFRECE = re.compile(rf"\b(?:{DINERO}|garantiz\w+|asegur\w+|sin falta|promet\w+|llegar?a|llega|manana|hoy|antes de\w*|a mas tardar|aprobad\w+|\w+[aei]re(?:mos)?)\b")
# señales típicas de fraude en el texto de un aviso
ALERTA = re.compile(r"(?:nueva|otra|distinta|esta|siguiente) cuenta|cuenta (?:nueva|distinta|bancaria)|datos bancarios|cambi\w+ (?:de|la) cuenta|no (?:hace falta|es necesario|deben?|tienen que) (?:que )?(?:confirm|llam|verific)\w+|no (?:nos )?llam\w+|sin (?:confirmar|llamar|verificar)")
# respuesta fija para un caso sospechoso: no se deja a la redacción de nadie
RECEPCION = "Hola:\n\nRecibimos su mensaje{}. Lo estamos revisando y le escribiremos por los datos de contacto que ya tenemos registrados.\n\n{}"


def plazo_texto(h):
    m = round(abs(h) * 60)
    t = f"{m} minutos" if m < 60 else f"{m // 60} h" + (f" {m % 60} min" if m % 60 else "")
    return f"venció hace {t} de atención" if h < 0 else f"quedan {t} de atención"


def hora(t, por_defecto="00:00"):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})(?::\d{2})?", str(t or por_defecto).strip())
    if not m or int(m[1]) > 23 or int(m[2]) > 59:
        raise Problema(f"no pude leer «{t}» como hora")
    return dt.time(int(m[1]), int(m[2]))


def momento(txt):
    d, _, h = str(txt).strip().partition(" ")
    return dt.datetime.combine(fecha(d), hora(h or None))


class Horario:
    def __init__(self, c, feriados):
        self.a, self.b = hora(c.get("desde", "09:00")), hora(c.get("hasta", "18:00"))
        self.dias, self.feriados = set(c.get("dias", [1, 2, 3, 4, 5])), feriados
        if self.a >= self.b:
            raise Problema("el horario de atención termina antes de empezar")

    def abre(self, d):
        return d.isoweekday() in self.dias and d not in self.feriados

    def suma(self, t, horas):
        """Suma horas de atención: lo que llega de noche o en feriado empieza a contar al abrir."""
        resta = dt.timedelta(hours=float(horas))
        for _ in range(4000):
            ini, fin = dt.datetime.combine(t.date(), self.a), dt.datetime.combine(t.date(), self.b)
            if self.abre(t.date()) and t < fin:
                t = max(t, ini)
                if t + resta <= fin:
                    return t + resta
                resta -= fin - t
            t = dt.datetime.combine(t.date() + dt.timedelta(1), self.a)
        raise Problema("no pude calcular el plazo; revisa el horario y los feriados")

    def entre(self, t1, t2):
        if t2 < t1:
            return -self.entre(t2, t1)
        total, d = dt.timedelta(), t1.date()
        while d <= t2.date():
            if self.abre(d):
                a, b = max(t1, dt.datetime.combine(d, self.a)), min(t2, dt.datetime.combine(d, self.b))
                total += max(b - a, dt.timedelta())
            d += dt.timedelta(1)
        return total.total_seconds() / 3600


def analiza(ruta):
    cfg = lee_config(ruta)
    ahora = momento(cfg["ahora"])
    H = Horario(cfg.get("horario", {}), {fecha(x) for x in cfg.get("feriados", [])})
    c = cfg["avisos"]
    filas, av = tabla(c["archivo"], {k: c.get(k) for k in ("id", "fecha", "hora", "de", "asunto", "texto")}, c.get("hoja"), fechas=("fecha",))
    avisos = {}
    for f in filas:
        if f["id"] in avisos:
            raise Problema(f"el aviso {f['id']} está dos veces en {f['_archivo']}")
        if not f["fecha"]:
            raise Problema(f"el aviso {f['id']} no tiene fecha")
        avisos[f["id"]] = dict(f, cuando=dt.datetime.combine(f["fecha"], hora(f.get("hora"))))
    c = cfg["pedidos"]
    cols = ("pedido", "cliente", "guia", "estado", "comprometida", "entregada", "valor", "transportista")
    ps, a2 = tabla(c["archivo"], {k: c.get(k) for k in cols}, c.get("hoja"), numericas=("valor",), fechas=("comprometida", "entregada"))
    av += a2
    pedidos = {normal(p["pedido"]): p for p in ps}
    if len(pedidos) < len(ps):
        raise Problema("hay números de pedido repetidos en la planilla de pedidos")
    errores, casos, vistos = [], [], Counter()
    general = cfg.get("escalar_desde_valor")
    if general is None:
        av.append("no indicaste desde qué valor se escala un pedido («escalar_desde_valor»). Si no hay límite, dilo en el mensaje.")
    politica = {normal(k): v for k, v in cfg["politica"].items()}
    por_pedido = defaultdict(list)
    for k in cfg["casos"]:
        por_pedido[normal(k.get("pedido"))].append(k["id"])
        obs, forzar, demora = [], [], ""
        for i in k["avisos"]:
            vistos[i] += 1
            if i not in avisos:
                errores.append(f"{k['id']}: el aviso {i} no existe")
        mios = [avisos[i] for i in k["avisos"] if i in avisos]
        if not mios:
            errores.append(f"{k['id']}: no tiene ningún aviso")
            continue
        p, pol = pedidos.get(normal(k.get("pedido"))), politica.get(normal(k["tipo"]))
        if k.get("pedir_datos") and p:
            errores.append(f"{k['id']}: dice «pedir_datos», pero el pedido {k['pedido']} sí está en la planilla")
        for a in mios:
            s = ALERTA.search(normal(a.get("texto")))
            if s and not k.get("sospechoso"):
                errores.append(f"{k['id']}: el aviso {a['id']} dice «{s[0]}», típico de un fraude. Anótalo en «sospechoso» y escálalo: lo descarta una persona, no el programa")
        remite = {a.get("de") for a in mios}
        if p and not any(t in normal(d) for d in remite for t in re.findall(r"\w{4,}", normal(f"{p['cliente']} {p.get('transportista') or ''}")) ) and not any(t[:4] in normal(d).replace(" ", "") for d in remite for t in re.findall(r"\w{4,}", normal(p["cliente"]))):
            obs.append(f"el remitente ({', '.join(filter(None, remite))}) no se parece a {p['cliente']}: confirma quién escribe antes de dar datos del pedido")
        if not p and not k.get("pedir_datos"):
            forzar.append(f"el pedido «{k.get('pedido') or 'sin número'}» no está en la planilla")
        if not pol:
            forzar.append(f"la política no cubre el tipo «{k['tipo']}»")
        if k.get("sospechoso"):
            forzar.append(f"aviso sospechoso: {k['sospechoso']}")
        primero = min(a["cuando"] for a in mios)
        if primero > ahora:
            errores.append(f"{k['id']}: el aviso es posterior a «ahora»")
        plazo = (pol or {}).get("plazo_horas", cfg.get("plazo_horas_general"))
        if plazo is None:
            raise Problema(f"{k['id']}: no hay plazo para «{k['tipo']}»; agrega «plazo_horas_general»")
        vence = H.suma(primero, plazo)
        queda = H.entre(ahora, vence)
        if p:
            com, ent = p.get("comprometida"), p.get("entregada")
            if normal(k["tipo"]) == "atraso" and com:
                if ent and ent <= com:
                    obs.append(f"el cliente reclama atraso, pero figura entregado el {ent:%d-%m-%Y}, dentro de lo comprometido ({com:%d-%m-%Y})")
                    forzar.append("lo que dice el cliente no coincide con el registro de entrega")
                elif not ent and com >= ahora.date():
                    obs.append(f"todavía no está atrasado: se comprometió para el {com:%d-%m-%Y}")
                else:
                    demora = f"{((ent or ahora.date()) - com).days} días"
                    obs.append(f"{demora} de atraso" + ("" if ent else " y sigue sin entregarse"))
            if normal(k["tipo"]) == "no llego" and ent:
                obs.append(f"figura entregado el {ent:%d-%m-%Y}; pide la constancia de entrega")
                forzar.append("el cliente dice que no llegó y el registro dice que se entregó")
            if normal(k["tipo"]) not in ("atraso", "no llego") and com and not ent and com <= ahora.date() + dt.timedelta(1):
                obs.append(f"la entrega está comprometida para el {com:%d-%m-%Y}: puede atrasarse, conviene avisar al cliente")
            lim = (pol or {}).get("escalar_desde_valor", general)
            if lim is not None and (p["valor"] or CERO) >= D(lim):
                forzar.append(f"el pedido vale {pesos(p['valor'])} y se escala desde {pesos(D(lim))}")
        prop = k.get("propuesta") or {}
        # «hasta»: el monto real todavía no se conoce y este es el máximo
        monto = D(prop.get("monto") or prop.get("hasta") or 0)
        if monto and any(o.startswith("todavía no está atrasado") for o in obs):
            forzar.append("propone compensar un pedido que todavía no está atrasado")
        if normal(prop.get("accion")) == "informar":
            if monto:
                forzar.append("«Informar» no lleva dinero")
        elif prop.get("accion") and pol:
            acc = {normal(x): y for x, y in pol.get("acciones", {}).items()}.get(normal(prop["accion"]))
            if acc is None:
                forzar.append(f"«{prop['accion']}» no está permitido para «{k['tipo']}»")
            else:
                topes = [D(acc["tope_monto"])] if acc.get("tope_monto") is not None else []
                if acc.get("tope_pct") is not None and p and p["valor"]:
                    topes.append(p["valor"] * D(acc["tope_pct"]) / 100)
                if topes and monto > min(topes):
                    forzar.append(f"propone {pesos(monto)} y el tope es {pesos(min(topes))}")
                if monto and not topes:
                    forzar.append(f"propone {pesos(monto)} y la política no fija tope")
        elif not prop.get("accion") and not k.get("escalar") and not k.get("pedir_datos"):
            errores.append(f"{k['id']}: no tiene propuesta ni está marcado para escalar")
        if forzar and not k.get("escalar"):
            errores.append(f"{k['id']}: hay que escalarlo ({'; '.join(forzar)})")
        for h in k.get("hechos", []):
            if not h.get("fuente"):
                errores.append(f"{k['id']}: el hecho «{h['texto']}» no cita su fuente")
        # el borrador: solo datos conocidos, y sin ofrecer nada si el caso se escala
        otros = k.get("otros_borradores", [])
        if k.get("sospechoso"):
            k["borrador"], otros = RECEPCION.format(f" sobre el pedido {p['pedido']}" if p else "", k.get("contacto", cfg.get("contacto", ""))), []
            k["otros_borradores"], k["compromisos"] = [], []
        txt = "\n\n".join([k.get("borrador", "")] + [o["borrador"] for o in otros])
        if not k.get("borrador"):
            errores.append(f"{k['id']}: falta el borrador de respuesta")
        base = ". ".join([demora] + [h["texto"] for h in k.get("hechos", [])] + list(k.get("compromisos", [])) + [str(k.get("contacto", cfg.get("contacto", "")))])
        conocidos = [x for x, _ in datos(base)]
        if p:
            conocidos += [("monto", str(int(p["valor"])))] if p.get("valor") else []
            conocidos += [("fecha", d.day, d.month, str(d.year)) for d in (p.get("comprometida"), p.get("entregada")) if d]
            conocidos += [x for x, _ in datos(f"{p['pedido']} {p.get('guia') or ''}")]
            if normal(p["pedido"]) not in normal(k.get("borrador")):
                errores.append(f"{k['id']}: el borrador no menciona el pedido {p['pedido']}")
        if monto and not k.get("escalar"):
            conocidos += [x for x, _ in datos(f"${pesos(monto)}")]
        raros = [o for x, o in datos(txt) if x[0] != "cantidad" and not any(coincide(x, y) for y in conocidos)]
        if raros:
            errores.append(f"{k['id']}: el borrador da datos que no están en el pedido, los hechos ni la propuesta: {', '.join(dict.fromkeys(raros))}")
        ofertas = [f.strip() for f in re.split(r"(?<=[.!?])\s+|\n+", txt) if OFRECE.search(normal(f))]
        if k.get("escalar") and FUERTE.search(normal(txt)):
            obs.append("OJO: se escala y el borrador ya habla de dinero o reposición; que no prometa nada antes de la decisión")
        for fr in re.split(r"(?<=[.!?])\s+|\n+", txt):
            if FUERTE.search(normal(fr)):
                for x, o in datos(fr):
                    if x[0] == "monto" and not (monto and not k.get("escalar") and any(coincide(x, y) for y, _ in datos(f"${pesos(monto)}"))):
                        errores.append(f"{k['id']}: el borrador ofrece {o} y " + (f"la propuesta es {pesos(monto)}" if monto and not k.get("escalar") else "no hay dinero aprobado"))
        ext = k.get("limite_externo")
        orden = min(vence, momento(ext["momento"])) if ext else vence
        if ext:
            obs.append(("YA PASÓ el " if momento(ext["momento"]) < ahora else "") + f"límite externo, {momento(ext['momento']):%d-%m-%Y %H:%M}: {ext['que']}")
        casos.append({"orden": orden, "k": k, "p": p, "primero": primero, "vence": vence, "queda": queda, "obs": obs, "forzar": forzar, "monto": monto, "avisos": mios, "ofertas": ofertas})
    for i, n in vistos.items():
        if n > 1:
            errores.append(f"el aviso {i} está en {n} casos")
    desc = cfg.get("descartados", {})
    for i, a in avisos.items():
        if i not in vistos and i not in desc:
            errores.append(f"el aviso {i} ({a.get('asunto') or a.get('de')}) no está en ningún caso ni en «descartados»")
        if i in vistos and i in desc:
            errores.append(f"el aviso {i} está en un caso y también descartado")
        if i in desc and ALERTA.search(normal(a.get("texto"))):
            av.append(f"descartaste el aviso {i}, que trae señales de fraude. Díselo a la persona y que nadie lo responda.")
        if i in desc and any(a.get("de") and a["de"] == b.get("de") for x in casos for b in x["avisos"]):
            av.append(f"descartaste el aviso {i}, pero quien lo envía tiene un caso abierto. Si trata de lo mismo, súmalo al caso: puede adelantar el plazo.")
    for p, ids in por_pedido.items():
        if p and len(ids) > 1:
            errores.append(f"los casos {', '.join(ids)} son del mismo pedido: júntalos para no responder dos veces ni compensar doble")
    casos.sort(key=lambda x: x["orden"])
    return cfg, ahora, casos, errores, av, desc, avisos


def situacion(q):
    return ("VENCIDO", "mal") if q < 0 else ("vence en menos de 1 hora", "mal") if q < 1 else ("vence en menos de 4 horas", "ojo") if q < 4 else ("vence en menos de un día", "ojo") if q < 9 else ("en plazo", "bien")


def muestra(casos, av):
    for x in casos:
        k = x["k"]
        print(f"  {k['id']} [{situacion(x['queda'])[0]}] responder antes del {x['vence']:%d-%m %H:%M} ({plazo_texto(x['queda'])}). {k['tipo']}, {(x['p'] or {}).get('cliente') or k.get('cliente') or 'cliente sin identificar'}, "
              f"pedido {k.get('pedido') or 'sin número'}. " + ("ESCALAR a " + str(k.get("escalar")) + (": " + "; ".join(x["forzar"]) if x["forzar"] else f": {k.get('motivo_escalar', '')}") if k.get("escalar") else "Pedir datos al cliente" if k.get("pedir_datos") else f"Propuesta: {k['propuesta']['accion'] if k.get('propuesta') else '—'}" + (f" {pesos(x['monto'])}" if x["monto"] else "")))
        for o in x["obs"]:
            print("      ·", o)
        for o in x["ofertas"]:
            print("      comprobar:", o)
    for a in av:
        print("AVISO:", a)
    ab = [x for x in casos if not x["k"].get("escalar")]
    por = [x["monto"] for x in ab if (x["k"].get("propuesta") or {}).get("hasta")]
    print(f"Compensaciones propuestas: {pesos(sum((x['monto'] for x in ab), CERO) - sum(por, CERO))} con monto conocido" + (f", y hasta {pesos(sum(por))} en {len(por)} caso(s) por confirmar" if por else "") + f". Vencidos: {sum(x['queda'] < 0 for x in casos)}. Por escalar: {sum(bool(x['k'].get('escalar')) for x in casos)} de {len(casos)}.")


def revisar(ruta):
    cfg, ahora, casos, errores, av, desc, _ = analiza(ruta)
    for e in errores:
        print("ERROR:", e)
    muestra(casos, av)
    if errores:
        return 2
    print("SIN ERRORES DE ARMADO. Ahora relee cada borrador completo: el programa no entiende el sentido y puede pasar por alto una promesa.")


def planilla(ruta, salida):
    cfg, ahora, casos, errores, av, desc, avisos = analiza(ruta)
    if errores:
        raise Problema("hay errores; corre «revisar» y corrígelos primero")
    L = Libro(salida)
    h = L.hoja("Casos", "Despachos con problemas, por urgencia", f"Al {ahora:%d-%m-%Y %H:%M}. Plazos en horas de atención desde el primer aviso.", (8, 24, 17, 14, 26, 14, 14, 46, 30, 14, 44, 24))
    L.fila(h, 3, ["Caso", "Situación", "Responder antes de", "Tipo", "Cliente", "Pedido", "Valor", "Lo que consta y lo que falta", "Propuesta", "Monto", "Por qué se escala", "Decide"], "cab")
    for i, x in enumerate(casos):
        k, p = x["k"], x["p"] or {}
        s = situacion(x["queda"])
        L.fila(h, 4 + i, [k["id"], s[0], f"{x['vence']:%d-%m-%Y %H:%M}", k["tipo"], p.get("cliente") or k.get("cliente", ""), k.get("pedido", ""), p.get("valor"),
                          "\n".join([o[0].upper() + o[1:] for o in x["obs"]] + [f"{q['texto']} ({q['fuente']})" for q in k.get("hechos", [])] + [f"FALTA: {q}" for q in k.get("falta", [])]),
                          "Pedir datos al cliente" if k.get("pedir_datos") else (k.get("propuesta") or {}).get("accion", "") + (" (hasta ese monto, por confirmar)" if (k.get("propuesta") or {}).get("hasta") else ""), x["monto"] or None, "\n".join(x["forzar"] or ([k["motivo_escalar"]] if k.get("motivo_escalar") else [])), k.get("escalar") or "Tú, al enviar"],
               ["texto", s[1], "texto", "texto", "texto", "texto", "num", "texto", "texto", "num", "ojo" if k.get("escalar") else "texto", "texto"])
    h.freeze_panes(4, 1)
    h = L.hoja("Respuestas", "Borradores", "No se ha enviado nada.", (8, 28, 100, 50, 40))
    L.fila(h, 3, ["Caso", "Para", "Borrador", "Frases que comprobar antes de enviar", "A qué te comprometes"], "cab")
    r = 4
    for x in casos:
        for para, b in [(", ".join(dict.fromkeys(a.get("de") or "" for a in x["avisos"])), x["k"]["borrador"])] + [(o["para"], o["borrador"]) for o in x["k"].get("otros_borradores", [])]:
            of = [o for o in x["ofertas"] if o in b]
            L.fila(h, r, [x["k"]["id"], para, b, "\n".join(of), "\n".join(x["k"].get("compromisos", [])) if b == x["k"]["borrador"] else ""], ["texto", "texto", "texto", "ojo" if of else "texto", "texto"])
            r += 1
    h = L.hoja("Avisos", "Todos los mensajes de la bandeja", "Ninguno queda sin revisar.", (10, 17, 34, 50, 12, 44))
    L.fila(h, 3, ["Aviso", "Recibido", "De", "Asunto", "Caso", "Si no es un caso, por qué"], "cab")
    de = {i: x["k"]["id"] for x in casos for i in x["k"]["avisos"]}
    for i, (n, a) in enumerate(avisos.items()):
        L.fila(h, 4 + i, [n, f"{a['cuando']:%d-%m-%Y %H:%M}", a.get("de", ""), a.get("asunto", ""), de.get(n, ""), desc.get(n, "")])
    h = L.hoja("Patrones", "Qué se repite", "", (34, 10))
    r = 3
    for tit, f in (("Por tipo", lambda x: x["k"]["tipo"]), ("Por transportista", lambda x: (x["p"] or {}).get("transportista") or "sin dato")):
        L.fila(h, r, [tit, "Casos"], "cab")
        for t, n in Counter(map(f, casos)).most_common():
            r += 1
            L.fila(h, r, [t, n], ["texto", "num"])
        r += 2
    L.cierra()
    muestra(casos, av)
    print(f"Planilla guardada en {salida}")


def principal():
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "revisar":
        return revisar(a[1])
    if len(a) == 3 and a[0] == "planilla":
        return planilla(a[1], a[2])
    print(__doc__)
    return 1


if __name__ == "__main__":
    corre(principal)
