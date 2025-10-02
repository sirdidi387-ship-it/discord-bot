import logging
import fortnite_api
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class FortniteApiClient:
    def __init__(self, api_key: Optional[str] = None, session=None):
        self.api_key = api_key
        self.client = None
        logger.info(f'✅ FortniteApiClient inizializzato (API Key: {"✓" if api_key else "✗"})')
    
    async def _get_client(self):
        if not self.client:
            if self.api_key:
                self.client = fortnite_api.Client(api_key=self.api_key)
            else:
                self.client = fortnite_api.Client()
        return self.client
    
    async def get_shop(self) -> Optional[Dict[str, Any]]:
        try:
            client = await self._get_client()
            shop = await client.fetch_br_shop()
            
            result = {
                'status': 200,
                'data': {
                    'featured': {'entries': []},
                    'daily': {'entries': []},
                    'specialFeatured': {'entries': []}
                }
            }
            
            if shop and shop.entries:
                for entry in shop.entries:
                    section = 'daily'
                    if entry.section and entry.section.id:
                        if 'Featured' in entry.section.id:
                            section = 'featured'
                        elif 'Special' in entry.section.id:
                            section = 'specialFeatured'
                    
                    entry_data = {
                        'items': [],
                        'finalPrice': entry.final_price if hasattr(entry, 'final_price') else 0,
                        'bundle': None
                    }
                    
                    if entry.items:
                        for item in entry.items:
                            item_data = {
                                'id': item.id,
                                'name': item.name,
                                'description': item.description or '',
                                'type': {'value': item.type.value if item.type else 'unknown'},
                                'rarity': {'value': item.rarity.value if item.rarity else 'common'},
                                'images': {}
                            }
                            
                            if hasattr(item, 'images') and item.images:
                                if hasattr(item.images, 'icon'):
                                    item_data['images']['icon'] = item.images.icon
                                if hasattr(item.images, 'featured'):
                                    item_data['images']['featured'] = item.images.featured
                            
                            entry_data['items'].append(item_data)
                    
                    result['data'][section]['entries'].append(entry_data)
            
            logger.info(f'✅ Shop recuperato: {len(shop.entries) if shop and shop.entries else 0} entries')
            return result
            
        except Exception as e:
            logger.error(f'❌ Errore recupero shop: {e}')
            return None
    
    async def search_cosmetics(self, search_term: str) -> Optional[Dict[str, Any]]:
        try:
            client = await self._get_client()
            cosmetics = await client.fetch_cosmetics_br(language=fortnite_api.Language.ITALIAN)
            
            if not cosmetics:
                return {'status': 200, 'data': []}
            
            search_lower = search_term.lower()
            results = []
            
            for cosmetic in cosmetics:
                if cosmetic.name and search_lower in cosmetic.name.lower():
                    result_data = {
                        'id': cosmetic.id,
                        'name': cosmetic.name,
                        'description': cosmetic.description or '',
                        'type': {'value': cosmetic.type.value if cosmetic.type else 'unknown', 'displayValue': cosmetic.type.display_value if cosmetic.type and hasattr(cosmetic.type, 'display_value') else ''},
                        'rarity': {'value': cosmetic.rarity.value if cosmetic.rarity else 'common', 'displayValue': cosmetic.rarity.display_value if cosmetic.rarity and hasattr(cosmetic.rarity, 'display_value') else ''},
                        'images': {}
                    }
                    
                    if hasattr(cosmetic, 'images') and cosmetic.images:
                        if hasattr(cosmetic.images, 'icon'):
                            result_data['images']['icon'] = cosmetic.images.icon
                        if hasattr(cosmetic.images, 'featured'):
                            result_data['images']['featured'] = cosmetic.images.featured
                        if hasattr(cosmetic.images, 'small_icon'):
                            result_data['images']['smallIcon'] = cosmetic.images.small_icon
                    
                    results.append(result_data)
            
            logger.info(f'✅ Ricerca cosmetici "{search_term}": {len(results)} risultati')
            return {'status': 200, 'data': results}
            
        except Exception as e:
            logger.error(f'❌ Errore ricerca cosmetici: {e}')
            return None
    
    async def get_player_stats(self, username: str) -> Optional[Dict[str, Any]]:
        try:
            client = await self._get_client()
            stats = await client.fetch_br_stats(name=username)
            
            if not stats:
                return {'status': 404, 'error': 'Giocatore non trovato'}
            
            overall_stats = {}
            if hasattr(stats, 'stats') and stats.stats and hasattr(stats.stats, 'all') and stats.stats.all:
                all_stats = stats.stats.all
                if hasattr(all_stats, 'overall') and all_stats.overall:
                    overall = all_stats.overall
                    overall_stats = {
                        'kills': overall.kills if hasattr(overall, 'kills') else 0,
                        'deaths': overall.deaths if hasattr(overall, 'deaths') else 0,
                        'wins': overall.wins if hasattr(overall, 'wins') else 0,
                        'matches': overall.matches if hasattr(overall, 'matches') else 0,
                        'top10': overall.top10 if hasattr(overall, 'top10') else 0,
                        'top25': overall.top25 if hasattr(overall, 'top25') else 0,
                    }
            
            result = {
                'status': 200,
                'data': {
                    'account': {
                        'name': stats.account.name if hasattr(stats, 'account') and stats.account else username
                    },
                    'stats': {
                        'all': {
                            'overall': overall_stats
                        }
                    }
                }
            }
            
            logger.info(f'✅ Statistiche recuperate per {username}')
            return result
            
        except Exception as e:
            logger.error(f'❌ Errore recupero statistiche per {username}: {e}')
            return {'status': 404, 'error': str(e)}
    
    async def get_news(self) -> Optional[Dict[str, Any]]:
        try:
            client = await self._get_client()
            news = await client.fetch_br_news(language=fortnite_api.Language.ITALIAN)
            
            if not news:
                return None
            
            result = {
                'status': 200,
                'data': {
                    'br': {
                        'motds': []
                    }
                }
            }
            
            if hasattr(news, 'motds') and news.motds:
                for motd in news.motds:
                    result['data']['br']['motds'].append({
                        'title': motd.title if hasattr(motd, 'title') else 'Notizia',
                        'body': motd.body if hasattr(motd, 'body') else ''
                    })
            
            logger.info(f'✅ News recuperate: {len(news.motds) if hasattr(news, "motds") and news.motds else 0} notizie')
            return result
            
        except Exception as e:
            logger.error(f'❌ Errore recupero news: {e}')
            return None
    
    async def get_map(self) -> Optional[Dict[str, Any]]:
        try:
            client = await self._get_client()
            map_data = await client.fetch_map(language=fortnite_api.Language.ITALIAN)
            
            if not map_data:
                return {'status': 404}
            
            result = {
                'status': 200,
                'data': {
                    'images': {}
                }
            }
            
            if hasattr(map_data, 'images') and map_data.images:
                if hasattr(map_data.images, 'blank'):
                    result['data']['images']['blank'] = map_data.images.blank
                if hasattr(map_data.images, 'pois'):
                    result['data']['images']['pois'] = map_data.images.pois
            
            logger.info('✅ Mappa recuperata')
            return result
            
        except Exception as e:
            logger.error(f'❌ Errore recupero mappa: {e}')
            return {'status': 500, 'error': str(e)}
    
    async def get_playlists(self) -> Optional[Dict[str, Any]]:
        try:
            client = await self._get_client()
            playlists = await client.fetch_playlists(language=fortnite_api.Language.ITALIAN)
            
            if not playlists:
                return {'status': 200, 'data': []}
            
            result_data = []
            for playlist in playlists:
                result_data.append({
                    'id': playlist.id if hasattr(playlist, 'id') else '',
                    'name': playlist.name if hasattr(playlist, 'name') else 'Modalità',
                    'gameType': playlist.game_type if hasattr(playlist, 'game_type') else 'Unknown'
                })
            
            logger.info(f'✅ Playlists recuperate: {len(result_data)} modalità')
            return {'status': 200, 'data': result_data}
            
        except Exception as e:
            logger.error(f'❌ Errore recupero playlists: {e}')
            return {'status': 500, 'data': []}
    
    async def close(self):
        if self.client:
            await self.client.close()
            logger.info('✅ Client Fortnite API chiuso')
