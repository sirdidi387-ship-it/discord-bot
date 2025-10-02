import discord
from discord.ext import commands, tasks
import aiohttp
import os
from datetime import datetime
import asyncio
import json
import logging
from io import BytesIO
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from services.fortnite_api import FortniteApiClient
from commands import shop, cosmetics, main_commands

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class FortniteBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix='/', intents=intents)
        self.http_session = None
        self.api_client = None
    
    async def setup_hook(self):
        self.http_session = aiohttp.ClientSession()
        self.api_client = FortniteApiClient(
            api_key=os.getenv('FORTNITE_API_KEY'),
            session=self.http_session
        )
        
        await shop.setup(self, self.api_client)
        await cosmetics.setup(self, self.api_client)
        await main_commands.setup(
            self, 
            self.api_client, 
            create_news_embed, 
            create_stats_chart, 
            create_comparison_chart,
            user_favorites,
            save_favorites
        )
        
        logger.info('✅ HTTP session creata')
        logger.info('✅ Moduli caricati: shop, cosmetics, main_commands')
        
        logger.info('🔄 Sincronizzazione slash commands...')
        await self.tree.sync()
        logger.info('✅ Slash commands sincronizzati')
    
    async def close(self):
        if self.http_session:
            await self.http_session.close()
            logger.info('✅ HTTP session chiusa')
        await super().close()


bot = FortniteBot()

FORTNITE_API_KEY = os.getenv('FORTNITE_API_KEY')
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
CHANNEL_ID = int(os.getenv('CHANNEL_ID', '0'))

last_shop_hash = None
last_news_hash = None
user_favorites = {}

FAVORITES_FILE = 'favorites.json'


def load_favorites():
    global user_favorites
    try:
        if os.path.exists(FAVORITES_FILE):
            with open(FAVORITES_FILE, 'r', encoding='utf-8') as f:
                user_favorites = json.load(f)
                logger.info(f'✅ Preferiti caricati: {len(user_favorites)} utenti')
    except Exception as e:
        logger.error(f'Errore caricamento preferiti: {e}')
        user_favorites = {}


def save_favorites():
    try:
        with open(FAVORITES_FILE, 'w', encoding='utf-8') as f:
            json.dump(user_favorites, f, ensure_ascii=False, indent=2)
        logger.info('✅ Preferiti salvati')
    except Exception as e:
        logger.error(f'Errore salvataggio preferiti: {e}')


def create_stats_chart(stats_data, username):
    fig, ax = plt.subplots(figsize=(10, 6), facecolor='#2C2F33')
    ax.set_facecolor('#23272A')
    
    categories = ['Kills', 'Vittorie', 'Top 10', 'Partite']
    values = [
        stats_data.get('kills', 0),
        stats_data.get('wins', 0),
        stats_data.get('top10', 0),
        stats_data.get('matches', 0) / 10
    ]
    
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A']
    bars = ax.barh(categories, values, color=colors)
    
    ax.set_xlabel('Valore', color='white', fontsize=12)
    ax.set_title(f'Statistiche di {username}', color='white', fontsize=16, fontweight='bold')
    ax.tick_params(colors='white')
    ax.spines['bottom'].set_color('white')
    ax.spines['left'].set_color('white')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    for bar in bars:
        width = bar.get_width()
        ax.text(width, bar.get_y() + bar.get_height()/2, 
                f'{int(width)}', 
                ha='left', va='center', color='white', fontweight='bold')
    
    buf = BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png', facecolor='#2C2F33')
    buf.seek(0)
    plt.close()
    return buf


