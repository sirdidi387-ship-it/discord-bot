import discord
from models.shop import Shop, ShopSection
from typing import List


class ShopSectionPaginator(discord.ui.View):
    def __init__(self, shop: Shop):
        super().__init__(timeout=180)
        self.shop = shop
        self.sections = shop.all_sections
        self.current_section_index = 0
    
    def create_embed(self) -> discord.Embed:
        if not self.sections:
            return discord.Embed(
                title="🛒 Negozio Fortnite",
                description="Nessun oggetto disponibile al momento.",
                color=discord.Color.red()
            )
        
        section = self.sections[self.current_section_index]
        
        rarity_colors = {
            'common': discord.Color.light_gray(),
            'uncommon': discord.Color.green(),
            'rare': discord.Color.blue(),
            'epic': discord.Color.purple(),
            'legendary': discord.Color.gold(),
            'icon': discord.Color.teal(),
            'marvel': discord.Color.red(),
            'dc': discord.Color.dark_blue(),
        }
        
        embed = discord.Embed(
            title=f"🛒 Negozio Fortnite - {section.name}",
            description=f"Sezione {self.current_section_index + 1} di {len(self.sections)}",
            color=discord.Color.blue()
        )
        
        for i, entry in enumerate(section.entries[:8]):
            if entry.items:
                item_names = []
                for item in entry.items:
                    rarity_emoji = self._get_rarity_emoji(item.rarity)
                    item_names.append(f"{rarity_emoji} {item.name}")
                
                value = "\n".join(item_names)
                if entry.final_price > 0:
                    value += f"\n💰 **{entry.final_price:,}** V-Bucks"
                
                embed.add_field(
                    name=f"Item {i+1}",
                    value=value,
                    inline=True
                )
        
        embed.set_footer(text=f"Pagina {self.current_section_index + 1}/{len(self.sections)}")
        
        if self.sections and self.sections[self.current_section_index].entries:
            first_entry = self.sections[self.current_section_index].entries[0]
            if first_entry.items and first_entry.items[0].images:
                icon_url = first_entry.items[0].images.get('icon') or first_entry.items[0].images.get('featured')
                if icon_url:
                    embed.set_thumbnail(url=icon_url)
        
        return embed
    
    def _get_rarity_emoji(self, rarity: str) -> str:
        emoji_map = {
            'common': '⚪',
            'uncommon': '🟢',
            'rare': '🔵',
            'epic': '🟣',
            'legendary': '🟡',
            'icon': '🔷',
            'marvel': '🔴',
            'dc': '⚫',
        }
        return emoji_map.get(rarity.lower(), '⚪')
    
    @discord.ui.button(label='◀ Precedente', style=discord.ButtonStyle.primary)
    async def previous_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.current_section_index > 0:
            self.current_section_index -= 1
            embed = self.create_embed()
            await interaction.response.edit_message(embed=embed, view=self)
        else:
            await interaction.response.send_message("Questa è la prima sezione!", ephemeral=True)
    
    @discord.ui.button(label='Successivo ▶', style=discord.ButtonStyle.primary)
    async def next_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.current_section_index < len(self.sections) - 1:
            self.current_section_index += 1
            embed = self.create_embed()
            await interaction.response.edit_message(embed=embed, view=self)
        else:
            await interaction.response.send_message("Questa è l'ultima sezione!", ephemeral=True)
