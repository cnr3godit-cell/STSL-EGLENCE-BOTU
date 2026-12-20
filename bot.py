import os
import asyncio
import random
import json
import datetime
import unicodedata
import discord
from discord.ext import commands

from oyuncular import OYUNCULAR
from veriler import BAYRAKLAR, FILMLER, BILGI, KELIMELER

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

AKTIF = set()  # aynı kanalda aynı anda iki oyun başlamasın


# ---------------- YARDIMCI FONKSİYONLAR ----------------
def norm(t):
    """Türkçe harfleri, aksanları ve büyük/küçük harfi yok sayar."""
    t = t.strip().replace("İ", "i").replace("I", "ı").lower()
    t = t.replace("ı", "i").replace("ø", "o").replace("ł", "l").replace("-", " ")
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(t.split())


# ---------------- PUAN SİSTEMİ ----------------
SKOR_DOSYA = "skorlar.json"
try:
    with open(SKOR_DOSYA, "r", encoding="utf-8") as f:
        SKORLAR = json.load(f)
except Exception:
    SKORLAR = {}


def puan_ekle(guild, user, n=1):
    g = str(guild.id) if guild else "dm"
    SKORLAR.setdefault(g, {})
    SKORLAR[g][str(user.id)] = SKORLAR[g].get(str(user.id), 0) + n
    try:
        with open(SKOR_DOSYA, "w", encoding="utf-8") as f:
            json.dump(SKORLAR, f)
    except Exception:
        pass


@bot.event
async def on_ready():
    print(f"{bot.user} hazır!")


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.NotOwner):
        await ctx.send("⛔ Bu komutu sadece bot sahibi kullanabilir.")
        return
    if isinstance(error, (commands.BadArgument, commands.MissingRequiredArgument)):
        await ctx.send("❓ Komutu yanlış kullandın. Nasıl kullanılacağını görmek için `!help` yaz.")
        return
    print(error)


# ---------------- HELP ----------------
@bot.command(aliases=["yardim", "komutlar"])
async def help(ctx):
    await ctx.send(
        "📖 **KOMUTLAR**\n\n"
        "**⚽ Futbol oyunları**\n"
        "⚽ `!futbol` — Futbolcu söylenir, hangi takımda oynadığını ilk yazan kazanır\n"
        "🧠 `!quiz` — 4 şıklı futbol sorusu\n"
        "🔎 `!gunun` — Günün futbolcusu (ipuçlarıyla). Tahmin: `!gunun Oyuncu Adı`\n"
        "⚔️ `!duello @arkadaş` — Futbolcu düellosu, ilk 5 puanı alan kazanır\n"
        "🔤 `!asmaca` — Futbolcu adıyla adam asmaca\n"
        "🔄 `!kactakim` — Oyuncu kaç takımda oynadı?\n"
        "🛡️ `!logo` — Takım tahmini (ipuçlarıyla)\n\n"
        "**🧩 Bilgi oyunları**\n"
        "🏳️ `!bayrak-tahmin` — Bayrağı gör, ülkeyi bul\n"
        "🎬 `!emoji-tahmin` — Emojilerden film/diziyi bul\n"
        "🧮 `!matematik` — İşlemi ilk çözen kazanır\n"
        "📚 `!bilgi-yarismasi` — Genel kültür, 4 şıklı\n"
        "🔀 `!kelime` — Karışık harflerden kelimeyi bul\n\n"
        "**🎮 Diğer oyunlar**\n"
        "❌⭕ `!xox @arkadaş` — XOX\n"
        "✊ `!tkm` — Botla taş kağıt makas, `!tkm @arkadaş` ile arkadaşınla\n"
        "💣 `!mayin` — Mayın tarlası\n"
        "🔢 `!sayitahmin` — Bot sayı tutar, chat tahmin eder\n"
        "🪙 `!yazitura` — Yazı tura\n"
        "🎲 `!zar` — Zar at (`!zar 20` yazarsan 20 yüzlü)\n"
        "🏆 `!skor` — Puan tablosu"
    )


# ---------------- YAZI TURA / ZAR ----------------
@bot.command(aliases=["yt"])
async def yazitura(ctx):
    sonuc = random.choice(["Yazı", "Tura"])
    msg = await ctx.send("🪙 Para havaya atıldı...")
    await asyncio.sleep(1.5)
    await msg.edit(content=f"🪙 **{sonuc}** geldi!")


@bot.command()
async def zar(ctx, yuz: int = 6):
    if yuz < 2 or yuz > 1000:
        await ctx.send("Zarın yüz sayısı 2 ile 1000 arasında olmalı!")
        return
    await ctx.send(f"🎲 {yuz} yüzlü zar: **{random.randint(1, yuz)}**")


# ---------------- SKOR ----------------
@bot.command(aliases=["puan", "skortablosu"])
async def skor(ctx):
    veri = SKORLAR.get(str(ctx.guild.id), {}) if ctx.guild else {}
    if not veri:
        await ctx.send("Henüz kimse puan almadı! `!futbol` yazıp ilk puanı sen al ⚽")
        return
    sirali = sorted(veri.items(), key=lambda x: -x[1])[:10]
    madalya = ["🥇", "🥈", "🥉"]
    satirlar = []
    for i, (uid, p) in enumerate(sirali):
        sira = madalya[i] if i < 3 else f"**{i + 1}.**"
        satirlar.append(f"{sira} <@{uid}> — **{p}** puan")
    await ctx.send("🏆 **SKOR TABLOSU**\n\n" + "\n".join(satirlar),
                   allowed_mentions=discord.AllowedMentions.none())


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
            puan_ekle(interaction.guild, interaction.user)
            await interaction.response.edit_message(
                content=f"🏆 {interaction.user.mention} kazandı! (+1 puan)", view=v)
        elif all(c for row in v.board for c in row):
            v.bitir()
            await interaction.response.edit_message(content="🤝 Berabere!", view=v)
        else:
            v.turn = 1 - v.turn
            await interaction.response.edit_message(
                content=f"Sıra: {v.players[v.turn].mention}", view=v)


