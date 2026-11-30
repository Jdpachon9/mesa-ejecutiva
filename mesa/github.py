"""Lo poco que la mesa necesita de GitHub: abrir el issue de cada acta, leer las decisiones y cerrar lo ya decidido.

Usa el GITHUB_TOKEN que GitHub Actions entrega en cada corrida, con permiso solo para issues y para el repositorio.
"""
import json
import os
import urllib.error
import urllib.request

AUTOR_MESA = "github-actions[bot]"
ETIQUETA = "acta"


class GitHub:
    def __init__(self, token, repositorio, api=None):
        self.token = token
        self.repositorio = repositorio
        self.api = (api or os.environ.get("GITHUB_API_URL") or "https://api.github.com").rstrip("/")

    @classmethod
    def desde_entorno(cls):
        token, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
        return cls(token, repo) if token and repo else None

    def _pedir(self, metodo, ruta, datos=None):
        url = ruta if ruta.startswith("http") else f"{self.api}/repos/{self.repositorio}{ruta}"
        cuerpo = json.dumps(datos).encode() if datos is not None else None
        pedido = urllib.request.Request(url, data=cuerpo, method=metodo, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "mesa-ejecutiva"})
        if cuerpo is not None:
            pedido.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(pedido, timeout=30) as respuesta:
            texto = respuesta.read().decode()
            return json.loads(texto) if texto else None

    def asegurar_etiqueta(self):
        try:
            self._pedir("POST", "/labels", {"name": ETIQUETA, "color": "1b2a41",
                                            "description": "Acta diaria de la mesa ejecutiva"})
        except urllib.error.HTTPError as error:
            if error.code != 422:  # 422: ya existe
                raise

    def actas(self, cuantas=30):
        """Los issues de actas abiertos por la mesa, del más nuevo al más viejo (sin pull requests)."""
        lista = self._pedir("GET", f"/issues?labels={ETIQUETA}&state=all&sort=created&direction=desc&per_page={cuantas}")
        return [i for i in lista or [] if "pull_request" not in i and (i.get("user") or {}).get("login") == AUTOR_MESA]

    def comentarios(self, numero):
        return self._pedir("GET", f"/issues/{numero}/comments?per_page=100") or []

    def abrir(self, titulo, cuerpo):
        issue = self._pedir("POST", "/issues", {"title": titulo, "body": cuerpo, "labels": [ETIQUETA]})
        return {"numero": issue["number"], "url": issue["html_url"]}

    def comentar(self, numero, texto):
        self._pedir("POST", f"/issues/{numero}/comments", {"body": texto})

    def cerrar(self, numero):
        self._pedir("PATCH", f"/issues/{numero}", {"state": "closed", "state_reason": "completed"})


def info_repo(repositorio, token=None, api=None):
    """Lo público de un repositorio (estrellas, copias, seguidores). None si GitHub no responde."""
    api = (api or os.environ.get("GITHUB_API_URL") or "https://api.github.com").rstrip("/")
    cabeceras = {"Accept": "application/vnd.github+json", "User-Agent": "mesa-ejecutiva"}
    if token:
        cabeceras["Authorization"] = f"Bearer {token}"
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{api}/repos/{repositorio}", headers=cabeceras),
                                    timeout=20) as respuesta:
            datos = json.loads(respuesta.read().decode())
    except Exception:
        return None
    return {"estrellas": datos.get("stargazers_count", 0), "forks": datos.get("forks_count", 0),
            "seguidores": datos.get("subscribers_count", 0), "issues_abiertos": datos.get("open_issues_count", 0)}
