from typing import List, Optional, Dict, Any
from dataclasses import dataclass


@dataclass
class ShopItem:
    id: str
    name: str
    description: str
    type: str
    rarity: str
    images: Dict[str, str]
    
    @property
    def display_name(self) -> str:
        return self.name
    
    @property
    def rarity_name(self) -> str:
        rarity_map = {
            'common': 'Comune',
            'uncommon': 'Non Comune',
            'rare': 'Raro',
            'epic': 'Epico',
            'legendary': 'Leggendario',
            'icon': 'Icon Series',
            'marvel': 'Marvel',
            'dc': 'DC',
            'starwars': 'Star Wars',
            'gaminglegends': 'Gaming Legends'
        }
        return rarity_map.get(self.rarity.lower(), self.rarity.capitalize())


@dataclass
class ShopEntry:
    items: List[ShopItem]
    final_price: int
    bundle: Optional[str] = None
    
    @property
    def display_price(self) -> str:
        return f"{self.final_price:,} V-Bucks"


@dataclass
class ShopSection:
    name: str
    entries: List[ShopEntry]
    
    @property
    def item_count(self) -> int:
        return sum(len(entry.items) for entry in self.entries)


@dataclass
class Shop:
    featured: ShopSection
    daily: ShopSection
    special_featured: ShopSection
    
    @classmethod
    def from_api(cls, api_data: Dict[str, Any]) -> 'Shop':
        data = api_data.get('data', {})
        
        def parse_section(section_data: Dict[str, Any], name: str) -> ShopSection:
            entries = []
            for entry_data in section_data.get('entries', []):
                items = []
                for item_data in entry_data.get('items', []):
                    items.append(ShopItem(
                        id=item_data.get('id', ''),
                        name=item_data.get('name', 'Unknown'),
                        description=item_data.get('description', ''),
                        type=item_data.get('type', {}).get('value', 'unknown'),
                        rarity=item_data.get('rarity', {}).get('value', 'common'),
                        images=item_data.get('images', {})
                    ))
                
                entries.append(ShopEntry(
                    items=items,
                    final_price=entry_data.get('finalPrice', 0),
                    bundle=entry_data.get('bundle')
                ))
            
            return ShopSection(name=name, entries=entries)
        
        return cls(
            featured=parse_section(data.get('featured', {}), 'Featured'),
            daily=parse_section(data.get('daily', {}), 'Daily'),
            special_featured=parse_section(data.get('specialFeatured', {}), 'Special')
        )
    
    @property
    def all_sections(self) -> List[ShopSection]:
        sections = []
        if self.featured.entries:
            sections.append(self.featured)
        if self.daily.entries:
            sections.append(self.daily)
        if self.special_featured.entries:
            sections.append(self.special_featured)
        return sections
