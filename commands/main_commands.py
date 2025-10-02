import discord
from discord import app_commands
import logging

logger = logging.getLogger(__name__)


async def setup(bot, api_client, create_news_embed, create_stats_chart, create_comparison_chart, user_favorites, save_favorites):
    @bot.tree.command(name="news", description="Mostra le ultime notizie di Fortnite")
    async def news_command(interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            news_data = await api_client.get_news()
            
            if not news_data:
                await interaction.followup.send("❌ Impossibile recuperare le notizie al momento.")
                return
            
            embed = create_news_embed(news_data)
            await interaction.followup.send(embed=embed)
            logger.info(f"✅ Comando /news eseguito da {interaction.user}")
            
        except Exception as e:
            logger.error(f"❌ Errore comando /news: {e}")
            await interaction.followup.send("❌ Errore nel recupero delle notizie.")
    
    @bot.tree.command(name="stats", description="Mostra le statistiche di un giocatore")
    @app_commands.describe(username="Nome utente del giocatore")
    async def stats_command(interaction: discord.Interaction, username: str):
        await interaction.response.defer()
        
        try:
            stats_data = await api_client.get_player_stats(username)
            
            if not stats_data or stats_data.get('status') != 200:
                await interaction.followup.send(f"❌ Impossibile trovare le statistiche per **{username}**")
                return
            
            data = stats_data.get('data', {})
            stats = data.get('stats', {}).get('all', {}).get('overall', {})
            
            embed = discord.Embed(
                title=f"📊 Statistiche di {username}",
                description=f"Account: {data.get('account', {}).get('name', username)}",
                color=discord.Color.blue()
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
            
            await interaction.followup.send(embed=embed)
            
            chart_data = {
                'kills': kills,
                'wins': wins,
                'top10': stats.get('top10', 0),
                'matches': matches
            }
            chart = create_stats_chart(chart_data, username)
            await interaction.followup.send(file=discord.File(chart, f'stats_{username}.png'))
            
            logger.info(f"✅ Comando /stats eseguito da {interaction.user}: {username}")
            
        except Exception as e:
            logger.error(f"❌ Errore comando /stats: {e}")
            await interaction.followup.send("❌ Errore nel recupero delle statistiche.")
    
    @bot.tree.command(name="mappa", description="Mostra la mappa corrente di Fortnite")
    async def map_command(interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            map_data = await api_client.get_map()
            
            if not map_data or map_data.get('status') != 200:
                await interaction.followup.send("❌ Impossibile recuperare la mappa.")
                return
            
            data = map_data.get('data', {})
            
            embed = discord.Embed(
                title="🗺️ Mappa Corrente di Fortnite",
                description="Ecco la mappa attuale del gioco!",
                color=discord.Color.green()
            )
            
            if data.get('images', {}).get('blank'):
                embed.set_image(url=data['images']['blank'])
            
            await interaction.followup.send(embed=embed)
            logger.info(f"✅ Comando /mappa eseguito da {interaction.user}")
            
        except Exception as e:
            logger.error(f"❌ Errore comando /mappa: {e}")
            await interaction.followup.send("❌ Errore nel recupero della mappa.")
    
    logger.info("✅ Comandi principali caricati")
