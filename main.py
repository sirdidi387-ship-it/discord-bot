import discord
from discord.ext import commands, tasks
import os
from datetime import datetime
import json
import logging
from io import BytesIO
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from dotenv import load_dotenv

from services.fortnite_api import FortniteApiClient
from commands import shop, cosmetics, main_commands

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class FortniteBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix='/', intents=intents)
        self.api_client = None
    
    async def setup_hook(self):
        self.api_client = FortniteApiClient(api_key=os.getenv('FORTNITE_API_KEY'))
        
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
        
        logger.info('✅ Moduli caricati: shop, cosmetics, main_commands')
        
        logger.info('🔄 Sincronizzazione slash commands...')
        await self.tree.sync()
        logger.info('✅ Slash commands sincronizzati')
    
    async def close(self):
        if self.api_client:
            await self.api_client.close()
        await super().close()


bot = FortniteBot()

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
    except Exception as e:
        logger.error(f"Errore nel controllo shop: {e}")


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
    if CHANNEL_ID != 0:
        if not check_shop.is_running():
            check_shop.start()
        if not check_news.is_running():
            check_news.start()


@bot.tree.command(name="aiuto", description="Mostra tutti i comandi disponibili")
async def help_command(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🤖 Comandi del Bot Fortnite",
        description="Ecco tutti i comandi disponibili:",
        color=discord.Color.green()
    )
    
    embed.add_field(
        name="🛒 Negozio",
        value="• `/shop` - Mostra il negozio con paginazione",
        inline=False
    )
    
    embed.add_field(
        name="🎨 Cosmetici",
        value="• `/cerca <nome>` - Cerca cosmetici per nome",
        inline=False
    )
    
    embed.add_field(
        name="📊 Statistiche",
        value="• `/stats <username>` - Statistiche giocatore",
        inline=False
    )
    
    embed.add_field(
        name="📰 News & Info",
        value=(
            "• `/news` - Ultime notizie\n"
            "• `/mappa` - Mappa corrente"
        ),
        inline=False
    )
    
    embed.add_field(
        name="ℹ️ Info",
        value="• `/aiuto` - Mostra questo messaggio",
        inline=False
    )
    
    embed.set_footer(text="Bot Fortnite • Usa la libreria fortnite-api ufficiale")
    await interaction.response.send_message(embed=embed)


if __name__ == '__main__':
    if not DISCORD_TOKEN:
        logger.error("❌ Errore: DISCORD_TOKEN non trovato!")
        logger.info("ℹ️ Configura DISCORD_TOKEN nei secrets per avviare il bot.")
        exit(1)
    
    if CHANNEL_ID == 0:
        logger.warning("⚠️ Avviso: CHANNEL_ID non impostato. Le notifiche automatiche sono disabilitate.")
    
    bot.run(DISCORD_TOKEN)
