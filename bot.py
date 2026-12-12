import os
import asyncio
import random
import discord
from discord.ext import commands

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"{bot.user} hazır!")


# ---------------- XOX ----------------
class XOXButton(discord.ui.Button):
    def __init__(self, x, y):
        super().__init__(label="\u200b", style=discord.ButtonStyle.secondary, row=y)
        self.x, self.y = x, y

    async def callback(self, interaction: discord.Interaction):
        v = self.view
        if interaction.user != v.players[v.turn]:
            await interaction.response.send_message("Sıra sende değil!", ephemeral=True)
            return
        sembol = "X" if v.turn == 0 else "O"
        self.label = sembol
        self.style = discord.ButtonStyle.success if sembol == "X" else discord.ButtonStyle.danger
        self.disabled = True
        v.board[self.y][self.x] = sembol

        if v.kazandi(sembol):
            v.bitir()
            await interaction.response.edit_message(
                content=f"🏆 {interaction.user.mention} kazandı!", view=v)
        elif all(c for row in v.board for c in row):
            v.bitir()
            await interaction.response.edit_message(content="🤝 Berabere!", view=v)
        else:
            v.turn = 1 - v.turn
            await interaction.response.edit_message(
                content=f"Sıra: {v.players[v.turn].mention}", view=v)


class XOXView(discord.ui.View):
    def __init__(self, p1, p2):
        super().__init__(timeout=180)
        self.players = [p1, p2]
        self.turn = 0
        self.board = [["" for _ in range(3)] for _ in range(3)]
        for y in range(3):
            for x in range(3):
                self.add_item(XOXButton(x, y))

    def kazandi(self, s):
        b = self.board
        satirlar = b + [list(k) for k in zip(*b)]
        satirlar.append([b[i][i] for i in range(3)])
        satirlar.append([b[i][2 - i] for i in range(3)])
        return any(all(c == s for c in satir) for satir in satirlar)

    def bitir(self):
        for item in self.children:
            item.disabled = True
        self.stop()


@bot.command()
async def xox(ctx, rakip: discord.Member):
    if rakip.bot or rakip == ctx.author:
        await ctx.send("Başka birini etiketle!")
        return
    view = XOXView(ctx.author, rakip)
    await ctx.send(f"❌⭕ XOX! İlk sıra: {ctx.author.mention}", view=view)


# ---------------- TAŞ KAĞIT MAKAS ----------------
SECENEKLER = {"taş": "🪨", "kağıt": "📄", "makas": "✂️"}
YENER = {"taş": "makas", "kağıt": "taş", "makas": "kağıt"}


class TKMButton(discord.ui.Button):
    def __init__(self, secim):
        super().__init__(label=secim.title(), emoji=SECENEKLER[secim],
                         style=discord.ButtonStyle.primary)
        self.secim = secim

    async def callback(self, interaction: discord.Interaction):
        if interaction.user != self.view.sahip:
            await interaction.response.send_message("Bu oyun senin değil!", ephemeral=True)
            return
        bot_secim = random.choice(list(SECENEKLER))
        if self.secim == bot_secim:
            sonuc = "🤝 Berabere!"
        elif YENER[self.secim] == bot_secim:
            sonuc = "🏆 Sen kazandın!"
        else:
            sonuc = "😈 Ben kazandım!"
        for item in self.view.children:
            item.disabled = True
        await interaction.response.edit_message(
            content=f"Sen: {SECENEKLER[self.secim]} | Ben: {SECENEKLER[bot_secim]}\n{sonuc}",
            view=self.view)


class TKMView(discord.ui.View):
    def __init__(self, sahip):
        super().__init__(timeout=60)
        self.sahip = sahip
        for s in SECENEKLER:
            self.add_item(TKMButton(s))


@bot.command()
async def tkm(ctx):
    await ctx.send("Seçimini yap:", view=TKMView(ctx.author))