def create_comparison_chart(data1, data2, user1, user2):
    fig, ax = plt.subplots(figsize=(12, 7), facecolor='#2C2F33')
    ax.set_facecolor('#23272A')
    
    categories = ['K/D', 'Vittorie', 'Win Rate %', 'Kills', 'Top 10']
    
    kills1 = data1.get('kills', 0)
    deaths1 = max(data1.get('deaths', 1), 1)
    kills2 = data2.get('kills', 0)
    deaths2 = max(data2.get('deaths', 1), 1)
    
    kd1 = kills1 / deaths1
    kd2 = kills2 / deaths2
    
    wins1 = data1.get('wins', 0)
    wins2 = data2.get('wins', 0)
    matches1 = max(data1.get('matches', 1), 1)
    matches2 = max(data2.get('matches', 1), 1)
    
    wr1 = (wins1 / matches1) * 100
    wr2 = (wins2 / matches2) * 100
    
    top10_1 = data1.get('top10', 0)
    top10_2 = data2.get('top10', 0)
    
    values1 = [kd1, wins1, wr1, kills1, top10_1]
    values2 = [kd2, wins2, wr2, kills2, top10_2]
    
    x = range(len(categories))
    width = 0.35
    
    bars1 = ax.bar([i - width/2 for i in x], values1, width, label=user1, color='#FF6B6B')
    bars2 = ax.bar([i + width/2 for i in x], values2, width, label=user2, color='#4ECDC4')
    
    ax.set_ylabel('Valore', color='white', fontsize=12)
    ax.set_title(f'Confronto: {user1} vs {user2}', color='white', fontsize=16, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(categories, color='white')
    ax.tick_params(colors='white')
    ax.legend(facecolor='#23272A', edgecolor='white', fontsize=10)
    
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}',
                    ha='center', va='bottom', color='white', fontsize=8)
    
    ax.spines['bottom'].set_color('white')
    ax.spines['left'].set_color('white')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    buf = BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png', facecolor='#2C2F33')
    buf.seek(0)
    plt.close()
    return buf


def create_news_embed(news_data):
    embed = discord.Embed(
        title="📰 Ultime Notizie di Fortnite",
        description="Novità dal mondo di Fortnite!",
        color=discord.Color.blue(),
        timestamp=datetime.utcnow()
    )
    
    if news_data and 'data' in news_data and 'br' in news_data['data']:
        motds = news_data['data']['br'].get('motds', [])
        for i, motd in enumerate(motds[:3]):
            title = motd.get('title', 'Notizia')
            body = motd.get('body', 'Nessuna descrizione disponibile')
            embed.add_field(name=f"📌 {title}", value=body[:200], inline=False)
    
    embed.set_footer(text="Aggiornato")
    return embed


@tasks.loop(minutes=30)
async def check_shop():
    global last_shop_hash
    
    if CHANNEL_ID == 0:
        return
    
    try:
        shop_data = await bot.api_client.get_shop()
        if shop_data:
            current_hash = json.dumps(shop_data, sort_keys=True)
            
            if last_shop_hash is None:
                last_shop_hash = current_hash
                logger.info("✅ Shop inizializzato")
            elif current_hash != last_shop_hash:
                last_shop_hash = current_hash
                channel = bot.get_channel(CHANNEL_ID)
                if channel:
                    from models.shop import Shop
                    from views.shop_view import ShopSectionPaginator
                    
                    shop = Shop.from_api(shop_data)
                    view = ShopSectionPaginator(shop)
                    embed = view.create_embed()
                    
                    await channel.send("🔔 **Il negozio di Fortnite è stato aggiornato!**", embed=embed, view=view)
                    logger.info("✅ Notifica shop inviata")
                    
                    await check_favorite_items(shop_data, channel)
    except Exception as e:
        logger.error(f"Errore nel controllo shop: {e}")


async def check_favorite_items(shop_data, channel):
    if not shop_data or 'data' not in shop_data:
        return
    
    shop_items = []
    for section in ['featured', 'daily', 'specialFeatured']:
        if section in shop_data['data'] and shop_data['data'][section]:
            for entry in shop_data['data'][section]['entries']:
                if 'items' in entry and entry['items']:
                    for item in entry['items']:
                        shop_items.append(item.get('name', '').lower())
    
    for user_id, favorites in user_favorites.items():
        matched_items = [fav for fav in favorites if fav.lower() in shop_items]
        if matched_items:
            try:
                user = await bot.fetch_user(int(user_id))
                embed = discord.Embed(
                    title="⭐ I tuoi preferiti sono nel negozio!",
                    description=f"Gli oggetti che hai aggiunto ai preferiti sono ora disponibili!",
                    color=discord.Color.gold()
                )
                embed.add_field(name="Oggetti disponibili:", value="\n".join([f"• **{item}**" for item in matched_items]))
                await user.send(embed=embed)
                logger.info(f"✅ Notifica preferiti inviata a {user.name}")
            except Exception as e:
                logger.error(f"Errore invio notifica preferiti: {e}")