class XOXView(discord.ui.View):
    def __init__(self, p1, p2):
        super().__init__(timeout=300)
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
        await ctx.send("Başka bir arkadaşını etiketle!")
        return
    view = XOXView(ctx.author, rakip)
    await ctx.send(f"❌⭕ XOX! İlk sıra: {ctx.author.mention}", view=view)


# ---------------- TAŞ KAĞIT MAKAS ----------------
SECENEKLER = {"taş": "🪨", "kağıt": "📄", "makas": "✂️"}
YENER = {"taş": "makas", "kağıt": "taş", "makas": "kağıt"}  # anahtar, değeri yener


class TKMButton(discord.ui.Button):
    def __init__(self, secim):
        super().__init__(label=secim.title(), emoji=SECENEKLER[secim],
                         style=discord.ButtonStyle.primary)
        self.secim = secim

    async def callback(self, interaction: discord.Interaction):
        await self.view.sec(interaction, self.secim)


class TKMView(discord.ui.View):
    def __init__(self, p1, p2=None):
        super().__init__(timeout=120)
        self.p1, self.p2 = p1, p2  # p2 yoksa bot ile oynanır
        self.secimler = {}
        for s in SECENEKLER:
            self.add_item(TKMButton(s))

    def bitir(self):
        for item in self.children:
            item.disabled = True
        self.stop()

    async def sec(self, interaction, secim):
        u = interaction.user

        # --- Botla oyna ---
        if self.p2 is None:
            if u != self.p1:
                await interaction.response.send_message("Bu oyun senin değil!", ephemeral=True)
                return
            bot_secim = random.choice(list(SECENEKLER))
            if secim == bot_secim:
                sonuc = "🤝 Berabere!"
            elif YENER[secim] == bot_secim:
                sonuc = "🏆 Sen kazandın!"
            else:
                sonuc = "😈 Ben kazandım!"
            self.bitir()
            await interaction.response.edit_message(
                content=f"Sen: {SECENEKLER[secim]} | Ben: {SECENEKLER[bot_secim]}\n{sonuc}",
                view=self)
            return

        # --- Arkadaşla oyna ---
        if u not in (self.p1, self.p2):
            await interaction.response.send_message("Bu oyun senin değil!", ephemeral=True)
            return
        if u.id in self.secimler:
            await interaction.response.send_message("Zaten seçtin, rakibini bekle!", ephemeral=True)
            return
        self.secimler[u.id] = secim

        if len(self.secimler) < 2:
            await interaction.response.send_message(
                f"✅ Seçimin: {SECENEKLER[secim]} **{secim.title()}**. Rakibini bekle!",
                ephemeral=True)
            await interaction.message.edit(
                content=f"✊ {self.p1.mention} vs {self.p2.mention}\n"
                        f"{u.mention} seçimini yaptı ✅ Diğer oyuncu bekleniyor...")
            return

        a = self.secimler[self.p1.id]
        b = self.secimler[self.p2.id]
        if a == b:
            sonuc = "🤝 Berabere!"
        elif YENER[a] == b:
            sonuc = f"🏆 {self.p1.mention} kazandı! (+1 puan)"
            puan_ekle(interaction.guild, self.p1)
        else:
            sonuc = f"🏆 {self.p2.mention} kazandı! (+1 puan)"
            puan_ekle(interaction.guild, self.p2)
        self.bitir()
        await interaction.response.edit_message(
            content=f"{self.p1.mention}: {SECENEKLER[a]} | {self.p2.mention}: {SECENEKLER[b]}\n{sonuc}",
            view=self)


@bot.command()
async def tkm(ctx, rakip: discord.Member = None):
    if rakip is None:
        await ctx.send("Seçimini yap:", view=TKMView(ctx.author))
        return
    if rakip.bot or rakip == ctx.author:
        await ctx.send("Başka bir arkadaşını etiketle!")
        return
    await ctx.send(
        f"✊ {ctx.author.mention} vs {rakip.mention}\nİkiniz de aşağıdan seçin, seçimler gizli kalır!",
        view=TKMView(ctx.author, rakip))


# ---------------- MAYIN TARLASI ----------------
BOYUT = 5
MAYIN_SAYISI = 5


class MayinButton(discord.ui.Button):
    def __init__(self, x, y):
        super().__init__(label="\u200b", style=discord.ButtonStyle.primary, row=y)
        self.x, self.y = x, y

    async def callback(self, interaction: discord.Interaction):
        v = self.view
        if interaction.user != v.sahip:
            await interaction.response.send_message("Bu oyun senin değil! Kendi oyununu `!mayin` ile başlat.",
                                                    ephemeral=True)
            return
        if not v.basladi:
            v.mayin_yerlestir(self.x, self.y)

        if (self.x, self.y) in v.mayinlar:
            v.kaybet()
            await interaction.response.edit_message(content="💥 Mayına bastın! Kaybettin.", view=v)
            return

        v.ac(self.x, self.y)
        if len(v.acik) == BOYUT * BOYUT - MAYIN_SAYISI:
            v.bitir()
            puan_ekle(interaction.guild, interaction.user)
            await interaction.response.edit_message(
                content=f"🎉 {interaction.user.mention} tüm güvenli kutuları açtı, kazandın! (+1 puan)",
                view=v)
        else:
            await interaction.response.edit_message(view=v)