# ---------------- FUTBOLCU TAHMİN ----------------
def norm(t):
    t = t.strip().replace("İ", "i").replace("I", "ı").lower()
    return t.translate(str.maketrans("ığüşöç", "igusoc"))


OYUNCULAR = {
    "Cristiano Ronaldo": ["sporting", "manchester united", "real madrid", "juventus", "al nassr"],
    "Lionel Messi": ["barcelona", "psg", "inter miami"],
    "Zlatan Ibrahimovic": ["ajax", "juventus", "inter", "barcelona", "milan", "psg",
                           "manchester united", "la galaxy"],
    "Arda Turan": ["galatasaray", "atletico madrid", "barcelona", "basaksehir"],
    "Hakan Şükür": ["sakaryaspor", "bursaspor", "torino", "galatasaray", "inter",
                    "parma", "blackburn"],
    "Mesut Özil": ["schalke", "werder bremen", "real madrid", "arsenal", "fenerbahce",
                   "basaksehir"],
    "Wesley Sneijder": ["ajax", "real madrid", "inter", "galatasaray", "nice"],
    "Didier Drogba": ["le mans", "guingamp", "marseille", "chelsea", "galatasaray"],
    "Neymar": ["santos", "barcelona", "psg", "al hilal"],
}


# Türkçe yazılışlar ve kısaltmalar -> asıl takım adı
ALIASLAR = {
    "barselona": "barcelona", "barca": "barcelona", "barsa": "barcelona",
    "reyal madrid": "real madrid", "real": "real madrid", "realmadrid": "real madrid",
    "atletico": "atletico madrid", "atletiko madrid": "atletico madrid",
    "manchester yunayted": "manchester united", "man united": "manchester united",
    "manu": "manchester united", "mu": "manchester united", "yunayted": "manchester united",
    "juve": "juventus", "juventus": "juventus",
    "inter milan": "inter", "internazionale": "inter", "inter milano": "inter",
    "paris": "psg", "paris saint germain": "psg", "pari sen jermen": "psg",
    "fener": "fenerbahce", "fb": "fenerbahce",
    "gs": "galatasaray", "cimbom": "galatasaray", "gala": "galatasaray",
    "istanbul basaksehir": "basaksehir", "basaksehir fk": "basaksehir",
    "celsi": "chelsea", "cheisi": "chelsea",
    "bremen": "werder bremen", "verder bremen": "werder bremen",
    "sporting lizbon": "sporting", "lizbon": "sporting",
    "miami": "inter miami", "hilal": "al hilal", "nasr": "al nassr",
    "ajaks": "ajax", "marsilya": "marseille", "nis": "nice",
    "sakarya": "sakaryaspor", "bursa": "bursaspor",
    "sansalke": "schalke", "sarlke": "schalke",
}


@bot.command(aliases=["oyuncu"])
async def futbol(ctx):
    isim, takimlar = random.choice(list(OYUNCULAR.items()))
    gecerli = {norm(t) for t in takimlar}

    msg = await ctx.send("⚽ Hazır olun...")
    for s in ["3️⃣", "2️⃣", "1️⃣"]:
        await asyncio.sleep(1)
        await msg.edit(content=s)
    await asyncio.sleep(1)
    await msg.edit(content=f"⚽ Oyuncu: **{isim}**\nHangi takımda oynadı? Chat'e yaz! (20 sn)")

    def kontrol(m):
        if m.channel != ctx.channel or m.author.bot:
            return False
        cevap = norm(m.content)
        cevap = ALIASLAR.get(cevap, cevap)
        return cevap in gecerli

    try:
        m = await bot.wait_for("message", check=kontrol, timeout=20)
        await ctx.send(f"✅ {m.author.mention} bildi! Tüm takımları: "
                       f"{', '.join(t.title() for t in takimlar)}")
    except asyncio.TimeoutError:
        await ctx.send(f"⏰ Süre bitti! Cevaplar: {', '.join(t.title() for t in takimlar)}")


bot.run(os.getenv("TOKEN"))
