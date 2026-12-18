"""El envío por correo, con Gmail y una contraseña de aplicación.

Necesita dos secretos de GitHub: GMAIL_USUARIO (la cuenta que envía) y GMAIL_CLAVE_APP (la contraseña de aplicación
de 16 letras que Google genera para esa cuenta). Si existe CORREO_DESTINO, el informe va ahí; si no, a la misma
cuenta. Ninguna dirección queda escrita en el repositorio, que es público.
"""
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

SERVIDOR, PUERTO = "smtp.gmail.com", 465


def enviar(asunto, html, texto, adjuntos, usuario, clave, destino=None, smtp=smtplib.SMTP_SSL):
    mensaje = EmailMessage()
    mensaje["Subject"] = asunto
    mensaje["From"] = formataddr(("Mesa ejecutiva", usuario))
    mensaje["To"] = destino or usuario
    mensaje.set_content(texto)
    mensaje.add_alternative(html, subtype="html")
    for ruta in adjuntos:
        mensaje.add_attachment(ruta.read_bytes(), maintype="application", subtype="pdf", filename=ruta.name)
    with smtp(SERVIDOR, PUERTO, context=ssl.create_default_context(), timeout=60) as servidor:
        servidor.login(usuario, clave.replace(" ", ""))
        servidor.send_message(mensaje)