class MayinView(discord.ui.View):
    def __init__(self, sahip):
        super().__init__(timeout=300)
        self.sahip = sahip
        self.basladi = False
        self.mayinlar = set()
        self.acik = set()
        self.btn = [[None] * BOYUT for _ in range(BOYUT)]
        for y in range(BOYUT):
            for x in range(BOYUT):
                b = MayinButton(x, y)
                self.btn[y][x] = b
                self.add_item(b)

    def mayin_yerlestir(self, sx, sy):
        hucreler = [(x, y) for y in range(BOYUT) for x in range(BOYUT) if (x, y) != (sx, sy)]
        self.mayinlar = set(random.sample(hucreler, MAYIN_SAYISI))
        self.basladi = True

    def komsular(self, x, y):
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if (dx or dy) and 0 <= nx < BOYUT and 0 <= ny < BOYUT:
                    yield nx, ny

    def ac(self, x, y):
        yigin = [(x, y)]
        while yigin:
            cx, cy = yigin.pop()
            if (cx, cy) in self.acik or (cx, cy) in self.mayinlar:
                continue
            self.acik.add((cx, cy))
            n = sum(1 for k in self.komsular(cx, cy) if k in self.mayinlar)
            b = self.btn[cy][cx]
            b.disabled = True
            if n == 0:
                b.style = discord.ButtonStyle.secondary
                b.label = "\u200b"
                yigin.extend(self.komsular(cx, cy))
            else:
                b.style = discord.ButtonStyle.success
                b.label = str(n)

    def bitir(self):
        for item in self.children:
            item.disabled = True
        self.stop()

    def kaybet(self):
        for (x, y) in self.mayinlar:
            b = self.btn[y][x]
            b.style = discord.ButtonStyle.danger
            b.label = None
            b.emoji = "💥"
        self.bitir()


@bot.command(aliases=["mayintarlasi"])
async def mayin(ctx):
    await ctx.send(
        f"💣 **Mayın Tarlası!** {BOYUT}x{BOYUT} alanda {MAYIN_SAYISI} mayın var.\n"
        "Mavi kutulara bas. Sayılar, çevresindeki mayın sayısını gösterir. "
        "Mayın olmayan tüm kutuları açarsan kazanırsın!",
        view=MayinView(ctx.author))


# ---------------- SAYI TAHMİN ----------------
@bot.command()
async def sayitahmin(ctx):
    if ctx.channel.id in AKTIF:
        await ctx.send("Bu kanalda zaten bir oyun var, bitmesini bekle! ⏳")
        return
    AKTIF.add(ctx.channel.id)
    try:
        sayi = random.randint(1, 100)
        await ctx.send("🔢 1 ile 100 arasında bir sayı tuttum! Tahminini chat'e yaz. (60 saniyen var)")
        loop = asyncio.get_running_loop()
        bitis = loop.time() + 60
        tahmin_sayisi = 0

        def kontrol(m):
            return (m.channel == ctx.channel and not m.author.bot
                    and m.content.strip().isdigit())

        while True:
            kalan = bitis - loop.time()
            if kalan <= 0:
                await ctx.send(f"⏰ Süre bitti! Tuttuğum sayı **{sayi}** idi.")
                return
            try:
                m = await bot.wait_for("message", check=kontrol, timeout=kalan)
            except asyncio.TimeoutError:
                await ctx.send(f"⏰ Süre bitti! Tuttuğum sayı **{sayi}** idi.")
                return
            tahmin = int(m.content.strip())
            tahmin_sayisi += 1
            if tahmin == sayi:
                puan_ekle(ctx.guild, m.author)
                await ctx.send(f"🎉 {m.author.mention} buldu! Sayı **{sayi}** idi. "
                               f"({tahmin_sayisi} tahminde, +1 puan)")
                return
            elif tahmin < sayi:
                await m.reply("⬆️ Daha büyük!", mention_author=False)
            else:
                await m.reply("⬇️ Daha küçük!", mention_author=False)
    finally:
        AKTIF.discard(ctx.channel.id)


# ================= FUTBOL OYUNLARI =================
# Türkçe yazılışlar ve kısaltmalar -> asıl takım adı (hepsi küçük harf, Türkçe harfsiz)
ALIASLAR = {
    "barselona": "barcelona", "barca": "barcelona", "barsa": "barcelona",
    "reyal madrid": "real madrid", "realmadrid": "real madrid",
    "atletiko madrid": "atletico madrid", "atletico": "atletico madrid",
    "manchester yunayted": "manchester united", "man united": "manchester united",
    "manu": "manchester united", "mu": "manchester united", "yunayted": "manchester united",
    "man city": "manchester city", "city": "manchester city", "manchester siti": "manchester city",
    "celsi": "chelsea", "chelsi": "chelsea", "cheisi": "chelsea",
    "liverpul": "liverpool", "spurs": "tottenham", "totenham": "tottenham",
    "tottenham hotspur": "tottenham", "newcastle united": "newcastle",
    "leicester city": "leicester", "wolverhampton": "wolves", "aston vila": "aston villa",
    "bayern": "bayern munich", "bayern munih": "bayern munich", "bayern munchen": "bayern munich",
    "dortmund": "borussia dortmund", "bvb": "borussia dortmund",
    "gladbach": "borussia monchengladbach", "monchengladbach": "borussia monchengladbach",
    "leverkusen": "bayer leverkusen", "bayer": "bayer leverkusen",
    "volfsburg": "wolfsburg", "sansalke": "schalke", "schalke 04": "schalke",
    "eintracht": "eintracht frankfurt", "frankfurt": "eintracht frankfurt",
    "leipzig": "rb leipzig", "salzburg": "red bull salzburg", "bremen": "werder bremen",
    "juve": "juventus", "inter milan": "inter", "internazionale": "inter", "inter milano": "inter",
    "ac milan": "milan", "paris": "psg", "paris saint germain": "psg",
    "pari sen jermen": "psg", "pari sen jirmen": "psg",
    "olimpik lyon": "lyon", "marsilya": "marseille", "monako": "monaco",
    "sevilya": "sevilla", "valensiya": "valencia",
    "ayaks": "ajax", "ajaks": "ajax", "benfika": "benfica", "lizbon": "sporting",
    "sporting lizbon": "sporting", "seltik": "celtic",
    "fener": "fenerbahce", "fb": "fenerbahce", "gs": "galatasaray", "cimbom": "galatasaray",
    "gala": "galatasaray", "bjk": "besiktas", "kartal": "besiktas", "ts": "trabzonspor",
    "trabzon": "trabzonspor", "istanbul basaksehir": "basaksehir",
    "sakarya": "sakaryaspor", "bursa": "bursaspor", "antalya": "antalyaspor",
    "eskisehir": "eskisehirspor", "konya": "konyaspor", "kayseri": "kayserispor",
    "alanya": "alanyaspor", "gaziantep": "gaziantepspor",
    "miami": "inter miami", "galaxy": "la galaxy", "hilal": "al hilal",
    "nasr": "al nassr", "al nasr": "al nassr", "ittihad": "al ittihad",
    "zagreb": "dinamo zagreb",
    "crvena zvezda": "red star belgrade", "red star": "red star belgrade",
    "sahtar": "shakhtar donetsk", "shakhtar": "shakhtar donetsk",
    "dinamo kiev": "dynamo kyiv", "olimpiakos": "olympiacos",
    "panatinaikos": "panathinaikos", "eindhoven": "psv", "feyenord": "feyenoord",
}