@tasks.loop(minutes=15)
async def check_news():
    global last_news_hash
    
    if CHANNEL_ID == 0:
        return
    
    try:
        news_data = await bot.api_client.get_news()
        if news_data:
            current_hash = json.dumps(news_data, sort_keys=True)
            
            if last_news_hash is None:
                last_news_hash = current_hash
                logger.info("✅ News inizializzate")
            elif current_hash != last_news_hash:
                last_news_hash = current_hash
                channel = bot.get_channel(CHANNEL_ID)
                if channel:
                    embed = create_news_embed(news_data)
                    await channel.send("🔔 **Nuove notizie da Fortnite!**", embed=embed)
                    logger.info("✅ Notifica news inviata")
    except Exception as e:
        logger.error(f"Errore nel controllo news: {e}")


@bot.event
async def on_ready():
    logger.info(f'✅ Bot connesso come {bot.user}')
    logger.info(f'📡 Monitoraggio attivo per il canale ID: {CHANNEL_ID}')
    load_favorites()
    if not check_shop.is_running():
        check_shop.start()
    if not check_news.is_running():
        check_news.start()


@bot.command(name='news')
async def show_news(ctx):
    try:
        await ctx.send("🔄 Recupero le ultime notizie...")
        news_data = await bot.api_client.get_news()
        if news_data:
            embed = create_news_embed(news_data)
            await ctx.send(embed=embed)
        else:
            await ctx.send("❌ Impossibile recuperare le notizie.")
    except Exception as e:
        logger.error(f"Errore comando news: {e}")
        await ctx.send("❌ Errore nel recupero delle notizie.")


@bot.command(name='stats')
async def show_stats(ctx, username: str = None):
    if not username:
        await ctx.send("❌ Devi specificare un nome utente! Esempio: `/stats NomeGiocatore`")
        return
    
    try:
        await ctx.send(f"🔄 Recupero le statistiche di **{username}**...")
        stats_data = await bot.api_client.get_player_stats(username)
        
        if not stats_data or stats_data.get('status') != 200:
            await ctx.send(f"❌ Impossibile trovare le statistiche per **{username}**. Verifica che il nome sia corretto.")
            return
        
        data = stats_data.get('data', {})
        stats = data.get('stats', {}).get('all', {}).get('overall', {})
        
        embed = discord.Embed(
            title=f"📊 Statistiche di {username}",
            description=f"Account: {data.get('account', {}).get('name', username)}",
            color=discord.Color.blue(),
            timestamp=datetime.utcnow()
        )
        
        kills = stats.get('kills', 0)
        deaths = stats.get('deaths', 1)
        kd = kills / max(deaths, 1)
        wins = stats.get('wins', 0)
        matches = stats.get('matches', 0)
        winrate = (wins / max(matches, 1)) * 100
        
        embed.add_field(name="🎯 Kills", value=f"{kills:,}", inline=True)
        embed.add_field(name="💀 Deaths", value=f"{deaths:,}", inline=True)
        embed.add_field(name="📈 K/D Ratio", value=f"{kd:.2f}", inline=True)
        embed.add_field(name="🏆 Vittorie", value=f"{wins:,}", inline=True)
        embed.add_field(name="🎮 Partite", value=f"{matches:,}", inline=True)
        embed.add_field(name="💯 Win Rate", value=f"{winrate:.1f}%", inline=True)
        embed.add_field(name="🥈 Top 10", value=f"{stats.get('top10', 0):,}", inline=True)
        embed.add_field(name="🥉 Top 25", value=f"{stats.get('top25', 0):,}", inline=True)
        
        await ctx.send(embed=embed)
        
        await ctx.send("📊 Generazione grafico statistiche...")
        chart_data = {
            'kills': kills,
            'wins': wins,
            'top10': stats.get('top10', 0),
            'matches': matches
        }
        chart = create_stats_chart(chart_data, username)
        await ctx.send(file=discord.File(chart, f'stats_{username}.png'))
        
    except Exception as e:
        logger.error(f"Errore comando stats: {e}")
        await ctx.send("❌ Errore nel recupero delle statistiche.")


