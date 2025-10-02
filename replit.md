# Discord Bot Fortnite - Documentazione

## Panoramica

Bot Discord per Fortnite che fornisce informazioni in tempo reale tramite comandi slash. Il bot si integra con l'API ufficiale Fortnite tramite la libreria `fortnite-api` per visualizzare il negozio, cercare cosmetici, mostrare statistiche giocatori e presentare aggiornamenti notizie.

**Caratteristiche principali:**
- Visualizzazione interattiva del negozio con paginazione per sezioni
- Ricerca cosmetici per nome
- Recupero statistiche giocatori con grafici
- Feed notizie integrato
- Comandi slash Discord (/) per tutte le interazioni
- Integrazione API Fortnite in tempo reale tramite libreria ufficiale
- Sistema comandi modulare per facile estensibilità

## Preferenze Utente

Lingua preferita: Italiano

## Architettura Sistema

### Framework Bot Discord
- **Discord.py Application Commands**: Basato su `discord.ext.commands` con classe `FortniteBot` personalizzata che usa il sistema slash command di Discord (`app_commands`)
- **Pattern Async/Await**: Completamente asincrono usando asyncio di Python per operazioni API non bloccanti
- **Sistema Comandi Modulare**: Comandi organizzati in moduli separati (`commands/shop.py`, `commands/cosmetics.py`, `commands/main_commands.py`) caricati durante l'inizializzazione bot
- **Libreria Fortnite-API Ufficiale**: Usa `fortnite-api` v3.2.1 per tutte le chiamate API con gestione errori robusta

**Motivazione**: I comandi slash forniscono migliore scopribilità e validazione rispetto ai comandi testuali. La struttura modulare permette sviluppo e test indipendenti delle funzionalità. L'architettura async previene che operazioni bloccanti influenzino la reattività del bot. La libreria ufficiale gestisce automaticamente molti casi limite e fornisce parsing robusto delle risposte API.

### Client API Fortnite
- **Wrapper API Centralizzato**: Classe `FortniteApiClient` incapsula tutte le interazioni con Fortnite API
- **Libreria Ufficiale**: Usa `fortnite-api` per tutte le chiamate API con gestione automatica degli errori
- **Configurazione Lingua**: Lingua italiana impostata per default su tutti gli endpoint
- **Autenticazione Opzionale**: Supporta autenticazione via API key quando fornita

**Metodi API**:
- `get_shop()`: Recupera negozio corrente (`fetch_shop()`)
- `search_cosmetics()`: Cerca oggetti cosmetici per nome (`search_br_cosmetics()`)
- `get_player_stats()`: Recupera statistiche giocatore per username (`fetch_br_stats()`)
- `get_news()`: Recupera ultime notizie Fortnite (`fetch_news_br()`)
- `get_map()`: Recupera informazioni mappa corrente (`fetch_map()`)
- `get_playlists()`: Recupera modalità di gioco disponibili (`fetch_playlists()`)

**Motivazione**: Centralizzare la logica API in un client dedicato previene duplicazione codice e facilita gestione cambiamenti API. Il pattern wrapper astrae complessità HTTP dagli handler comandi. La libreria ufficiale fornisce oggetti tipizzati e gestione errori automatica.

### Modelli Dati
- **Modelli Dominio**: Classi strutturate (`ShopItem`, `ShopEntry`, `ShopSection`, `Shop`) rappresentano risposte API
- **Incapsulamento Dati**: I modelli forniscono proprietà tipizzate e valori calcolati (es. `display_name`, `rarity_name`)
- **Struttura Gerarchica**: I modelli rispecchiano struttura risposta API (Shop → Sections → Entries → Items)

**Motivazione**: La tipizzazione forte tramite modelli previene errori runtime e rende il codebase auto-documentante. Le proprietà calcolate centralizzano la logica di presentazione e riducono duplicazione negli handler comandi.

### Layer View (UI Discord)
- **Componenti UI Discord**: Classi `discord.ui.View` personalizzate per elementi interattivi
- **Pattern Paginazione**: `ShopSectionPaginator` gestisce contenuti multi-pagina con pulsanti navigazione
- **Generazione Embed**: Le view incapsulano creazione embed con formattazione consistente (colori, layout campi)
- **Gestione Timeout**: Timeout 180 secondi per view interattive per prevenire accumulo risorse

**Motivazione**: Separare logica UI in classi view segue separation of concerns e mantiene handler comandi focalizzati sull'orchestrazione. La paginazione è essenziale per visualizzare grandi dataset nei limiti messaggi Discord.