# Takım -> o takımda oynayan oyuncular (logo / takım tahmini için)
TAKIM_INDEX = {}
for _ad, _tk in OYUNCULAR.items():
    for _t in _tk:
        TAKIM_INDEX.setdefault(norm(_t), {"ad": _t, "oyuncular": []})["oyuncular"].append(_ad)
POPULER = [v["ad"] for v in TAKIM_INDEX.values() if len(v["oyuncular"]) >= 8]

SIRA = []


def siradaki_oyuncu():
    global SIRA
    if not SIRA:
        SIRA = list(OYUNCULAR.keys())
        random.shuffle(SIRA)
    return SIRA.pop()


def dogru_mu(cevap, takimlar):
    c = norm(cevap)
    c = ALIASLAR.get(c, c)
    gecerli = [norm(t) for t in takimlar]
    if c in gecerli:
        return True
    # "bayern" yazınca "bayern munich" da kabul edilsin
    if len(c) >= 4 and any(t.startswith(c) for t in gecerli):
        return True
    return False


def isim_dogru_mu(tahmin, isim):
    t = norm(tahmin)
    n = norm(isim)
    if t == n:
        return True
    return len(t) >= 4 and t in n.split()  # sadece soyadı yazmak da olur


async def oyuncu_sor(ctx, izinli=None, sure=20, baslik="⚽"):
    """3-2-1 sayar, oyuncuyu söyler, doğru takımı yazan ilk mesajı döndürür."""
    isim = siradaki_oyuncu()
    takimlar = OYUNCULAR[isim]

    msg = await ctx.send(f"{baslik} Hazır olun...")
    for s in ["3️⃣", "2️⃣", "1️⃣"]:
        await asyncio.sleep(1)
        await msg.edit(content=s)
    await asyncio.sleep(1)
    await msg.edit(content=f"{baslik}\n⚽ Oyuncu: **{isim}**\n"
                           f"Hangi takımda oynadı? Chat'e yaz! ({sure} saniye)")

    def kontrol(m):
        if m.channel != ctx.channel or m.author.bot:
            return False
        if izinli is not None and m.author.id not in izinli:
            return False
        return dogru_mu(m.content, takimlar)

    try:
        m = await bot.wait_for("message", check=kontrol, timeout=sure)
    except asyncio.TimeoutError:
        m = None
    return m, isim, takimlar


async def tepki_ekle(m, emoji):
    try:
        await m.add_reaction(emoji)
    except Exception:
        pass


# ---------------- FUTBOL ----------------
@bot.command(aliases=["oyuncu"])
async def futbol(ctx):
    if ctx.channel.id in AKTIF:
        await ctx.send("Bu kanalda zaten bir oyun var, bitmesini bekle! ⏳")
        return
    AKTIF.add(ctx.channel.id)
    try:
        m, isim, takimlar = await oyuncu_sor(ctx)
        if m:
            puan_ekle(ctx.guild, m.author)
            await tepki_ekle(m, "✅")
            await ctx.send(f"✅ {m.author.mention} bildi! (+1 puan)\n"
                           f"**{isim}** şu takımlarda oynadı: {', '.join(takimlar)}")
        else:
            await ctx.send(f"⏰ Süre bitti! **{isim}** şu takımlarda oynadı: {', '.join(takimlar)}")
    finally:
        AKTIF.discard(ctx.channel.id)


# ---------------- 4 ŞIK QUIZ ----------------
class QuizButton(discord.ui.Button):
    def __init__(self, metin, dogru):
        super().__init__(label=metin[:80], style=discord.ButtonStyle.primary)
        self.dogru = dogru

    async def callback(self, interaction: discord.Interaction):
        v = self.view
        if interaction.user.id in v.cevaplayanlar:
            await interaction.response.send_message("Zaten cevap verdin, başkaları bilsin!",
                                                    ephemeral=True)
            return
        v.cevaplayanlar.add(interaction.user.id)
        if not self.dogru:
            await interaction.response.send_message("❌ Yanlış! Başkası bilebilir...", ephemeral=True)
            return
        v.bitti = True
        v.renklendir()
        puan_ekle(interaction.guild, interaction.user)
        v.stop()
        await interaction.response.edit_message(
            content=f"{v.soru}\n\n✅ {interaction.user.mention} doğru bildi! (+1 puan)\n{v.aciklama}",
            view=v)


