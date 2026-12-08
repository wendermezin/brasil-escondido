"""
Agente Brasil Escondido - Descobre lugares pouco conhecidos do Brasil e envia por email.
Roda diariamente via GitHub Actions.
"""

import json
import os
import smtplib
import sys
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import anthropic

SENT_PLACES_FILE = Path(__file__).parent / "sent_places.json"
EMAIL_TO = "wender.mezini@gmail.com"
EMAIL_FROM = "wender.mezini@gmail.com"


def load_sent_places() -> list[str]:
    if SENT_PLACES_FILE.exists():
        return json.loads(SENT_PLACES_FILE.read_text(encoding="utf-8"))
    return []


def save_sent_places(places: list[str]) -> None:
    SENT_PLACES_FILE.write_text(
        json.dumps(places, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def generate_place(sent_places: list[str]) -> dict:
    client = anthropic.Anthropic()

    already_sent = "\n".join(f"- {p}" for p in sent_places[-200:]) if sent_places else "Nenhum ainda."

    response = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=2048,
        output_config={
            "format": {
                "type": "json_schema",
                "schema": {
                    "type": "object",
                    "properties": {
                        "nome": {"type": "string"},
                        "estado": {"type": "string"},
                        "cidade_proxima": {"type": "string"},
                        "descricao": {"type": "string"},
                        "porque_ir": {"type": "string"},
                        "melhor_epoca": {"type": "string"},
                        "como_chegar": {"type": "string"},
                        "curiosidade": {"type": "string"},
                        "tipo": {
                            "type": "string",
                            "enum": [
                                "natureza",
                                "historico",
                                "cultural",
                                "praia",
                                "serra",
                                "caverna",
                                "cachoeira",
                                "comunidade",
                                "gastronomico",
                                "outro",
                            ],
                        },
                    },
                    "required": [
                        "nome",
                        "estado",
                        "cidade_proxima",
                        "descricao",
                        "porque_ir",
                        "melhor_epoca",
                        "como_chegar",
                        "curiosidade",
                        "tipo",
                    ],
                    "additionalProperties": False,
                },
            }
        },
        system="""Voce e um especialista em turismo brasileiro, focado em lugares POUCO CONHECIDOS e fora do circuito turistico tradicional.

Regras:
- O lugar NAO pode ser capital de estado
- O lugar NAO pode ser destino turistico famoso (ex: Bonito, Jericoacoara, Fernando de Noronha, Gramado, etc.)
- Prefira vilas, distritos, comunidades, trilhas, cachoeiras, serras e lugares que a maioria dos brasileiros nunca ouviu falar
- Seja especifico: de o nome exato do lugar, nao apenas a regiao
- A descricao deve ter 3-4 frases ricas em detalhes
- "porque_ir" deve ser convincente e pessoal
- "como_chegar" deve ser pratico com referencia a cidade grande mais proxima
- Varie os estados e tipos de lugar a cada dia""",
        messages=[
            {
                "role": "user",
                "content": f"""Me sugira UM lugar escondido e pouco conhecido no Brasil para eu descobrir hoje ({datetime.now().strftime('%d/%m/%Y')}).

Lugares ja enviados (NAO repita nenhum destes):
{already_sent}

Escolha um lugar completamente diferente dos anteriores, de preferencia em outro estado e de outro tipo.""",
            }
        ],
    )

    return json.loads(response.content[0].text)


def build_email_html(place: dict) -> str:
    tipo_emoji = {
        "natureza": "🌿",
        "historico": "🏛️",
        "cultural": "🎭",
        "praia": "🏖️",
        "serra": "⛰️",
        "caverna": "🕳️",
        "cachoeira": "💧",
        "comunidade": "🏘️",
        "gastronomico": "🍽️",
        "outro": "📍",
    }
    emoji = tipo_emoji.get(place["tipo"], "📍")
    today = datetime.now().strftime("%d/%m/%Y")

    return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }}
  .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
  .header {{ background: linear-gradient(135deg, #1a5e3a, #2d8f5e); color: white; padding: 30px; text-align: center; }}
  .header h1 {{ margin: 0; font-size: 24px; }}
  .header p {{ margin: 8px 0 0; opacity: 0.9; font-size: 14px; }}
  .content {{ padding: 30px; }}
  .place-name {{ font-size: 22px; color: #1a5e3a; margin: 0 0 5px; }}
  .place-location {{ color: #666; font-size: 14px; margin: 0 0 20px; }}
  .badge {{ display: inline-block; background: #e8f5e9; color: #2e7d32; padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 600; margin-bottom: 15px; }}
  .section {{ margin-bottom: 20px; }}
  .section h3 {{ color: #1a5e3a; font-size: 14px; text-transform: uppercase; letter-spacing: 1px; margin: 0 0 8px; }}
  .section p {{ color: #444; line-height: 1.6; margin: 0; }}
  .curiosidade {{ background: #fff8e1; border-left: 4px solid #ffc107; padding: 15px; border-radius: 0 8px 8px 0; margin: 20px 0; }}
  .curiosidade p {{ color: #5d4037; font-style: italic; margin: 0; }}
  .footer {{ text-align: center; padding: 20px; color: #999; font-size: 12px; border-top: 1px solid #eee; }}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>{emoji} Brasil Escondido</h1>
    <p>Sua descoberta do dia - {today}</p>
  </div>
  <div class="content">
    <span class="badge">{emoji} {place['tipo'].upper()}</span>
    <h2 class="place-name">{place['nome']}</h2>
    <p class="place-location">📍 {place['cidade_proxima']} - {place['estado']}</p>

    <div class="section">
      <h3>Sobre o lugar</h3>
      <p>{place['descricao']}</p>
    </div>

    <div class="section">
      <h3>Por que ir?</h3>
      <p>{place['porque_ir']}</p>
    </div>

    <div class="section">
      <h3>Melhor epoca</h3>
      <p>{place['melhor_epoca']}</p>
    </div>

    <div class="section">
      <h3>Como chegar</h3>
      <p>{place['como_chegar']}</p>
    </div>

    <div class="curiosidade">
      <h3 style="margin:0 0 8px; color:#5d4037;">💡 Curiosidade</h3>
      <p>{place['curiosidade']}</p>
    </div>
  </div>
  <div class="footer">
    Gerado por IA com Claude | Agente Brasil Escondido<br>
    Voce recebe este email diariamente as 8h (BRT)
  </div>
</div>
</body>
</html>
"""


def send_email(subject: str, html_body: str) -> None:
    password = os.environ["GMAIL_APP_PASSWORD"]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = EMAIL_FROM
    msg["To"] = EMAIL_TO
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(EMAIL_FROM, password)
        server.sendmail(EMAIL_FROM, EMAIL_TO, msg.as_string())


def main():
    print("🌍 Agente Brasil Escondido iniciando...")

    sent_places = load_sent_places()
    print(f"📋 {len(sent_places)} lugares ja enviados")

    print("🤖 Gerando lugar com Claude...")
    place = generate_place(sent_places)
    print(f"📍 Lugar escolhido: {place['nome']} - {place['estado']}")

    html = build_email_html(place)
    subject = f"🌍 Brasil Escondido: {place['nome']} ({place['estado']})"

    print("📧 Enviando email...")
    send_email(subject, html)
    print("✅ Email enviado!")

    sent_places.append(place["nome"])
    save_sent_places(sent_places)
    print(f"💾 Lugar salvo. Total: {len(sent_places)}")


if __name__ == "__main__":
    main()
