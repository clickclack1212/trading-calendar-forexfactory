"""
SCRIPT CALENDARIO ECONOMICO FOREXFACTORY - VERSIONE DYNAMIC
Per Gemini Gem - Trading Italiano
Prende SEMPRE eventi del GIORNO CORRENTE quando viene chiamato
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime, date
import re
from typing import List, Dict

class ForexFactoryCalendar:
    def __init__(self):
        self.base_url = "https://www.forexfactory.com/calendar"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
    
    def get_today_events(self) -> List[Dict]:
        """Scarica e filtra gli eventi del GIORNO CORRENTE da ForexFactory"""
        try:
            print("🔄 Scaricando calendario economico...")
            response = requests.get(self.base_url, headers=self.headers, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            events = []
            today_date = date.today()
            today_str = today_date.strftime("%d %b").upper()  # "29 NOV"
            
            # Trova la data corrente nella pagina
            date_headers = soup.find_all('th', class_='calendar__date-header')
            current_date_header = None
            
            for header in date_headers:
                header_date = header.text.strip().upper()
                if today_str in header_date:
                    current_date_header = header
                    break
            
            if not current_date_header:
                print("⚠️ Data odierna non trovata nel calendario")
                return []
            
            # Trova la sezione del giorno corrente
            calendar_section = current_date_header.find_parent('tbody')
            if not calendar_section:
                return []
            
            rows = calendar_section.find_all('tr', class_=re.compile('calendar_(forex|release)'))
            
            print(f"📊 Trovate {len(rows)} righe per oggi")
            
            for row in rows:
                try:
                    # Orario
                    time_cell = row.find('td', class_='calendar__cell--time')
                    event_time = time_cell.text.strip() if time_cell else "N/D"
                    
                    # Valuta
                    currency_cell = row.find('td', class_='calendar__cell--currency')
                    currency = currency_cell.text.strip() if currency_cell else "N/D"
                    
                    # Evento
                    event_cell = row.find('td', class_='calendar__event')
                    event_title = event_cell.text.strip() if event_cell else "N/D"
                    
                    # Impatto
                    impact_cell = row.find('td', class_='calendar__impact')
                    impact = self._get_impact(impact_cell)
                    
                    if event_title != "N/D":
                        events.append({
                            'time': self._format_time(event_time),
                            'currency': currency,
                            'event': event_title,
                            'impact': impact
                        })
                        
                except Exception as e:
                    print(f"Errore riga: {e}")
                    continue
            
            # Ordina per impatto e orario
            events = sorted(events, key=lambda x: (self._impact_priority(x['impact']), self._parse_time(x['time'])))
            print(f"✅ Estratti {len(events)} eventi validi")
            return events
            
        except Exception as e:
            print(f"❌ Errore scraping: {e}")
            return []
    
    def _get_impact(self, impact_cell) -> str:
        """Estrae livello impatto"""
        if not impact_cell:
            return "Basso"
        
        impact_class = ' '.join(impact_cell.get('class', []))
        if 'impact_high' in impact_class or 'high' in impact_class:
            return "🔴 ALTO"
        elif 'impact_medium' in impact_class or 'medium' in impact_class:
            return "🟡 MEDIO"
        else:
            return "⚪ Basso"
    
    def _impact_priority(self, impact: str) -> int:
        """Priorità ordinamento"""
        return {"🔴 ALTO": 3, "🟡 MEDIO": 2, "⚪ Basso": 1}.get(impact, 0)
    
    def _format_time(self, time_str: str) -> str:
        """Formatta orario per CET"""
        time_str = time_str.strip()
        if 'ET' in time_str:
            # Converti ET -> CET (+6h)
            try:
                et_time = datetime.strptime(time_str.replace('ET', ''), '%I:%M%p')
                cet_time = et_time.hour + 6
                if cet_time >= 24:
                    cet_time -= 24
                return f"{cet_time:02d}:00 CET"
            except:
                pass
        return f"{time_str} CET"
    
    def _parse_time(self, time_str: str) -> float:
        """Per ordinamento orario"""
        try:
            return float(time_str.split(':')[0].replace(' CET', ''))
        except:
            return 0

def format_message_for_telegram(events: List[Dict]) -> str:
    """Formatta messaggio perfetto per Telegram 07:30"""
    today = datetime.now().strftime("%d/%m - %A").title()
    
    if not events:
        return f"""📊 AGENDA ECONOMICA OGGI ({today})

Giornata relativamente calma.
Nessun evento ad alto impatto.

🔍 Focus tecnico su ORO:
• Monitora livelli chiave H4/D1
• Attendi conferme prima di entrare

Disciplina > Opportunità 🎯"""
    
    message = f"""📊 AGENDA ECONOMICA OGGI ({today})

EVENTI PRINCIPALI:"""
    
    # Eventi ALTI
    high_events = [e for e in events if e['impact'] == "🔴 ALTO"]
    if high_events:
        message += f"\n\n🔴 {len(high_events)} EVENTO/I ALTO IMPATTO:"
        for event in high_events[:4]:
            message += f"\n• {event['time']} - {event['currency']} | {event['event']}"
    
    # Eventi MEDI
    med_events = [e for e in events if e['impact'] == "🟡 MEDIO"]
    if med_events:
        message += f"\n\n🟡 {len(med_events)} EVENTO/I MEDIO IMPATTO:"
        for event in med_events[:4]:
            message += f"\n• {event['time']} - {event['currency']} | {event['event']}"
    
    message += f"\n\n⚡ IMPATTO ATTESO: Volatilità su {', '.join(set([e['currency'] for e in high_events + med_events[:2]]))}"

    if high_events:
        message += "\n\n📈 ORO: prepara volatilità post-news"
    else:
        message += "\n\n📈 ORO: giornata tecnica, focus sui livelli"
    
    message += "\n\nSeguimi per i setup operativi! 💪"
    
    return message

# 🎯 FUNZIONE PRINCIPALE PER LA GEM
def get_calendar_message_today() -> str:
    """
    FUNZIONE DA CHIAMARE NELLA GEM:
    Ritorna SEMPRE il messaggio del GIORNO CORRENTE
    """
    print(f"🗓️ Richiesta calendario per: {datetime.now().strftime('%d/%m/%Y')}")
    
    calendar = ForexFactoryCalendar()
    events = calendar.get_today_events()
    
    message = format_message_for_telegram(events)
    print("✅ Messaggio generato con successo!")
    
    return message

# TEST - DA USARE SOLO PER VERIFICA
if __name__ == "__main__":
    print("=== TEST CALENDARIO OGGI ===")
    msg = get_calendar_message_today()
    print(msg)
    print("\n=== COPIA E INCOLLA SU TELEGRAM ===")
