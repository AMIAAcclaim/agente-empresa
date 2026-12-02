def enviar_correo(nombre_archivo):
    remitente = os.environ["GMAIL_USER"].strip()
    password = os.environ["GMAIL_APP_PASSWORD"].strip()
    destinatarios = [d.strip() for d in os.environ["CORREO_DESTINO"].split(",") if d.strip()]

    msg = EmailMessage()
    msg["Subject"] = f"Reporte Semanal de Inteligencia Energética - {EMPRESA} ({fecha_hoy})"
    msg["From"] = remitente
    msg["To"] = ", ".join(destinatarios)
    msg.set_content(f"Buen día,\n\nSe adjunta el reporte semanal automatizado de inteligencia corporativa y tendencias del sector eléctrico correspondiente al periodo del {hace_7_dias} al {fecha_hoy}.\n\nSaludos,\nAcclaim Energy IA Agent")

    with open(nombre_archivo, "rb") as f:
        msg.add_attachment(f.read(), maintype="application", subtype="vnd.openxmlformats-officedocument.wordprocessingml.document", filename=nombre_archivo)

    servidor_smtp = "://gmail.com"
    with smtplib.SMTP(servidor_smtp, 587) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.login(remitente, password)
        smtp.send_message(msg)
    print(f"Correo enviado exitosamente a: {', '.join(destinatarios)}")
