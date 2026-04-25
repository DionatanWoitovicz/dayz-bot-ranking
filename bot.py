import discord
import json
import re
import os
from datetime import datetime
from zoneinfo import ZoneInfo

TOKEN = os.getenv("TOKEN")

CANAL_MORTES = 1494897989435789473
RANK_DIARIO = 1497383094863400970
RANK_SEMANAL = 1497383123342852266
RANK_MENSAL = 1497383204888379573

CARGO_ADM = "ADM"
DATA_FILE = "ranking.json"

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.messages = True

client = discord.Client(intents=intents)


def carregar():
    if not os.path.exists(DATA_FILE):
        return {
            "daily": {},
            "weekly": {},
            "monthly": {},
            "last_day": "",
            "last_week": "",
            "last_month": ""
        }

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def salvar(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def extrair_nome(texto):
    match = re.search(r"Jogador:\s*(.*?)\s+765", texto)
    if match:
        return match.group(1).strip()
    return None


def eh_kill_bot(texto):
    t = texto.lower()

    return (
        "foi morto" in t
        and "jogador:" in t
        and "eai_survivor" in t
    )


def montar_ranking(titulo, ranking):
    if not ranking:
        return f"🏆 {titulo}\n\nNenhuma kill registrada."

    top = sorted(
        ranking.items(),
        key=lambda x: x[1],
        reverse=True
    )[:10]

    linhas = []

    for i, (player, kills) in enumerate(top, start=1):
        linhas.append(f"{i}º {player} — {kills} kills")

    return f"🏆 {titulo}\n\n" + "\n".join(linhas)


async def enviar_ranking(channel_id, titulo, ranking):
    canal = client.get_channel(channel_id)

    if canal:
        await canal.send(montar_ranking(titulo, ranking))


def eh_admin(message):
    return any(role.name == CARGO_ADM for role in message.author.roles)


@client.event
async def on_ready():
    print(f"Bot online como {client.user}")


@client.event
async def on_message(message):

    if message.author.bot and message.channel.id != CANAL_MORTES:
        return

    data = carregar()

    agora = datetime.now(ZoneInfo("America/Sao_Paulo"))

    dia = agora.strftime("%Y-%m-%d")
    semana = agora.strftime("%Y-W%U")
    mes = agora.strftime("%Y-%m")

    if data["last_day"] and data["last_day"] != dia:
        await enviar_ranking(
            RANK_DIARIO,
            "TOP BOT KILLERS — DIÁRIO",
            data["daily"]
        )
        data["daily"] = {}

    if data["last_week"] and data["last_week"] != semana:
        await enviar_ranking(
            RANK_SEMANAL,
            "TOP BOT KILLERS — SEMANAL",
            data["weekly"]
        )
        data["weekly"] = {}

    if data["last_month"] and data["last_month"] != mes:
        await enviar_ranking(
            RANK_MENSAL,
            "TOP BOT KILLERS — MENSAL",
            data["monthly"]
        )
        data["monthly"] = {}

    data["last_day"] = dia
    data["last_week"] = semana
    data["last_month"] = mes

    if message.channel.id == CANAL_MORTES:

        texto = message.content or ""

        for embed in message.embeds:
            if embed.title:
                texto += "\n" + embed.title

            if embed.description:
                texto += "\n" + embed.description

            for field in embed.fields:
                texto += "\n" + field.name
                texto += "\n" + field.value

        print("----- LOG LIDO -----")
        print(texto)

        if eh_kill_bot(texto):

            player = extrair_nome(texto)

            if player:
                data["daily"][player] = data["daily"].get(player, 0) + 1
                data["weekly"][player] = data["weekly"].get(player, 0) + 1
                data["monthly"][player] = data["monthly"].get(player, 0) + 1

                print(f"BOT KILL CONTADA -> {player}")

    if message.content == "!topdiario":
        await enviar_ranking(
            message.channel.id,
            "TOP BOT KILLERS — DIÁRIO",
            data["daily"]
        )

    if message.content == "!topsemanal":
        await enviar_ranking(
            message.channel.id,
            "TOP BOT KILLERS — SEMANAL",
            data["weekly"]
        )

    if message.content == "!topmensal":
        await enviar_ranking(
            message.channel.id,
            "TOP BOT KILLERS — MENSAL",
            data["monthly"]
        )

    if message.content.startswith("!reset"):

        if not eh_admin(message):
            await message.channel.send("Sem permissão.")
            return

        if message.content == "!resetdiario":
            data["daily"] = {}

        elif message.content == "!resetsemanal":
            data["weekly"] = {}

        elif message.content == "!resetmensal":
            data["monthly"] = {}

        elif message.content == "!resetall":
            data["daily"] = {}
            data["weekly"] = {}
            data["monthly"] = {}

        await message.channel.send("Ranking resetado.")

    salvar(data)


client.run(TOKEN)