import discord
from discord import app_commands
import logging
from models.shop import Shop
from views.shop_view import ShopSectionPaginator

logger = logging.getLogger(__name__)


async def setup(bot, api_client):
    @bot.tree.command(name="shop", description="Mostra il negozio di Fortnite con paginazione")
    async def shop_command(interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            shop_data = await api_client.get_shop()
            
            if not shop_data or shop_data.get('status') != 200:
                await interaction.followup.send("❌ Impossibile recuperare il negozio al momento. Riprova più tardi!")
                return
            
            shop = Shop.from_api(shop_data)
            view = ShopSectionPaginator(shop)
            embed = view.create_embed()
            
            await interaction.followup.send(embed=embed, view=view)
            logger.info(f"✅ Comando /shop eseguito da {interaction.user}")
            
        except Exception as e:
            logger.error(f"❌ Errore comando /shop: {e}")
            await interaction.followup.send("❌ Si è verificato un errore nel recupero del negozio.")
    
    logger.info("✅ Comandi shop caricati")