class QuizView(discord.ui.View):
    def __init__(self, soru, secenekler, dogru, aciklama, sure=25):
        super().__init__(timeout=sure)
        self.soru, self.dogru, self.aciklama = soru, dogru, aciklama
        self.cevaplayanlar = set()
        self.bitti = False
        self.message = None
        for s in secenekler:
            self.add_item(QuizButton(s, s == dogru))

    def renklendir(self):
        for b in self.children:
            b.disabled = True
            b.style = discord.ButtonStyle.success if b.dogru else discord.ButtonStyle.secondary

    async def on_timeout(self):
        if self.bitti:
            return
        self.renklendir()
        try:
            await self.message.edit(
                content=f"{self.soru}\n\n⏰ Süre bitti! Doğru cevap: **{self.dogru}**\n{self.aciklama}",
                view=self)
        except Exception:
            pass


def quiz_olustur():
    isim = random.choice(list(OYUNCULAR))
    takimlar = OYUNCULAR[isim]
    oynanan = {norm(t) for t in takimlar}
    yok = [t for t in POPULER if norm(t) not in oynanan]
    dogru = random.choice(takimlar)
    secenekler = [dogru] + random.sample(yok, 3)
    random.shuffle(secenekler)
    soru = f"🧠 **{isim}** aşağıdaki takımlardan hangisinde oynadı?"
    aciklama = f"{isim} şu takımlarda oynadı: {', '.join(takimlar)}"
    return soru, secenekler, dogru, aciklama


@bot.command()
async def quiz(ctx):
    soru, secenekler, dogru, aciklama = quiz_olustur()
    view = QuizView(soru, secenekler, dogru, aciklama)
    view.message = await ctx.send(f"{soru}\n(25 saniye, ilk doğru bilen kazanır)", view=view)


# ---------------- GÜNÜN FUTBOLCUSU ----------------
GUNLUK_MAKS = 6
GUNLUK_COZEN = set()
GUNLUK_DENEME = {}


def gunun_oyuncusu():
    tarih = datetime.date.today().isoformat()
    isim = random.Random(tarih).choice(sorted(OYUNCULAR))
    return tarih, isim


def gunluk_ipuclari(isim, takimlar, seviye):
    satirlar = [f"🕵️ {len(takimlar)} takımda oynadı. İsmi {len(isim.split())} kelime, "
                f"toplam {sum(c.isalpha() for c in isim)} harf."]
    if seviye >= 1:
        satirlar.append(f"1️⃣ Takımlarından biri: **{takimlar[0]}**")
    if seviye >= 2 and len(takimlar) > 1:
        satirlar.append(f"2️⃣ Bir takımı daha: **{takimlar[-1]}**")
    if seviye >= 3:
        satirlar.append("3️⃣ Tüm takımları: " + ", ".join(takimlar))
    if seviye >= 4:
        satirlar.append(f"4️⃣ İsmi **{isim[0]}** harfiyle başlıyor")
    return satirlar


@bot.command(aliases=["gun", "gunluk"])
async def gunun(ctx, *, tahmin: str = None):
    tarih, isim = gunun_oyuncusu()
    takimlar = OYUNCULAR[isim]
    anahtar = (tarih, ctx.author.id)

    if anahtar in GUNLUK_COZEN:
        await ctx.send("Bugünkü futbolcuyu zaten bildin! 🎉 Yarın yenisi gelir.")
        return
    yanlis = GUNLUK_DENEME.get(anahtar, 0)
    if yanlis >= GUNLUK_MAKS:
        await ctx.send("Bugünkü haklarını doldurdun, yarın yeni futbolcuyla tekrar dene!")
        return

    if tahmin is None:
        ipuclari = "\n".join(gunluk_ipuclari(isim, takimlar, yanlis))
        await ctx.send(f"🔎 **GÜNÜN FUTBOLCUSU**\n{ipuclari}\n\n"
                       f"Tahmin için: `!gunun Oyuncu Adı` ({GUNLUK_MAKS - yanlis} hakkın var)")
        return

    try:
        await ctx.message.delete()  # cevap herkese görünmesin
    except Exception:
        pass

    if isim_dogru_mu(tahmin, isim):
        GUNLUK_COZEN.add(anahtar)
        puan_ekle(ctx.guild, ctx.author, 3)
        await ctx.send(f"🎉 {ctx.author.mention} günün futbolcusunu buldu: **{isim}**! (+3 puan)")
        return

    yanlis += 1
    GUNLUK_DENEME[anahtar] = yanlis
    kalan = GUNLUK_MAKS - yanlis
    if kalan <= 0:
        await ctx.send(f"❌ {ctx.author.mention} yanlış, hakların bitti. Yarın tekrar dene!")
    else:
        ipuclari = "\n".join(gunluk_ipuclari(isim, takimlar, yanlis))
        await ctx.send(f"❌ {ctx.author.mention} yanlış tahmin! Yeni ipucu:\n{ipuclari}\n"
                       f"({kalan} hakkın kaldı)")