@bot.command(name='confronta')
async def compare_stats(ctx, username1: str = None, username2: str = None):
    if not username1 or not username2:
        await ctx.send("❌ Devi specificare due nomi utente! Esempio: `/confronta Giocatore1 Giocatore2`")
        return
    
    try:
        await ctx.send(f"🔄 Confronto **{username1}** vs **{username2}**...")
        
        stats1 = await bot.api_client.get_player_stats(username1)
        stats2 = await bot.api_client.get_player_stats(username2)
        
        if not stats1 or stats1.get('status') != 200:
            await ctx.send(f"❌ Impossibile trovare **{username1}**")
            return
        if not stats2 or stats2.get('status') != 200:
            await ctx.send(f"❌ Impossibile trovare **{username2}**")
            return
        
        data1 = stats1.get('data', {}).get('stats', {}).get('all', {}).get('overall', {})
        data2 = stats2.get('data', {}).get('stats', {}).get('all', {}).get('overall', {})
        
        embed = discord.Embed(
            title=f"⚔️ {username1} VS {username2}",
            color=discord.Color.orange(),
            timestamp=datetime.utcnow()
        )
        
        kd1 = data1.get('kills', 0) / max(data1.get('deaths', 1), 1)
        kd2 = data2.get('kills', 0) / max(data2.get('deaths', 1), 1)
        
        embed.add_field(
            name=f"📊 {username1}",
            value=f"Kills: {data1.get('kills', 0):,}\nVittorie: {data1.get('wins', 0):,}\nK/D: {kd1:.2f}",
            inline=True
        )
        embed.add_field(
            name=f"📊 {username2}",
            value=f"Kills: {data2.get('kills', 0):,}\nVittorie: {data2.get('wins', 0):,}\nK/D: {kd2:.2f}",
            inline=True
        )
        
        winner = username1 if kd1 > kd2 else username2
        embed.add_field(name="🏆 Miglior K/D", value=winner, inline=False)
        
        await ctx.send(embed=embed)
        
        await ctx.send("📊 Generazione grafico comparativo...")
        chart = create_comparison_chart(data1, data2, username1, username2)
        await ctx.send(file=discord.File(chart, f'compare_{username1}_vs_{username2}.png'))
        
    except Exception as e:
        logger.error(f"Errore comando confronta: {e}")
        await ctx.send("❌ Errore nel confronto delle statistiche.")


@bot.command(name='mappa')
async def show_map(ctx):
    try:
        await ctx.send("🗺️ Recupero la mappa corrente...")
        map_data = await bot.api_client.get_map()
        
        if not map_data or map_data.get('status') != 200:
            await ctx.send("❌ Impossibile recuperare i dati della mappa.")
            return
        
        data = map_data.get('data', {})
        
        embed = discord.Embed(
            title="🗺️ Mappa Corrente di Fortnite",
            description="Ecco la mappa attuale del gioco!",
            color=discord.Color.green(),
            timestamp=datetime.utcnow()
        )
        
        if data.get('images', {}).get('blank'):
            embed.set_image(url=data['images']['blank'])
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Errore comando mappa: {e}")
        await ctx.send("❌ Errore nel recupero della mappa.")


@bot.command(name='modalita')
async def show_playlists(ctx):
    try:
        await ctx.send("🎮 Recupero le modalità disponibili...")
        playlists_data = await bot.api_client.get_playlists()
        
        if not playlists_data or playlists_data.get('status') != 200:
            await ctx.send("❌ Impossibile recuperare le modalità di gioco.")
            return
        
        playlists = playlists_data.get('data', [])
        
        embed = discord.Embed(
            title="🎮 Modalità di Gioco Disponibili",
            description="Le modalità attualmente attive in Fortnite:",
            color=discord.Color.blue(),
            timestamp=datetime.utcnow()
        )
        
        for playlist in playlists[:10]:
            if playlist.get('name') and playlist.get('gameType'):
                embed.add_field(
                    name=playlist['name'],
                    value=f"Tipo: {playlist['gameType']}",
                    inline=False
                )
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Errore comando modalita: {e}")
        await ctx.send("❌ Errore nel recupero delle modalità.")


