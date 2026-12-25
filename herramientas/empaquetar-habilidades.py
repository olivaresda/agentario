"""Revisa las habilidades de habilidades/ y arma un .zip por cada una, listo para subir a Claude.

  python herramientas/empaquetar-habilidades.py

El .zip lleva una carpeta con el nombre de la habilidad, la licencia y, dentro de scripts/, los
módulos de habilidades/_comun/ que usa. Sale igual en cada corrida si nada cambió.
"""
import re
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "habilidades"
COMUN = {f.stem: f.read_bytes() for f in (RAIZ / "_comun").glob("*.py")}
LICENCIA = (RAIZ / "_comun" / "LICENCIA.txt").read_bytes()
errores = []

for d in sorted(p for p in RAIZ.iterdir() if p.is_dir() and not p.name.startswith("_")):
    texto = (d / "SKILL.md").read_text(encoding="utf-8")
    cab = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", texto)
    if not cab:
        errores.append(f"{d.name}: el encabezado debe tener solo name y description, en una línea cada uno")
        continue
    nombre, desc = cab.groups()
    if nombre != d.name or not re.fullmatch(r"[a-z0-9-]{1,64}", nombre) or re.search("claude|anthropic", nombre):
        errores.append(f"{d.name}: nombre inválido «{nombre}»")
    if len(desc) > 200 or ": " in desc or "<" in desc:
        errores.append(f"{d.name}: descripción de {len(desc)} caracteres (máximo 200, sin «: » ni «<»)")
    for ref in re.findall(r"`((?:references|scripts|ejemplo)/[\w./-]*\w)`|python (scripts/\w+\.py)", texto):
        r = ref[0] or ref[1]
        if not (d / r).exists():
            errores.append(f"{d.name}: SKILL.md nombra {r}, que no existe")
    for f in ("MI-CRITERIO.md", "references/configuracion.md"):
        if not (d / f).exists():
            errores.append(f"{d.name}: falta {f}")
    archivos = {str(f.relative_to(d)): f.read_bytes() for f in d.rglob("*") if f.is_file() and "__pycache__" not in f.parts}
    archivos["LICENCIA.txt"] = LICENCIA
    pendientes = [v for k, v in archivos.items() if k.startswith("scripts/")]
    while pendientes:
        for m in re.findall(r"^from (\w+) import", pendientes.pop().decode("utf-8"), re.M):
            if m in COMUN and f"scripts/{m}.py" not in archivos:
                archivos[f"scripts/{m}.py"] = COMUN[m]
                pendientes.append(COMUN[m])
    zip_ = RAIZ / f"{d.name}.zip"
    with zipfile.ZipFile(zip_, "w", zipfile.ZIP_DEFLATED) as z:
        for ruta in sorted(archivos):
            info = zipfile.ZipInfo(f"{d.name}/{ruta}", (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, archivos[ruta])
    print(f"{zip_.name}: {len(archivos)} archivos, {zip_.stat().st_size // 1024} KB")

if errores:
    sys.exit("\n".join(["ERRORES:"] + errores))