# ---------------- DÜELLO ----------------
class DuelloKabul(discord.ui.View):
    def __init__(self, rakip):
        super().__init__(timeout=30)
        self.rakip = rakip
        self.kabul = False

    @discord.ui.button(label="Kabul Et", emoji="⚔️", style=discord.ButtonStyle.success)
    async def kabul_et(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.rakip:
            await interaction.response.send_message("Bu düello sana gelmedi!", ephemeral=True)
            return
        self.kabul = True
        self.stop()
        await interaction.response.edit_message(content="⚔️ Düello kabul edildi! Başlıyoruz...",
                                                view=None)


@bot.command(aliases=["düello", "duel"])
async def duello(ctx, rakip: discord.Member):
    if rakip.bot or rakip == ctx.author:
        await ctx.send("Başka bir arkadaşını etiketle!")
        return
    if ctx.channel.id in AKTIF:
        await ctx.send("Bu kanalda zaten bir oyun var, bitmesini bekle! ⏳")
        return

    view = DuelloKabul(rakip)
    davet = await ctx.send(f"⚔️ {rakip.mention}, {ctx.author.mention} seni futbolcu düellosuna "
                           f"çağırdı! İlk 5 puanı alan kazanır.", view=view)
    await view.wait()
    if not view.kabul:
        await davet.edit(content="⌛ Düello kabul edilmedi.", view=None)
        return

    if ctx.channel.id in AKTIF:
        return
    AKTIF.add(ctx.channel.id)
    try:
        a, b = ctx.author, rakip
        puan = {a.id: 0, b.id: 0}
        tur, bos = 0, 0
        while max(puan.values()) < 5 and tur < 15 and bos < 3:
            tur += 1
            m, isim, takimlar = await oyuncu_sor(ctx, izinli={a.id, b.id}, baslik=f"⚔️ Tur {tur}")
            if m:
                puan[m.author.id] += 1
                bos = 0
                await tepki_ekle(m, "✅")
                await ctx.send(f"✅ {m.author.mention} aldı! ({isim}: {', '.join(takimlar)})\n"
                               f"**Skor:** {a.display_name} {puan[a.id]} - {puan[b.id]} {b.display_name}")
            else:
                bos += 1
                await ctx.send(f"⏰ Kimse bilemedi! ({isim}: {', '.join(takimlar)})")
            await asyncio.sleep(2)

        if puan[a.id] == puan[b.id]:
            await ctx.send(f"🤝 Düello berabere bitti! {puan[a.id]} - {puan[b.id]}")
        else:
            kazanan = a if puan[a.id] > puan[b.id] else b
            puan_ekle(ctx.guild, kazanan, 2)
            await ctx.send(f"🏆 Düelloyu {kazanan.mention} kazandı! "
                           f"({puan[a.id]} - {puan[b.id]}) (+2 puan)")
    finally:
        AKTIF.discard(ctx.channel.id)


# ---------------- ADAM ASMACA ----------------
def asmaca_goster(isim, dogru):
    parcalar = []
    for c in isim:
        if c == " ":
            parcalar.append("/")
        elif not c.isalpha():
            parcalar.append(c)
        elif norm(c) in dogru:
            parcalar.append(c.upper())
        else:
            parcalar.append("_")
    return " ".join(parcalar)


@bot.command(aliases=["adamasmaca"])
async def asmaca(ctx):
    if ctx.channel.id in AKTIF:
        await ctx.send("Bu kanalda zaten bir oyun var, bitmesini bekle! ⏳")
        return
    AKTIF.add(ctx.channel.id)
    try:
        isim = random.choice(list(OYUNCULAR))
        takimlar = OYUNCULAR[isim]
        harfler = {norm(c) for c in isim if c.isalpha()}
        dogru, yanlis, can = set(), [], 7
        ipucu = random.choice(takimlar)

        def durum():
            return (f"🔤 **ADAM ASMACA** (futbolcu adı)\n`{asmaca_goster(isim, dogru)}`\n"
                    f"💡 İpucu: bu oyuncu **{ipucu}** takımında oynadı\n"
                    f"❤️ Can: {can} | Yanlış harfler: {', '.join(yanlis) or '-'}\n"
                    f"Chat'e tek harf yaz! Adı biliyorsan direkt yaz.")

        await ctx.send(durum())

        def kontrol(m):
            return m.channel == ctx.channel and not m.author.bot

        while True:
            try:
                m = await bot.wait_for("message", check=kontrol, timeout=60)
            except asyncio.TimeoutError:
                await ctx.send(f"⏰ Süre doldu! Oyuncu **{isim}** idi. ({', '.join(takimlar)})")
                return

            g = norm(m.content)
            if isim_dogru_mu(m.content, isim):
                puan_ekle(ctx.guild, m.author, 2)
                await ctx.send(f"🎉 {m.author.mention} buldu: **{isim}**! (+2 puan)\n"
                               f"Takımları: {', '.join(takimlar)}")
                return
            if len(g) == 1 and g.isalpha():
                if g in dogru or g.upper() in yanlis:
                    continue
                if g in harfler:
                    dogru.add(g)
                else:
                    yanlis.append(g.upper())
                    can -= 1
                if harfler <= dogru:
                    puan_ekle(ctx.guild, m.author, 2)
                    await ctx.send(f"🎉 {m.author.mention} son harfi buldu: **{isim}**! (+2 puan)\n"
                                   f"Takımları: {', '.join(takimlar)}")
                    return
                if can <= 0:
                    await ctx.send(f"💀 Canların bitti! Oyuncu **{isim}** idi. ({', '.join(takimlar)})")
                    return
                await ctx.send(durum())
    finally:
        AKTIF.discard(ctx.channel.id)


# ---------------- KAÇ TAKIM ----------------
@bot.command(aliases=["transfer"])
async def kactakim(ctx):
    if ctx.channel.id in AKTIF:
        await ctx.send("Bu kanalda zaten bir oyun var, bitmesini bekle! ⏳")
        return
    AKTIF.add(ctx.channel.id)
    try:
        isim = random.choice(list(OYUNCULAR))
        takimlar = OYUNCULAR[isim]
        sayi = len(takimlar)
        await ctx.send(f"🔄 **{isim}** listemizdeki kaç takımda oynadı? Sayıyı yaz! (20 saniye)")
        loop = asyncio.get_running_loop()
        bitis = loop.time() + 20

        def kontrol(m):
            return (m.channel == ctx.channel and not m.author.bot
                    and m.content.strip().isdigit())

        while True:
            kalan = bitis - loop.time()
            if kalan <= 0:
                break
            try:
                m = await bot.wait_for("message", check=kontrol, timeout=kalan)
            except asyncio.TimeoutError:
                break
            if int(m.content.strip()) == sayi:
                puan_ekle(ctx.guild, m.author)
                await ctx.send(f"✅ {m.author.mention} bildi, **{sayi}** takım! (+1 puan)\n"
                               f"{', '.join(takimlar)}")
                return
            await tepki_ekle(m, "❌")
        await ctx.send(f"⏰ Süre bitti! **{isim}** {sayi} takımda oynadı: {', '.join(takimlar)}")
    finally:
        AKTIF.discard(ctx.channel.id)


# ---------------- LOGO / TAKIM TAHMİNİ ----------------
@bot.command(aliases=["takimtahmin"])
async def logo(ctx):
    """Gerçek logo göndermek yerine, takımda oynayan oyuncular ipucu olarak verilir."""
    if ctx.channel.id in AKTIF:
        await ctx.send("Bu kanalda zaten bir oyun var, bitmesini bekle! ⏳")
        return
    AKTIF.add(ctx.channel.id)
    try:
        uygun = [v for v in TAKIM_INDEX.values() if len(v["oyuncular"]) >= 5]
        takim = random.choice(uygun)
        ipuclari = random.sample(takim["oyuncular"], 4)
        puanlar = [3, 2, 1, 1]

        mesaj = await ctx.send("🛡️ Hangi takım? İpuçları geliyor, ne kadar erken bilirsen o kadar çok puan!")

        def kontrol(m):
            return (m.channel == ctx.channel and not m.author.bot
                    and dogru_mu(m.content, [takim["ad"]]))

        for i in range(4):
            satirlar = "\n".join(f"{n + 1}. {p}" for n, p in enumerate(ipuclari[:i + 1]))
            await mesaj.edit(content=f"🛡️ **Bu takımda oynayan oyuncular:**\n{satirlar}\n\n"
                                     f"Hangi takım? Chat'e yaz!")
            try:
                m = await bot.wait_for("message", check=kontrol, timeout=8)
            except asyncio.TimeoutError:
                continue
            puan_ekle(ctx.guild, m.author, puanlar[i])
            await tepki_ekle(m, "✅")
            await ctx.send(f"✅ {m.author.mention} bildi: **{takim['ad']}**! (+{puanlar[i]} puan)")
            return
        await ctx.send(f"⏰ Süre bitti! Takım **{takim['ad']}** idi.")
    finally:
        AKTIF.discard(ctx.channel.id)


# ================= BİLGİ OYUNLARI =================
def metin_dogru(cevap, adaylar):
    """Büyük/küçük harf ve Türkçe karakterleri yok sayar. 'yuzuklerin' gibi baş kısım da olur."""
    c = norm(cevap)
    adaylar = [norm(a) for a in adaylar]
    if c in adaylar:
        return True
    return len(c) >= 5 and any(a.startswith(c) for a in adaylar)


def tr_upper(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def bayrak_emoji(kod):
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in kod)


async def cevap_bekle(ctx, kontrol, sure):
    try:
        return await bot.wait_for("message", check=kontrol, timeout=sure)
    except asyncio.TimeoutError:
        return None


# ---------------- BAYRAK TAHMİN ----------------
@bot.command(name="bayrak-tahmin", aliases=["bayrak", "bayraktahmin"])
async def bayrak_tahmin(ctx):
    if ctx.channel.id in AKTIF:
        await ctx.send("Bu kanalda zaten bir oyun var, bitmesini bekle! ⏳")
        return
    AKTIF.add(ctx.channel.id)
    try:
        kod = random.choice(list(BAYRAKLAR))
        ad, takma = BAYRAKLAR[kod]
        await ctx.send(f"🏳️ Bu hangi ülkenin bayrağı? (20 saniye)\n# {bayrak_emoji(kod)}")

        def kontrol(m):
            return (m.channel == ctx.channel and not m.author.bot
                    and metin_dogru(m.content, [ad] + takma))

        m = await cevap_bekle(ctx, kontrol, 20)
        if m:
            puan_ekle(ctx.guild, m.author)
            await tepki_ekle(m, "✅")
            await ctx.send(f"✅ {m.author.mention} bildi: **{ad}**! (+1 puan)")
        else:
            await ctx.send(f"⏰ Süre bitti! Doğru cevap: **{ad}**")
    finally:
        AKTIF.discard(ctx.channel.id)


# ---------------- EMOJİ TAHMİN ----------------
@bot.command(name="emoji-tahmin", aliases=["emoji", "emojitahmin"])
async def emoji_tahmin(ctx):
    if ctx.channel.id in AKTIF:
        await ctx.send("Bu kanalda zaten bir oyun var, bitmesini bekle! ⏳")
        return
    AKTIF.add(ctx.channel.id)
    try:
        emojiler, ad, takma = random.choice(FILMLER)
        mesaj = await ctx.send(f"🎬 Bu emojiler hangi film/diziyi anlatıyor? (30 saniye)\n# {emojiler}")

        def kontrol(m):
            return (m.channel == ctx.channel and not m.author.bot
                    and metin_dogru(m.content, [ad] + takma))

        m = await cevap_bekle(ctx, kontrol, 15)
        if not m:
            await mesaj.edit(content=f"🎬 Bu emojiler hangi film/diziyi anlatıyor?\n# {emojiler}\n"
                                     f"💡 İpucu: **{len(ad)}** harfli, **{ad[0]}** ile başlıyor")
            m = await cevap_bekle(ctx, kontrol, 15)
        if m:
            puan_ekle(ctx.guild, m.author, 2)
            await tepki_ekle(m, "✅")
            await ctx.send(f"✅ {m.author.mention} bildi: **{ad}**! (+2 puan)")
        else:
            await ctx.send(f"⏰ Süre bitti! Cevap: **{ad}**")
    finally:
        AKTIF.discard(ctx.channel.id)


# ---------------- MATEMATİK ----------------
def matematik_sorusu():
    tur = random.choice(["topla", "cikar", "carp", "bol", "karma"])
    if tur == "topla":
        a, b = random.randint(10, 500), random.randint(10, 500)
        return f"{a} + {b}", a + b
    if tur == "cikar":
        a = random.randint(100, 900)
        b = random.randint(10, a)
        return f"{a} - {b}", a - b
    if tur == "carp":
        a, b = random.randint(6, 30), random.randint(3, 19)
        return f"{a} × {b}", a * b
    if tur == "bol":
        b, c = random.randint(2, 15), random.randint(2, 30)
        return f"{b * c} ÷ {b}", c
    a, b, c = random.randint(5, 60), random.randint(2, 12), random.randint(2, 12)
    return f"{a} + {b} × {c}", a + b * c


@bot.command(aliases=["math", "islem"])
async def matematik(ctx):
    if ctx.channel.id in AKTIF:
        await ctx.send("Bu kanalda zaten bir oyun var, bitmesini bekle! ⏳")
        return
    AKTIF.add(ctx.channel.id)
    try:
        ifade, cevap = matematik_sorusu()
        await ctx.send(f"🧮 İşlemi çöz: **{ifade}** = ?  (25 saniye)")
        loop = asyncio.get_running_loop()
        bitis = loop.time() + 25

        def kontrol(m):
            return (m.channel == ctx.channel and not m.author.bot
                    and m.content.strip().lstrip("-").isdigit())

        while True:
            kalan = bitis - loop.time()
            if kalan <= 0:
                break
            m = await cevap_bekle(ctx, kontrol, kalan)
            if m is None:
                break
            if int(m.content.strip()) == cevap:
                puan_ekle(ctx.guild, m.author)
                await tepki_ekle(m, "✅")
                await ctx.send(f"✅ {m.author.mention} bildi! {ifade} = **{cevap}** (+1 puan)")
                return
            await tepki_ekle(m, "❌")
        await ctx.send(f"⏰ Süre bitti! {ifade} = **{cevap}**")
    finally:
        AKTIF.discard(ctx.channel.id)


# ---------------- BİLGİ YARIŞMASI ----------------
@bot.command(name="bilgi-yarismasi", aliases=["bilgi", "bilgiyarismasi"])
async def bilgi_yarismasi(ctx):
    soru, dogru, yanlislar = random.choice(BILGI)
    secenekler = [dogru] + list(yanlislar)
    random.shuffle(secenekler)
    metin = f"📚 **{soru}**"
    view = QuizView(metin, secenekler, dogru, f"Doğru cevap: **{dogru}**", sure=30)
    view.message = await ctx.send(f"{metin}\n(30 saniye, ilk doğru bilen kazanır)", view=view)


# ---------------- KELİME BULMACA ----------------
@bot.command(aliases=["kelimebulmaca"])
async def kelime(ctx):
    if ctx.channel.id in AKTIF:
        await ctx.send("Bu kanalda zaten bir oyun var, bitmesini bekle! ⏳")
        return
    AKTIF.add(ctx.channel.id)
    try:
        sozcuk = random.choice(KELIMELER)
        harfler = list(sozcuk)
        for _ in range(30):
            random.shuffle(harfler)
            if "".join(harfler) != sozcuk:
                break
        gosterim = " ".join(tr_upper(h) for h in harfler)
        mesaj = await ctx.send(f"🔀 Karışık harflerden kelimeyi bul! ({len(sozcuk)} harfli, 30 saniye)\n"
                               f"# {gosterim}")

        def kontrol(m):
            return (m.channel == ctx.channel and not m.author.bot
                    and norm(m.content) == norm(sozcuk))

        m = await cevap_bekle(ctx, kontrol, 15)
        if not m:
            await mesaj.edit(content=f"🔀 Karışık harflerden kelimeyi bul! ({len(sozcuk)} harfli)\n"
                                     f"# {gosterim}\n💡 İpucu: **{tr_upper(sozcuk[0])}** ile başlıyor")
            m = await cevap_bekle(ctx, kontrol, 15)
        if m:
            puan_ekle(ctx.guild, m.author)
            await tepki_ekle(m, "✅")
            await ctx.send(f"✅ {m.author.mention} buldu: **{sozcuk}**! (+1 puan)")
        else:
            await ctx.send(f"⏰ Süre bitti! Kelime: **{sozcuk}**")
    finally:
        AKTIF.discard(ctx.channel.id)



# ================= SELAM CEVABI =================
SELAM_SET = {"sa", "slm", "selamun aleykum", "selamunaleykum"}
MERHABA_SET = {"selam", "merhaba", "mrb"}


@bot.event
async def on_message(message):
    if message.author.bot:
        return
    yazi = norm(message.content)
    if yazi in SELAM_SET:
        await message.reply("Aleyküm selam! Nasılsın? İnşallah iyisindir. Komutlar için `!yardim` yaz.",
                            mention_author=False)
    elif yazi in MERHABA_SET:
        await message.reply("Selam! 👋", mention_author=False)
    await bot.process_commands(message)  # bu satır olmazsa hiçbir komut çalışmaz


# ================= BOTU KAPAT (sadece bot sahibi) =================
@bot.command(aliases=["durdur"])
@commands.is_owner()
async def kapat(ctx):
    await ctx.send("👋 Bot kapanıyor...")
    await bot.close()


# ================= EK MODÜLLER =================
import lig          # PES lig komutları
lig.kur(bot)

import kurulum      # sunucu kurulumu + moderasyon
kurulum.kur(bot)

import yardim       # !yardim kontrol paneli
yardim.kur(bot)


import hosgeldin
hosgeldin.kur(bot)

token = os.getenv("TOKEN")
print("TOKEN VAR MI:", token is not None)
print("TOKEN UZUNLUK:", len(token) if token else 0)
print("GİZLİ KARAKTER VAR MI:", token != token.strip() if token else "YOK")")

bot.run(token.strip())