### Strategia Logging
- **Modulo Logging Python**: Logging libreria standard con livello INFO per visibilità operazionale
- **Formato Strutturato**: Timestamp, livelli log e messaggi per debugging e monitoring
- **Logger Modulo**: Ogni modulo usa logger `__name__` per origini log tracciabili

**Motivazione**: Logging completo aiuta nel debugging problemi produzione e monitoring salute bot senza richiedere dipendenze esterne.

### Struttura Moduli Comandi
- **Comandi Shop** (`commands/shop.py`): Visualizza negozio con sezioni featured e daily
- **Comandi Cosmetici** (`commands/cosmetics.py`): Funzionalità ricerca con limite risultati (top 5)
- **Comandi Principali** (`commands/main_commands.py`): News, statistiche e funzioni utility con supporto generazione grafici
- **Pattern Setup**: Ogni modulo esporta coroutine `setup()` che registra comandi con il bot

**Motivazione**: Separazione funzionale per dominio rende codebase più facile da navigare e testare. Il pattern setup fornisce contratto inizializzazione pulito.

### Visualizzazione Dati
- **Integrazione Matplotlib**: Generazione grafici usando matplotlib con backend 'Agg' (non-GUI)
- **Rendering In-Memory**: Grafici renderizzati su oggetti BytesIO per caricamento diretto su Discord
- **Funzioni Grafici**: `create_stats_chart` e `create_comparison_chart` passate ai moduli comandi

**Motivazione**: Il backend Agg abilita generazione grafici in ambienti headless. Il rendering in-memory evita operazioni filesystem e gestione file temporanei.

### Gestione Dati Utente
- **Sistema Preferiti**: Dizionario `user_favorites` traccia preferenze specifiche utente
- **Funzione Persistenza**: `save_favorites()` gestisce serializzazione dati

**Motivazione**: Dati specifici utente abilitano funzionalità personalizzazione. La struttura dizionario permette lookup veloci per ID utente.

## Dipendenze Esterne

### Servizi Terze Parti
- **Fortnite API** (`fortnite-api.com`): Fonte dati primaria per tutte le informazioni relative a Fortnite
  - Endpoint: Shop, cosmetics, player stats, news, maps
  - Autenticazione: API key opzionale via libreria `fortnite-api`
  - Variabile ambiente: `FORTNITE_API_KEY` (opzionale)

### Librerie Python
- **discord.py**: Framework bot Discord con supporto slash command
- **fortnite-api**: Libreria ufficiale Python per Fortnite-API.com (v3.2.1)
- **matplotlib**: Libreria visualizzazione dati per generare grafici statistiche
- **python-dotenv**: Caricamento variabili ambiente da file .env
- **asyncio**: Runtime async core per operazioni non bloccanti

### Configurazione Ambiente
- **DISCORD_TOKEN**: Token bot Discord richiesto per autenticazione (obbligatorio)
- **FORTNITE_API_KEY**: Token autenticazione opzionale per Fortnite API (opzionale, alcuni endpoint lo richiedono)
- **CHANNEL_ID**: ID canale Discord per notifiche automatiche (opzionale, default: 0 = disabilitato)

### Piattaforma Discord
- **Intent Richiesti**: Intent `message_content` abilitato per processamento comandi
- **Comandi Slash**: Usa sistema application command di Discord per interazioni utente
- **Messaggi Embed**: Formattazione embed rich per visualizzazione contenuto strutturato
- **Componenti Interattivi**: Pulsanti UI per paginazione e navigazione

## Comandi Disponibili

### Comandi Shop
- `/shop` - Mostra il negozio Fortnite con paginazione per sezioni

### Comandi Cosmetici
- `/cerca <nome>` - Cerca cosmetici per nome (mostra primi 5 risultati)

### Comandi Statistiche
- `/stats <username>` - Mostra statistiche dettagliate giocatore con grafico

### Comandi News & Info
- `/news` - Mostra ultime notizie Fortnite
- `/mappa` - Mostra mappa corrente di Fortnite

### Comandi Utility
- `/aiuto` - Mostra tutti i comandi disponibili

## Note Implementazione

### Migrazione a Libreria Ufficiale
Il bot è stato migrato da chiamate API manuali con aiohttp alla libreria ufficiale `fortnite-api` per:
- Gestione errori più robusta
- Parsing automatico risposte API
- Oggetti tipizzati per tutti i dati
- Manutenzione semplificata

### Sistema Notifiche Automatiche
Se `CHANNEL_ID` è configurato, il bot monitora automaticamente:
- Aggiornamenti negozio (ogni 30 minuti)
- Nuove notizie (ogni 15 minuti)

### Gestione Sessioni
Il bot gestisce le sessioni HTTP internamente tramite la libreria fortnite-api. Non è necessaria gestione manuale delle sessioni.
