import discord
from discord import app_commands
import logging

logger = logging.getLogger(__name__)


async def setup(bot, api_client):
    @bot.tree.command(name="cerca", description="Cerca un cosmetico per nome")
    @app_commands.describe(nome="Il nome del cosmetico da cercare")
    async def search_cosmetic(interaction: discord.Interaction, nome: str):
        await interaction.response.defer()
        
        try:
            results = await api_client.search_cosmetics(nome)
            
            if not results or not results.get('data'):
                await interaction.followup.send(f"❌ Nessun cosmetico trovato per **{nome}**")
                return
            
            cosmetics = results['data'][:5]
            
            embed = discord.Embed(
                title=f"🔍 Risultati per '{nome}'",
                description=f"Trovati {len(results['data'])} cosmetici (mostrando i primi 5)",
                color=discord.Color.blue()
            )
            
            for cosmetic in cosmetics:
                rarity_emoji = _get_rarity_emoji(cosmetic.get('rarity', {}).get('value', 'common'))
                type_name = cosmetic.get('type', {}).get('displayValue', 'Sconosciuto')
                rarity_name = cosmetic.get('rarity', {}).get('displayValue', 'Comune')
                
                value = f"{rarity_emoji} **{rarity_name}** • {type_name}\n"
                if cosmetic.get('description'):
                    value += f"_{cosmetic['description'][:100]}_"
                
                embed.add_field(
                    name=cosmetic.get('name', 'Sconosciuto'),
                    value=value,
                    inline=False
                )
            
            if cosmetics and cosmetics[0].get('images', {}).get('icon'):
                embed.set_thumbnail(url=cosmetics[0]['images']['icon'])
            
            await interaction.followup.send(embed=embed)
            logger.info(f"✅ Comando /cerca eseguito da {interaction.user}: {nome}")
            
        except Exception as e:
            logger.error(f"❌ Errore comando /cerca: {e}")
            await interaction.followup.send("❌ Errore nella ricerca del cosmetico.")
    
    logger.info("✅ Comandi cosmetics caricati")


def _get_rarity_emoji(rarity: str) -> str:
    emoji_map = {
        'common': '⚪',
        'uncommon': '🟢',
        'rare': '🔵',
        'epic': '🟣',
        'legendary': '🟡',
        'icon': '🔷',
        'marvel': '🔴',
    }
    return emoji_map.get(rarity.lower(), '⚪')