@bot.command(name='preferito')
async def manage_favorites(ctx, action: str = None, *, item_name: str = None):
    user_id = str(ctx.author.id)
    
    if not action:
        await ctx.send("❌ Specifica un'azione: `add`, `remove`, o `lista`\nEsempio: `/preferito add Raven Skin`")
        return
    
    if action.lower() == 'lista':
        if user_id not in user_favorites or not user_favorites[user_id]:
            await ctx.send("📝 Non hai ancora aggiunto preferiti!")
            return
        
        embed = discord.Embed(
            title="⭐ I Tuoi Preferiti",
            description="Ecco gli oggetti che stai seguendo:",
            color=discord.Color.gold()
        )
        
        for i, item in enumerate(user_favorites[user_id], 1):
            embed.add_field(name=f"{i}.", value=item, inline=False)
        
        await ctx.send(embed=embed)
        return
    
    if not item_name:
        await ctx.send("❌ Specifica il nome dell'oggetto!")
        return
    
    if action.lower() == 'add':
        if user_id not in user_favorites:
            user_favorites[user_id] = []
        
        if item_name in user_favorites[user_id]:
            await ctx.send(f"⚠️ **{item_name}** è già nei tuoi preferiti!")
            return
        
        user_favorites[user_id].append(item_name)
        save_favorites()
        await ctx.send(f"✅ **{item_name}** aggiunto ai preferiti! Ti avviserò quando sarà nel negozio.")
    
    elif action.lower() == 'remove':
        if user_id not in user_favorites or item_name not in user_favorites[user_id]:
            await ctx.send(f"❌ **{item_name}** non è nei tuoi preferiti!")
            return
        
        user_favorites[user_id].remove(item_name)
        save_favorites()
        await ctx.send(f"✅ **{item_name}** rimosso dai preferiti.")
    
    else:
        await ctx.send("❌ Azione non valida! Usa: `add`, `remove`, o `lista`")


@bot.command(name='aiuto')
async def help_command(ctx):
    embed = discord.Embed(
        title="🤖 Comandi del Bot Fortnite",
        description="Ecco tutti i comandi disponibili:",
        color=discord.Color.green()
    )
    
    embed.add_field(
        name="🛒 Negozio (NUOVI!)",
        value=(
            "• `/shop` - Negozio completo con paginazione dinamica\n"
            "• `/shop_sezioni` - Naviga per sezioni (Featured, Daily, Special)\n"
            "• `/shop_stats` - Statistiche dettagliate del negozio"
        ),
        inline=False
    )
    
    embed.add_field(
        name="🎨 Cosmetici (NUOVI!)",
        value=(
            "• `/cerca <nome>` - Cerca cosmetici con paginazione\n"
            "• `/cosmetico <nome>` - Dettagli completi di un cosmetico\n"
            "• `/cosmetici_tipo <tipo>` - Cerca per tipo (outfit, pickaxe, etc.)\n"
            "• `/cosmetici_tutti` - Tutti i cosmetici disponibili"
        ),
        inline=False
    )
    
    embed.add_field(
        name="📊 Statistiche",
        value=(
            "• `/stats <username>` - Statistiche dettagliate giocatore\n"
            "• `/confronta <user1> <user2>` - Confronta due giocatori"
        ),
        inline=False
    )
    
    embed.add_field(
        name="📰 News & Info",
        value=(
            "• `/news` - Ultime notizie di Fortnite\n"
            "• `/mappa` - Mostra la mappa corrente\n"
            "• `/modalita` - Modalità di gioco disponibili"
        ),
        inline=False
    )
    
    embed.add_field(
        name="⭐ Preferiti",
        value="• `/preferito add/remove/lista <nome>` - Gestisci preferiti",
        inline=False
    )
    
    embed.add_field(
        name="ℹ️ Info",
        value="• `/aiuto` - Mostra questo messaggio",
        inline=False
    )
    
    embed.set_footer(text="Bot Fortnite in Italiano • Creato per la community")
    await ctx.send(embed=embed)


if __name__ == '__main__':
    if not DISCORD_TOKEN:
        logger.error("❌ Errore: DISCORD_TOKEN non trovato!")
        logger.info("ℹ️ Configura DISCORD_TOKEN nei secrets per avviare il bot.")
        exit(1)
    
    if CHANNEL_ID == 0:
        logger.warning("⚠️ Avviso: CHANNEL_ID non impostato. Le notifiche automatiche sono disabilitate.")
        logger.info("ℹ️ Imposta CHANNEL_ID nei secrets per abilitare le notifiche automatiche.")
    
    bot.run(DISCORD_TOKEN)
